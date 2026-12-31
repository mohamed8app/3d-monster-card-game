using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;
using MonsterCardGame.UI;
using MonsterCardGame.Utils;

namespace MonsterCardGame.Core
{
    public enum GamePhase
    {
        StartingCoinToss,
        TurnStart,
        ActionPhase,
        CombatPhase,
        TurnEnd,
        GameOver
    }

    [Serializable]
    public class ChampionDecksWrapper
    {
        public string updated_at;
        public int training_matches_analyzed;
        public ChampionDeckEntry gora;
        public ChampionDeckEntry navi;
        public ArchetypesContainer archetypes;
    }

    [Serializable]
    public class ChampionDeckEntry
    {
        public string name;
        public string title;
        public string combat_style;
        public string description;
        public int[] card_ids;
    }

    [Serializable]
    public class ArchetypesContainer
    {
        public ChampionDeckEntry fire_aggro;
        public ChampionDeckEntry water_control;

        // Pillar I: Aggressive & Tempo
        public ChampionDeckEntry flank_blitz_rush;
        public ChampionDeckEntry infernal_burn_sacrifice;
        public ChampionDeckEntry venomous_brood_swarm;
        public ChampionDeckEntry windfury_infiltration;

        // Pillar II: Midrange & Board Domination
        public ChampionDeckEntry vanguard_phalanx;
        public ChampionDeckEntry runic_forge_ramp;
        public ChampionDeckEntry apex_predator_hunt;
        public ChampionDeckEntry radiant_retribution;

        // Pillar III: Control & Attrition
        public ChampionDeckEntry glacial_lock_freeze;
        public ChampionDeckEntry tidal_bubble_stall;
        public ChampionDeckEntry granite_bastion_stalemate;
        public ChampionDeckEntry divine_purify_aegis;

        // Pillar IV: Combo & Engines
        public ChampionDeckEntry shadow_necromancy;
        public ChampionDeckEntry arcane_overcharge_spellburst;
        public ChampionDeckEntry soul_harvest_drain;
        public ChampionDeckEntry metamorphic_cloning;

        // Pillar V: Disruptive & Climate Specialists
        public ChampionDeckEntry sandstorm_erosion;
        public ChampionDeckEntry mind_thefts_puppetry;
        public ChampionDeckEntry mana_wither_denial;
        public ChampionDeckEntry colossal_cataclysm_ramp;
    }

    [Serializable]
    public class CustomDeckFileWrapper
    {
        public string deck_name;
        public string description;
        public int[] card_ids;
    }

    [Serializable]
    public class V2SettledDeckFile
    {
        public string model_id;
        public int matches_trained;
        public int[] cards;
        public int[] deck_40_ids;
        public int[] deck_50_ids;
    }

    [Serializable]
    public class V2ModelEntry
    {
        public string model_id;
        public string display_name;
        public string category;
        public int matches;
        public float elo;
        public float win_rate;
        public string brain_resource;
        public int[] card_ids;
    }

    [Serializable]
    public class V2Roster41Wrapper
    {
        public string updated_at;
        public int obs_dim;
        public int action_dim;
        public int total_models;
        public V2ModelEntry[] models;
    }

    public class GameManager : MonoBehaviour
    {
        public static GameManager Instance { get; private set; }

        public enum PlayerDeckSelection
        {
            ModelRoster41,
            BalancedDraft,
            CustomJson
        }

        [Header("Arena Lab V3 42-Model Neural AI & Live Sync")]
        public string selectedOpponentModelId = "master_fighter_v3";
        public string selectedPlayerModelDeckId = "free_02";
        public PlayerDeckSelection selectedPlayerDeck = PlayerDeckSelection.BalancedDraft;
        public bool aiUseRandomDeck = true;
        public string liveArenaSyncStatus = "Loading Arena_Lab_V2...";
        public int matchCounter = 0;
        public readonly Dictionary<int, CardData> masterCardIndex = new Dictionary<int, CardData>();
        private ChampionDecksWrapper cachedChampionDecks = null;
        private V2Roster41Wrapper cachedRoster41 = null;
        private long lastLiveStatsTicks = -1;

        [Header("Players")]
        public PlayerState humanPlayer;
        public PlayerState aiPlayer;
        public PlayerState ActivePlayer => isPlayerTurn ? humanPlayer : aiPlayer;
        public AIOpponent aiOpponent;

        [Header("State")]
        [NonSerialized] public bool isMatchStarted = false;
        [NonSerialized] public bool isSimulatorMode = false;
        [NonSerialized] public bool isCoachReplayMode = false;
        [NonSerialized] public bool isDuoMode = false;
        [NonSerialized] private bool isEndingPlayerTurnPending = false;
        public bool IsEndingPlayerTurnPending => isEndingPlayerTurnPending;
        public bool CanHumanTakeAction => isPlayerTurn && currentPhase == GamePhase.ActionPhase && !isEndingPlayerTurnPending;
        public bool IsEnvironmentLocked() => isDuoMode && DuoModeManager.Instance != null && DuoModeManager.Instance.IsEnvironmentLocked;
        [NonSerialized] public bool simulatorEnemyAttacks = false;
        /// <summary>0 = PASS, 1 = ATTACK ONLY, 2 = FULL AI TURN</summary>
        [NonSerialized] public int simulatorEnemyMode = 0;
        public int currentTurn = 1;
        public bool isPlayerTurn = true;
        public GamePhase currentPhase = GamePhase.StartingCoinToss;
        public EnvironmentCardData activeEnvironment = null;
        public CardData activeEnvironmentCard = null;
        public string activeEnvironmentOwner = "";
        public List<CardData> allLeaders = new List<CardData>();
        public List<CardData> allCovenants = new List<CardData>();

        [Header("Match Statistics")]
        public int playerSpellsCastCount = 0;

        [Header("Deck & Pity Draw Rules")]
        public int defaultDeckSize = 40;
        public int firstPlayerOpeningHand = 5;
        public int secondPlayerOpeningHand = 6;
        public int openingHandCount = 6;

        [Header("Database (452 Cards: 240 Monsters + 200 Spells + 12 Environments)")]
        public TextAsset monstersJsonFile;
        public List<MonsterData> allMonsters = new List<MonsterData>();

        // Persistent Pity Tracker so cards not drawn yet climb in probability across draws & matches
        private const string PityPrefsKey = "DeckGame_CardPityStats_v1";
        private readonly Dictionary<int, int> cardSeenCount = new Dictionary<int, int>();
        private readonly Dictionary<int, int> cardMissedDraws = new Dictionary<int, int>();
        private readonly List<int> allCatalogIds = new List<int>();
        private int pityDirtyCounter = 0;
        private Coroutine autoEndTurnCoroutine = null;

        private void Awake()
        {
            if (Instance == null) Instance = this;
            else Destroy(gameObject);
        }

        private void OnDestroy()
        {
            SaveCardPityStats();
            if (Instance == this) Instance = null;
        }

        private void OnApplicationQuit()
        {
            SaveCardPityStats();
        }

        [NonSerialized] public bool deferAutoInit = false;

        private void Start()
        {
            if (deferAutoInit) return;
            InitializeDatabaseAndCatalog();
            LoadV2Roster41(forceReload: true);
            // Match does NOT start automatically on launch; waits for player to click START BATTLE on the Main Menu.
        }

        public void InitializeDatabaseAndCatalog()
        {
            LoadMonsterDatabase();
            BuildCatalogIdIndex();
            LoadCardPityStats();
        }

        private void LoadMonsterDatabase()
        {
            var fullDbAsset = Resources.Load<TextAsset>("cards_10000");
            if (fullDbAsset != null)
            {
                var wrapper = JsonUtility.FromJson<AllCardsDatabaseWrapper>(fullDbAsset.text);
                if (wrapper != null && wrapper.cards != null && wrapper.cards.Count > 0)
                {
                    allMonsters = new List<MonsterData>();
                    allLeaders = new List<CardData>();
                    allCovenants = new List<CardData>();
                    var allSpells = new List<CardData>();
                    var loadedEnvs = new List<EnvironmentCardData>();

                    foreach (var c in wrapper.cards)
                    {
                        if (c == null) continue;
                        if (c.cardType == CardType.Monster || c.card_type == "monster")
                        {
                            var m = new MonsterData
                            {
                                id = c.id,
                                name = string.IsNullOrEmpty(c.name) ? c.id.ToString() : c.name,
                                cardType = CardType.Monster,
                                card_type = "monster",
                                element = c.element,
                                tribe = c.tribe,
                                playstyle = c.playstyle,
                                group = c.group,
                                group_en = c.group_en,
                                role = c.role,
                                tier = c.tier_title,
                                tier_title = c.tier_title,
                                tier_num = c.tier_num,
                                cost = c.cost,
                                powerCost = c.powerCost,
                                atk = c.is_barrier ? 0 : c.atk,
                                def = c.def,
                                is_barrier = c.is_barrier,
                                is_all_attack = c.is_all_attack,
                                is_evolving = c.is_evolving,
                                evo_cond = c.evo_cond,
                                evo_target_s2 = c.evo_target_s2,
                                evo_target_s3 = c.evo_target_s3,
                                evo_desc = c.evo_desc,
                                evo_stages_json = c.evo_stages_json,
                                v2_ops_json = c.v2_ops_json,
                                passives_text = c.passives_text,
                                active_skill = c.active_skill,
                                passives = c.passives ?? new List<string>(),
                                active_skills = c.active_skills ?? new List<string>(),
                                description = c.description,
                                p_score = c.p_score,
                                a_score = c.a_score,
                                win_rate = c.win_rate
                            };
                            allMonsters.Add(m);
                        }
                        else if (c.cardType == CardType.Spell || c.card_type == "spell")
                        {
                            c.cardType = CardType.Spell;
                            if (string.IsNullOrEmpty(c.name)) c.name = c.id.ToString();
                            SpellDatabase.NormalizeSpellMetadata(c);
                            allSpells.Add(c);
                        }
                        else if (c.cardType == CardType.Leader || string.Equals(c.card_type, "leader", StringComparison.OrdinalIgnoreCase))
                        {
                            c.cardType = CardType.Leader;
                            if (string.IsNullOrEmpty(c.name)) c.name = c.id.ToString();
                            allLeaders.Add(c);
                        }
                        else if (c.cardType == CardType.Covenant || string.Equals(c.card_type, "covenant", StringComparison.OrdinalIgnoreCase))
                        {
                            c.cardType = CardType.Covenant;
                            if (string.IsNullOrEmpty(c.name)) c.name = c.id.ToString();
                            allCovenants.Add(c);
                        }
                        else if (c.cardType == CardType.Environment || string.Equals(c.card_type, "environment", StringComparison.OrdinalIgnoreCase))
                        {
                            var env = new EnvironmentCardData(c.element, 1)
                            {
                                id = c.id,
                                name = string.IsNullOrEmpty(c.name) ? $"{c.element} Arena" : c.name,
                                description = string.IsNullOrEmpty(c.description) ? $"{c.element} Arena" : c.description,
                                v2_ops_json = c.v2_ops_json
                            };
                            loadedEnvs.Add(env);
                        }
                    }

                    SpellDatabase.SetSpellsFromDatabase(allSpells);
                    Debug.Log($"✅ Loaded V2 Master Database ({wrapper.cards.Count} Cards): {allMonsters.Count} Monsters + {allSpells.Count} Spells + {allCovenants.Count} Covenants + {allLeaders.Count} Commander Spirits + {loadedEnvs.Count} Environments!");

                    masterCardIndex.Clear();
                    foreach (var m in allMonsters) if (m != null) masterCardIndex[m.id] = m;
                    foreach (var s in allSpells) if (s != null) masterCardIndex[s.id] = s;
                    foreach (var l in allLeaders) if (l != null) masterCardIndex[l.id] = l;
                    foreach (var cov in allCovenants) if (cov != null) masterCardIndex[cov.id] = cov;
                    foreach (var e in loadedEnvs) if (e != null) masterCardIndex[e.id] = e;
                    string[] elems = { "Fire", "Water", "Nature", "Electric", "Ice", "Earth", "Dark", "Light", "Air", "Sand" };
                    for (int i = 0; i < elems.Length; i++)
                    {
                        var env = new EnvironmentCardData(elems[i], 1);
                        if (!masterCardIndex.ContainsKey(env.id))
                            masterCardIndex[env.id] = env;
                    }
                    return;
                }
            }

            if (monstersJsonFile == null)
            {
                monstersJsonFile = Resources.Load<TextAsset>("monsters_150");
            }

            if (monstersJsonFile != null)
            {
                string json = monstersJsonFile.text;
                string wrappedJson = "{\"monsters\":" + json + "}";
                var wrapper = JsonUtility.FromJson<MonsterDatabaseWrapper>(wrappedJson);
                allMonsters = wrapper.monsters;
                if (allMonsters != null)
                {
                    foreach (var m in allMonsters)
                    {
                        if (m != null)
                        {
                            m.name = m.id.ToString();
                            masterCardIndex[m.id] = m;
                        }
                    }
                }
                Debug.Log($"✅ Loaded {allMonsters.Count} Monsters from fallback database!");
            }
        }

        #region Champion Decks & Dynamic Deck Construction
        public CardData CloneCardById(int id)
        {
            if (masterCardIndex.TryGetValue(id, out var proto))
            {
                if (proto is MonsterData md) return CloneMonsterCard(md);
                if (proto is EnvironmentCardData ed) return new EnvironmentCardData(ed.element, 1) { id = ed.id, name = ed.name, description = ed.description, v2_ops_json = ed.v2_ops_json };
                if (proto.cardType == CardType.Spell) return CloneSpellCard(proto);
                if (proto.cardType == CardType.Leader) return CloneLeaderCard(proto);
                if (proto.cardType == CardType.Covenant) return CloneCovenantCard(proto);
                if (proto.cardType == CardType.Environment) return new EnvironmentCardData(proto.element, 1) { id = proto.id, name = proto.name, description = proto.description, v2_ops_json = proto.v2_ops_json };
            }
            if (id >= 1 && id <= 10)
            {
                string[] elems = { "Fire", "Water", "Nature", "Electric", "Ice", "Earth", "Dark", "Light", "Air", "Sand" };
                return new EnvironmentCardData(elems[id - 1], 1);
            }
            if (id >= 441 && id <= 450)
            {
                string[] elems = { "Fire", "Water", "Ice", "Earth", "Electric", "Air", "Nature", "Light", "Dark", "Sand" };
                int idx = id - 441;
                if (idx >= 0 && idx < elems.Length)
                {
                    return new EnvironmentCardData(elems[idx], 1);
                }
            }
            return null;
        }

        public List<CardData> BuildDeckFromIds(IEnumerable<int> ids)
        {
            var deck = new List<CardData>();
            if (ids == null) return deck;
            foreach (int id in ids)
            {
                var card = CloneCardById(id);
                if (card != null)
                {
                    deck.Add(card);
                }
            }
            // Shuffle
            for (int i = 0; i < deck.Count; i++)
            {
                int r = UnityEngine.Random.Range(i, deck.Count);
                var temp = deck[i];
                deck[i] = deck[r];
                deck[r] = temp;
            }
            return deck;
        }

        public ChampionDecksWrapper LoadChampionDecksDatabase()
        {
            if (cachedChampionDecks != null) return cachedChampionDecks;

            string jsonText = null;
            try
            {
                string externalPath = System.IO.Path.Combine(Application.dataPath, "../champion_decks.json");
                if (System.IO.File.Exists(externalPath))
                {
                    jsonText = System.IO.File.ReadAllText(externalPath, System.Text.Encoding.UTF8);
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning($"Could not load external champion_decks.json: {e.Message}");
            }

            if (string.IsNullOrEmpty(jsonText))
            {
                var resAsset = Resources.Load<TextAsset>("champion_decks");
                if (resAsset != null) jsonText = resAsset.text;
            }

            if (!string.IsNullOrEmpty(jsonText))
            {
                try
                {
                    cachedChampionDecks = JsonUtility.FromJson<ChampionDecksWrapper>(jsonText);
                    Debug.Log("✅ Loaded Champion Decks Database successfully!");
                }
                catch (Exception e)
                {
                    Debug.LogError($"Error parsing champion_decks.json: {e.Message}");
                }
            }
            return cachedChampionDecks;
        }

        public List<int> inMemoryCustomDeckIds = new List<int>();

        public void SaveCustomDeck(List<int> ids, string deckName = "Player Custom Deck")
        {
            if (ids == null) ids = new List<int>();
            inMemoryCustomDeckIds = new List<int>(ids);

            // 1. Save to PlayerPrefs
            string joined = string.Join(",", inMemoryCustomDeckIds);
            PlayerPrefs.SetString("CustomDeck_CardIds", joined);
            PlayerPrefs.Save();

            // 2. Also save to custom_deck.json next to executable
            try
            {
                var wrap = new CustomDeckFileWrapper
                {
                    deck_name = deckName,
                    description = "Custom deck created in-game via Custom Deck Builder.",
                    card_ids = inMemoryCustomDeckIds.ToArray()
                };
                string json = JsonUtility.ToJson(wrap, true);
                string customPath = System.IO.Path.Combine(Application.dataPath, "../custom_deck.json");
                System.IO.File.WriteAllText(customPath, json, System.Text.Encoding.UTF8);
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"Could not write custom_deck.json: {ex.Message}");
            }
        }

        public List<int> GetCustomDeckCardIds()
        {
            if (inMemoryCustomDeckIds != null && inMemoryCustomDeckIds.Count > 0)
            {
                return new List<int>(inMemoryCustomDeckIds);
            }

            // Check PlayerPrefs first
            string saved = PlayerPrefs.GetString("CustomDeck_CardIds", "");
            if (!string.IsNullOrEmpty(saved))
            {
                var parts = saved.Split(',');
                var parsedList = new List<int>();
                foreach (var p in parts)
                {
                    if (int.TryParse(p.Trim(), out int cid) && cid > 0)
                        parsedList.Add(cid);
                }
                if (parsedList.Count > 0)
                {
                    inMemoryCustomDeckIds = new List<int>(parsedList);
                    return new List<int>(inMemoryCustomDeckIds);
                }
            }

            try
            {
                string customPath = System.IO.Path.Combine(Application.dataPath, "../custom_deck.json");
                if (System.IO.File.Exists(customPath))
                {
                    string txt = System.IO.File.ReadAllText(customPath, System.Text.Encoding.UTF8);
                    var parsed = JsonUtility.FromJson<CustomDeckFileWrapper>(txt);
                    if (parsed != null && parsed.card_ids != null && parsed.card_ids.Length > 0)
                    {
                        inMemoryCustomDeckIds = new List<int>(parsed.card_ids);
                        return new List<int>(inMemoryCustomDeckIds);
                    }
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning($"Could not load custom_deck.json: {e.Message}");
            }
            var fallback = GetModelEntryById(selectedPlayerModelDeckId);
            if (fallback != null && fallback.card_ids != null && fallback.card_ids.Length > 0)
                return new List<int>(fallback.card_ids);
            return new List<int>();
        }

        public void ReloadLiveArenaLabV2()
        {
            V2NeuralBrain.ClearCache();
            V3MasterFighterBrain.ClearCache();
            lastLiveStatsTicks = -1;
            LoadV2Roster41(forceReload: true);
        }

        private static bool TryExtractJsonNumber(string block, string fieldKey, out double value)
        {
            value = 0.0;
            int idx = block.IndexOf(fieldKey, StringComparison.Ordinal);
            if (idx < 0) return false;
            int colon = block.IndexOf(':', idx + fieldKey.Length);
            if (colon < 0) return false;
            int i = colon + 1;
            while (i < block.Length && (block[i] == ' ' || block[i] == '\t')) i++;
            int start = i;
            if (i < block.Length && block[i] == '-') i++;
            while (i < block.Length && ((block[i] >= '0' && block[i] <= '9') || block[i] == '.')) i++;
            if (i <= start) return false;
            return double.TryParse(block.Substring(start, i - start), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out value);
        }

        private static void OverlayLiveRosterStatsJson(V2Roster41Wrapper roster, string rosterStatsPath)
        {
            if (roster == null || roster.models == null || !System.IO.File.Exists(rosterStatsPath)) return;
            try
            {
                string raw = System.IO.File.ReadAllText(rosterStatsPath, System.Text.Encoding.UTF8);
                if (string.IsNullOrEmpty(raw)) return;

                foreach (var entry in roster.models)
                {
                    if (entry == null || string.IsNullOrEmpty(entry.model_id)) continue;
                    string marker = $"\"{entry.model_id}\":";
                    int startIdx = raw.IndexOf(marker, StringComparison.Ordinal);
                    if (startIdx < 0) continue;
                    int objStart = raw.IndexOf('{', startIdx);
                    if (objStart < 0) continue;
                    int objEnd = raw.IndexOf("\n  }", objStart, StringComparison.Ordinal);
                    if (objEnd < 0) objEnd = Math.Min(raw.Length, objStart + 3500);
                    string block = raw.Substring(objStart, objEnd - objStart);

                    if (TryExtractJsonNumber(block, "\"matches\"", out double mRaw))
                    {
                        int mVal = (int)mRaw;
                        if (mVal > 0)
                        {
                            entry.matches = Math.Max(entry.matches, mVal);
                            if (TryExtractJsonNumber(block, "\"wins\"", out double wRaw))
                                entry.win_rate = (float)Math.Round(100.0 * wRaw / mVal, 1);
                        }
                    }
                    if (TryExtractJsonNumber(block, "\"elo\"", out double eloVal))
                    {
                        entry.elo = (float)Math.Round(eloVal, 1);
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"⚠️ Could not parse live roster_stats.json: {ex.Message}");
            }
        }

        public V2Roster41Wrapper LoadV2Roster41(bool forceReload = false)
        {
            string liveDir = V2NeuralBrain.FindLiveArenaLabV2Directory();
            string statsFile = null;
            if (!string.IsNullOrEmpty(liveDir))
            {
                string v3Stats = System.IO.Path.Combine(liveDir, "logs_v3", "roster_stats.json");
                string v2Stats = System.IO.Path.Combine(liveDir, "logs", "roster_stats.json");
                statsFile = System.IO.File.Exists(v3Stats) ? v3Stats : v2Stats;
            }
            long statsTicks = (!string.IsNullOrEmpty(statsFile) && System.IO.File.Exists(statsFile))
                ? System.IO.File.GetLastWriteTimeUtc(statsFile).Ticks
                : 0L;

            if (cachedRoster41 != null)
            {
                if (!forceReload) return cachedRoster41;
                if (lastLiveStatsTicks == statsTicks && lastLiveStatsTicks >= 0) return cachedRoster41;
            }

            string jsonText = null;
            string[] externalNames = { "../v2_roster_42.json", "../v2_roster_41.json" };
            for (int i = 0; i < externalNames.Length && string.IsNullOrEmpty(jsonText); i++)
            {
                try
                {
                    string externalPath = System.IO.Path.Combine(Application.dataPath, externalNames[i]);
                    if (System.IO.File.Exists(externalPath))
                        jsonText = System.IO.File.ReadAllText(externalPath, System.Text.Encoding.UTF8);
                }
                catch (Exception e)
                {
                    Debug.LogWarning($"Could not load external {externalNames[i]}: {e.Message}");
                }
            }

            if (string.IsNullOrEmpty(jsonText))
            {
                var resAsset = Resources.Load<TextAsset>("v2_roster_42") ?? Resources.Load<TextAsset>("v2_roster_41");
                if (resAsset != null) jsonText = resAsset.text;
            }

            if (!string.IsNullOrEmpty(jsonText))
            {
                try
                {
                    cachedRoster41 = JsonUtility.FromJson<V2Roster41Wrapper>(jsonText);
                }
                catch (Exception e)
                {
                    Debug.LogError($"Error parsing v2_roster json: {e.Message}");
                }
            }

            // LIVE OVERLAY: Pull each of the 42 models' latest settled_deck.json, brain_unity.bytes status, and roster_stats.json straight from Arena_Lab_V2!
            if (cachedRoster41 != null && cachedRoster41.models != null)
            {
                if (!string.IsNullOrEmpty(liveDir))
                {
                    string v3SavedDir = System.IO.Path.Combine(liveDir, "saved_models_v3_decks");
                    string savedDir = System.IO.Directory.Exists(v3SavedDir)
                        ? v3SavedDir
                        : System.IO.Path.Combine(liveDir, "saved_models");
                    string blitzDeckFile = System.IO.Path.Combine(savedDir, "blitz_42", "settled_deck.json");
                    bool hasBlitzEntry = false;
                    for (int i = 0; i < cachedRoster41.models.Length; i++)
                    {
                        if (cachedRoster41.models[i] != null && string.Equals(cachedRoster41.models[i].model_id, "blitz_42", StringComparison.OrdinalIgnoreCase))
                        {
                            hasBlitzEntry = true;
                            break;
                        }
                    }
                    if (!hasBlitzEntry && (System.IO.File.Exists(blitzDeckFile) || System.IO.File.Exists(System.IO.Path.Combine(savedDir, "blitz_42", "brain_unity.bytes"))))
                    {
                        var expanded = new V2ModelEntry[cachedRoster41.models.Length + 1];
                        Array.Copy(cachedRoster41.models, expanded, cachedRoster41.models.Length);
                        expanded[expanded.Length - 1] = new V2ModelEntry
                        {
                            model_id = "blitz_42",
                            display_name = "[Blitz] Blitz_42 (Fastest Turn Win)",
                            category = "Blitz",
                            matches = 0,
                            elo = 1000f,
                            win_rate = 50f,
                            brain_resource = "V2Brains/blitz_42",
                            card_ids = new int[0]
                        };
                        cachedRoster41.models = expanded;
                        cachedRoster41.total_models = expanded.Length;
                    }

                    int liveDecksLoaded = 0;
                    int liveBrainsFound = 0;
                    int totalCount = cachedRoster41.models.Length;

                    foreach (var entry in cachedRoster41.models)
                    {
                        if (entry == null || string.IsNullOrEmpty(entry.model_id)) continue;
                        string mDir = System.IO.Path.Combine(savedDir, entry.model_id);
                        string deckFile = System.IO.Path.Combine(mDir, "settled_deck.json");
                        if (System.IO.File.Exists(deckFile))
                        {
                            try
                            {
                                string dtxt = System.IO.File.ReadAllText(deckFile, System.Text.Encoding.UTF8);
                                var parsedDeck = JsonUtility.FromJson<V2SettledDeckFile>(dtxt);
                                int[] liveIds = (parsedDeck != null && parsedDeck.cards != null && parsedDeck.cards.Length == defaultDeckSize)
                                    ? parsedDeck.cards
                                    : (parsedDeck != null && parsedDeck.deck_40_ids != null && parsedDeck.deck_40_ids.Length == defaultDeckSize
                                        ? parsedDeck.deck_40_ids
                                        : (parsedDeck != null && parsedDeck.deck_50_ids != null && parsedDeck.deck_50_ids.Length == defaultDeckSize ? parsedDeck.deck_50_ids : null));
                                if (liveIds != null)
                                {
                                    entry.card_ids = liveIds;
                                    if (parsedDeck.matches_trained > entry.matches)
                                        entry.matches = parsedDeck.matches_trained;
                                    liveDecksLoaded++;
                                }
                            }
                            catch { }
                        }
                        string brainFile = System.IO.Path.Combine(mDir, "brain_unity.bytes");
                        if (System.IO.File.Exists(brainFile)) liveBrainsFound++;
                    }

                    OverlayLiveRosterStatsJson(cachedRoster41, statsFile);
                    lastLiveStatsTicks = statsTicks;
                    liveArenaSyncStatus = $"🟢 LIVE Arena_Lab_V2 ({liveBrainsFound}/{totalCount} Brains, {liveDecksLoaded}/{totalCount} Decks)";
                    Debug.Log($"🔗 {liveArenaSyncStatus} loaded from: {liveDir}");
                }
                else
                {
                    lastLiveStatsTicks = 0L;
                    liveArenaSyncStatus = $"📦 Embedded Snapshot ({cachedRoster41.models.Length} Brains)";
                }
            }
            return cachedRoster41;
        }

        public List<V2ModelEntry> GetRoster41Models()
        {
            var r = LoadV2Roster41();
            if (r != null && r.models != null && r.models.Length > 0)
                return new List<V2ModelEntry>(r.models);
            return new List<V2ModelEntry>();
        }

        public V2ModelEntry GetModelEntryById(string modelId)
        {
            if (string.IsNullOrEmpty(modelId)) return null;
            var r = LoadV2Roster41();
            if (r == null || r.models == null) return null;
            for (int i = 0; i < r.models.Length; i++)
            {
                if (r.models[i] != null && string.Equals(r.models[i].model_id, modelId, StringComparison.OrdinalIgnoreCase))
                    return r.models[i];
            }
            return r.models.Length > 0 ? r.models[0] : null;
        }

        public void SetOpponentModel41(string modelId)
        {
            if (string.IsNullOrEmpty(modelId)) return;
            selectedOpponentModelId = modelId;
            aiUseRandomDeck = false;
            Debug.Log($"🧠 AI Opponent set to V2 Neural Model: {modelId}");
        }

        public bool useProLeague60Override = false;
        public string proLeaguePlayerDeckName = "";
        public List<int> proLeaguePlayerCardIds = null;
        public string proLeagueAllyDeckName = "";
        public List<int> proLeagueAllyCardIds = null;
        public string proLeagueEnemy1DeckName = "";
        public List<int> proLeagueEnemy1CardIds = null;
        public string proLeagueEnemy2DeckName = "";
        public List<int> proLeagueEnemy2CardIds = null;

        public void ConfigureProLeague60Match(
            bool duoMode,
            MonsterCardGame.UI.ProLeagueDeckEntry playerDeck,
            MonsterCardGame.UI.ProLeagueDeckEntry allyDeck,
            MonsterCardGame.UI.ProLeagueDeckEntry enemy1Deck,
            MonsterCardGame.UI.ProLeagueDeckEntry enemy2Deck)
        {
            isDuoMode = duoMode;
            useProLeague60Override = true;
            aiUseRandomDeck = false;
            proLeaguePlayerDeckName = playerDeck != null ? playerDeck.ShortLabel : "Pro Deck";
            proLeaguePlayerCardIds = (playerDeck != null && playerDeck.cards != null) ? new List<int>(playerDeck.cards) : null;
            proLeagueAllyDeckName = allyDeck != null ? allyDeck.ShortLabel : "";
            proLeagueAllyCardIds = (allyDeck != null && allyDeck.cards != null) ? new List<int>(allyDeck.cards) : null;
            proLeagueEnemy1DeckName = enemy1Deck != null ? enemy1Deck.ShortLabel : "Random Pro Deck";
            proLeagueEnemy1CardIds = (enemy1Deck != null && enemy1Deck.cards != null) ? new List<int>(enemy1Deck.cards) : null;
            proLeagueEnemy2DeckName = enemy2Deck != null ? enemy2Deck.ShortLabel : "";
            proLeagueEnemy2CardIds = (enemy2Deck != null && enemy2Deck.cards != null) ? new List<int>(enemy2Deck.cards) : null;

            if (aiOpponent != null)
            {
                aiOpponent.useV3MasterBrain = true;
                aiOpponent.v3TierKey = "master_fighter_v3";
            }
            Debug.Log($"🏆 [ProLeague60] Configured {(duoMode ? "2v2" : "1v1")}: YOU={proLeaguePlayerDeckName} | ALLY={proLeagueAllyDeckName} | FOE1={proLeagueEnemy1DeckName} | FOE2={proLeagueEnemy2DeckName}");
        }

        public void ConfigureRandomDeckDuel()
        {
            useProLeague60Override = false;
            selectedPlayerDeck = PlayerDeckSelection.BalancedDraft;
            aiUseRandomDeck = true;
            if (aiOpponent != null)
            {
                aiOpponent.useV3MasterBrain = true;
                aiOpponent.v3TierKey = "master_fighter_v3";
            }
            Debug.Log("🎲 Random Deck Duel configured: Player Random 40-Card Deck vs Master Fighter V4 Random 40-Card Deck");
        }

        public string GetOpponentDisplayName()
        {
            if (aiUseRandomDeck)
                return "Master Fighter V4 (Random Deck)";
            var entry = GetModelEntryById(selectedOpponentModelId);
            if (entry != null) return entry.display_name;
            return "[Free] Free_01 (Vanguard)";
        }

        public List<CardData> BuildPlayerSelectedDeck()
        {
            List<int> ids = null;
            switch (selectedPlayerDeck)
            {
                case PlayerDeckSelection.ModelRoster41:
                    var mEntry = GetModelEntryById(selectedPlayerModelDeckId);
                    if (mEntry != null && mEntry.card_ids != null && mEntry.card_ids.Length > 0)
                        ids = new List<int>(mEntry.card_ids);
                    break;
                case PlayerDeckSelection.CustomJson:
                    ids = GetCustomDeckCardIds();
                    break;
                case PlayerDeckSelection.BalancedDraft:
                default:
                    return GenerateDeck(defaultDeckSize);
            }

            if (ids != null && ids.Count > 0)
            {
                var deck = BuildDeckFromIds(ids);
                if (deck.Count >= defaultDeckSize) return deck;
                var topUp = GenerateDeck(defaultDeckSize - deck.Count);
                deck.AddRange(topUp);
                return deck;
            }
            return GenerateDeck(defaultDeckSize);
        }

        public List<CardData> BuildAIOpponentDeck()
        {
            if (aiUseRandomDeck)
            {
                return GenerateDeck(defaultDeckSize);
            }
            var oppEntry = GetModelEntryById(selectedOpponentModelId);
            if (oppEntry != null && oppEntry.card_ids != null && oppEntry.card_ids.Length > 0)
            {
                var deck = BuildDeckFromIds(oppEntry.card_ids);
                if (deck.Count >= defaultDeckSize) return deck;
                var topUp = GenerateDeck(defaultDeckSize - deck.Count);
                deck.AddRange(topUp);
                return deck;
            }
            return GenerateDeck(defaultDeckSize);
        }

        public void AdvanceToNextOpponent()
        {
            // Keep the player's selected 42-Model Opponent locked so they can evaluate & rematch it freely!
            Debug.Log($"🧠 Retaining selected 42-Model Opponent for rematch: {GetOpponentDisplayName()}");
        }

        public string GetSelectedDeckDisplayName()
        {
            switch (selectedPlayerDeck)
            {
                case PlayerDeckSelection.ModelRoster41:
                    var mEntry = GetModelEntryById(selectedPlayerModelDeckId);
                    if (mEntry != null)
                        return $"🧠 {mEntry.display_name} Settled Deck ({defaultDeckSize} Cards)";
                    return $"🧠 Selected 42-Model Settled Deck ({defaultDeckSize} Cards)";
                case PlayerDeckSelection.CustomJson:
                    return $"🛠️ Player Custom Deck ({GetCustomDeckCardIds().Count} Cards)";
                case PlayerDeckSelection.BalancedDraft:
                default:
                    return $"🎲 Balanced Draft Deck ({defaultDeckSize} Cards)";
            }
        }
        #endregion

        public void StartDuoGame()
        {
            isDuoMode = true;
            RestartGame();
        }

        public void StartGame()
        {
            isSimulatorMode = false;
            isCoachReplayMode = false;
            isMatchStarted = true;
            matchCounter++;

            LoadV2Roster41(forceReload: true);

            var deckA = (useProLeague60Override && proLeaguePlayerCardIds != null && proLeaguePlayerCardIds.Count > 0)
                ? BuildDeckFromIds(proLeaguePlayerCardIds)
                : BuildPlayerSelectedDeck();
            var deckB = (useProLeague60Override && proLeagueEnemy1CardIds != null && proLeagueEnemy1CardIds.Count > 0)
                ? BuildDeckFromIds(proLeagueEnemy1CardIds)
                : BuildAIOpponentDeck();

            var oppEntry = GetModelEntryById(selectedOpponentModelId);
            string oppId = oppEntry != null ? oppEntry.model_id : "free_01";
            string oppName = oppEntry != null ? oppEntry.display_name : "[Free] Free_01 (Vanguard)";

            if (aiOpponent != null)
            {
                aiOpponent.useV3MasterBrain = true;
                aiOpponent.useNeuralBrain = true;
                aiOpponent.combatStyle = AICombatStyle.Neural41;
                if (aiUseRandomDeck || useProLeague60Override)
                {
                    aiOpponent.v3TierKey = "master_fighter_v3";
                }
                aiOpponent.SetNeuralModel(oppId, useProLeague60Override ? proLeagueEnemy1DeckName : oppName);
            }
            if (useProLeague60Override)
            {
                humanPlayer.playerName = $"YOU: {proLeaguePlayerDeckName}";
                aiPlayer.playerName = $"VS: {proLeagueEnemy1DeckName}";
            }
            else
            {
                aiPlayer.playerName = aiUseRandomDeck
                    ? "Master Fighter V4 [Random Deck]"
                    : ((aiOpponent != null && aiOpponent.IsV3MasterActive)
                        ? $"{oppName} [V4 Master Fighter]"
                        : $"{oppName} [Neural AI]");
            }

            humanPlayer.InitializeDeck(deckA);
            aiPlayer.InitializeDeck(deckB);
            humanPlayer.hand.Clear();
            aiPlayer.hand.Clear();

            humanPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            humanPlayer.getCardDrawWeightMultiplier = GetCardPityWeight;
            humanPlayer.onCardDrawnCallback = RecordCardDrawnForPity;
            humanPlayer.onCardDrawnToHand = (p, c) => BattleUIManager.Instance?.NotifyCardDrawn(true, c);
            humanPlayer.onOldestCardBurned = (p, burned, incoming) => BattleUIManager.Instance?.NotifyOldestCardBurned(true, burned, incoming);

            aiPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            aiPlayer.getCardDrawWeightMultiplier = GetCardPityWeight;
            aiPlayer.onCardDrawnCallback = null;
            aiPlayer.onCardDrawnToHand = (p, c) => BattleUIManager.Instance?.NotifyCardDrawn(false, c);
            aiPlayer.onOldestCardBurned = (p, burned, incoming) => BattleUIManager.Instance?.NotifyOldestCardBurned(false, burned, incoming);

            BattleUIManager.Instance?.ClearFlightAnimations();

            // Player 1 begins with 5 cards (skips Turn 1 draw -> 5);
            // Player 2 begins with 6 cards (skips Turn 2 draw -> 6)
            int p1Draws = Mathf.Max(0, firstPlayerOpeningHand);
            int p2Draws = Mathf.Max(0, secondPlayerOpeningHand);

            for (int i = 0; i < p1Draws; i++)
            {
                humanPlayer.DrawCard();
            }
            for (int i = 0; i < p2Draws; i++)
            {
                aiPlayer.DrawCard();
            }
            humanPlayer.handDrawnTurn.Clear();
            aiPlayer.handDrawnTurn.Clear();

            isPlayerTurn = true;
            currentTurn = 1;
            activeEnvironment = null;

            // True match rules: both Commander Spirit & Altar Covenant slots begin strictly EMPTY until played from hand!
            humanPlayer.activeLeader = null;
            aiPlayer.activeLeader = null;
            humanPlayer.activeCovenant = null;
            aiPlayer.activeCovenant = null;

            // V2.4 Pure-Sacrifice Aether Economy: Both players begin at 0 Aether / 0 Mana; StartTurn grants +1 Baseline Mana (Aether grows via Sacrifice)
            humanPlayer.power = 0;
            humanPlayer.currentMana = 0;
            aiPlayer.power = 0;
            aiPlayer.currentMana = 0;

            if (isDuoMode)
            {
                var duo = DuoModeManager.EnsureInstance();
                var partnerDeck = (useProLeague60Override && proLeagueAllyCardIds != null && proLeagueAllyCardIds.Count > 0)
                    ? BuildDeckFromIds(proLeagueAllyCardIds)
                    : GenerateDeck(defaultDeckSize);
                var enemy2Deck = (useProLeague60Override && proLeagueEnemy2CardIds != null && proLeagueEnemy2CardIds.Count > 0)
                    ? BuildDeckFromIds(proLeagueEnemy2CardIds)
                    : GenerateDeck(defaultDeckSize);
                duo.InitializeDuoMatch(this, deckA, partnerDeck, deckB, enemy2Deck);
                duo.SyncInitialPrimarySeats(this);
                if (useProLeague60Override)
                {
                    humanPlayer.playerName = $"YOU: {proLeaguePlayerDeckName} + ALLY: {proLeagueAllyDeckName}";
                    aiPlayer.playerName = $"FOE1: {proLeagueEnemy1DeckName} + FOE2: {proLeagueEnemy2DeckName}";
                    if (duo.seats != null && duo.seats.Length >= 4)
                    {
                        if (duo.seats[0] != null) duo.seats[0].seatName = $"YOU: {proLeaguePlayerDeckName}";
                        if (duo.seats[1] != null) duo.seats[1].seatName = $"ALLY: {proLeagueAllyDeckName}";
                        if (duo.seats[2] != null) duo.seats[2].seatName = $"FOE1: {proLeagueEnemy1DeckName}";
                        if (duo.seats[3] != null) duo.seats[3].seatName = $"FOE2: {proLeagueEnemy2DeckName}";
                    }
                }
                else
                {
                    humanPlayer.playerName = "YOU + AI PARTNER [2v2 DUO]";
                    aiPlayer.playerName = "ENEMY DUO [V4 Master Fighter]";
                }
                MonsterCardGame.UI.DuoModeHUD.EnsureAndRefresh();
                Debug.Log($"⚔️ [2v2 DUO] Match Started! Shared Team HP: {DuoModeManager.DuoTeamMaxHp} | Frontline: 3+3 Unified Slots | Veil Portal + Env Lock ACTIVE.");
            }
            else
            {
                humanPlayer.maxHp = 400;
                humanPlayer.currentHp = 400;
                aiPlayer.maxHp = 400;
                aiPlayer.currentHp = 400;
                MonsterCardGame.UI.DuoModeHUD.HideIfExists();
            }

            Debug.Log($"🎲 Epic Battle Started! Decks: {defaultDeckSize} unique cards each | Opening Hands: P1={p1Draws}, P2={p2Draws} | Aether Economy: +1 Baseline Mana/turn (Aether via Sacrifice) + 2-Mana Draw.");
            MonsterCardGame.Audio.SoundManager.Instance?.PlayMatchStart();
            MonsterCardGame.Audio.SoundManager.Instance?.StartBattleBgm(1.6f);

            StartTurn();

            if (BattleUIManager.Instance != null)
            {
                if (humanPlayer.hand != null && humanPlayer.hand.Count > 0)
                {
                    BattleUIManager.Instance.ShowCardDetails(humanPlayer.hand[0]);
                }
            }
        }

        private List<CardData> RefillPlayerDeck(PlayerState player)
        {
            if (player == null) return new List<CardData>();

            player.waveNumber++;
            var waveCards = new List<CardData>();
            var activeHandAndBoard = new HashSet<int>();
            foreach (var h in player.hand) if (h != null) activeHandAndBoard.Add(h.id);
            foreach (var s in player.slots) if (s != null && s.IsOccupied) activeHandAndBoard.Add(s.currentMonster.data.id);

            var waveUsedIds = new HashSet<int>(activeHandAndBoard);

            // 1. Exciting ~20% Veteran Comeback quota from monsters that actually fought and died earlier in this match
            int monsterQuotaTotal = Mathf.RoundToInt(defaultDeckSize * 0.60f);
            int maxFallenQuota = Mathf.Max(1, Mathf.RoundToInt(monsterQuotaTotal * 0.22f)); // up to ~5 comeback veterans per 40-card wave
            var fallenCandidates = new List<MonsterData>();
            if (allMonsters != null && player.fallenMonsterDeathCount.Count > 0)
            {
                foreach (var m in allMonsters)
                {
                    if (m != null && !waveUsedIds.Contains(m.id)
                        && player.fallenMonsterDeathCount.TryGetValue(m.id, out int dc) && dc > 0)
                    {
                        fallenCandidates.Add(m);
                    }
                }
            }

            int comebackCount = 0;
            if (fallenCandidates.Count > 0)
            {
                int targetComeback = Mathf.Min(maxFallenQuota, fallenCandidates.Count);
                comebackCount = PickWeightedWithoutReplacement(
                    fallenCandidates,
                    targetComeback,
                    waveUsedIds,
                    m => m.id,
                    CloneMonsterCard,
                    waveCards,
                    id => player.GetFallenComebackWeight(id, currentTurn) * UnityEngine.Random.Range(0.55f, 1.65f));
            }

            // 2. Remaining ~80%+ slots prioritize strictly NEVER-DRAWN-YET cards in this match (with escalating global pity)
            int remainingSlots = Mathf.Max(0, defaultDeckSize - waveCards.Count);
            var excludeForFresh = new HashSet<int>(player.drawnCardIdsThisMatch);
            foreach (int id in waveUsedIds) excludeForFresh.Add(id);

            var freshBatch = GenerateDeck(remainingSlots, excludeForFresh);
            if (freshBatch.Count < remainingSlots)
            {
                // All cards in the 452-card catalog have appeared at least once this match -> cycle unseen frontier cleanly
                player.drawnCardIdsThisMatch.Clear();
                foreach (var c in waveCards) if (c != null) player.drawnCardIdsThisMatch.Add(c.id);
                var cycleExclude = new HashSet<int>(waveUsedIds);
                foreach (var c in freshBatch) if (c != null) cycleExclude.Add(c.id);
                var extra = GenerateDeck(remainingSlots - freshBatch.Count, cycleExclude);
                freshBatch.AddRange(extra);
            }

            waveCards.AddRange(freshBatch);

            // Final Fisher-Yates shuffle so comeback veterans & fresh unseen cards interleave unpredictably
            for (int i = 0; i < waveCards.Count; i++)
            {
                int r = UnityEngine.Random.Range(i, waveCards.Count);
                var temp = waveCards[i];
                waveCards[i] = waveCards[r];
                waveCards[r] = temp;
            }

            if (BattleUIManager.Instance != null && waveCards.Count > 0)
            {
                BattleUIManager.Instance.LogCombatMessage(
                    $"🌊 [{player.playerName}] Endless Wave #{player.waveNumber}: +{waveCards.Count} shuffled cards ({comebackCount} fallen veterans + {waveCards.Count - comebackCount} fresh unseen)!");
            }
            return waveCards;
        }

        public List<CardData> GenerateDeck(int count, HashSet<int> excludeIds = null)
        {
            var deck = new List<CardData>();
            if (allMonsters == null || allMonsters.Count == 0 || count <= 0) return deck;

            var usedIds = excludeIds != null ? new HashSet<int>(excludeIds) : new HashSet<int>();

            var playableLeaders = (allLeaders != null)
                ? allLeaders.FindAll(l => l != null)
                : new List<CardData>();
            var playableCovenants = (allCovenants != null)
                ? allCovenants.FindAll(c => c != null)
                : new List<CardData>();

            int leaderTarget = (playableLeaders.Count > 0 && count >= 10)
                ? Mathf.Min(playableLeaders.Count, count >= 40 ? 2 : 1)
                : 0;
            int covenantTarget = (playableCovenants.Count > 0 && count >= 15)
                ? Mathf.Min(playableCovenants.Count, count >= 40 ? 2 : 1)
                : 0;
            int monsterTarget = Mathf.Max(0, Mathf.RoundToInt(count * 0.60f) - leaderTarget - covenantTarget);
            int spellTarget = Mathf.RoundToInt(count * 0.32f);   // ~13 Spells out of 40
            int envTarget = Mathf.Max(0, count - monsterTarget - spellTarget - leaderTarget - covenantTarget); // ~3 Environments out of 40

            // 1. Stratified Monster selection without replacement (balanced early/mid/late costs + escalating unseen pity)
            int earlyCount = Mathf.RoundToInt(monsterTarget * 0.35f);
            int midCount = Mathf.RoundToInt(monsterTarget * 0.40f);
            int lateCount = Mathf.Max(0, monsterTarget - earlyCount - midCount);

            var earlyPool = allMonsters.FindAll(m => m != null && m.cost <= 3);
            var midPool = allMonsters.FindAll(m => m != null && m.cost >= 4 && m.cost <= 5);
            var latePool = allMonsters.FindAll(m => m != null && m.cost >= 6);

            int pickedMonsters = 0;
            pickedMonsters += PickWeightedWithoutReplacement(earlyPool, earlyCount, usedIds, m => m.id, CloneMonsterCard, deck);
            pickedMonsters += PickWeightedWithoutReplacement(midPool, midCount, usedIds, m => m.id, CloneMonsterCard, deck);
            pickedMonsters += PickWeightedWithoutReplacement(latePool, lateCount, usedIds, m => m.id, CloneMonsterCard, deck);

            if (pickedMonsters < monsterTarget)
            {
                PickWeightedWithoutReplacement(allMonsters, monsterTarget - pickedMonsters, usedIds, m => m.id, CloneMonsterCard, deck);
            }

            // 2. Diverse Spells without replacement
            var spellPool = SpellDatabase.GetAllSpells();
            if (spellPool != null && spellPool.Count > 0)
            {
                PickWeightedWithoutReplacement(spellPool, spellTarget, usedIds, s => s.id, CloneSpellCard, deck);
            }

            // 3. Unified Single Environment Cards (multiple copies of the deck's dominant element so each played card raises slot level 1->2->3 or counters enemy level)
            if (envTarget > 0)
            {
                var elemCounts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
                foreach (var c in deck)
                {
                    if (c != null && c.cardType == CardType.Monster && !string.IsNullOrEmpty(c.element))
                    {
                        elemCounts[c.element] = (elemCounts.TryGetValue(c.element, out int ec) ? ec : 0) + 1;
                    }
                }

                string dominantElem = "Water";
                int bestCount = -1;
                foreach (var kv in elemCounts)
                {
                    if (kv.Value > bestCount || (kv.Value == bestCount && UnityEngine.Random.value < 0.5f))
                    {
                        bestCount = kv.Value;
                        dominantElem = kv.Key;
                    }
                }

                for (int i = 0; i < envTarget; i++)
                {
                    deck.Add(new EnvironmentCardData(dominantElem, 1));
                }
            }

            // 4. Commander Spirit Medallions & Altar Covenants without replacement
            if (leaderTarget > 0 && playableLeaders.Count > 0)
            {
                PickWeightedWithoutReplacement(playableLeaders, leaderTarget, usedIds, l => l.id, CloneLeaderCard, deck);
            }
            if (covenantTarget > 0 && playableCovenants.Count > 0)
            {
                PickWeightedWithoutReplacement(playableCovenants, covenantTarget, usedIds, c => c.id, CloneCovenantCard, deck);
            }

            // Top up to requested count from any remaining unseen monsters/spells if a pool ran dry during marathon refills
            if (deck.Count < count)
            {
                PickWeightedWithoutReplacement(allMonsters, count - deck.Count, usedIds, m => m.id, CloneMonsterCard, deck);
            }
            if (deck.Count < count && spellPool != null)
            {
                PickWeightedWithoutReplacement(spellPool, count - deck.Count, usedIds, s => s.id, CloneSpellCard, deck);
            }

            // Final Fisher-Yates shuffle
            for (int i = 0; i < deck.Count; i++)
            {
                int r = UnityEngine.Random.Range(i, deck.Count);
                var temp = deck[i];
                deck[i] = deck[r];
                deck[r] = temp;
            }

            return deck;
        }

        private int PickWeightedWithoutReplacement<T>(
            List<T> sourcePool,
            int targetCount,
            HashSet<int> usedIds,
            Func<T, int> idSelector,
            Func<T, CardData> cloneFactory,
            List<CardData> destination,
            Func<int, float> customWeightSelector = null)
        {
            if (sourcePool == null || sourcePool.Count == 0 || targetCount <= 0) return 0;

            var candidates = new List<T>();
            foreach (var item in sourcePool)
            {
                if (item == null) continue;
                int id = idSelector(item);
                if (!usedIds.Contains(id)) candidates.Add(item);
            }

            Func<int, float> weightFn = customWeightSelector ?? GetCardPityWeight;

            int added = 0;
            while (added < targetCount && candidates.Count > 0)
            {
                float totalWeight = 0f;
                for (int i = 0; i < candidates.Count; i++)
                {
                    totalWeight += Mathf.Max(0.01f, weightFn(idSelector(candidates[i])));
                }

                int pickedIdx = candidates.Count - 1;
                if (totalWeight > 0f)
                {
                    float roll = UnityEngine.Random.Range(0f, totalWeight);
                    float acc = 0f;
                    for (int i = 0; i < candidates.Count; i++)
                    {
                        acc += Mathf.Max(0.01f, weightFn(idSelector(candidates[i])));
                        if (roll <= acc)
                        {
                            pickedIdx = i;
                            break;
                        }
                    }
                }
                else
                {
                    pickedIdx = UnityEngine.Random.Range(0, candidates.Count);
                }

                var chosen = candidates[pickedIdx];
                candidates.RemoveAt(pickedIdx);
                int chosenId = idSelector(chosen);
                if (usedIds.Add(chosenId))
                {
                    var cloned = cloneFactory(chosen);
                    if (cloned != null)
                    {
                        destination.Add(cloned);
                        added++;
                    }
                }
            }
            return added;
        }

        private static MonsterData CloneMonsterCard(MonsterData src)
        {
            return new MonsterData
            {
                id = src.id,
                name = string.IsNullOrEmpty(src.name) ? src.id.ToString() : src.name,
                cardType = CardType.Monster,
                card_type = "monster",
                element = src.element,
                tribe = src.tribe,
                playstyle = src.playstyle,
                group = src.group,
                group_en = src.group_en,
                role = src.role,
                tier = src.tier,
                tier_title = src.tier_title,
                tier_num = src.tier_num,
                cost = src.cost,
                powerCost = src.powerCost,
                atk = src.is_barrier ? 0 : src.atk,
                def = src.def,
                is_barrier = src.is_barrier,
                is_all_attack = src.is_all_attack,
                is_evolving = src.is_evolving,
                evo_cond = src.evo_cond,
                evo_target_s2 = src.evo_target_s2,
                evo_target_s3 = src.evo_target_s3,
                evo_desc = src.evo_desc,
                evo_stages_json = src.evo_stages_json,
                v2_ops_json = src.v2_ops_json,
                passives_text = src.passives_text,
                active_skill = src.active_skill,
                passives = src.passives != null ? new List<string>(src.passives) : new List<string>(),
                active_skills = src.active_skills != null ? new List<string>(src.active_skills) : new List<string>(),
                description = src.description,
                p_score = src.p_score,
                a_score = src.a_score,
                win_rate = src.win_rate
            };
        }

        private static CardData CloneSpellCard(CardData proto)
        {
            var clone = new CardData
            {
                id = proto.id,
                name = string.IsNullOrEmpty(proto.name) ? proto.id.ToString() : proto.name,
                cardType = CardType.Spell,
                card_type = "spell",
                element = proto.element,
                tribe = proto.tribe,
                playstyle = proto.playstyle,
                group = proto.group,
                role = proto.role,
                tier = proto.tier_title,
                tier_title = proto.tier_title,
                tier_num = proto.tier_num,
                cost = proto.cost,
                powerCost = proto.powerCost,
                spellType = proto.spellType,
                spellTargetMode = proto.spellTargetMode,
                spellPower = proto.spellPower,
                v2_ops_json = proto.v2_ops_json,
                active_skill = proto.active_skill,
                description = proto.description
            };
            SpellDatabase.NormalizeSpellMetadata(clone);
            return clone;
        }

        private static CardData CloneLeaderCard(CardData src)
        {
            return new CardData
            {
                id = src.id,
                name = string.IsNullOrEmpty(src.name) ? src.id.ToString() : src.name,
                cardType = CardType.Leader,
                card_type = "leader",
                element = src.element,
                tribe = src.tribe,
                playstyle = src.playstyle,
                group = src.group,
                group_en = src.group_en,
                role = src.role,
                tier = src.tier_title,
                tier_title = src.tier_title,
                tier_num = src.tier_num,
                cost = src.cost,
                powerCost = src.powerCost,
                atk = src.atk,
                def = src.def,
                v2_ops_json = src.v2_ops_json,
                passives_text = src.passives_text,
                active_skill = src.active_skill,
                passives = src.passives != null ? new List<string>(src.passives) : new List<string>(),
                active_skills = src.active_skills != null ? new List<string>(src.active_skills) : new List<string>(),
                description = src.description,
                p_score = src.p_score,
                a_score = src.a_score,
                win_rate = src.win_rate
            };
        }

        private static CardData CloneCovenantCard(CardData src)
        {
            return new CardData
            {
                id = src.id,
                name = string.IsNullOrEmpty(src.name) ? src.id.ToString() : src.name,
                cardType = CardType.Covenant,
                card_type = "covenant",
                element = src.element,
                tribe = src.tribe,
                playstyle = src.playstyle,
                group = src.group,
                group_en = src.group_en,
                role = src.role,
                tier = src.tier_title,
                tier_title = src.tier_title,
                tier_num = src.tier_num,
                cost = src.cost,
                powerCost = src.powerCost,
                atk = src.atk,
                def = src.def,
                v2_ops_json = src.v2_ops_json,
                description = src.description,
                win_rate = src.win_rate
            };
        }

        private void BuildCatalogIdIndex()
        {
            allCatalogIds.Clear();
            var seen = new HashSet<int>();
            if (allMonsters != null)
            {
                foreach (var m in allMonsters)
                {
                    if (m != null && seen.Add(m.id)) allCatalogIds.Add(m.id);
                }
            }
            var spells = SpellDatabase.GetAllSpells();
            if (spells != null)
            {
                foreach (var s in spells)
                {
                    if (s != null && seen.Add(s.id)) allCatalogIds.Add(s.id);
                }
            }
            var envs = EnvironmentCardData.GetAllEnvironments();
            foreach (var e in envs)
            {
                if (e != null && seen.Add(e.id)) allCatalogIds.Add(e.id);
            }
            if (allLeaders != null)
            {
                foreach (var l in allLeaders)
                {
                    if (l != null && seen.Add(l.id)) allCatalogIds.Add(l.id);
                }
            }
            if (allCovenants != null)
            {
                foreach (var cov in allCovenants)
                {
                    if (cov != null && seen.Add(cov.id)) allCatalogIds.Add(cov.id);
                }
            }
        }

        public float GetCardPityWeight(int cardId)
        {
            int seen = cardSeenCount.TryGetValue(cardId, out int sc) ? sc : 0;
            int missed = cardMissedDraws.TryGetValue(cardId, out int md) ? md : 0;

            if (seen == 0)
            {
                // Unseen cards start at 5x baseline weight and climb every single missed draw
                return 5.0f + missed * 1.0f;
            }

            return Mathf.Max(0.12f, (1.0f / (1.0f + seen * 1.5f)) + missed * 0.12f);
        }

        private void RecordCardDrawnForPity(int drawnId)
        {
            cardSeenCount[drawnId] = (cardSeenCount.TryGetValue(drawnId, out int curSeen) ? curSeen : 0) + 1;
            cardMissedDraws[drawnId] = 0;

            for (int i = 0; i < allCatalogIds.Count; i++)
            {
                int id = allCatalogIds[i];
                if (id == drawnId) continue;
                int prev = cardMissedDraws.TryGetValue(id, out int m) ? m : 0;
                if (prev < 300) cardMissedDraws[id] = prev + 1;
            }

            pityDirtyCounter++;
            if (pityDirtyCounter >= 6)
            {
                pityDirtyCounter = 0;
                SaveCardPityStats();
            }
        }

        private void LoadCardPityStats()
        {
            cardSeenCount.Clear();
            cardMissedDraws.Clear();

            string raw = PlayerPrefs.GetString(PityPrefsKey, string.Empty);
            if (string.IsNullOrEmpty(raw)) return;

            string[] entries = raw.Split(';');
            foreach (string entry in entries)
            {
                if (string.IsNullOrEmpty(entry)) continue;
                string[] parts = entry.Split(':');
                if (parts.Length >= 3
                    && int.TryParse(parts[0], out int id)
                    && int.TryParse(parts[1], out int seen)
                    && int.TryParse(parts[2], out int missed))
                {
                    cardSeenCount[id] = Mathf.Max(0, seen);
                    cardMissedDraws[id] = Mathf.Clamp(missed, 0, 300);
                }
            }
        }

        private void SaveCardPityStats()
        {
            if (allCatalogIds.Count == 0 && cardSeenCount.Count == 0 && cardMissedDraws.Count == 0) return;

            var sb = new System.Text.StringBuilder(2048);
            var keys = new HashSet<int>(cardSeenCount.Keys);
            foreach (int k in cardMissedDraws.Keys) keys.Add(k);

            foreach (int id in keys)
            {
                int seen = cardSeenCount.TryGetValue(id, out int sc) ? sc : 0;
                int missed = cardMissedDraws.TryGetValue(id, out int md) ? md : 0;
                if (seen == 0 && missed == 0) continue;
                if (sb.Length > 0) sb.Append(';');
                sb.Append(id).Append(':').Append(seen).Append(':').Append(missed);
            }

            PlayerPrefs.SetString(PityPrefsKey, sb.ToString());
            PlayerPrefs.Save();
        }

        public void StartTurn()
        {
            isEndingPlayerTurnPending = false;
            currentPhase = GamePhase.TurnStart;
            var activePlayer = isPlayerTurn ? humanPlayer : aiPlayer;
            var otherPlayer = isPlayerTurn ? aiPlayer : humanPlayer;

            if (otherPlayer.teamImmuneTurns > 0)
            {
                otherPlayer.teamImmuneTurns--;
            }

            // Fair Starting Rule: Both players skip their first-turn draw (P1 starts with 5, P2 starts with 6); P2 gets +1 temporary Mana on Turn 2 only
            bool skipTurnDraw = isSimulatorMode || (currentTurn == 1 && isPlayerTurn) || (currentTurn == 2 && !isPlayerTurn);
            activePlayer.StartTurn(currentTurn, skipTurnDraw);
            if (isDuoMode && !isSimulatorMode && DuoModeManager.Instance != null)
            {
                DuoModeManager.Instance.OnTeamTurnStart(isPlayerTurn, currentTurn);
            }
            if (isSimulatorMode)
            {
                // Sandbox guarantees full playable mana so every card cost (1..7) and active skill can be tested immediately
                activePlayer.power = Mathf.Max(20, activePlayer.power);
                activePlayer.currentMana = Mathf.Max(20, activePlayer.currentMana);
            }
            if (!isSimulatorMode && currentTurn == 2 && !isPlayerTurn)
            {
                activePlayer.currentMana += 1;
            }

            if (CombatSystem.Instance != null)
            {
                CombatSystem.Instance.TriggerStartOfTurnPassives(activePlayer, otherPlayer);
            }
            V2CardMechanicsEngine.ApplyLeaderStartOfTurn(activePlayer, otherPlayer);
            V2CardMechanicsEngine.ApplyCovenantStartOfTurn(activePlayer, otherPlayer, currentTurn);

            currentPhase = GamePhase.ActionPhase;

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.UpdateUI();
            }

            if (humanPlayer != null && aiPlayer != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.UpdateBattleBgmIntensity(
                    humanPlayer.currentHp, humanPlayer.maxHp,
                    aiPlayer.currentHp, aiPlayer.maxHp,
                    currentTurn);
            }

            if (isCoachReplayMode)
            {
                if (BattleUIManager.Instance != null)
                {
                    string sideLabel = isPlayerTurn ? $"BOTTOM: {humanPlayer.playerName}" : $"TOP: {aiPlayer.playerName}";
                    Color banColor = isPlayerTurn ? new Color(0.28f, 0.88f, 0.65f) : new Color(0.98f, 0.56f, 0.30f);
                    BattleUIManager.Instance.ShowBanner($"🎬 COACH REPLAY • Turn {currentTurn} • {sideLabel} (Mana: {activePlayer.currentMana} | Aether: {activePlayer.power})", banColor);
                }
                AICoachReplayManager.Instance?.OnTurnReady(currentTurn, isPlayerTurn);
            }
            else if (isPlayerTurn)
            {
                if (currentTurn > 1)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayTurnStart(true);
                }
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ShowBanner("YOUR TURN", new Color(0.42f, 0.94f, 0.68f), 1.10f);
                }
                if (isDuoMode && !isSimulatorMode && DuoModeManager.Instance != null)
                {
                    DuoModeManager.Instance.StartPartnerConcurrentTurn(this);
                }
                EvaluateAutoEndTurn();
            }
            else
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayTurnStart(false);
                if (isSimulatorMode)
                {
                    if (simulatorEnemyMode == 2 && aiOpponent != null)
                    {
                        aiOpponent.PlayTurn(currentTurn, activeEnvironment, EndTurn);
                    }
                    else
                    {
                        StartCoroutine(SimulatorEnemyTurnRoutine());
                    }
                }
                else
                {
                    if (isDuoMode && DuoModeManager.Instance != null)
                    {
                        DuoModeManager.Instance.StartEnemyDuoTurn(this, EndTurn);
                    }
                    else
                    {
                        if (BattleUIManager.Instance != null)
                        {
                            BattleUIManager.Instance.ShowBanner("ENEMY TURN", new Color(0.98f, 0.48f, 0.48f), 1.05f);
                        }
                        aiOpponent.PlayTurn(currentTurn, activeEnvironment, EndTurn);
                    }
                }
            }
        }

        #region Spell & Environment Mechanisms (5 Intermediary Roles + Classic)

        public List<BoardSlot> GetValidSpellEnemies(PlayerState opponent)
        {
            var list = new List<BoardSlot>();
            if (opponent == null || opponent.slots == null) return list;
            foreach (var s in opponent.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                    !s.currentMonster.IsStealthed && !V2CardMechanicsEngine.UnitHasPassiveKind(s.currentMonster, "spell_immune"))
                {
                    list.Add(s);
                }
            }
            return list;
        }

        private static bool HasEmptySlot(PlayerState p)
        {
            if (p == null || p.slots == null) return false;
            foreach (var s in p.slots)
            {
                if (s != null && !s.IsOccupied) return true;
            }
            return false;
        }

        private static bool HasCatalogMonsterInGraveyard(PlayerState p, int maxCost = 99)
        {
            if (p == null || p.graveyard == null) return false;
            foreach (var g in p.graveyard)
            {
                if (g != null && g.cardType == CardType.Monster && g.id < 9000 && g.cost <= maxCost) return true;
            }
            return false;
        }

        private static bool HasEligibleGraveCardForHand(PlayerState p)
        {
            if (p == null || p.graveyard == null) return false;
            foreach (var g in p.graveyard)
            {
                if (g != null && g.id > 0 && g.id < 9000 && (g.cardType == CardType.Monster || g.cardType == CardType.Spell))
                    return true;
            }
            return false;
        }

        private static bool HasSlotWithCostCap(List<BoardSlot> slots, int maxCost)
        {
            if (slots == null) return false;
            foreach (var s in slots)
            {
                if (s != null && s.currentMonster != null && s.currentMonster.IsAlive &&
                    (s.currentMonster.data == null || s.currentMonster.data.cost <= maxCost))
                    return true;
            }
            return false;
        }

        public bool IsSpellPlayable(PlayerState caster, PlayerState target, CardData spellCard, out string reason)
        {
            reason = string.Empty;
            if (caster == null || target == null || spellCard == null || spellCard.cardType != CardType.Spell)
            {
                reason = "Invalid spell card.";
                return false;
            }
            if (!V2CardMechanicsEngine.CanPlayerPlayAnyCard(caster, out reason))
            {
                return false;
            }
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(caster))
            {
                var cov = V2CardMechanicsEngine.GetCovenantOps(caster.activeCovenant);
                if (cov != null && cov.ban_self_spells)
                {
                    reason = $"Your active Covenant [{caster.activeCovenant.name}] forbids casting Magic Spells!";
                    return false;
                }
                if (cov != null && cov.ban_orig_spells && !caster.copiedHandCards.Contains(spellCard))
                {
                    reason = $"Your active Covenant [{caster.activeCovenant.name}] forbids casting original Spells (copied Spells only)!";
                    return false;
                }
                if (cov != null && cov.ban_spell_ge_3 > 0 && spellCard.cost >= cov.ban_spell_ge_3)
                {
                    reason = $"Your active Covenant [{caster.activeCovenant.name}] forbids casting Spells costing {cov.ban_spell_ge_3}+ Mana!";
                    return false;
                }
            }
            int effCost = caster.GetEffectiveCardCost(spellCard);
            if (effCost > caster.currentMana)
            {
                reason = $"Not enough Mana for [{spellCard.name}]! (Req: {effCost}💧, Avail: {caster.currentMana}💧)";
                return false;
            }

            SpellDatabase.NormalizeSpellMetadata(spellCard);
            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(spellCard);

            var allies = GetAliveSlots(caster);
            var validEnemies = GetValidSpellEnemies(target);
            bool hasEmpty = HasEmptySlot(caster);
            bool canAddMonsterToBoard = V2CardMechanicsEngine.CanAddMonsterToBoard(caster);

            var v2opPre = V2CardMechanicsEngine.GetSpellOps(spellCard);
            bool isReviveSpell = (v2opPre != null && (v2opPre.kind == "revive_board" || v2opPre.kind == "revive_grave"))
                || (string.IsNullOrEmpty(spellCard.v2_ops_json) && (spellCard.id == 300 || spellCard.spellType == SpellType.ReviveFromGraveyard));
            if (isReviveSpell && V2CardMechanicsEngine.IsSelfReviveBanned(caster))
            {
                reason = $"Your active Covenant [{caster.activeCovenant?.name}] forbids reviving monsters from your Graveyard!";
                return false;
            }
            bool isPureFaceSpell = (v2opPre != null && v2opPre.kind == "dmg_leader")
                || (v2opPre == null && spellCard.spellType == SpellType.DirectDamage);
            if (isPureFaceSpell && V2CardMechanicsEngine.IsFaceSpellBanned(caster))
            {
                reason = $"Your active Covenant [{caster.activeCovenant?.name}] forbids Spells that deal direct damage to the enemy Commander!";
                return false;
            }

            if (tmode == SpellTargetMode.Enemy && validEnemies.Count == 0)
            {
                reason = $"No targetable enemy monsters for [{spellCard.name}] (Night Stealth blocks targeting).";
                return false;
            }
            if (tmode == SpellTargetMode.Ally && allies.Count == 0)
            {
                reason = $"No allied monsters on the board to target with [{spellCard.name}].";
                return false;
            }
            if (tmode == SpellTargetMode.Any && allies.Count == 0 && validEnemies.Count == 0)
            {
                reason = $"No targetable monsters on the board for [{spellCard.name}].";
                return false;
            }
            if (tmode == SpellTargetMode.AllyToEmptySlot && (allies.Count == 0 || !canAddMonsterToBoard))
            {
                reason = $"[{spellCard.name}] requires at least 1 allied monster and 1 open allied slot.";
                return false;
            }

            if (string.IsNullOrEmpty(spellCard.v2_ops_json))
            {
                if (spellCard.id == 347)
                {
                    if (!hasEmpty || allies.Count == 0)
                    {
                        reason = $"[{spellCard.name}] requires an allied monster and an empty allied slot.";
                        return false;
                    }
                }
                else if (tmode == SpellTargetMode.EmptySlot && (!canAddMonsterToBoard || !HasCatalogMonsterInGraveyard(caster)))
                {
                    reason = $"[{spellCard.name}] requires an open allied slot (within board cap) and a fallen Monster in your graveyard.";
                    return false;
                }
                if (spellCard.id == 295 && (allies.Count == 0 || !canAddMonsterToBoard))
                {
                    reason = $"[{spellCard.name}] requires an allied monster to clone and an open allied slot.";
                    return false;
                }
                if (spellCard.id == 288 && caster.currentMana <= spellCard.cost)
                {
                    reason = $"[{spellCard.name}] requires extra Mana beyond its cast cost.";
                    return false;
                }
            }

            var v2op = v2opPre;
            if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
            {
                int hpCost = v2op.hp_cost > 0 ? v2op.hp_cost : v2op.self_dmg;
                if (hpCost > 0 && caster.currentHp <= hpCost)
                {
                    reason = $"[{spellCard.name}] requires more than {hpCost} Commander HP to cast safely.";
                    return false;
                }
                if ((v2op.kind == "clone_board" || v2op.kind == "doppelganger_spell" || v2op.kind == "spawn_tokens" || v2op.kind == "revive_board" || v2op.kind == "revive_grave" || v2op.kind == "mind_control") && !canAddMonsterToBoard)
                {
                    reason = $"Battlefield is full or capped by Covenant! [{spellCard.name}] requires an open slot.";
                    return false;
                }
                if (v2op.kind == "revive_board" || v2op.kind == "revive_grave")
                {
                    int revCap = v2op.cap > 0 ? v2op.cap : 99;
                    bool hasDead = HasCatalogMonsterInGraveyard(caster, revCap) || (v2op.from_enemy && HasCatalogMonsterInGraveyard(target, revCap));
                    if (!hasDead)
                    {
                        reason = $"[{spellCard.name}] requires an eligible fallen Monster in graveyard (Cost <= {revCap}).";
                        return false;
                    }
                }
                if (v2op.kind == "grave_to_hand" && !HasEligibleGraveCardForHand(caster))
                {
                    reason = $"[{spellCard.name}] requires at least 1 Monster or Spell card in your graveyard.";
                    return false;
                }
                if (v2op.req_skill && !caster.usedSkillThisTurn)
                {
                    reason = $"[{spellCard.name}] requires using an allied Monster Active Skill first this turn.";
                    return false;
                }
                if ((v2op.kind == "perm_mana" || v2op.kind == "execute_enemy") && v2op.sac && allies.Count == 0)
                {
                    reason = $"[{spellCard.name}] requires sacrificing an allied monster.";
                    return false;
                }
                if (v2op.kind == "solar_sacrifice")
                {
                    bool hasNonBar = false;
                    foreach (var a in allies)
                        if (a.currentMonster != null && !a.currentMonster.IsBarrier) { hasNonBar = true; break; }
                    if (!hasNonBar)
                    {
                        reason = $"[{spellCard.name}] requires a non-Barrier allied monster to sacrifice.";
                        return false;
                    }
                }
                if (v2op.kind == "stat_flip")
                {
                    bool hasFlippable = false;
                    foreach (var a in allies)
                        if (a.currentMonster != null && !a.currentMonster.IsBarrier && !a.currentMonster.IsAtkLocked) { hasFlippable = true; break; }
                    if (!hasFlippable)
                    {
                        reason = $"[{spellCard.name}] requires a non-Barrier allied monster on the battlefield.";
                        return false;
                    }
                }
                int costCap = v2op.cap > 0 ? v2op.cap : 99;
                if (costCap < 99)
                {
                    if ((v2op.kind == "mind_control" || v2op.kind == "dmg_single" || v2op.kind == "polymorph" || v2op.kind == "doppelganger_spell" ||
                         v2op.kind == "archive_wisdom_bounce_deck_t5_tutor" ||
                         (v2op.kind == "recall_spell" && v2op.enemy) || (v2op.kind == "clone_board" && v2op.from_enemy))
                        && !HasSlotWithCostCap(validEnemies, costCap))
                    {
                        reason = $"[{spellCard.name}] requires an enemy monster with Cost <= {costCap}.";
                        return false;
                    }
                    if (((v2op.kind == "clone_board" && !v2op.from_enemy) || (v2op.kind == "recall_spell" && !v2op.enemy))
                        && !HasSlotWithCostCap(allies, costCap))
                    {
                        reason = $"[{spellCard.name}] requires an allied monster with Cost <= {costCap}.";
                        return false;
                    }
                }
            }

            return true;
        }

        public bool CastSpell(PlayerState caster, PlayerState target, CardData spellCard)
        {
            return CastSpell(caster, target, spellCard, -1, -1, false);
        }

        public bool CastSpell(PlayerState caster, PlayerState target, CardData spellCard, int primaryTargetSlot, int secondaryTargetSlot = -1, bool primaryTargetIsAlly = false)
        {
            if (spellCard == null || spellCard.cardType != CardType.Spell) return false;

            if (!IsSpellPlayable(caster, target, spellCard, out string reason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null && !string.IsNullOrEmpty(reason))
                {
                    BattleUIManager.Instance.LogCombatMessage($"❌ {reason}");
                }
                return false;
            }
            if (primaryTargetSlot >= 0 && !V2CardMechanicsEngine.IsExplicitSpellTargetValid(caster, target, spellCard, primaryTargetSlot, out string tgtReason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (!string.IsNullOrEmpty(tgtReason))
                {
                    Debug.LogWarning($"⚠️ [CastSpell] Rejected explicit target slot {primaryTargetSlot} for [{spellCard.name}]: {tgtReason}");
                    BattleUIManager.Instance?.LogCombatMessage($"❌ {tgtReason}");
                }
                return false;
            }

            bool simKeepHand = isSimulatorMode && caster == humanPlayer;
            int effSpellCost = caster.GetEffectiveCardCost(spellCard);
            caster.currentMana -= effSpellCost;
            caster.RecordManaSpent(effSpellCost);
            caster.ConsumeCardDiscount(spellCard);
            if (!simKeepHand)
                caster.hand.Remove(spellCard);
            else
                caster.currentMana = Mathf.Max(20, caster.currentMana);
            caster.cardsPlayedThisTurn++;
            if (V2CardMechanicsEngine.IsLeaderActiveForPlayer(caster) && V2CardMechanicsEngine.HasMatchingTribeAlly(caster))
            {
                var lopsSp = V2CardMechanicsEngine.GetLeaderOps(caster.activeLeader);
                if (lopsSp != null && lopsSp.aura_spell_disc > 0)
                    caster.leaderSpellDiscUsedTurn = true;
            }
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(caster))
            {
                var cov = V2CardMechanicsEngine.GetCovenantOps(caster.activeCovenant);
                if (cov != null && cov.self_hp_extra_spell_dmg > 0)
                {
                    caster.TakeLeaderDamage(cov.self_hp_extra_spell_dmg);
                    BattleUIManager.Instance?.LogCombatMessage($"🩸 Covenant [{caster.activeCovenant.name}] drained -{cov.self_hp_extra_spell_dmg} HP for casting [{spellCard.name}]!");
                }
            }
            V2CardMechanicsEngine.OnSpellCastWorldCovenant(caster, target);
            CardData resolvedSpell = simKeepHand ? (CloneCardById(spellCard.id) ?? spellCard) : spellCard;

            if (caster == humanPlayer)
            {
                playerSpellsCastCount++;
            }

            if (MonsterCardGame.Audio.SoundManager.Instance != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance.PlaySpellCast(spellCard);
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ShowSpellBanner(spellCard, caster.playerName, caster == humanPlayer, primaryTargetSlot, primaryTargetIsAlly);
                BattleUIManager.Instance.LogCombatMessage($"🔮 [{caster.playerName}] cast Spell #{spellCard.name} ({effSpellCost}💧): {spellCard.description}", spellCard);
            }

            if (!string.IsNullOrEmpty(spellCard.v2_ops_json))
            {
                var v2Op = V2CardMechanicsEngine.GetSpellOps(spellCard);
                // V4.2 Hidden Stance Interception on Enemy Spell Cast (HS-02A Cancel, HS-03A Blast, HS-07B Deflect, HS-11A Copy, HS-16B Steal Buff)
                MonsterInstance spTgtUnit = (!primaryTargetIsAlly && primaryTargetSlot >= 0 && target != null && target.slots != null &&
                    primaryTargetSlot < target.slots.Length && target.slots[primaryTargetSlot] != null && target.slots[primaryTargetSlot].IsOccupied)
                    ? target.slots[primaryTargetSlot].currentMonster : null;
                if (V2CardMechanicsEngine.TryTriggerHiddenStances(target, caster, "spell_cast", targetUnit: spTgtUnit, spellCard: resolvedSpell, spellKind: v2Op != null ? (v2Op.kind ?? "") : ""))
                {
                    if (resolvedSpell.id < 9000) caster.graveyard.Add(resolvedSpell);
                    CheckGameOver();
                    BattleUIManager.Instance?.UpdateUI();
                    EvaluateAutoEndTurn();
                    return true;
                }
                int v2Repeats = 1;
                bool isEchoSetup = v2Op != null && v2Op.kind == "echo_next_spell";
                if (!isEchoSetup && caster.nextSpellRepeats > 0)
                {
                    v2Repeats += caster.nextSpellRepeats;
                    caster.nextSpellRepeats = 0;
                }
                var covArcCast = V2CardMechanicsEngine.IsCovenantActiveForPlayer(caster) ? V2CardMechanicsEngine.GetCovenantOps(caster.activeCovenant) : null;
                if (covArcCast != null && covArcCast.cov_all_spells_double_cast_and_disc2 > 0)
                    v2Repeats += 1;
                if (covArcCast != null && covArcCast.cov_dmg_spell_double_cast && v2Op != null &&
                    ((v2Op.kind != null && (v2Op.kind.StartsWith("dmg_") || v2Op.kind == "vuln_shot" || v2Op.kind == "contagion_shot" || v2Op.kind == "life_drain" || v2Op.kind == "corpse_explosion")) || v2Op.dmg > 0))
                {
                    v2Repeats += 1;
                    if (!V2CardMechanicsEngine.IsExtraDrawBanned(caster) && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                        caster.DrawCard();
                }
                var strippedSi = new List<MonsterInstance>();
                if (covArcCast != null && covArcCast.cov_spells_pierce_spell_immune && target != null && target.slots != null)
                {
                    foreach (var sSi in target.slots)
                        if (sSi != null && sSi.IsOccupied && sSi.currentMonster != null && sSi.currentMonster.IsAlive && sSi.currentMonster.spellImmuneGranted)
                        {
                            sSi.currentMonster.spellImmuneGranted = false;
                            strippedSi.Add(sSi.currentMonster);
                        }
                }
                bool anyV2Executed = false;
                bool strictTarget = primaryTargetSlot >= 0;
                for (int r = 0; r < v2Repeats; r++)
                {
                    if (V2CardMechanicsEngine.TryExecuteV2Spell(caster, target, spellCard, primaryTargetSlot, strictTarget, secondaryTargetSlot))
                        anyV2Executed = true;
                }
                foreach (var mSi in strippedSi)
                    if (mSi != null && mSi.IsAlive) mSi.spellImmuneGranted = true;
                if (anyV2Executed && covArcCast != null)
                {
                    if (covArcCast.self_spell_weakens_weakest_ally_1atk > 0 && caster.slots != null)
                    {
                        MonsterInstance wAl = null;
                        foreach (var sw in caster.slots)
                            if (sw != null && sw.IsOccupied && sw.currentMonster != null && sw.currentMonster.IsAlive && !sw.currentMonster.IsBarrier &&
                                (sw.currentMonster.baseAtk + sw.currentMonster.bonusAtk) > 1 &&
                                (wAl == null || (sw.currentMonster.baseAtk + sw.currentMonster.bonusAtk) < (wAl.baseAtk + wAl.bonusAtk)))
                                wAl = sw.currentMonster;
                        if (wAl != null) wAl.bonusAtk -= covArcCast.self_spell_weakens_weakest_ally_1atk;
                    }
                    if (covArcCast.self_board_2_dmg_on_spell > 0 && caster.slots != null)
                        foreach (var sa in caster.slots)
                            if (sa != null && sa.IsOccupied && sa.currentMonster != null && sa.currentMonster.IsAlive)
                                sa.currentMonster.TakeDamage(covArcCast.self_board_2_dmg_on_spell);
                    if (covArcCast.cov_every_2_spells_ping_strongest_6 > 0 && caster.spellsPlayedThisTurn % 2 == 0 && target != null && target.slots != null)
                    {
                        MonsterInstance stE = null;
                        foreach (var se in target.slots)
                            if (se != null && se.IsOccupied && se.currentMonster != null && se.currentMonster.IsAlive &&
                                (stE == null || (se.currentMonster.baseAtk + se.currentMonster.bonusAtk + se.currentMonster.currentDef) > (stE.baseAtk + stE.bonusAtk + stE.currentDef)))
                                stE = se.currentMonster;
                        stE?.TakeDamage(covArcCast.cov_every_2_spells_ping_strongest_6);
                    }
                    if (covArcCast.cov_spell_play_draw1_cap2 > 0 && caster.spellsPlayedThisTurn <= covArcCast.cov_spell_play_draw1_cap2 &&
                        !V2CardMechanicsEngine.IsExtraDrawBanned(caster) && caster.denyDrawSacTurns <= 0)
                        caster.DrawCard();
                    if (covArcCast.cov_spells_plus50pct_and_aoe4 > 0 && target != null && target.slots != null)
                        foreach (var se4 in target.slots)
                            if (se4 != null && se4.IsOccupied && se4.currentMonster != null && se4.currentMonster.IsAlive)
                                se4.currentMonster.TakeDamage(covArcCast.cov_spells_plus50pct_and_aoe4);
                }
                if (!isEchoSetup) caster.nextSpellBonusPower = 0;
                if (anyV2Executed)
                {
                    if (resolvedSpell.id < 9000)
                    {
                        caster.graveyard.Add(resolvedSpell);
                    }
                    V2CardMechanicsEngine.AdvanceBoardEvolution(caster, target, "any_spells_cast", 1);
                    V2CardMechanicsEngine.AdvanceBoardEvolution(target, caster, "any_spells_cast", 1);
                    V2CardMechanicsEngine.AdvanceBoardEvolution(target, caster, "opp_spells_cast", 1);
                    CheckGameOver();
                    if (BattleUIManager.Instance != null)
                    {
                        BattleUIManager.Instance.UpdateUI();
                    }
                    EvaluateAutoEndTurn();
                    return true;
                }
            }
            if (resolvedSpell.id < 9000)
            {
                caster.graveyard.Add(resolvedSpell);
            }

            int valBonus = 0;
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(caster))
            {
                var covSp = V2CardMechanicsEngine.GetCovenantOps(caster.activeCovenant);
                if (covSp != null && covSp.rew_spell_power > 0) valBonus += covSp.rew_spell_power;
            }
            valBonus += V2CardMechanicsEngine.GetWorldSpellPowerBonus();
            // Pure-Positive Environment Rule: Environments have ZERO effect on Spells!

            int repeats = 1;
            if (caster.nextSpellRepeats > 0)
            {
                repeats += caster.nextSpellRepeats;
                caster.nextSpellRepeats = 0;
            }
            var enemiesNow = GetAliveSlots(target);
            foreach (var s in caster.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null)
                {
                    var bm = s.currentMonster;
                    if (bm.HasPassiveSubstr("Arcane Echo") != null) bm.bonusAtk += 3;
                    if (bm.HasPassiveSubstr("Rune Claw") != null) bm.bonusAtk += 2;
                    if (bm.HasPassiveSubstr("Runic Carapace") != null)
                    {
                        bm.bonusAtk += 1;
                        bm.AddBonusDef(2);
                    }
                    if (bm.HasPassiveSubstr("Arcane Overflow") != null) valBonus += 8;
                    if (bm.HasPassiveSubstr("Scroll Conduit") != null) valBonus += 3;
                    if (bm.HasPassiveSubstr("Luminous Tome") != null)
                    {
                        caster.HealLeader(4, target);
                        valBonus += 3;
                    }
                    if (bm.HasPassiveSubstr("Stormcaller Halo") != null && enemiesNow.Count > 0)
                    {
                        var pk = enemiesNow[UnityEngine.Random.Range(0, enemiesNow.Count)];
                        if (pk != null && pk.IsOccupied && CombatSystem.Instance != null)
                        {
                            CombatSystem.Instance.DealSpellOrSkillDamage(pk.slotIndex, pk.currentMonster, 3, bm, target, caster, false, true, true, false);
                        }
                    }
                    if (bm.HasPassiveSubstr("Spell Multiplier") != null && repeats == 1 && UnityEngine.Random.value < 0.50f)
                    {
                        repeats = 2;
                    }
                    if (bm.HasPassiveSubstr("Mana Recovery") != null) caster.currentMana += 1;
                }
            }

            for (int rep = 0; rep < repeats; rep++)
            {
                int legacyVal = Mathf.Max(10, spellCard.spellPower + valBonus);
                ExecuteSingleSpellEffect(caster, target, spellCard, valBonus, legacyVal, primaryTargetSlot, secondaryTargetSlot, primaryTargetIsAlly);
            }

            CommanderSpiritEffects.OnSpellCast(caster, target);
            CheckGameOver();
            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.UpdateUI();
            }
            EvaluateAutoEndTurn();
            return true;
        }

        private List<BoardSlot> GetAliveSlots(PlayerState p)
        {
            var list = new List<BoardSlot>();
            if (p == null || p.slots == null) return list;
            foreach (var s in p.slots)
            {
                if (s != null && s.IsOccupied) list.Add(s);
            }
            return list;
        }

        public int PickSpellEnemySlot(PlayerState caster, PlayerState target, int spellId, int valBonus = 0)
        {
            var valid = GetValidSpellEnemies(target);
            if (valid.Count == 0) return -1;
            if (valid.Count == 1) return valid[0].slotIndex;

            if (spellId == 255)
            {
                BoardSlot bestKill = null;
                int bestKillScore = int.MinValue;
                foreach (var e in valid)
                {
                    if (e.currentMonster.currentDef <= 15)
                    {
                        int sc = e.currentMonster.baseAtk + e.currentMonster.bonusAtk + (e.currentMonster.data != null ? e.currentMonster.data.cost : 1) * 3;
                        if (sc > bestKillScore) { bestKillScore = sc; bestKill = e; }
                    }
                }
                if (bestKill != null) return bestKill.slotIndex;
            }
            else if (spellId == 259)
            {
                BoardSlot bestDamaged = null;
                int bestDmgScore = int.MinValue;
                foreach (var e in valid)
                {
                    if (e.currentMonster.currentDef < e.currentMonster.baseDef)
                    {
                        int sc = e.currentMonster.baseAtk + e.currentMonster.bonusAtk + (e.currentMonster.data != null ? e.currentMonster.data.cost : 1) * 2;
                        if (sc > bestDmgScore) { bestDmgScore = sc; bestDamaged = e; }
                    }
                }
                if (bestDamaged != null) return bestDamaged.slotIndex;
            }
            else if (spellId == 257)
            {
                BoardSlot bestChain = null;
                int bestChainScore = int.MinValue;
                foreach (var e in valid)
                {
                    int sc = (e.slotIndex > 0 && e.slotIndex < 5 ? 1 : 0) + e.currentMonster.baseAtk + e.currentMonster.bonusAtk + (e.currentMonster.data != null ? e.currentMonster.data.cost : 1) * 2;
                    if (sc > bestChainScore) { bestChainScore = sc; bestChain = e; }
                }
                if (bestChain != null) return bestChain.slotIndex;
            }
            else if (spellId == 265)
            {
                BoardSlot bestBuffed = null;
                int bestBuffScore = int.MinValue;
                foreach (var e in valid)
                {
                    int sc = Mathf.Max(0, e.currentMonster.bonusAtk) * 3 + Mathf.Max(0, e.currentMonster.tempTurnAtk) * 2 + e.currentMonster.baseAtk;
                    if (sc > bestBuffScore) { bestBuffScore = sc; bestBuffed = e; }
                }
                if (bestBuffed != null) return bestBuffed.slotIndex;
            }
            else if (spellId == 290)
            {
                BoardSlot bestSilence = null;
                int bestSilenceScore = int.MinValue;
                foreach (var e in valid)
                {
                    int pCnt = e.currentMonster.passives != null ? e.currentMonster.passives.Count : 0;
                    int aCnt = e.currentMonster.actives != null ? e.currentMonster.actives.Count : 0;
                    int sc = (e.currentMonster.bubbleShield ? 15 : 0) + pCnt * 8 + aCnt * 10 + e.currentMonster.baseAtk;
                    if (sc > bestSilenceScore) { bestSilenceScore = sc; bestSilence = e; }
                }
                if (bestSilence != null) return bestSilence.slotIndex;
            }

            BoardSlot best = valid[0];
            int bestScore = int.MinValue;
            foreach (var e in valid)
            {
                bool blockedOpp = caster != null && caster.slots != null && e.slotIndex < caster.slots.Length && caster.slots[e.slotIndex] != null && caster.slots[e.slotIndex].IsOccupied;
                int cost = e.currentMonster.data != null ? e.currentMonster.data.cost : 1;
                int sc = e.currentMonster.baseAtk + e.currentMonster.bonusAtk + e.currentMonster.tempTurnAtk + cost * 2 + (blockedOpp ? 6 : 0);
                if (sc > bestScore) { bestScore = sc; best = e; }
            }
            return best.slotIndex;
        }

        public int PickSpellAllySlot(PlayerState caster, PlayerState target, int spellId)
        {
            var allies = GetAliveSlots(caster);
            if (allies.Count == 0) return -1;
            if (allies.Count == 1) return allies[0].slotIndex;

            if (spellId == 245)
            {
                BoardSlot cheapest = allies[0];
                int minVal = int.MaxValue;
                foreach (var a in allies)
                {
                    int c = a.currentMonster.data != null ? a.currentMonster.data.cost : 1;
                    int v = c * 5 + a.currentMonster.baseAtk + a.currentMonster.currentDef;
                    if (v < minVal) { minVal = v; cheapest = a; }
                }
                return cheapest.slotIndex;
            }
            if (spellId == 271)
            {
                BoardSlot bestDeb = null;
                int bestDebScore = int.MinValue;
                foreach (var a in allies)
                {
                    var m = a.currentMonster;
                    if (m.burnDmg > 0 || m.poisonDmg > 0 || m.frozenTurns > 0 || m.weakenedTurns > 0 || m.silencedTurns > 0)
                    {
                        int sc = m.baseAtk + m.bonusAtk + m.currentDef;
                        if (sc > bestDebScore) { bestDebScore = sc; bestDeb = a; }
                    }
                }
                if (bestDeb != null) return bestDeb.slotIndex;
                BoardSlot mostWounded = allies[0];
                int minDiff = int.MaxValue;
                foreach (var a in allies)
                {
                    int diff = a.currentMonster.currentDef - a.currentMonster.baseDef;
                    if (diff < minDiff) { minDiff = diff; mostWounded = a; }
                }
                return mostWounded.slotIndex;
            }
            if (spellId == 272)
            {
                BoardSlot bestFrz = null;
                int bestFrzScore = int.MinValue;
                foreach (var a in allies)
                {
                    var m = a.currentMonster;
                    if (m.frozenTurns > 0 || !m.canAttack)
                    {
                        int sc = m.baseAtk + m.bonusAtk + m.tempTurnAtk;
                        if (sc > bestFrzScore) { bestFrzScore = sc; bestFrz = a; }
                    }
                }
                if (bestFrz != null) return bestFrz.slotIndex;
            }
            if (spellId == 270 || spellId == 279)
            {
                BoardSlot bestUnshielded = null;
                int bestSc = int.MinValue;
                foreach (var a in allies)
                {
                    if (!a.currentMonster.bubbleShield)
                    {
                        int sc = a.currentMonster.baseAtk + a.currentMonster.bonusAtk + (a.currentMonster.data != null ? a.currentMonster.data.cost : 1) * 3;
                        if (sc > bestSc) { bestSc = sc; bestUnshielded = a; }
                    }
                }
                if (bestUnshielded != null) return bestUnshielded.slotIndex;
            }
            if (spellId == 283)
            {
                BoardSlot bestSiphon = allies[0];
                int bestKey = int.MinValue;
                foreach (var a in allies)
                {
                    bool open = target == null || target.slots == null || target.slots[a.slotIndex] == null || !target.slots[a.slotIndex].IsOccupied;
                    int sc = (open ? 10000 : 0) + a.currentMonster.currentDef;
                    if (sc > bestKey) { bestKey = sc; bestSiphon = a; }
                }
                return bestSiphon.slotIndex;
            }
            if (spellId == 284 || spellId == 285)
            {
                BoardSlot bestSkilled = null;
                int bestSkScore = int.MinValue;
                foreach (var a in allies)
                {
                    var m = a.currentMonster;
                    if (m.silencedTurns <= 0 && m.actives != null && m.actives.Count > 0)
                    {
                        int sc = m.actives.Count * 20 + (m.data != null ? m.data.cost : 1) * 3;
                        if (sc > bestSkScore) { bestSkScore = sc; bestSkilled = a; }
                    }
                }
                if (bestSkilled != null) return bestSkilled.slotIndex;
            }
            if (spellId == 287)
            {
                BoardSlot weakest = allies[0];
                int minAtkKey = int.MaxValue;
                foreach (var a in allies)
                {
                    int key = (a.currentMonster.canAttack ? 0 : 10000) + a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                    if (key < minAtkKey) { minAtkKey = key; weakest = a; }
                }
                return weakest.slotIndex;
            }
            if (spellId == 293 && activeEnvironment != null)
            {
                BoardSlot bestEnv = null;
                int bestEnvAtk = int.MinValue;
                foreach (var a in allies)
                {
                    if (a.currentMonster.data != null && EnvironmentCardData.AreSameElement(a.currentMonster.data.element, activeEnvironment.buffedElement))
                    {
                        int sc = a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                        if (sc > bestEnvAtk) { bestEnvAtk = sc; bestEnv = a; }
                    }
                }
                if (bestEnv != null) return bestEnv.slotIndex;
            }
            if (spellId == 295)
            {
                BoardSlot bestClone = allies[0];
                int bestCloneSc = int.MinValue;
                foreach (var a in allies)
                {
                    int c = a.currentMonster.data != null ? a.currentMonster.data.cost : 1;
                    int sc = c * 4 + a.currentMonster.baseAtk + a.currentMonster.currentDef;
                    if (sc > bestCloneSc) { bestCloneSc = sc; bestClone = a; }
                }
                return bestClone.slotIndex;
            }
            if (spellId == 298)
            {
                BoardSlot bestTribe = allies[0];
                int bestTribeSc = int.MinValue;
                foreach (var a in allies)
                {
                    int same = 0;
                    string tr = a.currentMonster.data != null ? a.currentMonster.data.tribe : "";
                    foreach (var x in allies)
                    {
                        if (x != a && x.currentMonster.data != null && string.Equals(x.currentMonster.data.tribe, tr, StringComparison.OrdinalIgnoreCase))
                            same++;
                    }
                    int sc = same * 1000 + a.currentMonster.baseAtk + a.currentMonster.currentDef;
                    if (sc > bestTribeSc) { bestTribeSc = sc; bestTribe = a; }
                }
                return bestTribe.slotIndex;
            }
            if (spellId == 269 || spellId == 273 || spellId == 292)
            {
                BoardSlot bestAtk = allies[0];
                int bestKey = int.MinValue;
                foreach (var a in allies)
                {
                    bool open = target == null || target.slots == null || target.slots[a.slotIndex] == null || !target.slots[a.slotIndex].IsOccupied;
                    int sc = (a.currentMonster.canAttack ? 100000 : 0) + (open ? 10000 : 0) + a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                    if (sc > bestKey) { bestKey = sc; bestAtk = a; }
                }
                return bestAtk.slotIndex;
            }

            BoardSlot fallback = allies[0];
            int bestFbSc = int.MinValue;
            foreach (var a in allies)
            {
                int c = a.currentMonster.data != null ? a.currentMonster.data.cost : 1;
                int sc = a.currentMonster.baseAtk + a.currentMonster.bonusAtk + c * 2;
                if (sc > bestFbSc) { bestFbSc = sc; fallback = a; }
            }
            return fallback.slotIndex;
        }

        private BoardSlot ResolveTargetEnemySlot(PlayerState caster, PlayerState target, int spellId, int valBonus, int explicitSlot)
        {
            if (explicitSlot >= 0 && explicitSlot < 6 && target != null && target.slots[explicitSlot] != null)
            {
                var slot = target.slots[explicitSlot];
                if (slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.HasPassiveSubstr("Night Stealth") == null)
                    return slot;
            }
            int picked = PickSpellEnemySlot(caster, target, spellId, valBonus);
            return (picked >= 0 && picked < 6 && target != null) ? target.slots[picked] : null;
        }

        private BoardSlot ResolveTargetAllySlot(PlayerState caster, PlayerState target, int spellId, int explicitSlot)
        {
            if (explicitSlot >= 0 && explicitSlot < 6 && caster != null && caster.slots[explicitSlot] != null && caster.slots[explicitSlot].IsOccupied)
            {
                return caster.slots[explicitSlot];
            }
            int picked = PickSpellAllySlot(caster, target, spellId);
            return (picked >= 0 && picked < 6 && caster != null) ? caster.slots[picked] : null;
        }

        private void DealSpellToMonster(BoardSlot targetSlot, int dmg, PlayerState targetPlayer, PlayerState caster, bool ignoreImmunity, bool isSingleSpell)
        {
            if (targetSlot == null || !targetSlot.IsOccupied || targetSlot.currentMonster == null) return;
            CombatSystem.Instance?.DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, dmg, null, targetPlayer, caster, ignoreImmunity, true, true, isSingleSpell);
        }

        private void ShowMonsterDamageVfx(BoardSlot targetSlot, int dmg, bool isPlayerSlot)
        {
            if (targetSlot == null || BattleUIManager.Instance == null) return;
            var slotView = BattleUIManager.Instance.GetSlotView(targetSlot.slotIndex, isPlayerSlot);
            if (slotView != null)
            {
                BattleUIManager.Instance.TriggerHitShake(slotView.transform, Color.red);
                BattleUIManager.Instance.SpawnDamageNumber(slotView.transform.position, dmg, false);
            }
        }

        private void DealLeaderSpellDamage(PlayerState target, int dmg)
        {
            if (target == null || dmg <= 0) return;
            var caster = (target == aiPlayer) ? humanPlayer : aiPlayer;
            if (V2CardMechanicsEngine.IsFaceSpellBanned(caster))
            {
                BattleUIManager.Instance?.LogCombatMessage($"🛡️ Covenant [{caster.activeCovenant.name}] blocked {dmg} direct spell damage to enemy Commander!");
                return;
            }
            target.TakeLeaderDamage(dmg);
            if (BattleUIManager.Instance != null)
            {
                var leaderTransform = BattleUIManager.Instance.GetLeaderTransform(target == humanPlayer);
                if (leaderTransform != null)
                {
                    BattleUIManager.Instance.TriggerHitShake(leaderTransform, Color.red);
                    BattleUIManager.Instance.SpawnDamageNumber(leaderTransform.position, dmg, true);
                }
                BattleUIManager.Instance.ShakeScreen();
            }
        }

        private static int FindFirstEmptySlot(PlayerState p)
        {
            if (p == null || p.slots == null) return -1;
            for (int i = 0; i < 6; i++)
            {
                if (p.slots[i] != null && !p.slots[i].IsOccupied && !p.IsSlotLocked(i)) return i;
            }
            return -1;
        }

        private static int FindPreferredReviveEmptySlot(PlayerState caster, PlayerState opp)
        {
            if (caster == null || caster.slots == null) return -1;
            int[] attackSlots = new[] { 0, 1, 4, 5 };
            foreach (int i in attackSlots)
            {
                if (caster.slots[i] != null && !caster.slots[i].IsOccupied && !caster.IsSlotLocked(i) &&
                    (opp == null || opp.slots == null || opp.slots[i] == null || !opp.slots[i].IsOccupied))
                {
                    return i;
                }
            }
            return FindFirstEmptySlot(caster);
        }

        private void ExecuteSingleSpellEffect(PlayerState caster, PlayerState target, CardData spellCard, int valBonus, int legacyVal, int explicitSlot, int explicitSecondarySlot, bool explicitIsAlly)
        {
            var allies = GetAliveSlots(caster);
            var enemiesAll = GetAliveSlots(target);
            var validEnemies = GetValidSpellEnemies(target);
            int cid = spellCard.id;

            if (cid >= 241 && cid <= 440)
            {
                switch (cid)
                {
                    // --- Resource & Ramp Spells (#241 - #252) ---
                    case 241:
                    caster.currentHp = Mathf.Max(1, caster.currentHp - 10);
                    caster.power += 1;
                    break;

                case 242:
                    caster.currentMana += 2;
                    break;

                case 243:
                    caster.DrawCard();
                    caster.shield += 10 + valBonus;
                    break;

                case 244:
                    caster.DrawCard();
                    caster.DrawCard();
                    caster.shield += 5;
                    break;

                case 245:
                {
                    var al = ResolveTargetAllySlot(caster, target, 245, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        CombatSystem.Instance?.HandleMonsterDeath(caster, target, al.slotIndex, al.currentMonster, null);
                        caster.power += 1;
                        caster.currentMana += 1;
                    }
                    break;
                }

                case 246:
                    if (caster.currentHp > 30)
                    {
                        caster.currentHp -= 30;
                        caster.DrawCard();
                        caster.currentMana += 1;
                    }
                    break;

                case 247:
                    if (target.power > 1) target.power = Mathf.Max(1, target.power - 1);
                    DealLeaderSpellDamage(target, 3 + valBonus);
                    break;

                case 248:
                {
                    CardData pick = null;
                    foreach (var g in caster.graveyard)
                    {
                        if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                        {
                            if (pick == null || g.cost < pick.cost) pick = g;
                        }
                    }
                    if (pick != null)
                    {
                        caster.graveyard.Remove(pick);
                        int cur = caster.discountedCardIds.TryGetValue(pick.id, out int ch) ? ch : 0;
                        caster.discountedCardIds[pick.id] = cur + 1;
                        caster.AddCardToHandWithBurnLimit(pick);
                        caster.onCardDrawnToHand?.Invoke(caster, pick);
                    }
                    break;
                }

                case 249:
                {
                    CardData best = null;
                    foreach (var g in caster.graveyard)
                    {
                        if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                        {
                            if (best == null || g.cost > best.cost) best = g;
                        }
                    }
                    if (best != null)
                    {
                        caster.graveyard.Remove(best);
                        caster.AddCardToHandWithBurnLimit(best);
                        caster.onCardDrawnToHand?.Invoke(caster, best);
                    }
                    caster.HealLeader(20 + valBonus, target);
                    break;
                }

                case 250:
                    caster.currentMana += 2;
                    caster.DrawCard();
                    if (caster.hand.Count >= 5)
                    {
                        caster.HealLeader(15 + valBonus, target);
                    }
                    break;

                case 251:
                {
                    int gyM = 0;
                    foreach (var g in caster.graveyard)
                    {
                        if (g != null && g.cardType == CardType.Monster && g.id < 9000) gyM++;
                    }
                    DealLeaderSpellDamage(target, Mathf.Min(35, gyM * 5) + valBonus);
                    break;
                }

                case 252:
                    caster.hasSacrificedThisTurn = false;
                    caster.currentMana += 1;
                    caster.shield += 8;
                    break;

                // --- Damage & Removal Spells (#253 - #266) ---
                case 253:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 253, valBonus, explicitSlot);
                    DealSpellToMonster(t, 10 + valBonus, target, caster, false, true);
                    break;
                }

                case 254:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 254, valBonus, explicitSlot);
                    DealSpellToMonster(t, 12 + valBonus, target, caster, true, true);
                    break;
                }

                case 255:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 255, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        if (t.currentMonster.currentDef <= 15)
                        {
                            t.currentMonster.bubbleShield = false;
                            DealSpellToMonster(t, 9999, target, caster, true, true);
                        }
                        else
                        {
                            DealSpellToMonster(t, 14 + valBonus, target, caster, false, true);
                        }
                    }
                    break;
                }

                case 256:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 256, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int dmg = 20 + valBonus;
                        int over = Mathf.Max(0, dmg - t.currentMonster.currentDef);
                        DealSpellToMonster(t, dmg, target, caster, false, true);
                        if (over > 0) DealLeaderSpellDamage(target, over);
                    }
                    break;
                }

                case 257:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 257, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int idx = t.slotIndex;
                        DealSpellToMonster(t, 18 + valBonus, target, caster, false, true);
                        foreach (int adj in new[] { idx - 1, idx + 1 })
                        {
                            if (adj >= 0 && adj < 6 && target.slots[adj] != null && target.slots[adj].IsOccupied)
                            {
                                DealSpellToMonster(target.slots[adj], 9 + valBonus / 2, target, caster, false, false);
                            }
                        }
                    }
                    break;
                }

                case 258:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 258, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        var tm = t.currentMonster;
                        tm.bubbleShield = false;
                        int cut = 42 + valBonus;
                        if (tm.currentDef <= cut)
                        {
                            tm.currentDef = 0;
                            ShowMonsterDamageVfx(t, cut, target == humanPlayer);
                            CombatSystem.Instance?.HandleMonsterDeath(target, caster, t.slotIndex, tm, null);
                        }
                        else
                        {
                            DealSpellToMonster(t, cut, target, caster, true, true);
                        }
                    }
                    break;
                }

                case 259:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 259, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int dmg = (t.currentMonster.currentDef < t.currentMonster.baseDef ? 28 : 12) + valBonus;
                        DealSpellToMonster(t, dmg, target, caster, false, true);
                    }
                    break;
                }

                case 260:
                    if (enemiesAll.Count > 0)
                    {
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) DealSpellToMonster(es, 14 + valBonus, target, caster, false, false);
                        }
                    }
                    else
                    {
                        DealLeaderSpellDamage(target, 18 + valBonus);
                    }
                    break;

                case 261:
                    foreach (var es in enemiesAll)
                    {
                        if (es.IsOccupied && es.currentMonster.data != null && es.currentMonster.data.cost >= 4)
                        {
                            DealSpellToMonster(es, 24 + valBonus, target, caster, false, false);
                        }
                    }
                    break;

                case 262:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 262, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int dmg = (t.currentMonster.GetEffectiveAtk(activeEnvironment, target) / 2) + 10 + valBonus;
                        DealSpellToMonster(t, dmg, target, caster, false, true);
                    }
                    break;
                }

                case 263:
                    DealLeaderSpellDamage(target, 30 + valBonus);
                    break;

                case 264:
                {
                    int kBefore = enemiesAll.Count;
                    foreach (var es in enemiesAll)
                    {
                        if (es.IsOccupied) DealSpellToMonster(es, 20 + valBonus, target, caster, false, false);
                    }
                    int slain = Mathf.Max(0, kBefore - GetAliveSlots(target).Count);
                    if (slain > 0) caster.HealLeader(slain * 4, target);
                    break;
                }

                case 265:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 265, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        t.currentMonster.bonusAtk = Mathf.Min(0, t.currentMonster.bonusAtk);
                        t.currentMonster.tempTurnAtk = Mathf.Min(0, t.currentMonster.tempTurnAtk);
                        DealSpellToMonster(t, 11 + valBonus, target, caster, false, true);
                    }
                    break;
                }

                case 266:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 266, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int atkSum = 0;
                        foreach (var al in allies) atkSum += al.currentMonster.GetEffectiveAtk(activeEnvironment, caster);
                        int dmg = 10 + Mathf.RoundToInt(atkSum * 0.35f) + valBonus;
                        DealSpellToMonster(t, dmg, target, caster, false, true);
                    }
                    break;
                }

                // --- Buff, Shield & Relocation Spells (#267 - #280) ---
                case 267:
                {
                    var empSlots = new List<int>();
                    var unblockedEmp = new List<int>();
                    for (int i = 0; i < 6; i++)
                    {
                        if (caster.slots[i] != null && !caster.slots[i].IsOccupied)
                        {
                            empSlots.Add(i);
                            if (target.slots[i] == null || !target.slots[i].IsOccupied) unblockedEmp.Add(i);
                        }
                    }

                    BoardSlot alSlot = null;
                    if (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && caster.slots[explicitSlot].IsOccupied)
                    {
                        alSlot = caster.slots[explicitSlot];
                    }
                    else if (explicitSecondarySlot >= 0 && explicitSecondarySlot < 6 && caster.slots[explicitSecondarySlot] != null && caster.slots[explicitSecondarySlot].IsOccupied)
                    {
                        caster.slots[explicitSecondarySlot].currentMonster.AddBonusDef(6 + valBonus / 2);
                        break;
                    }
                    else if (allies.Count > 0 && empSlots.Count > 0)
                    {
                        alSlot = allies[0];
                        int bestKey = int.MinValue;
                        foreach (var a in allies)
                        {
                            bool blocked = target.slots[a.slotIndex] != null && target.slots[a.slotIndex].IsOccupied;
                            int wantMove = (a.currentMonster.canAttack && blocked && unblockedEmp.Count > 0) ? 10000 : 0;
                            int sc = wantMove + a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                            if (sc > bestKey) { bestKey = sc; alSlot = a; }
                        }
                    }

                    if (alSlot != null && empSlots.Count > 0)
                    {
                        var al = alSlot.currentMonster;
                        int dst = (explicitSecondarySlot >= 0 && explicitSecondarySlot < 6 && caster.slots[explicitSecondarySlot] != null && !caster.slots[explicitSecondarySlot].IsOccupied)
                            ? explicitSecondarySlot
                            : ((unblockedEmp.Count > 0 && (al.canAttack || al.currentDef > 12)) ? unblockedEmp[0] : empSlots[0]);
                        alSlot.ClearSlot();
                        caster.slots[dst].PlaceMonster(al);
                        al.AddBonusDef(6 + valBonus / 2);
                    }
                    break;
                }

                case 268:
                {
                    var al = ResolveTargetAllySlot(caster, target, 268, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.bonusAtk += 6 + valBonus / 2;
                        al.currentMonster.AddBonusDef(6 + valBonus / 2);
                    }
                    break;
                }

                case 269:
                {
                    var al = ResolveTargetAllySlot(caster, target, 269, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.ApplyPermBuff(12 + valBonus, 0);
                        al.currentMonster.AddBonusDef(3);
                    }
                    break;
                }

                case 270:
                {
                    var al = ResolveTargetAllySlot(caster, target, 270, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.bubbleShield = true;
                        al.currentMonster.AddBonusDef(4 + valBonus / 2);
                    }
                    break;
                }

                case 271:
                {
                    var al = ResolveTargetAllySlot(caster, target, 271, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        var m = al.currentMonster;
                        m.burnDmg = 0; m.poisonDmg = 0; m.frozenTurns = 0; m.weakenedTurns = 0; m.silencedTurns = 0;
                        m.HealDefense(14 + valBonus);
                    }
                    break;
                }

                case 272:
                {
                    var al = ResolveTargetAllySlot(caster, target, 272, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.frozenTurns = 0;
                        al.currentMonster.canAttack = true;
                        al.currentMonster.ApplyPermBuff(3 + valBonus / 2, 0);
                    }
                    break;
                }

                case 273:
                {
                    var al = ResolveTargetAllySlot(caster, target, 273, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.doubleStrike = true;
                        al.currentMonster.canAttack = true;
                        al.currentMonster.ApplyPermBuff(4 + valBonus / 2, 0);
                    }
                    break;
                }

                case 274:
                {
                    var al = ResolveTargetAllySlot(caster, target, 274, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.AddBonusDef(18 + valBonus);
                    }
                    break;
                }

                case 275:
                    foreach (var al in allies)
                    {
                        al.currentMonster.bonusAtk += 4 + valBonus / 3;
                        al.currentMonster.AddBonusDef(4 + valBonus / 3);
                    }
                    break;

                case 276:
                    caster.HealLeader(35 + valBonus, target);
                    caster.shield += 15;
                    caster.DrawCard();
                    break;

                case 277:
                    foreach (var al in allies)
                    {
                        var m = al.currentMonster;
                        m.burnDmg = 0; m.poisonDmg = 0; m.frozenTurns = 0; m.weakenedTurns = 0; m.silencedTurns = 0;
                        m.AddBonusDef(6 + valBonus / 2);
                    }
                    break;

                case 278:
                    caster.shield += 35 + valBonus;
                    caster.DrawCard();
                    break;

                case 279:
                {
                    var al = ResolveTargetAllySlot(caster, target, 279, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        var m = al.currentMonster;
                        m.currentDef = Mathf.Max(m.currentDef, m.baseDef);
                        m.bonusAtk += 8 + valBonus;
                        m.bubbleShield = true;
                    }
                    break;
                }

                case 280:
                {
                    var al = ResolveTargetAllySlot(caster, target, 280, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        int gain = Mathf.Clamp(al.currentMonster.currentDef, 1, 60);
                        al.currentMonster.AddBonusDef(gain);
                        caster.HealLeader(Mathf.Min(45, gain), target);
                    }
                    break;
                }

                // --- Utility & Skill Combo Spells (#281 - #292) ---
                case 281:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 281, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        t.currentMonster.baseAtk = Mathf.Max(0, t.currentMonster.baseAtk - 10);
                    }
                    caster.HealLeader(22 + valBonus, target);
                    break;
                }

                case 282:
                {
                    MonsterInstance tgt = null;
                    if (explicitSlot >= 0 && explicitSlot < 6)
                    {
                        var pool = explicitIsAlly ? caster.slots[explicitSlot] : target.slots[explicitSlot];
                        if (pool != null && pool.IsOccupied && pool.currentMonster != null &&
                            (explicitIsAlly || pool.currentMonster.HasPassiveSubstr("Night Stealth") == null))
                        {
                            tgt = pool.currentMonster;
                        }
                    }
                    if (tgt == null)
                    {
                        MonsterInstance bestAl = null;
                        int bestAlScore = int.MinValue;
                        foreach (var a in allies)
                        {
                            int sc = a.currentMonster.currentDef - (a.currentMonster.baseAtk + a.currentMonster.bonusAtk);
                            if (sc > bestAlScore) { bestAlScore = sc; bestAl = a.currentMonster; }
                        }
                        MonsterInstance bestEn = null;
                        int bestEnScore = int.MinValue;
                        foreach (var e in validEnemies)
                        {
                            int sc = (e.currentMonster.baseAtk + e.currentMonster.bonusAtk) - e.currentMonster.currentDef;
                            if (sc > bestEnScore) { bestEnScore = sc; bestEn = e.currentMonster; }
                        }
                        if (bestAl != null && (bestEn == null || bestAlScore >= bestEnScore)) tgt = bestAl;
                        else tgt = bestEn;
                    }
                    if (tgt != null)
                    {
                        int totAtk = Mathf.Max(1, tgt.baseAtk + tgt.bonusAtk);
                        int totDef = Mathf.Max(1, tgt.currentDef);
                        tgt.baseAtk = totDef;
                        tgt.bonusAtk = 0;
                        tgt.baseDef = totAtk;
                        tgt.currentDef = totAtk;
                    }
                    break;
                }

                case 283:
                {
                    var al = ResolveTargetAllySlot(caster, target, 283, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        int taken = Mathf.Max(0, al.currentMonster.currentDef - Mathf.Max(6, al.currentMonster.currentDef / 2));
                        if (taken > 0)
                        {
                            al.currentMonster.currentDef -= taken;
                            al.currentMonster.bonusAtk += Mathf.RoundToInt(taken * 1.5f) + valBonus / 2;
                        }
                    }
                    break;
                }

                case 284:
                {
                    var al = ResolveTargetAllySlot(caster, target, 284, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.ResetActiveSkillsUsage();
                        caster.freeSkillManaZero = true;
                    }
                    break;
                }

                case 285:
                {
                    var al = ResolveTargetAllySlot(caster, target, 285, explicitSlot);
                    caster.freeSkillBonus += 8 + valBonus;
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.ResetActiveSkillsUsage();
                    }
                    break;
                }

                case 286:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 286, valBonus, explicitSlot);
                    DealSpellToMonster(t, 14 + valBonus, target, caster, false, true);
                    caster.HealLeader(14 + valBonus / 2, target);
                    break;
                }

                case 287:
                {
                    if (allies.Count > 0)
                    {
                        int maxAtk = 0;
                        foreach (var a in allies) maxAtk = Mathf.Max(maxAtk, a.currentMonster.GetEffectiveAtk(activeEnvironment, caster));
                        foreach (var e in enemiesAll) maxAtk = Mathf.Max(maxAtk, e.currentMonster.GetEffectiveAtk(activeEnvironment, target));
                        var al = ResolveTargetAllySlot(caster, target, 287, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            int curA = al.currentMonster.GetEffectiveAtk(activeEnvironment, caster);
                            if (maxAtk > curA)
                            {
                                al.currentMonster.bonusAtk += Mathf.Min(12, maxAtk - curA);
                            }
                        }
                    }
                    break;
                }

                case 288:
                {
                    int spent = Mathf.Clamp(caster.currentMana, 1, 6);
                    caster.currentMana -= spent;
                    caster.RecordManaSpent(spent);
                    var t = ResolveTargetEnemySlot(caster, target, 288, valBonus, explicitSlot);
                    DealSpellToMonster(t, spent * 6 + valBonus, target, caster, false, true);
                    break;
                }

                case 289:
                {
                    var al = ResolveTargetAllySlot(caster, target, 289, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        al.currentMonster.bonusAtk += 4 + valBonus / 3;
                        al.currentMonster.AddBonusDef(8 + valBonus / 2);
                        foreach (int adj in new[] { al.slotIndex - 1, al.slotIndex + 1 })
                        {
                            if (adj >= 0 && adj < 6 && caster.slots[adj] != null && caster.slots[adj].IsOccupied)
                            {
                                caster.slots[adj].currentMonster.bonusAtk += 4 + valBonus / 3;
                                caster.slots[adj].currentMonster.AddBonusDef(8 + valBonus / 2);
                                break;
                            }
                        }
                    }
                    break;
                }

                case 290:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 290, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        t.currentMonster.bubbleShield = false;
                        t.currentMonster.silencedTurns = 99;
                        DealSpellToMonster(t, 10 + valBonus, target, caster, true, true);
                    }
                    break;
                }

                case 291:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 291, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        var tm = t.currentMonster;
                        DealSpellToMonster(t, 12 + valBonus, target, caster, false, true);
                        if (!tm.IsAlive)
                        {
                            caster.DrawCard();
                            caster.DrawCard();
                            caster.currentMana += 1;
                        }
                    }
                    break;
                }

                case 292:
                {
                    var al = ResolveTargetAllySlot(caster, target, 292, explicitSlot);
                    if (al != null && al.IsOccupied && al.currentMonster.currentDef > 6)
                    {
                        al.currentMonster.currentDef -= 6;
                        al.currentMonster.ApplyPermBuff(14 + valBonus, 0);
                    }
                    break;
                }

                // --- Legendary Spells (#293 - #300) ---
                case 293:
                {
                    var al = ResolveTargetAllySlot(caster, target, 293, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        var m = al.currentMonster;
                        if (activeEnvironment != null && m.data != null &&
                            EnvironmentCardData.AreSameElement(activeEnvironment.buffedElement, m.data.element))
                        {
                            m.ApplyPermBuff(Mathf.Max(1, m.baseAtk + m.bonusAtk) + valBonus, 0);
                            m.bubbleShield = true;
                        }
                        else
                        {
                            m.ApplyPermBuff(10 + valBonus, 0);
                        }
                    }
                    break;
                }

                case 294:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 294, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        int bestAtk = 12;
                        if (allies.Count > 0)
                        {
                            bestAtk = 0;
                            foreach (var a in allies) bestAtk = Mathf.Max(bestAtk, a.currentMonster.GetEffectiveAtk(activeEnvironment, caster));
                        }
                        DealSpellToMonster(t, bestAtk + valBonus, target, caster, false, true);
                    }
                    break;
                }

                case 295:
                {
                    int emp = FindFirstEmptySlot(caster);
                    var al = ResolveTargetAllySlot(caster, target, 295, explicitSlot);
                    if (al != null && al.IsOccupied && emp != -1)
                    {
                        var srcM = al.currentMonster;
                        var cl = new MonsterInstance(srcM.data, currentTurn);
                        cl.baseAtk = srcM.baseAtk;
                        cl.bonusAtk = srcM.bonusAtk;
                        cl.baseDef = srcM.baseDef;
                        cl.currentDef = srcM.currentDef;
                        cl.passives = new List<string>(srcM.passives);
                        cl.actives = new List<string>(srcM.actives);
                        cl.bubbleShield = srcM.bubbleShield;
                        cl.canAttack = false;
                        caster.slots[emp].PlaceMonster(cl);
                    }
                    break;
                }

                case 296:
                {
                    var t = ResolveTargetEnemySlot(caster, target, 296, valBonus, explicitSlot);
                    if (t != null && t.IsOccupied)
                    {
                        var tm = t.currentMonster;
                        tm.bubbleShield = false;
                        tm.currentDef = 0;
                        ShowMonsterDamageVfx(t, tm.baseDef, target == humanPlayer);
                        CombatSystem.Instance?.HandleMonsterDeath(target, caster, t.slotIndex, tm, null);
                        foreach (var es in GetAliveSlots(target))
                        {
                            DealSpellToMonster(es, 8 + valBonus, target, caster, false, false);
                        }
                    }
                    break;
                }

                case 297:
                    foreach (var es in enemiesAll)
                    {
                        if (es.IsOccupied)
                        {
                            var em = es.currentMonster;
                            int cut = Mathf.Max(1, em.currentDef / 2);
                            em.currentDef -= cut;
                            ShowMonsterDamageVfx(es, cut, target == humanPlayer);
                            if (!em.IsAlive)
                            {
                                CombatSystem.Instance?.HandleMonsterDeath(target, caster, es.slotIndex, em, null);
                            }
                        }
                    }
                    DealLeaderSpellDamage(target, 12 + valBonus);
                    break;

                case 298:
                {
                    var al = ResolveTargetAllySlot(caster, target, 298, explicitSlot);
                    if (al != null && al.IsOccupied)
                    {
                        int same = 0;
                        string tr = al.currentMonster.data != null ? al.currentMonster.data.tribe : "";
                        foreach (var oa in allies)
                        {
                            if (oa != al && oa.currentMonster.data != null &&
                                string.Equals(oa.currentMonster.data.tribe, tr, StringComparison.OrdinalIgnoreCase))
                            {
                                same++;
                            }
                        }
                        int bGain = 5 + same * 6 + valBonus / 2;
                        al.currentMonster.bonusAtk += bGain;
                        al.currentMonster.AddBonusDef(bGain);
                    }
                    break;
                }

                case 299:
                    foreach (var es in enemiesAll)
                    {
                        if (es.IsOccupied) DealSpellToMonster(es, 22 + valBonus, target, caster, false, false);
                    }
                    DealLeaderSpellDamage(target, 10 + valBonus);
                    break;

                case 300:
                {
                    if (V2CardMechanicsEngine.IsSelfReviveBanned(caster)) break;
                    CardData best = null;
                    foreach (var g in caster.graveyard)
                    {
                        if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                        {
                            if (best == null || g.cost > best.cost) best = g;
                        }
                    }
                    int emp = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                        ? explicitSlot
                        : FindPreferredReviveEmptySlot(caster, target);
                    if (!V2CardMechanicsEngine.CanAddMonsterToBoard(caster)) emp = -1;
                    if (best != null && emp != -1)
                    {
                        caster.graveyard.Remove(best);
                        var rm = new MonsterInstance(best, currentTurn);
                        rm.currentDef = Mathf.Max(8, Mathf.RoundToInt(rm.baseDef * 0.70f));
                        rm.canAttack = false;
                        caster.slots[emp].PlaceMonster(rm);
                        V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(caster, target, emp, rm);
                        int revDisc = V2CardMechanicsEngine.GetCovenantReviveDiscount(caster);
                        if (revDisc > 0) caster.currentMana += revDisc;
                    }
                    break;
                }

                    // =========================================================================
                    // --- 140 NEW STRATEGIC SPELLS (#301 - #440) ---
                    // =========================================================================

                    // --- 1. Resources, Mana Ramp & Power (#301 - #320) ---
                    case 301:
                        caster.currentMana += 2;
                        break;

                    case 302:
                        caster.currentHp = Mathf.Max(1, caster.currentHp - 15);
                        caster.power = Mathf.Min(V2CardMechanicsEngine.GetPlayerManaCap(caster), caster.power + 1);
                        break;

                    case 303:
                        if (caster.hand.Count <= 3) caster.currentMana += 3;
                        else caster.currentMana += 1;
                        break;

                    case 304:
                        caster.power = Mathf.Min(V2CardMechanicsEngine.GetPlayerManaCap(caster), caster.power + 1);
                        if (!V2CardMechanicsEngine.IsExtraDrawBanned(caster)) caster.DrawCard();
                        break;

                    case 305:
                        caster.currentMana += 4;
                        break;

                    case 306:
                        caster.currentHp = Mathf.Max(1, caster.currentHp - 8);
                        caster.currentMana += 2;
                        caster.power += 1;
                        break;

                    case 307:
                        if (caster.power <= 3) caster.power += 2;
                        else caster.power += 1;
                        break;

                    case 308:
                        if (allies.Count >= 3)
                        {
                            caster.currentMana += 3;
                            caster.HealLeader(10 + valBonus, target);
                        }
                        else
                        {
                            caster.currentMana += 1;
                        }
                        break;

                    case 309:
                        caster.currentHp = Mathf.Max(1, caster.currentHp - 25);
                        caster.currentMana += 3;
                        caster.DrawCard();
                        caster.DrawCard();
                        break;

                    case 310:
                    {
                        int spCnt = 0;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Spell) spCnt++;
                        }
                        int gain = Mathf.Min(4, Mathf.Max(1, spCnt / 2));
                        caster.currentMana += gain;
                        break;
                    }

                    case 311:
                        caster.power += 2;
                        break;

                    case 312:
                        caster.currentMana += 2;
                        caster.shield += 12 + valBonus;
                        break;

                    case 313:
                        caster.currentMana += Mathf.Min(6, allies.Count);
                        break;

                    case 314:
                        caster.hasSacrificedThisTurn = false;
                        caster.currentMana += 1;
                        break;

                    case 315:
                        caster.currentMana += 5;
                        caster.DrawCard();
                        break;

                    case 316:
                        caster.maxHp += 30;
                        caster.currentHp += 30;
                        caster.currentMana += 2;
                        break;

                    case 317:
                        target.denyDrawSacTurns = Mathf.Max(target.denyDrawSacTurns, 1);
                        caster.currentMana += 2;
                        break;

                    case 318:
                        if (caster.currentMana == 0)
                        {
                            caster.currentMana += 3;
                            caster.shield += 10 + valBonus;
                        }
                        else
                        {
                            caster.currentMana += 1;
                        }
                        break;

                    case 319:
                        caster.power += 3;
                        caster.HealLeader(25 + valBonus, target);
                        break;

                    case 320:
                        caster.currentMana += 6;
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied) a.currentMonster.bonusAtk += 3;
                        }
                        break;

                    // --- 2. Card Draw & Hand Replenishment (#321 - #340) ---
                    case 321:
                    {
                        bool drawn = caster.DrawCard();
                        if (caster.hand.Count > 0 && caster.hand[caster.hand.Count - 1].cardType == CardType.Monster)
                        {
                            caster.currentMana += 1;
                        }
                        break;
                    }

                    case 322:
                        caster.DrawCard();
                        caster.DrawCard();
                        break;

                    case 323:
                    {
                        CardData cPick = caster.deck.Find(c => c != null && c.cardType == CardType.Monster);
                        if (cPick != null)
                        {
                            caster.deck.Remove(cPick);
                            int curDisc = caster.discountedCardIds.TryGetValue(cPick.id, out int d) ? d : 0;
                            caster.discountedCardIds[cPick.id] = curDisc;
                            caster.AddCardToHandWithBurnLimit(cPick);
                            caster.onCardDrawnToHand?.Invoke(caster, cPick);
                        }
                        else
                        {
                            caster.DrawCard();
                        }
                        break;
                    }

                    case 324:
                    {
                        CardData sPick = caster.deck.Find(c => c != null && c.cardType == CardType.Spell);
                        if (sPick != null)
                        {
                            caster.deck.Remove(sPick);
                            caster.AddCardToHandWithBurnLimit(sPick);
                            caster.onCardDrawnToHand?.Invoke(caster, sPick);
                        }
                        else
                        {
                            caster.DrawCard();
                        }
                        caster.HealLeader(10 + valBonus, target);
                        break;
                    }

                    case 325:
                        caster.currentHp = Mathf.Max(1, caster.currentHp - 15);
                        for (int i = 0; i < 3; i++) caster.DrawCard();
                        break;

                    case 326:
                        caster.DrawCard();
                        caster.DrawCard();
                        caster.shield += 10 + valBonus;
                        break;

                    case 327:
                        if (caster.DrawCard() && caster.hand.Count > 0)
                        {
                            var lastC = caster.hand[caster.hand.Count - 1];
                            int cur = caster.discountedCardIds.TryGetValue(lastC.id, out int cd) ? cd : 0;
                            caster.discountedCardIds[lastC.id] = cur + 1;
                        }
                        break;

                    case 328:
                        if (caster.hand.Count <= 2)
                        {
                            for (int i = 0; i < 3; i++) caster.DrawCard();
                            caster.currentMana += 1;
                        }
                        else
                        {
                            caster.DrawCard();
                        }
                        break;

                    case 329:
                    {
                        int gyLen = caster.graveyard.Count;
                        int nDraw = Mathf.Min(3, Mathf.Max(1, gyLen / 4));
                        for (int i = 0; i < nDraw; i++) caster.DrawCard();
                        break;
                    }

                    case 330:
                        caster.DrawCard();
                        caster.DrawCard();
                        target.DrawCard();
                        target.DrawCard();
                        caster.HealLeader(20 + valBonus, target);
                        break;

                    case 331:
                        caster.DrawCard();
                        if (enemiesAll.Count > allies.Count)
                        {
                            caster.DrawCard();
                        }
                        break;

                    case 332:
                        caster.DrawCard();
                        caster.DrawCard();
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied) a.currentMonster.bonusAtk += 2;
                        }
                        break;

                    case 333:
                    {
                        caster.DrawCard();
                        caster.DrawCard();
                        int mGy = 0;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster) mGy++;
                        }
                        if (mGy >= 4) caster.currentMana += 2;
                        break;
                    }

                    case 334:
                        for (int i = 0; i < 3; i++) caster.DrawCard();
                        caster.shield += 15 + valBonus;
                        break;

                    case 335:
                        if (caster.graveyard.Count > 0)
                        {
                            int rIdx = UnityEngine.Random.Range(0, caster.graveyard.Count);
                            var cPick = caster.graveyard[rIdx];
                            caster.graveyard.RemoveAt(rIdx);
                            caster.AddCardToHandWithBurnLimit(cPick);
                            caster.onCardDrawnToHand?.Invoke(caster, cPick);
                        }
                        break;

                    case 336:
                        caster.DrawCard();
                        caster.HealLeader(6 + valBonus, target);
                        break;

                    case 337:
                    {
                        CardData bestM = null;
                        foreach (var c in caster.deck)
                        {
                            if (c != null && c.cardType == CardType.Monster)
                            {
                                if (bestM == null || c.cost > bestM.cost) bestM = c;
                            }
                        }
                        if (bestM != null)
                        {
                            caster.deck.Remove(bestM);
                            int cur = caster.discountedCardIds.TryGetValue(bestM.id, out int cd) ? cd : 0;
                            caster.discountedCardIds[bestM.id] = cur + 2;
                            caster.AddCardToHandWithBurnLimit(bestM);
                            caster.onCardDrawnToHand?.Invoke(caster, bestM);
                        }
                        else
                        {
                            caster.DrawCard();
                        }
                        break;
                    }

                    case 338:
                        caster.DrawCard();
                        caster.DrawCard();
                        if (validEnemies.Count > 0)
                        {
                            var tgt = validEnemies[UnityEngine.Random.Range(0, validEnemies.Count)];
                            DealSpellToMonster(tgt, 8 + valBonus, target, caster, false, true);
                        }
                        break;

                    case 339:
                    {
                        caster.DrawCard();
                        caster.DrawCard();
                        CardData weakest = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster)
                            {
                                if (weakest == null || g.cost < weakest.cost) weakest = g;
                            }
                        }
                        if (weakest != null)
                        {
                            caster.graveyard.Remove(weakest);
                            caster.discountedCardIds[weakest.id] = weakest.cost;
                            caster.AddCardToHandWithBurnLimit(weakest);
                            caster.onCardDrawnToHand?.Invoke(caster, weakest);
                        }
                        break;
                    }

                    case 340:
                        for (int i = 0; i < 4; i++) caster.DrawCard();
                        caster.shield += 20 + valBonus;
                        break;

                    // --- 3. Duplication & Cloning (#341 - #355) ---
                    case 341:
                        if (caster.hand.Count > 0)
                        {
                            var cCopy = caster.hand[UnityEngine.Random.Range(0, caster.hand.Count)];
                            caster.AddCardToHandWithBurnLimit(cCopy);
                            caster.onCardDrawnToHand?.Invoke(caster, cCopy);
                        }
                        break;

                    case 342:
                    {
                        CardData lastSp = null;
                        for (int i = caster.graveyard.Count - 1; i >= 0; i--)
                        {
                            var g = caster.graveyard[i];
                            if (g != null && g.cardType == CardType.Spell && g.id != cid)
                            {
                                lastSp = g;
                                break;
                            }
                        }
                        if (lastSp != null)
                        {
                            caster.AddCardToHandWithBurnLimit(lastSp);
                            caster.onCardDrawnToHand?.Invoke(caster, lastSp);
                        }
                        break;
                    }

                    case 343:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 343, explicitSlot);
                        if (al != null && al.IsOccupied && al.currentMonster.data != null)
                        {
                            var proto = al.currentMonster.data;
                            int cur = caster.discountedCardIds.TryGetValue(proto.id, out int cd) ? cd : 0;
                            caster.discountedCardIds[proto.id] = cur + 1;
                            caster.AddCardToHandWithBurnLimit(proto);
                            caster.onCardDrawnToHand?.Invoke(caster, proto);
                        }
                        break;
                    }

                    case 344:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 344, explicitSlot);
                        int dst = (explicitSecondarySlot >= 0 && explicitSecondarySlot < 6 && caster.slots[explicitSecondarySlot] != null && !caster.slots[explicitSecondarySlot].IsOccupied)
                            ? explicitSecondarySlot
                            : FindFirstEmptySlot(caster);
                        if (al != null && al.IsOccupied && dst != -1)
                        {
                            var src = al.currentMonster;
                            var cl = new MonsterInstance(src.data, currentTurn);
                            cl.baseAtk = src.baseAtk;
                            cl.bonusAtk = src.bonusAtk;
                            cl.baseDef = Mathf.Max(1, src.currentDef / 2);
                            cl.currentDef = cl.baseDef;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 345:
                        if (target.hand.Count > 0)
                        {
                            var oppC = target.hand[UnityEngine.Random.Range(0, target.hand.Count)];
                            caster.AddCardToHandWithBurnLimit(oppC);
                            caster.onCardDrawnToHand?.Invoke(caster, oppC);
                        }
                        break;

                    case 346:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 346, explicitSlot);
                        int dst = FindFirstEmptySlot(caster);
                        if (al != null && al.IsOccupied && dst != -1)
                        {
                            var src = al.currentMonster;
                            int newDef = Mathf.Max(1, src.currentDef / 2);
                            src.currentDef = newDef;
                            var cl = new MonsterInstance(src.data, currentTurn);
                            cl.baseAtk = src.baseAtk;
                            cl.currentDef = newDef;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 347:
                    {
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (allies.Count > 0 && dst != -1)
                        {
                            BoardSlot strongest = null;
                            int maxAtk = -1;
                            foreach (var a in allies)
                            {
                                int at = a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                                if (strongest == null || at > maxAtk) { strongest = a; maxAtk = at; }
                            }
                            if (strongest != null && strongest.currentMonster.data != null)
                            {
                                var cl = new MonsterInstance(strongest.currentMonster.data, currentTurn);
                                cl.currentDef = 1;
                                cl.canAttack = true;
                                caster.slots[dst].PlaceMonster(cl);
                            }
                        }
                        break;
                    }

                    case 348:
                        caster.nextSpellRepeats++;
                        break;

                    case 349:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 349, explicitSlot);
                        if (al != null && al.IsOccupied && allies.Count >= 2)
                        {
                            BoardSlot otherAl = null;
                            foreach (var a in allies) { if (a != al && a.IsOccupied) { otherAl = a; break; } }
                            if (otherAl != null)
                            {
                                otherAl.currentMonster.bonusAtk += (al.currentMonster.baseAtk + al.currentMonster.bonusAtk) / 2;
                                otherAl.currentMonster.AddBonusDef(al.currentMonster.currentDef / 2);
                            }
                        }
                        break;
                    }

                    case 350:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 350, explicitSlot);
                        if (al != null && al.IsOccupied && enemiesAll.Count > 0)
                        {
                            int topOppAtk = 0;
                            foreach (var e in enemiesAll)
                            {
                                if (e.IsOccupied) topOppAtk = Mathf.Max(topOppAtk, e.currentMonster.baseAtk + e.currentMonster.bonusAtk);
                            }
                            al.currentMonster.bonusAtk = Mathf.Max(al.currentMonster.bonusAtk, topOppAtk - al.currentMonster.baseAtk);
                        }
                        break;
                    }

                    case 351:
                    {
                        CardData strongestM = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (strongestM == null || g.cost > strongestM.cost) strongestM = g;
                            }
                        }
                        if (strongestM != null)
                        {
                            int cur = caster.discountedCardIds.TryGetValue(strongestM.id, out int cd) ? cd : 0;
                            caster.discountedCardIds[strongestM.id] = cur + 1;
                            caster.AddCardToHandWithBurnLimit(strongestM);
                            caster.onCardDrawnToHand?.Invoke(caster, strongestM);
                            caster.AddCardToHandWithBurnLimit(strongestM);
                            caster.onCardDrawnToHand?.Invoke(caster, strongestM);
                        }
                        break;
                    }

                    case 352:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 352, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            caster.shield += Mathf.Min(50, al.currentMonster.currentDef);
                        }
                        break;
                    }

                    case 353:
                        caster.currentMana += 2;
                        caster.shield += 10 + valBonus;
                        break;

                    case 354:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 354, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.bonusAtk += 10 + valBonus;
                            al.currentMonster.AddBonusDef(15 + valBonus);
                            if (al.currentMonster.data != null)
                            {
                                caster.AddCardToHandWithBurnLimit(al.currentMonster.data);
                                caster.onCardDrawnToHand?.Invoke(caster, al.currentMonster.data);
                            }
                        }
                        break;
                    }

                    case 355:
                    {
                        CardData srcProto = (allies.Count > 0 && allies[0].currentMonster.data != null) ? allies[0].currentMonster.data : spellCard;
                        for (int i = 0; i < 6; i++)
                        {
                            if (caster.slots[i] != null && !caster.slots[i].IsOccupied)
                            {
                                var cl = new MonsterInstance(srcProto, currentTurn);
                                cl.baseAtk = 8;
                                cl.currentDef = 12;
                                cl.canAttack = true;
                                caster.slots[i].PlaceMonster(cl);
                            }
                        }
                        break;
                    }

                    // --- 4. Mind Control & Thefts (#356 - #370) ---
                    case 356:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        if (dst != -1)
                        {
                            BoardSlot tgt = null;
                            if (explicitSlot >= 0 && explicitSlot < 6 && target.slots[explicitSlot].IsOccupied &&
                                target.slots[explicitSlot].currentMonster.data != null && target.slots[explicitSlot].currentMonster.data.cost <= 2 &&
                                target.slots[explicitSlot].currentMonster.HasPassiveSubstr("Night Stealth") == null)
                            {
                                tgt = target.slots[explicitSlot];
                            }
                            else
                            {
                                foreach (var ve in validEnemies)
                                {
                                    if (ve.currentMonster.data != null && ve.currentMonster.data.cost <= 2)
                                    {
                                        tgt = ve;
                                        break;
                                    }
                                }
                            }
                            if (tgt != null && tgt.IsOccupied)
                            {
                                var tm = tgt.currentMonster;
                                tgt.ClearSlot();
                                tm.canAttack = false;
                                caster.slots[dst].PlaceMonster(tm);
                            }
                        }
                        break;
                    }

                    case 357:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        var tgt = ResolveTargetEnemySlot(caster, target, 357, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied && dst != -1)
                        {
                            var tm = tgt.currentMonster;
                            tgt.ClearSlot();
                            tm.canAttack = true;
                            caster.slots[dst].PlaceMonster(tm);
                        }
                        break;
                    }

                    case 358:
                    {
                        BoardSlot tgt = null;
                        if (explicitSlot >= 0 && explicitSlot < 6 && target.slots[explicitSlot].IsOccupied &&
                            target.slots[explicitSlot].currentMonster.currentDef <= 15 &&
                            target.slots[explicitSlot].currentMonster.HasPassiveSubstr("Night Stealth") == null)
                        {
                            tgt = target.slots[explicitSlot];
                        }
                        else
                        {
                            foreach (var ve in validEnemies)
                            {
                                if (ve.currentMonster.currentDef <= 15) { tgt = ve; break; }
                            }
                        }
                        if (tgt != null && tgt.IsOccupied)
                        {
                            var proto = tgt.currentMonster.data;
                            tgt.ClearSlot();
                            if (proto != null)
                            {
                                caster.AddCardToHandWithBurnLimit(proto);
                                caster.onCardDrawnToHand?.Invoke(caster, proto);
                            }
                        }
                        break;
                    }

                    case 359:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 359, explicitSlot);
                        if (al != null && al.IsOccupied && validEnemies.Count > 0)
                        {
                            BoardSlot en = null;
                            int minCost = 999;
                            foreach (var ve in validEnemies)
                            {
                                int c = (ve.currentMonster.data != null) ? ve.currentMonster.data.cost : 99;
                                if (en == null || c < minCost) { en = ve; minCost = c; }
                            }
                            if (en != null && en.IsOccupied)
                            {
                                var allyM = al.currentMonster;
                                var enemyM = en.currentMonster;
                                al.ClearSlot();
                                en.ClearSlot();
                                al.PlaceMonster(enemyM);
                                en.PlaceMonster(allyM);
                            }
                        }
                        break;
                    }

                    case 360:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        if (dst != -1)
                        {
                            BoardSlot tgt = null;
                            if (explicitSlot >= 0 && explicitSlot < 6 && target.slots[explicitSlot].IsOccupied &&
                                target.slots[explicitSlot].currentMonster.data != null && target.slots[explicitSlot].currentMonster.data.cost <= 4 &&
                                target.slots[explicitSlot].currentMonster.HasPassiveSubstr("Night Stealth") == null)
                            {
                                tgt = target.slots[explicitSlot];
                            }
                            else
                            {
                                foreach (var ve in validEnemies)
                                {
                                    if (ve.currentMonster.data != null && ve.currentMonster.data.cost <= 4)
                                    {
                                        tgt = ve; break;
                                    }
                                }
                            }
                            if (tgt != null && tgt.IsOccupied)
                            {
                                var tm = tgt.currentMonster;
                                tgt.ClearSlot();
                                tm.canAttack = false;
                                caster.slots[dst].PlaceMonster(tm);
                            }
                        }
                        break;
                    }

                    case 361:
                    {
                        var tgt = ResolveTargetEnemySlot(caster, target, 361, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied)
                        {
                            int sIdx = tgt.slotIndex;
                            BoardSlot adjSlot = null;
                            if (sIdx - 1 >= 0 && target.slots[sIdx - 1].IsOccupied) adjSlot = target.slots[sIdx - 1];
                            else if (sIdx + 1 < 6 && target.slots[sIdx + 1].IsOccupied) adjSlot = target.slots[sIdx + 1];
                            if (adjSlot != null)
                            {
                                int atkDmg = tgt.currentMonster.baseAtk + tgt.currentMonster.bonusAtk;
                                DealSpellToMonster(adjSlot, atkDmg, target, caster, false, false);
                            }
                        }
                        break;
                    }

                    case 362:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        var tgt = ResolveTargetEnemySlot(caster, target, 362, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied && dst != -1)
                        {
                            var tm = tgt.currentMonster;
                            tgt.ClearSlot();
                            tm.canAttack = false;
                            caster.slots[dst].PlaceMonster(tm);
                        }
                        break;
                    }

                    case 363:
                    {
                        var tgt = ResolveTargetEnemySlot(caster, target, 363, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied)
                        {
                            tgt.currentMonster.weakenedTurns = Mathf.Max(tgt.currentMonster.weakenedTurns, 2);
                        }
                        DealLeaderSpellDamage(target, 6 + valBonus);
                        break;
                    }

                    case 364:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        if (dst != -1)
                        {
                            BoardSlot tgt = null;
                            if (explicitSlot >= 0 && explicitSlot < 6 && target.slots[explicitSlot].IsOccupied &&
                                target.slots[explicitSlot].currentMonster.currentDef < 12 &&
                                target.slots[explicitSlot].currentMonster.HasPassiveSubstr("Night Stealth") == null)
                            {
                                tgt = target.slots[explicitSlot];
                            }
                            else
                            {
                                foreach (var ve in validEnemies)
                                {
                                    if (ve.currentMonster.currentDef < 12) { tgt = ve; break; }
                                }
                            }
                            if (tgt != null && tgt.IsOccupied)
                            {
                                var tm = tgt.currentMonster;
                                tgt.ClearSlot();
                                tm.canAttack = false;
                                caster.slots[dst].PlaceMonster(tm);
                            }
                        }
                        break;
                    }

                    case 365:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        var tgt = ResolveTargetEnemySlot(caster, target, 365, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied && dst != -1)
                        {
                            var tm = tgt.currentMonster;
                            tgt.ClearSlot();
                            tm.silencedTurns = 99;
                            tm.baseAtk = 10;
                            tm.currentDef = 10;
                            tm.canAttack = false;
                            caster.slots[dst].PlaceMonster(tm);
                        }
                        break;
                    }

                    case 366:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        var tgt = ResolveTargetEnemySlot(caster, target, 366, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied && dst != -1)
                        {
                            var proto = tgt.currentMonster.data;
                            CombatSystem.Instance?.HandleMonsterDeath(target, caster, tgt.slotIndex, tgt.currentMonster, null);
                            if (proto != null)
                            {
                                var cl = new MonsterInstance(proto, currentTurn);
                                cl.canAttack = false;
                                caster.slots[dst].PlaceMonster(cl);
                            }
                        }
                        break;
                    }

                    case 367:
                        caster.shield += 15;
                        DealLeaderSpellDamage(target, 10 + valBonus);
                        break;

                    case 368:
                    {
                        var tgt = ResolveTargetEnemySlot(caster, target, 368, valBonus, explicitSlot);
                        if (tgt != null && tgt.IsOccupied)
                        {
                            int atkDmg = tgt.currentMonster.baseAtk + tgt.currentMonster.bonusAtk;
                            DealLeaderSpellDamage(target, atkDmg);
                        }
                        break;
                    }

                    case 369:
                    {
                        int dst = FindFirstEmptySlot(caster);
                        if (validEnemies.Count > 0 && dst != -1)
                        {
                            BoardSlot strongest = null;
                            int maxAtk = -1;
                            foreach (var ve in validEnemies)
                            {
                                int at = ve.currentMonster.baseAtk + ve.currentMonster.bonusAtk;
                                if (strongest == null || at > maxAtk) { strongest = ve; maxAtk = at; }
                            }
                            if (strongest != null && strongest.IsOccupied)
                            {
                                var sm = strongest.currentMonster;
                                strongest.ClearSlot();
                                sm.bonusAtk += 5;
                                sm.AddBonusDef(10);
                                sm.bubbleShield = true;
                                sm.canAttack = true;
                                caster.slots[dst].PlaceMonster(sm);
                            }
                        }
                        break;
                    }

                    case 370:
                        foreach (var ve in validEnemies)
                        {
                            if (ve.IsOccupied && ve.currentMonster.data != null && ve.currentMonster.data.cost <= 3)
                            {
                                int dst = FindFirstEmptySlot(caster);
                                if (dst == -1) break;
                                var em = ve.currentMonster;
                                ve.ClearSlot();
                                em.canAttack = false;
                                caster.slots[dst].PlaceMonster(em);
                            }
                        }
                        break;

                    // --- 5. Graveyard Rebirth (#371 - #385) ---
                    case 371:
                    {
                        CardData pk = caster.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.cost <= 1 && g.id < 9000);
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (pk != null && dst != -1)
                        {
                            caster.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.currentDef = 5;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 372:
                    {
                        CardData bestDef = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (bestDef == null || g.def > bestDef.def) bestDef = g;
                            }
                        }
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (bestDef != null && dst != -1)
                        {
                            caster.graveyard.Remove(bestDef);
                            var cl = new MonsterInstance(bestDef, currentTurn);
                            int halfDef = Mathf.Max(1, bestDef.def / 2);
                            cl.currentDef = halfDef;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 373:
                    {
                        CardData pk = caster.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (pk != null && dst != -1)
                        {
                            caster.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.canAttack = true;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 374:
                        for (int i = 0; i < 2; i++)
                        {
                            var mGy = caster.graveyard.FindAll(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                            if (mGy.Count > 0)
                            {
                                var pk = mGy[UnityEngine.Random.Range(0, mGy.Count)];
                                caster.graveyard.Remove(pk);
                                caster.AddCardToHandWithBurnLimit(pk);
                                caster.onCardDrawnToHand?.Invoke(caster, pk);
                            }
                        }
                        break;

                    case 375:
                        for (int i = 0; i < 3; i++)
                        {
                            int dst = FindFirstEmptySlot(caster);
                            if (dst == -1) break;
                            var pk = caster.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                            if (pk == null) break;
                            caster.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.currentDef = 8;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;

                    case 376:
                    {
                        CardData bestM = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (bestM == null || g.cost > bestM.cost) bestM = g;
                            }
                        }
                        if (bestM != null)
                        {
                            caster.graveyard.Remove(bestM);
                            int cur = caster.discountedCardIds.TryGetValue(bestM.id, out int cd) ? cd : 0;
                            caster.discountedCardIds[bestM.id] = cur + 2;
                            caster.AddCardToHandWithBurnLimit(bestM);
                            caster.onCardDrawnToHand?.Invoke(caster, bestM);
                        }
                        break;
                    }

                    case 377:
                    {
                        CardData pk = target.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (pk != null && dst != -1)
                        {
                            target.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 378:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 378, explicitSlot);
                        CardData bestM = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (bestM == null || g.cost > bestM.cost) bestM = g;
                            }
                        }
                        if (al != null && al.IsOccupied && bestM != null)
                        {
                            int sIdx = al.slotIndex;
                            CombatSystem.Instance?.HandleMonsterDeath(caster, target, sIdx, al.currentMonster, null);
                            var cl = new MonsterInstance(bestM, currentTurn);
                            cl.canAttack = false;
                            caster.slots[sIdx].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 379:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 379, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.salvationUsed = false;
                            al.currentMonster.AddBonusDef(12);
                        }
                        break;
                    }

                    case 380:
                    {
                        CardData bestM = null;
                        foreach (var g in caster.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (bestM == null || g.cost > bestM.cost) bestM = g;
                            }
                        }
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (bestM != null && dst != -1)
                        {
                            caster.graveyard.Remove(bestM);
                            var cl = new MonsterInstance(bestM, currentTurn);
                            cl.bonusAtk += 8;
                            cl.AddBonusDef(12);
                            cl.bubbleShield = true;
                            cl.canAttack = true;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 381:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 381, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.currentDef = al.currentMonster.baseDef;
                            al.currentMonster.AddBonusDef(8);
                        }
                        break;
                    }

                    case 382:
                    {
                        CardData strongest = null;
                        foreach (var g in target.graveyard)
                        {
                            if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                            {
                                if (strongest == null || g.cost > strongest.cost) strongest = g;
                            }
                        }
                        if (strongest != null)
                        {
                            target.graveyard.Remove(strongest);
                            caster.AddCardToHandWithBurnLimit(strongest);
                            caster.onCardDrawnToHand?.Invoke(caster, strongest);
                        }
                        break;
                    }

                    case 383:
                    {
                        CardData pk = caster.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                        int dst = (explicitSlot >= 0 && explicitSlot < 6 && caster.slots[explicitSlot] != null && !caster.slots[explicitSlot].IsOccupied)
                            ? explicitSlot
                            : FindFirstEmptySlot(caster);
                        if (pk != null && dst != -1)
                        {
                            caster.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.bonusAtk += caster.graveyard.Count;
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;
                    }

                    case 384:
                        for (int i = 0; i < 2; i++)
                        {
                            int dst = FindFirstEmptySlot(caster);
                            if (dst == -1) break;
                            CardData bestM = null;
                            foreach (var g in caster.graveyard)
                            {
                                if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                                {
                                    if (bestM == null || g.cost > bestM.cost) bestM = g;
                                }
                            }
                            if (bestM == null) break;
                            caster.graveyard.Remove(bestM);
                            var cl = new MonsterInstance(bestM, currentTurn);
                            cl.currentDef = Mathf.Max(1, Mathf.RoundToInt(cl.baseDef * 0.80f));
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;

                    case 385:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                CombatSystem.Instance?.HandleMonsterDeath(target, caster, es.slotIndex, es.currentMonster, null);
                            }
                        }
                        for (int i = 0; i < 6; i++)
                        {
                            int dst = FindFirstEmptySlot(caster);
                            if (dst == -1) break;
                            var pk = caster.graveyard.Find(g => g != null && g.cardType == CardType.Monster && g.id < 9000);
                            if (pk == null) break;
                            caster.graveyard.Remove(pk);
                            var cl = new MonsterInstance(pk, currentTurn);
                            cl.canAttack = false;
                            caster.slots[dst].PlaceMonster(cl);
                        }
                        break;

                    // --- 6. Direct Damage & AOE Burn (#386 - #405) ---
                    case 386:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 386, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied) DealSpellToMonster(t, 10 + valBonus, target, caster, false, true);
                        break;
                    }

                    case 387:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 387, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            DealSpellToMonster(t, 8 + valBonus, target, caster, false, true);
                            if (t.IsOccupied) t.currentMonster.burnDmg = Mathf.Max(t.currentMonster.burnDmg, 6);
                        }
                        break;
                    }

                    case 388:
                        DealLeaderSpellDamage(target, 16 + valBonus);
                        break;

                    case 389:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 389, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.poisonDmg = Mathf.Max(t.currentMonster.poisonDmg, 5);
                        }
                        break;
                    }

                    case 390:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 390, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            int dmg = Mathf.Max(10, caster.currentMana * 5) + valBonus;
                            DealSpellToMonster(t, dmg, target, caster, false, true);
                        }
                        break;
                    }

                    case 391:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 391, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            int sIdx = t.slotIndex;
                            DealSpellToMonster(t, 16 + valBonus, target, caster, false, true);
                            if (sIdx - 1 >= 0 && target.slots[sIdx - 1].IsOccupied)
                                DealSpellToMonster(target.slots[sIdx - 1], 8 + valBonus / 2, target, caster, false, false);
                            if (sIdx + 1 < 6 && target.slots[sIdx + 1].IsOccupied)
                                DealSpellToMonster(target.slots[sIdx + 1], 8 + valBonus / 2, target, caster, false, false);
                        }
                        break;
                    }

                    case 392:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) DealSpellToMonster(es, 12 + valBonus, target, caster, false, false);
                        }
                        DealLeaderSpellDamage(target, 6 + valBonus / 2);
                        break;

                    case 393:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 393, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            if (t.currentMonster.currentDef <= 25)
                            {
                                CombatSystem.Instance?.HandleMonsterDeath(target, caster, t.slotIndex, t.currentMonster, null);
                            }
                            else
                            {
                                DealSpellToMonster(t, 15 + valBonus, target, caster, false, true);
                            }
                        }
                        break;
                    }

                    case 394:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                DealSpellToMonster(es, 10 + valBonus, target, caster, false, false);
                                if (es.IsOccupied) es.currentMonster.burnDmg = Mathf.Max(es.currentMonster.burnDmg, 6);
                            }
                        }
                        break;

                    case 395:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 395, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            DealSpellToMonster(t, 35 + valBonus, target, caster, true, true);
                        }
                        break;
                    }

                    case 396:
                        DealLeaderSpellDamage(target, 28 + valBonus);
                        caster.HealLeader(14 + valBonus / 2, target);
                        break;

                    case 397:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 397, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            string tr = (t.currentMonster.data != null) ? t.currentMonster.data.tribe : "";
                            bool isEvil = string.Equals(tr, "Demons", StringComparison.OrdinalIgnoreCase) || string.Equals(tr, "Undead", StringComparison.OrdinalIgnoreCase);
                            int dmg = (isEvil ? 32 : 18) + valBonus;
                            DealSpellToMonster(t, dmg, target, caster, false, true);
                        }
                        break;
                    }

                    case 398:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                DealSpellToMonster(es, 10 + valBonus, target, caster, false, false);
                                if (es.IsOccupied) es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, 1);
                            }
                        }
                        break;

                    case 399:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.bubbleShield = false;
                                DealSpellToMonster(a, 12, caster, caster, false, false);
                            }
                        }
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                es.currentMonster.bubbleShield = false;
                                DealSpellToMonster(es, 12, target, caster, false, false);
                            }
                        }
                        break;

                    case 400:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 400, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.ClearSlot();
                        }
                        break;
                    }

                    case 401:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) DealSpellToMonster(es, 22 + valBonus, target, caster, false, false);
                        }
                        DealLeaderSpellDamage(target, 15 + valBonus);
                        break;

                    case 402:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 402, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            int dmg = 25 + valBonus;
                            int over = Mathf.Max(0, dmg - t.currentMonster.currentDef);
                            DealSpellToMonster(t, dmg, target, caster, false, true);
                            if (over > 0) DealLeaderSpellDamage(target, over);
                        }
                        break;
                    }

                    case 403:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 403, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            DealSpellToMonster(t, 14 + valBonus, target, caster, false, true);
                            if (!t.IsOccupied)
                            {
                                foreach (var es in GetAliveSlots(target))
                                {
                                    if (es != t && es.IsOccupied)
                                    {
                                        DealSpellToMonster(es, 14 + valBonus, target, caster, false, true);
                                        break;
                                    }
                                }
                            }
                        }
                        break;
                    }

                    case 404:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) DealSpellToMonster(es, 30 + valBonus, target, caster, false, false);
                        }
                        break;

                    case 405:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) DealSpellToMonster(es, 40 + valBonus, target, caster, false, false);
                        }
                        DealLeaderSpellDamage(target, 25 + valBonus);
                        break;

                    // --- 7. Stun, Freeze & Extended Silence (#406 - #420) ---
                    case 406:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 406, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.frozenTurns = Mathf.Max(t.currentMonster.frozenTurns, 1);
                            DealSpellToMonster(t, 4 + valBonus / 2, target, caster, false, true);
                        }
                        break;
                    }

                    case 407:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 407, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.frozenTurns = Mathf.Max(t.currentMonster.frozenTurns, 2);
                        }
                        break;
                    }

                    case 408:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 408, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.silencedTurns = 99;
                            t.currentMonster.bubbleShield = false;
                        }
                        break;
                    }

                    case 409:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                es.currentMonster.silencedTurns = 99;
                                es.currentMonster.bubbleShield = false;
                            }
                        }
                        break;

                    case 410:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 410, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.weakenedTurns = Mathf.Max(t.currentMonster.weakenedTurns, 2);
                            t.currentMonster.tempTurnAtk = -t.currentMonster.baseAtk;
                        }
                        break;
                    }

                    case 411:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 411, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.frozenTurns = Mathf.Max(t.currentMonster.frozenTurns, 2);
                            t.currentMonster.silencedTurns = Mathf.Max(t.currentMonster.silencedTurns, 2);
                        }
                        break;
                    }

                    case 412:
                        target.hasSacrificedThisTurn = true;
                        target.currentMana = Mathf.Max(0, target.currentMana - 2);
                        break;

                    case 413:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 413, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            var proto = t.currentMonster.data;
                            t.ClearSlot();
                            if (proto != null)
                            {
                                target.AddCardToHandWithBurnLimit(proto);
                                target.onCardDrawnToHand?.Invoke(target, proto);
                            }
                        }
                        break;
                    }

                    case 414:
                        target.denyDrawSacTurns = Mathf.Max(target.denyDrawSacTurns, 1);
                        break;

                    case 415:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, 1);
                                DealSpellToMonster(es, 8 + valBonus / 2, target, caster, false, false);
                            }
                        }
                        break;

                    case 416:
                        target.denyDrawSacTurns = Mathf.Max(target.denyDrawSacTurns, 1);
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) es.currentMonster.canAttack = false;
                        }
                        break;

                    case 417:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 417, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.bonusAtk = 0;
                            t.currentMonster.baseAtk = Mathf.Max(0, t.currentMonster.baseAtk - 8);
                        }
                        break;
                    }

                    case 418:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 418, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.silencedTurns = 99;
                            t.currentMonster.canAttack = false;
                        }
                        break;
                    }

                    case 419:
                    {
                        var t = ResolveTargetEnemySlot(caster, target, 419, valBonus, explicitSlot);
                        if (t != null && t.IsOccupied)
                        {
                            t.currentMonster.frozenTurns = Mathf.Max(t.currentMonster.frozenTurns, 2);
                            DealSpellToMonster(t, 12 + valBonus, target, caster, false, true);
                        }
                        break;
                    }

                    case 420:
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied)
                            {
                                es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, 2);
                                DealSpellToMonster(es, 10 + valBonus, target, caster, false, false);
                            }
                        }
                        break;

                    // --- 8. Lingering Buffs & Divine Wards (#421 - #440) ---
                    case 421:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 421, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.AddBonusDef(8 + valBonus / 2);
                            al.currentMonster.bubbleShield = true;
                        }
                        break;
                    }

                    case 422:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 422, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.bonusAtk += 5 + valBonus / 3;
                            al.currentMonster.AddBonusDef(8 + valBonus / 2);
                        }
                        break;
                    }

                    case 423:
                        caster.teamImmuneTurns = Mathf.Max(caster.teamImmuneTurns, 1);
                        break;

                    case 424:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 424, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.doubleStrike = true;
                            al.currentMonster.ApplyPermBuff(4 + valBonus / 2, 0);
                        }
                        break;
                    }

                    case 425:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 425, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.AddBonusDef(20 + valBonus);
                        }
                        caster.shield += 10 + valBonus / 2;
                        break;
                    }

                    case 426:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 426, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.currentDef = al.currentMonster.baseDef;
                            al.currentMonster.bonusAtk += 6 + valBonus / 2;
                        }
                        break;
                    }

                    case 427:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.AddBonusDef(6 + valBonus / 3);
                                a.currentMonster.bubbleShield = true;
                            }
                        }
                        break;

                    case 428:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 428, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.bonusAtk += (al.currentMonster.baseAtk + al.currentMonster.bonusAtk);
                            al.currentMonster.AddBonusDef(al.currentMonster.currentDef);
                        }
                        break;
                    }

                    case 429:
                        caster.HealLeader(25 + valBonus, target);
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied) a.currentMonster.AddBonusDef(4);
                        }
                        break;

                    case 430:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 430, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.AddBonusDef(12 + valBonus);
                        }
                        break;
                    }

                    case 431:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.bonusAtk += 4;
                                a.currentMonster.AddBonusDef(6);
                            }
                        }
                        caster.shield += 15 + valBonus;
                        break;

                    case 432:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.bonusAtk += 6;
                                a.currentMonster.canAttack = true;
                            }
                        }
                        break;

                    case 433:
                        caster.shield += 40 + valBonus;
                        caster.DrawCard();
                        break;

                    case 434:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 434, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.bubbleShield = true;
                            al.currentMonster.AddBonusDef(10);
                        }
                        break;
                    }

                    case 435:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.bonusAtk += 8 + valBonus / 2;
                                a.currentMonster.AddBonusDef(10 + valBonus / 2);
                            }
                        }
                        break;

                    case 436:
                        caster.HealLeader(50 + valBonus, target);
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied) a.currentMonster.HealDefense(15);
                        }
                        break;

                    case 437:
                        caster.shield += 60 + valBonus;
                        foreach (var es in enemiesAll)
                        {
                            if (es.IsOccupied) es.currentMonster.baseAtk = Mathf.Max(0, es.currentMonster.baseAtk - 5);
                        }
                        break;

                    case 438:
                    {
                        var al = ResolveTargetAllySlot(caster, target, 438, explicitSlot);
                        if (al != null && al.IsOccupied)
                        {
                            al.currentMonster.bonusAtk += 15 + valBonus;
                            al.currentMonster.AddBonusDef(20 + valBonus);
                            al.currentMonster.doubleStrike = true;
                        }
                        break;
                    }

                    case 439:
                        caster.shield += 80 + valBonus;
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.AddBonusDef(15);
                                a.currentMonster.bubbleShield = true;
                            }
                        }
                        break;

                    case 440:
                        foreach (var a in allies)
                        {
                            if (a.IsOccupied)
                            {
                                a.currentMonster.bonusAtk += 12 + valBonus;
                                a.currentMonster.AddBonusDef(15 + valBonus);
                                a.currentMonster.doubleStrike = true;
                            }
                        }
                        caster.HealLeader(60 + valBonus, target);
                        break;
                }
                return;
            }

            switch (spellCard.spellType)
            {
                // --- Legacy Fallbacks for any pre-#241 / synthetic test SpellTypes ---
                case SpellType.DirectDamage:
                case SpellType.ArcanePiercingShot:
                    ExecuteDirectDamageSpell(caster, target, legacyVal, spellCard.spellType == SpellType.ArcanePiercingShot);
                    break;

                case SpellType.BoardAOE:
                    ExecuteBoardAOESpell(target, legacyVal);
                    break;

                case SpellType.LeaderHeal:
                case SpellType.SupportBatteryHeal:
                    if (spellCard.spellType == SpellType.SupportBatteryHeal) caster.currentMana += 2;
                    caster.HealLeader(legacyVal, target);
                    foreach (var slot in allies) slot.currentMonster.HealDefense(12);
                    break;

                case SpellType.BoardBuff:
                case SpellType.CleanseAndFortify:
                case SpellType.DistributeShieldToWings:
                    foreach (var slot in allies)
                    {
                        slot.currentMonster.frozenTurns = 0;
                        slot.currentMonster.silencedTurns = 0;
                        slot.currentMonster.burnDmg = 0;
                        slot.currentMonster.poisonDmg = 0;
                        slot.currentMonster.weakenedTurns = 0;
                        slot.currentMonster.AddBonusDef(Mathf.Max(6, legacyVal / Mathf.Max(1, allies.Count)));
                    }
                    break;

                case SpellType.FreezeBoard:
                    foreach (var slot in enemiesAll)
                    {
                        slot.currentMonster.frozenTurns = Mathf.Max(slot.currentMonster.frozenTurns, 1);
                        slot.currentMonster.canAttack = false;
                        DealSpellToMonster(slot, legacyVal, target, caster, false, false);
                    }
                    break;

                case SpellType.DrawAndEnergy:
                case SpellType.DrawTwoAndStrike:
                    caster.DrawCard();
                    caster.DrawCard();
                    DealLeaderSpellDamage(target, Mathf.Max(6, legacyVal / 2));
                    break;

                case SpellType.LifeDrain:
                    DealLeaderSpellDamage(target, legacyVal);
                    caster.HealLeader(legacyVal, target);
                    break;

                case SpellType.ManaTheft:
                case SpellType.ManaStealAndAOE:
                    if (target.power > 1) target.power = Mathf.Max(1, target.power - 1);
                    caster.power++;
                    caster.currentMana++;
                    if (spellCard.spellType == SpellType.ManaStealAndAOE)
                    {
                        int aoeDmg = Mathf.Max(6, legacyVal / 3);
                        foreach (var es in enemiesAll) DealSpellToMonster(es, aoeDmg, target, caster, false, false);
                    }
                    break;

                case SpellType.ExecuteStrongest:
                    ExecuteStrongestEnemy(target);
                    break;

                case SpellType.ArcaneBlast:
                    ExecuteArcaneBlastSpell(target, legacyVal);
                    break;
            }
        }

        private void ExecuteDirectDamageSpell(PlayerState caster, PlayerState target, int damage, bool ignoreImmunity = false)
        {
            BoardSlot bestTargetSlot = null;
            int maxAtk = -1;

            foreach (var slot in target.slots)
            {
                if (slot != null && slot.IsOccupied)
                {
                    if (slot.currentMonster.baseAtk > maxAtk)
                    {
                        maxAtk = slot.currentMonster.baseAtk;
                        bestTargetSlot = slot;
                    }
                }
            }

            if (bestTargetSlot != null)
            {
                DealSpellToMonster(bestTargetSlot, damage, target, caster, ignoreImmunity, true);
                ShowMonsterDamageVfx(bestTargetSlot, damage, target == humanPlayer);
            }
            else
            {
                DealLeaderSpellDamage(target, damage);
            }
        }

        private void ExecuteBoardAOESpell(PlayerState target, int damage)
        {
            bool anyHit = false;
            var caster = (target == humanPlayer) ? aiPlayer : humanPlayer;
            foreach (var slot in target.slots)
            {
                if (slot != null && slot.IsOccupied)
                {
                    anyHit = true;
                    DealSpellToMonster(slot, damage, target, caster, false, false);
                    ShowMonsterDamageVfx(slot, damage, target == humanPlayer);
                }
            }

            if (!anyHit)
            {
                DealLeaderSpellDamage(target, damage);
            }
        }

        private void ExecuteStrongestEnemy(PlayerState target)
        {
            BoardSlot strongest = null;
            int highestThreat = -1;

            foreach (var slot in target.slots)
            {
                if (slot != null && slot.IsOccupied)
                {
                    int threat = slot.currentMonster.baseAtk * 2 + slot.currentMonster.currentDef;
                    if (threat > highestThreat)
                    {
                        highestThreat = threat;
                        strongest = slot;
                    }
                }
            }

            if (strongest != null)
            {
                string monsterName = strongest.currentMonster.data.name;
                var caster = (target == humanPlayer) ? aiPlayer : humanPlayer;
                strongest.currentMonster.currentDef = 0;
                CombatSystem.Instance.HandleMonsterDeath(target, caster, strongest.slotIndex, strongest.currentMonster, null);
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.LogCombatMessage($"💀 Execution Spell banished Monster [{monsterName}] to the graveyard!");
                }
            }
            else
            {
                DealLeaderSpellDamage(target, 30);
            }
        }

        private void ExecuteArcaneBlastSpell(PlayerState target, int totalDamage)
        {
            int occupiedCount = 0;
            foreach (var slot in target.slots)
            {
                if (slot != null && slot.IsOccupied) occupiedCount++;
            }

            var caster = (target == humanPlayer) ? aiPlayer : humanPlayer;
            if (occupiedCount > 0)
            {
                int dmgPerMonster = Mathf.Max(8, totalDamage / (occupiedCount + 1));
                foreach (var slot in target.slots)
                {
                    if (slot != null && slot.IsOccupied)
                    {
                        DealSpellToMonster(slot, dmgPerMonster, target, caster, false, false);
                    }
                }
                DealLeaderSpellDamage(target, dmgPerMonster);
            }
            else
            {
                DealLeaderSpellDamage(target, totalDamage);
            }
        }

        /// <summary>
        /// Unified Shared Arena State Transition (used by both 1-Mana Environment cards
        /// and the 20 Domain Herald Tier 6-7 Monster `env_summon` passives):
        ///   - Neutral -> Activate new Shared Environment at Level 1 (Permanent)
        ///   - Same Element -> Escalate Level (1 -> 2 -> 3)
        ///   - Different Element -> Downgrade Level (3 -> 2 -> 1 -> Neutral)
        /// Pure-Positive Monster-Only Rules: ZERO On-Play Surges, ZERO Spell/Commander effects, ZERO Foreign penalties!
        /// </summary>
        public bool ApplySharedEnvironmentChange(PlayerState caster, string elemName, string sourceName, CardData logCard = null)
        {
            string normElem = EnvironmentCardData.NormalizeElement(elemName);
            if (string.IsNullOrEmpty(normElem)) return false;
            string actorName = caster != null ? caster.playerName : "Arena";
            string srcLabel = string.IsNullOrEmpty(sourceName) ? $"{normElem} Environment" : sourceName;

            if (activeEnvironment == null)
            {
                activeEnvironment = new EnvironmentCardData(normElem, 1);
                activeEnvironmentCard = activeEnvironment;
                activeEnvironmentOwner = "Shared Arena";
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ShowEnvironmentBanner(activeEnvironment, actorName, "activated");
                    BattleUIManager.Instance.LogCombatMessage($"🌍 [{actorName}] activated shared [{activeEnvironment.name}] via [{srcLabel}] (Level 1 • Permanent)! {activeEnvironment.GetPerkSummary()}", logCard ?? activeEnvironment);
                }
            }
            else if (EnvironmentCardData.AreSameElement(activeEnvironment.buffedElement, normElem) ||
                     EnvironmentCardData.AreSameElement(activeEnvironment.element, normElem))
            {
                int prevLvl = activeEnvironment.level;
                activeEnvironment.UpgradeLevel();
                activeEnvironmentCard = activeEnvironment;
                activeEnvironmentOwner = "Shared Arena";
                if (BattleUIManager.Instance != null)
                {
                    string actionVerb = prevLvl >= 3 ? "reinforced" : "escalated";
                    BattleUIManager.Instance.ShowEnvironmentBanner(activeEnvironment, actorName, actionVerb);
                    string msg = prevLvl >= 3
                        ? $"⚡ [{actorName}] reinforced shared [{activeEnvironment.name}] via [{srcLabel}] at Level 3 (Permanent)!"
                        : $"⚡ [{actorName}] escalated shared [{activeEnvironment.name}] via [{srcLabel}] from Level {prevLvl} to Level {activeEnvironment.level} (Permanent)!";
                    BattleUIManager.Instance.LogCombatMessage(msg, logCard ?? activeEnvironment);
                }
            }
            else
            {
                int prevLvl = activeEnvironment.level;
                string oldEnvName = activeEnvironment.name;
                bool clearedToNeutral = activeEnvironment.DowngradeLevel();
                if (!clearedToNeutral)
                {
                    activeEnvironmentCard = activeEnvironment;
                    activeEnvironmentOwner = "Shared Arena";
                    if (BattleUIManager.Instance != null)
                    {
                        BattleUIManager.Instance.ShowEnvironmentBanner(activeEnvironment, actorName, "weakened");
                        BattleUIManager.Instance.LogCombatMessage($"🛡️ [{actorName}] countered shared [{activeEnvironment.name}] with [{srcLabel}]! Dropped from Level {prevLvl} to Level {activeEnvironment.level} (Permanent).", logCard ?? activeEnvironment);
                    }
                }
                else
                {
                    activeEnvironment = null;
                    activeEnvironmentCard = null;
                    activeEnvironmentOwner = "";
                    if (BattleUIManager.Instance != null)
                    {
                        BattleUIManager.Instance.LogCombatMessage($"☀️ [{actorName}] countered with [{srcLabel}] and neutralized [{oldEnvName}] (Level 1 -> No Active Environment)!", logCard);
                    }
                }
            }

            // Sync Light/Desert continuous DEF aura cleanly across both boards (reverts automatically on counter/neutralize)
            V2CardMechanicsEngine.SyncEnvironmentDefAura();

            if (activeEnvironment != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayEnvironmentActivate(activeEnvironment);
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.UpdateEnvironmentVisuals();
                BattleUIManager.Instance.UpdateUI();
            }

            return true;
        }

        public bool PlayEnvironmentCard(PlayerState player, CardData envCard)
        {
            if (envCard == null || envCard.cardType != CardType.Environment) return false;

            if (IsEnvironmentLocked())
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                int rem = DuoModeManager.Instance != null ? DuoModeManager.Instance.environmentLockTurnsRemaining : 1;
                BattleUIManager.Instance?.LogCombatMessage($"🌪️ [2v2 Environment Lock] Arena weather is locked for {rem} more turn(s)!");
                return false;
            }

            if (V2CardMechanicsEngine.IsSelfEnvironmentBanned(player))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                BattleUIManager.Instance?.LogCombatMessage($"❌ Covenant [{player.activeCovenant?.name}] forbids playing Environment cards!");
                return false;
            }
            if (!V2CardMechanicsEngine.CanPlayerPlayAnyCard(player, out string playReason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                BattleUIManager.Instance?.LogCombatMessage($"❌ {playReason}");
                return false;
            }

            int effCost = player.GetEffectiveCardCost(envCard);
            if (effCost > player.currentMana)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.LogCombatMessage($"❌ Not enough Mana to activate [{envCard.name}]! (Req: {effCost}💧, Avail: {player.currentMana}💧)");
                }
                return false;
            }

            bool simKeepHand = isSimulatorMode && player == humanPlayer;
            player.currentMana -= effCost;
            player.RecordManaSpent(effCost);
            player.ConsumeCardDiscount(envCard);
            if (!simKeepHand)
                player.hand.Remove(envCard);
            else
                player.currentMana = Mathf.Max(20, player.currentMana);
            if (envCard.id < 9000) player.graveyard.Add(simKeepHand ? (CloneCardById(envCard.id) ?? envCard) : envCard);

            // Pure-Positive Environment Transition (ZERO On-Play Surges, ZERO Spell/Commander effects)
            player.hsSpecialPlayedTurn = true;
            var envOpp = (player == humanPlayer) ? aiPlayer : humanPlayer;
            if (!V2CardMechanicsEngine.TryTriggerHiddenStances(envOpp, player, "special_card", specialType: "environment"))
            {
                ApplySharedEnvironmentChange(player, envCard.element, envCard.name, envCard);
                if (isDuoMode && DuoModeManager.Instance != null)
                {
                    DuoModeManager.Instance.OnEnvironmentChangedInDuo();
                }
                // V4.3 Reform #11: Instant Pure Matching-Element Monster Surge on play (ZERO draw, ZERO Leader HP, ZERO enemy touch!)
                string eEl = envCard.element ?? "";
                if (EnvironmentCardData.AreSameElement(eEl, "Electric"))
                {
                    player.turnSkillCostDiscount += 1;
                }
                else if (player.slots != null)
                {
                    foreach (var s in player.slots)
                    {
                        if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive || s.currentMonster.data == null) continue;
                        var am = s.currentMonster;
                        if (!EnvironmentCardData.AreSameElement(am.data.element, eEl)) continue;
                        if (EnvironmentCardData.AreSameElement(eEl, "Fire") && !am.IsBarrier && !am.IsAtkLocked) am.ApplyPermBuff(4, 0);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Water")) { am.burnDmg = 0; am.poisonDmg = 0; am.bleedDmg = 0; am.frozenTurns = 0; am.silencedTurns = 0; am.rootedTurns = 0; am.HealDefense(12); }
                        else if (EnvironmentCardData.AreSameElement(eEl, "Nature")) am.ApplyPermBuff(0, 6);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Ice")) am.ApplyPermBuff(0, 8);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Earth")) am.ApplyPermBuff(0, 10);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Dark")) am.ApplyPermBuff(5, 0);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Light")) { am.burnDmg = 0; am.poisonDmg = 0; am.bleedDmg = 0; am.frozenTurns = 0; am.silencedTurns = 0; am.rootedTurns = 0; am.ApplyPermBuff(0, 8); }
                        else if (EnvironmentCardData.AreSameElement(eEl, "Air") && !am.IsBarrier && !am.IsAtkLocked) am.ApplyPermBuff(6, 0);
                        else if (EnvironmentCardData.AreSameElement(eEl, "Sand")) am.ApplyPermBuff(0, 5);
                    }
                }
            }

            // V2 Constitution Rule #36: Shared 1-Mana Environment cards do NOT grant bonus card draw on play
            player.cardsPlayedThisTurn++;

            CheckGameOver();
            EvaluateAutoEndTurn();
            return true;
        }

        public bool PlayCovenantCard(PlayerState player, CardData covCard)
        {
            if (player == null || covCard == null) return false;
            bool ok = V2CardMechanicsEngine.PlayCovenantCard(player, covCard);
            if (ok)
            {
                player.hsSpecialPlayedTurn = true;
                var covOpp = (player == humanPlayer) ? aiPlayer : humanPlayer;
                V2CardMechanicsEngine.TryTriggerHiddenStances(covOpp, player, "special_card", specialType: "covenant");
                bool isHumanCov = (player == humanPlayer);
                BattleUIManager.Instance?.PlayCovenantVfxOverlay(covCard, isHumanCov);
                CheckGameOver();
                EvaluateAutoEndTurn();
            }
            return ok;
        }

        public bool PlayLeaderCard(PlayerState player, CardData leaderCard)
        {
            if (player == null || leaderCard == null) return false;
            bool isLeader = leaderCard.cardType == CardType.Leader ||
                            string.Equals(leaderCard.card_type, "leader", StringComparison.OrdinalIgnoreCase);
            if (!isLeader) return false;

            if (V2CardMechanicsEngine.IsSelfEnvironmentBanned(player))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                BattleUIManager.Instance?.LogCombatMessage($"❌ Covenant [{player.activeCovenant?.name}] forbids playing Environment cards!");
                return false;
            }
            if (!V2CardMechanicsEngine.CanPlayerPlayAnyCard(player, out string playReason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                BattleUIManager.Instance?.LogCombatMessage($"❌ {playReason}");
                return false;
            }

            string spiritTitle = MonsterArtLoader.FormatSpiritTitle(leaderCard);

            int effCost = player.GetEffectiveCardCost(leaderCard);
            if (effCost > player.currentMana)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.LogCombatMessage($"❌ Not enough Mana to summon Commander Spirit [{spiritTitle}]! (Req: {effCost}💧, Avail: {player.currentMana}💧)", leaderCard);
                }
                return false;
            }

            bool simKeepHand = isSimulatorMode && player == humanPlayer;
            player.currentMana -= effCost;
            player.RecordManaSpent(effCost);
            player.ConsumeCardDiscount(leaderCard);
            if (!simKeepHand)
                player.hand.Remove(leaderCard);
            else
                player.currentMana = Mathf.Max(20, player.currentMana);
            player.cardsPlayedThisTurn++;

            if (player.activeLeader != null)
            {
                player.graveyard.Add(player.activeLeader);
            }

            CardData deployedLeader = simKeepHand ? (CloneCardById(leaderCard.id) ?? leaderCard) : leaderCard;
            player.activeLeader = deployedLeader;
            MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(leaderCard);

            if (BattleUIManager.Instance != null)
            {
                string who = (player == humanPlayer) ? "You" : "Enemy";
                Color spiritColor = MonsterArtLoader.GetSpiritCategoryColor(leaderCard, player == humanPlayer);
                BattleUIManager.Instance.LogCombatMessage($"🔥 [{who}] summoned Commander Spirit [{spiritTitle}] to the Spirit Altar!", leaderCard);
                BattleUIManager.Instance.UpdateLeaderSlotsUI();
                if (player == humanPlayer && BattleUIManager.Instance.playerSpiritController != null)
                    BattleUIManager.Instance.playerSpiritController.TriggerSummonFlare();
                else if (player != humanPlayer && BattleUIManager.Instance.enemySpiritController != null)
                    BattleUIManager.Instance.enemySpiritController.TriggerSummonFlare();
            }

            var opponent = (player == humanPlayer) ? aiPlayer : humanPlayer;
            player.hsSpecialPlayedTurn = true;
            V2CardMechanicsEngine.TryTriggerHiddenStances(opponent, player, "special_card", specialType: "leader");
            V2CardMechanicsEngine.ApplyV2LeaderOnSummon(player, opponent, deployedLeader);
            CommanderSpiritEffects.ApplyOnSummoned(player, opponent, deployedLeader);
            CheckGameOver();

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.UpdateUI();
            }

            EvaluateAutoEndTurn();
            return true;
        }

        #endregion

        public void OnPlayerExecuteAttackButton()
        {
            if (!isPlayerTurn || currentPhase != GamePhase.ActionPhase) return;

            if (V2CardMechanicsEngine.IsNormalAttackBanned(humanPlayer))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.LogCombatMessage($"🚫 Covenant [{humanPlayer.activeCovenant.name}] forbids normal attacks this turn!");
                    BattleUIManager.Instance.UpdateUI();
                }
                return;
            }

            bool hasReadyAttackers = CombatSystem.Instance != null && CombatSystem.Instance.HasAnyLegalAttacker(humanPlayer, aiPlayer, activeEnvironment);

            if (!hasReadyAttackers)
            {
                if (BattleUIManager.Instance != null)
                {
                    string noAtkMsg = V2CardMechanicsEngine.IsFaceAttackBanned(humanPlayer)
                        ? $"⚠️ No legal targets to attack right now (Covenant [{humanPlayer.activeCovenant?.name}] forbids direct Commander attacks)!"
                        : "⚠️ No monsters on the board are ready to attack right now!";
                    BattleUIManager.Instance.LogCombatMessage(noAtkMsg);
                    BattleUIManager.Instance.UpdateUI();
                }
                return;
            }

            currentPhase = GamePhase.CombatPhase;
            MonsterCardGame.Audio.SoundManager.Instance?.PlayCombatStart();

            StartCoroutine(CombatSystem.Instance.ExecuteCombatPhaseAnimated(humanPlayer, aiPlayer, activeEnvironment, () =>
            {
                CheckGameOver();
                if (currentPhase != GamePhase.GameOver)
                {
                    EndTurn();
                }
            }));
        }

        /// <summary>
        /// Returns true if the human player still has at least one legal tactical action this turn:
        /// sacrificing a card, playing an affordable card with valid placement, or triggering a Ready board ability.
        /// </summary>
        public bool HasAnyRemainingPlayerAction()
        {
            if (!isPlayerTurn || currentPhase != GamePhase.ActionPhase || humanPlayer == null)
                return false;

            // 1. Sacrifice available (1x/turn, UNBOUNDED Aether — never locks at 6/7/10!)
            if (!humanPlayer.hasSacrificedThisTurn && humanPlayer.denyDrawSacTurns <= 0 &&
                humanPlayer.power < V2CardMechanicsEngine.GetPlayerManaCap(humanPlayer) &&
                humanPlayer.hand != null && humanPlayer.hand.Count > 0)
                return true;

            // 1.5 Aether Draw button available (2 Mana -> +1 Card, 1x/turn every turn!)
            if (humanPlayer.CanAetherDraw(out _))
                return true;

            // 2. Affordable playable card in hand
            bool canPlayAnyCardNow = V2CardMechanicsEngine.CanPlayerPlayAnyCard(humanPlayer, out _);
            bool canAddMonsterToBoard = V2CardMechanicsEngine.CanAddMonsterToBoard(humanPlayer);

            if (canPlayAnyCardNow && humanPlayer.hand != null)
            {
                foreach (var c in humanPlayer.hand)
                {
                    if (c == null) continue;
                    int effCost = humanPlayer.GetEffectiveCardCost(c);
                    if (effCost > humanPlayer.currentMana) continue;

                    if (c.cardType == CardType.Spell)
                    {
                        if (IsSpellPlayable(humanPlayer, aiPlayer, c, out _))
                            return true;
                    }
                    else if (c.cardType == CardType.Monster)
                    {
                        if (canAddMonsterToBoard && V2CardMechanicsEngine.CanPlayerSummonMonster(humanPlayer, c, out _))
                            return true;
                    }
                    else
                    {
                        return true;
                    }
                }
            }

            // 3. Ready monster ability on board
            if (CombatSystem.Instance != null && humanPlayer.slots != null)
            {
                for (int i = 0; i < humanPlayer.slots.Length; i++)
                {
                    if (CombatSystem.Instance.GetAbilityState(humanPlayer, aiPlayer, i, out _, out _) == CombatSystem.AbilityReadyState.Ready)
                        return true;
                }
            }

            return false;
        }

        public void CancelAutoEndTurn()
        {
            if (autoEndTurnCoroutine != null)
            {
                StopCoroutine(autoEndTurnCoroutine);
                autoEndTurnCoroutine = null;
            }
        }

        public void EvaluateAutoEndTurn(float delay = 0.65f)
        {
            CancelAutoEndTurn();
            if (isSimulatorMode || isCoachReplayMode) return;
            if (!isPlayerTurn || currentPhase != GamePhase.ActionPhase || isEndingPlayerTurnPending) return;
            if (!HasAnyRemainingPlayerAction())
            {
                autoEndTurnCoroutine = StartCoroutine(AutoEndTurnCoroutine(delay));
            }
        }

        private System.Collections.IEnumerator AutoEndTurnCoroutine(float delay)
        {
            yield return new WaitForSeconds(delay);
            autoEndTurnCoroutine = null;

            if (!isPlayerTurn || currentPhase != GamePhase.ActionPhase) yield break;
            if (HasAnyRemainingPlayerAction())
            {
                BattleUIManager.Instance?.UpdateUI();
                yield break;
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.LogCombatMessage("⚡ No available actions remaining — ending turn automatically...");
                BattleUIManager.Instance.DeselectHandCards();
                BattleUIManager.Instance.ClearBoardSelection();
            }

            if (MonsterCardGame.Audio.SoundManager.Instance != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance.PlayTurnEnd();
            }

            OnPlayerEndTurn();
        }

        public bool OnPlayerAetherDrawClicked()
        {
            if (!CanHumanTakeAction || humanPlayer == null)
                return false;

            if (!humanPlayer.TryAetherDraw(out string reason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (BattleUIManager.Instance != null && !string.IsNullOrEmpty(reason))
                {
                    BattleUIManager.Instance.LogCombatMessage($"⚠️ [Aether Well] {reason}");
                }
                return false;
            }

            CancelAutoEndTurn();
            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.LogCombatMessage($"✨ [Aether Well] Spent {PlayerState.AetherDrawCost} Mana to draw an extra card! (Mana: {humanPlayer.currentMana} | Aether: {humanPlayer.power})");
                BattleUIManager.Instance.UpdateUI();
            }
            EvaluateAutoEndTurn();
            return true;
        }

        public void OnPlayerEndTurn()
        {
            if (!isPlayerTurn || currentPhase != GamePhase.ActionPhase) return;
            if (isEndingPlayerTurnPending) return;
            isEndingPlayerTurnPending = true;
            CancelAutoEndTurn();
            BattleUIManager.Instance?.DeselectHandCards();
            BattleUIManager.Instance?.UpdateUI();

            if (isDuoMode && DuoModeManager.Instance != null && DuoModeManager.Instance.isPartnerTurnExecuting)
            {
                StartCoroutine(DuoModeManager.Instance.WaitForPartnerThenCombat(this, ExecutePlayerSideCombatAndEndTurn));
                return;
            }

            ExecutePlayerSideCombatAndEndTurn();
        }

        private void ExecutePlayerSideCombatAndEndTurn()
        {
            if (currentPhase != GamePhase.ActionPhase || !isPlayerTurn) return;
            bool hasReadyAttackers = CombatSystem.Instance != null && CombatSystem.Instance.HasAnyLegalAttacker(humanPlayer, aiPlayer, activeEnvironment);

            if (hasReadyAttackers)
            {
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.LogCombatMessage("⚔️ Automatically executing ready monster attacks before ending turn...");
                }

                currentPhase = GamePhase.CombatPhase;
                MonsterCardGame.Audio.SoundManager.Instance?.PlayCombatStart();

                StartCoroutine(CombatSystem.Instance.ExecuteCombatPhaseAnimated(humanPlayer, aiPlayer, activeEnvironment, () =>
                {
                    CheckGameOver();
                    if (currentPhase != GamePhase.GameOver)
                    {
                        EndTurn();
                    }
                }));
            }
            else
            {
                EndTurn();
            }
        }

        public void EndTurn()
        {
            if (!isPlayerTurn)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayTurnEnd();
            }
            CancelAutoEndTurn();
            isEndingPlayerTurnPending = false;
            DuoModeManager.Instance?.StopAllDuoTurnCoroutines();
            currentPhase = GamePhase.TurnEnd;

            var activePlayer = isPlayerTurn ? humanPlayer : aiPlayer;
            var otherPlayer = isPlayerTurn ? aiPlayer : humanPlayer;
            V2CardMechanicsEngine.ApplyTurnEndV2Rules(activePlayer, otherPlayer, currentTurn);

            // Shared Environment cards are permanent until downgraded to Neutral by a different element (never expire by turn count).

            CheckGameOver();

            if (currentPhase != GamePhase.GameOver)
            {
                isPlayerTurn = !isPlayerTurn;
                currentTurn++;
                if (BattleUIManager.Instance != null)
                {
                    try
                    {
                        BattleUIManager.Instance.ClearBoardSelection();
                        BattleUIManager.Instance.UpdateUI();
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"⚠️ UI refresh error during EndTurn transition (recovered safely): {ex.Message}");
                    }
                }
                StartTurn();
            }
        }

        public void CheckGameOver()
        {
            if (currentPhase == GamePhase.GameOver) return;

            if (isSimulatorMode)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive)
                {
                    BattleUIManager.Instance?.LogCombatMessage(
                        $"🧪 [SIMULATOR] Lethal HP reached (You: {humanPlayer.currentHp} HP | Enemy: {aiPlayer.currentHp} HP) — Sandbox stays open for inspection.");
                }
                return;
            }

            if (humanPlayer != null && aiPlayer != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.UpdateBattleBgmIntensity(
                    humanPlayer.currentHp, humanPlayer.maxHp,
                    aiPlayer.currentHp, aiPlayer.maxHp,
                    currentTurn);
            }

            if (isCoachReplayMode)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive)
                {
                    currentPhase = GamePhase.GameOver;
                    bool bottomWon = (!aiPlayer.IsAlive && !humanPlayer.IsAlive)
                        ? (humanPlayer.currentHp >= aiPlayer.currentHp)
                        : !aiPlayer.IsAlive;
                    string winnerName = bottomWon ? humanPlayer.playerName : aiPlayer.playerName;
                    BattleUIManager.Instance?.LogCombatMessage(
                        $"🏁 [AI COACH REPLAY] MATCH COMPLETE on Turn {currentTurn}! Winner: {winnerName} (Bottom {humanPlayer.currentHp} HP vs Top {aiPlayer.currentHp} HP).");
                    AICoachReplayManager.Instance?.OnMatchEnded(bottomWon, winnerName, currentTurn, humanPlayer.currentHp, aiPlayer.currentHp);
                }
                return;
            }

            if (!aiPlayer.IsAlive && !humanPlayer.IsAlive)
            {
                // V2 Constitution Rule #8: On simultaneous double KO (e.g. Round 41+ Sudden Death), higher HP wins
                bool playerWonTie = humanPlayer.currentHp >= aiPlayer.currentHp;
                currentPhase = GamePhase.GameOver;
                isMatchStarted = false;
                MonsterCardGame.Audio.SoundManager.Instance?.StopBattleBgm(0.6f);
                if (playerWonTie) MonsterCardGame.Audio.SoundManager.Instance?.PlayVictory();
                else MonsterCardGame.Audio.SoundManager.Instance?.PlayDefeat();
                string envName = activeEnvironment != null ? activeEnvironment.name : "Stable Weather ☀️";
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ShowGameOverScreen(playerWonTie, currentTurn, humanPlayer.currentHp, aiPlayer.currentHp,
                        humanPlayer.monstersSummonedTotal, playerSpellsCastCount, envName, humanPlayer.power);
                }
                return;
            }

            if (!aiPlayer.IsAlive)
            {
                currentPhase = GamePhase.GameOver;
                isMatchStarted = false;
                MonsterCardGame.Audio.SoundManager.Instance?.StopBattleBgm(0.6f);
                MonsterCardGame.Audio.SoundManager.Instance?.PlayVictory();
                string envName = activeEnvironment != null ? activeEnvironment.name : "Stable Weather ☀️";
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ShowGameOverScreen(true, currentTurn, humanPlayer.currentHp, aiPlayer.currentHp,
                        humanPlayer.monstersSummonedTotal, playerSpellsCastCount, envName, humanPlayer.power);
                }
            }
            else if (!humanPlayer.IsAlive)
            {
                currentPhase = GamePhase.GameOver;
                isMatchStarted = false;
                MonsterCardGame.Audio.SoundManager.Instance?.StopBattleBgm(0.6f);
                MonsterCardGame.Audio.SoundManager.Instance?.PlayDefeat();
                string envName = activeEnvironment != null ? activeEnvironment.name : "Stable Weather ☀️";
                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ShowGameOverScreen(false, currentTurn, humanPlayer.currentHp, aiPlayer.currentHp,
                        humanPlayer.monstersSummonedTotal, playerSpellsCastCount, envName, humanPlayer.power);
                }
            }
        }

        public void RestartGame()
        {
            CancelAutoEndTurn();
            isEndingPlayerTurnPending = false;
            aiOpponent?.StopAllCoroutines();
            CombatSystem.Instance?.StopAllCoroutines();
            DuoModeManager.Instance?.StopAllDuoTurnCoroutines();
            for (int i = 0; i < humanPlayer.slots.Length; i++)
            {
                if (humanPlayer.slots[i] != null) humanPlayer.slots[i].ClearSlot();
                if (aiPlayer.slots[i] != null) aiPlayer.slots[i].ClearSlot();
            }

            playerSpellsCastCount = 0;
            activeEnvironment = null;
            activeEnvironmentCard = null;
            activeEnvironmentOwner = "";
            if (humanPlayer != null)
            {
                humanPlayer.activeLeader = null;
                humanPlayer.activeCovenant = null;
            }
            if (aiPlayer != null)
            {
                aiPlayer.activeLeader = null;
                aiPlayer.activeCovenant = null;
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ClearCombatLog();
                BattleUIManager.Instance.ClearFlightAnimations();
                if (BattleUIManager.Instance.gameOverPanel != null)
                {
                    BattleUIManager.Instance.gameOverPanel.SetActive(false);
                }
                BattleUIManager.Instance.DeselectHandCards();
                BattleUIManager.Instance.ClearBoardSelection();
            }

            AdvanceToNextOpponent();
            StartGame();
        }

        // =========================================================================
        // CARD QA SIMULATOR SANDBOX MODE (Non-Destructive Virtual Battlefield)
        // =========================================================================
        public void StartSimulatorMode()
        {
            CancelAutoEndTurn();
            StopAllCoroutines();
            isSimulatorMode = true;
            isCoachReplayMode = false;
            isMatchStarted = true;
            matchCounter++;

            if (masterCardIndex.Count == 0)
            {
                LoadMonsterDatabase();
            }

            // Clear all slots, hands, graveyards, and global slots cleanly
            for (int i = 0; i < humanPlayer.slots.Length; i++)
            {
                if (humanPlayer.slots[i] != null) humanPlayer.slots[i].ClearSlot();
                if (aiPlayer.slots[i] != null) aiPlayer.slots[i].ClearSlot();
            }

            // Provide a small fallback deck so cards that draw from deck ("Draw 1/2 cards") still work cleanly!
            var fallbackDeckA = new List<CardData>();
            var fallbackDeckB = new List<CardData>();
            int added = 0;
            foreach (var m in allMonsters)
            {
                if (m == null) continue;
                fallbackDeckA.Add(CloneMonsterCard(m));
                fallbackDeckB.Add(CloneMonsterCard(m));
                added++;
                if (added >= 40) break;
            }

            humanPlayer.InitializeDeck(fallbackDeckA);
            aiPlayer.InitializeDeck(fallbackDeckB);
            humanPlayer.hand.Clear();
            aiPlayer.hand.Clear();
            humanPlayer.graveyard.Clear();
            aiPlayer.graveyard.Clear();

            humanPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            humanPlayer.getCardDrawWeightMultiplier = null;
            humanPlayer.onCardDrawnCallback = null;
            humanPlayer.onCardDrawnToHand = null;
            humanPlayer.onOldestCardBurned = null;

            aiPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            aiPlayer.getCardDrawWeightMultiplier = null;
            aiPlayer.onCardDrawnCallback = null;
            aiPlayer.onCardDrawnToHand = null;
            aiPlayer.onOldestCardBurned = null;

            humanPlayer.playerName = "QA Tester (You)";
            aiPlayer.playerName = "Sandbox Opponent [Simulator]";

            activeEnvironment = null;
            activeEnvironmentCard = null;
            activeEnvironmentOwner = "";
            humanPlayer.activeLeader = null;
            aiPlayer.activeLeader = null;
            humanPlayer.activeCovenant = null;
            aiPlayer.activeCovenant = null;

            humanPlayer.maxHp = 400;
            humanPlayer.currentHp = 400;
            humanPlayer.power = 20;
            humanPlayer.currentMana = 20;
            humanPlayer.hasSacrificedThisTurn = false;
            humanPlayer.hasAetherDrawnThisTurn = false;

            aiPlayer.maxHp = 400;
            aiPlayer.currentHp = 400;
            aiPlayer.power = 20;
            aiPlayer.currentMana = 20;

            isPlayerTurn = true;
            currentTurn = 1;
            currentPhase = GamePhase.ActionPhase;

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ClearCombatLog();
                BattleUIManager.Instance.ClearFlightAnimations();
                if (BattleUIManager.Instance.gameOverPanel != null)
                {
                    BattleUIManager.Instance.gameOverPanel.SetActive(false);
                }
                BattleUIManager.Instance.DeselectHandCards();
                BattleUIManager.Instance.ClearBoardSelection();
                BattleUIManager.Instance.LogCombatMessage("🧪 [CARD SIMULATOR] Virtual QA Sandbox Ready! Unlimited Mana (20) • Place allies/enemies & test every card in order.");
                BattleUIManager.Instance.UpdateUI();
            }
        }

        public void ExitSimulatorMode()
        {
            CancelAutoEndTurn();
            StopAllCoroutines();
            isSimulatorMode = false;
            isMatchStarted = false;
        }

        // =========================================================================
        // AI COACH REPLAY MODE (Step-by-Step AI vs AI with Both Hands Open Face-Up)
        // =========================================================================
        public void StartCoachReplayMode(
            List<int> deckIdsP1,
            List<int> deckIdsP2,
            string nameP1,
            string nameP2,
            int deterministicSeed)
        {
            CancelAutoEndTurn();
            StopAllCoroutines();
            if (aiOpponent != null) aiOpponent.StopAllCoroutines();
            if (CombatSystem.Instance != null) CombatSystem.Instance.StopAllCoroutines();

            isSimulatorMode = false;
            isCoachReplayMode = true;
            isMatchStarted = true;
            matchCounter++;
            playerSpellsCastCount = 0;

            if (masterCardIndex.Count == 0)
            {
                LoadMonsterDatabase();
            }
            LoadV2Roster41(forceReload: false);

            // Deterministic seed ensures "Restart Same Deal" reproduces the exact opening hands & RNG!
            UnityEngine.Random.InitState(deterministicSeed);

            for (int i = 0; i < humanPlayer.slots.Length; i++)
            {
                if (humanPlayer.slots[i] != null) humanPlayer.slots[i].ClearSlot();
                if (aiPlayer.slots[i] != null) aiPlayer.slots[i].ClearSlot();
            }

            var deckA = (deckIdsP1 != null && deckIdsP1.Count > 0) ? BuildDeckFromIds(deckIdsP1) : BuildPlayerSelectedDeck();
            var deckB = (deckIdsP2 != null && deckIdsP2.Count > 0) ? BuildDeckFromIds(deckIdsP2) : BuildAIOpponentDeck();

            humanPlayer.playerName = string.IsNullOrEmpty(nameP1) ? "Bottom AI [Master V3]" : nameP1;
            aiPlayer.playerName = string.IsNullOrEmpty(nameP2) ? "Top AI [Master V3]" : nameP2;

            ResetPlayerForCoachReplay(humanPlayer);
            ResetPlayerForCoachReplay(aiPlayer);

            humanPlayer.InitializeDeck(deckA);
            aiPlayer.InitializeDeck(deckB);
            humanPlayer.hand.Clear();
            aiPlayer.hand.Clear();
            humanPlayer.graveyard.Clear();
            aiPlayer.graveyard.Clear();

            humanPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            humanPlayer.getCardDrawWeightMultiplier = null;
            humanPlayer.onCardDrawnCallback = null;
            humanPlayer.onCardDrawnToHand = null;
            humanPlayer.onOldestCardBurned = null;

            aiPlayer.onDeckExhaustedRefill = RefillPlayerDeck;
            aiPlayer.getCardDrawWeightMultiplier = null;
            aiPlayer.onCardDrawnCallback = null;
            aiPlayer.onCardDrawnToHand = null;
            aiPlayer.onOldestCardBurned = null;

            activeEnvironment = null;
            activeEnvironmentCard = null;
            activeEnvironmentOwner = "";

            int p1Draws = Mathf.Max(0, firstPlayerOpeningHand);
            int p2Draws = Mathf.Max(0, secondPlayerOpeningHand);
            for (int i = 0; i < p1Draws; i++) humanPlayer.DrawCard();
            for (int i = 0; i < p2Draws; i++) aiPlayer.DrawCard();
            humanPlayer.handDrawnTurn.Clear();
            aiPlayer.handDrawnTurn.Clear();

            isPlayerTurn = true;
            currentTurn = 1;

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ClearCombatLog();
                BattleUIManager.Instance.ClearFlightAnimations();
                if (BattleUIManager.Instance.gameOverPanel != null)
                {
                    BattleUIManager.Instance.gameOverPanel.SetActive(false);
                }
                BattleUIManager.Instance.DeselectHandCards();
                BattleUIManager.Instance.ClearBoardSelection();
                BattleUIManager.Instance.LogCombatMessage(
                    $"🎬 [AI COACH REPLAY] {humanPlayer.playerName} vs {aiPlayer.playerName} (Seed #{deterministicSeed}) • Both hands open face-up! Press NEXT STEP or [Space] to step action-by-action.");
            }

            StartTurn();

            if (BattleUIManager.Instance != null && humanPlayer.hand != null && humanPlayer.hand.Count > 0)
            {
                BattleUIManager.Instance.ShowCardDetails(humanPlayer.hand[0]);
            }
        }

        private static void ResetPlayerForCoachReplay(PlayerState p)
        {
            if (p == null) return;
            p.maxHp = 400;
            p.currentHp = 400;
            p.shield = 0;
            p.power = 0;
            p.currentMana = 0;
            p.lockedManaNext = 0;
            p.hasSacrificedThisTurn = false;
            p.hasAetherDrawnThisTurn = false;
            p.fatigueCount = 0;
            p.monstersSummonedTotal = 0;
            p.denyDrawSacTurns = 0;
            p.teamImmuneTurns = 0;
            p.freeSkillBonus = 0;
            p.freeSkillManaZero = false;
            p.turnSkillCostDiscount = 0;
            p.tempSpellPowerBonus = 0;
            p.nextSpellRepeats = 0;
            p.nextSpellBonusPower = 0;
            p.usedSkillThisTurn = false;
            p.discountedCardIds.Clear();
            p.exactCardManaDiscounts.Clear();
            p.exactCardManaCap1.Clear();
            p.handDrawnTurn.Clear();
            p.maxHandSize = PlayerState.DefaultMaxHandSize;
            p.activeLeader = null;
            p.activeCovenant = null;
            p.leaderExorcised = false;
            p.leaderBetrayedTurns = 0;
            p.leaderMutedTurns = 0;
            p.covenantDestroyed = false;
            p.covenantMutedTurns = 0;
            p.covPermHpLost = 0;
            p.lastCovEnemyManaLockTurn = -1;
            p.cardsPlayedThisTurn = 0;
            p.monstersSummonedThisTurn = 0;
        }

        public void ExitCoachReplayMode()
        {
            CancelAutoEndTurn();
            StopAllCoroutines();
            if (aiOpponent != null) aiOpponent.StopAllCoroutines();
            if (CombatSystem.Instance != null) CombatSystem.Instance.StopAllCoroutines();
            isCoachReplayMode = false;
            isMatchStarted = false;
        }

        private System.Collections.IEnumerator SimulatorEnemyTurnRoutine()
        {
            yield return new WaitForSeconds(0.18f);
            if (!isSimulatorMode || isPlayerTurn) yield break;

            bool hasEnemyAttackers = false;
            bool doEnemyAtk = (simulatorEnemyMode == 1 || simulatorEnemyAttacks);
            if (doEnemyAtk && aiPlayer != null && aiPlayer.slots != null)
            {
                foreach (var s in aiPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.canAttack && s.currentMonster.frozenTurns <= 0)
                    {
                        if (s.currentMonster.GetEffectiveAtk(activeEnvironment, aiPlayer) > 0)
                        {
                            hasEnemyAttackers = true;
                            break;
                        }
                    }
                }
            }

            if (hasEnemyAttackers && CombatSystem.Instance != null)
            {
                currentPhase = GamePhase.CombatPhase;
                StartCoroutine(CombatSystem.Instance.ExecuteCombatPhaseAnimated(aiPlayer, humanPlayer, activeEnvironment, () =>
                {
                    EndTurn();
                }));
            }
            else
            {
                EndTurn();
            }
        }

        public bool SimulatorSpawnMonster(bool playerSide, CardData cardProto, int requestedSlot = -1, bool readyToAttack = true)
        {
            var owner = playerSide ? humanPlayer : aiPlayer;
            var opponent = playerSide ? aiPlayer : humanPlayer;
            if (owner == null || owner.slots == null) return false;

            int targetSlot = -1;
            if (requestedSlot >= 0 && requestedSlot < owner.slots.Length)
            {
                if (owner.slots[requestedSlot] != null)
                {
                    owner.slots[requestedSlot].ClearSlot();
                    targetSlot = requestedSlot;
                }
            }
            else
            {
                for (int i = 0; i < owner.slots.Length; i++)
                {
                    if (owner.slots[i] != null && !owner.slots[i].IsOccupied)
                    {
                        targetSlot = i;
                        break;
                    }
                }
            }

            if (targetSlot < 0) return false;

            CardData card = cardProto != null
                ? (CloneCardById(cardProto.id) ?? (cardProto is MonsterData mdProto ? CloneMonsterCard(mdProto) : cardProto))
                : CreateSimulatorDummyCard(playerSide ? "Test Ally Fighter" : "Test Enemy Target", playerSide ? 16 : 12, playerSide ? 45 : 55, false);

            var inst = new MonsterInstance(card, currentTurn);
            if (readyToAttack && !card.is_barrier)
            {
                inst.canAttack = true;
            }
            owner.slots[targetSlot].PlaceMonster(inst);
            owner.monstersSummonedTotal++;

            V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(owner, opponent, targetSlot, inst);
            if (CombatSystem.Instance != null)
            {
                CombatSystem.Instance.ApplyOnSummonPassives(owner, opponent, targetSlot, inst);
            }
            CommanderSpiritEffects.OnMonsterSummoned(owner, opponent, targetSlot, inst);

            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Spawned [{card.name}] (#{card.id}) on {(playerSide ? "ALLY" : "ENEMY")} Slot {targetSlot + 1}.", card);
            BattleUIManager.Instance?.UpdateUI();
            return true;
        }

        public MonsterData CreateSimulatorDummyCard(string dummyName, int atk, int def, bool isBarrier)
        {
            return new MonsterData
            {
                id = isBarrier ? 9991 : 9990,
                name = dummyName,
                cardType = CardType.Monster,
                card_type = "monster",
                element = "Earth",
                tribe = isBarrier ? "" : "Warriors",
                role = isBarrier ? "Barrier" : "Attacker",
                tier = "Sandbox Dummy",
                tier_num = 2,
                cost = 2,
                atk = isBarrier ? 0 : atk,
                def = def,
                is_barrier = isBarrier,
                description = isBarrier ? "Sandbox Barrier Dummy (0 ATK)." : "Sandbox Test Dummy Monster."
            };
        }

        public void SimulatorRefreshResourcesAndReadiness()
        {
            if (humanPlayer != null)
            {
                humanPlayer.maxHp = 400;
                humanPlayer.currentHp = 400;
                humanPlayer.power = 20;
                humanPlayer.currentMana = 20;
                humanPlayer.hasSacrificedThisTurn = false;
                humanPlayer.hasAetherDrawnThisTurn = false;
                humanPlayer.denyDrawSacTurns = 0;
                foreach (var s in humanPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null)
                    {
                        s.currentMonster.ResetTurnReadiness(currentTurn);
                        if (!s.currentMonster.data.is_barrier) s.currentMonster.canAttack = true;
                    }
                }
            }
            if (aiPlayer != null)
            {
                aiPlayer.maxHp = 400;
                aiPlayer.currentHp = 400;
                aiPlayer.power = 20;
                aiPlayer.currentMana = 20;
                foreach (var s in aiPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null)
                    {
                        s.currentMonster.ResetTurnReadiness(currentTurn);
                        if (!s.currentMonster.data.is_barrier) s.currentMonster.canAttack = true;
                    }
                }
            }
            BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] Restored 400/400 HP, 20 Mana/Aether, and refreshed all unit attacks & skills.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorClearBoard()
        {
            if (humanPlayer != null)
            {
                for (int i = 0; i < humanPlayer.slots.Length; i++) humanPlayer.slots[i]?.ClearSlot();
                humanPlayer.activeLeader = null;
                humanPlayer.activeCovenant = null;
            }
            if (aiPlayer != null)
            {
                for (int i = 0; i < aiPlayer.slots.Length; i++) aiPlayer.slots[i]?.ClearSlot();
                aiPlayer.activeLeader = null;
                aiPlayer.activeCovenant = null;
            }
            activeEnvironment = null;
            activeEnvironmentCard = null;
            activeEnvironmentOwner = "";
            BattleUIManager.Instance?.ClearBoardSelection();
            BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] Cleared all 12 board slots, Environments, Leaders, and Covenants.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorClearSideBoard(bool playerSide)
        {
            var owner = playerSide ? humanPlayer : aiPlayer;
            if (owner == null || owner.slots == null) return;
            for (int i = 0; i < owner.slots.Length; i++) owner.slots[i]?.ClearSlot();
            owner.activeLeader = null;
            owner.activeCovenant = null;
            BattleUIManager.Instance?.ClearBoardSelection();
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Cleared {(playerSide ? "ALLY" : "ENEMY")} board, Spirit, and Covenant.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorModifyResources(bool playerSide, int hpDelta = 0, int setHp = -1, int manaDelta = 0, int setMana = -1, int aetherDelta = 0, int shieldDelta = 0, bool clearShield = false)
        {
            var p = playerSide ? humanPlayer : aiPlayer;
            if (p == null) return;
            if (setHp >= 0) p.currentHp = Mathf.Clamp(setHp, 1, p.maxHp);
            else if (hpDelta != 0) p.currentHp = Mathf.Clamp(p.currentHp + hpDelta, 1, p.maxHp);
            if (setMana >= 0) p.currentMana = Mathf.Clamp(setMana, 0, 30);
            else if (manaDelta != 0) p.currentMana = Mathf.Clamp(p.currentMana + manaDelta, 0, 30);
            if (aetherDelta != 0) p.power = Mathf.Clamp(p.power + aetherDelta, 0, 30);
            if (clearShield) p.shield = 0;
            else if (shieldDelta != 0) p.shield = Mathf.Clamp(p.shield + shieldDelta, 0, 500);
            BattleUIManager.Instance?.LogCombatMessage(
                $"🧪 [SIM] {(playerSide ? "ALLY" : "ENEMY")} -> HP:{p.currentHp}/{p.maxHp} | Mana:{p.currentMana} | Aether:{p.power} | Shield:{p.shield}");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorAddCardToHand(bool playerSide, CardData proto)
        {
            var p = playerSide ? humanPlayer : aiPlayer;
            if (p == null || proto == null) return;
            var clone = CloneCardById(proto.id) ?? proto;
            p.hand.Add(clone);
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Added [{clone.name}] (#{clone.id}) to {(playerSide ? "ALLY" : "ENEMY")} hand.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorDrawCard(bool playerSide)
        {
            var p = playerSide ? humanPlayer : aiPlayer;
            if (p == null) return;
            p.DrawCard();
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] {(playerSide ? "ALLY" : "ENEMY")} drew +1 card (Hand: {p.hand.Count}).");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorClearHand(bool playerSide)
        {
            var p = playerSide ? humanPlayer : aiPlayer;
            if (p == null) return;
            p.hand.Clear();
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Cleared {(playerSide ? "ALLY" : "ENEMY")} hand.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorRefreshSideReadiness(bool playerSide)
        {
            var p = playerSide ? humanPlayer : aiPlayer;
            if (p == null || p.slots == null) return;
            p.currentMana = Mathf.Max(20, p.currentMana);
            p.power = Mathf.Max(20, p.power);
            p.usedSkillThisTurn = false;
            p.hasSacrificedThisTurn = false;
            p.hasAetherDrawnThisTurn = false;
            for (int i = 0; i < p.slots.Length; i++)
            {
                var m = p.slots[i]?.currentMonster;
                if (m != null && m.IsAlive)
                {
                    m.frozenTurns = 0;
                    m.silencedTurns = 0;
                    m.ResetTurnReadiness(currentTurn);
                    if (m.data == null || !m.data.is_barrier) m.canAttack = true;
                }
            }
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Refreshed all attacks, skills & mana for {(playerSide ? "ALLY" : "ENEMY")}.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorCastSpellAsSide(bool casterIsHuman, CardData proto, int preferredTargetSlot = -1)
        {
            if (proto == null || aiPlayer == null || humanPlayer == null) return;
            var clone = CloneCardById(proto.id) ?? proto;
            PlayerState caster = casterIsHuman ? humanPlayer : aiPlayer;
            PlayerState opp = casterIsHuman ? aiPlayer : humanPlayer;

            caster.currentMana = Mathf.Max(20, caster.currentMana);
            caster.power = Mathf.Max(20, caster.power);

            SpellDatabase.NormalizeSpellMetadata(clone);
            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(clone);
            bool primaryIsAlly = (tmode == SpellTargetMode.Ally || tmode == SpellTargetMode.TwoAllies ||
                                  tmode == SpellTargetMode.AllyToEmptySlot);

            int priSlot = preferredTargetSlot;
            if (priSlot < 0 && tmode != SpellTargetMode.Global)
            {
                PlayerState scanSide = primaryIsAlly ? caster : opp;
                bool needEmpty = (tmode == SpellTargetMode.EmptySlot);
                if (scanSide != null && scanSide.slots != null)
                {
                    for (int i = 0; i < scanSide.slots.Length; i++)
                    {
                        var sl = scanSide.slots[i];
                        if (sl == null) continue;
                        if (needEmpty ? !sl.IsOccupied : (sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive))
                        {
                            priSlot = i;
                            break;
                        }
                    }
                }
            }

            bool ok = CastSpell(caster, opp, clone, priSlot, -1, primaryIsAlly);
            string sideTag = casterIsHuman ? "YOU" : "ENEMY";
            string targetTag = casterIsHuman ? "ENEMY" : "YOU";
            BattleUIManager.Instance?.LogCombatMessage(
                ok ? $"🧪 [SIM] {sideTag} cast Spell [{clone.name}] (#{clone.id}) against {targetTag}!"
                   : $"🧪 [SIM] {sideTag} could not cast Spell [{clone.name}] (no valid targets on board).",
                clone);
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorCastCardAsEnemy(CardData proto, int preferredTargetSlot = -1)
        {
            if (proto == null || aiPlayer == null || humanPlayer == null) return;
            var clone = CloneCardById(proto.id) ?? proto;
            aiPlayer.currentMana = Mathf.Max(20, aiPlayer.currentMana);
            aiPlayer.power = Mathf.Max(20, aiPlayer.power);
            if (clone.cardType == CardType.Spell)
            {
                SimulatorCastSpellAsSide(false, clone, preferredTargetSlot);
                return;
            }
            else if (clone.cardType == CardType.Monster)
            {
                SimulatorSpawnMonster(false, clone);
            }
            else if (clone.cardType == CardType.Leader)
            {
                SimulatorEquipLeader(false, clone);
            }
            else if (clone.cardType == CardType.Covenant)
            {
                SimulatorEquipCovenant(false, clone);
            }
            else if (clone.cardType == CardType.Environment)
            {
                SimulatorSetEnvironment(clone, 1);
            }
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorForceEnemyCombatNow()
        {
            if (!isSimulatorMode || CombatSystem.Instance == null || aiPlayer == null || humanPlayer == null) return;
            if (currentPhase == GamePhase.CombatPhase) return;
            for (int i = 0; i < aiPlayer.slots.Length; i++)
            {
                var m = aiPlayer.slots[i]?.currentMonster;
                if (m != null && m.IsAlive && m.frozenTurns <= 0 && (m.data == null || !m.data.is_barrier))
                {
                    m.canAttack = true;
                }
            }
            currentPhase = GamePhase.CombatPhase;
            StartCoroutine(CombatSystem.Instance.ExecuteCombatPhaseAnimated(aiPlayer, humanPlayer, activeEnvironment, () =>
            {
                currentPhase = GamePhase.ActionPhase;
                BattleUIManager.Instance?.UpdateUI();
            }));
        }

        public void SimulatorTriggerEnemyActives()
        {
            if (!isSimulatorMode || CombatSystem.Instance == null || aiPlayer == null || humanPlayer == null) return;
            aiPlayer.currentMana = Mathf.Max(20, aiPlayer.currentMana);
            aiPlayer.power = Mathf.Max(20, aiPlayer.power);
            for (int i = 0; i < aiPlayer.slots.Length; i++)
            {
                var m = aiPlayer.slots[i]?.currentMonster;
                if (m != null && m.IsAlive)
                {
                    m.hasUsedActiveThisTurn = false;
                }
            }
            CombatSystem.Instance.ExecuteActiveSkills(aiPlayer, humanPlayer);
            BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] Executed ENEMY board active skills.");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorResetTurnCounter()
        {
            currentTurn = 1;
            isPlayerTurn = true;
            currentPhase = GamePhase.ActionPhase;
            BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] Turn counter reset to Round 1 (Your Turn).");
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorEquipLeader(bool playerSide, CardData leaderProto)
        {
            var owner = playerSide ? humanPlayer : aiPlayer;
            var opp = playerSide ? aiPlayer : humanPlayer;
            if (owner == null) return;

            if (leaderProto == null)
            {
                owner.activeLeader = null;
                BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Cleared {(playerSide ? "ALLY" : "ENEMY")} Commander Spirit.");
                BattleUIManager.Instance?.UpdateUI();
                return;
            }

            var clone = CloneCardById(leaderProto.id) ?? leaderProto;
            owner.activeLeader = clone;
            V2CardMechanicsEngine.ApplyV2LeaderOnSummon(owner, opp, clone);
            CommanderSpiritEffects.ApplyOnSummoned(owner, opp, clone);
            MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(clone);
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Equipped [{clone.name}] (#{clone.id}) on {(playerSide ? "ALLY" : "ENEMY")} Spirit Altar.", clone);
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorEquipCovenant(bool playerSide, CardData covProto)
        {
            var owner = playerSide ? humanPlayer : aiPlayer;
            var opp = playerSide ? aiPlayer : humanPlayer;
            if (owner == null) return;

            if (owner.activeCovenant != null)
            {
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(owner, sendToGraveyard: false);
            }

            if (covProto == null)
            {
                owner.activeCovenant = null;
                BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Cleared {(playerSide ? "ALLY" : "ENEMY")} Covenant.");
                BattleUIManager.Instance?.UpdateUI();
                return;
            }

            var clone = CloneCardById(covProto.id) ?? covProto;
            owner.currentMana = Mathf.Max(20, owner.currentMana);
            V2CardMechanicsEngine.PlayCovenantCard(owner, clone, bypassPlayLimit: true);
            owner.currentMana = Mathf.Max(20, owner.currentMana);
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Equipped Covenant [{clone.name}] (#{clone.id}) on {(playerSide ? "ALLY" : "ENEMY")} side.", clone);
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorSetEnvironment(CardData envProto, int targetLevel = 1)
        {
            if (envProto == null || targetLevel <= 0)
            {
                activeEnvironment = null;
                activeEnvironmentCard = null;
                activeEnvironmentOwner = "";
                V2CardMechanicsEngine.SyncEnvironmentDefAura();
                BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] Cleared Shared Arena Environment (Neutral).");
                BattleUIManager.Instance?.UpdateEnvironmentVisuals();
                BattleUIManager.Instance?.UpdateUI();
                return;
            }

            int clampedLevel = Mathf.Clamp(targetLevel, 1, 3);
            activeEnvironment = new EnvironmentCardData(envProto.element, clampedLevel);
            activeEnvironmentCard = activeEnvironment;
            activeEnvironmentOwner = "Shared Arena";
            V2CardMechanicsEngine.SyncEnvironmentDefAura();
            BattleUIManager.Instance?.ShowEnvironmentBanner(activeEnvironment, "Simulator", $"set to Lv {clampedLevel}");
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Set Shared Arena Environment to [{activeEnvironment.name}] (Level {clampedLevel}). {activeEnvironment.GetPerkSummary()}", activeEnvironment);
            BattleUIManager.Instance?.UpdateEnvironmentVisuals();
            BattleUIManager.Instance?.UpdateUI();
        }

        public void SimulatorApplyStatusEffect(bool playerSide, int slotIndex, string statusKind)
        {
            var owner = playerSide ? humanPlayer : aiPlayer;
            if (owner == null || owner.slots == null || string.IsNullOrEmpty(statusKind)) return;

            var targets = new List<MonsterInstance>();
            if (slotIndex >= 0 && slotIndex < owner.slots.Length)
            {
                var s = owner.slots[slotIndex];
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                    targets.Add(s.currentMonster);
            }
            else
            {
                foreach (var s in owner.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                        targets.Add(s.currentMonster);
                }
            }

            // Covenant Slot VFX test shortcuts (work even with an empty monster board!)
            if (statusKind == "lane_lock")
            {
                int emptyIdx = -1;
                for (int i = 0; i < 6; i++)
                {
                    if (owner.slots != null && i < owner.slots.Length && !owner.slots[i].IsOccupied &&
                        owner.laneLockedTurns != null && owner.laneLockedTurns[i] <= 0)
                    {
                        emptyIdx = i;
                        break;
                    }
                }
                if (emptyIdx >= 0)
                {
                    owner.laneLockedTurns[emptyIdx] = 2;
                    BattleUIManager.Instance?.UpdateUI();
                    BattleUIManager.Instance?.LogCombatMessage($"❄️ [SIM] Frozen Lane Lock applied to {(playerSide ? "Player" : "Enemy")} Slot {emptyIdx + 1} (2T).");
                }
                else if (owner.laneLockedTurns != null)
                {
                    for (int i = 0; i < owner.laneLockedTurns.Length; i++) owner.laneLockedTurns[i] = 0;
                    BattleUIManager.Instance?.UpdateUI();
                    BattleUIManager.Instance?.LogCombatMessage($"❄️ [SIM] Cleared Frozen Lane Locks on {(playerSide ? "Player" : "Enemy")} side.");
                }
                return;
            }
            if (statusKind == "slot_trap")
            {
                int emptyIdx = -1;
                for (int i = 0; i < 6; i++)
                {
                    if (owner.slots != null && i < owner.slots.Length && !owner.slots[i].IsOccupied &&
                        owner.slotTraps != null && owner.slotTraps[i] <= 0)
                    {
                        emptyIdx = i;
                        break;
                    }
                }
                if (emptyIdx >= 0)
                {
                    owner.slotTraps[emptyIdx] = 25;
                    BattleUIManager.Instance?.UpdateUI();
                    BattleUIManager.Instance?.LogCombatMessage($"🪤 [SIM] Armed 25-DMG Slot Trap on {(playerSide ? "Player" : "Enemy")} Slot {emptyIdx + 1} — summon a monster there to trigger!");
                }
                else if (owner.slotTraps != null)
                {
                    for (int i = 0; i < owner.slotTraps.Length; i++) owner.slotTraps[i] = 0;
                    BattleUIManager.Instance?.UpdateUI();
                    BattleUIManager.Instance?.LogCombatMessage($"🪤 [SIM] Cleared Slot Traps on {(playerSide ? "Player" : "Enemy")} side.");
                }
                return;
            }
            if (statusKind == "bind_cov")
            {
                CardData covCard = (allCovenants != null && allCovenants.Count > 0) ? allCovenants[0] : null;
                if (covCard != null)
                {
                    owner.activeCovenant = covCard;
                    owner.covenantMutedTurns = 0;
                    BattleUIManager.Instance?.LogCombatMessage($"⛓ [SIM] Bound Covenant [{covCard.name}] on {(playerSide ? "ALLY" : "ENEMY")} Covenant Slot.");
                    BattleUIManager.Instance?.UpdateUI();
                }
                return;
            }
            if (statusKind == "break_cov")
            {
                var covVfx = playerSide ? BattleUIManager.Instance?.playerCovenantVfx : BattleUIManager.Instance?.enemyCovenantVfx;
                owner.activeCovenant = null;
                owner.covenantMutedTurns = 0;
                covVfx?.TriggerBreakShatter();
                BattleUIManager.Instance?.LogCombatMessage($"💥 [SIM] Shattered & Removed Covenant on {(playerSide ? "ALLY" : "ENEMY")} Covenant Slot.");
                BattleUIManager.Instance?.UpdateUI();
                return;
            }

            if (targets.Count == 0)
            {
                BattleUIManager.Instance?.LogCombatMessage($"⚠️ [SIM] No alive monster on {(playerSide ? "ALLY" : "ENEMY")} {(slotIndex >= 0 ? $"Slot {slotIndex + 1}" : "board")} — summon or add a dummy first.");
                return;
            }

            string desc = statusKind;
            foreach (var m in targets)
            {
                switch (statusKind)
                {
                    case "burn":
                        m.burnDmg = 6;
                        m.burnTurns = Mathf.Max(m.burnTurns, 2);
                        desc = "Burn (-6/turn)";
                        break;
                    case "poison":
                        m.poisonDmg = 3;
                        desc = "Poison (-3/turn)";
                        break;
                    case "bleed":
                        if (!m.IsBarrier)
                        {
                            m.bleedDmg = 5;
                            m.bleedTurns = Mathf.Max(m.bleedTurns, 2);
                            desc = "Bleed (-5 on attack)";
                        }
                        else
                        {
                            desc = "Immune: Barriers cannot Bleed";
                        }
                        break;
                    case "contagion":
                        m.contagionTurns = 4;
                        desc = "Contagion (4T)";
                        break;
                    case "shifting_curse":
                        m.shiftingCurseDmg = Mathf.Max(1, m.data != null ? m.data.cost : 3);
                        desc = "Shifting Curse";
                        break;
                    case "death_prophecy":
                        m.deathProphecyTurns = 3;
                        desc = "Death Prophecy (3T)";
                        break;
                    case "shared_pain":
                        m.sharedPainTurns = 2;
                        desc = "Shared Pain (2T)";
                        break;
                    case "fate_link":
                        m.fateLinkSlot = 0;
                        desc = "Fate Link";
                        break;
                    case "freeze":
                        m.frozenTurns = Mathf.Max(m.frozenTurns, 2);
                        m.canAttack = false;
                        desc = "Frozen (2T)";
                        break;
                    case "silence":
                        m.silencedTurns = Mathf.Max(m.silencedTurns, 2);
                        desc = "Silenced (2T)";
                        break;
                    case "disarm":
                        m.disarmTurns = Mathf.Max(m.disarmTurns, 2);
                        desc = "Disarmed (2T)";
                        break;
                    case "skill_lock":
                        m.skillLockedTurns = Mathf.Max(m.skillLockedTurns, 2);
                        desc = "Skill Locked (2T)";
                        break;
                    case "root":
                        m.rootedTurns = Mathf.Max(m.rootedTurns, 2);
                        desc = "Rooted (2T)";
                        break;
                    case "weaken":
                        m.weakenedTurns = Mathf.Max(m.weakenedTurns, 2);
                        desc = "Weakened (2T)";
                        break;
                    case "vulnerable":
                        m.vulnerableTurns = Mathf.Max(m.vulnerableTurns, 2);
                        desc = "Vulnerable (+50%)";
                        break;
                    case "stealth":
                        m.stealthGranted = true;
                        desc = "Stealth";
                        break;
                    case "taunt":
                        m.tauntGranted = true;
                        desc = "Taunt";
                        break;
                    case "reflect":
                        m.bonusReflectFlat = Mathf.Max(m.bonusReflectFlat, 4);
                        desc = "Reflect (4)";
                        break;
                    case "spell_reflect":
                        m.spellReflectShield = true;
                        desc = "Spell Reflect Shield";
                        break;
                    case "evasion":
                        m.bonusEvasionPct = Mathf.Max(m.bonusEvasionPct, 30);
                        desc = "Evasion (30%)";
                        break;
                    case "leech":
                        if (m.HasActiveBloodSiphon())
                        {
                            desc = "Blocked: Cannot combine Leech & Blood Siphon";
                        }
                        else
                        {
                            m.bonusLeechPct = Mathf.Max(m.bonusLeechPct, 100);
                            desc = "Life Leech (100%)";
                        }
                        break;
                    case "blood_siphon":
                        if (m.HasActiveLeech())
                        {
                            desc = "Blocked: Cannot combine Blood Siphon & Leech";
                        }
                        else
                        {
                            m.bonusBloodSiphonPct = Mathf.Max(m.bonusBloodSiphonPct, 50);
                            desc = "Blood Siphon (50% Self-DEF)";
                        }
                        break;
                    case "test_dodge":
                        m.bonusEvasionPct = Mathf.Max(m.bonusEvasionPct, 30);
                        desc = "Dodge Vanish VFX Test";
                        break;
                    case "double_strike":
                        m.doubleStrike = true;
                        desc = "Double Strike";
                        break;
                    case "double_skill":
                        m.doubleSkillOneTurn = true;
                        desc = "2x Skill";
                        break;
                    case "cocoon":
                        m.cocoonTurns = 2;
                        desc = "Cocoon (2T)";
                        break;
                    case "immortal":
                        m.elixirRevive = true;
                        desc = "Elixir of Immortality";
                        break;
                    case "all7":
                        m.burnDmg = 6;
                        m.poisonDmg = 3;
                        if (!m.IsBarrier) { m.bleedDmg = 5; m.bleedTurns = Mathf.Max(m.bleedTurns, 3); }
                        m.frozenTurns = Mathf.Max(m.frozenTurns, 2);
                        m.canAttack = false;
                        m.silencedTurns = Mathf.Max(m.silencedTurns, 2);
                        m.rootedTurns = Mathf.Max(m.rootedTurns, 2);
                        m.weakenedTurns = Mathf.Max(m.weakenedTurns, 2);
                        desc = "ALL 7 Negative Statuses";
                        break;
                    case "cleanse":
                        m.burnDmg = 0;
                        m.burnTurns = 0;
                        m.poisonDmg = 0;
                        m.bleedDmg = 0;
                        m.bleedTurns = 0;
                        m.contagionTurns = 0;
                        m.shiftingCurseDmg = 0;
                        m.deathProphecyTurns = 0;
                        m.sharedPainTurns = 0;
                        m.fateLinkSlot = -1;
                        m.frozenTurns = 0;
                        m.silencedTurns = 0;
                        m.disarmTurns = 0;
                        m.skillLockedTurns = 0;
                        m.rootedTurns = 0;
                        m.weakenedTurns = 0;
                        m.weakenedAtkFlat = 0;
                        m.vulnerableTurns = 0;
                        m.stealthGranted = false;
                        m.tauntGranted = false;
                        m.bonusReflectFlat = 0;
                        m.spellReflectShield = false;
                        m.bonusEvasionPct = 0;
                        m.bonusLeechPct = 0;
                        m.bonusBloodSiphonPct = 0;
                        m.doubleStrike = false;
                        m.doubleSkillOneTurn = false;
                        m.cocoonTurns = 0;
                        m.elixirRevive = false;
                        if (!m.IsBarrier && m.summonedTurn < currentTurn) m.canAttack = true;
                        desc = "Cleared all statuses";
                        break;
                }
            }

            string who = playerSide ? "ALLY" : "ENEMY";
            string where = slotIndex >= 0 ? $"Slot {slotIndex + 1}" : $"All {targets.Count} Monster(s)";
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Applied [{desc}] to {who} {where}.");
            BattleUIManager.Instance?.UpdateUI();

            if (statusKind == "test_dodge" && BattleUIManager.Instance != null)
            {
                var canvas = BattleUIManager.Instance.GetComponentInParent<Canvas>();
                for (int si = 0; si < owner.slots.Length; si++)
                {
                    if (slotIndex >= 0 && si != slotIndex) continue;
                    var sl = owner.slots[si];
                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive)
                    {
                        var sv = BattleUIManager.Instance.GetSlotView(si, playerSide);
                        if (sv != null)
                        {
                            sv.PlayDodgeVanishFeedback();
                        }
                    }
                }
            }
        }
    }
}
