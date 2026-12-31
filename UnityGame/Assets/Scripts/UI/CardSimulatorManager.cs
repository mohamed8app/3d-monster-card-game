using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    [Serializable]
    public class CardQARecord
    {
        public int card_id;
        public string card_name;
        public string card_type;
        public string element;
        public string tribe;
        public int cost;
        public int atk;
        public int def;
        public string description;
        public string v2_ops_json;
        public string status; // "approved" | "issue"
        public List<string> tags = new List<string>();
        public string note = "";
        public string board_snapshot = "";
        public List<string> recent_combat_log = new List<string>();
        public string timestamp = "";
    }

    [Serializable]
    public class CardQAAuditFile
    {
        public string updated_at = "";
        public int total_reviewed = 0;
        public int total_approved = 0;
        public int total_issues = 0;
        public List<CardQARecord> records = new List<CardQARecord>();
    }

    /// <summary>
    /// Interactive Virtual Battlefield Card QA Simulator (`CardSimulatorManager`):
    ///   - Lets the developer set up both Ally and Enemy boards freely (dummies or any specific card).
    ///   - Deals every card in the 1,470-card database sequentially in ascending ID order (filterable by type/status).
    ///   - Provides one-click Approve (OK) and Report Issue (+ quick tags + custom note) buttons both on the
    ///     top bar AND directly on every card in hand.
    ///   - Persists every verdict immediately to `Card_QA_Audit_Log.json` and `Card_QA_Issues_Report.md`
    ///     in the workspace root (`d:\deck game\`) for automated review and bug fixing.
    /// </summary>
    public class CardSimulatorManager : MonoBehaviour
    {
        public static CardSimulatorManager Instance { get; private set; }

        public enum SimFilter
        {
            All,
            Monsters,
            Evolving,
            Spells,
            Leaders,
            Covenants,
            Environments,
            PendingOnly,
            IssuesOnly
        }

        private static readonly string[] QuickIssueTags =
        {
            "Wrong Description",
            "Passive Broken",
            "Active Skill Broken",
            "Spell Effect Wrong",
            "Targeting Bug",
            "Wrong Stats/Cost",
            "Visual/UI Bug"
        };

        // Persistent QA state (card_id -> record)
        private readonly Dictionary<int, CardQARecord> qaRecords = new Dictionary<int, CardQARecord>();
        private readonly List<CardData> orderedCatalog = new List<CardData>();
        private readonly List<CardData> filteredQueue = new List<CardData>();
        private SimFilter activeFilter = SimFilter.All;
        private int currentIndex = 0;
        private int evolvingBatchOffset = 0;
        private CardData activeFocusCard = null;
        private Font dynamicUiFont = null;

        // UI references
        private GameObject simulatorRoot;
        private GameObject topBarPanel;
        private Text progressText;
        private Text currentCardTitleText;
        private Text currentCardStatusText;
        private Text enemyAtkToggleText;
        private Text autoStageToggleText;
        private Image autoStageToggleImg;
        private bool autoStageSpellScenarios = false;
        private InputField jumpIdInput;
        private readonly Dictionary<SimFilter, Image> filterBtnImages = new Dictionary<SimFilter, Image>();
        private string activeSpellPlaystyle = "";
        private GameObject spellPlaystyleBar;
        private readonly Dictionary<string, Image> spellPlaystyleBtnImages = new Dictionary<string, Image>(StringComparer.OrdinalIgnoreCase);
        private Image quickPyroBtnImage;

        // Issue Report Modal UI
        private GameObject issueModalRoot;
        private Text issueHeaderText;
        private Text issueDescPreviewText;
        private InputField issueNoteInput;
        private Text issueArabicPreviewText;
        private CardData issueTargetCard = null;
        private bool issueAutoAdvanceOnSave = true;
        private readonly HashSet<string> selectedIssueTags = new HashSet<string>();
        private readonly Dictionary<string, Image> tagBtnImages = new Dictionary<string, Image>();

        // Full Dual-Side Sandbox Control Modal UI (Ally & Enemy)
        private GameObject sandboxCtrlModalRoot;
        private bool sandboxCtrlTargetAlly = false; // Default ENEMY for quick enemy control
        private Image sandboxSideAllyImg;
        private Image sandboxSideEnemyImg;
        private Text sandboxLiveStatsText;

        public enum SpawnPickerCategory
        {
            Monsters,
            Spells,
            Environments,
            Leaders,
            Covenants
        }

        // Spawn / Arena Setup Picker Modal UI
        private GameObject spawnModalRoot;
        private InputField spawnSearchInput;
        private Transform spawnListContent;
        private Text spawnCountStatusText;
        private GameObject spawnPresetsRow;
        private GameObject spawnEnvControlsRow;
        private bool spawnTargetPlayerSide = false; // default Enemy side
        private int spawnTargetSlot = -1;           // -1 = Auto first empty
        private SpawnPickerCategory spawnCategory = SpawnPickerCategory.Monsters;
        private int spawnEnvLevel = 1;
        private Image spawnSideAllyImg;
        private Image spawnSideEnemyImg;
        private readonly Image[] spawnSlotBtnImages = new Image[7]; // 0=Auto, 1..6=Slots 1..6
        private readonly Dictionary<SpawnPickerCategory, Image> spawnCatBtnImages = new Dictionary<SpawnPickerCategory, Image>();
        private readonly Image[] spawnEnvLevelBtnImages = new Image[3]; // 0=Lv1, 1=Lv2, 2=Lv3
        private bool isSwappingCard = false;

        // Negative Status Effect Applicator Modal UI
        private GameObject debuffModalRoot;
        private bool debuffTargetPlayerSide = false; // Default ENEMY CARDS for instant VFX testing
        private int debuffTargetSlot = -1;          // -1 = ALL occupied slots on that side
        private Image debuffSideAllyImg;
        private Image debuffSideEnemyImg;
        private readonly Image[] debuffSlotBtnImages = new Image[7]; // 0=ALL, 1..6=S1..S6

        private string jsonLogPath = "";
        private string mdReportPath = "";

        private void Awake()
        {
            Instance = this;
            ResolveAuditPaths();
            try
            {
                dynamicUiFont = Resources.Load<Font>("Fonts/ArabicFont");
                if (dynamicUiFont == null)
                    dynamicUiFont = Font.CreateDynamicFontFromOSFont(new[] { "Segoe UI", "Arial", "Tahoma" }, 15);
            }
            catch
            {
                dynamicUiFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            }
        }

        private static bool ContainsArabic(string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            for (int i = 0; i < s.Length; i++)
            {
                char ch = s[i];
                if ((ch >= 0x0600 && ch <= 0x06FF) || (ch >= 0x0750 && ch <= 0x077F) || (ch >= 0xFE70 && ch <= 0xFEFF))
                    return true;
            }
            return false;
        }

        private static string ShapeIfArabic(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            return ContainsArabic(s) ? LocalizationManager.ShapeArabicMultiline(s) : s;
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        private void LateUpdate()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isSimulatorMode || simulatorRoot == null || !simulatorRoot.activeSelf)
                return;
            if (isSwappingCard || activeFocusCard == null || activeFocusCard.id >= 9000 || gm.humanPlayer == null)
                return;

            // Keep the active QA card pinned in hand no matter what combat/skill/discard/spell fires until the tester gives a verdict.
            bool stillInHand = gm.humanPlayer.hand.Exists(c => c != null && c.id == activeFocusCard.id);
            if (!stillInHand)
            {
                var restoreClone = gm.CloneCardById(activeFocusCard.id) ?? activeFocusCard;
                gm.humanPlayer.hand.Insert(0, restoreClone);
                activeFocusCard = restoreClone;
                if (autoStageSpellScenarios && activeFocusCard.cardType == CardType.Spell)
                {
                    if (gm.humanPlayer.currentMana < activeFocusCard.cost)
                        gm.humanPlayer.currentMana = Mathf.Max(activeFocusCard.cost, 7);
                }
                else if (gm.humanPlayer.currentMana < 20)
                {
                    gm.humanPlayer.currentMana = 20;
                }
                BattleUIManager.Instance?.UpdateUI();
            }
        }

        public static CardSimulatorManager AttachToBattleScreen(Transform screenRoot, BattleUIManager ui)
        {
            if (screenRoot == null) return null;
            var existing = screenRoot.GetComponentInChildren<CardSimulatorManager>(true);
            if (existing != null) return existing;

            var hostObj = new GameObject("CardSimulatorOverlay");
            hostObj.transform.SetParent(screenRoot, false);
            var rect = hostObj.AddComponent<RectTransform>();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.sizeDelta = Vector2.zero;
            rect.anchoredPosition = Vector2.zero;

            var mgr = hostObj.AddComponent<CardSimulatorManager>();
            mgr.simulatorRoot = hostObj;
            mgr.BuildSimulatorUI(hostObj.transform);
            hostObj.SetActive(false);
            return mgr;
        }

        private void ResolveAuditPaths()
        {
            string preferredRoot = "";
            try
            {
                string candidate = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
                if (Directory.Exists(candidate))
                {
                    // Quick writeability check
                    string probe = Path.Combine(candidate, ".qa_write_probe.tmp");
                    File.WriteAllText(probe, "ok");
                    File.Delete(probe);
                    preferredRoot = candidate;
                }
            }
            catch
            {
                preferredRoot = "";
            }

            if (string.IsNullOrEmpty(preferredRoot))
            {
                preferredRoot = Application.persistentDataPath;
            }

            jsonLogPath = Path.Combine(preferredRoot, "Card_QA_Audit_Log.json");
            mdReportPath = Path.Combine(preferredRoot, "Card_QA_Issues_Report.md");
        }

        public string GetAuditLogPath() => jsonLogPath;
        public string GetIssuesReportPath() => mdReportPath;

        // =========================================================================
        // LIFECYCLE: ENTER / EXIT SIMULATOR MODE
        // =========================================================================
        public void EnterSimulator()
        {
            ResolveAuditPaths();
            LoadAuditRecords();
            RebuildOrderedCatalog();

            if (simulatorRoot != null)
            {
                simulatorRoot.SetActive(true);
                simulatorRoot.transform.SetAsLastSibling();
            }
            if (issueModalRoot != null) issueModalRoot.SetActive(false);
            if (spawnModalRoot != null) spawnModalRoot.SetActive(false);
            if (debuffModalRoot != null) debuffModalRoot.SetActive(false);

            // Start directly on Sparta Spells (#201-#230) every time for fast VFX testing
            activeSpellPlaystyle = "Sparta";
            ApplyFilter(SimFilter.Spells, keepCurrentCardId: false);
            currentIndex = 0;

            // Populate an initial balanced 3v3 test arena & deal ONLY 1 sequential card into hand
            FillTestArena(3);
            DealSingleCardSequential(filteredQueue.Count > 0 ? filteredQueue[currentIndex] : null);
            RefreshTopBarUI();
        }

        public void ExitSimulatorUI()
        {
            if (issueModalRoot != null) issueModalRoot.SetActive(false);
            if (spawnModalRoot != null) spawnModalRoot.SetActive(false);
            if (debuffModalRoot != null) debuffModalRoot.SetActive(false);
            if (simulatorRoot != null) simulatorRoot.SetActive(false);
        }

        public void NotifyCardInspected(CardData card)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isSimulatorMode || card == null || card.id >= 9000) return;

            // Only switch the active QA focus if the inspected card is actually in the player's QA hand
            // (so clicking/hovering Enemy monsters, Allies on board, or Graveyard units won't hijack QA verdict target).
            bool inHand = gm.humanPlayer != null && gm.humanPlayer.hand.Exists(c => c != null && c.id == card.id);
            if (!inHand) return;

            activeFocusCard = card;
            int idx = filteredQueue.FindIndex(c => c.id == card.id);
            if (idx >= 0)
            {
                currentIndex = idx;
            }
            RefreshTopBarUI();
        }

        // =========================================================================
        // CATALOG & SEQUENTIAL QUEUE
        // =========================================================================
        private void RebuildOrderedCatalog()
        {
            orderedCatalog.Clear();
            var gm = GameManager.Instance;
            if (gm == null) return;

            var seen = new HashSet<int>();
            foreach (var kv in gm.masterCardIndex)
            {
                if (kv.Value == null || kv.Key <= 0 || kv.Key >= 9000 || seen.Contains(kv.Key)) continue;
                seen.Add(kv.Key);
                orderedCatalog.Add(kv.Value);
            }
            orderedCatalog.Sort((a, b) => a.id.CompareTo(b.id));
        }

        private void ApplyFilter(SimFilter filter, bool keepCurrentCardId = true)
        {
            int prevId = (keepCurrentCardId && activeFocusCard != null) ? activeFocusCard.id : -1;
            activeFilter = filter;
            filteredQueue.Clear();

            foreach (var c in orderedCatalog)
            {
                if (c == null) continue;
                bool match = filter switch
                {
                    SimFilter.Monsters => c.cardType == CardType.Monster,
                    SimFilter.Evolving => IsEvolvingMonsterCard(c),
                    SimFilter.Spells => c.cardType == CardType.Spell &&
                        (string.IsNullOrEmpty(activeSpellPlaystyle) ||
                         string.Equals(c.playstyle, activeSpellPlaystyle, StringComparison.OrdinalIgnoreCase)),
                    SimFilter.Leaders => c.cardType == CardType.Leader,
                    SimFilter.Covenants => c.cardType == CardType.Covenant,
                    SimFilter.Environments => c.cardType == CardType.Environment,
                    SimFilter.PendingOnly => !qaRecords.ContainsKey(c.id),
                    SimFilter.IssuesOnly => qaRecords.TryGetValue(c.id, out var rec) && rec.status == "issue",
                    _ => true
                };
                if (match) filteredQueue.Add(c);
            }

            // Order Arcane & Alpha spells strictly by VFX implementation group (Group 1 -> Group N)
            if (filter == SimFilter.Spells && string.Equals(activeSpellPlaystyle, "Arcane", StringComparison.OrdinalIgnoreCase))
            {
                filteredQueue.Sort((a, b) =>
                {
                    int ga = GetArcaneVfxGroupOrder(a.id);
                    int gb = GetArcaneVfxGroupOrder(b.id);
                    return ga != gb ? ga.CompareTo(gb) : a.id.CompareTo(b.id);
                });
            }
            else if (filter == SimFilter.Spells && string.Equals(activeSpellPlaystyle, "Alpha", StringComparison.OrdinalIgnoreCase))
            {
                filteredQueue.Sort((a, b) =>
                {
                    int ga = GetAlphaVfxGroupOrder(a.id);
                    int gb = GetAlphaVfxGroupOrder(b.id);
                    return ga != gb ? ga.CompareTo(gb) : a.id.CompareTo(b.id);
                });
            }
            else if (filter == SimFilter.Spells && string.Equals(activeSpellPlaystyle, "Sparta", StringComparison.OrdinalIgnoreCase))
            {
                filteredQueue.Sort((a, b) =>
                {
                    int ga = GetSpartaVfxGroupOrder(a.id);
                    int gb = GetSpartaVfxGroupOrder(b.id);
                    return ga != gb ? ga.CompareTo(gb) : a.id.CompareTo(b.id);
                });
            }

            if (filteredQueue.Count == 0)
            {
                currentIndex = 0;
                activeFocusCard = null;
            }
            else
            {
                int found = prevId > 0 ? filteredQueue.FindIndex(c => c.id == prevId) : -1;
                currentIndex = found >= 0 ? found : Mathf.Clamp(currentIndex, 0, filteredQueue.Count - 1);
                activeFocusCard = filteredQueue[currentIndex];
            }

            UpdateFilterButtonHighlights();
            RefreshTopBarUI();
        }

        private static int GetArcaneVfxGroupOrder(int cardId)
        {
            switch (cardId)
            {
                // Group 1: ArcaneManaSurge
                case 441: case 448: case 454: case 456: case 467: return 1;
                // Group 2: ArcaneDrawTutor
                case 442: case 446: case 447: case 453: case 463: return 2;
                // Group 3: ArcaneHandEmpower
                case 443: case 451: case 452: case 457: case 459: case 465: return 3;
                // Group 4: ArcaneSingleStrike
                case 444: case 460: case 469: return 4;
                // Group 5: ArcaneCommanderBeam
                case 455: return 5;
                // Group 6: ArcaneMultiVolley
                case 450: case 458: case 461: case 462: return 6;
                // Group 7: ArcaneRowTempest
                case 445: case 464: case 466: case 468: case 470: return 7;
                // Group 8: ArcaneAllySurge
                case 449: return 8;
                default: return 99;
            }
        }

        private static int GetAlphaVfxGroupOrder(int cardId)
        {
            switch (cardId)
            {
                // Group 1: AlphaCommanderHeal
                case 171: case 178: case 182: case 184: case 187: case 189: case 197: return 1;
                // Group 2: AlphaSingleAllyHeal
                case 172: case 173: case 179: case 198: return 2;
                // Group 3: AlphaAllyBlessingWard
                case 174: case 180: case 186: case 188: case 190: return 3;
                // Group 4: AlphaBoardHealCleanse
                case 175: case 176: case 183: case 185: case 192: case 193: case 199: return 4;
                // Group 5: AlphaGrandSanctuary
                case 195: case 196: case 200: return 5;
                // Group 6: AlphaRadiantSmiteSiphon
                case 177: case 191: case 194: return 6;
                // Group 7: AlphaAllyRescue
                case 181: return 7;
                default: return 99;
            }
        }

        private static int GetSpartaVfxGroupOrder(int cardId)
        {
            switch (cardId)
            {
                // Group 1: SpartaManaSiege
                case 205: case 214: case 215: case 217: case 221: case 226: return 1;
                // Group 2: SpartaHandDeckSiege
                case 209: case 210: case 222: case 225: case 230: return 2;
                // Group 3: SpartaSingleControl
                case 202: case 203: case 204: case 207: case 220: case 228: return 3;
                // Group 4: SpartaFrostLaneLock
                case 201: case 206: case 212: case 216: return 4;
                // Group 5: SpartaBoardSilencePurge
                case 208: case 218: case 223: return 5;
                // Group 6: SpartaForcedRecall
                case 211: case 224: return 6;
                // Group 7: SpartaRelicShatter
                case 213: case 219: case 227: case 229: return 7;
                default: return 99;
            }
        }

        private void StepQueue(int delta, bool dealSingleToHand)
        {
            if (filteredQueue.Count == 0) return;
            currentIndex = (currentIndex + delta + filteredQueue.Count) % filteredQueue.Count;
            activeFocusCard = filteredQueue[currentIndex];

            if (dealSingleToHand)
            {
                DealSingleCardSequential(activeFocusCard);
                return;
            }
            BattleUIManager.Instance?.ShowCardDetails(activeFocusCard);
            RefreshTopBarUI();
        }

        private void JumpToFirstUnreviewed()
        {
            if (filteredQueue.Count == 0) return;
            int idx = filteredQueue.FindIndex(c => c != null && !qaRecords.ContainsKey(c.id));
            if (idx < 0)
            {
                BattleUIManager.Instance?.LogCombatMessage("🎉 [SIM] All cards in the current filter already have QA verdicts!");
                return;
            }
            currentIndex = idx;
            activeFocusCard = filteredQueue[currentIndex];
            DealSingleCardSequential(activeFocusCard);
        }

        private void JumpToCardIdFromInput()
        {
            if (jumpIdInput == null || string.IsNullOrWhiteSpace(jumpIdInput.text)) return;
            if (!int.TryParse(jumpIdInput.text.Trim(), out int targetId)) return;

            int idx = filteredQueue.FindIndex(c => c.id == targetId);
            if (idx < 0)
            {
                ApplyFilter(SimFilter.All, keepCurrentCardId: false);
                idx = filteredQueue.FindIndex(c => c.id == targetId);
            }
            if (idx >= 0)
            {
                currentIndex = idx;
                activeFocusCard = filteredQueue[idx];
                DealSingleCardSequential(activeFocusCard);
            }
            else
            {
                BattleUIManager.Instance?.LogCombatMessage($"⚠️ [SIM] Card ID #{targetId} not found in catalog.");
            }
        }

        public void DealSingleCardSequential(CardData proto)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null) return;

            isSwappingCard = true;
            try
            {
                gm.humanPlayer.hand.Clear();
                if (proto == null)
                {
                    activeFocusCard = null;
                    BattleUIManager.Instance?.UpdateUI();
                    RefreshTopBarUI();
                    return;
                }

                var clone = gm.CloneCardById(proto.id) ?? proto;
                gm.humanPlayer.hand.Add(clone);
                gm.humanPlayer.currentMana = Mathf.Max(20, gm.humanPlayer.currentMana);
                activeFocusCard = clone;

                if (autoStageSpellScenarios && proto.cardType == CardType.Spell)
                {
                    StageSpellScenario(clone);
                }

                if (BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.ClearBoardSelection();
                    BattleUIManager.Instance.ShowCardDetails(clone);
                    BattleUIManager.Instance.UpdateUI();
                }
                RefreshTopBarUI();
            }
            finally
            {
                isSwappingCard = false;
            }
        }

        public void DealCardToHand(CardData proto, bool ensureVisible = true)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null || proto == null) return;

            var clone = gm.CloneCardById(proto.id);
            if (clone == null) return;

            while (gm.humanPlayer.hand.Count >= PlayerState.DefaultMaxHandSize)
            {
                gm.humanPlayer.hand.RemoveAt(0);
            }
            gm.humanPlayer.hand.Add(clone);
            activeFocusCard = clone;

            if (ensureVisible && BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.ShowCardDetails(clone);
                BattleUIManager.Instance.UpdateUI();
            }
            RefreshTopBarUI();
        }

        private void DealNextBatchToHand(int count, bool clearHandFirst)
        {
            if (count <= 1)
            {
                DealSingleCardSequential(filteredQueue.Count > 0 ? filteredQueue[Mathf.Clamp(currentIndex, 0, filteredQueue.Count - 1)] : null);
                return;
            }
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null) return;
            if (filteredQueue.Count == 0)
            {
                BattleUIManager.Instance?.LogCombatMessage("🧪 [SIM] No cards match the current filter.");
                return;
            }

            isSwappingCard = true;
            try
            {
                if (clearHandFirst)
                {
                    gm.humanPlayer.hand.Clear();
                }

                int dealt = 0;
                int startIdx = Mathf.Clamp(currentIndex, 0, filteredQueue.Count - 1);
                CardData firstDealt = null;

                for (int offset = 0; offset < filteredQueue.Count && dealt < count && gm.humanPlayer.hand.Count < PlayerState.DefaultMaxHandSize; offset++)
                {
                    var proto = filteredQueue[(startIdx + offset) % filteredQueue.Count];
                    if (proto == null) continue;
                    var clone = gm.CloneCardById(proto.id);
                    if (clone == null) continue;
                    gm.humanPlayer.hand.Add(clone);
                    if (firstDealt == null) firstDealt = clone;
                    dealt++;
                }

                if (firstDealt != null)
                {
                    activeFocusCard = firstDealt;
                    BattleUIManager.Instance?.ShowCardDetails(firstDealt);
                }
                BattleUIManager.Instance?.UpdateUI();
                RefreshTopBarUI();
            }
            finally
            {
                isSwappingCard = false;
            }
        }

        private void FillTestArena(int perSide)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            gm.SimulatorClearBoard();
            // Place varied targets across Left Flank (0), Center (2), Right Flank (4) so AoE/Cleave/Flank/Center/Barrier can all be tested!
            int[] slots = { 0, 2, 4, 1, 3, 5 };
            for (int i = 0; i < Mathf.Min(perSide, slots.Length); i++)
            {
                var allyDummy = gm.CreateSimulatorDummyCard($"Ally Dummy #{i + 1}", 14 + i * 3, 45 + i * 10, false);
                var enemyDummy = gm.CreateSimulatorDummyCard($"Enemy Dummy #{i + 1}", 10 + i * 2, 50 + i * 15, i == 1);
                SpawnDummyDirectly(true, allyDummy, slots[i]);
                SpawnDummyDirectly(false, enemyDummy, slots[i]);
            }
            gm.SimulatorRefreshResourcesAndReadiness();
        }

        private void SpawnDummyDirectly(bool playerSide, MonsterData dummyData, int slotIndex)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            var owner = playerSide ? gm.humanPlayer : gm.aiPlayer;
            if (owner == null || slotIndex < 0 || slotIndex >= owner.slots.Length) return;

            owner.slots[slotIndex].ClearSlot();
            var inst = new MonsterInstance(dummyData, gm.currentTurn);
            if (!dummyData.is_barrier) inst.canAttack = true;
            owner.slots[slotIndex].PlaceMonster(inst);
        }

        private void AddGraveyardTestUnits()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.allMonsters == null || gm.allMonsters.Count == 0) return;

            var m1 = gm.CloneCardById(gm.allMonsters[0].id);
            var m2 = gm.CloneCardById(gm.allMonsters[Mathf.Min(5, gm.allMonsters.Count - 1)].id);
            var m3 = gm.CloneCardById(gm.allMonsters[0].id);
            if (m1 != null) gm.humanPlayer.graveyard.Add(m1);
            if (m2 != null) gm.humanPlayer.graveyard.Add(m2);
            if (m3 != null) gm.aiPlayer.graveyard.Add(m3);

            BattleUIManager.Instance?.LogCombatMessage($"💀 [SIM] Added test monsters to Ally Graveyard ({gm.humanPlayer.graveyard.Count}) & Enemy Graveyard ({gm.aiPlayer.graveyard.Count}).");
            BattleUIManager.Instance?.UpdateUI();
        }

        private void RefreshAutoStageButtonUI()
        {
            if (autoStageToggleText != null)
                autoStageToggleText.text = autoStageSpellScenarios ? "AUTO STAGE: ON" : "AUTO STAGE: OFF";
            if (autoStageToggleImg != null)
                autoStageToggleImg.color = autoStageSpellScenarios
                    ? new Color(0.10f, 0.50f, 0.28f, 0.98f)
                    : new Color(0.24f, 0.26f, 0.34f, 0.98f);
        }

        private MonsterInstance SpawnRealMonsterForStage(bool playerSide, int slotIndex, int minCost, int maxCost, bool requireBarrier = false, bool requireActiveSkill = false, bool injured = false)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.allMonsters == null || gm.allMonsters.Count == 0) return null;
            var owner = playerSide ? gm.humanPlayer : gm.aiPlayer;
            if (owner == null || slotIndex < 0 || slotIndex >= owner.slots.Length) return null;

            MonsterData chosen = null;
            foreach (var md in gm.allMonsters)
            {
                if (md == null) continue;
                if (requireBarrier != md.is_barrier) continue;
                if (md.cost < minCost || md.cost > maxCost) continue;
                if (requireActiveSkill)
                {
                    var mops = V2CardMechanicsEngine.GetMonsterOps(md);
                    if (mops == null || mops.actives == null || mops.actives.Count == 0) continue;
                }
                chosen = md;
                break;
            }
            CardData card = chosen != null
                ? (gm.CloneCardById(chosen.id) ?? chosen)
                : gm.CreateSimulatorDummyCard(playerSide ? $"Ally T{minCost}" : $"Enemy T{minCost}", requireBarrier ? 0 : 10 + minCost * 3, 20 + minCost * 8, requireBarrier);

            owner.slots[slotIndex].ClearSlot();
            var inst = new MonsterInstance(card, gm.currentTurn);
            if (!inst.IsBarrier) inst.canAttack = true;
            if (injured && inst.currentDef > 12)
                inst.currentDef = Mathf.Max(6, inst.currentDef / 2);
            owner.slots[slotIndex].PlaceMonster(inst);
            return inst;
        }

        private void EnsureTestDecksPopulated()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            foreach (var p in new[] { gm.humanPlayer, gm.aiPlayer })
            {
                if (p == null) continue;
                p.deck.Clear();
                int addedMon = 0;
                for (int t = 1; t <= 6 && gm.allMonsters != null; t++)
                {
                    int perTier = 0;
                    foreach (var md in gm.allMonsters)
                    {
                        if (md != null && !md.is_barrier && md.cost == t)
                        {
                            var cl = gm.CloneCardById(md.id);
                            if (cl != null) { p.deck.Add(cl); addedMon++; perTier++; }
                            if (perTier >= 2) break;
                        }
                    }
                }
                int[] sampleSpells = { 171, 201, 231, 261, 291, 445, 450, 458 };
                foreach (int sid in sampleSpells)
                {
                    var sp = gm.CloneCardById(sid);
                    if (sp != null) p.deck.Add(sp);
                }
            }
        }

        private void StageSpellScenario(CardData spell)
        {
            var gm = GameManager.Instance;
            if (gm == null || spell == null || gm.humanPlayer == null || gm.aiPlayer == null) return;

            var p = gm.humanPlayer;
            var e = gm.aiPlayer;
            int id = spell.id;
            var op = V2CardMechanicsEngine.GetSpellOps(spell);
            string kind = op != null ? (op.kind ?? "") : "";

            gm.SimulatorClearBoard();
            p.graveyard.Clear();
            e.graveyard.Clear();
            e.hand.Clear();
            p.recalledDiscountedIds.Clear();
            p.exactCardManaDiscounts.Clear();
            p.discountedCardIds.Clear();
            p.exactCardManaCap1.Clear();
            p.leaderAntiHealTurns = 0;
            e.leaderAntiHealTurns = 0;
            p.manaBurnTurns = 0;
            e.manaBurnTurns = 0;
            p.spellsPlayedThisTurn = 0;
            e.spellsPlayedThisTurn = 0;
            p.maxHp = 400;
            e.maxHp = 400;
            p.currentHp = 320;
            e.currentHp = 320;
            p.power = 7;
            p.currentMana = 7;
            e.power = 6;
            e.currentMana = 6;

            EnsureTestDecksPopulated();

            string stageSummary;

            // 1) ALPHA (#171-#200): Healing, Cleanse, Anti-Heal Clear, Overheal, HP Lead
            if (id >= 171 && id <= 200)
            {
                p.currentHp = (id == 194) ? 350 : 240;
                e.currentHp = (id == 194) ? 230 : 320;
                if (id == 184 || id == 196) p.leaderAntiHealTurns = 2;

                var a0 = SpawnRealMonsterForStage(true, 1, 2, 3, false, false, injured: true);
                var a1 = SpawnRealMonsterForStage(true, 2, 3, 4, false, false, injured: true);
                var a2 = SpawnRealMonsterForStage(true, 4, 4, 5, false, false, injured: false);
                if (a0 != null) { a0.poisonDmg = 4; a0.weakenedTurns = 2; }
                if (a1 != null) { a1.burnDmg = 6; a1.burnTurns = 2; a1.currentDef = Mathf.Max(5, a1.currentDef / 2); }
                if (a2 != null) { a2.bleedDmg = 5; a2.bleedTurns = 2; }
                SpawnRealMonsterForStage(false, 1, 2, 3);
                var e1 = SpawnRealMonsterForStage(false, 2, 4, 5);
                if (e1 != null) e1.ApplyPermBuff(6, 6); // buffed enemy for #177 strip_buffs
                stageSummary = "Alpha Healing/Cleanse Stage: Ally HP damaged, 3 allies injured+debuffed, enemy buffed.";
            }
            // 2) SPARTA (#201-#230): Control, Resource Siege, Exorcism, Hand Tax, Mana Burn
            else if (id >= 201 && id <= 230)
            {
                SpawnRealMonsterForStage(true, 1, 2, 3);
                SpawnRealMonsterForStage(true, 3, 3, 4);
                var e0 = SpawnRealMonsterForStage(false, 0, 1, 2);
                var e1 = SpawnRealMonsterForStage(false, 2, 3, 4);
                var e2 = SpawnRealMonsterForStage(false, 4, 5, 6);
                if (e1 != null) e1.ApplyPermBuff(5, 5);
                if (e2 != null) e2.bonusReflectPct = 50;
                // Populate Enemy Hand (5 cards) & Enemy Leader Spirit for #229 Exorcism / hand disruption
                foreach (int eid in new[] { 171, 231, 445, 450, 291 })
                {
                    var ec = gm.CloneCardById(eid);
                    if (ec != null) e.hand.Add(ec);
                }
                if (gm.masterCardIndex.TryGetValue(11, out var ldr)) e.activeLeader = gm.CloneCardById(ldr.id) ?? ldr;
                stageSummary = "Sparta Siege Stage: 3 enemies (T1-T6, buffed), 5 enemy hand cards, 6 enemy Mana, Enemy Leader active.";
            }
            // 3) PYRO (#231-#260): Direct Burn, Detonate Burn, Strip Reflect/Evasion, Solar Sacrifice
            else if (id >= 231 && id <= 260)
            {
                var a0 = SpawnRealMonsterForStage(true, 1, 3, 4);
                var a1 = SpawnRealMonsterForStage(true, 3, 2, 3);
                if (a0 != null) a0.ApplyPermBuff(4, 0);
                var e0 = SpawnRealMonsterForStage(false, 0, 1, 2);
                var e1 = SpawnRealMonsterForStage(false, 2, 3, 4);
                var e2 = SpawnRealMonsterForStage(false, 3, 4, 5);
                var e3 = SpawnRealMonsterForStage(false, 5, 2, 3);
                if (e1 != null) { e1.burnDmg = 6; e1.burnTurns = 2; e1.bonusReflectPct = 50; }
                if (e2 != null) { e2.burnDmg = 6; e2.burnTurns = 2; e2.bonusEvasionPct = 35; }
                stageSummary = "Pyro Burn Stage: 2 allies (ready for Sacrifice), 4 enemies (2 Burning + Reflect/Evasion).";
            }
            // 4) VIPER (#261-#290): Poison, Bleed, Contagion, Corrosion, Execute
            else if (id >= 261 && id <= 290)
            {
                SpawnRealMonsterForStage(true, 1, 2, 3);
                SpawnRealMonsterForStage(true, 3, 3, 4);
                var e0 = SpawnRealMonsterForStage(false, 1, 1, 2);
                var e1 = SpawnRealMonsterForStage(false, 2, 3, 4);
                var e2 = SpawnRealMonsterForStage(false, 3, 4, 5);
                var e3 = SpawnRealMonsterForStage(false, 4, 2, 3);
                if (e0 != null) { e0.currentDef = 8; e0.poisonDmg = 5; }
                if (e1 != null) { e1.poisonDmg = 5; e1.bleedDmg = 5; e1.bleedTurns = 3; }
                if (e2 != null) { e2.contagionTurns = 3; }
                stageSummary = "Viper Venom Stage: 4 enemies (1 low-DEF Execute target, Poison + Bleed + Contagion active).";
            }
            // 5) BASTION (#291-#320): Barriers, Defense, Taunt, Reflect, ATK Halving
            else if (id >= 291 && id <= 320)
            {
                SpawnRealMonsterForStage(true, 1, 2, 4, requireBarrier: true);
                SpawnRealMonsterForStage(true, 3, 3, 5, requireBarrier: true);
                SpawnRealMonsterForStage(true, 2, 3, 4, requireBarrier: false, injured: true);
                SpawnRealMonsterForStage(true, 4, 2, 3, requireBarrier: false);
                var e0 = SpawnRealMonsterForStage(false, 1, 3, 4);
                var e1 = SpawnRealMonsterForStage(false, 2, 4, 5);
                var e2 = SpawnRealMonsterForStage(false, 4, 5, 6);
                if (e1 != null) e1.ApplyPermBuff(8, 0);
                stageSummary = "Bastion Fortress Stage: 2 Ally Barriers + 2 Ally fighters vs 3 high-ATK enemies.";
            }
            // 6) MIRAGE (#321-#350): Copy, Steal, Mind Control (T1-T3 / T5 / T6), Aura Theft, Spell Mimic
            else if (id >= 321 && id <= 350)
            {
                SpawnRealMonsterForStage(true, 1, 2, 3);
                var e0 = SpawnRealMonsterForStage(false, 0, 1, 2);
                var e1 = SpawnRealMonsterForStage(false, 2, 3, 3);
                var e2 = SpawnRealMonsterForStage(false, 3, 4, 5);
                var e3 = SpawnRealMonsterForStage(false, 5, 6, 7);
                if (e1 != null) { e1.tauntGranted = true; e1.bonusReflectPct = 50; e1.bonusEvasionPct = 35; }
                e.lastSpellPlayedId = 445; // For #327 Spell Mimic
                foreach (int eid in new[] { 231, 445, 450, 171 })
                {
                    var ec = gm.CloneCardById(eid);
                    if (ec != null) e.hand.Add(ec);
                }
                stageSummary = "Mirage Heist Stage: Enemy T2/T3/T5/T6 (1 w/ Taunt+Reflect+Evasion), 4 Enemy Hand Spells, lastSpell=#445.";
            }
            // 7) HIVE (#351-#380): Deck Summons, Swarm Clones, Flanks (1&6) & Center (3&4)
            else if (id >= 351 && id <= 380)
            {
                SpawnRealMonsterForStage(true, 0, 1, 2); // Flank 1
                SpawnRealMonsterForStage(true, 2, 2, 3); // Center 3
                SpawnRealMonsterForStage(true, 5, 1, 2); // Flank 6 (leaves 3 empty slots for summons!)
                SpawnRealMonsterForStage(false, 1, 2, 3);
                SpawnRealMonsterForStage(false, 2, 3, 4);
                SpawnRealMonsterForStage(false, 4, 4, 5);
                stageSummary = "Hive Swarm Stage: 3 Allies on Flanks(1,6)+Center(3) with 3 empty slots + full T1-T6 deck.";
            }
            // 8) REAPER (#381-#410): Graveyard Revive, Corpse Theft, Sacrifice, Fate Link
            else if (id >= 381 && id <= 410)
            {
                SpawnRealMonsterForStage(true, 1, 2, 3);
                SpawnRealMonsterForStage(true, 3, 3, 4);
                SpawnRealMonsterForStage(false, 1, 2, 3);
                SpawnRealMonsterForStage(false, 2, 4, 5);
                SpawnRealMonsterForStage(false, 4, 5, 6);
                // Populate Ally Graveyard (T2, T4, T5, T7 monsters + 2 spells) & Enemy Graveyard (T3, T5, T6)
                int[] allyTiers = { 2, 4, 5, 7 };
                foreach (int t in allyTiers)
                {
                    var m = gm.allMonsters.Find(x => x != null && !x.is_barrier && x.cost == t);
                    if (m != null) p.graveyard.Add(gm.CloneCardById(m.id) ?? m);
                }
                foreach (int sid in new[] { 445, 231 })
                {
                    var sp = gm.CloneCardById(sid);
                    if (sp != null) p.graveyard.Add(sp);
                }
                int[] enemyTiers = { 3, 5, 6 };
                foreach (int t in enemyTiers)
                {
                    var m = gm.allMonsters.Find(x => x != null && !x.is_barrier && x.cost == t);
                    if (m != null) e.graveyard.Add(gm.CloneCardById(m.id) ?? m);
                }
                stageSummary = $"Reaper Graveyard Stage: Ally GY={p.graveyard.Count} (T2/T4/T5/T7 + 2 Spells), Enemy GY={e.graveyard.Count}, 4 empty slots.";
            }
            // 9) TACTICIAN (#411-#440): Active Skill Monsters, Flanks/Center, Skill Reset
            else if (id >= 411 && id <= 440)
            {
                var a0 = SpawnRealMonsterForStage(true, 0, 2, 4, false, requireActiveSkill: true); // Flank 1
                var a1 = SpawnRealMonsterForStage(true, 2, 3, 5, false, requireActiveSkill: true); // Center 3
                var a2 = SpawnRealMonsterForStage(true, 3, 2, 4, false, requireActiveSkill: true); // Center 4
                if (a1 != null) a1.skillsUsedThisTurn = 1; // Already used skill so Reset/Double-Skill shows immediately!
                SpawnRealMonsterForStage(false, 0, 2, 3); // Flank 1
                SpawnRealMonsterForStage(false, 2, 3, 4); // Center 3
                SpawnRealMonsterForStage(false, 5, 4, 5); // Flank 6
                stageSummary = "Tactician Skill Stage: 3 Active-Skill Allies (1 exhausted) on Flank/Center vs Flank/Center enemies.";
            }
            // 10) ARCANE (#441-#470): Spell Combos, Hand Spells, Echo Graveyard, Mana Ramp
            else
            {
                p.spellsPlayedThisTurn = 2; // Pre-armed combo count so combo-scaling spells trigger immediately!
                if (id == 448 || id == 454 || id == 456 || id == 467)
                {
                    p.power = 4;
                    p.currentMana = Mathf.Max(spell.cost, 5);
                }
                // Add companion spells in hand for Hand-Discount / Copy / Mind Storm / Mulligan / Discard
                foreach (int companionId in new[] { 445, 450, 458 })
                {
                    if (companionId != id)
                    {
                        var cc = gm.CloneCardById(companionId);
                        if (cc != null) p.hand.Add(cc);
                    }
                }
                // Add a real T3 Spell in Ally Graveyard for #457 Arcane Echo & #465 Grand Echo
                var echoSpell = gm.CloneCardById(458);
                if (echoSpell != null) p.graveyard.Add(echoSpell);

                SpawnRealMonsterForStage(true, 2, 2, 4);
                SpawnRealMonsterForStage(false, 1, 2, 3);
                SpawnRealMonsterForStage(false, 2, 3, 4);
                SpawnRealMonsterForStage(false, 3, 4, 5);
                SpawnRealMonsterForStage(false, 5, 5, 6);
                stageSummary = $"Arcane Combo Stage: 2 prior spells played, 3 companion spells in hand, GY spell #458, Mana={p.currentMana}/{p.power}, 4 enemies.";
            }

            BattleUIManager.Instance?.LogCombatMessage($"🎯 [AUTO-STAGE #{id} {spell.name}] {stageSummary}", spell);
        }

        private static bool IsEvolvingMonsterCard(CardData c)
        {
            if (c == null || c.cardType != CardType.Monster) return false;
            if (c.id >= 1471 && c.id <= 1500) return true;
            return !string.IsNullOrEmpty(c.v2_ops_json) &&
                   c.v2_ops_json.IndexOf("evolve", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        /// <summary>
        /// Cycles through all Evolving Monsters in batches of 3 on Slots 1, 3, 5 (leaving Slots 2, 4, 6 empty
        /// so summon-triggered evolutions can be tested immediately) and populates Hand + Enemy test targets.
        /// </summary>
        private void SpawnNextEvolvingBatch()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null || gm.aiPlayer == null) return;

            var evolvingList = new List<CardData>();
            foreach (var c in orderedCatalog)
            {
                if (IsEvolvingMonsterCard(c)) evolvingList.Add(c);
            }
            if (evolvingList.Count == 0)
            {
                BattleUIManager.Instance?.LogCombatMessage("⚠️ [SIM] No Evolving Monsters found in loaded card database.");
                return;
            }

            if (evolvingBatchOffset >= evolvingList.Count) evolvingBatchOffset = 0;

            int batchCount = Mathf.Min(3, evolvingList.Count);
            var batch = new List<CardData>(batchCount);
            for (int i = 0; i < batchCount; i++)
            {
                batch.Add(evolvingList[(evolvingBatchOffset + i) % evolvingList.Count]);
            }

            int[] allyTestSlots = { 0, 2, 4 };
            isSwappingCard = true;
            V2CardMechanicsEngine.SuppressEvolutionTracking = true;
            try
            {
                gm.SimulatorClearBoard();
                gm.humanPlayer.hand.Clear();

                // Spawn 3 evolving monsters onto Slots 1, 3, 5 (leaving Slots 2, 4, 6 open for summoning!)
                for (int i = 0; i < batch.Count; i++)
                {
                    CardData proto = batch[i];
                    gm.SimulatorSpawnMonster(true, proto, requestedSlot: allyTestSlots[i], readyToAttack: true);
                    CardData handClone = gm.CloneCardById(proto.id);
                    if (handClone != null) gm.humanPlayer.hand.Add(handClone);
                }

                // Also add 2 cheap Fire fodder monsters into Hand so summon conditions can be tested right away
                int fireAdded = 0;
                foreach (var c in orderedCatalog)
                {
                    if (c != null && c.cardType == CardType.Monster && !c.is_barrier && !IsEvolvingMonsterCard(c) &&
                        string.Equals(c.element, "Fire", StringComparison.OrdinalIgnoreCase) && c.cost <= 2)
                    {
                        var fc = gm.CloneCardById(c.id);
                        if (fc != null)
                        {
                            gm.humanPlayer.hand.Add(fc);
                            fireAdded++;
                            if (fireAdded >= 2) break;
                        }
                    }
                }

                // Populate Enemy targets covering wounded, lethal-kill, and sturdy facing-lane evolution triggers
                var woundedDummy = gm.CreateSimulatorDummyCard("Wounded Target", 6, 28, false);
                SpawnDummyDirectly(false, woundedDummy, 0);
                if (gm.aiPlayer.slots[0]?.currentMonster != null)
                {
                    gm.aiPlayer.slots[0].currentMonster.currentDef = 16;
                }

                var fragileDummy1 = gm.CreateSimulatorDummyCard("Fragile Target A", 4, 8, false);
                SpawnDummyDirectly(false, fragileDummy1, 1);

                var tankDummy = gm.CreateSimulatorDummyCard("Facing Guardian", 6, 65, false);
                SpawnDummyDirectly(false, tankDummy, 2);

                var fragileDummy2 = gm.CreateSimulatorDummyCard("Fragile Target B", 4, 9, false);
                SpawnDummyDirectly(false, fragileDummy2, 3);

                var barrierDummy = gm.CreateSimulatorDummyCard("Barrier Target", 0, 50, true);
                SpawnDummyDirectly(false, barrierDummy, 4);

                gm.SimulatorRefreshResourcesAndReadiness();

                ApplyFilter(SimFilter.Evolving, keepCurrentCardId: false);
                int idxInFilter = filteredQueue.FindIndex(c => c.id == batch[0].id);
                if (idxInFilter >= 0) currentIndex = idxInFilter;
                activeFocusCard = gm.humanPlayer.hand.Count > 0 ? gm.humanPlayer.hand[0] : batch[0];

                BattleUIManager.Instance?.ClearBoardSelection();
                if (activeFocusCard != null) BattleUIManager.Instance?.ShowCardDetails(activeFocusCard);
                BattleUIManager.Instance?.UpdateUI();
                RefreshTopBarUI();
            }
            finally
            {
                V2CardMechanicsEngine.SuppressEvolutionTracking = false;
                isSwappingCard = false;
            }

            BattleUIManager.Instance?.LogCombatMessage(
                $"⚡ [SIM EVOLVING SET] Spawned #{batch[0].id}..#{batch[batch.Count - 1].id} on Slots 1, 3, 5 (Slots 2, 4, 6 empty for testing — click again for next 3)!");
            foreach (var c in batch)
            {
                BattleUIManager.Instance?.LogCombatMessage($"   • #{c.id} {c.name}: {c.description}", c);
            }

            evolvingBatchOffset = (evolvingBatchOffset + batchCount) % evolvingList.Count;
        }

        /// <summary>
        /// Immediately advances all live Evolving Monsters on board by +1 Stage using V2CardMechanicsEngine.EvolveUnit
        /// so artwork stages, stats, passives, SFX, and morph VFX can be inspected instantly.
        /// </summary>
        private void ForceEvolveBoardUnits()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            int evolvedCount = 0;
            if (gm.humanPlayer != null && gm.humanPlayer.slots != null)
            {
                foreach (var s in gm.humanPlayer.slots)
                {
                    var u = s?.currentMonster;
                    if (u != null && u.IsAlive && u.isEvolving && u.evoStage < 3)
                    {
                        u.evoEvolvedThisTurn = false;
                        V2CardMechanicsEngine.EvolveUnit(gm.humanPlayer, gm.aiPlayer, u);
                        evolvedCount++;
                    }
                }
            }
            if (gm.aiPlayer != null && gm.aiPlayer.slots != null)
            {
                foreach (var s in gm.aiPlayer.slots)
                {
                    var u = s?.currentMonster;
                    if (u != null && u.IsAlive && u.isEvolving && u.evoStage < 3)
                    {
                        u.evoEvolvedThisTurn = false;
                        V2CardMechanicsEngine.EvolveUnit(gm.aiPlayer, gm.humanPlayer, u);
                        evolvedCount++;
                    }
                }
            }

            if (evolvedCount == 0)
            {
                BattleUIManager.Instance?.LogCombatMessage("ℹ️ [SIM] No Stage 1 or Stage 2 Evolving Monsters on board to advance — click EVOLVING SET first.");
            }
            else
            {
                BattleUIManager.Instance?.UpdateUI();
            }
        }

        // =========================================================================
        // QA APPROVAL & ISSUE LOGGING (PERSISTENT JSON + MARKDOWN)
        // =========================================================================
        public void ApproveCard(CardData card, bool advanceAfter = true)
        {
            if (card == null || card.id >= 9000) return;
            var rec = BuildBaseRecord(card, "approved", new List<string>(), "");
            qaRecords[card.id] = rec;
            SaveAuditFiles();

            BattleUIManager.Instance?.LogCombatMessage($"✅ [QA APPROVED] #{card.id} {card.name} saved to audit log.", card);

            // Remove reviewed copy from hand and bring next card in sequence
            ReplaceReviewedCardInHandAndAdvance(card, advanceAfter);
            RefreshTopBarUI();
        }

        public void OpenIssueReportModal(CardData card, bool autoAdvanceOnSave = true)
        {
            if (card == null || card.id >= 9000) return;
            issueTargetCard = card;
            issueAutoAdvanceOnSave = autoAdvanceOnSave;
            selectedIssueTags.Clear();

            if (issueHeaderText != null)
            {
                issueHeaderText.text = $"❌ REPORT ISSUE — #{card.id}  {card.name}  ({card.cardType} • {card.element} • Cost {card.cost})";
            }
            if (issueDescPreviewText != null)
            {
                string stats = card.cardType == CardType.Monster ? $"ATK {card.atk} / DEF {card.def}  |  " : "";
                string desc = string.IsNullOrWhiteSpace(card.description) ? "(Empty description)" : card.description;
                issueDescPreviewText.text = $"{stats}Displayed Text:\n{desc}";
            }

            if (qaRecords.TryGetValue(card.id, out var existing))
            {
                if (existing.tags != null)
                {
                    foreach (var t in existing.tags) selectedIssueTags.Add(t);
                }
                if (issueNoteInput != null) issueNoteInput.text = existing.note ?? "";
            }
            else if (issueNoteInput != null)
            {
                issueNoteInput.text = "";
            }

            RefreshIssueTagButtonColors();
            UpdateIssueArabicPreview(issueNoteInput != null ? issueNoteInput.text : "");
            if (issueModalRoot != null)
            {
                issueModalRoot.SetActive(true);
                issueModalRoot.transform.SetAsLastSibling();
            }
            if (issueNoteInput != null)
            {
                issueNoteInput.ActivateInputField();
            }
        }

        private void UpdateIssueArabicPreview(string raw)
        {
            if (issueArabicPreviewText == null) return;
            if (string.IsNullOrWhiteSpace(raw))
            {
                issueArabicPreviewText.alignment = TextAnchor.MiddleCenter;
                issueArabicPreviewText.text = LocalizationManager.ShapeArabicMultiline("معاينة الملاحظة العربية المتصلة ستظهر هنا أثناء الكتابة...");
                issueArabicPreviewText.color = new Color(0.55f, 0.65f, 0.78f, 0.85f);
            }
            else
            {
                bool ar = ContainsArabic(raw);
                issueArabicPreviewText.alignment = ar ? TextAnchor.UpperRight : TextAnchor.UpperLeft;
                issueArabicPreviewText.text = ar ? LocalizationManager.ShapeArabicMultiline(raw) : raw;
                issueArabicPreviewText.color = new Color(0.95f, 0.98f, 0.78f, 1f);
            }
        }

        private void CommitIssueReport(bool advanceAfter)
        {
            if (issueTargetCard == null) return;
            string note = issueNoteInput != null ? issueNoteInput.text.Trim() : "";
            var tags = new List<string>(selectedIssueTags);
            if (tags.Count == 0 && string.IsNullOrEmpty(note))
            {
                tags.Add("General Issue");
            }

            var rec = BuildBaseRecord(issueTargetCard, "issue", tags, note);
            qaRecords[issueTargetCard.id] = rec;
            SaveAuditFiles();

            BattleUIManager.Instance?.LogCombatMessage(
                $"❌ [QA ISSUE LOGGED] #{issueTargetCard.id} {issueTargetCard.name} | Tags: {string.Join(", ", tags)} | Note: {note}",
                issueTargetCard);

            var reported = issueTargetCard;
            issueTargetCard = null;
            if (issueModalRoot != null) issueModalRoot.SetActive(false);

            ReplaceReviewedCardInHandAndAdvance(reported, advanceAfter);
            RefreshTopBarUI();
        }

        private void ReplaceReviewedCardInHandAndAdvance(CardData reviewedCard, bool advance)
        {
            var gm = GameManager.Instance;
            isSwappingCard = true;
            try
            {
                if (gm != null && gm.humanPlayer != null && reviewedCard != null)
                {
                    gm.humanPlayer.hand.RemoveAll(c => c != null && c.id == reviewedCard.id);
                }

                int prevIdx = currentIndex;
                if (activeFilter == SimFilter.PendingOnly || activeFilter == SimFilter.IssuesOnly)
                {
                    ApplyFilter(activeFilter, keepCurrentCardId: false);
                }

                if (!advance || filteredQueue.Count == 0)
                {
                    if (filteredQueue.Count == 0)
                    {
                        activeFocusCard = null;
                        gm?.humanPlayer?.hand.Clear();
                    }
                    BattleUIManager.Instance?.UpdateUI();
                    return;
                }

                int nextIdx = (prevIdx + 1) % filteredQueue.Count;
                if (activeFilter == SimFilter.PendingOnly)
                {
                    nextIdx = Mathf.Clamp(prevIdx, 0, filteredQueue.Count - 1);
                }

                currentIndex = nextIdx;
                DealSingleCardSequential(filteredQueue[currentIndex]);
            }
            finally
            {
                isSwappingCard = false;
            }
        }

        private CardQARecord BuildBaseRecord(CardData card, string status, List<string> tags, string note)
        {
            var gm = GameManager.Instance;
            CardData master = (gm != null && gm.masterCardIndex.TryGetValue(card.id, out var proto)) ? proto : card;

            var rec = new CardQARecord
            {
                card_id = master.id,
                card_name = master.name ?? "",
                card_type = master.cardType.ToString(),
                element = master.element ?? "",
                tribe = master.tribe ?? "",
                cost = master.cost,
                atk = master.atk,
                def = master.def,
                description = master.description ?? "",
                v2_ops_json = master.v2_ops_json ?? "",
                status = status,
                tags = tags ?? new List<string>(),
                note = note ?? "",
                board_snapshot = CaptureBoardSnapshot(),
                recent_combat_log = BattleUIManager.Instance != null
                    ? BattleUIManager.Instance.GetRecentCombatLogs(12)
                    : new List<string>(),
                timestamp = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")
            };
            return rec;
        }

        private string CaptureBoardSnapshot()
        {
            var gm = GameManager.Instance;
            if (gm == null) return "";
            var sb = new StringBuilder();
            sb.Append($"Turn {gm.currentTurn} | ");
            sb.Append($"You HP={gm.humanPlayer.currentHp}/{gm.humanPlayer.maxHp} Mana={gm.humanPlayer.currentMana}/{gm.humanPlayer.power} ");
            sb.Append($"AllyBoard=[");
            for (int i = 0; i < 6; i++)
            {
                var s = gm.humanPlayer.slots[i];
                if (s != null && s.IsOccupied && s.currentMonster != null)
                {
                    var m = s.currentMonster;
                    int effAtk = m.GetEffectiveAtk(gm.activeEnvironment, gm.humanPlayer);
                    sb.Append($"S{i + 1}:#{m.data.id}({effAtk}/{m.currentDef}) ");
                }
            }
            sb.Append($"] | Enemy HP={gm.aiPlayer.currentHp}/{gm.aiPlayer.maxHp} EnemyBoard=[");
            for (int i = 0; i < 6; i++)
            {
                var s = gm.aiPlayer.slots[i];
                if (s != null && s.IsOccupied && s.currentMonster != null)
                {
                    var m = s.currentMonster;
                    int effAtk = m.GetEffectiveAtk(gm.activeEnvironment, gm.aiPlayer);
                    sb.Append($"S{i + 1}:#{m.data.id}({effAtk}/{m.currentDef}) ");
                }
            }
            sb.Append("]");
            if (gm.activeEnvironment != null) sb.Append($" | Env={gm.activeEnvironment.name} Lv{gm.activeEnvironment.level}");
            if (gm.humanPlayer.activeLeader != null) sb.Append($" | AllyLeader=#{gm.humanPlayer.activeLeader.id}");
            if (gm.humanPlayer.activeCovenant != null) sb.Append($" | AllyCov=#{gm.humanPlayer.activeCovenant.id}");
            return sb.ToString();
        }

        private void LoadAuditRecords()
        {
            qaRecords.Clear();
            if (string.IsNullOrEmpty(jsonLogPath) || !File.Exists(jsonLogPath)) return;
            try
            {
                string raw = File.ReadAllText(jsonLogPath, Encoding.UTF8);
                var fileObj = JsonUtility.FromJson<CardQAAuditFile>(raw);
                if (fileObj != null && fileObj.records != null)
                {
                    foreach (var r in fileObj.records)
                    {
                        if (r != null && r.card_id > 0)
                        {
                            qaRecords[r.card_id] = r;
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[CardSimulator] Could not load existing QA log: {ex.Message}");
            }
        }

        private void SaveAuditFiles()
        {
            try
            {
                var sorted = new List<CardQARecord>(qaRecords.Values);
                sorted.Sort((a, b) => a.card_id.CompareTo(b.card_id));

                int okCount = 0;
                int issueCount = 0;
                foreach (var r in sorted)
                {
                    if (r.status == "approved") okCount++;
                    else if (r.status == "issue") issueCount++;
                }

                var fileObj = new CardQAAuditFile
                {
                    updated_at = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                    total_reviewed = sorted.Count,
                    total_approved = okCount,
                    total_issues = issueCount,
                    records = sorted
                };

                string json = JsonUtility.ToJson(fileObj, true);
                WriteFileAtomic(jsonLogPath, json);

                // Also write clean Markdown report focused on Issues for effortless human + AI triage
                var md = new StringBuilder();
                md.AppendLine("# Card QA Simulator — Reported Issues Log");
                md.AppendLine();
                md.AppendLine($"- **Last Updated:** {fileObj.updated_at}");
                md.AppendLine($"- **Total Reviewed:** {fileObj.total_reviewed} / {orderedCatalog.Count}");
                md.AppendLine($"- **Approved (OK):** {okCount}");
                md.AppendLine($"- **Reported Issues:** {issueCount}");
                md.AppendLine();
                md.AppendLine("---");
                md.AppendLine();

                if (issueCount == 0)
                {
                    md.AppendLine("_No card issues reported yet._");
                }
                else
                {
                    foreach (var r in sorted)
                    {
                        if (r.status != "issue") continue;
                        md.AppendLine($"## Card #{r.card_id} — {r.card_name} ({r.card_type})");
                        md.AppendLine($"- **Element / Tribe:** {r.element} / {(string.IsNullOrEmpty(r.tribe) ? "None" : r.tribe)} | **Cost:** {r.cost} | **Stats:** {r.atk} ATK / {r.def} DEF");
                        md.AppendLine($"- **Tags:** {(r.tags != null && r.tags.Count > 0 ? string.Join(", ", r.tags) : "None")}");
                        md.AppendLine($"- **User Note:** {(string.IsNullOrWhiteSpace(r.note) ? "(No note)" : r.note)}");
                        md.AppendLine($"- **Displayed Description:** `{r.description}`");
                        if (!string.IsNullOrWhiteSpace(r.v2_ops_json))
                        {
                            md.AppendLine($"- **Engine v2_ops_json:** `{r.v2_ops_json}`");
                        }
                        if (!string.IsNullOrWhiteSpace(r.board_snapshot))
                        {
                            md.AppendLine($"- **Board Snapshot:** {r.board_snapshot}");
                        }
                        if (r.recent_combat_log != null && r.recent_combat_log.Count > 0)
                        {
                            md.AppendLine("- **Recent Combat Log:**");
                            foreach (var line in r.recent_combat_log)
                            {
                                md.AppendLine($"  - {line}");
                            }
                        }
                        md.AppendLine($"- **Reported At:** {r.timestamp}");
                        md.AppendLine();
                    }
                }

                WriteFileAtomic(mdReportPath, md.ToString());
            }
            catch (Exception ex)
            {
                Debug.LogError($"[CardSimulator] Failed saving QA files: {ex.Message}");
            }
        }

        private static void WriteFileAtomic(string path, string content)
        {
            if (string.IsNullOrEmpty(path)) return;
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir)) Directory.CreateDirectory(dir);
            string tmp = path + ".tmp";
            File.WriteAllText(tmp, content, new UTF8Encoding(false));
            if (File.Exists(path)) File.Delete(path);
            File.Move(tmp, path);
        }

        // =========================================================================
        // INLINE PER-CARD QA BUTTONS ON EVERY HAND CARD (IN SIMULATOR MODE)
        // =========================================================================
        public void AttachHandCardQAButtons(GameObject cardObj, CardData card)
        {
            if (cardObj == null || card == null || card.id >= 9000) return;

            var visualRoot = cardObj.transform.Find("VisualRoot") ?? cardObj.transform;

            // Top-right Approve (✓) button
            var okBtn = CreateSmallCornerButton(
                visualRoot, "SimCardApproveBtn", "✓",
                new Color(0.10f, 0.56f, 0.28f, 0.96f), Color.white,
                new Vector2(36f, 74f), new Vector2(28f, 24f), 14,
                () => ApproveCard(card, advanceAfter: true));

            // Top-right Issue (✗) button right next to Approve
            var bugBtn = CreateSmallCornerButton(
                visualRoot, "SimCardIssueBtn", "✗",
                new Color(0.72f, 0.14f, 0.16f, 0.96f), Color.white,
                new Vector2(6f, 74f), new Vector2(28f, 24f), 14,
                () => OpenIssueReportModal(card, autoAdvanceOnSave: true));

            // Show existing verdict status pill if already reviewed
            if (qaRecords.TryGetValue(card.id, out var rec))
            {
                bool isOk = rec.status == "approved";
                var badge = GameBootstrapper.CreatePanel(
                    visualRoot, "SimVerdictPill",
                    isOk ? new Color(0.08f, 0.45f, 0.22f, 0.95f) : new Color(0.68f, 0.12f, 0.14f, 0.95f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(22f, 48f), new Vector2(44f, 18f));
                badge.GetComponent<Image>().raycastTarget = false;
                var txt = GameBootstrapper.CreateText(
                    badge.transform, "SimVerdictTxt", isOk ? "OK" : "BUG", 10,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(42f, 18f));
                txt.fontStyle = FontStyle.Bold;
                txt.raycastTarget = false;
            }
        }

        // =========================================================================
        // UI BUILDER (TOP SANDBOX DOCK + ISSUE MODAL + SPAWN PICKER MODAL)
        // =========================================================================
        private void BuildSimulatorUI(Transform root)
        {
            // Top Dock cleanly occupies the top-center zone scaled 1.22x for crisp readability & comfortable clicks
            topBarPanel = GameBootstrapper.CreateOrnatePanel(
                root, "SimulatorTopDock",
                new Color(0.04f, 0.06f, 0.11f, 0.97f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, -126f), new Vector2(1320f, 174f));
            topBarPanel.transform.localScale = Vector3.one * 1.22f;
            var dockOut = topBarPanel.AddComponent<Outline>();
            dockOut.effectColor = new Color(0.24f, 0.68f, 0.96f, 0.92f);
            dockOut.effectDistance = new Vector2(2f, 2f);

            // Make the entire Simulator Top Dock floating & draggable anywhere on screen!
            var dockRect = topBarPanel.GetComponent<RectTransform>();
            var dockDrag = topBarPanel.AddComponent<SimulatorDockDragger>();
            dockDrag.targetRect = dockRect;

            // Dedicated sleek grab handle bar at the top edge of the dock + 1-click Hide/Show toggle
            var grabBar = GameBootstrapper.CreatePanel(
                topBarPanel.transform, "SimDockDragHandle",
                new Color(0.10f, 0.16f, 0.26f, 0.96f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, 11f), new Vector2(460f, 22f));
            var grabOut = grabBar.AddComponent<Outline>();
            grabOut.effectColor = new Color(0.28f, 0.72f, 0.98f, 0.85f);
            var grabDrag = grabBar.AddComponent<SimulatorDockDragger>();
            grabDrag.targetRect = dockRect;
            var grabTxt = GameBootstrapper.CreateText(
                grabBar.transform, "GrabHandleTxt", ":::  DRAG TO MOVE BAR  :::", 10,
                new Color(0.76f, 0.90f, 1f), TextAnchor.MiddleCenter,
                new Vector2(-46f, 0f), new Vector2(340f, 20f));
            grabTxt.fontStyle = FontStyle.Bold;
            grabTxt.raycastTarget = false;

            bool dockMinimized = false;
            Text minBtnTxt = null;
            var minBtn = GameBootstrapper.CreateBeveledButton(
                grabBar.transform, "BtnMinimizeSimDock", "HIDE ▲",
                new Color(0.18f, 0.30f, 0.46f, 0.98f), Color.white,
                new Vector2(182f, 0f), new Vector2(82f, 20f), 9,
                () =>
                {
                    dockMinimized = !dockMinimized;
                    var dockImg = topBarPanel.GetComponent<Image>();
                    if (dockImg != null) dockImg.enabled = !dockMinimized;
                    if (dockOut != null) dockOut.enabled = !dockMinimized;
                    for (int ci = 0; ci < topBarPanel.transform.childCount; ci++)
                    {
                        var ch = topBarPanel.transform.GetChild(ci).gameObject;
                        if (ch == grabBar) continue;
                        if (ch == spellPlaystyleBar)
                            ch.SetActive(!dockMinimized && activeFilter == SimFilter.Spells);
                        else
                            ch.SetActive(!dockMinimized);
                    }
                    if (minBtnTxt != null) minBtnTxt.text = dockMinimized ? "SHOW ▼" : "HIDE ▲";
                });
            minBtnTxt = minBtn.GetComponentInChildren<Text>();

            // ---------------- ROW 1 (y = +58): Category Filters + Quick PYRO + Jump ID + Exit ----------------
            var filters = new (SimFilter f, string lbl, float x, float w)[]
            {
                (SimFilter.All, "ALL", -622f, 44f),
                (SimFilter.Monsters, "MONSTERS", -556f, 74f),
                (SimFilter.Evolving, "EVOLVING", -476f, 74f),
                (SimFilter.Spells, "SPELLS", -404f, 58f),
                (SimFilter.Leaders, "LEADERS", -274f, 66f),
                (SimFilter.Covenants, "COVENANTS", -194f, 80f),
                (SimFilter.Environments, "ENVS", -124f, 48f),
                (SimFilter.PendingOnly, "PENDING", -58f, 68f),
                (SimFilter.IssuesOnly, "ISSUES", 12f, 60f),
            };
            foreach (var item in filters)
            {
                var captured = item.f;
                var b = GameBootstrapper.CreateBeveledButton(
                    topBarPanel.transform, $"SimFilter_{item.f}", item.lbl,
                    new Color(0.12f, 0.18f, 0.28f, 0.98f), Color.white,
                    new Vector2(item.x, 58f), new Vector2(item.w, 28f), 10,
                    () =>
                    {
                        if (captured == SimFilter.Spells)
                            activeSpellPlaystyle = "";
                        currentIndex = 0;
                        ApplyFilter(captured, keepCurrentCardId: false);
                        DealSingleCardSequential(filteredQueue.Count > 0 ? filteredQueue[currentIndex] : null);
                    });
                filterBtnImages[captured] = b.GetComponent<Image>();
            }

            // 1-Click Direct Jump to Pyro Spells (#231-#260) right next to SPELLS
            var pyroQuickBtn = GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "SimFilter_QuickPyro", "PYRO",
                new Color(0.68f, 0.24f, 0.06f, 0.98f), new Color(1f, 0.94f, 0.78f),
                new Vector2(-342f, 58f), new Vector2(56f, 28f), 10,
                () =>
                {
                    activeSpellPlaystyle = "Pyro";
                    currentIndex = 0;
                    ApplyFilter(SimFilter.Spells, keepCurrentCardId: false);
                    DealSingleCardSequential(filteredQueue.Count > 0 ? filteredQueue[currentIndex] : null);
                });
            quickPyroBtnImage = pyroQuickBtn.GetComponent<Image>();

            // Sub-Bar directly below Top Dock (visible ONLY when SPELLS filter is active) for 1-click jump to ANY of the 10 Spell Playstyles
            spellPlaystyleBar = GameBootstrapper.CreatePanel(
                topBarPanel.transform, "SpellPlaystyleSubBar",
                new Color(0.05f, 0.07f, 0.12f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, -104f), new Vector2(1140f, 30f));
            var psOut = spellPlaystyleBar.AddComponent<Outline>();
            psOut.effectColor = new Color(0.75f, 0.42f, 0.16f, 0.75f);
            string[] playstyles = { "", "Pyro", "Arcane", "Alpha", "Sparta", "Viper", "Bastion", "Mirage", "Hive", "Reaper", "Tactician" };
            string[] psLabels   = { "ALL SPELLS", "PYRO", "ARCANE", "ALPHA", "SPARTA", "VIPER", "BASTION", "MIRAGE", "HIVE", "REAPER", "TACTICIAN" };
            float psW = 96f;
            float psGap = 6f;
            float psStartX = -((playstyles.Length - 1) * (psW + psGap)) * 0.5f;
            for (int i = 0; i < playstyles.Length; i++)
            {
                string capturedPs = playstyles[i];
                float bx = psStartX + i * (psW + psGap);
                var pb = GameBootstrapper.CreateBeveledButton(
                    spellPlaystyleBar.transform, $"BtnSpellPS_{psLabels[i]}", psLabels[i],
                    new Color(0.14f, 0.18f, 0.28f, 0.98f), Color.white,
                    new Vector2(bx, 0f), new Vector2(psW, 26f), 11,
                    () =>
                    {
                        activeSpellPlaystyle = capturedPs;
                        currentIndex = 0;
                        ApplyFilter(SimFilter.Spells, keepCurrentCardId: false);
                        DealSingleCardSequential(filteredQueue.Count > 0 ? filteredQueue[currentIndex] : null);
                    });
                spellPlaystyleBtnImages[capturedPs] = pb.GetComponent<Image>();
            }
            spellPlaystyleBar.SetActive(false);

            progressText = GameBootstrapper.CreateText(
                topBarPanel.transform, "SimProgressText",
                "Card 1/1500 | OK: 0 | Issues: 0", 11,
                new Color(0.95f, 0.88f, 0.62f), TextAnchor.MiddleCenter,
                new Vector2(186f, 58f), new Vector2(266f, 28f));
            progressText.fontStyle = FontStyle.Bold;

            jumpIdInput = CreateInputField(topBarPanel.transform, "JumpIdInput", "#ID", new Vector2(368f, 58f), new Vector2(64f, 28f), 12, false);
            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnJumpGo", "GO",
                new Color(0.18f, 0.36f, 0.56f, 0.98f), Color.white,
                new Vector2(422f, 58f), new Vector2(38f, 28f), 11,
                JumpToCardIdFromInput);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnSandboxControl", "CONTROL",
                new Color(0.10f, 0.48f, 0.56f, 0.98f), Color.white,
                new Vector2(486f, 58f), new Vector2(82f, 28f), 11,
                OpenSandboxControlModal);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnExitSimulator", "EXIT SIM",
                new Color(0.46f, 0.14f, 0.18f, 0.98f), Color.white,
                new Vector2(586f, 58f), new Vector2(100f, 28f), 11,
                () =>
                {
                    GameManager.Instance?.ExitSimulatorMode();
                    ExitSimulatorUI();
                    CardGalleryUIManager.Instance?.ShowMainMenu();
                });

            // ---------------- ROW 2 (y = +4): Active Card Display + QA Review + Queue ----------------
            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnPrevCard", "◀ PREV",
                new Color(0.16f, 0.24f, 0.36f, 0.98f), Color.white,
                new Vector2(-534f, 4f), new Vector2(84f, 38f), 12,
                () => StepQueue(-1, dealSingleToHand: true));

            var cardInfoBox = GameBootstrapper.CreatePanel(
                topBarPanel.transform, "ActiveCardInfoBox",
                new Color(0.08f, 0.11f, 0.18f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-282f, 4f), new Vector2(406f, 40f));
            var infoOut = cardInfoBox.AddComponent<Outline>();
            infoOut.effectColor = new Color(0.30f, 0.42f, 0.62f, 0.85f);

            currentCardTitleText = GameBootstrapper.CreateText(
                cardInfoBox.transform, "CurrentCardTitle", "Testing: #1 ...", 12,
                new Color(0.95f, 0.97f, 1f), TextAnchor.MiddleLeft,
                new Vector2(-42f, 8f), new Vector2(304f, 20f));
            currentCardTitleText.fontStyle = FontStyle.Bold;
            currentCardTitleText.resizeTextForBestFit = true;
            currentCardTitleText.resizeTextMinSize = 9;
            currentCardTitleText.resizeTextMaxSize = 13;

            currentCardStatusText = GameBootstrapper.CreateText(
                cardInfoBox.transform, "CurrentCardStatus", "UNREVIEWED", 10,
                new Color(0.75f, 0.84f, 0.95f), TextAnchor.MiddleLeft,
                new Vector2(-42f, -10f), new Vector2(304f, 18f));
            currentCardStatusText.fontStyle = FontStyle.Bold;

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnNextCard", "NEXT ▶",
                new Color(0.16f, 0.24f, 0.36f, 0.98f), Color.white,
                new Vector2(-30f, 4f), new Vector2(84f, 38f), 12,
                () => StepQueue(1, dealSingleToHand: true));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnApproveActive", "✓ APPROVE (OK)",
                new Color(0.10f, 0.52f, 0.26f, 0.98f), Color.white,
                new Vector2(96f, 4f), new Vector2(152f, 38f), 12,
                () => ApproveCard(activeFocusCard, advanceAfter: true));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnReportActive", "✗ REPORT ISSUE",
                new Color(0.68f, 0.14f, 0.16f, 0.98f), Color.white,
                new Vector2(256f, 4f), new Vector2(152f, 38f), 12,
                () => OpenIssueReportModal(activeFocusCard, autoAdvanceOnSave: true));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnDealFive", "NEXT PENDING",
                new Color(0.16f, 0.38f, 0.62f, 0.98f), Color.white,
                new Vector2(392f, 4f), new Vector2(110f, 38f), 11,
                JumpToFirstUnreviewed);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnRedealCopy", "RE-DEAL 1",
                new Color(0.28f, 0.22f, 0.48f, 0.98f), Color.white,
                new Vector2(494f, 4f), new Vector2(86f, 38f), 11,
                () => DealSingleCardSequential(activeFocusCard));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnPreviewVictory", "WIN",
                new Color(0.58f, 0.44f, 0.08f, 0.98f), Color.white,
                new Vector2(568f, 4f), new Vector2(54f, 38f), 11,
                () =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayVictory();
                    BattleUIManager.Instance?.ShowGameOverScreen(true, 12, 320, 0, 8, 5, "Stable Weather", 9);
                });

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnPreviewDefeat", "LOSE",
                new Color(0.56f, 0.12f, 0.16f, 0.98f), Color.white,
                new Vector2(626f, 4f), new Vector2(54f, 38f), 11,
                () =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayDefeat();
                    BattleUIManager.Instance?.ShowGameOverScreen(false, 12, 0, 260, 6, 4, "Stable Weather", 7);
                });

            // ---------------- ROW 3 (y = -54): Virtual Battlefield Setup Controls ----------------
            var autoStageBtn = GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnAutoStage", "AUTO STAGE: OFF",
                new Color(0.24f, 0.26f, 0.34f, 0.98f), Color.white,
                new Vector2(-598f, -54f), new Vector2(106f, 34f), 9,
                () =>
                {
                    autoStageSpellScenarios = !autoStageSpellScenarios;
                    RefreshAutoStageButtonUI();
                    if (autoStageSpellScenarios && activeFocusCard != null && activeFocusCard.cardType == CardType.Spell)
                        DealSingleCardSequential(activeFocusCard);
                });
            autoStageToggleText = autoStageBtn.GetComponentInChildren<Text>();
            autoStageToggleImg = autoStageBtn.GetComponent<Image>();

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnFill3v3", "3v3",
                new Color(0.20f, 0.34f, 0.50f, 0.98f), Color.white,
                new Vector2(-520f, -54f), new Vector2(44f, 34f), 10,
                () => FillTestArena(3));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnAddAlly", "+ ALLY",
                new Color(0.14f, 0.42f, 0.28f, 0.98f), Color.white,
                new Vector2(-460f, -54f), new Vector2(68f, 34f), 10,
                () => GameManager.Instance?.SimulatorSpawnMonster(true, null));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnAddEnemy", "+ ENEMY",
                new Color(0.48f, 0.18f, 0.20f, 0.98f), Color.white,
                new Vector2(-384f, -54f), new Vector2(76f, 34f), 10,
                () => GameManager.Instance?.SimulatorSpawnMonster(false, null));

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnSpawnAny", "SETUP BOARD",
                new Color(0.46f, 0.30f, 0.12f, 0.98f), Color.white,
                new Vector2(-289f, -54f), new Vector2(102f, 34f), 10,
                OpenSpawnPickerModal);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnSpawnCurEnemy", "CUR -> ENEMY",
                new Color(0.54f, 0.18f, 0.56f, 0.98f), Color.white,
                new Vector2(-181f, -54f), new Vector2(102f, 36f), 11,
                () =>
                {
                    if (activeFocusCard == null) return;
                    GameManager.Instance?.SimulatorCastCardAsEnemy(activeFocusCard);
                });

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnDebuffModal", "+ STATUS FX",
                new Color(0.54f, 0.16f, 0.34f, 0.98f), Color.white,
                new Vector2(-81f, -54f), new Vector2(86f, 34f), 10,
                OpenDebuffModal);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnAddGrave", "+ GRAVEYARD",
                new Color(0.24f, 0.22f, 0.32f, 0.98f), Color.white,
                new Vector2(15f, -54f), new Vector2(94f, 34f), 10,
                AddGraveyardTestUnits);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnFullManaHp", "FULL HP/MANA",
                new Color(0.12f, 0.40f, 0.48f, 0.98f), Color.white,
                new Vector2(117f, -54f), new Vector2(98f, 34f), 10,
                () => GameManager.Instance?.SimulatorRefreshResourcesAndReadiness());

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnClearBoard", "CLEAR",
                new Color(0.32f, 0.20f, 0.20f, 0.98f), Color.white,
                new Vector2(208f, -54f), new Vector2(72f, 34f), 10,
                () => GameManager.Instance?.SimulatorClearBoard());

            var enemyAtkBtn = GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnToggleEnemyAtk", "ENEMY: PASS",
                new Color(0.22f, 0.26f, 0.34f, 0.98f), Color.white,
                new Vector2(312f, -54f), new Vector2(122f, 34f), 10,
                () =>
                {
                    var gm = GameManager.Instance;
                    if (gm != null)
                    {
                        gm.simulatorEnemyMode = (gm.simulatorEnemyMode + 1) % 3;
                        gm.simulatorEnemyAttacks = (gm.simulatorEnemyMode == 1);
                        RefreshTopBarUI();
                    }
                });
            enemyAtkToggleText = enemyAtkBtn.GetComponentInChildren<Text>();

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnSpawnEvolvingSet", "EVOLVING SET",
                new Color(0.66f, 0.42f, 0.06f, 0.98f), Color.white,
                new Vector2(452f, -54f), new Vector2(142f, 34f), 10,
                SpawnNextEvolvingBatch);

            GameBootstrapper.CreateBeveledButton(
                topBarPanel.transform, "BtnForceEvolveBoard", "EVOLVE +1",
                new Color(0.46f, 0.18f, 0.66f, 0.98f), Color.white,
                new Vector2(584f, -54f), new Vector2(108f, 34f), 10,
                ForceEvolveBoardUnits);

            BuildIssueReportModal(root);
            BuildSpawnPickerModal(root);
            BuildDebuffModal(root);
            BuildSandboxControlModal(root);
        }

        private void BuildIssueReportModal(Transform root)
        {
            issueModalRoot = GameBootstrapper.CreatePanel(
                root, "SimulatorIssueModalBackdrop",
                new Color(0f, 0f, 0f, 0.72f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var card = GameBootstrapper.CreateOrnatePanel(
                issueModalRoot.transform, "IssueModalCard",
                new Color(0.06f, 0.08f, 0.14f, 0.99f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(820f, 620f));
            var outl = card.AddComponent<Outline>();
            outl.effectColor = new Color(0.92f, 0.28f, 0.30f, 0.95f);
            outl.effectDistance = new Vector2(2f, 2f);

            issueHeaderText = GameBootstrapper.CreateText(
                card.transform, "IssueModalHeader", "REPORT CARD ISSUE", 17,
                new Color(1f, 0.84f, 0.62f), TextAnchor.MiddleCenter,
                new Vector2(0f, 272f), new Vector2(780f, 36f));
            issueHeaderText.fontStyle = FontStyle.Bold;

            var descBox = GameBootstrapper.CreatePanel(
                card.transform, "IssueDescBox",
                new Color(0.04f, 0.05f, 0.09f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, 184f), new Vector2(760f, 112f));
            issueDescPreviewText = GameBootstrapper.CreateText(
                descBox.transform, "IssueDescPreview", "", 13,
                new Color(0.86f, 0.92f, 0.98f), TextAnchor.UpperLeft,
                Vector2.zero, new Vector2(736f, 98f));
            issueDescPreviewText.horizontalOverflow = HorizontalWrapMode.Wrap;
            issueDescPreviewText.verticalOverflow = VerticalWrapMode.Truncate;

            var tagLbl = GameBootstrapper.CreateText(
                card.transform, "QuickTagsLabel", "SELECT ISSUE TYPE TAGS (OPTIONAL):", 11,
                new Color(0.70f, 0.84f, 0.96f), TextAnchor.MiddleLeft,
                new Vector2(-200f, 108f), new Vector2(360f, 22f));
            tagLbl.fontStyle = FontStyle.Bold;

            // 7 Quick-Tag Toggle Buttons across 2 crisp rows
            for (int i = 0; i < QuickIssueTags.Length; i++)
            {
                string tag = QuickIssueTags[i];
                int row = i / 4;
                int col = i % 4;
                float x = -282f + col * 188f;
                float y = 74f - row * 36f;
                var b = GameBootstrapper.CreateBeveledButton(
                    card.transform, $"TagBtn_{i}", tag,
                    new Color(0.14f, 0.18f, 0.28f, 0.98f), Color.white,
                    new Vector2(x, y), new Vector2(178f, 28f), 11,
                    () =>
                    {
                        if (selectedIssueTags.Contains(tag)) selectedIssueTags.Remove(tag);
                        else selectedIssueTags.Add(tag);
                        RefreshIssueTagButtonColors();
                    });
                tagBtnImages[tag] = b.GetComponent<Image>();
            }

            var noteLbl = GameBootstrapper.CreateText(
                card.transform, "NoteInputLabel", "DESCRIBE THE ISSUE (ENGLISH OR ARABIC — LIVE CONNECTED ARABIC PREVIEW BELOW):", 11,
                new Color(0.95f, 0.88f, 0.65f), TextAnchor.MiddleLeft,
                new Vector2(-20f, -4f), new Vector2(720f, 22f));
            noteLbl.fontStyle = FontStyle.Bold;

            issueNoteInput = CreateInputField(
                card.transform, "IssueNoteInput",
                "Write what did not match or what failed on the battlefield...",
                new Vector2(0f, -66f), new Vector2(760f, 92f), 14, true);
            issueNoteInput.onValueChanged.AddListener(UpdateIssueArabicPreview);

            // Live Connected Arabic RTL Preview Box (eliminates fragmented Arabic while keeping clean UTF-8 input!)
            var arPrevBox = GameBootstrapper.CreatePanel(
                card.transform, "IssueArabicPreviewBox",
                new Color(0.05f, 0.08f, 0.12f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, -166f), new Vector2(760f, 88f));
            var arPrevOut = arPrevBox.AddComponent<Outline>();
            arPrevOut.effectColor = new Color(0.28f, 0.66f, 0.52f, 0.85f);
            issueArabicPreviewText = GameBootstrapper.CreateText(
                arPrevBox.transform, "IssueArabicPreviewTxt", "", 15,
                new Color(0.95f, 0.98f, 0.78f), TextAnchor.UpperRight,
                Vector2.zero, new Vector2(736f, 76f));
            if (dynamicUiFont != null) issueArabicPreviewText.font = dynamicUiFont;
            issueArabicPreviewText.horizontalOverflow = HorizontalWrapMode.Wrap;
            issueArabicPreviewText.verticalOverflow = VerticalWrapMode.Truncate;

            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnSaveIssueNext", "SAVE ISSUE & NEXT",
                new Color(0.72f, 0.16f, 0.18f, 0.98f), Color.white,
                new Vector2(-210f, -264f), new Vector2(230f, 44f), 13,
                () => CommitIssueReport(advanceAfter: true));

            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnSaveIssueOnly", "SAVE ONLY",
                new Color(0.26f, 0.34f, 0.50f, 0.98f), Color.white,
                new Vector2(20f, -264f), new Vector2(160f, 44f), 13,
                () => CommitIssueReport(advanceAfter: false));

            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnCancelIssue", "CANCEL",
                new Color(0.20f, 0.22f, 0.28f, 0.98f), new Color(0.88f, 0.90f, 0.95f),
                new Vector2(210f, -264f), new Vector2(150f, 44f), 13,
                () =>
                {
                    issueTargetCard = null;
                    issueModalRoot.SetActive(false);
                });

            issueModalRoot.SetActive(false);
        }

        private void BuildSpawnPickerModal(Transform root)
        {
            spawnModalRoot = GameBootstrapper.CreatePanel(
                root, "SimulatorSpawnModalBackdrop",
                new Color(0f, 0f, 0f, 0.72f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var card = GameBootstrapper.CreateOrnatePanel(
                spawnModalRoot.transform, "SpawnModalCard",
                new Color(0.06f, 0.08f, 0.14f, 0.99f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(840f, 610f));
            var outl = card.AddComponent<Outline>();
            outl.effectColor = new Color(0.32f, 0.72f, 0.98f, 0.95f);
            outl.effectDistance = new Vector2(2f, 2f);

            var hdr = GameBootstrapper.CreateText(
                card.transform, "SpawnHeader", "BOARD & ARENA SETUP — MONSTERS, ENVIRONMENTS, LEADERS & COVENANTS", 15,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleCenter,
                new Vector2(0f, 276f), new Vector2(800f, 28f));
            hdr.fontStyle = FontStyle.Bold;

            // Row A (y = +238): Category Tabs
            var cats = new (SpawnPickerCategory cat, string lbl, float x, float w)[]
            {
                (SpawnPickerCategory.Monsters, "MONSTERS", -308f, 134f),
                (SpawnPickerCategory.Spells, "CAST SPELL", -166f, 136f),
                (SpawnPickerCategory.Environments, "ENVIRONMENTS", -16f, 148f),
                (SpawnPickerCategory.Leaders, "SPIRITS", 136f, 140f),
                (SpawnPickerCategory.Covenants, "COVENANTS", 284f, 140f),
            };
            foreach (var item in cats)
            {
                var captured = item.cat;
                var cb = GameBootstrapper.CreateBeveledButton(
                    card.transform, $"BtnSpawnCat_{item.cat}", item.lbl,
                    new Color(0.14f, 0.20f, 0.30f, 0.98f), Color.white,
                    new Vector2(item.x, 238f), new Vector2(item.w, 30f), 11,
                    () =>
                    {
                        spawnCategory = captured;
                        RefreshSpawnTargetButtons();
                        PopulateSpawnMonsterList();
                    });
                spawnCatBtnImages[captured] = cb.GetComponent<Image>();
            }

            // Row B (y = +198): Side Selector (Ally vs Enemy) + Slot Selector (Auto, 1..6)
            var bAlly = GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnSpawnSideAlly", "TARGET: ALLY SIDE",
                new Color(0.14f, 0.44f, 0.28f, 0.98f), Color.white,
                new Vector2(-290f, 198f), new Vector2(180f, 30f), 11,
                () => { spawnTargetPlayerSide = true; RefreshSpawnTargetButtons(); });
            spawnSideAllyImg = bAlly.GetComponent<Image>();

            var bEnemy = GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnSpawnSideEnemy", "TARGET: ENEMY SIDE",
                new Color(0.58f, 0.18f, 0.20f, 0.98f), Color.white,
                new Vector2(-98f, 198f), new Vector2(184f, 30f), 11,
                () => { spawnTargetPlayerSide = false; RefreshSpawnTargetButtons(); });
            spawnSideEnemyImg = bEnemy.GetComponent<Image>();

            string[] slotLabels = { "AUTO", "S1", "S2", "S3", "S4", "S5", "S6" };
            for (int i = 0; i < 7; i++)
            {
                int slotVal = i - 1;
                var sb = GameBootstrapper.CreateBeveledButton(
                    card.transform, $"BtnSpawnSlot_{i}", slotLabels[i],
                    new Color(0.16f, 0.22f, 0.34f, 0.98f), Color.white,
                    new Vector2(38f + i * 50f, 198f), new Vector2(46f, 30f), 10,
                    () => { spawnTargetSlot = slotVal; RefreshSpawnTargetButtons(); });
                spawnSlotBtnImages[i] = sb.GetComponent<Image>();
            }

            // Row C1 (y = +158): Monster Quick Dummy Presets Row
            spawnPresetsRow = new GameObject("SpawnPresetsRow");
            spawnPresetsRow.transform.SetParent(card.transform, false);
            var prRect = spawnPresetsRow.AddComponent<RectTransform>();
            prRect.anchorMin = new Vector2(0.5f, 0.5f);
            prRect.anchorMax = new Vector2(0.5f, 0.5f);
            prRect.anchoredPosition = new Vector2(0f, 158f);
            prRect.sizeDelta = new Vector2(800f, 30f);

            GameBootstrapper.CreateBeveledButton(spawnPresetsRow.transform, "PresetTank", "Tank (8/75)",
                new Color(0.20f, 0.30f, 0.44f, 0.98f), Color.white, new Vector2(-300f, 0f), new Vector2(140f, 28f), 10,
                () => SpawnPresetDummy("Tank Dummy", 8, 75, false));
            GameBootstrapper.CreateBeveledButton(spawnPresetsRow.transform, "PresetStriker", "Striker (24/35)",
                new Color(0.44f, 0.22f, 0.20f, 0.98f), Color.white, new Vector2(-150f, 0f), new Vector2(140f, 28f), 10,
                () => SpawnPresetDummy("Striker Dummy", 24, 35, false));
            GameBootstrapper.CreateBeveledButton(spawnPresetsRow.transform, "PresetBarrier", "Barrier (0/70)",
                new Color(0.18f, 0.38f, 0.36f, 0.98f), Color.white, new Vector2(0f, 0f), new Vector2(140f, 28f), 10,
                () => SpawnPresetDummy("Barrier Dummy", 0, 70, true));
            GameBootstrapper.CreateBeveledButton(spawnPresetsRow.transform, "PresetWeak", "Low HP (6/12)",
                new Color(0.36f, 0.28f, 0.16f, 0.98f), Color.white, new Vector2(150f, 0f), new Vector2(140f, 28f), 10,
                () => SpawnPresetDummy("Low HP Dummy", 6, 12, false));
            GameBootstrapper.CreateBeveledButton(spawnPresetsRow.transform, "BtnClearTargetSlot", "CLEAR SIDE SLOTS",
                new Color(0.46f, 0.16f, 0.18f, 0.98f), Color.white, new Vector2(304f, 0f), new Vector2(146f, 28f), 10,
                () =>
                {
                    var gm = GameManager.Instance;
                    var owner = spawnTargetPlayerSide ? gm?.humanPlayer : gm?.aiPlayer;
                    if (owner == null) return;
                    if (spawnTargetSlot >= 0 && spawnTargetSlot < owner.slots.Length)
                        owner.slots[spawnTargetSlot]?.ClearSlot();
                    else
                        for (int s = 0; s < owner.slots.Length; s++) owner.slots[s]?.ClearSlot();
                    BattleUIManager.Instance?.UpdateUI();
                });

            // Row C2 (y = +158): Environment Level & Clear Controls Row
            spawnEnvControlsRow = new GameObject("SpawnEnvControlsRow");
            spawnEnvControlsRow.transform.SetParent(card.transform, false);
            var envRect = spawnEnvControlsRow.AddComponent<RectTransform>();
            envRect.anchorMin = new Vector2(0.5f, 0.5f);
            envRect.anchorMax = new Vector2(0.5f, 0.5f);
            envRect.anchoredPosition = new Vector2(0f, 158f);
            envRect.sizeDelta = new Vector2(800f, 30f);

            for (int lvl = 1; lvl <= 3; lvl++)
            {
                int capturedLvl = lvl;
                var lb = GameBootstrapper.CreateBeveledButton(
                    spawnEnvControlsRow.transform, $"BtnEnvLvl_{lvl}", $"SET ARENA LV {lvl}",
                    new Color(0.18f, 0.34f, 0.52f, 0.98f), Color.white,
                    new Vector2(-340f + lvl * 136f, 0f), new Vector2(126f, 28f), 10,
                    () =>
                    {
                        spawnEnvLevel = capturedLvl;
                        var gm = GameManager.Instance;
                        if (gm != null && gm.activeEnvironment != null)
                            gm.SimulatorSetEnvironment(gm.activeEnvironment, spawnEnvLevel);
                        RefreshSpawnTargetButtons();
                    });
                spawnEnvLevelBtnImages[lvl - 1] = lb.GetComponent<Image>();
            }
            GameBootstrapper.CreateBeveledButton(
                spawnEnvControlsRow.transform, "BtnClearActiveEnv", "CLEAR SHARED ENV",
                new Color(0.48f, 0.18f, 0.18f, 0.98f), Color.white,
                new Vector2(246f, 0f), new Vector2(170f, 28f), 10,
                () => GameManager.Instance?.SimulatorSetEnvironment(null, 0));

            // Row D (y = +116): Search Input + Match Count + Close
            spawnSearchInput = CreateInputField(card.transform, "SpawnSearchInput", "Filter by #ID, Name, Element, Tribe, or Effect...",
                new Vector2(-120f, 116f), new Vector2(520f, 32f), 12, false);
            spawnSearchInput.onValueChanged.AddListener(_ => PopulateSpawnMonsterList());

            spawnCountStatusText = GameBootstrapper.CreateText(
                card.transform, "SpawnCountStatus", "0 shown", 11,
                new Color(0.75f, 0.88f, 0.98f), TextAnchor.MiddleCenter,
                new Vector2(204f, 116f), new Vector2(114f, 30f));

            GameBootstrapper.CreateBeveledButton(card.transform, "BtnSpawnClose", "CLOSE",
                new Color(0.42f, 0.16f, 0.18f, 0.98f), Color.white, new Vector2(328f, 116f), new Vector2(110f, 32f), 11,
                () => spawnModalRoot.SetActive(false));

            // Scrollable List
            var scrollObj = GameBootstrapper.CreatePanel(
                card.transform, "SpawnScrollRect",
                new Color(0.04f, 0.05f, 0.09f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, -96f), new Vector2(786f, 376f));
            var sr = scrollObj.AddComponent<ScrollRect>();
            sr.horizontal = false;
            sr.vertical = true;
            sr.scrollSensitivity = 32f;

            var viewport = GameBootstrapper.CreatePanel(scrollObj.transform, "Viewport", new Color(0, 0, 0, 0.01f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            viewport.AddComponent<RectMask2D>();
            sr.viewport = viewport.GetComponent<RectTransform>();

            var content = new GameObject("Content");
            content.transform.SetParent(viewport.transform, false);
            var cRect = content.AddComponent<RectTransform>();
            cRect.anchorMin = new Vector2(0f, 1f);
            cRect.anchorMax = new Vector2(1f, 1f);
            cRect.pivot = new Vector2(0.5f, 1f);
            cRect.sizeDelta = new Vector2(0f, 0f);
            var vlg = content.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 4f;
            vlg.padding = new RectOffset(8, 8, 8, 8);
            vlg.childControlWidth = true;
            vlg.childControlHeight = false;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;
            var csf = content.AddComponent<ContentSizeFitter>();
            csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            sr.content = cRect;
            spawnListContent = content.transform;

            spawnModalRoot.SetActive(false);
        }

        private void OpenSpawnPickerModal()
        {
            if (spawnModalRoot == null) return;
            RefreshSpawnTargetButtons();
            PopulateSpawnMonsterList();
            spawnModalRoot.SetActive(true);
            spawnModalRoot.transform.SetAsLastSibling();
        }

        private void SpawnPresetDummy(string label, int atk, int def, bool isBarrier)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            var owner = spawnTargetPlayerSide ? gm.humanPlayer : gm.aiPlayer;
            int slot = spawnTargetSlot;
            if (slot < 0)
            {
                for (int i = 0; i < 6; i++)
                {
                    if (owner.slots[i] != null && !owner.slots[i].IsOccupied) { slot = i; break; }
                }
            }
            if (slot < 0) slot = 0;
            var d = gm.CreateSimulatorDummyCard(label, atk, def, isBarrier);
            SpawnDummyDirectly(spawnTargetPlayerSide, d, slot);
            BattleUIManager.Instance?.LogCombatMessage($"🧪 [SIM] Spawned preset [{label}] ({atk}/{def}) on {(spawnTargetPlayerSide ? "ALLY" : "ENEMY")} Slot {slot + 1}.");
            BattleUIManager.Instance?.UpdateUI();
        }

        private void PopulateSpawnMonsterList()
        {
            if (spawnListContent == null) return;
            for (int i = spawnListContent.childCount - 1; i >= 0; i--)
            {
                Destroy(spawnListContent.GetChild(i).gameObject);
            }

            if (spawnCategory == SpawnPickerCategory.Leaders || spawnCategory == SpawnPickerCategory.Covenants)
            {
                string clearLbl = spawnCategory == SpawnPickerCategory.Leaders
                    ? $"[CLEAR] Remove {(spawnTargetPlayerSide ? "ALLY" : "ENEMY")} Commander Spirit"
                    : $"[CLEAR] Remove {(spawnTargetPlayerSide ? "ALLY" : "ENEMY")} Covenant";
                var clrBtn = GameBootstrapper.CreateBeveledButton(
                    spawnListContent, "SpawnItem_ClearSlot", clearLbl,
                    new Color(0.36f, 0.14f, 0.16f, 0.98f), new Color(1f, 0.88f, 0.88f),
                    Vector2.zero, new Vector2(750f, 30f), 11,
                    () =>
                    {
                        if (spawnCategory == SpawnPickerCategory.Leaders)
                            GameManager.Instance?.SimulatorEquipLeader(spawnTargetPlayerSide, null);
                        else
                            GameManager.Instance?.SimulatorEquipCovenant(spawnTargetPlayerSide, null);
                    });
                var cle = clrBtn.gameObject.AddComponent<LayoutElement>();
                cle.preferredHeight = 30f;
                cle.minHeight = 30f;
            }

            CardType targetType = spawnCategory switch
            {
                SpawnPickerCategory.Spells => CardType.Spell,
                SpawnPickerCategory.Environments => CardType.Environment,
                SpawnPickerCategory.Leaders => CardType.Leader,
                SpawnPickerCategory.Covenants => CardType.Covenant,
                _ => CardType.Monster
            };

            string q = spawnSearchInput != null ? spawnSearchInput.text.Trim().ToLowerInvariant() : "";
            int totalMatches = 0;
            int shown = 0;
            const int MaxVisibleRows = 320;

            foreach (var c in orderedCatalog)
            {
                if (c == null || c.cardType != targetType) continue;
                if (!string.IsNullOrEmpty(q))
                {
                    bool idMatch = c.id.ToString().Contains(q);
                    bool nameMatch = !string.IsNullOrEmpty(c.name) && c.name.ToLowerInvariant().Contains(q);
                    bool elemMatch = !string.IsNullOrEmpty(c.element) && c.element.ToLowerInvariant().Contains(q);
                    bool tribeMatch = !string.IsNullOrEmpty(c.tribe) && c.tribe.ToLowerInvariant().Contains(q);
                    bool playMatch = !string.IsNullOrEmpty(c.playstyle) && c.playstyle.ToLowerInvariant().Contains(q);
                    bool descMatch = !string.IsNullOrEmpty(c.description) && c.description.ToLowerInvariant().Contains(q);
                    if (!idMatch && !nameMatch && !elemMatch && !tribeMatch && !playMatch && !descMatch) continue;
                }

                totalMatches++;
                if (shown >= MaxVisibleRows) continue;

                var captured = c;
                string label;
                if (targetType == CardType.Monster)
                {
                    label = $"#{c.id}  {c.name}  |  {c.element} {c.tribe}  |  Cost {c.cost}  •  ATK {c.atk} / DEF {c.def}";
                }
                else if (targetType == CardType.Spell)
                {
                    string ps = string.IsNullOrEmpty(c.playstyle) ? c.element : c.playstyle;
                    string briefDesc = string.IsNullOrEmpty(c.description) ? "" : c.description.Replace("\n", " ");
                    if (briefDesc.Length > 52) briefDesc = briefDesc.Substring(0, 52) + "...";
                    label = $"#{c.id}  {c.name}  |  {ps} • {c.cost}M  |  {briefDesc}";
                }
                else
                {
                    string briefDesc = string.IsNullOrEmpty(c.description) ? "" : c.description.Replace("\n", " ");
                    if (briefDesc.Length > 52) briefDesc = briefDesc.Substring(0, 52) + "...";
                    label = $"#{c.id}  {c.name}  |  {c.element} {c.cardType}  |  {briefDesc}";
                }

                var rowBtn = GameBootstrapper.CreateBeveledButton(
                    spawnListContent, $"SpawnItem_{c.id}", label,
                    new Color(0.10f, 0.14f, 0.22f, 0.98f), new Color(0.92f, 0.96f, 1f),
                    Vector2.zero, new Vector2(750f, 30f), 11,
                    () =>
                    {
                        var gm = GameManager.Instance;
                        if (gm == null) return;
                        if (captured.cardType == CardType.Monster)
                            gm.SimulatorSpawnMonster(spawnTargetPlayerSide, captured, spawnTargetSlot);
                        else if (captured.cardType == CardType.Spell)
                        {
                            if (spawnModalRoot != null) spawnModalRoot.SetActive(false);
                            gm.SimulatorCastSpellAsSide(spawnTargetPlayerSide, captured, spawnTargetSlot);
                        }
                        else if (captured.cardType == CardType.Environment)
                            gm.SimulatorSetEnvironment(captured, spawnEnvLevel);
                        else if (captured.cardType == CardType.Leader)
                            gm.SimulatorEquipLeader(spawnTargetPlayerSide, captured);
                        else if (captured.cardType == CardType.Covenant)
                            gm.SimulatorEquipCovenant(spawnTargetPlayerSide, captured);
                    });
                var le = rowBtn.gameObject.AddComponent<LayoutElement>();
                le.preferredHeight = 30f;
                le.minHeight = 30f;
                var txt = rowBtn.GetComponentInChildren<Text>();
                if (txt != null) txt.alignment = TextAnchor.MiddleLeft;

                shown++;
            }

            if (spawnCountStatusText != null)
            {
                spawnCountStatusText.text = totalMatches > shown ? $"{shown}/{totalMatches} shown" : $"{totalMatches} match{(totalMatches == 1 ? "" : "es")}";
            }
        }

        // =========================================================================
        // UI REFRESH HELPERS
        // =========================================================================
        private void RefreshTopBarUI()
        {
            int okCnt = 0;
            int bugCnt = 0;
            foreach (var kv in qaRecords)
            {
                if (kv.Value.status == "approved") okCnt++;
                else if (kv.Value.status == "issue") bugCnt++;
            }

            if (progressText != null)
            {
                int pos = filteredQueue.Count > 0 ? (currentIndex + 1) : 0;
                progressText.text = $"Queue {pos}/{filteredQueue.Count}  |  OK: {okCnt}  •  Issues: {bugCnt}";
            }

            if (activeFocusCard != null)
            {
                if (currentCardTitleText != null)
                {
                    currentCardTitleText.text = $"#{activeFocusCard.id}  {activeFocusCard.name}  ({activeFocusCard.cardType} • {activeFocusCard.cost} Mana)";
                }
                if (currentCardStatusText != null)
                {
                    if (qaRecords.TryGetValue(activeFocusCard.id, out var rec))
                    {
                        if (rec.status == "approved")
                        {
                            currentCardStatusText.text = "STATUS: APPROVED (OK)";
                            currentCardStatusText.color = new Color(0.30f, 0.94f, 0.56f);
                        }
                        else
                        {
                            string brief = string.IsNullOrEmpty(rec.note) ? string.Join(", ", rec.tags) : rec.note;
                            if (brief.Length > 34) brief = brief.Substring(0, 34) + "...";
                            if (dynamicUiFont != null) currentCardStatusText.font = dynamicUiFont;
                            currentCardStatusText.text = ContainsArabic(brief)
                                ? $"ISSUE: {LocalizationManager.ShapeArabicMultiline(brief)}"
                                : $"STATUS: ISSUE ({brief})";
                            currentCardStatusText.color = new Color(1f, 0.42f, 0.42f);
                        }
                    }
                    else
                    {
                        currentCardStatusText.text = "STATUS: UNREVIEWED — Play card then Approve or Report";
                        currentCardStatusText.color = new Color(0.76f, 0.84f, 0.96f);
                    }
                }
            }
            else
            {
                if (currentCardTitleText != null) currentCardTitleText.text = "No cards in current filter";
                if (currentCardStatusText != null) currentCardStatusText.text = "Switch filter tab above";
            }

            if (enemyAtkToggleText != null && GameManager.Instance != null)
            {
                int em = GameManager.Instance.simulatorEnemyMode;
                enemyAtkToggleText.text = em == 2 ? "ENEMY: FULL AI" : (em == 1 || GameManager.Instance.simulatorEnemyAttacks ? "ENEMY: ATTACK" : "ENEMY: PASS");
            }
            RefreshSandboxControlStats();
        }

        private void UpdateFilterButtonHighlights()
        {
            foreach (var kv in filterBtnImages)
            {
                if (kv.Value == null) continue;
                bool active = kv.Key == activeFilter;
                if (kv.Key == SimFilter.Evolving)
                {
                    kv.Value.color = active
                        ? new Color(0.84f, 0.56f, 0.10f, 1f)
                        : new Color(0.42f, 0.28f, 0.08f, 0.96f);
                }
                else
                {
                    kv.Value.color = active
                        ? new Color(0.18f, 0.46f, 0.78f, 1f)
                        : (kv.Key == SimFilter.IssuesOnly
                            ? new Color(0.36f, 0.14f, 0.16f, 0.96f)
                            : new Color(0.12f, 0.18f, 0.28f, 0.96f));
                }
            }

            bool isPyroActive = activeFilter == SimFilter.Spells &&
                string.Equals(activeSpellPlaystyle, "Pyro", StringComparison.OrdinalIgnoreCase);
            if (quickPyroBtnImage != null)
            {
                quickPyroBtnImage.color = isPyroActive
                    ? new Color(0.95f, 0.36f, 0.06f, 1f)
                    : new Color(0.56f, 0.20f, 0.06f, 0.96f);
            }
            if (spellPlaystyleBar != null)
            {
                spellPlaystyleBar.SetActive(activeFilter == SimFilter.Spells);
            }
            foreach (var kv in spellPlaystyleBtnImages)
            {
                if (kv.Value == null) continue;
                bool activePs = string.Equals(kv.Key, activeSpellPlaystyle ?? "", StringComparison.OrdinalIgnoreCase);
                kv.Value.color = activePs
                    ? (string.Equals(kv.Key, "Pyro", StringComparison.OrdinalIgnoreCase)
                        ? new Color(0.92f, 0.34f, 0.06f, 1f)
                        : new Color(0.20f, 0.50f, 0.82f, 1f))
                    : new Color(0.13f, 0.18f, 0.28f, 0.96f);
            }
        }

        private void RefreshIssueTagButtonColors()
        {
            foreach (var kv in tagBtnImages)
            {
                if (kv.Value == null) continue;
                kv.Value.color = selectedIssueTags.Contains(kv.Key)
                    ? new Color(0.76f, 0.22f, 0.22f, 1f)
                    : new Color(0.14f, 0.18f, 0.28f, 0.98f);
            }
        }

        private void RefreshSpawnTargetButtons()
        {
            foreach (var kv in spawnCatBtnImages)
            {
                if (kv.Value == null) continue;
                kv.Value.color = kv.Key == spawnCategory
                    ? new Color(0.22f, 0.50f, 0.82f, 1f)
                    : new Color(0.14f, 0.20f, 0.30f, 0.96f);
            }

            if (spawnPresetsRow != null) spawnPresetsRow.SetActive(spawnCategory == SpawnPickerCategory.Monsters);
            if (spawnEnvControlsRow != null) spawnEnvControlsRow.SetActive(spawnCategory == SpawnPickerCategory.Environments);

            for (int i = 0; i < spawnEnvLevelBtnImages.Length; i++)
            {
                if (spawnEnvLevelBtnImages[i] == null) continue;
                bool activeLvl = (i + 1) == spawnEnvLevel;
                spawnEnvLevelBtnImages[i].color = activeLvl
                    ? new Color(0.18f, 0.58f, 0.36f, 1f)
                    : new Color(0.14f, 0.24f, 0.36f, 0.95f);
            }

            if (spawnSideAllyImg != null)
                spawnSideAllyImg.color = spawnTargetPlayerSide ? new Color(0.14f, 0.56f, 0.30f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);
            if (spawnSideEnemyImg != null)
                spawnSideEnemyImg.color = !spawnTargetPlayerSide ? new Color(0.68f, 0.18f, 0.20f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);

            for (int i = 0; i < spawnSlotBtnImages.Length; i++)
            {
                if (spawnSlotBtnImages[i] == null) continue;
                bool active = (i - 1) == spawnTargetSlot;
                spawnSlotBtnImages[i].color = active
                    ? new Color(0.22f, 0.52f, 0.84f, 1f)
                    : new Color(0.14f, 0.20f, 0.30f, 0.95f);
            }
        }

        private void BuildDebuffModal(Transform root)
        {
            // Sleek Right-Side Docked Vertical Drawer (NO arena-covering backdrop! Stays open while testing)
            debuffModalRoot = GameBootstrapper.CreateOrnatePanel(
                root, "SimulatorStatusRightDrawer",
                new Color(0.05f, 0.07f, 0.12f, 0.94f),
                new Vector2(1f, 0.02f), new Vector2(1f, 0.84f),
                new Vector2(-118f, 0f), new Vector2(228f, 0f));
            var drawerRt = debuffModalRoot.GetComponent<RectTransform>();
            drawerRt.pivot = new Vector2(0.5f, 0.5f);
            drawerRt.anchoredPosition = new Vector2(-118f, 0f);
            drawerRt.sizeDelta = new Vector2(228f, 0f);
            var outl = debuffModalRoot.AddComponent<Outline>();
            outl.effectColor = new Color(0.82f, 0.36f, 0.54f, 0.90f);
            outl.effectDistance = new Vector2(1.5f, 1.5f);

            // Header + Close X
            var hdr = GameBootstrapper.CreateText(
                debuffModalRoot.transform, "StatusDrawerHdr", "STATUS VFX", 12,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleLeft,
                Vector2.zero, Vector2.zero);
            hdr.fontStyle = FontStyle.Bold;
            var hdrRt = hdr.rectTransform;
            hdrRt.anchorMin = new Vector2(0.05f, 0.945f);
            hdrRt.anchorMax = new Vector2(0.56f, 0.992f);
            hdrRt.offsetMin = Vector2.zero; hdrRt.offsetMax = Vector2.zero;

            // Shift Left/Right toggle so user can uncover Right-Wing Covenant/Environment/Spirit slots in 1 click!
            bool drawerShiftedLeft = false;
            Text shiftBtnTxt = null;
            var shiftBtn = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnDebuffShiftPos", "◀",
                new Color(0.16f, 0.30f, 0.48f, 0.98f), Color.white,
                Vector2.zero, Vector2.zero, 11,
                () =>
                {
                    drawerShiftedLeft = !drawerShiftedLeft;
                    drawerRt.anchoredPosition = new Vector2(drawerShiftedLeft ? -385f : -118f, 0f);
                    if (shiftBtnTxt != null) shiftBtnTxt.text = drawerShiftedLeft ? "▶" : "◀";
                });
            shiftBtnTxt = shiftBtn.GetComponentInChildren<Text>();
            var shiftRt = shiftBtn.GetComponent<RectTransform>();
            shiftRt.anchorMin = new Vector2(0.58f, 0.948f);
            shiftRt.anchorMax = new Vector2(0.76f, 0.990f);
            shiftRt.offsetMin = Vector2.zero; shiftRt.offsetMax = Vector2.zero;

            var closeBtn = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnDebuffClose", "✕",
                new Color(0.46f, 0.14f, 0.18f, 0.98f), Color.white,
                Vector2.zero, Vector2.zero, 11,
                () => debuffModalRoot.SetActive(false));
            var closeRt = closeBtn.GetComponent<RectTransform>();
            closeRt.anchorMin = new Vector2(0.78f, 0.948f);
            closeRt.anchorMax = new Vector2(0.96f, 0.990f);
            closeRt.offsetMin = Vector2.zero; closeRt.offsetMax = Vector2.zero;

            // Side Selector (ALLY / ENEMY)
            var bAlly = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnDebuffSideAlly", "ALLY",
                new Color(0.14f, 0.20f, 0.28f, 0.95f), Color.white,
                Vector2.zero, Vector2.zero, 10,
                () => { debuffTargetPlayerSide = true; RefreshDebuffTargetButtons(); });
            var bAllyRt = bAlly.GetComponent<RectTransform>();
            bAllyRt.anchorMin = new Vector2(0.04f, 0.895f);
            bAllyRt.anchorMax = new Vector2(0.49f, 0.940f);
            bAllyRt.offsetMin = Vector2.zero; bAllyRt.offsetMax = Vector2.zero;
            debuffSideAllyImg = bAlly.GetComponent<Image>();

            var bEnemy = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnDebuffSideEnemy", "ENEMY",
                new Color(0.68f, 0.18f, 0.20f, 1f), Color.white,
                Vector2.zero, Vector2.zero, 10,
                () => { debuffTargetPlayerSide = false; RefreshDebuffTargetButtons(); });
            var bEnemyRt = bEnemy.GetComponent<RectTransform>();
            bEnemyRt.anchorMin = new Vector2(0.51f, 0.895f);
            bEnemyRt.anchorMax = new Vector2(0.96f, 0.940f);
            bEnemyRt.offsetMin = Vector2.zero; bEnemyRt.offsetMax = Vector2.zero;
            debuffSideEnemyImg = bEnemy.GetComponent<Image>();

            // Slot Selector (ALL, S1..S6) in one slim strip
            string[] slotLabels = { "ALL", "1", "2", "3", "4", "5", "6" };
            for (int i = 0; i < 7; i++)
            {
                int slotVal = i - 1;
                var sb = GameBootstrapper.CreateBeveledButton(
                    debuffModalRoot.transform, $"BtnDebuffSlot_{i}", slotLabels[i],
                    new Color(0.16f, 0.22f, 0.34f, 0.98f), Color.white,
                    Vector2.zero, Vector2.zero, 9,
                    () => { debuffTargetSlot = slotVal; RefreshDebuffTargetButtons(); });
                var sbRt = sb.GetComponent<RectTransform>();
                float x0 = 0.04f + i * (0.92f / 7f);
                float x1 = x0 + (0.92f / 7f) - 0.008f;
                sbRt.anchorMin = new Vector2(x0, 0.850f);
                sbRt.anchorMax = new Vector2(x1, 0.888f);
                sbRt.offsetMin = Vector2.zero; sbRt.offsetMax = Vector2.zero;
                debuffSlotBtnImages[i] = sb.GetComponent<Image>();
            }

            // Compact 2-column vertical list of all Status VFX buttons (stays open so you see the arena live!)
            var statuses = new (string kind, string label, Color bg)[]
            {
                ("burn",           "1. BURN",         new Color(0.76f, 0.24f, 0.08f, 0.98f)),
                ("poison",         "2. POISON",       new Color(0.10f, 0.54f, 0.20f, 0.98f)),
                ("bleed",          "3. BLEED",        new Color(0.66f, 0.10f, 0.18f, 0.98f)),
                ("contagion",      "4. CONTAG",       new Color(0.38f, 0.56f, 0.12f, 0.98f)),

                ("shifting_curse", "5. CURSE",        new Color(0.42f, 0.14f, 0.38f, 0.98f)),
                ("death_prophecy", "6. DEATH",        new Color(0.24f, 0.12f, 0.34f, 0.98f)),
                ("shared_pain",    "7. PAIN",         new Color(0.58f, 0.16f, 0.20f, 0.98f)),
                ("fate_link",      "8. LINK",         new Color(0.44f, 0.14f, 0.44f, 0.98f)),

                ("freeze",         "9. FREEZE",       new Color(0.12f, 0.48f, 0.72f, 0.98f)),
                ("silence",        "10. SILENCE",     new Color(0.46f, 0.16f, 0.68f, 0.98f)),
                ("disarm",         "11. DISARM",      new Color(0.38f, 0.40f, 0.46f, 0.98f)),
                ("skill_lock",     "12. SKL-LCK",     new Color(0.32f, 0.20f, 0.52f, 0.98f)),

                ("root",           "13. ROOT",        new Color(0.30f, 0.48f, 0.16f, 0.98f)),
                ("weaken",         "14. WEAKEN",      new Color(0.62f, 0.18f, 0.38f, 0.98f)),
                ("vulnerable",     "15. VULN",        new Color(0.74f, 0.34f, 0.10f, 0.98f)),
                ("stealth",        "16. STEALTH",     new Color(0.18f, 0.22f, 0.40f, 0.98f)),

                ("taunt",          "18. TAUNT",       new Color(0.52f, 0.36f, 0.08f, 0.98f)),
                ("reflect",        "19. REFLECT",     new Color(0.48f, 0.26f, 0.10f, 0.98f)),
                ("spell_reflect",  "20. SPL-REF",     new Color(0.20f, 0.30f, 0.56f, 0.98f)),
                ("evasion",        "21. EVASION",     new Color(0.12f, 0.44f, 0.32f, 0.98f)),

                ("leech",          "22. LEECH",       new Color(0.56f, 0.08f, 0.20f, 0.98f)),
                ("blood_siphon",   "30. B.SIPHON",    new Color(0.76f, 0.14f, 0.44f, 0.98f)),
                ("double_strike",  "24a. DOUBLE",     new Color(0.08f, 0.48f, 0.68f, 0.98f)),
                ("double_skill",   "24b. 2x SKILL",   new Color(0.68f, 0.46f, 0.08f, 0.98f)),
                ("test_dodge",     "💨 TEST DODGE",   new Color(0.10f, 0.56f, 0.46f, 0.98f)),
                ("cocoon",         "28a. COCOON",     new Color(0.22f, 0.46f, 0.36f, 0.98f)),
                ("immortal",       "28b. IMMORT",     new Color(0.56f, 0.40f, 0.12f, 0.98f)),
                ("bind_cov",       "⛓ BIND COV",     new Color(0.46f, 0.32f, 0.14f, 0.98f)),
                ("break_cov",      "💥 BREAK COV",    new Color(0.56f, 0.14f, 0.44f, 0.98f)),
                ("lane_lock",      "38. LANE LOCK",   new Color(0.10f, 0.40f, 0.64f, 0.98f)),
                ("slot_trap",      "39. SLOT TRAP",   new Color(0.62f, 0.16f, 0.12f, 0.98f)),
            };

            const int cols = 2;
            int rows = (statuses.Length + cols - 1) / cols; // 12 rows
            float topY = 0.835f;
            float botY = 0.105f;
            float rowSpan = (topY - botY) / rows;

            for (int idx = 0; idx < statuses.Length; idx++)
            {
                int r = idx / cols;
                int c = idx % cols;
                string k = statuses[idx].kind;
                var btn = GameBootstrapper.CreateBeveledButton(
                    debuffModalRoot.transform, $"BtnApply_{k}", statuses[idx].label,
                    statuses[idx].bg, Color.white,
                    Vector2.zero, Vector2.zero, 9,
                    () => GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, k));
                var bRt = btn.GetComponent<RectTransform>();
                float x0 = c == 0 ? 0.04f : 0.51f;
                float x1 = c == 0 ? 0.49f : 0.96f;
                float y1 = topY - r * rowSpan;
                float y0 = y1 - rowSpan + 0.008f;
                bRt.anchorMin = new Vector2(x0, y0);
                bRt.anchorMax = new Vector2(x1, y1);
                bRt.offsetMin = Vector2.zero; bRt.offsetMax = Vector2.zero;
            }

            // Bottom Quick Combos: ALL 4 DoTs + CLEAR ALL
            var btnAll4 = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnApplyAll4Dots", "ALL 4 DoTs",
                new Color(0.46f, 0.34f, 0.10f, 0.98f), Color.white,
                Vector2.zero, Vector2.zero, 9,
                () =>
                {
                    GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, "burn");
                    GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, "poison");
                    GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, "bleed");
                    GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, "contagion");
                });
            var a4Rt = btnAll4.GetComponent<RectTransform>();
            a4Rt.anchorMin = new Vector2(0.04f, 0.052f);
            a4Rt.anchorMax = new Vector2(0.96f, 0.095f);
            a4Rt.offsetMin = Vector2.zero; a4Rt.offsetMax = Vector2.zero;

            var btnClear = GameBootstrapper.CreateBeveledButton(
                debuffModalRoot.transform, "BtnCleanseTarget", "CLEAR ALL",
                new Color(0.14f, 0.46f, 0.36f, 0.98f), Color.white,
                Vector2.zero, Vector2.zero, 10,
                () => GameManager.Instance?.SimulatorApplyStatusEffect(debuffTargetPlayerSide, debuffTargetSlot, "cleanse"));
            var clRt = btnClear.GetComponent<RectTransform>();
            clRt.anchorMin = new Vector2(0.04f, 0.008f);
            clRt.anchorMax = new Vector2(0.96f, 0.048f);
            clRt.offsetMin = Vector2.zero; clRt.offsetMax = Vector2.zero;

            debuffModalRoot.SetActive(false);
        }

        private void BuildSandboxControlModal(Transform root)
        {
            sandboxCtrlModalRoot = GameBootstrapper.CreatePanel(
                root, "SimulatorSandboxControlBackdrop",
                new Color(0f, 0f, 0f, 0.72f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var card = GameBootstrapper.CreateOrnatePanel(
                sandboxCtrlModalRoot.transform, "SandboxControlCard",
                new Color(0.06f, 0.08f, 0.14f, 0.99f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(820f, 520f));
            var outl = card.AddComponent<Outline>();
            outl.effectColor = new Color(0.18f, 0.76f, 0.86f, 0.95f);
            outl.effectDistance = new Vector2(2f, 2f);

            var hdr = GameBootstrapper.CreateText(
                card.transform, "SandboxHdr", "FULL SANDBOX CONTROL — PLAYER (ALLY) & OPPONENT (ENEMY)", 16,
                new Color(0.95f, 0.88f, 0.62f), TextAnchor.MiddleCenter,
                new Vector2(0f, 228f), new Vector2(780f, 30f));
            hdr.fontStyle = FontStyle.Bold;

            sandboxLiveStatsText = GameBootstrapper.CreateText(
                card.transform, "SandboxStats", "ALLY: 400 HP | 20 Mana    •    ENEMY: 400 HP | 20 Mana    •    Round 1", 12,
                new Color(0.75f, 0.92f, 0.98f), TextAnchor.MiddleCenter,
                new Vector2(0f, 194f), new Vector2(780f, 24f));
            sandboxLiveStatsText.fontStyle = FontStyle.Bold;

            // Side Selector Row (y = 152)
            var bAlly = GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnCtrlSideAlly", "TARGET: ALLY (YOU)",
                new Color(0.14f, 0.56f, 0.30f, 1f), Color.white,
                new Vector2(-180f, 152f), new Vector2(320f, 36f), 12,
                () => { sandboxCtrlTargetAlly = true; RefreshSandboxControlStats(); });
            sandboxSideAllyImg = bAlly.GetComponent<Image>();

            var bEnemy = GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnCtrlSideEnemy", "TARGET: ENEMY (OPPONENT)",
                new Color(0.68f, 0.18f, 0.20f, 1f), Color.white,
                new Vector2(180f, 152f), new Vector2(320f, 36f), 12,
                () => { sandboxCtrlTargetAlly = false; RefreshSandboxControlStats(); });
            sandboxSideEnemyImg = bEnemy.GetComponent<Image>();

            // Row 1: HP Controls (y = 98)
            var hpBtns = new (string lbl, int hpDelta, int setHp, Color col, float x)[]
            {
                ("-50 HP", -50, -1, new Color(0.56f, 0.16f, 0.18f, 1f), -285f),
                ("+50 HP", 50, -1, new Color(0.14f, 0.48f, 0.26f, 1f), -95f),
                ("SET 10 HP (LETHAL TEST)", 0, 10, new Color(0.62f, 0.28f, 0.10f, 1f), 95f),
                ("FULL 400 HP", 0, 400, new Color(0.12f, 0.44f, 0.44f, 1f), 285f),
            };
            foreach (var hb in hpBtns)
            {
                var c = hb;
                GameBootstrapper.CreateBeveledButton(
                    card.transform, $"BtnHp_{c.lbl}", c.lbl, c.col, Color.white,
                    new Vector2(c.x, 98f), new Vector2(176f, 36f), 11,
                    () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, hpDelta: c.hpDelta, setHp: c.setHp); RefreshSandboxControlStats(); });
            }

            // Row 2: Mana, Aether & Shield Controls (y = 44)
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnManaPlus5", "+5 MANA", new Color(0.16f, 0.34f, 0.62f, 1f), Color.white,
                new Vector2(-310f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, manaDelta: 5); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnManaZero", "0 MANA", new Color(0.34f, 0.20f, 0.26f, 1f), Color.white,
                new Vector2(-186f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, setMana: 0); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnManaFull", "20 MANA", new Color(0.12f, 0.42f, 0.68f, 1f), Color.white,
                new Vector2(-62f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, setMana: 20); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnAetherPlus", "+10 AETHER", new Color(0.42f, 0.22f, 0.60f, 1f), Color.white,
                new Vector2(62f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, aetherDelta: 10); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnShieldPlus", "+30 SHIELD", new Color(0.22f, 0.44f, 0.56f, 1f), Color.white,
                new Vector2(186f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, shieldDelta: 30); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnShieldClr", "0 SHIELD", new Color(0.32f, 0.24f, 0.24f, 1f), Color.white,
                new Vector2(310f, 44f), new Vector2(114f, 36f), 11,
                () => { GameManager.Instance?.SimulatorModifyResources(sandboxCtrlTargetAlly, clearShield: true); RefreshSandboxControlStats(); });

            // Row 3: Hand & Card Deployment Controls (y = -18)
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnCurToHand", "CUR -> SIDE HAND", new Color(0.24f, 0.36f, 0.56f, 1f), Color.white,
                new Vector2(-285f, -18f), new Vector2(176f, 38f), 11,
                () => { if (activeFocusCard != null) GameManager.Instance?.SimulatorAddCardToHand(sandboxCtrlTargetAlly, activeFocusCard); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnCastCurEnemy", "CAST CUR AS ENEMY", new Color(0.56f, 0.18f, 0.46f, 1f), Color.white,
                new Vector2(-95f, -18f), new Vector2(176f, 38f), 11,
                () => { if (activeFocusCard != null) GameManager.Instance?.SimulatorCastCardAsEnemy(activeFocusCard); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnDrawSide", "DRAW +1 CARD", new Color(0.16f, 0.44f, 0.36f, 1f), Color.white,
                new Vector2(95f, -18f), new Vector2(176f, 38f), 11,
                () => { GameManager.Instance?.SimulatorDrawCard(sandboxCtrlTargetAlly); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnClearHandSide", "CLEAR SIDE HAND", new Color(0.40f, 0.18f, 0.20f, 1f), Color.white,
                new Vector2(285f, -18f), new Vector2(176f, 38f), 11,
                () => { GameManager.Instance?.SimulatorClearHand(sandboxCtrlTargetAlly); RefreshSandboxControlStats(); });

            // Row 4: Board & Live Combat Trigger Controls (y = -82)
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnClearSideBoard", "CLEAR SIDE BOARD", new Color(0.46f, 0.16f, 0.18f, 1f), Color.white,
                new Vector2(-285f, -82f), new Vector2(176f, 40f), 11,
                () => { GameManager.Instance?.SimulatorClearSideBoard(sandboxCtrlTargetAlly); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnRefreshSide", "REFRESH ATK & SKILLS", new Color(0.12f, 0.48f, 0.42f, 1f), Color.white,
                new Vector2(-95f, -82f), new Vector2(176f, 40f), 11,
                () => { GameManager.Instance?.SimulatorRefreshSideReadiness(sandboxCtrlTargetAlly); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnEnemyAtkNow", "ENEMY ATTACK NOW!", new Color(0.76f, 0.20f, 0.14f, 1f), Color.white,
                new Vector2(95f, -82f), new Vector2(176f, 40f), 11,
                () => { sandboxCtrlModalRoot.SetActive(false); GameManager.Instance?.SimulatorForceEnemyCombatNow(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnEnemySkillsNow", "ENEMY USE SKILLS", new Color(0.54f, 0.24f, 0.64f, 1f), Color.white,
                new Vector2(285f, -82f), new Vector2(176f, 40f), 11,
                () => { GameManager.Instance?.SimulatorTriggerEnemyActives(); RefreshSandboxControlStats(); });

            // Row 5: Turn Reset + Close (y = -172)
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnResetTurn1", "RESET ROUND -> 1", new Color(0.24f, 0.34f, 0.50f, 1f), Color.white,
                new Vector2(-140f, -172f), new Vector2(210f, 42f), 12,
                () => { GameManager.Instance?.SimulatorResetTurnCounter(); RefreshSandboxControlStats(); });
            GameBootstrapper.CreateBeveledButton(
                card.transform, "BtnSandboxCtrlClose", "CLOSE", new Color(0.36f, 0.16f, 0.18f, 1f), Color.white,
                new Vector2(140f, -172f), new Vector2(180f, 42f), 12,
                () => sandboxCtrlModalRoot.SetActive(false));

            sandboxCtrlModalRoot.SetActive(false);
        }

        private void OpenSandboxControlModal()
        {
            if (sandboxCtrlModalRoot == null) return;
            RefreshSandboxControlStats();
            sandboxCtrlModalRoot.SetActive(true);
            sandboxCtrlModalRoot.transform.SetAsLastSibling();
        }

        private void RefreshSandboxControlStats()
        {
            if (sandboxSideAllyImg != null)
                sandboxSideAllyImg.color = sandboxCtrlTargetAlly ? new Color(0.14f, 0.62f, 0.32f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);
            if (sandboxSideEnemyImg != null)
                sandboxSideEnemyImg.color = !sandboxCtrlTargetAlly ? new Color(0.72f, 0.18f, 0.20f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);

            var gm = GameManager.Instance;
            if (sandboxLiveStatsText != null && gm != null && gm.humanPlayer != null && gm.aiPlayer != null)
            {
                int rnd = Mathf.Max(1, (gm.currentTurn + 1) / 2);
                sandboxLiveStatsText.text =
                    $"ALLY: {gm.humanPlayer.currentHp} HP | {gm.humanPlayer.currentMana}M | {gm.humanPlayer.shield}Sh | Hand:{gm.humanPlayer.hand.Count}" +
                    $"   •   ENEMY: {gm.aiPlayer.currentHp} HP | {gm.aiPlayer.currentMana}M | {gm.aiPlayer.shield}Sh | Hand:{gm.aiPlayer.hand.Count}" +
                    $"   •   Round {rnd}";
            }
        }

        private void OpenDebuffModal()
        {
            if (debuffModalRoot == null) return;
            RefreshDebuffTargetButtons();
            debuffModalRoot.SetActive(true);
            debuffModalRoot.transform.SetAsLastSibling();
        }

        private void RefreshDebuffTargetButtons()
        {
            if (debuffSideAllyImg != null)
                debuffSideAllyImg.color = debuffTargetPlayerSide ? new Color(0.14f, 0.56f, 0.30f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);
            if (debuffSideEnemyImg != null)
                debuffSideEnemyImg.color = !debuffTargetPlayerSide ? new Color(0.68f, 0.18f, 0.20f, 1f) : new Color(0.14f, 0.20f, 0.28f, 0.95f);

            for (int i = 0; i < debuffSlotBtnImages.Length; i++)
            {
                if (debuffSlotBtnImages[i] == null) continue;
                bool active = (i - 1) == debuffTargetSlot;
                debuffSlotBtnImages[i].color = active
                    ? new Color(0.72f, 0.24f, 0.48f, 1f)
                    : new Color(0.14f, 0.20f, 0.30f, 0.95f);
            }
        }

        private Button CreateSmallCornerButton(
            Transform parent, string name, string label, Color bg, Color fg,
            Vector2 pos, Vector2 size, int fontSize, UnityEngine.Events.UnityAction onClick)
        {
            var go = GameBootstrapper.CreatePanel(parent, name, bg,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var outl = go.AddComponent<Outline>();
            outl.effectColor = new Color(0f, 0f, 0f, 0.85f);
            var btn = go.AddComponent<Button>();
            btn.onClick.AddListener(onClick);
            var txt = GameBootstrapper.CreateText(go.transform, "Lbl", label, fontSize, fg, TextAnchor.MiddleCenter, Vector2.zero, size);
            txt.fontStyle = FontStyle.Bold;
            txt.raycastTarget = false;
            return btn;
        }

        private InputField CreateInputField(Transform parent, string name, string placeholder, Vector2 pos, Vector2 size, int fontSize, bool multiLine)
        {
            var go = GameBootstrapper.CreatePanel(parent, name, new Color(0.03f, 0.04f, 0.08f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var outl = go.AddComponent<Outline>();
            outl.effectColor = new Color(0.32f, 0.48f, 0.72f, 0.9f);

            var phObj = new GameObject("Placeholder");
            phObj.transform.SetParent(go.transform, false);
            var phRect = phObj.AddComponent<RectTransform>();
            phRect.anchorMin = Vector2.zero;
            phRect.anchorMax = Vector2.one;
            phRect.offsetMin = new Vector2(8f, 6f);
            phRect.offsetMax = new Vector2(-8f, -6f);
            var phTxt = phObj.AddComponent<Text>();
            phTxt.font = dynamicUiFont != null ? dynamicUiFont : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            phTxt.fontSize = fontSize;
            phTxt.fontStyle = FontStyle.Italic;
            phTxt.color = new Color(0.55f, 0.62f, 0.72f, 0.75f);
            phTxt.alignment = multiLine ? TextAnchor.UpperLeft : TextAnchor.MiddleLeft;
            phTxt.text = placeholder;

            var txtObj = new GameObject("Text");
            txtObj.transform.SetParent(go.transform, false);
            var txtRect = txtObj.AddComponent<RectTransform>();
            txtRect.anchorMin = Vector2.zero;
            txtRect.anchorMax = Vector2.one;
            txtRect.offsetMin = new Vector2(8f, 6f);
            txtRect.offsetMax = new Vector2(-8f, -6f);
            var mainTxt = txtObj.AddComponent<Text>();
            mainTxt.font = dynamicUiFont != null ? dynamicUiFont : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            mainTxt.fontSize = fontSize;
            mainTxt.color = Color.white;
            mainTxt.supportRichText = false;
            mainTxt.alignment = multiLine ? TextAnchor.UpperLeft : TextAnchor.MiddleLeft;
            mainTxt.horizontalOverflow = multiLine ? HorizontalWrapMode.Wrap : HorizontalWrapMode.Overflow;
            mainTxt.verticalOverflow = multiLine ? VerticalWrapMode.Truncate : VerticalWrapMode.Truncate;

            var input = go.AddComponent<InputField>();
            input.textComponent = mainTxt;
            input.placeholder = phTxt;
            input.lineType = multiLine ? InputField.LineType.MultiLineNewline : InputField.LineType.SingleLine;
            return input;
        }
    }

    /// <summary>
    /// Allows dragging the floating Simulator Top Dock anywhere on screen so it never blocks battlefield VFX.
    /// </summary>
    public class SimulatorDockDragger : MonoBehaviour, IPointerDownHandler, IDragHandler
    {
        public RectTransform targetRect;
        private Canvas parentCanvas;

        public void OnPointerDown(PointerEventData eventData)
        {
            if (parentCanvas == null) parentCanvas = GetComponentInParent<Canvas>();
            if (targetRect != null) targetRect.SetAsLastSibling();
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (targetRect == null) return;
            if (parentCanvas == null) parentCanvas = GetComponentInParent<Canvas>();
            float scale = (parentCanvas != null && parentCanvas.scaleFactor > 0.01f) ? parentCanvas.scaleFactor : 1f;
            Vector2 pos = targetRect.anchoredPosition + (eventData.delta / scale);
            // Keep safely inside the canvas bounds so the grab handle is always reachable
            pos.x = Mathf.Clamp(pos.x, -860f, 860f);
            pos.y = Mathf.Clamp(pos.y, -920f, 10f);
            targetRect.anchoredPosition = pos;
        }
    }
}
