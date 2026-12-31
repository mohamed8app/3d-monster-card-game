using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Networking;
using UnityEngine.UI;
using UnityEngine.Video;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    public class BattleUIManager : MonoBehaviour
    {
        public static BattleUIManager Instance { get; private set; }

        [Header("Leader HP & Resources")]
        public Text playerHpText;
        public Slider playerHpSlider;
        public Image playerAvatarImage;
        public Text enemyHpText;
        public Slider enemyHpSlider;
        public Image enemyAvatarImage;

        [Header("Leader Title Badges")]
        public Text playerTitleText;
        public Text enemyTitleText;

        public Text playerPowerText;
        public Text playerAetherText;
        public Text enemyPowerText;
        public Text enemyAetherText;
        public Text turnInfoText;

        [Header("Opponent Hand Display (Face-Down Cards)")]
        public Transform enemyHandContainer;
        public Text enemyHandCountText;

        [Header("Controls")]
        public Button attackButton;
        public Button endTurnButton;
        public AstralHourglassControl hourglassControl;
        public Button sacrificeButton;
        public Button aetherDrawButton;
        public Text aetherDrawButtonText;
        public DeckVaultVFXController deckVaultController;
        public DeckVaultVFXController enemyDeckVaultController;
        public CommanderHUDVFXController playerHudVfx;
        public CommanderHUDVFXController enemyHudVfx;
        public MonsterCardGame.UI.VFX.CardStatusParticleVFX sacrificeAltarFireVfx;
        public MonsterCardGame.UI.VFX.CardStatusParticleVFX enemySacrificeAltarFireVfx;
        public Button playCardButton;
        public Button quitButton;

        // V4.2 Live Timed-Status HUD Strips (Mana Lock, No Draw/Sac, Hand Tax, Muted Altars, Locked Lanes, Echo/Spell Buffs)
        private struct PlayerStatusPill
        {
            public GameObject root;
            public Image bg;
            public Outline outline;
            public Text label;
        }
        [NonSerialized] private GameObject playerStatusStripRoot;
        [NonSerialized] private GameObject enemyStatusStripRoot;
        [NonSerialized] private readonly PlayerStatusPill[] playerStatusPills = new PlayerStatusPill[6];
        [NonSerialized] private readonly PlayerStatusPill[] enemyStatusPills = new PlayerStatusPill[6];

        [Header("Containers")]
        public GameObject battleScreenRoot;
        public RectTransform battleTransientVfxLayer;
        public Transform playerHandContainer;
        public SlotView[] playerSlotViews = new SlotView[6];
        public SlotView[] enemySlotViews = new SlotView[6];

        public bool IsBattleScreenVisible =>
            battleScreenRoot != null && battleScreenRoot.activeInHierarchy &&
            (CardGalleryUIManager.Instance == null || !CardGalleryUIManager.Instance.IsAnyOverlayActive);

        public Transform GetBattleTransientLayer()
        {
            if (battleTransientVfxLayer != null) return battleTransientVfxLayer;
            if (cardFlightLayer != null) return cardFlightLayer;
            if (battleScreenRoot != null) return battleScreenRoot.transform;
            return transform;
        }

        [Header("Shared Environment Slot")]
        public GameObject envAltarPanel;
        public Button envSlotButton;
        public Image envCardArtImage;
        public Image envCardFrameImage;
        public EnvironmentSlotVFXController envSlotVfxController;
        public Text envCardTitleText;
        public Text envCardCostText;
        public Text envIconText;
        public Text envNameText;
        public Text envOwnerText;
        public Text envLevelText;
        public Text envDurationText;
        public Text envBuffText;
        public Text envDebuffText;
        public Image envAtmosphereOverlay;
        public Button testCycleEnvButton;
        public Button testCycleLevelButton;
        public Button testCyclePlayerSpiritButton;
        public Button testCycleEnemySpiritButton;

        [Header("Commander Spirit Circular Altars")]
        public Button playerLeaderSlotButton;
        public Image playerLeaderCardArt;
        public GameObject playerLeaderEmptyGroup;
        public Text playerLeaderCostText;
        public Text playerLeaderNameText;
        public Text playerLeaderTribeText;
        public Text playerLeaderDescText;
        public CommanderSpiritSlotController playerSpiritController;

        public Button enemyLeaderSlotButton;
        public Image enemyLeaderCardArt;
        public GameObject enemyLeaderEmptyGroup;
        public Text enemyLeaderCostText;
        public Text enemyLeaderNameText;
        public Text enemyLeaderDescText;
        public CommanderSpiritSlotController enemySpiritController;

        [Header("Dedicated Side Covenant Slots")]
        public Button playerCovenantSlotButton;
        public Image playerCovenantCardArt;
        public CovenantSlotVFXController playerCovenantVfx;
        public Button enemyCovenantSlotButton;
        public Image enemyCovenantCardArt;
        public CovenantSlotVFXController enemyCovenantVfx;
        public GameObject combatLogPanelObj;

        private static readonly string[] AllTestElements = {
            "Fire", "Water", "Ice", "Earth", "Electric", "Air",
            "Nature", "Light", "Dark", "Sand"
        };
        private int currentTestEnvIndex = -1;

        private static readonly (string tribe, string auraDesc)[] SpiritTribePresets = {
            ("Undead", "Spectral Veil: Allied Undead ONLY gain evasion & non-Undead enemies suffer dread."),
            ("Demons", "Abyssal Pact: Allied Demons ONLY surge with blazing fury & life leech."),
            ("Celestials", "Solar Sanctuary: Allied Celestials ONLY gain armor, healing & shield blessing."),
            ("Mages", "Astral Resonance: Allied Mages ONLY amplify attack, evasion & skill cost discount."),
            ("Warriors", "Vanguard Valor: Allied Warriors ONLY gain attack, armor & counter-bash."),
            ("Beasts", "Primal Hunt: Allied Beasts ONLY gain savage crits, ferocity & kill feast."),
            ("Hybrids", "Primal Instinct: Allied Hybrids ONLY gain agility, healing & snare enemy factions."),
            ("Abyssals", "Void Bastion: Allied Abyssals ONLY fortify armor & rift recoil thorns."),
            ("Giants", "Colossus Might: Allied Giants ONLY crush enemies & chill rival clans."),
            ("Insects", "Swarm Chitin: Allied Insects ONLY overwhelm rival clans with deadly poison.")
        };
        private int currentTestSpiritIndex = -1;

        [Header("Combat Log")]
        public Text combatLogText;
        public ScrollRect combatLogScrollRect;
        public RectTransform combatLogContent;
        public Scrollbar combatLogScrollbar;
        private readonly List<string> logEntries = new List<string>();
        private readonly List<GameObject> logEntryObjects = new List<GameObject>();
        private const int MaxCombatLogEntries = 120;

        public List<string> GetRecentCombatLogs(int maxCount = 12)
        {
            var result = new List<string>();
            if (logEntries == null || logEntries.Count == 0 || maxCount <= 0) return result;
            int start = Mathf.Max(0, logEntries.Count - maxCount);
            for (int i = start; i < logEntries.Count; i++)
            {
                result.Add(logEntries[i]);
            }
            return result;
        }

        [Header("Card Flight Motion & Anchors")]
        public RectTransform cardFlightLayer;
        public RectTransform centerBoardRect;
        public RectTransform playerDeckAnchor;
        public RectTransform enemyDeckAnchor;
        public RectTransform playerPowerAnchor;
        public RectTransform enemyPowerAnchor;
        public RectTransform playerGraveyardAnchor;
        public RectTransform enemyGraveyardAnchor;
        public Image sacrificeDropGlow;
        public Outline sacrificeDropOutline;
        public Text sacrificeStatusText;
        public Text playerDeckCountText;

        private readonly List<CardData> pendingPlayerDrawnCards = new List<CardData>();
        private readonly HashSet<CardData> inFlightPlayerDrawCards = new HashSet<CardData>();
        private readonly HashSet<CardData> knownHumanHandCards = new HashSet<CardData>();
        private bool hasSyncedHumanHandOnce = false;
        private int lastKnownEnemyHandCount = -1;
        private int pendingEnemyDrawnCount = 0;
        private int inFlightEnemyDrawCount = 0;
        private int pendingEnemyBurnCursor = 0;
        private readonly List<GameObject> activeFlightVisuals = new List<GameObject>();
        public int HandRenderGeneration { get; private set; } = 0;
        private DraggableCard activeDraggingCard = null;

        public void SetDraggingCard(DraggableCard card)
        {
            activeDraggingCard = card;
            HighlightSacrificeDropZone(card != null);
        }

        /// <summary>
        /// Reorders a card inside the human player's live hand list (synced with Drag-to-Reorder).
        /// Visual hand is Right-Aligned Conveyor Belt: Leftmost = newest (hand[Count-1]), Rightmost = oldest (hand[0], burn slot!).
        /// </summary>
        public void ReorderPlayerHandCard(CardData card, int newVisualIndex)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null || gm.humanPlayer.hand == null || card == null) return;
            int curIdx = gm.humanPlayer.hand.IndexOf(card);
            if (curIdx < 0) return;

            int total = gm.humanPlayer.hand.Count;
            int clampedVisual = Mathf.Clamp(newVisualIndex, 0, total - 1);
            int targetHandIdx = (total - 1) - clampedVisual;
            if (curIdx != targetHandIdx)
            {
                gm.humanPlayer.hand.RemoveAt(curIdx);
                gm.humanPlayer.hand.Insert(Mathf.Clamp(targetHandIdx, 0, gm.humanPlayer.hand.Count), card);
            }
            RefreshHandBurnRiskVisuals();
        }

        /// <summary>
        /// Highlights ONLY the far-right card (oldest card = hand[0], right beside the Sacrifice Altar)
        /// with a pulsing ember rim glow when hand is full (7/7), showing which card will burn on overflow draw.
        /// </summary>
        public void RefreshHandBurnRiskVisuals()
        {
            if (playerHandContainer == null) return;
            var gm = GameManager.Instance;
            bool isFull = gm != null && gm.humanPlayer != null && gm.humanPlayer.hand != null
                && gm.humanPlayer.hand.Count >= (gm.humanPlayer.maxHandSize > 0 ? gm.humanPlayer.maxHandSize : PlayerState.DefaultMaxHandSize);

            int lastIdx = playerHandContainer.childCount - 1;
            for (int i = 0; i < playerHandContainer.childCount; i++)
            {
                var drag = playerHandContainer.GetChild(i)?.GetComponent<DraggableCard>();
                if (drag != null)
                {
                    drag.SetBurnRiskWarning(isFull && i == lastIdx);
                }
            }
        }

        public void HighlightSacrificeDropZone(bool isDraggingCard, bool isPointerOver = false)
        {
            var gm = GameManager.Instance;
            bool canSac = gm != null && gm.isPlayerTurn && gm.currentPhase == GamePhase.ActionPhase
                       && gm.humanPlayer != null && !gm.humanPlayer.hasSacrificedThisTurn && gm.humanPlayer.denyDrawSacTurns <= 0;

            if (sacrificeDropGlow != null)
            {
                if (MarbleUITheme.IsAvailable)
                {
                    if (isDraggingCard && canSac)
                    {
                        sacrificeDropGlow.color = isPointerOver
                            ? new Color(1.0f, 0.78f, 0.62f, 1.0f)
                            : new Color(1.0f, 0.92f, 0.84f, 1.0f);
                    }
                    else
                    {
                        sacrificeDropGlow.color = Color.white;
                    }
                }
                else if (isDraggingCard && canSac)
                {
                    sacrificeDropGlow.color = isPointerOver
                        ? new Color(1.0f, 0.44f, 0.12f, 0.36f)
                        : new Color(0.95f, 0.48f, 0.16f, 0.18f);
                }
                else
                {
                    sacrificeDropGlow.color = new Color(1f, 0.44f, 0.12f, 0f);
                }
            }
            if (sacrificeDropOutline != null)
            {
                sacrificeDropOutline.effectColor = (isDraggingCard && canSac)
                    ? (isPointerOver ? new Color(1.0f, 0.56f, 0.18f, 0.98f) : new Color(0.92f, 0.62f, 0.24f, 0.78f))
                    : new Color(0.55f, 0.40f, 0.22f, 0f);
            }
        }

        [Header("In-Battle Quick Settings Modal")]
        public GameObject battleSettingsPanel;
        public GameObject battleSettingsModalObj => battleSettingsPanel;
        public Transform battleSettingsModalBox;
        public Slider settingsSfxSlider;
        public Text settingsSfxPercentText;
        public Text settingsSfxMuteText;
        public Slider settingsAmbSlider;
        public Text settingsAmbPercentText;
        public Text settingsAmbMuteText;
        public Text settingsFullscreenText;

        [Header("Game Over Modal")]
        public GameObject gameOverPanel;
        public RawImage gameOverHeroArtImage;
        public Outline gameOverHeroFrameOutline;
        public Outline gameOverTitleRibbonOutline;
        public Image gameOverDividerImage;
        public Image gameOverDividerJewel;
        public Text gameOverTitleText;
        public Text gameOverSubtitleText;
        public Text gameOverStatsText;
        public Text gameOverNextInfoText;
        public Text[] gameOverStatValueTexts;
        public Outline[] gameOverStatTileOutlines;
        public Outline gameOverModalOutline;
        public Button restartGameButton;
        private float nextAllowedSkillActivationTime = 0f;
        private const float PlayerSkillActivationCooldownSeconds = 1.0f;
        public Button gameOverQuitButton;
        private Texture2D cachedVictoryArtTex;
        private Texture2D cachedDefeatArtTex;
        private Coroutine modalPopInRoutine;

        [Header("Monster & Card Details Inspector")]
        public GameObject cardDetailsPanel;
        public GameObject mobileInspectOverlay;
        private float _mobileInspectOpenedAt = -1f;

        public void OpenMobileInspectPopup()
        {
            if (mobileInspectOverlay != null)
            {
                _mobileInspectOpenedAt = Time.unscaledTime;
                mobileInspectOverlay.SetActive(true);
                mobileInspectOverlay.transform.SetAsLastSibling();
            }
        }

        public void CloseMobileInspectPopup()
        {
            if (mobileInspectOverlay != null)
            {
                mobileInspectOverlay.SetActive(false);
            }
        }
        public Text detailCostText;
        public Text detailAtkText;
        public Text detailDefText;
        public Text detailNameText;
        public Text detailMetaText;
        public Text detailStatsText;
        public Text detailDescText;
        public Text detailStatusText;

        private CardData selectedCardForAction = null;
        public CardData SelectedHandCard => selectedCardForAction;
        public bool IsDraggingHandCard => activeDraggingCard != null;
        [NonSerialized] private bool isPeekingPartnerHand = false;
        [NonSerialized] private bool suppressNextHandDrawFlight = false;

        public void SetPeekingPartnerHand(bool peeking)
        {
            if (isPeekingPartnerHand == peeking) return;
            isPeekingPartnerHand = peeking;
            if (!peeking) suppressNextHandDrawFlight = true;
            RefreshPlayerHand();
        }
        private int selectedBoardSlotIndex = -1;
        [NonSerialized] private int pendingAbilitySourceSlot = -1;
        [NonSerialized] private int pendingAbilitySkillIndex = 0;
        [NonSerialized] private CombatSystem.AbilityTargetMode pendingAbilityTargetMode = CombatSystem.AbilityTargetMode.None;
        [NonSerialized] private int pendingAbilityPrimarySlot = -1;
        [NonSerialized] private bool pendingAbilityPrimarySelected = false;
        public bool IsSelectingAbilityTarget => pendingAbilitySourceSlot >= 0 && pendingAbilityTargetMode != CombatSystem.AbilityTargetMode.None;

        [NonSerialized] private CardData pendingSpellCard = null;
        [NonSerialized] private SpellTargetMode pendingSpellTargetMode = SpellTargetMode.Global;
        [NonSerialized] private int pendingSpellPrimarySlot = -1;
        [NonSerialized] private bool pendingSpellPrimarySelected = false;
        [NonSerialized] private Vector3 pendingSpellStartPos = Vector3.zero;
        public bool IsSelectingSpellTarget => pendingSpellCard != null;
        public bool IsSelectingAnyTarget => IsSelectingAbilityTarget || IsSelectingSpellTarget;

        public void CancelPendingAbilityTargeting(bool silent = true)
        {
            bool wasTargeting = IsSelectingAbilityTarget;
            pendingAbilitySourceSlot = -1;
            pendingAbilitySkillIndex = 0;
            pendingAbilityTargetMode = CombatSystem.AbilityTargetMode.None;
            pendingAbilityPrimarySlot = -1;
            pendingAbilityPrimarySelected = false;
            RefreshAbilityTargetHighlights();
            if (wasTargeting && !silent)
            {
                LogCombatMessage("❎ Ability target selection cancelled.");
            }
        }

        public void CancelPendingSpellTargeting(bool silent = true)
        {
            bool wasTargeting = IsSelectingSpellTarget;
            pendingSpellCard = null;
            pendingSpellTargetMode = SpellTargetMode.Global;
            pendingSpellPrimarySlot = -1;
            pendingSpellPrimarySelected = false;
            pendingSpellStartPos = Vector3.zero;
            RefreshAbilityTargetHighlights();
            if (wasTargeting && !silent)
            {
                LogCombatMessage("❎ Spell target selection cancelled.");
            }
        }

        public void RefreshAbilityTargetHighlights()
        {
            var gm = GameManager.Instance;

            if (enemySlotViews != null)
            {
                for (int i = 0; i < enemySlotViews.Length; i++)
                {
                    if (enemySlotViews[i] != null)
                    {
                        enemySlotViews[i].SetEmptySlotTargetHighlight(false);
                        enemySlotViews[i].SetAbilityTargetHighlight(false, true);
                    }
                }
            }
            if (playerSlotViews != null)
            {
                for (int i = 0; i < playerSlotViews.Length; i++)
                {
                    if (playerSlotViews[i] != null)
                    {
                        playerSlotViews[i].SetEmptySlotTargetHighlight(false);
                        playerSlotViews[i].SetAbilityTargetHighlight(false, false);
                    }
                }
            }

            if (gm == null) return;

            if (IsSelectingAbilityTarget)
            {
                string actText = "";
                var srcSlot = (pendingAbilitySourceSlot >= 0 && gm.humanPlayer != null && gm.humanPlayer.slots != null && pendingAbilitySourceSlot < gm.humanPlayer.slots.Length)
                    ? gm.humanPlayer.slots[pendingAbilitySourceSlot] : null;
                var srcMonster = (srcSlot != null && srcSlot.IsOccupied) ? srcSlot.currentMonster : null;
                if (srcMonster != null && pendingAbilitySkillIndex >= 0 && pendingAbilitySkillIndex < srcMonster.actives.Count)
                {
                    actText = srcMonster.actives[pendingAbilitySkillIndex];
                }

                if ((pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.SingleEnemy ||
                     pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoEnemies) && CombatSystem.Instance != null)
                {
                    bool canHitStealth = CombatSystem.Instance.SkillTargetsCanHitStealth(actText);

                    if (enemySlotViews != null && gm.aiPlayer != null && gm.aiPlayer.slots != null)
                    {
                        for (int i = 0; i < enemySlotViews.Length && i < gm.aiPlayer.slots.Length; i++)
                        {
                            var es = gm.aiPlayer.slots[i];
                            bool alreadyPicked = pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoEnemies
                                && pendingAbilityPrimarySelected && i == pendingAbilityPrimarySlot;
                            bool valid = !alreadyPicked && es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                         (canHitStealth || es.currentMonster.HasPassiveSubstr("Night Stealth") == null);
                            if (enemySlotViews[i] != null) enemySlotViews[i].SetAbilityTargetHighlight(valid, true);
                        }
                    }
                }
                else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.SingleAlly ||
                         pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoAllies ||
                         (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot && !pendingAbilityPrimarySelected))
                {
                    var v2op = V2CardMechanicsEngine.GetV2ActiveOp(srcMonster, pendingAbilitySkillIndex);
                    bool isSac = CombatSystem.Instance != null && CombatSystem.Instance.IsSacrificeAllySkill(srcMonster, pendingAbilitySkillIndex, actText);
                    string customLabel = isSac
                        ? "💀 SACRIFICE"
                        : (v2op != null && v2op.kind == "reposition_ally" ? "📍 MOVE ALLY"
                        : (v2op != null && v2op.kind == "ally_atk_to_def" ? "🛡️ CONVERT" : null));

                    if (playerSlotViews != null && gm.humanPlayer != null && gm.humanPlayer.slots != null)
                    {
                        for (int i = 0; i < playerSlotViews.Length && i < gm.humanPlayer.slots.Length; i++)
                        {
                            var ps = gm.humanPlayer.slots[i];
                            var cand = (ps != null && ps.IsOccupied) ? ps.currentMonster : null;
                            bool alreadyPicked = pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoAllies
                                && pendingAbilityPrimarySelected && i == pendingAbilityPrimarySlot;
                            bool valid = !alreadyPicked && (CombatSystem.Instance != null && srcMonster != null
                                ? CombatSystem.Instance.IsValidAllySkillTarget(srcMonster, pendingAbilitySourceSlot, pendingAbilitySkillIndex, actText, cand, i)
                                : (cand != null && cand.IsAlive));
                            if (playerSlotViews[i] != null) playerSlotViews[i].SetAbilityTargetHighlight(valid, false, customLabel);
                        }
                    }
                }
                else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.EmptySlot ||
                         (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot && pendingAbilityPrimarySelected))
                {
                    if (playerSlotViews != null && gm.humanPlayer != null && gm.humanPlayer.slots != null)
                    {
                        for (int i = 0; i < playerSlotViews.Length && i < gm.humanPlayer.slots.Length; i++)
                        {
                            var ps = gm.humanPlayer.slots[i];
                            bool isEmpty = ps != null && !ps.IsOccupied;
                            if (playerSlotViews[i] != null)
                            {
                                playerSlotViews[i].SetEmptySlotTargetHighlight(isEmpty, "📍 MOVE HERE");
                            }
                        }
                    }
                }
                return;
            }

            if (IsSelectingSpellTarget)
            {
                if (pendingSpellTargetMode == SpellTargetMode.Enemy ||
                    pendingSpellTargetMode == SpellTargetMode.TwoEnemies ||
                    pendingSpellTargetMode == SpellTargetMode.Any)
                {
                    if (enemySlotViews != null && gm.aiPlayer != null && gm.aiPlayer.slots != null)
                    {
                        for (int i = 0; i < enemySlotViews.Length && i < gm.aiPlayer.slots.Length; i++)
                        {
                            var es = gm.aiPlayer.slots[i];
                            bool alreadyPicked = pendingSpellTargetMode == SpellTargetMode.TwoEnemies
                                && pendingSpellPrimarySelected && i == pendingSpellPrimarySlot;
                            bool valid = !alreadyPicked && es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                         es.currentMonster.HasPassiveSubstr("Night Stealth") == null;
                            if (enemySlotViews[i] != null) enemySlotViews[i].SetAbilityTargetHighlight(valid, true);
                        }
                    }
                }

                if (pendingSpellTargetMode == SpellTargetMode.Ally ||
                    pendingSpellTargetMode == SpellTargetMode.TwoAllies ||
                    pendingSpellTargetMode == SpellTargetMode.Any ||
                    (pendingSpellTargetMode == SpellTargetMode.AllyToEmptySlot && !pendingSpellPrimarySelected))
                {
                    if (playerSlotViews != null && gm.humanPlayer != null && gm.humanPlayer.slots != null)
                    {
                        for (int i = 0; i < playerSlotViews.Length && i < gm.humanPlayer.slots.Length; i++)
                        {
                            var ps = gm.humanPlayer.slots[i];
                            bool alreadyPicked = pendingSpellTargetMode == SpellTargetMode.TwoAllies
                                && pendingSpellPrimarySelected && i == pendingSpellPrimarySlot;
                            bool valid = !alreadyPicked && ps != null && ps.IsOccupied && ps.currentMonster != null && ps.currentMonster.IsAlive;
                            if (playerSlotViews[i] != null) playerSlotViews[i].SetAbilityTargetHighlight(valid, false);
                        }
                    }
                }
                else if (pendingSpellTargetMode == SpellTargetMode.EmptySlot ||
                         (pendingSpellTargetMode == SpellTargetMode.AllyToEmptySlot && pendingSpellPrimarySelected))
                {
                    string lbl = pendingSpellTargetMode == SpellTargetMode.EmptySlot ? "📍 REVIVE HERE" : "📍 MOVE HERE";
                    if (playerSlotViews != null && gm.humanPlayer != null && gm.humanPlayer.slots != null)
                    {
                        for (int i = 0; i < playerSlotViews.Length && i < gm.humanPlayer.slots.Length; i++)
                        {
                            var ps = gm.humanPlayer.slots[i];
                            bool isEmpty = ps != null && !ps.IsOccupied;
                            if (playerSlotViews[i] != null)
                            {
                                playerSlotViews[i].SetEmptySlotTargetHighlight(isEmpty, lbl);
                                if (pendingSpellTargetMode == SpellTargetMode.AllyToEmptySlot && i == pendingSpellPrimarySlot)
                                    playerSlotViews[i].SetBoardSelected(true);
                            }
                        }
                    }
                }
            }
        }

        public static string SanitizeAbilityText(string text)
        {
            if (string.IsNullOrEmpty(text)) return "";
            string clean = text.Trim();
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(P[_-]?Score:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(A[_-]?Score:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(Score:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(Eval:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(Win\s*Rate:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*\(Rating:[^)]*\)", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"\s*Rating\s*\d+.*", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"^\[[^\]]*\s+Spell\]\s*", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"[\u0600-\u06FF]+", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"[ \t]{2,}", " ").Trim();
            return clean;
        }

        public static string FormatSpellTargetBadge(CardData data)
        {
            if (data == null) return "Instant Effect";
            string d = data.description ?? "";
            if (d.StartsWith("["))
            {
                int closeIdx = d.IndexOf(']');
                if (closeIdx > 1 && closeIdx < 48)
                {
                    string rawTag = d.Substring(1, closeIdx - 1).Trim();
                    return rawTag;
                }
            }
            SpellDatabase.NormalizeSpellMetadata(data);
            return data.spellTargetMode switch
            {
                SpellTargetMode.Enemy => "Single Enemy",
                SpellTargetMode.Ally => "Single Ally",
                SpellTargetMode.Any => "Single Monster (Any)",
                SpellTargetMode.EmptySlot => "Empty Allied Slot",
                SpellTargetMode.AllyToEmptySlot => "Allied Monster -> Empty Slot",
                _ => "Global / All Targets"
            };
        }

        public static string FormatCovenantRichText(string rawDesc)
        {
            string clean = SanitizeAbilityText(rawDesc ?? "");
            clean = System.Text.RegularExpressions.Regex.Replace(clean, @"^\[[^\]]*Altar Covenant[^\]]*\]\s*", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);

            string restrictionText = "";
            string covenantText = "";

            int covSplitIdx = clean.IndexOf("\nCovenant:", StringComparison.OrdinalIgnoreCase);
            if (covSplitIdx < 0) covSplitIdx = clean.IndexOf("Covenant:", StringComparison.OrdinalIgnoreCase);
            if (covSplitIdx < 0) covSplitIdx = clean.IndexOf("Altar Reward:", StringComparison.OrdinalIgnoreCase);

            if (covSplitIdx >= 0)
            {
                restrictionText = clean.Substring(0, covSplitIdx).Trim();
                int colonIdx = clean.IndexOf(':', covSplitIdx);
                covenantText = (colonIdx >= 0 ? clean.Substring(colonIdx + 1) : clean.Substring(covSplitIdx)).Trim();
            }
            else
            {
                restrictionText = clean;
            }

            restrictionText = System.Text.RegularExpressions.Regex.Replace(restrictionText, @"^(Self-)?Restriction:\s*", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase).Trim().TrimEnd('.');
            covenantText = covenantText.Trim().TrimEnd('.');

            var sb = new System.Text.StringBuilder();
            sb.Append("<color=#FF5C5C><b>⛔ RESTRICTION (Your Penalty):</b></color>\n");
            if (string.IsNullOrEmpty(restrictionText))
            {
                sb.Append("<color=#FFB0B0>• Altar binding oath remains active.</color>");
            }
            else
            {
                foreach (var clause in restrictionText.Split(new[] { "; " }, StringSplitOptions.RemoveEmptyEntries))
                {
                    string item = clause.Trim().TrimEnd('.');
                    if (!string.IsNullOrEmpty(item))
                        sb.Append($"<color=#FFB0B0>• {item}</color>\n");
                }
            }

            if (!string.IsNullOrEmpty(covenantText))
            {
                if (!sb.ToString().EndsWith("\n")) sb.Append("\n");
                sb.Append("\n<color=#3EE48B><b>✅ COVENANT (Your Blessing):</b></color>\n");
                foreach (var clause in covenantText.Split(new[] { "; " }, StringSplitOptions.RemoveEmptyEntries))
                {
                    string item = clause.Trim().TrimEnd('.');
                    if (!string.IsNullOrEmpty(item))
                        sb.Append($"<color=#B8FAD2>• {item}</color>\n");
                }
            }

            return sb.ToString().TrimEnd();
        }

        public static string GetEvoConditionLabel(string evoCond, bool arabic)
        {
            if (string.IsNullOrEmpty(evoCond))
                return arabic ? "أكمل شرط التطور أثناء بقائه حياً" : "Fulfill evolution condition while alive";

            switch (evoCond)
            {
                case "ally_summons":
                    return arabic ? "استدعِ وحوشاً حليفة أو وحدات مساعدة طالما حي" : "Summon allied monsters or tokens while alive";
                case "self_attacks_survive":
                    return arabic ? "يهاجم هذا الوحش وينجو من القتال" : "This monster attacks and survives combat";
                case "opp_lane_end_turn":
                    return arabic ? "أنهِ دورك حياً أمام وحش عدو في نفس المسار" : "End your turn alive facing an enemy in the opposite lane";
                case "ally_deaths":
                    return arabic ? "يموت وحوش حلفاء طالما هذا الوحش حي" : "Allied monsters die while this unit is alive";
                case "aether_well_actions":
                    return arabic ? "ضحِّ ببطاقة للأثير أو استخدم بئر الأثير" : "Sacrifice a card for Aether or use the Aether Well";
                case "enemy_deaths":
                    return arabic ? "تُدمَّر وحوش العدو طالما هذا الوحش حي" : "Enemy monsters die while this unit is alive";
                case "self_kills":
                    return arabic ? "يقضي هذا الوحش على وحوش عدوة في القتال" : "This monster destroys enemy monsters in combat";
                case "self_dmg_taken":
                    return arabic ? "يتلقى هذا الوحش ضرراً وينجو منه" : "This monster takes damage and survives";
                case "turns_survived":
                    return arabic ? "يبقى هذا الوحش حياً عبر الأدوار" : "Survive full turns on the battlefield";
                case "any_spells_cast":
                    return arabic ? "تُلقى تعويذات سحرية طالما هذا الوحش حي" : "Spells are cast while this monster is alive";
                case "opp_spells_cast":
                    return arabic ? "يُلقي الخصم تعويذات سحرية طالما هذا الوحش حي" : "Opponent casts spells while this monster is alive";
                case "ally_abilities_used":
                    return arabic ? "تُفعَّل مهارات نشطة لحلفائك طالما حي" : "Activate allied monster Active Skills while alive";
                case "opp_abilities_used":
                    return arabic ? "يُفعّل الخصم مهارات وحوشه طالما حي" : "Opponent activates monster Active Skills while alive";
                case "attack_wounded_enemy":
                    return arabic ? "يهاجم وحشاً عدواً جريحاً" : "Attack a wounded enemy monster";
                case "copy_effects_used":
                    return arabic ? "استخدم تأثيرات النسخ أو الاستنساخ أو السرقة" : "Trigger copy, clone, or steal effects while alive";
                case "full_def_eot":
                    return arabic ? "أنهِ دورك بدفاع كامل دون نقصان" : "End your turn at full maximum DEF";
                case "low_hand_3_eot":
                    return arabic ? "أنهِ دورك ومعك 3 بطاقات أو أقل في يدك" : "End your turn with 3 or fewer cards in hand";
                case "lower_hp_eot":
                    return arabic ? "أنهِ دورك وحياة قائدك أقل من حياة قائد الخصم" : "End your turn with lower Commander HP than the opponent";
                case "self_buff_skill_used":
                    return arabic ? "فعّل مهارة التعزيز الخاصة بهذا الوحش" : "Activate this monster's Buff Active Skill";
                case "self_burn_skill_used":
                    return arabic ? "فعّل مهارة الحرق الخاصة بهذا الوحش" : "Activate this monster's Burn Active Skill";
                case "self_corpse_skill_used":
                    return arabic ? "فعّل مهارة المقبرة الخاصة بهذا الوحش" : "Activate this monster's Graveyard Active Skill";
                case "self_heal_skill_used":
                    return arabic ? "فعّل مهارة الشفاء الخاصة بهذا الوحش" : "Activate this monster's Heal Active Skill";
                case "self_hits_commander":
                    return arabic ? "يضرب هذا الوحش قائد الخصم مباشرةً" : "This monster strikes the enemy Commander directly";
                case "self_mana_lock_used":
                    return arabic ? "فعّل مهارة تجميد/سحب المانا الخاصة بهذا الوحش" : "Activate this monster's Mana Lock Active Skill";
                case "self_relocate_used":
                    return arabic ? "فعّل مهارة تبديل/نقل المسار الخاصة بهذا الوحش" : "Activate this monster's Relocate Active Skill";
                case "self_sac_ally_used":
                    return arabic ? "فعّل مهارة التضحية بحليف الخاصة بهذا الوحش" : "Activate this monster's Ally Sacrifice Skill";
                case "spend_10_mana_turn":
                    return arabic ? "أنفق 10 مانا أو أكثر في دور واحد" : "Spend 10+ total Mana in a single turn";
                case "turn_summon_burst":
                    return arabic ? "استدعِ عدة وحوش في دور واحد" : "Summon multiple monsters in a single turn";
                case "unspent_mana_eot":
                    return arabic ? "أنهِ دورك ومعك مانا غير مستخدمة" : "End your turn with unspent Mana remaining";
                case "wide_board_4_eot":
                    return arabic ? "أنهِ دورك ومعك 4 وحوش أو أكثر بالملعب" : "End your turn controlling 4+ allied monsters";
                default:
                    return arabic ? $"أكمل شرط ({evoCond})" : $"Fulfill condition ({evoCond})";
            }
        }

        public static string FormatEvolutionBlockEn(CardData data, MonsterInstance instance = null)
        {
            bool isEvo = (instance != null && instance.isEvolving) || (data != null && data.is_evolving);
            if (!isEvo) return "";

            string condKey = (instance != null && !string.IsNullOrEmpty(instance.evoCond)) ? instance.evoCond : (data != null ? data.evo_cond : "");
            int s2 = (instance != null && instance.evoTargetS2 > 0) ? instance.evoTargetS2 : (data != null ? data.evo_target_s2 : 0);
            int s3 = (instance != null && instance.evoTargetS3 > 0) ? instance.evoTargetS3 : (data != null ? data.evo_target_s3 : 0);
            int stage = (instance != null) ? instance.evoStage : 1;
            int prog = (instance != null) ? instance.evoProgress : 0;
            string condDesc = GetEvoConditionLabel(condKey, false);

            if (stage >= 3)
            {
                return $"<color=#FDE047><b>★ EVOLUTION: STAGE 3 APEX (MAX EVOLVED)</b></color>\n<color=#CBD5E1>• Condition: {condDesc}</color>";
            }

            int target = Mathf.Max(1, stage == 1 ? s2 : s3);
            int shownProg = Mathf.Min(prog, target);
            string progressLine = instance != null
                ? $"<color=#4ADE80><b>Progress: {shownProg} / {target}</b></color>"
                : $"<color=#94A3B8><b>Progress: 0 / {target}</b></color>";
            return $"<color=#FDE047><b>🌟 EVOLUTION (Stage {stage} → Stage {stage + 1}):</b></color> {progressLine}\n" +
                   $"<color=#FEF08A>• Condition:</color> <color=#FFFFFF>{condDesc}</color> <color=#94A3B8>(S2: {s2} | S3: +{s3})</color>";
        }

        public static string FormatEvolutionPrefixAr(CardData data, MonsterInstance instance = null)
        {
            return FormatEvolutionPrefixLocalized(data, instance);
        }

        public static string FormatEvolutionPrefixLocalized(CardData data, MonsterInstance instance = null)
        {
            bool isEvo = (instance != null && instance.isEvolving) || (data != null && data.is_evolving);
            if (!isEvo) return "";

            string condKey = (instance != null && !string.IsNullOrEmpty(instance.evoCond)) ? instance.evoCond : (data != null ? data.evo_cond : "");
            int s2 = (instance != null && instance.evoTargetS2 > 0) ? instance.evoTargetS2 : (data != null ? data.evo_target_s2 : 0);
            int s3 = (instance != null && instance.evoTargetS3 > 0) ? instance.evoTargetS3 : (data != null ? data.evo_target_s3 : 0);
            int stage = (instance != null) ? instance.evoStage : 1;
            int prog = (instance != null) ? instance.evoProgress : 0;
            bool useArCond = LocalizationManager.IsArabic;
            string condDesc = GetEvoConditionLabel(condKey, useArCond);
            string condLabel = LocalizationManager.TRaw("EVO_COND_LABEL", "Condition");

            if (stage >= 3)
            {
                string maxTitle = LocalizationManager.TRaw("EVO_MAX_TITLE", "Evolution: Stage 3 (Max Evolved)");
                return $"{maxTitle}\n{condLabel}: {condDesc}";
            }

            int target = Mathf.Max(1, stage == 1 ? s2 : s3);
            int shownProg = Mathf.Min(prog, target);
            string stageFmt = LocalizationManager.TRaw("EVO_STAGE_FMT", "Evolution (Stage {0} -> {1}): Progress {2} / {3}");
            string stageLine = string.Format(stageFmt, stage, stage + 1, shownProg, target);
            return $"{stageLine}\n{condLabel}: {condDesc} (S2: {s2} | S3: +{s3})";
        }

        private static bool LooksLikeRawEngineToken(string text)
        {
            if (string.IsNullOrWhiteSpace(text)) return false;
            string t = text.Trim();
            return !t.Contains(" ") && t.Contains("_");
        }

        public static string FormatMonsterAbilityRichText(CardData data, MonsterInstance instance = null)
        {
            if (data == null) return "";

            string evoHeader = FormatEvolutionBlockEn(data, instance);
            string rawDesc = SanitizeAbilityText(data.description ?? "");

            // Prefer authoritative data.description so players never see stale passives or raw snake_case engine IDs (e.g., bar_on_kill_leader_dmg).
            if (!string.IsNullOrEmpty(rawDesc))
            {
                string work = rawDesc;
                // Avoid duplicating the Evolution header when FormatEvolutionBlockEn is already shown
                if (!string.IsNullOrEmpty(evoHeader) && work.StartsWith("[Evolving]", StringComparison.OrdinalIgnoreCase))
                {
                    int passIdx = work.IndexOf("Passives:", StringComparison.OrdinalIgnoreCase);
                    if (passIdx < 0) passIdx = work.IndexOf("Passive:", StringComparison.OrdinalIgnoreCase);
                    int actIdx = work.IndexOf("Active:", StringComparison.OrdinalIgnoreCase);
                    int cutIdx = (passIdx >= 0 && actIdx >= 0) ? Mathf.Min(passIdx, actIdx) : Mathf.Max(passIdx, actIdx);
                    if (cutIdx > 0) work = work.Substring(cutIdx).Trim();
                }

                var sbDesc = new System.Text.StringBuilder();
                if (!string.IsNullOrEmpty(evoHeader)) sbDesc.Append(evoHeader);
                string blockSep = work.Length > 240 ? "\n" : "\n\n";

                string[] majorParts = work.Split(new[] { " || " }, StringSplitOptions.RemoveEmptyEntries);
                for (int m = 0; m < majorParts.Length; m++)
                {
                    string seg = majorParts[m].Trim();
                    if (string.IsNullOrEmpty(seg)) continue;

                    if (seg.StartsWith("Active:", StringComparison.OrdinalIgnoreCase) || seg.StartsWith("Actives:", StringComparison.OrdinalIgnoreCase))
                    {
                        int colon = seg.IndexOf(':');
                        string body = seg.Substring(colon + 1).Trim();
                        string[] subActs = body.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries);
                        for (int a = 0; a < subActs.Length; a++)
                        {
                            string aText = subActs[a].Trim();
                            if (string.IsNullOrEmpty(aText)) continue;
                            if (sbDesc.Length > 0) sbDesc.Append(blockSep);
                            if (aText.StartsWith("Hidden Stance A", StringComparison.OrdinalIgnoreCase) || aText.StartsWith("[Hidden Stance A]", StringComparison.OrdinalIgnoreCase))
                            {
                                string rest = aText.Substring(aText.IndexOf('A') + 1).TrimStart(']', ':', ' ');
                                sbDesc.Append($"<color=#C4B5FD><b>🔒 STANCE A:</b></color> <color=#F3E8FF>{rest}</color>");
                            }
                            else if (aText.StartsWith("Hidden Stance B", StringComparison.OrdinalIgnoreCase) || aText.StartsWith("[Hidden Stance B]", StringComparison.OrdinalIgnoreCase))
                            {
                                string rest = aText.Substring(aText.IndexOf('B') + 1).TrimStart(']', ':', ' ');
                                sbDesc.Append($"<color=#FBBF24><b>🔒 STANCE B:</b></color> <color=#FEF3C7>{rest}</color>");
                            }
                            else if (a == 0)
                            {
                                string aLabel = subActs.Length > 1 ? "ACTIVE 1" : "ACTIVE";
                                sbDesc.Append($"<color=#38E1FF><b>⚡ {aLabel}:</b></color> <color=#E2F6FF>{aText}</color>");
                            }
                            else
                            {
                                sbDesc.Append($"<color=#FF6B81><b>⚡ ACTIVE {a + 1}:</b></color> <color=#FFEBEF>{aText}</color>");
                            }
                        }
                    }
                    else
                    {
                        bool hadPassivePrefix = false;
                        if (seg.StartsWith("Passives:", StringComparison.OrdinalIgnoreCase))
                        {
                            seg = seg.Substring("Passives:".Length).Trim();
                            hadPassivePrefix = true;
                        }
                        else if (seg.StartsWith("Passive:", StringComparison.OrdinalIgnoreCase))
                        {
                            seg = seg.Substring("Passive:".Length).Trim();
                            hadPassivePrefix = true;
                        }

                        string[] subParts = seg.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries);
                        int passiveIdx = 0;
                        for (int p = 0; p < subParts.Length; p++)
                        {
                            string pText = subParts[p].Trim();
                            if (string.IsNullOrEmpty(pText)) continue;
                            if (sbDesc.Length > 0) sbDesc.Append(blockSep);

                            if (pText.StartsWith("Hidden Stance A", StringComparison.OrdinalIgnoreCase))
                            {
                                string rest = pText.Substring("Hidden Stance A".Length).TrimStart(':', ' ');
                                sbDesc.Append($"<color=#C4B5FD><b>🔒 STANCE A:</b></color> <color=#F3E8FF>{rest}</color>");
                            }
                            else if (pText.StartsWith("Hidden Stance B", StringComparison.OrdinalIgnoreCase))
                            {
                                string rest = pText.Substring("Hidden Stance B".Length).TrimStart(':', ' ');
                                sbDesc.Append($"<color=#FBBF24><b>🔒 STANCE B:</b></color> <color=#FEF3C7>{rest}</color>");
                            }
                            else if (pText.StartsWith("Active:", StringComparison.OrdinalIgnoreCase))
                            {
                                string rest = pText.Substring("Active:".Length).Trim();
                                sbDesc.Append($"<color=#38E1FF><b>⚡ ACTIVE:</b></color> <color=#E2F6FF>{rest}</color>");
                            }
                            else
                            {
                                passiveIdx++;
                                string pHex = passiveIdx == 1 ? "#FFD866" : "#F59E0B";
                                string pLabel = (hadPassivePrefix && subParts.Length > 1) || passiveIdx > 1 ? $"PASSIVE {passiveIdx}" : "PASSIVE";
                                sbDesc.Append($"<color={pHex}><b>🛡️ {pLabel}:</b></color> <color=#FFFFFF>{pText}</color>");
                            }
                        }
                    }
                }

                // Append any dynamic runtime passives granted during combat (e.g., Taunt, Mist Veil) that are not in base card data
                if (instance != null && instance.passives != null)
                {
                    foreach (var rp in instance.passives)
                    {
                        if (string.IsNullOrWhiteSpace(rp) || LooksLikeRawEngineToken(rp)) continue;
                        bool inBase = data.passives != null && data.passives.Contains(rp);
                        if (!inBase && rawDesc.IndexOf(rp, StringComparison.OrdinalIgnoreCase) < 0)
                        {
                            if (sbDesc.Length > 0) sbDesc.Append("\n\n");
                            sbDesc.Append($"<color=#4ADE80><b>✨ GRANTED EFFECT:</b></color> <color=#FFFFFF>{SanitizeAbilityText(rp)}</color>");
                        }
                    }
                }

                if (sbDesc.Length > 0) return sbDesc.ToString();
            }

            List<string> passives = new List<string>();
            List<string> actives = new List<string>();

            if (instance != null)
            {
                if (instance.passives != null)
                    foreach (var p in instance.passives)
                        if (!LooksLikeRawEngineToken(p)) passives.Add(p);
                if (instance.actives != null) actives.AddRange(instance.actives);
            }
            else
            {
                if (data.passives != null && data.passives.Count > 0)
                {
                    foreach (var p in data.passives)
                        if (!LooksLikeRawEngineToken(p)) passives.Add(p);
                }
                else if (!string.IsNullOrEmpty(data.passives_text) && !data.passives_text.StartsWith("None"))
                {
                    foreach (var p in data.passives_text.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        string clean = p.Trim();
                        if (clean.StartsWith("1. ") || clean.StartsWith("2. ")) clean = clean.Substring(3).Trim();
                        if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None") && !LooksLikeRawEngineToken(clean)) passives.Add(clean);
                    }
                }

                if (data.active_skills != null && data.active_skills.Count > 0)
                {
                    actives.AddRange(data.active_skills);
                }
                else if (!string.IsNullOrEmpty(data.active_skill) && !data.active_skill.StartsWith("None"))
                {
                    foreach (var a in data.active_skill.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        string clean = a.Trim();
                        if (clean.StartsWith("1. ") || clean.StartsWith("2. ")) clean = clean.Substring(3).Trim();
                        if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None")) actives.Add(clean);
                    }
                }
            }

            if (passives.Count == 0 && actives.Count == 0)
            {
                string fallback = string.IsNullOrEmpty(data.description)
                    ? $"Tactical {data.element} monster with high battlefield combat capabilities."
                    : data.description;
                string basic = $"<color=#E0E8F0>📜 <b>Basic Ability:</b> {SanitizeAbilityText(fallback)}</color>";
                return string.IsNullOrEmpty(evoHeader) ? basic : evoHeader + "\n\n" + basic;
            }

            var sb = new System.Text.StringBuilder();
            if (!string.IsNullOrEmpty(evoHeader))
            {
                sb.Append(evoHeader);
            }
            for (int i = 0; i < passives.Count; i++)
            {
                string pText = SanitizeAbilityText(passives[i]);
                if (string.IsNullOrEmpty(pText)) continue;
                if (sb.Length > 0) sb.Append("\n\n");
                string pLabel = passives.Count > 1 ? $"PASSIVE {i + 1}" : "PASSIVE";
                sb.Append($"<color=#FFD866><b>🛡️ {pLabel}:</b></color> <color=#FFFFFF>{pText}</color>");
            }

            bool isHiddenStanceCard = !string.IsNullOrEmpty(data.v2_ops_json) && data.v2_ops_json.Contains("arm_stance_a");
            for (int i = 0; i < actives.Count; i++)
            {
                string aText = SanitizeAbilityText(actives[i]);
                if (string.IsNullOrEmpty(aText)) continue;
                if (sb.Length > 0) sb.Append("\n\n");
                bool isStanceItem = isHiddenStanceCard
                    || aText.StartsWith("[Hidden Stance A]", StringComparison.OrdinalIgnoreCase)
                    || aText.StartsWith("[Hidden Stance B]", StringComparison.OrdinalIgnoreCase);
                if (isStanceItem)
                {
                    string cleanStance = aText;
                    if (cleanStance.StartsWith("[Hidden Stance A]", StringComparison.OrdinalIgnoreCase))
                        cleanStance = cleanStance.Substring("[Hidden Stance A]".Length).Trim();
                    else if (cleanStance.StartsWith("[Hidden Stance B]", StringComparison.OrdinalIgnoreCase))
                        cleanStance = cleanStance.Substring("[Hidden Stance B]".Length).Trim();
                    if (i == 0)
                        sb.Append($"<color=#C4B5FD><b>🔒 HIDDEN STANCE A:</b></color> <color=#F3E8FF>{cleanStance}</color>");
                    else
                        sb.Append($"<color=#FBBF24><b>🔒 HIDDEN STANCE B:</b></color> <color=#FEF3C7>{cleanStance}</color>");
                }
                else if (i == 0)
                {
                    string aLabel = actives.Count > 1 ? "ACTIVE SKILL 1" : "ACTIVE SKILL";
                    sb.Append($"<color=#38E1FF><b>⚡ {aLabel}:</b></color> <color=#E2F6FF>{aText}</color>");
                }
                else
                {
                    sb.Append($"<color=#FF6B81><b>⚡ ACTIVE SKILL 2:</b></color> <color=#FFEBEF>{aText}</color>");
                }
            }

            return sb.ToString();
        }

        private void Awake()
        {
            if (Instance == null) Instance = this;
            else Destroy(gameObject);
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        private void Start()
        {
            if (attackButton != null) attackButton.onClick.AddListener(OnAttackClicked);
            if (endTurnButton != null) endTurnButton.onClick.AddListener(OnEndTurnClicked);
            if (sacrificeButton != null) sacrificeButton.onClick.AddListener(OnSacrificeClicked);
            if (playCardButton != null) playCardButton.onClick.AddListener(OnPlayCardClicked);

            if (testCycleEnvButton == null)
            {
                var teb = GameObject.Find("TestCycleEnvBtn");
                if (teb != null) testCycleEnvButton = teb.GetComponent<Button>();
            }
            if (testCycleEnvButton != null)
            {
                testCycleEnvButton.onClick.RemoveAllListeners();
                testCycleEnvButton.onClick.AddListener(OnTestCycleEnvironmentClicked);
            }

            if (testCyclePlayerSpiritButton == null)
            {
                var psb = GameObject.Find("TestCyclePlayerSpiritBtn");
                if (psb != null) testCyclePlayerSpiritButton = psb.GetComponent<Button>();
            }
            if (testCyclePlayerSpiritButton != null)
            {
                testCyclePlayerSpiritButton.onClick.RemoveAllListeners();
                testCyclePlayerSpiritButton.onClick.AddListener(OnTestCycleSpiritClicked);
            }

            if (testCycleEnemySpiritButton == null)
            {
                var esb = GameObject.Find("TestCycleEnemySpiritBtn");
                if (esb != null) testCycleEnemySpiritButton = esb.GetComponent<Button>();
            }
            if (testCycleEnemySpiritButton != null)
            {
                testCycleEnemySpiritButton.onClick.RemoveAllListeners();
                testCycleEnemySpiritButton.onClick.AddListener(OnTestCycleEnemySpiritClicked);
            }

            if (testCycleLevelButton == null)
            {
                var tlb = GameObject.Find("TestCycleLevelBtn");
                if (tlb != null) testCycleLevelButton = tlb.GetComponent<Button>();
            }
            if (testCycleLevelButton != null)
            {
                testCycleLevelButton.onClick.RemoveAllListeners();
                testCycleLevelButton.onClick.AddListener(OnTestCycleEnvLevelClicked);
            }

            if (quitButton == null)
            {
                var qb = GameObject.Find("QuitGameBtn");
                if (qb != null) quitButton = qb.GetComponent<Button>();
            }
            if (quitButton != null)
            {
                quitButton.onClick.RemoveAllListeners();
                quitButton.onClick.AddListener(OnQuitClicked);
            }

            if (envSlotButton != null)
            {
                envSlotButton.onClick.RemoveAllListeners();
                envSlotButton.onClick.AddListener(OnSharedEnvSlotClicked);
            }
            if (playerLeaderSlotButton != null)
            {
                playerLeaderSlotButton.onClick.RemoveAllListeners();
                playerLeaderSlotButton.onClick.AddListener(OnPlayerLeaderSlotClicked);
            }
            if (enemyLeaderSlotButton != null)
            {
                enemyLeaderSlotButton.onClick.RemoveAllListeners();
                enemyLeaderSlotButton.onClick.AddListener(OnEnemyLeaderSlotClicked);
            }
            if (playerCovenantSlotButton != null)
            {
                playerCovenantSlotButton.onClick.RemoveAllListeners();
                playerCovenantSlotButton.onClick.AddListener(OnPlayerCovenantSlotClicked);
            }
            if (enemyCovenantSlotButton != null)
            {
                enemyCovenantSlotButton.onClick.RemoveAllListeners();
                enemyCovenantSlotButton.onClick.AddListener(OnEnemyCovenantSlotClicked);
            }

            if (GameManager.Instance != null && GameManager.Instance.isMatchStarted)
            {
                StartBattleArenaVisuals();
            }
        }

        public void StartBattleArenaVisuals(bool syncAllUi = true)
        {
            EnsureAtmosphereEngine();
            if (syncAllUi)
            {
                UpdateUI();

                var gm = GameManager.Instance;
                if (gm != null && gm.humanPlayer != null && gm.humanPlayer.hand != null && gm.humanPlayer.hand.Count > 0)
                {
                    ShowCardDetails(gm.humanPlayer.hand[0]);
                }
            }

            if (logEntries.Count == 0)
            {
                LogCombatMessage("⚔️ Match started — scroll anytime to review earlier cards & actions, or click a logged card to inspect it.");
            }
        }

        public void EnsureAtmosphereEngine()
        {
            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                var boardTr = canvas.transform.Find("ScreenRootContainer/CenterBattleBoard");
                if (boardTr == null) boardTr = canvas.transform.Find("CenterBattleBoard");
                Transform targetRoot = boardTr != null ? boardTr : canvas.transform;
                var bgTr = targetRoot.Find("ArenaBackground");
                if (bgTr == null) bgTr = canvas.transform.Find("ArenaBackground");
                var bgImg = bgTr != null ? bgTr.GetComponent<Image>() : null;
                BattlefieldAtmosphereEngine.EnsureInstance(targetRoot, bgImg, envAtmosphereOverlay);
            }
        }

        private void Update()
        {
            // Mobile: Tap anywhere empty outside the details popup or any card/socket to close it automatically!
            if (mobileInspectOverlay != null && mobileInspectOverlay.activeSelf &&
                Time.unscaledTime - _mobileInspectOpenedAt > 0.08f &&
                Input.GetMouseButtonDown(0) && EventSystem.current != null)
            {
                var pd = new PointerEventData(EventSystem.current) { position = Input.mousePosition };
                var hits = new List<RaycastResult>();
                EventSystem.current.RaycastAll(pd, hits);
                bool hitPopupOrInspectable = false;
                for (int i = 0; i < hits.Count; i++)
                {
                    var go = hits[i].gameObject;
                    if (go == null) continue;
                    if (go.transform.IsChildOf(mobileInspectOverlay.transform))
                    {
                        hitPopupOrInspectable = true;
                        break;
                    }
                    if (go.GetComponentInParent<DraggableCard>() != null)
                    {
                        hitPopupOrInspectable = true;
                        break;
                    }
                    var sv = go.GetComponentInParent<SlotView>();
                    if (sv != null && sv.currentCardData != null)
                    {
                        hitPopupOrInspectable = true;
                        break;
                    }
                }
                if (!hitPopupOrInspectable)
                {
                    CloseMobileInspectPopup();
                }
            }

            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (IsSelectingAbilityTarget)
                {
                    CancelPendingAbilityTargeting(silent: false);
                    UpdatePlayCardButtonState();
                    return;
                }
                if (IsSelectingSpellTarget)
                {
                    CancelPendingSpellTargeting(silent: false);
                    UpdatePlayCardButtonState();
                    return;
                }
                if (battleSettingsPanel != null && battleSettingsPanel.activeSelf)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayUiBack();
                    CloseBattleSettingsModal();
                    return;
                }
                if (combatLogPanelObj != null && combatLogPanelObj.activeSelf)
                {
                    combatLogPanelObj.SetActive(false);
                    return;
                }
                bool inMenuOrOverlay = CardGalleryUIManager.Instance != null && CardGalleryUIManager.Instance.IsAnyOverlayActive;
                bool isGameOver = gameOverPanel != null && gameOverPanel.activeSelf;
                if (!inMenuOrOverlay && !isGameOver)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                    OpenBattleSettingsModal();
                    return;
                }
            }
            else if (Input.GetMouseButtonDown(1) && IsSelectingAnyTarget)
            {
                if (IsSelectingAbilityTarget) CancelPendingAbilityTargeting(silent: false);
                if (IsSelectingSpellTarget) CancelPendingSpellTargeting(silent: false);
                UpdatePlayCardButtonState();
                return;
            }
            else if (Input.GetKeyDown(KeyCode.F11))
            {
                ToggleFullScreen();
            }

            // Safety check: if player hand has cards but UI container is empty, refresh immediately
            var gm = GameManager.Instance;
            if (gm != null && gm.humanPlayer != null && gm.humanPlayer.hand != null && gm.humanPlayer.hand.Count > 0)
            {
                if (playerHandContainer != null && playerHandContainer.childCount == 0)
                {
                    UpdateUI();
                }
            }
        }

        /// <summary>
        /// Cycles through all 12 elemental environments + default neutral war weather without consuming mana.
        /// </summary>
        public void OnTestCycleEnvironmentClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            currentTestEnvIndex++;
            if (currentTestEnvIndex >= AllTestElements.Length)
            {
                currentTestEnvIndex = -1;
                gm.activeEnvironment = null;
                LogCombatMessage("⚔️ [Weather Test]: Returned to Default War Weather (Neutral).");
            }
            else
            {
                string elem = AllTestElements[currentTestEnvIndex];
                int currentLvl = (gm.activeEnvironment != null) ? gm.activeEnvironment.level : 1;
                gm.activeEnvironment = new EnvironmentCardData(elem, currentLvl);
                if (BattlefieldAtmosphereEngine.Instance != null)
                {
                    Color c = MonsterArtLoader.GetElementColor(elem);
                    BattlefieldAtmosphereEngine.Instance.TriggerActionPulse(c, 1.4f);
                }
                LogCombatMessage($"🌍 [Weather Test {currentTestEnvIndex + 1}/12]: Activated [{gm.activeEnvironment.name}] ({elem} - Level {currentLvl})!");
            }

            V2CardMechanicsEngine.SyncEnvironmentDefAura();
            UpdateEnvironmentVisuals();
            UpdateUI();
        }

        /// <summary>
        /// Cycles the active environment level (Level 1 ★ -> 2 ★★ -> 3 ★★★).
        /// </summary>
        public void OnTestCycleEnvLevelClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            if (gm.activeEnvironment == null)
            {
                currentTestEnvIndex = 0;
                gm.activeEnvironment = new EnvironmentCardData(AllTestElements[0], 1);
            }
            else
            {
                int nextLevel = (gm.activeEnvironment.level % 3) + 1;
                gm.activeEnvironment.SetLevelStats(nextLevel);
            }

            V2CardMechanicsEngine.SyncEnvironmentDefAura();
            if (BattlefieldAtmosphereEngine.Instance != null)
            {
                Color c = MonsterArtLoader.GetElementColor(gm.activeEnvironment.element);
                BattlefieldAtmosphereEngine.Instance.TriggerActionPulse(c, 1.5f);
            }
            LogCombatMessage($"⭐ [Level Test]: [{gm.activeEnvironment.name}] is now Level {gm.activeEnvironment.level} ({gm.activeEnvironment.GetPerkSummary()})!");

            UpdateEnvironmentVisuals();
            UpdateUI();
        }

        /// <summary>
        /// Cycles Commander Spirits on the circular Spirit Altar so each faction's medallion portrait & aura can be previewed cleanly.
        /// </summary>
        public void OnTestCycleSpiritClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null) return;

            var loadedLeaders = (gm.allLeaders != null)
                ? gm.allLeaders.FindAll(l => l != null)
                : new List<CardData>();

            int totalCount = loadedLeaders.Count > 0 ? loadedLeaders.Count : SpiritTribePresets.Length;
            currentTestSpiritIndex++;
            if (currentTestSpiritIndex >= totalCount)
            {
                currentTestSpiritIndex = -1;
                gm.humanPlayer.activeLeader = null;
                LogCombatMessage("✧ [Commander Spirit]: Cleared circular Spirit Altar back to seal.");
            }
            else if (loadedLeaders.Count > 0)
            {
                var spirit = loadedLeaders[currentTestSpiritIndex];
                gm.humanPlayer.activeLeader = spirit;
                playerSpiritController?.TriggerSummonFlare();
                MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(spirit);
                ShowCardDetails(spirit);
                LogCombatMessage($"👑 [Commander Spirit]: Previewing [{MonsterArtLoader.FormatSpiritTitle(spirit)}] ({MonsterArtLoader.GetTribeEmoji(spirit.tribe)} {spirit.tribe} Clan)!", spirit);
            }
            else
            {
                var preset = SpiritTribePresets[currentTestSpiritIndex];
                var spirit = new CardData
                {
                    id = 8000 + currentTestSpiritIndex + 1,
                    name = $"Commander Spirit: {preset.tribe}",
                    cardType = CardType.Leader,
                    card_type = "leader",
                    element = "",
                    tribe = preset.tribe,
                    cost = 3,
                    atk = 0,
                    def = 0,
                    description = preset.auraDesc
                };
                gm.humanPlayer.activeLeader = spirit;
                playerSpiritController?.TriggerSummonFlare();
                MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(spirit);
                ShowCardDetails(spirit);
                LogCombatMessage($"👑 [Commander Spirit]: Summoned [{spirit.name}] ({MonsterArtLoader.GetTribeEmoji(preset.tribe)} {preset.tribe} Clan)!", spirit);
            }

            UpdateLeaderSlotsUI();
            UpdateUI();
        }

        private int currentEnemySpiritIndex = 0;

        /// <summary>
        /// Cycles Commander Spirits on the Enemy circular Spirit Altar to preview every faction's warlord.
        /// </summary>
        public void OnTestCycleEnemySpiritClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.aiPlayer == null) return;

            var loadedLeaders = (gm.allLeaders != null)
                ? gm.allLeaders.FindAll(l => l != null)
                : new List<CardData>();

            int totalCount = loadedLeaders.Count > 0 ? loadedLeaders.Count : SpiritTribePresets.Length;
            currentEnemySpiritIndex++;
            if (currentEnemySpiritIndex >= totalCount)
            {
                currentEnemySpiritIndex = -1;
                gm.aiPlayer.activeLeader = null;
                LogCombatMessage("💀 [Enemy Spirit]: Cleared enemy Spirit Altar back to seal.");
            }
            else if (loadedLeaders.Count > 0)
            {
                var spirit = loadedLeaders[currentEnemySpiritIndex];
                gm.aiPlayer.activeLeader = spirit;
                enemySpiritController?.TriggerSummonFlare();
                MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(spirit);
                ShowCardDetails(spirit);
                LogCombatMessage($"💀 [Enemy Spirit]: Previewing [{MonsterArtLoader.FormatSpiritTitle(spirit)}] ({MonsterArtLoader.GetTribeEmoji(spirit.tribe)} {spirit.tribe} Clan)!", spirit);
            }
            else
            {
                var preset = SpiritTribePresets[currentEnemySpiritIndex];
                var spirit = new CardData
                {
                    id = 8000 + currentEnemySpiritIndex + 1,
                    name = $"Enemy Spirit: {preset.tribe}",
                    cardType = CardType.Leader,
                    card_type = "leader",
                    element = "",
                    tribe = preset.tribe,
                    cost = 3,
                    atk = 0,
                    def = 0,
                    description = preset.auraDesc
                };
                gm.aiPlayer.activeLeader = spirit;
                enemySpiritController?.TriggerSummonFlare();
                MonsterCardGame.Audio.SoundManager.Instance?.PlayLeaderDeploy(spirit);
                ShowCardDetails(spirit);
                LogCombatMessage($"💀 [Enemy Spirit]: Summoned [{spirit.name}] ({MonsterArtLoader.GetTribeEmoji(preset.tribe)} {preset.tribe} Clan)!", spirit);
            }

            UpdateLeaderSlotsUI();
            UpdateUI();
        }

        public void ToggleFullScreen()
        {
            if (Screen.fullScreen)
            {
                Screen.SetResolution(1280, 720, FullScreenMode.Windowed);
            }
            else
            {
                GameBootstrapper.EnsureFullScreenDisplay();
            }
        }

        public void OnQuitClicked()
        {
            Debug.Log("🚪 Quit button pressed - closing game...");
            Application.Quit();
            try
            {
                System.Diagnostics.Process.GetCurrentProcess().Kill();
            }
            catch { }
        }

        public void UpdateUI()
        {
            if (DuoModeManager.Instance != null && DuoModeManager.Instance.isPartnerAtomicAction) return;
            var gm = GameManager.Instance;
            if (gm == null) return;

            // 1. Update Leader HP & Title Badges (respect visual impact hold so Commander HP drops on impact!)
            int displayPlayerHp = (Time.unscaledTime < playerHpVisualHoldUntil && playerHpVisualHoldValue >= 0)
                ? playerHpVisualHoldValue
                : gm.humanPlayer.currentHp;
            int displayEnemyHp = (Time.unscaledTime < enemyHpVisualHoldUntil && enemyHpVisualHoldValue >= 0)
                ? enemyHpVisualHoldValue
                : gm.aiPlayer.currentHp;

            if (playerHpText != null) playerHpText.text = MarbleUITheme.IsAvailable
                ? $"{displayPlayerHp} / {gm.humanPlayer.maxHp}"
                : $"❤️ {displayPlayerHp} / {gm.humanPlayer.maxHp} HP";
            if (playerHpSlider != null) playerHpSlider.value = (float)displayPlayerHp / gm.humanPlayer.maxHp;
            playerHudVfx?.SyncStats(displayPlayerHp, gm.humanPlayer.maxHp, gm.humanPlayer.currentMana, gm.humanPlayer.power);
            if (lastTrackedPlayerHp >= 0 && playerHpText != null)
            {
                int hpDiff = displayPlayerHp - lastTrackedPlayerHp;
                if (hpDiff > 0)
                {
                    SpawnStatDeltaNumber(playerHpText.transform.position + new Vector3(28f, 8f, 0f),
                        hpDiff, BattleAnimations.CombatNumKind.Heal);
                }
                else if (hpDiff < 0 && (Time.unscaledTime - lastExplicitPlayerLeaderDmgTime) > 0.18f)
                {
                    SpawnStatDeltaNumber(playerHpText.transform.position + new Vector3(28f, 8f, 0f),
                        hpDiff, BattleAnimations.CombatNumKind.LeaderDamage);
                }
            }
            lastTrackedPlayerHp = displayPlayerHp;

            if (enemyHpText != null) enemyHpText.text = MarbleUITheme.IsAvailable
                ? $"{displayEnemyHp} / {gm.aiPlayer.maxHp}"
                : $"❤️ {displayEnemyHp} / {gm.aiPlayer.maxHp} HP";
            if (lastTrackedEnemyHp >= 0 && enemyHpText != null)
            {
                int eHpDiff = displayEnemyHp - lastTrackedEnemyHp;
                bool mobEnemyDown = UILayoutProfile.IsMobile;
                Vector3 eOff = mobEnemyDown ? new Vector3(28f, -12f, 0f) : new Vector3(28f, 8f, 0f);
                if (eHpDiff > 0)
                {
                    SpawnStatDeltaNumber(enemyHpText.transform.position + eOff,
                        eHpDiff, BattleAnimations.CombatNumKind.Heal, mobEnemyDown);
                }
                else if (eHpDiff < 0 && (Time.unscaledTime - lastExplicitEnemyLeaderDmgTime) > 0.18f)
                {
                    SpawnStatDeltaNumber(enemyHpText.transform.position + eOff,
                        eHpDiff, BattleAnimations.CombatNumKind.LeaderDamage, mobEnemyDown);
                }
            }
            lastTrackedEnemyHp = displayEnemyHp;
            if (enemyHpSlider != null) enemyHpSlider.value = (float)displayEnemyHp / gm.aiPlayer.maxHp;
            enemyHudVfx?.SyncStats(displayEnemyHp, gm.aiPlayer.maxHp, gm.aiPlayer.currentMana, gm.aiPlayer.power);

            if (enemyTitleText != null && gm.aiPlayer != null) enemyTitleText.text = gm.aiPlayer.playerName;
            if (playerTitleText != null && gm.humanPlayer != null) playerTitleText.text = gm.humanPlayer.playerName;

            // 2. Update Turn Mana & Permanent Aether inside Split Twin Chambers (clean numbers, no card count or ∞)
            if (playerPowerText != null)
            {
                playerPowerText.text = (playerAetherText != null)
                    ? gm.humanPlayer.currentMana.ToString()
                    : FormatManaPowerText(gm.humanPlayer.currentMana, gm.humanPlayer.power);
                playerPowerText.color = (gm.humanPlayer.lockedManaThisTurn > 0 || gm.humanPlayer.lockedManaNext > 0)
                    ? new Color(1.0f, 0.42f, 0.42f)
                    : new Color(0.92f, 0.97f, 1.0f);
            }
            if (playerAetherText != null)
            {
                playerAetherText.text = gm.humanPlayer.power.ToString();
            }

            if (enemyPowerText != null && gm.aiPlayer != null)
            {
                enemyPowerText.text = (enemyAetherText != null)
                    ? gm.aiPlayer.currentMana.ToString()
                    : FormatManaPowerText(gm.aiPlayer.currentMana, gm.aiPlayer.power);
                enemyPowerText.color = (gm.aiPlayer.lockedManaThisTurn > 0 || gm.aiPlayer.lockedManaNext > 0)
                    ? new Color(1.0f, 0.42f, 0.42f)
                    : new Color(0.92f, 0.97f, 1.0f);
            }
            if (enemyAetherText != null && gm.aiPlayer != null)
            {
                enemyAetherText.text = gm.aiPlayer.power.ToString();
            }

            // 3. Turn Indicator
            if (turnInfoText != null)
            {
                turnInfoText.text = gm.isPlayerTurn
                    ? $"TURN {gm.currentTurn} • YOUR MOVE"
                    : $"TURN {gm.currentTurn} • ENEMY TURN";
                turnInfoText.color = gm.isPlayerTurn
                    ? new Color(0.84f, 0.90f, 0.98f)
                    : new Color(0.92f, 0.68f, 0.68f);
            }

            // 4. Control Buttons & Astral Hourglass Turn Control
            if (attackButton != null) attackButton.interactable = gm.isPlayerTurn;
            if (endTurnButton != null) endTurnButton.interactable = gm.isPlayerTurn;
            if (hourglassControl != null) hourglassControl.SyncStateImmediate(gm.isPlayerTurn && gm.currentPhase == GamePhase.ActionPhase);
            if (sacrificeButton != null)
            {
                sacrificeButton.interactable = gm.isPlayerTurn && !gm.humanPlayer.hasSacrificedThisTurn && gm.humanPlayer.denyDrawSacTurns <= 0 && selectedCardForAction != null;
            }
            if (aetherDrawButton != null)
            {
                bool canDraw = gm.isPlayerTurn && gm.currentPhase == GamePhase.ActionPhase && gm.humanPlayer.CanAetherDraw(out _);
                aetherDrawButton.interactable = canDraw;
                deckVaultController?.SetDrawReady(canDraw);
                bool enemyCanDraw = gm.aiPlayer != null && gm.aiPlayer.CanAetherDraw(out _);
                enemyDeckVaultController?.SetDrawReady(enemyCanDraw);
                if (aetherDrawButtonText != null)
                {
                    if (MarbleUITheme.IsAvailable)
                    {
                        // Clean single dynamic cost number inside the top Sapphire Gem of the Deck Vault
                        aetherDrawButtonText.text = PlayerState.AetherDrawCost.ToString();
                        if (gm.humanPlayer.denyDrawSacTurns > 0)
                            aetherDrawButtonText.color = new Color(1.0f, 0.42f, 0.42f);
                        else
                            aetherDrawButtonText.color = canDraw
                                ? new Color(0.96f, 0.99f, 1.0f)
                                : new Color(0.54f, 0.64f, 0.78f);
                    }
                    else if (gm.humanPlayer.denyDrawSacTurns > 0)
                    {
                        aetherDrawButtonText.text = $"🚫 LOCKED ({gm.humanPlayer.denyDrawSacTurns}T)";
                        aetherDrawButtonText.color = new Color(1.0f, 0.42f, 0.42f);
                    }
                    else
                    {
                        aetherDrawButtonText.text = gm.humanPlayer.hasAetherDrawnThisTurn
                            ? "✓ DRAWN (1/1)"
                            : $"✨ DRAW ({PlayerState.AetherDrawCost}💧)";
                        aetherDrawButtonText.color = canDraw
                            ? new Color(0.86f, 0.98f, 1.0f)
                            : new Color(0.54f, 0.62f, 0.72f);
                    }
                }
            }

            if (playerDeckCountText != null && gm.humanPlayer != null)
            {
                playerDeckCountText.text = MarbleUITheme.IsAvailable
                    ? gm.humanPlayer.deck.Count.ToString()
                    : $"DECK ({gm.humanPlayer.deck.Count})";
            }
            if (sacrificeStatusText != null && gm.humanPlayer != null)
            {
                if (gm.humanPlayer.hasSacrificedThisTurn)
                {
                    sacrificeStatusText.text = "BURNED ✓";
                    sacrificeStatusText.color = new Color(0.58f, 0.62f, 0.68f);
                }
                else if (gm.humanPlayer.denyDrawSacTurns > 0)
                {
                    sacrificeStatusText.text = "LOCKED";
                    sacrificeStatusText.color = new Color(0.92f, 0.44f, 0.44f);
                }
                else
                {
                    sacrificeStatusText.text = "SACRIFICE";
                    sacrificeStatusText.color = new Color(0.98f, 0.76f, 0.44f);
                }
            }

            UpdatePlayCardButtonState();

            // 5. Update Board Slots
            UpdateSlots();

            // 6. Refresh Player Hand
            RefreshPlayerHand();

            // 7. Refresh Enemy Hand
            RefreshEnemyHand();

            // 8. Update Shared Environment & Side Leader Slots
            UpdateEnvironmentVisuals();
            UpdateLeaderSlotsUI();

            // 9. V4.2 Live Timed-Status HUD Strips (Mana Lock, No Draw/Sac, Hand Tax, Muted Altars, Locked Lanes, Echo/Spell Buffs)
            UpdatePlayerTimedStatusHUD(gm.humanPlayer, isPlayerSide: true);
            UpdatePlayerTimedStatusHUD(gm.aiPlayer, isPlayerSide: false);
        }

        private void EnsurePlayerStatusStripCreated(bool isPlayerSide)
        {
            GameObject existing = isPlayerSide ? playerStatusStripRoot : enemyStatusStripRoot;
            if (existing != null) return;

            Text anchorTxt = isPlayerSide ? playerPowerText : enemyPowerText;
            if (anchorTxt == null || anchorTxt.transform.parent == null || anchorTxt.transform.parent.parent == null)
                return;

            Transform screenRoot = anchorTxt.transform.parent.parent;
            Vector2 ancMin = isPlayerSide ? new Vector2(0.0103f, 0.1710f) : new Vector2(0.0103f, 0.7490f);
            Vector2 ancMax = isPlayerSide ? new Vector2(0.2180f, 0.2210f) : new Vector2(0.2180f, 0.7990f);
            var rootObj = new GameObject(isPlayerSide ? "PlayerTimedStatusStrip" : "EnemyTimedStatusStrip");
            rootObj.transform.SetParent(screenRoot, false);
            var rt = rootObj.AddComponent<RectTransform>();
            rt.anchorMin = ancMin;
            rt.anchorMax = ancMax;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var grid = rootObj.AddComponent<GridLayoutGroup>();
            grid.cellSize = new Vector2(126f, 22f);
            grid.spacing = new Vector2(5f, 4f);
            grid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            grid.constraintCount = 3;
            grid.childAlignment = isPlayerSide ? TextAnchor.LowerLeft : TextAnchor.UpperLeft;

            var pool = isPlayerSide ? playerStatusPills : enemyStatusPills;
            for (int i = 0; i < pool.Length; i++)
            {
                var pillObj = new GameObject($"StatusPill_{i}");
                pillObj.transform.SetParent(rootObj.transform, false);
                var pImg = pillObj.AddComponent<Image>();
                pImg.color = new Color(0.55f, 0.10f, 0.14f, 0.94f);
                pImg.raycastTarget = false;
                var pOut = pillObj.AddComponent<Outline>();
                pOut.effectColor = new Color(1.0f, 0.45f, 0.42f, 0.95f);
                pOut.effectDistance = new Vector2(1.2f, 1.2f);

                var lblObj = new GameObject("Label");
                lblObj.transform.SetParent(pillObj.transform, false);
                var lRt = lblObj.AddComponent<RectTransform>();
                lRt.anchorMin = Vector2.zero; lRt.anchorMax = Vector2.one;
                lRt.offsetMin = new Vector2(4f, 1f); lRt.offsetMax = new Vector2(-4f, -1f);
                var lbl = lblObj.AddComponent<Text>();
                lbl.font = GameBootstrapper.GetFont();
                lbl.fontStyle = FontStyle.Bold;
                lbl.fontSize = 11;
                lbl.alignment = TextAnchor.MiddleCenter;
                lbl.resizeTextForBestFit = true;
                lbl.resizeTextMinSize = 8;
                lbl.resizeTextMaxSize = 11;
                lbl.color = Color.white;
                lbl.raycastTarget = false;
                GameBootstrapper.AddTextShadow(lbl);

                pillObj.SetActive(false);
                pool[i] = new PlayerStatusPill { root = pillObj, bg = pImg, outline = pOut, label = lbl };
            }

            if (isPlayerSide) playerStatusStripRoot = rootObj;
            else enemyStatusStripRoot = rootObj;
        }

        private void UpdatePlayerTimedStatusHUD(PlayerState p, bool isPlayerSide)
        {
            // Programmatic colored text pills above/below Commander disabled globally (will be replaced by graphic icons)
            GameObject existing = isPlayerSide ? playerStatusStripRoot : enemyStatusStripRoot;
            if (existing != null) existing.SetActive(false);
        }

        private void UpdatePlayerTimedStatusHUD_Legacy(PlayerState p, bool isPlayerSide)
        {
            if (p == null) return;
            var badges = new List<(string text, Color bg, Color border, Color fg)>(8);

            // 1. Mana Lock (Active this turn OR queued for next turn!)
            if (p.lockedManaThisTurn > 0)
                badges.Add(($"🔒 -{p.lockedManaThisTurn} MANA NOW", new Color(0.62f, 0.10f, 0.14f, 0.95f), new Color(1.0f, 0.45f, 0.42f, 1f), Color.white));
            if (p.lockedManaNext > 0)
                badges.Add(($"🔒 -{p.lockedManaNext} MANA NEXT", new Color(0.54f, 0.18f, 0.08f, 0.95f), new Color(1.0f, 0.65f, 0.25f, 1f), new Color(1f, 0.96f, 0.86f)));

            // 2. Deny Draw / Sacrifice lock
            if (p.denyDrawSacTurns > 0)
                badges.Add(($"🚫 NO DRAW ({p.denyDrawSacTurns}T)", new Color(0.58f, 0.08f, 0.16f, 0.95f), new Color(1.0f, 0.35f, 0.48f, 1f), Color.white));

            // 3. Hand Mana Tax
            int handTax = p.GetMaxHandTax();
            if (handTax > 0)
                badges.Add(($"💰 HAND TAX +{handTax}", new Color(0.48f, 0.28f, 0.06f, 0.95f), new Color(1.0f, 0.80f, 0.28f, 1f), new Color(1f, 0.96f, 0.82f)));

            // 4. Leader / Covenant Muted or Betrayed
            if (p.leaderMutedTurns > 0)
                badges.Add(($"🔇 SPIRIT MUTED ({p.leaderMutedTurns}T)", new Color(0.36f, 0.12f, 0.44f, 0.95f), new Color(0.86f, 0.52f, 1.0f, 1f), Color.white));
            else if (p.leaderBetrayedTurns > 0)
                badges.Add(($"💀 BETRAYED ({p.leaderBetrayedTurns}T)", new Color(0.52f, 0.10f, 0.24f, 0.95f), new Color(1.0f, 0.42f, 0.62f, 1f), Color.white));
            if (p.covenantMutedTurns > 0)
                badges.Add(($"🔇 COV MUTED ({p.covenantMutedTurns}T)", new Color(0.36f, 0.12f, 0.44f, 0.95f), new Color(0.86f, 0.52f, 1.0f, 1f), Color.white));

            // 5. Frozen-Locked Board Lanes
            int lockedLanes = p.GetLockedLaneCount();
            if (lockedLanes > 0)
                badges.Add(($"❄️ {lockedLanes} LANE LOCK", new Color(0.08f, 0.28f, 0.46f, 0.95f), new Color(0.45f, 0.88f, 1.0f, 1f), new Color(0.92f, 0.98f, 1f)));

            // 6. Active Timed Positive Buffs (Echo Spell, Spell Power, Skill Cost Discount)
            if (p.nextSpellRepeats > 0)
                badges.Add(("⚡ ECHO SPELL", new Color(0.10f, 0.36f, 0.52f, 0.95f), new Color(0.38f, 0.92f, 1.0f, 1f), Color.white));
            if (p.tempSpellPowerBonus > 0)
                badges.Add(($"✨ +{p.tempSpellPowerBonus} SPELL PWR", new Color(0.14f, 0.38f, 0.26f, 0.95f), new Color(0.45f, 1.0f, 0.72f, 1f), Color.white));
            if (p.turnSkillCostDiscount > 0)
                badges.Add(($"💠 -{p.turnSkillCostDiscount} SKILL COST", new Color(0.12f, 0.34f, 0.48f, 0.95f), new Color(0.50f, 0.88f, 1.0f, 1f), Color.white));

            if (badges.Count == 0)
            {
                GameObject existing = isPlayerSide ? playerStatusStripRoot : enemyStatusStripRoot;
                if (existing != null) existing.SetActive(false);
                return;
            }

            EnsurePlayerStatusStripCreated(isPlayerSide);
            GameObject strip = isPlayerSide ? playerStatusStripRoot : enemyStatusStripRoot;
            var pool = isPlayerSide ? playerStatusPills : enemyStatusPills;
            if (strip == null) return;

            strip.SetActive(true);
            strip.transform.SetAsLastSibling();
            for (int i = 0; i < pool.Length; i++)
            {
                var pill = pool[i];
                if (pill.root == null) continue;
                if (i < badges.Count)
                {
                    var b = badges[i];
                    pill.root.SetActive(true);
                    if (pill.bg != null) pill.bg.color = b.bg;
                    if (pill.outline != null) pill.outline.effectColor = b.border;
                    if (pill.label != null) { pill.label.text = b.text; pill.label.color = b.fg; }
                }
                else
                {
                    pill.root.SetActive(false);
                }
            }
        }

        private static string FormatManaPowerText(int mana, int permPower)
        {
            return $"Mana: {mana}  |  Aether: {permPower}";
        }

        private void UpdateSlots()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            if (selectedBoardSlotIndex >= 0 && selectedBoardSlotIndex < 6)
            {
                var selSlot = gm.humanPlayer.slots[selectedBoardSlotIndex];
                if (selSlot == null || !selSlot.IsOccupied)
                {
                    selectedBoardSlotIndex = -1;
                }
            }

            for (int i = 0; i < 6; i++)
            {
                var pSlot = gm.humanPlayer.slots[i];
                if (pSlot != null && pSlot.IsOccupied && i < playerSlotViews.Length && playerSlotViews[i] != null)
                {
                    playerSlotViews[i].DisplayMonster(pSlot.currentMonster.data, pSlot.currentMonster);
                    playerSlotViews[i].SetBoardSelected(i == selectedBoardSlotIndex);
                }
                else if (i < playerSlotViews.Length && playerSlotViews[i] != null)
                {
                    playerSlotViews[i].ClearDisplay();
                }
                if (i < playerSlotViews.Length && playerSlotViews[i] != null && gm.humanPlayer != null)
                {
                    int pLockT = (gm.humanPlayer.laneLockedTurns != null && i < gm.humanPlayer.laneLockedTurns.Length) ? gm.humanPlayer.laneLockedTurns[i] : 0;
                    playerSlotViews[i].UpdateLaneLockVisual(pLockT);
                    int pTrapD = (gm.humanPlayer.slotTraps != null && i < gm.humanPlayer.slotTraps.Length) ? gm.humanPlayer.slotTraps[i] : 0;
                    playerSlotViews[i].UpdateSlotTrapVisual(pTrapD);
                }

                var eSlot = gm.aiPlayer.slots[i];
                if (eSlot != null && eSlot.IsOccupied && i < enemySlotViews.Length && enemySlotViews[i] != null)
                {
                    enemySlotViews[i].DisplayMonster(eSlot.currentMonster.data, eSlot.currentMonster);
                }
                else if (i < enemySlotViews.Length && enemySlotViews[i] != null)
                {
                    enemySlotViews[i].ClearDisplay();
                }
                if (i < enemySlotViews.Length && enemySlotViews[i] != null && gm.aiPlayer != null)
                {
                    int eLockT = (gm.aiPlayer.laneLockedTurns != null && i < gm.aiPlayer.laneLockedTurns.Length) ? gm.aiPlayer.laneLockedTurns[i] : 0;
                    enemySlotViews[i].UpdateLaneLockVisual(eLockT);
                    int eTrapD = (gm.aiPlayer.slotTraps != null && i < gm.aiPlayer.slotTraps.Length) ? gm.aiPlayer.slotTraps[i] : 0;
                    enemySlotViews[i].UpdateSlotTrapVisual(eTrapD);
                }
            }
        }

        public void UpdateEnvironmentVisuals()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            var env = gm.activeEnvironment;
            envSlotVfxController?.SyncEnvironment(env);
            if (env != null)
            {
                string envEmoji = MonsterArtLoader.GetEnvironmentEmoji(env.element);
                Color elemColor = MonsterArtLoader.GetElementColor(env.element);

                var envBgActive = envSlotButton != null ? envSlotButton.targetGraphic as Image : null;
                if (envBgActive != null) envBgActive.color = Color.white;
                if (envCardArtImage != null)
                {
                    if (!envCardArtImage.gameObject.activeSelf)
                    {
                        envCardArtImage.gameObject.SetActive(true);
                    }
                    Sprite cardArt = BattlefieldAtmosphereEngine.GetOrLoadGroundSprite(env.element, env.level)
                                  ?? (gm.activeEnvironmentCard != null ? MonsterArtLoader.GetCardSprite(gm.activeEnvironmentCard) : null);
                    envCardArtImage.sprite = cardArt;
                    envCardArtImage.color = (cardArt != null) ? Color.white : MonsterArtLoader.GetEnvironmentAtmosphereColor(env.element);
                }
                if (envCardFrameImage != null)
                {
                    // Pre-framed Environment cards carry their own bespoke elemental frame baked into the artwork
                    envCardFrameImage.sprite = null;
                    envCardFrameImage.enabled = false;
                }
                if (envCardTitleText != null)
                {
                    envCardTitleText.text = env.element.ToUpperInvariant();
                }
                if (envCardCostText != null)
                {
                    int costVal = gm.activeEnvironmentCard != null ? gm.activeEnvironmentCard.cost : env.cost;
                    envCardCostText.text = costVal > 0 ? costVal.ToString() : "E";
                }
                if (envOwnerText != null)
                {
                    envOwnerText.text = "Shared Arena • Neutral Ground";
                    envOwnerText.color = new Color(0.74f, 0.86f, 0.96f);
                }

                if (envIconText != null) envIconText.text = envEmoji;
                if (envNameText != null)
                {
                    envNameText.text = $"{env.name}";
                    envNameText.color = Color.Lerp(elemColor, Color.white, 0.35f);
                }
                if (envLevelText != null)
                {
                    string stars = new string('★', env.level);
                    envLevelText.text = $"{stars} Level {env.level}";
                    envLevelText.color = new Color(0.78f, 0.86f, 0.96f);
                }
                if (envDurationText != null)
                {
                    envDurationText.text = "Permanent • Active Until Countered";
                }
                if (envBuffText != null)
                {
                    int buffPercent = Mathf.RoundToInt(env.buffPct * 100);
                    int armorPercent = Mathf.RoundToInt(env.defArmorPct * 100);
                    envBuffText.text = armorPercent > 0
                        ? $"+{buffPercent}% {env.buffedElement} ATK • +{armorPercent}% DEF"
                        : $"+{buffPercent}% {env.buffedElement}";
                    envBuffText.color = new Color(0.45f, 0.94f, 0.62f);
                }
                if (envDebuffText != null)
                {
                    int debuffPercent = Mathf.RoundToInt(env.debuffPct * 100);
                    int vulnPercent = Mathf.RoundToInt(env.oppVulnPct * 100);
                    string debuffedStr = env.debuffedElements != null && env.debuffedElements.Count > 0
                        ? string.Join(", ", env.debuffedElements)
                        : "Rivals";
                    string debPart = debuffPercent > 0 ? $"-{debuffPercent}% {debuffedStr}" : "Balanced ATK";
                    if (vulnPercent > 0) debPart += $" • +{vulnPercent}% Vuln";
                    envDebuffText.text = debPart;
                    envDebuffText.color = new Color(0.96f, 0.56f, 0.56f);
                }

                EnsureAtmosphereEngine();
                EnvironmentCardAnimator.Instance?.SetActiveEnvironment(env.element);
                if (BattlefieldAtmosphereEngine.Instance != null)
                {
                    BattlefieldAtmosphereEngine.Instance.ApplyEnvironmentProfile(env);
                }
            }
            else
            {
                EnvironmentCardAnimator.Instance?.SetActiveEnvironment(null);
                var envBgEmpty = envSlotButton != null ? envSlotButton.targetGraphic as Image : null;
                if (envBgEmpty != null) envBgEmpty.color = new Color(0.76f, 0.78f, 0.84f, 0.62f);
                if (envCardArtImage != null)
                {
                    envCardArtImage.sprite = null;
                    envCardArtImage.color = Color.clear;
                    if (envCardArtImage.gameObject.activeSelf)
                    {
                        envCardArtImage.gameObject.SetActive(false);
                    }
                }
                if (envCardFrameImage != null)
                {
                    envCardFrameImage.sprite = null;
                    envCardFrameImage.enabled = false;
                }
                if (envCardTitleText != null) envCardTitleText.text = "NEUTRAL ARENA";
                if (envCardCostText != null) envCardCostText.text = "-";
                if (envOwnerText != null)
                {
                    envOwnerText.text = "Shared Arena (Neutral)";
                    envOwnerText.color = new Color(0.66f, 0.72f, 0.80f);
                }

                if (envIconText != null) envIconText.text = "☀️";
                if (envNameText != null)
                {
                    envNameText.text = "Stable Arena";
                    envNameText.color = new Color(0.84f, 0.88f, 0.95f);
                }
                if (envLevelText != null)
                {
                    envLevelText.text = "No Active Weather";
                    envLevelText.color = new Color(0.62f, 0.70f, 0.78f);
                }
                if (envDurationText != null) envDurationText.text = "Permanent until countered • Shared";
                if (envBuffText != null)
                {
                    envBuffText.text = "No Active Buffs";
                    envBuffText.color = new Color(0.68f, 0.74f, 0.80f);
                }
                if (envDebuffText != null)
                {
                    envDebuffText.text = "All Elements Balanced";
                    envDebuffText.color = new Color(0.68f, 0.74f, 0.80f);
                }

                EnsureAtmosphereEngine();
                if (BattlefieldAtmosphereEngine.Instance != null)
                {
                    BattlefieldAtmosphereEngine.Instance.ApplyEnvironmentProfile(null);
                }
            }
        }

        public void UpdateLeaderSlotsUI()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            var humanLeader = gm.humanPlayer != null ? gm.humanPlayer.activeLeader : null;
            var humanCov = gm.humanPlayer != null ? gm.humanPlayer.activeCovenant : null;
            var aiLeader = gm.aiPlayer != null ? gm.aiPlayer.activeLeader : null;
            var aiCov = gm.aiPlayer != null ? gm.aiPlayer.activeCovenant : null;

            bool isMobileSlots = UILayoutProfile.IsMobile;
            bool showHumanLeader = isMobileSlots || (humanLeader != null) || (humanCov != null && playerCovenantCardArt == null);
            bool showAiLeader = isMobileSlots || (aiLeader != null) || (aiCov != null && enemyCovenantCardArt == null);
            if (playerLeaderSlotButton != null && playerLeaderSlotButton.gameObject.activeSelf != showHumanLeader)
                playerLeaderSlotButton.gameObject.SetActive(showHumanLeader);
            if (enemyLeaderSlotButton != null && enemyLeaderSlotButton.gameObject.activeSelf != showAiLeader)
                enemyLeaderSlotButton.gameObject.SetActive(showAiLeader);

            bool humanLeaderGlow = humanLeader != null && V2CardMechanicsEngine.IsLeaderEffectCurrentlyActive(gm.humanPlayer);
            bool aiLeaderGlow = aiLeader != null && V2CardMechanicsEngine.IsLeaderEffectCurrentlyActive(gm.aiPlayer);

            UpdateSingleLeaderSlot(
                humanLeader,
                humanCov,
                true,
                humanLeaderGlow,
                playerLeaderCardArt,
                playerLeaderEmptyGroup,
                playerLeaderCostText,
                playerLeaderNameText,
                playerLeaderTribeText,
                playerLeaderDescText,
                playerSpiritController);

            UpdateSingleLeaderSlot(
                aiLeader,
                aiCov,
                false,
                aiLeaderGlow,
                enemyLeaderCardArt,
                enemyLeaderEmptyGroup,
                enemyLeaderCostText,
                enemyLeaderNameText,
                null,
                enemyLeaderDescText,
                enemySpiritController);

            bool showHumanCov = isMobileSlots || (humanCov != null);
            bool showAiCov = isMobileSlots || (aiCov != null);
            if (playerCovenantSlotButton != null && playerCovenantSlotButton.gameObject.activeSelf != showHumanCov)
                playerCovenantSlotButton.gameObject.SetActive(showHumanCov);
            if (enemyCovenantSlotButton != null && enemyCovenantSlotButton.gameObject.activeSelf != showAiCov)
                enemyCovenantSlotButton.gameObject.SetActive(showAiCov);

            bool humanCovMuted = gm.humanPlayer != null && gm.humanPlayer.covenantMutedTurns > 0;
            bool aiCovMuted = gm.aiPlayer != null && gm.aiPlayer.covenantMutedTurns > 0;
            UpdateDedicatedCovenantSlot(humanCov, humanCovMuted, playerCovenantCardArt);
            playerCovenantVfx?.SyncCovenant(humanCov, humanCovMuted);
            UpdateDedicatedCovenantSlot(aiCov, aiCovMuted, enemyCovenantCardArt);
            enemyCovenantVfx?.SyncCovenant(aiCov, aiCovMuted);
        }

        public static void ApplyCovenantFrameWithArt(Image hostImg, Sprite artSprite, Color tint, bool preserveAspect = false)
        {
            if (hostImg == null) return;
            Sprite frameSp = MonsterArtLoader.GetCovenantFrameSprite();
            float frameAspect = (frameSp != null && frameSp.rect.height > 0f)
                ? (frameSp.rect.width / frameSp.rect.height)
                : (1493f / 2000f);

            // Clean up any legacy direct children from before CovenantCardFit existed
            Transform legacyFill = hostImg.transform.Find("CovenantOctagonFill");
            if (legacyFill != null) UnityEngine.Object.Destroy(legacyFill.gameObject);
            Transform legacyFront = hostImg.transform.Find("CovenantFrameFront");
            if (legacyFront != null) UnityEngine.Object.Destroy(legacyFront.gameObject);

            // Single shared aspect-locked container so the Blood-Oath tablet and the iron frame
            // stay mathematically welded together pixel-for-pixel across ALL screen sizes & aspect ratios!
            Transform fitTr = hostImg.transform.Find("CovenantCardFit");
            AspectRatioFitter fitArf = null;
            if (fitTr == null)
            {
                var fitObj = new GameObject("CovenantCardFit");
                fitObj.transform.SetParent(hostImg.transform, false);
                var fitRt = fitObj.AddComponent<RectTransform>();
                fitRt.anchorMin = Vector2.zero;
                fitRt.anchorMax = Vector2.one;
                fitRt.offsetMin = Vector2.zero;
                fitRt.offsetMax = Vector2.zero;
                fitArf = fitObj.AddComponent<AspectRatioFitter>();
                fitTr = fitObj.transform;
            }
            else
            {
                fitArf = fitTr.GetComponent<AspectRatioFitter>() ?? fitTr.gameObject.AddComponent<AspectRatioFitter>();
            }
            fitTr.SetSiblingIndex(0);
            fitTr.gameObject.SetActive(true);
            fitArf.aspectRatio = frameAspect;
            fitArf.aspectMode = preserveAspect ? AspectRatioFitter.AspectMode.FitInParent : AspectRatioFitter.AspectMode.None;
            if (!preserveAspect)
            {
                var fitRt = fitTr as RectTransform;
                if (fitRt != null)
                {
                    fitRt.anchorMin = Vector2.zero;
                    fitRt.anchorMax = Vector2.one;
                    fitRt.offsetMin = Vector2.zero;
                    fitRt.offsetMax = Vector2.zero;
                }
            }

            Transform fillTr = fitTr.Find("CovenantOctagonFill");
            Image fillImg = null;
            if (fillTr == null)
            {
                var clipObj = new GameObject("CovenantOctagonFill");
                clipObj.transform.SetParent(fitTr, false);
                var clipRt = clipObj.AddComponent<RectTransform>();
                clipRt.anchorMin = new Vector2(0.206f, 0.122f);
                clipRt.anchorMax = new Vector2(0.794f, 0.888f);
                clipRt.offsetMin = Vector2.zero;
                clipRt.offsetMax = Vector2.zero;
                clipObj.AddComponent<RectMask2D>();
                fillTr = clipObj.transform;

                var artObj = new GameObject("Art");
                artObj.transform.SetParent(clipObj.transform, false);
                var artRt = artObj.AddComponent<RectTransform>();
                artRt.anchorMin = Vector2.zero;
                artRt.anchorMax = Vector2.one;
                artRt.offsetMin = Vector2.zero;
                artRt.offsetMax = Vector2.zero;
                fillImg = artObj.AddComponent<Image>();
                fillImg.preserveAspect = false;
                fillImg.raycastTarget = false;
                var arf = artObj.AddComponent<AspectRatioFitter>();
                arf.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                arf.aspectRatio = frameAspect;
            }
            else
            {
                Transform artTr = fillTr.Find("Art");
                fillImg = artTr != null ? artTr.GetComponent<Image>() : fillTr.GetComponent<Image>();
            }
            fillTr.SetSiblingIndex(0);
            fillTr.gameObject.SetActive(true);
            if (fillImg != null)
            {
                if (artSprite != null)
                {
                    fillImg.sprite = artSprite;
                    fillImg.color = tint;
                    var arf = fillImg.GetComponent<AspectRatioFitter>();
                    if (arf != null && artSprite.rect.height > 0f)
                        arf.aspectRatio = artSprite.rect.width / artSprite.rect.height;
                }
                else
                {
                    fillImg.sprite = null;
                    fillImg.color = new Color(0.26f, 0.24f, 0.20f, 1f) * tint;
                }
            }

            Transform frontTr = fitTr.Find("CovenantFrameFront");
            Image frontImg = frontTr != null ? frontTr.GetComponent<Image>() : null;
            if (frontImg == null)
            {
                var frontObj = new GameObject("CovenantFrameFront");
                frontObj.transform.SetParent(fitTr, false);
                var rt = frontObj.AddComponent<RectTransform>();
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.offsetMin = Vector2.zero;
                rt.offsetMax = Vector2.zero;
                frontImg = frontObj.AddComponent<Image>();
                frontImg.raycastTarget = false;
            }
            frontImg.transform.SetSiblingIndex(1);
            frontImg.gameObject.SetActive(true);
            frontImg.sprite = frameSp != null ? frameSp : GameBootstrapper.GetSpiritCrestSprite();
            frontImg.color = frameSp != null ? tint : new Color(0.96f, 0.78f, 0.34f) * tint;
            frontImg.preserveAspect = false; // CovenantCardFit already enforces exact 1493:2000 aspect!

            hostImg.sprite = null;
            hostImg.color = new Color(1f, 1f, 1f, 0f);
        }

        public static void HideCovenantFrameLayers(Image hostImg)
        {
            if (hostImg == null) return;
            Transform fitTr = hostImg.transform.Find("CovenantCardFit");
            if (fitTr != null) fitTr.gameObject.SetActive(false);
            Transform fillTr = hostImg.transform.Find("CovenantOctagonFill");
            if (fillTr != null) fillTr.gameObject.SetActive(false);
            Transform frontTr = hostImg.transform.Find("CovenantFrameFront");
            if (frontTr != null) frontTr.gameObject.SetActive(false);
        }

        private void UpdateDedicatedCovenantSlot(CardData covenant, bool isMuted, Image covArtImg)
        {
            if (covArtImg == null) return;

            // Mobile: show compact carved obsidian Runic Stone inlay inside frame 67 (zero chains/padlocks); tap opens full card popup!
            if (UILayoutProfile.Current.useRunicCovenantStone)
            {
                HideCovenantFrameLayers(covArtImg);
                var parentImg = covArtImg.transform.parent != null ? covArtImg.transform.parent.GetComponent<Image>() : null;
                if (covenant != null)
                {
                    if (parentImg != null)
                        parentImg.color = isMuted ? new Color(0.72f, 0.68f, 0.80f, 0.88f) : Color.white;

                    Sprite runeSp = MarbleUITheme.GetCovenantRuneSprite(covenant.id);
                    if (runeSp != null)
                    {
                        covArtImg.sprite = runeSp;
                        covArtImg.preserveAspect = true;
                        covArtImg.color = isMuted ? new Color(0.55f, 0.52f, 0.62f, 0.72f) : Color.white;
                        covArtImg.gameObject.SetActive(true);
                    }
                    else
                    {
                        covArtImg.sprite = null;
                        covArtImg.gameObject.SetActive(false);
                    }
                }
                else
                {
                    if (parentImg != null)
                        parentImg.color = new Color(0.88f, 0.90f, 0.95f, 0.86f);
                    covArtImg.sprite = null;
                    covArtImg.gameObject.SetActive(false);
                }
                return;
            }

            var covSocketImg = covArtImg.transform.parent != null ? covArtImg.transform.parent.GetComponent<Image>() : null;
            if (covenant != null)
            {
                if (covSocketImg != null) covSocketImg.color = Color.white;
                covArtImg.gameObject.SetActive(true);
                // Keep black frame & art crisp even when muted; only active VFX/chains turn off when muted!
                ApplyCovenantFrameWithArt(covArtImg, MonsterArtLoader.GetCardSprite(covenant), Color.white, false);
            }
            else
            {
                if (covSocketImg != null) covSocketImg.color = new Color(0.76f, 0.78f, 0.84f, 0.62f);
                HideCovenantFrameLayers(covArtImg);
                covArtImg.sprite = null;
                covArtImg.gameObject.SetActive(false);
            }
        }

        public void ToggleCombatLogDrawer()
        {
            if (combatLogPanelObj == null) return;
            bool nextState = !combatLogPanelObj.activeSelf;
            combatLogPanelObj.SetActive(nextState);
            if (nextState)
            {
                combatLogPanelObj.transform.SetAsLastSibling();
            }
        }

        private static readonly Dictionary<Sprite, Sprite> s_tightLeaderSpriteCache = new Dictionary<Sprite, Sprite>();

        /// <summary>
        /// Tight-crops transparent padding around a circular Leader/Spirit medallion PNG at runtime
        /// (without modifying the source file) so every amulet welds 100% flush inside circular sockets and card frames.
        /// </summary>
        private static Sprite GetTightCroppedLeaderSprite(Sprite src)
        {
            if (src == null || src.texture == null) return src;
            if (s_tightLeaderSpriteCache.TryGetValue(src, out var cached) && cached != null)
                return cached;

            try
            {
                Texture2D tex = src.texture;
                if (!tex.isReadable)
                {
                    s_tightLeaderSpriteCache[src] = src;
                    return src;
                }

                Rect r = src.rect;
                int rx = Mathf.Clamp(Mathf.RoundToInt(r.x), 0, tex.width - 1);
                int ry = Mathf.Clamp(Mathf.RoundToInt(r.y), 0, tex.height - 1);
                int rw = Mathf.Clamp(Mathf.RoundToInt(r.width), 1, tex.width - rx);
                int rh = Mathf.Clamp(Mathf.RoundToInt(r.height), 1, tex.height - ry);

                Color32[] pixels = tex.GetPixels32();
                int texW = tex.width;
                int minX = rw, maxX = -1, minY = rh, maxY = -1;

                for (int y = 0; y < rh; y++)
                {
                    int rowOffset = (ry + y) * texW + rx;
                    for (int x = 0; x < rw; x++)
                    {
                        if (pixels[rowOffset + x].a > 24)
                        {
                            if (x < minX) minX = x;
                            if (x > maxX) maxX = x;
                            if (y < minY) minY = y;
                            if (y > maxY) maxY = y;
                        }
                    }
                }

                if (maxX <= minX || maxY <= minY)
                {
                    s_tightLeaderSpriteCache[src] = src;
                    return src;
                }

                int w = maxX - minX + 1;
                int h = maxY - minY + 1;
                int side = Mathf.Max(w, h);
                float cx = rx + minX + w * 0.5f;
                float cy = ry + minY + h * 0.5f;
                float cropX = Mathf.Clamp(cx - side * 0.5f, 0f, tex.width - side);
                float cropY = Mathf.Clamp(cy - side * 0.5f, 0f, tex.height - side);
                float cropSide = Mathf.Min(side, Mathf.Min(tex.width - cropX, tex.height - cropY));

                Sprite tight = Sprite.Create(tex, new Rect(cropX, cropY, cropSide, cropSide), new Vector2(0.5f, 0.5f), src.pixelsPerUnit);
                s_tightLeaderSpriteCache[src] = tight;
                return tight;
            }
            catch
            {
                s_tightLeaderSpriteCache[src] = src;
                return src;
            }
        }

        private void UpdateSingleLeaderSlot(
            CardData leader,
            CardData covenant,
            bool isPlayer,
            bool isEffectActive,
            Image artImg,
            GameObject emptyGroup,
            Text costTxt,
            Text nameTxt,
            Text tribeTxt,
            Text descTxt,
            CommanderSpiritSlotController spiritCtrl)
        {
            Color catColor = MonsterArtLoader.GetSpiritCategoryColor(leader, isPlayer);
            spiritCtrl?.SetCategoryTheme(leader, isEffectActive);

            if (leader != null)
            {
                if (emptyGroup != null) emptyGroup.SetActive(false);
                if (spiritCtrl != null && spiritCtrl.circularRim != null)
                {
                    spiritCtrl.circularRim.gameObject.SetActive(false);
                }
                if (artImg != null)
                {
                    artImg.gameObject.SetActive(true);
                    Sprite sp = GetTightCroppedLeaderSprite(MonsterArtLoader.GetCardSprite(leader));
                    if (sp != null)
                    {
                        artImg.sprite = sp;
                        artImg.color = Color.white;
                        artImg.preserveAspect = true;
                    }
                    else
                    {
                        artImg.sprite = GameBootstrapper.GetSpiritCrestSprite();
                        artImg.color = Color.Lerp(catColor, Color.white, 0.30f);
                        artImg.preserveAspect = true;
                    }
                }
                if (costTxt != null)
                {
                    if (costTxt.transform.parent != null) costTxt.transform.parent.gameObject.SetActive(true);
                    costTxt.gameObject.SetActive(true);
                    costTxt.text = leader.cost.ToString();
                }
                if (nameTxt != null)
                {
                    string titleStr = MonsterArtLoader.FormatSpiritTitle(leader);
                    if (covenant != null) titleStr += $"\n⚖️ {covenant.name}";
                    nameTxt.text = titleStr;
                    nameTxt.color = Color.Lerp(catColor, Color.white, 0.48f);
                }
                if (tribeTxt != null && spiritCtrl == null)
                {
                    string catIcon = MonsterArtLoader.GetTribeEmoji(leader.tribe);
                    string tribeDisplay = MonsterArtLoader.GetTribeDisplayName(leader.tribe);
                    tribeTxt.text = $"{catIcon} {tribeDisplay.ToUpper()} FACTION";
                }
                if (descTxt != null)
                {
                    descTxt.supportRichText = true;
                    string dStr = string.IsNullOrEmpty(leader.description)
                        ? "Commander Spirit passive aura is active and empowering allied clan monsters."
                        : leader.description;
                    if (covenant != null) dStr += $"\n\n{FormatCovenantRichText(covenant.description)}";
                    descTxt.text = dStr;
                }
            }
            else if (covenant != null && (isPlayer ? playerCovenantCardArt == null : enemyCovenantCardArt == null))
            {
                if (emptyGroup != null) emptyGroup.SetActive(false);
                if (spiritCtrl != null && spiritCtrl.circularRim != null)
                {
                    spiritCtrl.circularRim.gameObject.SetActive(true);
                }
                if (artImg != null)
                {
                    artImg.gameObject.SetActive(true);
                    Sprite sp = MonsterArtLoader.GetCardSprite(covenant) ?? MonsterArtLoader.GetCovenantFrameSprite();
                    artImg.sprite = sp != null ? sp : GameBootstrapper.GetSpiritCrestSprite();
                    artImg.color = sp != null ? Color.white : new Color(0.96f, 0.74f, 0.28f);
                    artImg.preserveAspect = true;
                }
                if (costTxt != null)
                {
                    costTxt.gameObject.SetActive(false);
                    if (costTxt.transform.parent != null) costTxt.transform.parent.gameObject.SetActive(false);
                }
                if (nameTxt != null)
                {
                    nameTxt.text = $"⚖️ {covenant.name}";
                    nameTxt.color = new Color(0.98f, 0.80f, 0.34f);
                }
                if (tribeTxt != null && spiritCtrl == null)
                {
                    tribeTxt.text = "⚖️ ALTAR COVENANT ACTIVE";
                }
                if (descTxt != null)
                {
                    descTxt.supportRichText = true;
                    descTxt.text = FormatCovenantRichText(covenant.description);
                }
            }
            else
            {
                if (emptyGroup != null) emptyGroup.SetActive(true);
                if (spiritCtrl != null && spiritCtrl.circularRim != null)
                {
                    spiritCtrl.circularRim.gameObject.SetActive(true);
                }
                if (artImg != null)
                {
                    artImg.sprite = null;
                    artImg.gameObject.SetActive(false);
                }
                if (costTxt != null)
                {
                    costTxt.gameObject.SetActive(false);
                    if (costTxt.transform.parent != null) costTxt.transform.parent.gameObject.SetActive(false);
                }
                if (nameTxt != null)
                {
                    nameTxt.text = isPlayer ? "ALTAR VACANT" : "NO ENEMY SPIRIT";
                    nameTxt.color = isPlayer ? new Color(0.76f, 0.86f, 0.96f) : new Color(0.88f, 0.68f, 0.70f);
                }
                if (tribeTxt != null && spiritCtrl == null)
                {
                    tribeTxt.text = isPlayer ? "✧ SPIRIT / COVENANT ALTAR" : "✧ ENEMY ALTAR (EMPTY)";
                }
                if (descTxt != null)
                {
                    descTxt.text = isPlayer
                        ? "Drag a Commander Spirit or Altar Covenant card here to activate it."
                        : "Enemy Spirit & Altar Covenant sanctuary.";
                }
            }
        }

        private void OnSharedEnvSlotClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            if (selectedCardForAction != null && selectedCardForAction.cardType == CardType.Environment && gm.isPlayerTurn)
            {
                CardData chosenEnv = selectedCardForAction;
                Vector3 startPos = (playerHandContainer != null) ? playerHandContainer.position : GetCenterArenaWorldPos();
                if (gm.PlayEnvironmentCard(gm.humanPlayer, chosenEnv))
                {
                    LaunchPlayerUtilityCardFlight(chosenEnv, startPos);
                    DeselectHandCards();
                    UpdateUI();
                }
                return;
            }

            CardData envToInspect = gm.activeEnvironmentCard ?? gm.activeEnvironment;
            if (envToInspect != null)
            {
                ShowCardDetails(envToInspect);
                OpenMobileInspectPopup();
            }
        }

        private void OnPlayerLeaderSlotClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null) return;

            if (selectedCardForAction != null && gm.isPlayerTurn)
            {
                if (selectedCardForAction.cardType == CardType.Leader || string.Equals(selectedCardForAction.card_type, "leader", StringComparison.OrdinalIgnoreCase))
                {
                    CardData chosenLeader = selectedCardForAction;
                    Vector3 startPos = (playerHandContainer != null) ? playerHandContainer.position : GetCenterArenaWorldPos();
                    if (gm.PlayLeaderCard(gm.humanPlayer, chosenLeader))
                    {
                        LaunchPlayerUtilityCardFlight(chosenLeader, startPos);
                        playerSpiritController?.TriggerSummonFlare();
                        DeselectHandCards();
                        UpdateUI();
                    }
                    return;
                }
                if (selectedCardForAction.cardType == CardType.Covenant || string.Equals(selectedCardForAction.card_type, "covenant", StringComparison.OrdinalIgnoreCase))
                {
                    CardData chosenCov = selectedCardForAction;
                    Vector3 startPos = (playerHandContainer != null) ? playerHandContainer.position : GetCenterArenaWorldPos();
                    if (gm.PlayCovenantCard(gm.humanPlayer, chosenCov))
                    {
                        LaunchPlayerUtilityCardFlight(chosenCov, startPos);
                        DeselectHandCards();
                        UpdateUI();
                    }
                    return;
                }
            }

            if (gm.humanPlayer.activeLeader != null)
            {
                ShowCardDetails(gm.humanPlayer.activeLeader);
                OpenMobileInspectPopup();
            }
            else if (gm.humanPlayer.activeCovenant != null)
            {
                ShowCardDetails(gm.humanPlayer.activeCovenant);
                OpenMobileInspectPopup();
            }
        }

        private void OnEnemyLeaderSlotClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.aiPlayer == null) return;

            if (gm.aiPlayer.activeLeader != null)
            {
                ShowCardDetails(gm.aiPlayer.activeLeader);
                OpenMobileInspectPopup();
            }
        }

        private void OnPlayerCovenantSlotClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.humanPlayer == null) return;

            if (selectedCardForAction != null && gm.isPlayerTurn && gm.currentPhase == GamePhase.ActionPhase &&
                (selectedCardForAction.cardType == CardType.Covenant || string.Equals(selectedCardForAction.card_type, "covenant", StringComparison.OrdinalIgnoreCase)))
            {
                CardData chosenCov = selectedCardForAction;
                Vector3 startPos = (playerHandContainer != null) ? playerHandContainer.position : GetCenterArenaWorldPos();
                if (gm.PlayCovenantCard(gm.humanPlayer, chosenCov))
                {
                    LaunchPlayerUtilityCardFlight(chosenCov, startPos);
                    DeselectHandCards();
                    UpdateUI();
                }
                return;
            }

            if (gm.humanPlayer.activeCovenant != null)
            {
                ShowCardDetails(gm.humanPlayer.activeCovenant);
                OpenMobileInspectPopup();
            }
        }

        private void OnEnemyCovenantSlotClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.aiPlayer == null) return;

            if (gm.aiPlayer.activeCovenant != null)
            {
                ShowCardDetails(gm.aiPlayer.activeCovenant);
                OpenMobileInspectPopup();
            }
        }

        public void ClearFlightAnimations()
        {
            pendingPlayerDrawnCards.Clear();
            inFlightPlayerDrawCards.Clear();
            knownHumanHandCards.Clear();
            hasSyncedHumanHandOnce = false;
            lastKnownEnemyHandCount = -1;
            pendingEnemyDrawnCount = 0;
            inFlightEnemyDrawCount = 0;
            pendingEnemyBurnCursor = 0;

            for (int i = 0; i < activeFlightVisuals.Count; i++)
            {
                if (activeFlightVisuals[i] != null) Destroy(activeFlightVisuals[i]);
            }
            activeFlightVisuals.Clear();

            if (playerSlotViews != null)
            {
                for (int i = 0; i < playerSlotViews.Length; i++) playerSlotViews[i]?.SetFlightHidden(false);
            }
            if (enemySlotViews != null)
            {
                for (int i = 0; i < enemySlotViews.Length; i++) enemySlotViews[i]?.SetFlightHidden(false);
            }
        }

        public void NotifyCardDrawn(bool isPlayerSide, CardData card)
        {
            if (isPlayerSide && DuoModeManager.Instance != null && DuoModeManager.Instance.isPartnerAtomicAction)
            {
                return; // Never trigger Deck Vault draw-flight VFX for AI Partner's hand!
            }
            if (isPlayerSide)
            {
                if (card != null)
                {
                    pendingPlayerDrawnCards.Add(card);
                    inFlightPlayerDrawCards.Add(card);
                }
            }
            else
            {
                pendingEnemyDrawnCount++;
                inFlightEnemyDrawCount++;
            }
        }

        public void NotifyOldestCardBurned(bool isPlayerSide, CardData burnedCard, CardData incomingCard)
        {
            var gm = GameManager.Instance;
            int maxCap = isPlayerSide
                ? ((gm != null && gm.humanPlayer != null) ? gm.humanPlayer.maxHandSize : PlayerState.DefaultMaxHandSize)
                : ((gm != null && gm.aiPlayer != null) ? gm.aiPlayer.maxHandSize : PlayerState.DefaultMaxHandSize);

            if (isPlayerSide && burnedCard != null)
            {
                if (selectedCardForAction == burnedCard)
                {
                    DeselectHandCards();
                }

                string incomingName = incomingCard != null ? incomingCard.name : "New Card";
                LogCombatMessage($"🔥 Hand full (Max {maxCap})! Burned oldest card [{burnedCard.name}] to draw [{incomingName}].", burnedCard);
            }
            else if (!isPlayerSide)
            {
                LogCombatMessage($"🔥 Enemy hand full (Max {maxCap})! Enemy burned their oldest card.");
            }

            if (!gameObject.activeInHierarchy) return;

            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            Vector3 burnWorldPos;

            if (isPlayerSide)
            {
                burnWorldPos = playerHandContainer != null
                    ? playerHandContainer.TransformPoint(new Vector3(474f, 0f, 0f))
                    : GetCenterArenaWorldPos() + new Vector3(474f, -380f, 0f);

                if (activeDraggingCard != null && activeDraggingCard.cardData == burnedCard)
                {
                    burnWorldPos = activeDraggingCard.transform.position;
                }
                else if (playerHandContainer != null && playerHandContainer.childCount > 0)
                {
                    bool matched = false;
                    for (int i = 0; i < playerHandContainer.childCount; i++)
                    {
                        var child = playerHandContainer.GetChild(i);
                        var drag = child.GetComponent<DraggableCard>();
                        if (drag != null && drag.cardData == burnedCard)
                        {
                            burnWorldPos = child.position;
                            matched = true;
                            break;
                        }
                    }
                    if (!matched)
                    {
                        burnWorldPos = playerHandContainer.GetChild(playerHandContainer.childCount - 1).position;
                    }
                }
            }
            else
            {
                if (enemyHandContainer != null && enemyHandContainer.childCount > 0)
                {
                    int idx = Mathf.Clamp(pendingEnemyBurnCursor, 0, enemyHandContainer.childCount - 1);
                    pendingEnemyBurnCursor++;
                    burnWorldPos = enemyHandContainer.GetChild(idx).position;
                }
                else if (enemyHandContainer != null)
                {
                    burnWorldPos = enemyHandContainer.TransformPoint(new Vector3(-474f, 0f, 0f));
                }
                else
                {
                    burnWorldPos = GetCenterArenaWorldPos() + new Vector3(-474f, 380f, 0f);
                }
            }

            GameObject burnVisual = null;
            if (isPlayerSide && burnedCard != null)
            {
                burnVisual = CreateFlyingCardVisual(burnedCard, false, out _);
            }
            else if (!isPlayerSide)
            {
                burnVisual = CreateFaceDownCardUI(layer, -1);
                var rect = burnVisual.GetComponent<RectTransform>();
                if (rect != null)
                {
                    rect.anchorMin = new Vector2(0.5f, 0.5f);
                    rect.anchorMax = new Vector2(0.5f, 0.5f);
                    rect.pivot = new Vector2(0.5f, 0.5f);
                    rect.sizeDelta = new Vector2(138f, 182f);
                }
                var cg = EnsureCanvasGroup(burnVisual);
                cg.blocksRaycasts = false;
                cg.interactable = false;
                foreach (var g in burnVisual.GetComponentsInChildren<Graphic>(true))
                {
                    if (g != null) g.raycastTarget = false;
                }
                activeFlightVisuals.Add(burnVisual);
            }

            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();

            if (burnVisual != null)
            {
                StartCoroutine(BattleAnimations.AnimateCardIncineration(
                    burnVisual,
                    layer,
                    burnWorldPos,
                    () => activeFlightVisuals.Remove(burnVisual)));
            }

            string floatTag = (isPlayerSide && burnedCard != null)
                ? $"🔥 BURNED #{burnedCard.name}"
                : "🔥 OVERFLOW BURN";
            StartCoroutine(BattleAnimations.AnimateFloatingStatus(
                layer,
                burnWorldPos + new Vector3(0f, isPlayerSide ? 36f : -86f, 0f),
                floatTag,
                new Color(1f, 0.48f, 0.16f)));
        }

        private Vector3 GetDeckOriginWorldPos(bool isPlayerSide)
        {
            if (isPlayerSide)
            {
                if (playerDeckAnchor != null) return playerDeckAnchor.position;
                if (playerHandContainer != null) return playerHandContainer.position + new Vector3(-560f, 0f, 0f);
                return new Vector3(320f, 110f, 0f);
            }
            else
            {
                if (enemyDeckAnchor != null) return enemyDeckAnchor.position;
                if (enemyHandContainer != null) return enemyHandContainer.position + new Vector3(-560f, 0f, 0f);
                return new Vector3(320f, 970f, 0f);
            }
        }

        public Vector3 GetCenterArenaWorldPos()
        {
            if (centerBoardRect != null) return centerBoardRect.position;
            return new Vector3(Screen.width * 0.5f, Screen.height * 0.5f, 0f);
        }

        public Vector3 GetEnvironmentTargetWorldPos()
        {
            if (envSlotButton != null) return envSlotButton.transform.position;
            if (envAltarPanel != null) return envAltarPanel.transform.position;
            return GetCenterArenaWorldPos() + new Vector3(680f, 0f, 0f);
        }

        public Vector3 GetPlayerLeaderTargetWorldPos()
        {
            if (playerLeaderSlotButton != null) return playerLeaderSlotButton.transform.position;
            return GetCenterArenaWorldPos() + new Vector3(680f, -340f, 0f);
        }

        public Vector3 GetEnemyLeaderTargetWorldPos()
        {
            if (enemyLeaderSlotButton != null) return enemyLeaderSlotButton.transform.position;
            return GetCenterArenaWorldPos() + new Vector3(680f, 340f, 0f);
        }

        public Vector3 GetPlayerHandCardWorldPos(CardData card)
        {
            if (playerHandContainer != null && card != null)
            {
                for (int i = 0; i < playerHandContainer.childCount; i++)
                {
                    var child = playerHandContainer.GetChild(i);
                    var drag = child.GetComponent<DraggableCard>();
                    if (drag != null && drag.cardData == card)
                    {
                        return child.position;
                    }
                }
            }
            return playerHandContainer != null ? playerHandContainer.position : GetCenterArenaWorldPos() + new Vector3(0f, -380f, 0f);
        }

        private Vector3 ConsumeTopEnemyHandCardPos()
        {
            if (enemyHandContainer != null)
            {
                for (int i = enemyHandContainer.childCount - 1; i >= 0; i--)
                {
                    var child = enemyHandContainer.GetChild(i);
                    var cg = child.GetComponent<CanvasGroup>();
                    if (cg == null || cg.alpha > 0.5f)
                    {
                        Vector3 pos = child.position;
                        if (cg == null) cg = child.gameObject.AddComponent<CanvasGroup>();
                        cg.alpha = 0f;
                        return pos;
                    }
                }
            }
            return GetDeckOriginWorldPos(false);
        }

        private static CanvasGroup EnsureCanvasGroup(GameObject go)
        {
            if (go == null) return null;
            var cg = go.GetComponent<CanvasGroup>();
            if (cg == null) cg = go.AddComponent<CanvasGroup>();
            return cg;
        }

        private GameObject CreateFlyingCardVisual(CardData card, bool includeCardBackCover, out GameObject backCoverObj)
        {
            backCoverObj = null;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            var cardGo = CreateDynamicCardUI(layer, card);
            var rect = cardGo.GetComponent<RectTransform>();
            if (rect != null)
            {
                rect.anchorMin = new Vector2(0.5f, 0.5f);
                rect.anchorMax = new Vector2(0.5f, 0.5f);
                rect.pivot = new Vector2(0.5f, 0.5f);
                rect.sizeDelta = new Vector2(138f, 182f);
            }
            var cg = EnsureCanvasGroup(cardGo);
            cg.blocksRaycasts = false;
            cg.interactable = false;
            foreach (var g in cardGo.GetComponentsInChildren<Graphic>(true))
            {
                if (g != null) g.raycastTarget = false;
            }

            if (includeCardBackCover)
            {
                backCoverObj = CreateFaceDownCardUI(cardGo.transform, -1);
                backCoverObj.name = "CardBackCover";
                var bRect = backCoverObj.GetComponent<RectTransform>();
                if (bRect != null)
                {
                    bRect.anchorMin = new Vector2(0.5f, 0.5f);
                    bRect.anchorMax = new Vector2(0.5f, 0.5f);
                    bRect.pivot = new Vector2(0.5f, 0.5f);
                    bRect.anchoredPosition = Vector2.zero;
                    bRect.sizeDelta = new Vector2(138f, 182f);
                }
                foreach (var g in backCoverObj.GetComponentsInChildren<Graphic>(true))
                {
                    if (g != null) g.raycastTarget = false;
                }
            }

            activeFlightVisuals.Add(cardGo);
            return cardGo;
        }

        private void ConfigureHandLayout(Transform handContainer)
        {
            if (handContainer == null) return;
            var layout = handContainer.GetComponent<HorizontalLayoutGroup>();
            if (layout != null)
            {
                bool isPlayer = (handContainer == playerHandContainer);
                int n = Mathf.Max(1, handContainer.childCount);
                layout.padding = new RectOffset(0, 0, 0, 0);

                var parentRt = handContainer.parent as RectTransform;
                bool isMobile = UILayoutProfile.IsMobile;
                float outerTrayW = (parentRt != null && parentRt.rect.width > 120f) ? parentRt.rect.width : (isMobile ? 1440f : 995f);
                // Reserve ~46px (PC) / ~48px (Mobile slim frame) total for left & right chamfered moon-silver bevel rims!
                float innerTrayW = Mathf.Max(400f, outerTrayW - (isMobile ? 48f : 46f));

                if (isPlayer)
                {
                    float maxScale = isMobile ? 1.42f : 0.95f;
                    if (n >= 7)
                    {
                        // 7+ cards: 0px spacing + exact auto-fit scale so all 7 cards stay 100% inside the marble tray!
                        layout.spacing = 0f;
                        float fitScale = Mathf.Min(maxScale, innerTrayW / (n * 138f));
                        handContainer.localScale = Vector3.one * fitScale;
                    }
                    else
                    {
                        float targetScale = Mathf.Min(maxScale, innerTrayW / Mathf.Max(1f, n * 138f));
                        handContainer.localScale = Vector3.one * targetScale;
                        float availLocalW = innerTrayW / targetScale;
                        float fitSpacing = n > 1 ? (availLocalW - n * 138f) / (n - 1) : 8f;
                        layout.spacing = Mathf.Clamp(fitSpacing, 0f, isMobile ? 8f : 8f);
                    }
                    var hcRt = handContainer as RectTransform;
                    if (hcRt != null) hcRt.anchoredPosition = Vector2.zero;
                }
                else
                {
                    float enemyMaxScale = isMobile ? 0.76f : 0.95f;
                    if (n >= 7)
                    {
                        layout.spacing = 0f;
                        float fitScale = Mathf.Min(enemyMaxScale, innerTrayW / (n * 138f));
                        handContainer.localScale = Vector3.one * fitScale;
                    }
                    else
                    {
                        float targetScale = Mathf.Min(enemyMaxScale, innerTrayW / Mathf.Max(1f, n * 138f));
                        handContainer.localScale = Vector3.one * targetScale;
                        float availLocalW = innerTrayW / targetScale;
                        float fitSpacing = n > 1 ? (availLocalW - n * 138f) / (n - 1) : 8f;
                        layout.spacing = Mathf.Clamp(fitSpacing, 0f, 8f);
                    }
                }
                // Player hand stacks cleanly to the RIGHT (Conveyor Belt: Deck on Left -> Newest Left -> Oldest Far-Right beside Altar!)
                layout.childAlignment = isPlayer ? TextAnchor.MiddleRight : TextAnchor.MiddleCenter;
                layout.childControlWidth = false;
                layout.childControlHeight = false;
                layout.childForceExpandWidth = false;
                layout.childForceExpandHeight = false;
            }
        }

        [NonSerialized] private bool lastRenderedHandSimMode = false;

        private void RefreshPlayerHand()
        {
            if (DuoModeManager.Instance != null && DuoModeManager.Instance.isPartnerAtomicAction) return;
            var gm = GameManager.Instance;
            if (gm == null || playerHandContainer == null) return;

            bool peekPartner = isPeekingPartnerHand
                && gm.isDuoMode
                && DuoModeManager.Instance != null
                && DuoModeManager.Instance.PartnerSeat != null;
            var displayHand = peekPartner ? DuoModeManager.Instance.PartnerSeat.hand : gm.humanPlayer.hand;

            // Fast-path: if the player's hand cards & effective costs haven't changed at all (e.g., during Enemy turn
            // when AIOpponent calls UpdateUI() repeatedly), NEVER destroy & recreate the hand UI!
            // Rebuilding identical hand cards resets VisualRoot to y=0 and causes hovered cards to shudder/jitter.
            if (!peekPartner && !gm.isCoachReplayMode && activeDraggingCard == null
                && !suppressNextHandDrawFlight && hasSyncedHumanHandOnce
                && pendingPlayerDrawnCards.Count == 0 && inFlightPlayerDrawCards.Count == 0
                && lastRenderedHandSimMode == gm.isSimulatorMode
                && displayHand != null && playerHandContainer.childCount == displayHand.Count)
            {
                bool handIdentical = true;
                for (int i = 0; i < displayHand.Count; i++)
                {
                    var card = displayHand[displayHand.Count - 1 - i];
                    var drag = playerHandContainer.GetChild(i)?.GetComponent<DraggableCard>();
                    if (drag == null || drag.cardData != card)
                    {
                        handIdentical = false;
                        break;
                    }
                    int effCost = gm.humanPlayer != null ? gm.humanPlayer.GetEffectiveCardCost(card) : card.cost;
                    if (drag.renderedEffectiveCost != effCost)
                    {
                        handIdentical = false;
                        break;
                    }
                }
                if (handIdentical)
                {
                    for (int i = 0; i < playerHandContainer.childCount; i++)
                    {
                        var drag = playerHandContainer.GetChild(i)?.GetComponent<DraggableCard>();
                        if (drag != null)
                        {
                            drag.SetSelected(selectedCardForAction != null && selectedCardForAction == drag.cardData);
                        }
                    }
                    RefreshHandBurnRiskVisuals();
                    return;
                }
            }

            lastRenderedHandSimMode = gm.isSimulatorMode;
            HandRenderGeneration++;

            if (activeDraggingCard != null)
            {
                if (!gm.CanHumanTakeAction
                    || gm.humanPlayer.hand == null || !gm.humanPlayer.hand.Contains(activeDraggingCard.cardData))
                {
                    Destroy(activeDraggingCard.gameObject);
                    activeDraggingCard = null;
                }
            }

            for (int c = playerHandContainer.childCount - 1; c >= 0; c--)
            {
                var child = playerHandContainer.GetChild(c);
                child.SetParent(null, false);
                Destroy(child.gameObject);
            }

            ConfigureHandLayout(playerHandContainer);

            var mainCanvas = GetComponentInParent<Canvas>();
            var createdItems = new List<GameObject>();
            var createdCards = new List<CardData>();

            if (!peekPartner)
            {
                if (suppressNextHandDrawFlight)
                {
                    suppressNextHandDrawFlight = false;
                    knownHumanHandCards.Clear();
                    if (gm.humanPlayer.hand != null)
                    {
                        for (int hi = 0; hi < gm.humanPlayer.hand.Count; hi++)
                            if (gm.humanPlayer.hand[hi] != null) knownHumanHandCards.Add(gm.humanPlayer.hand[hi]);
                    }
                    hasSyncedHumanHandOnce = true;
                }
                else
                {
                    // Universal Draw-Flight Catch-All: ANY card entering the player's hand from ANY effect
                    // (passive, active skill, spell, tutor, copy, steal, grave-to-hand, covenant, leader)
                    // automatically flies out of the Deck Vault button identically to a normal draw — zero sudden pop-ins!
                    if (hasSyncedHumanHandOnce && IsBattleScreenVisible && !gm.isCoachReplayMode && gm.humanPlayer.hand != null)
                    {
                        for (int hi = 0; hi < gm.humanPlayer.hand.Count; hi++)
                        {
                            var hc = gm.humanPlayer.hand[hi];
                            if (hc != null && !knownHumanHandCards.Contains(hc) &&
                                !inFlightPlayerDrawCards.Contains(hc) && !pendingPlayerDrawnCards.Contains(hc))
                            {
                                pendingPlayerDrawnCards.Add(hc);
                                inFlightPlayerDrawCards.Add(hc);
                            }
                        }
                    }
                    knownHumanHandCards.Clear();
                    if (gm.humanPlayer.hand != null)
                    {
                        for (int hi = 0; hi < gm.humanPlayer.hand.Count; hi++)
                        {
                            if (gm.humanPlayer.hand[hi] != null) knownHumanHandCards.Add(gm.humanPlayer.hand[hi]);
                        }
                    }
                    hasSyncedHumanHandOnce = true;
                }
            }

            // Display Right-to-Left Conveyor Belt: Newest card (hand[Count-1]) enters on FAR LEFT beside Deck Vault,
            // pushing older cards toward FAR RIGHT where oldest card (hand[0]) sits beside the Sacrifice Altar & burns on 7/7 overflow!
            if (displayHand != null)
            {
                for (int hi = displayHand.Count - 1; hi >= 0; hi--)
                {
                    var card = displayHand[hi];
                    var cardObj = CreateDynamicCardUI(playerHandContainer, card);
                    var cg = EnsureCanvasGroup(cardObj);
                    if (!peekPartner && !gm.isCoachReplayMode && inFlightPlayerDrawCards.Contains(card))
                    {
                        cg.alpha = 0f;
                    }
                    else
                    {
                        cg.alpha = 1f;
                    }

                    if (peekPartner || gm.isCoachReplayMode)
                    {
                        AttachCoachInspectClick(cardObj, card);
                    }
                    else
                    {
                        var draggable = cardObj.AddComponent<DraggableCard>();
                        draggable.Setup(card, mainCanvas);
                        draggable.renderedEffectiveCost = gm.humanPlayer != null ? gm.humanPlayer.GetEffectiveCardCost(card) : card.cost;
                        if (gm.isSimulatorMode && CardSimulatorManager.Instance != null)
                        {
                            CardSimulatorManager.Instance.AttachHandCardQAButtons(cardObj, card);
                        }
                        if (selectedCardForAction != null && selectedCardForAction == card)
                        {
                            draggable.SetSelected(true);
                        }
                    }
                    createdItems.Add(cardObj);
                    createdCards.Add(card);
                }
            }

            ConfigureHandLayout(playerHandContainer);
            RefreshHandBurnRiskVisuals();
            Canvas.ForceUpdateCanvases();
            LayoutRebuilder.ForceRebuildLayoutImmediate(playerHandContainer as RectTransform);

            if (!peekPartner && pendingPlayerDrawnCards.Count > 0)
            {
                bool isOpeningBatch = pendingPlayerDrawnCards.Count >= 3;
                float initialDelay = isOpeningBatch ? 0.32f : 0f;
                float stagger = isOpeningBatch ? 0.24f : 0.14f;
                float flightDur = isOpeningBatch ? 0.72f : 0.56f;

                var claimedIndices = new HashSet<int>();
                for (int d = 0; d < pendingPlayerDrawnCards.Count; d++)
                {
                    var drawnCard = pendingPlayerDrawnCards[d];
                    GameObject targetSeat = null;
                    // Claim seats cleanly left-to-right so opening hands deal in neat visual order!
                    for (int k = 0; k < createdCards.Count; k++)
                    {
                        if (!claimedIndices.Contains(k) && createdCards[k] == drawnCard)
                        {
                            claimedIndices.Add(k);
                            targetSeat = createdItems[k];
                            break;
                        }
                    }

                    Vector3 fallbackPos = targetSeat != null ? targetSeat.transform.position : playerHandContainer.position;
                    StartCoroutine(AnimatePlayerDrawCardRoutine(drawnCard, targetSeat, fallbackPos, initialDelay + d * stagger, flightDur));
                }
                pendingPlayerDrawnCards.Clear();
            }
        }

        private System.Collections.IEnumerator AnimatePlayerDrawCardRoutine(CardData card, GameObject targetSeat, Vector3 fallbackPos, float delay, float duration = 0.48f)
        {
            if (delay > 0f) yield return new WaitForSeconds(delay);

            var flyingVisual = CreateFlyingCardVisual(card, false, out _);
            Vector3 startPos = GetDeckOriginWorldPos(true);
            deckVaultController?.TriggerDrawBurst(false);

            float playerHandScale = (playerHandContainer != null) ? playerHandContainer.localScale.x : (UILayoutProfile.IsMobile ? 1.42f : 0.95f);

            yield return BattleAnimations.AnimateDrawFlight(
                flyingVisual,
                startPos,
                targetSeat != null ? targetSeat.transform : null,
                fallbackPos,
                duration,
                0f,
                -11f,
                () =>
                {
                    inFlightPlayerDrawCards.Remove(card);
                    if (targetSeat != null)
                    {
                        var cg = targetSeat.GetComponent<CanvasGroup>();
                        if (cg != null) cg.alpha = 1f;
                    }
                    else if (playerHandContainer != null)
                    {
                        for (int i = 0; i < playerHandContainer.childCount; i++)
                        {
                            var child = playerHandContainer.GetChild(i);
                            var drag = child.GetComponent<DraggableCard>();
                            if (drag != null && drag.cardData == card)
                            {
                                var cg = child.GetComponent<CanvasGroup>();
                                if (cg != null) cg.alpha = 1f;
                            }
                        }
                    }
                },
                playerHandScale);
        }

        private void RefreshEnemyHand()
        {
            var gm = GameManager.Instance;
            if (gm == null || enemyHandContainer == null) return;

            pendingEnemyBurnCursor = 0;

            for (int c = enemyHandContainer.childCount - 1; c >= 0; c--)
            {
                var child = enemyHandContainer.GetChild(c);
                child.SetParent(null, false);
                Destroy(child.gameObject);
            }

            if (enemyHandCountText != null && enemyHandCountText.gameObject.activeSelf)
            {
                enemyHandCountText.gameObject.SetActive(false);
            }

            if (gm.isSimulatorMode)
            {
                return;
            }

            ConfigureHandLayout(enemyHandContainer);
            int handCount = gm.aiPlayer.hand.Count;

            if (gm.isCoachReplayMode)
            {
                for (int i = 0; i < handCount; i++)
                {
                    var card = gm.aiPlayer.hand[i];
                    if (card == null) continue;
                    var faceUpObj = CreateDynamicCardUI(enemyHandContainer, card);
                    AttachCoachInspectClick(faceUpObj, card);
                }
                pendingEnemyDrawnCount = 0;
                inFlightEnemyDrawCount = 0;
                Canvas.ForceUpdateCanvases();
                LayoutRebuilder.ForceRebuildLayoutImmediate(enemyHandContainer as RectTransform);
                return;
            }

            var createdBacks = new List<GameObject>();
            for (int i = 0; i < handCount; i++)
            {
                var backGo = CreateFaceDownCardUI(enemyHandContainer, i);
                backGo.GetComponent<CanvasGroup>(); // Ensure ready if added below
                createdBacks.Add(backGo);
            }

            if (lastKnownEnemyHandCount >= 0 && IsBattleScreenVisible && handCount > lastKnownEnemyHandCount && pendingEnemyDrawnCount == 0)
            {
                int newlyAdded = handCount - lastKnownEnemyHandCount;
                pendingEnemyDrawnCount += newlyAdded;
                inFlightEnemyDrawCount += newlyAdded;
            }
            lastKnownEnemyHandCount = handCount;

            inFlightEnemyDrawCount = Mathf.Clamp(inFlightEnemyDrawCount, 0, handCount);
            int firstHiddenIdx = handCount - inFlightEnemyDrawCount;
            for (int i = firstHiddenIdx; i < handCount; i++)
            {
                var cg = EnsureCanvasGroup(createdBacks[i]);
                cg.alpha = 0f;
            }

            ConfigureHandLayout(enemyHandContainer);
            Canvas.ForceUpdateCanvases();
            LayoutRebuilder.ForceRebuildLayoutImmediate(enemyHandContainer as RectTransform);

            if (pendingEnemyDrawnCount > 0)
            {
                int toAnimate = Mathf.Min(pendingEnemyDrawnCount, handCount);
                pendingEnemyDrawnCount = 0;
                bool isOpeningBatch = toAnimate >= 3;
                float initialDelay = isOpeningBatch ? 0.32f : 0f;
                float stagger = isOpeningBatch ? 0.24f : 0.14f;
                float flightDur = isOpeningBatch ? 0.72f : 0.54f;

                int startIdx = handCount - toAnimate;
                for (int k = 0; k < toAnimate; k++)
                {
                    var seat = createdBacks[startIdx + k];
                    Vector3 fallbackPos = seat.transform.position;
                    StartCoroutine(AnimateEnemyDrawCardRoutine(seat, fallbackPos, initialDelay + k * stagger, flightDur));
                }
            }
        }

        private System.Collections.IEnumerator AnimateEnemyDrawCardRoutine(GameObject targetSeat, Vector3 fallbackPos, float delay, float duration = 0.44f)
        {
            if (delay > 0f) yield return new WaitForSeconds(delay);

            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            var flyingVisual = CreateFaceDownCardUI(layer, -1);
            var rect = flyingVisual.GetComponent<RectTransform>();
            if (rect != null)
            {
                rect.anchorMin = new Vector2(0.5f, 0.5f);
                rect.anchorMax = new Vector2(0.5f, 0.5f);
                rect.pivot = new Vector2(0.5f, 0.5f);
                rect.sizeDelta = new Vector2(138f, 182f);
            }
            foreach (var g in flyingVisual.GetComponentsInChildren<Graphic>(true))
            {
                if (g != null) g.raycastTarget = false;
            }
            activeFlightVisuals.Add(flyingVisual);

            Vector3 startPos = GetDeckOriginWorldPos(false);
            enemyDeckVaultController?.TriggerDrawBurst(false);

            float enemyHandScale = (enemyHandContainer != null) ? enemyHandContainer.localScale.x : (UILayoutProfile.IsMobile ? 0.76f : 0.95f);

            yield return BattleAnimations.AnimateDrawFlight(
                flyingVisual,
                startPos,
                targetSeat != null ? targetSeat.transform : null,
                fallbackPos,
                duration,
                0f,
                8f,
                () =>
                {
                    inFlightEnemyDrawCount = Mathf.Max(0, inFlightEnemyDrawCount - 1);
                    if (targetSeat != null)
                    {
                        var cg = targetSeat.GetComponent<CanvasGroup>();
                        if (cg != null) cg.alpha = 1f;
                    }
                    else if (enemyHandContainer != null)
                    {
                        int visibleTargetCount = Mathf.Max(0, enemyHandContainer.childCount - inFlightEnemyDrawCount);
                        for (int i = 0; i < visibleTargetCount; i++)
                        {
                            var cg = enemyHandContainer.GetChild(i).GetComponent<CanvasGroup>();
                            if (cg != null) cg.alpha = 1f;
                        }
                    }
                },
                enemyHandScale);
        }

        public System.Collections.IEnumerator AnimateEnemyCardSacrificeRoutine()
        {
            Vector3 startPos = ConsumeTopEnemyHandCardPos();
            Vector3 targetPos = (enemyGraveyardAnchor != null)
                ? enemyGraveyardAnchor.position
                : (enemyPowerAnchor != null ? enemyPowerAnchor.position : GetDeckOriginWorldPos(false));
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;

            var visual = CreateFaceDownCardUI(layer, -1);
            var rect = visual.GetComponent<RectTransform>();
            if (rect != null)
            {
                rect.anchorMin = new Vector2(0.5f, 0.5f);
                rect.anchorMax = new Vector2(0.5f, 0.5f);
                rect.pivot = new Vector2(0.5f, 0.5f);
                rect.sizeDelta = new Vector2(138f, 182f);
            }
            foreach (var g in visual.GetComponentsInChildren<Graphic>(true))
            {
                if (g != null) g.raycastTarget = false;
            }
            activeFlightVisuals.Add(visual);

            enemySacrificeAltarFireVfx?.TriggerAltarBurnSurge(2.0f);

            StartCoroutine(BattleAnimations.AnimateBoardCardFlight(
                visual, startPos, targetPos, 0.34f, 0.94f, 0.38f, -20f, null, 0.14f, () => activeFlightVisuals.Remove(visual)));

            StartCoroutine(BattleAnimations.AnimateFloatingStatus(
                layer,
                targetPos + new Vector3(0f, -36f, 0f),
                "+1 Aether  +1 Mana",
                new Color(1.0f, 0.64f, 0.24f)));

            yield return new WaitForSeconds(0.50f);
        }

        public System.Collections.IEnumerator AnimateEnemyCardPlayRoutine(CardData card, Vector3 targetWorldPos, float duration = 0.50f, float fadeOutAfter = 0.08f, float endScale = -1f)
        {
            if (card == null) yield break;

            // Auto-display every card the opponent plays in the Left-Wing Card Inspector so the player always sees what hit them!
            ShowCardDetails(card);

            float startSc = (enemyHandContainer != null) ? enemyHandContainer.localScale.x : (UILayoutProfile.IsMobile ? 0.76f : 0.95f);
            float resolvedEndSc = (endScale > 0f) ? endScale : (UILayoutProfile.IsMobile ? 1.60f : 0.94f);
            Vector3 startPos = ConsumeTopEnemyHandCardPos();
            var visual = CreateFlyingCardVisual(card, true, out GameObject backCover);
            yield return BattleAnimations.AnimateBoardCardFlight(
                visual, startPos, targetWorldPos, duration, startSc, resolvedEndSc, -32f, backCover, fadeOutAfter, null);
        }

        public void LaunchPlayerUtilityCardFlight(CardData card, Vector3 startWorldPos)
        {
            if (card == null) return;

            Vector3 targetPos;
            float endScale = 1.0f;
            float fadeAfter = 0.14f;
            float dur = 0.40f;

            if (card.cardType == CardType.Spell)
            {
                targetPos = GetCenterArenaWorldPos();
                endScale = 1.10f;
                fadeAfter = 0.20f;
            }
            else if (card.cardType == CardType.Environment)
            {
                targetPos = GetEnvironmentTargetWorldPos();
                endScale = 0.90f;
                fadeAfter = 0.10f;
                dur = 0.44f;
            }
            else if (card.cardType == CardType.Leader)
            {
                targetPos = GetPlayerLeaderTargetWorldPos();
                endScale = 0.85f;
                fadeAfter = 0.12f;
                dur = 0.42f;
            }
            else if (card.cardType == CardType.Covenant || string.Equals(card.card_type, "covenant", StringComparison.OrdinalIgnoreCase))
            {
                targetPos = (playerCovenantSlotButton != null)
                    ? playerCovenantSlotButton.transform.position
                    : GetPlayerLeaderTargetWorldPos();
                endScale = 0.86f;
                fadeAfter = 0.10f;
                dur = 0.44f;
            }
            else
            {
                return;
            }

            Transform settleTarget = null;
            if (card.cardType == CardType.Environment && envAltarPanel != null) settleTarget = envAltarPanel.transform;
            else if (card.cardType == CardType.Covenant && playerCovenantSlotButton != null) settleTarget = playerCovenantSlotButton.transform;

            float handSc = (playerHandContainer != null) ? playerHandContainer.localScale.x : (UILayoutProfile.IsMobile ? 1.42f : 0.95f);
            var visual = CreateFlyingCardVisual(card, false, out _);
            StartCoroutine(BattleAnimations.AnimateBoardCardFlight(
                visual, startWorldPos, targetPos, dur, handSc, endScale, 36f, null, fadeAfter, () =>
                {
                    if (settleTarget != null)
                        StartCoroutine(BattleAnimations.AnimateCardSettle(settleTarget, 0.16f));
                }));
        }

        public void LaunchSacrificeFlight(CardData card, Vector3 startWorldPos)
        {
            if (card == null) return;
            Vector3 targetPos = (playerGraveyardAnchor != null)
                ? playerGraveyardAnchor.position
                : (playerPowerAnchor != null ? playerPowerAnchor.position : GetDeckOriginWorldPos(true));
            var visual = CreateFlyingCardVisual(card, false, out _);
            StartCoroutine(BattleAnimations.AnimateBoardCardFlight(
                visual, startWorldPos, targetPos, 0.34f, 0.94f, 0.38f, 20f, null, 0.14f, null));

            Transform fxLayer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            StartCoroutine(BattleAnimations.AnimateFloatingStatus(
                fxLayer,
                targetPos + new Vector3(0f, 36f, 0f),
                "+1 Aether  +1 Mana",
                new Color(1.0f, 0.64f, 0.24f)));
        }

        private System.Collections.IEnumerator LaunchMonsterLandingFlight(CardData card, int slotIndex, Vector3 startWorldPos, float duration)
        {
            var slotView = (playerSlotViews != null && slotIndex >= 0 && slotIndex < playerSlotViews.Length)
                ? playerSlotViews[slotIndex]
                : null;
            Vector3 targetPos = (slotView != null) ? slotView.transform.position : GetCenterArenaWorldPos();

            float startSc = (playerHandContainer != null) ? playerHandContainer.localScale.x : (UILayoutProfile.IsMobile ? 1.42f : 0.95f);
            float endSc = (slotView != null) ? slotView.transform.localScale.x : (UILayoutProfile.IsMobile ? 1.60f : 0.94f);

            var visual = CreateFlyingCardVisual(card, false, out _);
            yield return BattleAnimations.AnimateBoardCardFlight(
                visual,
                startWorldPos,
                targetPos,
                duration,
                startSc,
                endSc,
                32f,
                null,
                0f,
                () =>
                {
                    if (slotView != null)
                    {
                        slotView.SetFlightHidden(false);
                    }
                });
        }

        private GameObject CreateFaceDownCardUI(Transform parent, int index)
        {
            var cardRootObj = GameBootstrapper.CreatePanel(parent, $"EnemyCardBack_{index}", new Color(0f, 0f, 0f, 0.005f),
                new Vector2(0, 0.5f), new Vector2(0, 0.5f), Vector2.zero, new Vector2(138, 182));

            var layoutElem = cardRootObj.AddComponent<LayoutElement>();
            layoutElem.preferredWidth = 138;
            layoutElem.preferredHeight = 182;
            layoutElem.minWidth = 138;
            layoutElem.minHeight = 182;

            var cardObj = GameBootstrapper.CreatePanel(cardRootObj.transform, "VisualRoot", new Color(0.08f, 0.06f, 0.10f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(138, 182));
            var cardImg = cardObj.GetComponent<Image>();
            cardImg.raycastTarget = false;

            Sprite backSprite = MonsterArtLoader.GetCardBackSprite();
            if (backSprite != null)
            {
                cardImg.sprite = backSprite;
                cardImg.color = Color.white;
                cardImg.preserveAspect = false;
            }
            else
            {
                cardImg.color = new Color(0.12f, 0.08f, 0.16f, 1f);
                var glyph = GameBootstrapper.CreateText(cardObj.transform, "BackGlyph", "❖", 32,
                    new Color(0.65f, 0.70f, 0.78f, 0.5f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(80, 80));
                glyph.raycastTarget = false;
            }

            return cardRootObj;
        }

        public GameObject CreateDynamicCardUI(Transform parent, CardData card)
        {
            Color elemColor = MonsterArtLoader.GetElementColor(card.element);

            Color cardBgColor = card.cardType switch
            {
                CardType.Spell => new Color(0f, 0f, 0f, 0f),
                CardType.Environment => new Color(0.06f, 0.12f, 0.16f, 0.98f),
                CardType.Leader => new Color(0f, 0f, 0f, 0f),
                CardType.Covenant => new Color(0f, 0f, 0f, 0f),
                CardType.Monster => new Color(0f, 0f, 0f, 0f),
                _ => new Color(0.09f, 0.10f, 0.15f, 0.98f)
            };

            var cardRootObj = GameBootstrapper.CreatePanel(parent, $"Card_{card.name}", new Color(0f, 0f, 0f, 0.005f),
                new Vector2(0, 0.5f), new Vector2(0, 0.5f), Vector2.zero, new Vector2(138, 182));

            var layoutElem = cardRootObj.AddComponent<LayoutElement>();
            layoutElem.preferredWidth = 138;
            layoutElem.preferredHeight = 182;
            layoutElem.minWidth = 138;
            layoutElem.minHeight = 182;

            var cardObj = GameBootstrapper.CreatePanel(cardRootObj.transform, "VisualRoot", cardBgColor,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(138, 182));
            cardObj.GetComponent<Image>().raycastTarget = false;

            // Zero procedural card outlines across ALL card types (Monsters, Spells, Leaders, Covenants, Environments)
            var outline = cardObj.AddComponent<Outline>();
            outline.effectColor = Color.clear;
            outline.effectDistance = Vector2.zero;
            outline.enabled = false;

            Sprite customArt = MonsterArtLoader.GetCardSprite(card);

            if (card.cardType == CardType.Monster)
            {
                var artObj = new GameObject("CardArt");
                artObj.transform.SetParent(cardObj.transform, false);
                var rectArt = artObj.AddComponent<RectTransform>();
                // Inset cleanly behind the slim 4.19%/3.39% rounded frame rails so sharp corners never poke outside
                rectArt.anchorMin = new Vector2(0.036f, 0.029f);
                rectArt.anchorMax = new Vector2(0.964f, 0.971f);
                rectArt.offsetMin = Vector2.zero;
                rectArt.offsetMax = Vector2.zero;
                var artImg = artObj.AddComponent<Image>();
                if (customArt != null)
                {
                    artImg.sprite = customArt;
                    artImg.color = Color.white;
                    if (MonsterArtLoader.HasStandby25DAssets(card))
                    {
                        var handStandby = artObj.AddComponent<MonsterStandbyAnimator>();
                        handStandby.Configure(card, false);
                    }
                }
                else
                {
                    artImg.sprite = null;
                    artImg.color = MonsterArtLoader.GetEnvironmentAtmosphereColor(card.element);
                }
                Material handRoundClipMat = MonsterArtLoader.GetRoundedCardClipMaterial();
                if (handRoundClipMat != null) artImg.material = handRoundClipMat;
                artImg.raycastTarget = false;

                if (customArt == null)
                {
                    var nameBg = GameBootstrapper.CreatePanel(cardObj.transform, "MonsterNameBg", new Color(0.04f, 0.05f, 0.09f, 0.72f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f), new Vector2(106f, 54f));
                    nameBg.GetComponent<Image>().raycastTarget = false;

                    var idCenterTxt = GameBootstrapper.CreateText(nameBg.transform, "MonsterIdCenter", card.name, 12,
                        Color.Lerp(elemColor, Color.white, 0.45f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(98f, 48f));
                    idCenterTxt.fontStyle = FontStyle.Bold;
                    idCenterTxt.resizeTextForBestFit = true;
                    idCenterTxt.resizeTextMinSize = 8;
                    idCenterTxt.resizeTextMaxSize = 12;
                    idCenterTxt.horizontalOverflow = HorizontalWrapMode.Wrap;
                    idCenterTxt.verticalOverflow = VerticalWrapMode.Truncate;
                    idCenterTxt.raycastTarget = false;
                    GameBootstrapper.AddTextShadow(idCenterTxt);

                    string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
                    string tribeEmoji = MonsterArtLoader.GetTribeEmoji(card.tribe);
                    var tierBadgeTxt = GameBootstrapper.CreateText(cardObj.transform, "TierBadge", $"{elemEmoji}{tribeEmoji} T{Mathf.Max(1, card.tier_num)}", 10,
                        new Color(0.92f, 0.94f, 0.98f), TextAnchor.MiddleCenter, new Vector2(0, -30), new Vector2(100, 18));
                    tierBadgeTxt.fontStyle = FontStyle.Bold;
                    tierBadgeTxt.resizeTextForBestFit = true;
                    tierBadgeTxt.resizeTextMinSize = 7;
                    tierBadgeTxt.resizeTextMaxSize = 10;
                    tierBadgeTxt.verticalOverflow = VerticalWrapMode.Truncate;
                    tierBadgeTxt.raycastTarget = false;
                    GameBootstrapper.AddTextShadow(tierBadgeTxt);
                }

                // Classic Hand-Crafted Frame Overlay
                var frameObj = new GameObject("FrameOverlay");
                frameObj.transform.SetParent(cardObj.transform, false);
                var rectFrame = frameObj.AddComponent<RectTransform>();
                rectFrame.anchorMin = Vector2.zero;
                rectFrame.anchorMax = Vector2.one;
                rectFrame.sizeDelta = Vector2.zero;
                rectFrame.anchoredPosition = Vector2.zero;
                var frameImg = frameObj.AddComponent<Image>();
                Sprite frameSprite = MonsterArtLoader.GetCardFrameOverlaySprite(card.element);
                if (frameSprite != null)
                {
                    frameImg.sprite = frameSprite;
                    frameImg.color = Color.white;
                    frameImg.preserveAspect = false;
                }
                if (handRoundClipMat != null) frameImg.material = handRoundClipMat;
                frameImg.raycastTarget = false;

                // Top-Left Clan / Tribe Emblem Badge (mounted flush inside the new slim frame's circular Top-Left socket)
                Sprite clanSprite = MonsterArtLoader.GetClanEmblemSprite(card.tribe);
                if (clanSprite != null)
                {
                    var clanObj = new GameObject("ClanEmblemBadge");
                    clanObj.transform.SetParent(cardObj.transform, false);
                    var rectClan = clanObj.AddComponent<RectTransform>();
                    rectClan.anchorMin = new Vector2(0f, 1f);
                    rectClan.anchorMax = new Vector2(0f, 1f);
                    rectClan.sizeDelta = new Vector2(27.5f, 27.5f);
                    rectClan.anchoredPosition = new Vector2(17.5f, -18.8f);
                    var clanImg = clanObj.AddComponent<Image>();
                    clanImg.sprite = clanSprite;
                    clanImg.color = Color.white;
                    clanImg.preserveAspect = true;
                    clanImg.raycastTarget = false;
                }

                // Top-Center Summon Cost Number (Exact normalized socket center on all 11 NEW 1790x2240 element frames)
                var gmHand = GameManager.Instance;
                int effHandCost = (gmHand != null && gmHand.humanPlayer != null) ? gmHand.humanPlayer.GetEffectiveCardCost(card) : card.cost;
                Color costNumCol = effHandCost < card.cost ? new Color(0.45f, 1f, 0.55f) : new Color(0.95f, 0.97f, 1f);
                var txtCost = GameBootstrapper.CreateText(cardObj.transform, "CostText", effHandCost.ToString(), 16,
                    costNumCol, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(34, 26));
                txtCost.rectTransform.anchorMin = new Vector2(0.500f, 0.929f);
                txtCost.rectTransform.anchorMax = new Vector2(0.500f, 0.929f);
                txtCost.rectTransform.anchoredPosition = Vector2.zero;
                CardNumeralStyler.StyleCardNumeral(txtCost, CardNumeralStyler.SlotKind.CostMedallion);

                // Bottom-Left ATK Number (Exact measured circular socket center on NEW 1790x2240 frames: x=0.089, y=0.072)
                var txtAtk = GameBootstrapper.CreateText(cardObj.transform, "AtkText", card.atk.ToString(), 17,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32, 24));
                txtAtk.rectTransform.anchorMin = new Vector2(0.089f, 0.072f);
                txtAtk.rectTransform.anchorMax = new Vector2(0.089f, 0.072f);
                txtAtk.rectTransform.anchoredPosition = Vector2.zero;
                CardNumeralStyler.StyleCardNumeral(txtAtk, CardNumeralStyler.SlotKind.StatSocket);

                // Bottom-Right DEF Number (Exact measured circular socket center on NEW 1790x2240 frames: x=0.911, y=0.072)
                var txtDef = GameBootstrapper.CreateText(cardObj.transform, "DefText", card.def.ToString(), 17,
                    Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32, 24));
                txtDef.rectTransform.anchorMin = new Vector2(0.911f, 0.072f);
                txtDef.rectTransform.anchorMax = new Vector2(0.911f, 0.072f);
                txtDef.rectTransform.anchoredPosition = Vector2.zero;
                CardNumeralStyler.StyleCardNumeral(txtDef, CardNumeralStyler.SlotKind.StatSocket);
            }
            else if (card.cardType == CardType.Spell)
            {
                Sprite scrollSprite = MonsterArtLoader.GetSpellScrollSprite(card);
                var cardImg = cardObj.GetComponent<Image>();

                if (scrollSprite != null && cardImg != null)
                {
                    // Compensate for scroll PNG's ~6.5% vertical transparent margin + narrower parchment body
                    // so Spell cards visually match the exact 138x182 height & presence of Monster/Env/Covenant cards!
                    var spellRt = cardObj.GetComponent<RectTransform>();
                    if (spellRt != null) spellRt.sizeDelta = new Vector2(148f, 194f);

                    cardImg.sprite = scrollSprite;
                    cardImg.color = Color.white;
                    cardImg.preserveAspect = false;
                    outline.enabled = false;

                    // Top-Center Cost Number anchored to the EXACT per-playstyle gemstone center (zero drift across all 10 scroll frames!)
                    Vector2 manaAnchor = MonsterArtLoader.GetSpellScrollManaAnchor(card);
                    var txtCost = GameBootstrapper.CreateText(cardObj.transform, "CostText", card.cost.ToString(), 16,
                        new Color(0.95f, 0.97f, 1f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(34f, 26f));
                    txtCost.rectTransform.anchorMin = manaAnchor;
                    txtCost.rectTransform.anchorMax = manaAnchor;
                    txtCost.rectTransform.anchoredPosition = Vector2.zero;
                    CardNumeralStyler.StyleCardNumeral(txtCost, CardNumeralStyler.SlotKind.CostMedallion);

                    // Full-parchment antique grimoire spell manuscript filling the open scroll interior cleanly
                    if (customArt != null)
                    {
                        var artObj = new GameObject("CardArt");
                        artObj.transform.SetParent(cardObj.transform, false);
                        var rectArt = artObj.AddComponent<RectTransform>();
                        rectArt.anchorMin = new Vector2(0.085f, 0.115f);
                        rectArt.anchorMax = new Vector2(0.915f, 0.865f);
                        rectArt.offsetMin = Vector2.zero;
                        rectArt.offsetMax = Vector2.zero;
                        var artImg = artObj.AddComponent<Image>();
                        artImg.sprite = customArt;
                        artImg.preserveAspect = false;
                        artImg.color = Color.white;
                        artImg.raycastTarget = false;
                        txtCost.transform.SetAsLastSibling();
                    }
                    else
                    {
                        var runeTxt = GameBootstrapper.CreateText(cardObj.transform, "SpellIdCenter", $"🔮\n#{card.id}", 15,
                            new Color(0.24f, 0.14f, 0.34f), TextAnchor.MiddleCenter, new Vector2(0f, 16f), new Vector2(88f, 48f));
                        runeTxt.fontStyle = FontStyle.Bold;
                        runeTxt.resizeTextForBestFit = true;
                        runeTxt.resizeTextMinSize = 10;
                        runeTxt.resizeTextMaxSize = 16;
                        runeTxt.verticalOverflow = VerticalWrapMode.Truncate;
                        runeTxt.raycastTarget = false;

                        // Fallback text only when no art is assigned (Localization-safe: hidden when art exists)
                        string spellDisplayName = string.IsNullOrEmpty(card.name) || card.name == card.id.ToString() ? $"Spell #{card.id}" : card.name;
                        var txtName = GameBootstrapper.CreateText(cardObj.transform, "NameText", spellDisplayName, 9,
                            new Color(0.20f, 0.10f, 0.04f), TextAnchor.MiddleCenter, new Vector2(0f, -34f), new Vector2(90f, 26f));
                        txtName.fontStyle = FontStyle.Bold;
                        txtName.resizeTextForBestFit = true;
                        txtName.resizeTextMinSize = 7;
                        txtName.resizeTextMaxSize = 9;
                        txtName.horizontalOverflow = HorizontalWrapMode.Wrap;
                        txtName.verticalOverflow = VerticalWrapMode.Truncate;
                        txtName.raycastTarget = false;

                        string shortRole = string.IsNullOrEmpty(card.role)
                            ? $"T{Mathf.Max(1, card.tier_num)} Spell"
                            : $"{card.role.Replace(" Spell", "").Trim()} • T{Mathf.Max(1, card.tier_num)}";
                        var txtAction = GameBootstrapper.CreateText(cardObj.transform, "ActionText", shortRole, 8,
                            new Color(0.32f, 0.16f, 0.07f), TextAnchor.MiddleCenter, new Vector2(0f, -58f), new Vector2(90f, 14f));
                        txtAction.fontStyle = FontStyle.Bold;
                        txtAction.resizeTextForBestFit = true;
                        txtAction.resizeTextMinSize = 6;
                        txtAction.resizeTextMaxSize = 8;
                        txtAction.verticalOverflow = VerticalWrapMode.Truncate;
                        txtAction.raycastTarget = false;
                    }
                }
                else
                {
                    if (customArt != null)
                    {
                        var artObj = new GameObject("CardArt");
                        artObj.transform.SetParent(cardObj.transform, false);
                        var rectArt = artObj.AddComponent<RectTransform>();
                        rectArt.anchorMin = Vector2.zero;
                        rectArt.anchorMax = Vector2.one;
                        rectArt.sizeDelta = Vector2.zero;
                        rectArt.anchoredPosition = Vector2.zero;
                        var artImg = artObj.AddComponent<Image>();
                        artImg.sprite = customArt;
                        artImg.color = Color.white;
                        artImg.raycastTarget = false;
                    }

                    var costCircle = GameBootstrapper.CreateCirclePanel(cardObj.transform, "CostCircle", new Color(0.10f, 0.28f, 0.65f, 0.96f),
                        new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-18, -18), new Vector2(32, 32));
                    var costOutline = costCircle.AddComponent<Outline>();
                    costOutline.effectColor = new Color(0.45f, 0.56f, 0.72f, 1f);
                    costOutline.effectDistance = new Vector2(1.5f, 1.5f);
                    var txtCost = GameBootstrapper.CreateText(costCircle.transform, "CostText", card.cost.ToString(), 15,
                        new Color(0.92f, 0.95f, 1f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32, 32));
                    txtCost.fontStyle = FontStyle.Bold;
                    txtCost.raycastTarget = false;

                    if (customArt == null)
                    {
                        var iconObj = GameBootstrapper.CreateText(cardObj.transform, "SpellIdCenter", $"🔮 #{card.id}", 14,
                            new Color(0.84f, 0.88f, 0.96f), TextAnchor.MiddleCenter, new Vector2(0, 32), new Vector2(116, 32));
                        iconObj.fontStyle = FontStyle.Bold;
                        iconObj.resizeTextForBestFit = true;
                        iconObj.resizeTextMinSize = 9;
                        iconObj.resizeTextMaxSize = 14;
                        iconObj.verticalOverflow = VerticalWrapMode.Truncate;
                        iconObj.raycastTarget = false;
                    }

                    var namePanel = GameBootstrapper.CreatePanel(cardObj.transform, "NamePlate", new Color(0.18f, 0.12f, 0.28f, 0.92f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, -10), new Vector2(130, 24));
                    string spellNameStr = LocalizationManager.IsLocalized
                        ? LocalizationManager.GetCardName(card)
                        : $"{card.name} • T{Mathf.Max(1, card.tier_num)}";
                    var txtName = GameBootstrapper.CreateText(namePanel.transform, "NameText", spellNameStr, 10,
                        new Color(0.88f, 0.92f, 0.98f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(124, 22));
                    txtName.font = LocalizationManager.GetActiveFont(false);
                    txtName.fontStyle = LocalizationManager.RecommendedBoldStyle;
                    txtName.resizeTextForBestFit = true;
                    txtName.resizeTextMinSize = 7;
                    txtName.resizeTextMaxSize = 10;
                    txtName.horizontalOverflow = HorizontalWrapMode.Wrap;
                    txtName.verticalOverflow = VerticalWrapMode.Truncate;
                    txtName.raycastTarget = false;

                    var descPanel = GameBootstrapper.CreatePanel(cardObj.transform, "DescPanel", new Color(0.06f, 0.05f, 0.10f, 0.85f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, -44), new Vector2(130, 42));
                    string compactDesc;
                    if (LocalizationManager.IsLocalized)
                    {
                        compactDesc = LocalizationManager.GetCardDescription(card, 22);
                    }
                    else
                    {
                        compactDesc = (!string.IsNullOrEmpty(card.description) && card.description.Length > 72)
                            ? card.description.Substring(0, 69) + "..."
                            : card.description;
                    }
                    var txtDesc = GameBootstrapper.CreateText(descPanel.transform, "DescText", compactDesc, 9,
                        new Color(0.92f, 0.92f, 0.96f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(124, 38));
                    txtDesc.font = LocalizationManager.GetActiveFont(false);
                    txtDesc.fontStyle = FontStyle.Normal;
                    txtDesc.resizeTextForBestFit = true;
                    txtDesc.resizeTextMinSize = 6;
                    txtDesc.resizeTextMaxSize = 9;
                    txtDesc.horizontalOverflow = HorizontalWrapMode.Wrap;
                    txtDesc.verticalOverflow = VerticalWrapMode.Truncate;
                    txtDesc.raycastTarget = false;

                    var actionBadge = GameBootstrapper.CreatePanel(cardObj.transform, "ActionBadge", new Color(0.45f, 0.20f, 0.65f, 0.95f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, -74), new Vector2(124, 20));
                    var txtAction = GameBootstrapper.CreateText(actionBadge.transform, "ActionText", string.IsNullOrEmpty(card.role) ? "🔮 Tactical Spell" : card.role, 10,
                        Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(120, 18));
                    txtAction.fontStyle = FontStyle.Bold;
                    txtAction.raycastTarget = false;
                }
            }
            else if (card.cardType == CardType.Environment)
            {
                Sprite envArt = customArt ?? BattlefieldAtmosphereEngine.GetOrLoadGroundSprite(card.element, Mathf.Max(1, card.envLevel));
                if (envArt != null)
                {
                    var artObj = new GameObject("CardArt");
                    artObj.transform.SetParent(cardObj.transform, false);
                    var rectArt = artObj.AddComponent<RectTransform>();
                    rectArt.anchorMin = Vector2.zero;
                    rectArt.anchorMax = Vector2.one;
                    rectArt.sizeDelta = Vector2.zero;
                    rectArt.anchoredPosition = Vector2.zero;
                    var artImg = artObj.AddComponent<Image>();
                    artImg.sprite = envArt;
                    artImg.color = Color.white;
                    artImg.raycastTarget = false;
                }

                // Pre-framed Environment cards carry their own bespoke elemental frame baked into the artwork (no external FrameOverlay)

                // Top-Center Summon Cost Number (Inscribed inside top medallion socket; shows discounted cost in green)
                var gmHand = GameManager.Instance;
                int effHandCost = (gmHand != null && gmHand.humanPlayer != null) ? gmHand.humanPlayer.GetEffectiveCardCost(card) : card.cost;
                Color costNumCol = effHandCost < card.cost ? new Color(0.45f, 1f, 0.55f) : new Color(0.95f, 0.97f, 1f);
                var txtCost = GameBootstrapper.CreateText(cardObj.transform, "CostText", effHandCost.ToString(), 16,
                    costNumCol, TextAnchor.MiddleCenter, new Vector2(0, -11f), new Vector2(34, 26));
                txtCost.rectTransform.anchorMin = new Vector2(0.5f, 1f);
                txtCost.rectTransform.anchorMax = new Vector2(0.5f, 1f);
                txtCost.rectTransform.anchoredPosition = new Vector2(0, -11f);
                CardNumeralStyler.StyleCardNumeral(txtCost, CardNumeralStyler.SlotKind.CostMedallion);

                // Center Fallback icon only if artwork is missing (100% clean pre-framed card with no bottom ∞ badges)
                if (envArt == null)
                {
                    string envEmoji = MonsterArtLoader.GetEnvironmentEmoji(card.element);
                    var iconObj = GameBootstrapper.CreateText(cardObj.transform, "EnvIcon", envEmoji, 38,
                        elemColor, TextAnchor.MiddleCenter, new Vector2(0, 22), new Vector2(110, 46));
                    iconObj.raycastTarget = false;
                }
            }
            else if (card.cardType == CardType.Leader)
            {
                Color spiritCatCol = MonsterArtLoader.GetSpiritCategoryColor(card, true);
                Sprite spiritCardFrame = MarbleUITheme.GetSprite(MarbleUITheme.CommanderSpiritCardFrame);

                if (spiritCardFrame != null)
                {
                    // Distinctive Commander Spirit Relic Card Frame (exact 0.670 native aspect ratio -> 131x195)
                    // Keeps the central circular medallion 100.0% perfectly circular while matching taller hand card presence!
                    var frameContainer = new GameObject("SpiritCardContainer");
                    frameContainer.transform.SetParent(cardObj.transform, false);
                    var fcRt = frameContainer.AddComponent<RectTransform>();
                    fcRt.anchorMin = new Vector2(0.5f, 0.5f);
                    fcRt.anchorMax = new Vector2(0.5f, 0.5f);
                    fcRt.anchoredPosition = Vector2.zero;
                    fcRt.sizeDelta = new Vector2(131f, 195f);

                    // 1. Exact flush Circular Mask matched to card_frame_commander_spirit.png hollow window
                    //    Tucked 0.5% under the silver lip so zero background gap ever shows on any side!
                    var circleMaskObj = new GameObject("SpiritCircleMask");
                    circleMaskObj.transform.SetParent(frameContainer.transform, false);
                    var cmRt = circleMaskObj.AddComponent<RectTransform>();
                    cmRt.anchorMin = new Vector2(0.075f, 0.202f);
                    cmRt.anchorMax = new Vector2(0.925f, 0.784f);
                    cmRt.offsetMin = Vector2.zero;
                    cmRt.offsetMax = Vector2.zero;
                    var cmImg = circleMaskObj.AddComponent<Image>();
                    cmImg.sprite = GameBootstrapper.GetCircleSprite();
                    cmImg.color = Color.white;
                    cmImg.raycastTarget = false;
                    var cmMask = circleMaskObj.AddComponent<Mask>();
                    cmMask.showMaskGraphic = false;

                    // Dark void backing inside the circular socket so transparent art edges never look empty
                    var holeBg = GameBootstrapper.CreatePanel(circleMaskObj.transform, "HoleBacking",
                        new Color(0.05f, 0.06f, 0.10f, 0.96f),
                        Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                    holeBg.GetComponent<Image>().raycastTarget = false;

                    Sprite tightSpiritArt = GetTightCroppedLeaderSprite(customArt);
                    if (tightSpiritArt != null)
                    {
                        var artObj = new GameObject("CardArt");
                        artObj.transform.SetParent(circleMaskObj.transform, false);
                        var rectArt = artObj.AddComponent<RectTransform>();
                        // Expand 4.2% beyond the circular mask (preserveAspect=true -> 0% stretch) so the relic's
                        // outer bezel tucks 100% flush behind the silver frame lip with zero dark gap!
                        rectArt.anchorMin = new Vector2(-0.042f, -0.042f);
                        rectArt.anchorMax = new Vector2(1.042f, 1.042f);
                        rectArt.offsetMin = Vector2.zero;
                        rectArt.offsetMax = Vector2.zero;
                        var artImg = artObj.AddComponent<Image>();
                        artImg.sprite = tightSpiritArt;
                        artImg.preserveAspect = true;
                        artImg.color = Color.white;
                        artImg.raycastTarget = false;
                    }
                    else
                    {
                        var crestArt = new GameObject("CrestSymbol");
                        crestArt.transform.SetParent(circleMaskObj.transform, false);
                        var crestArtRt = crestArt.AddComponent<RectTransform>();
                        crestArtRt.anchorMin = new Vector2(0.14f, 0.14f);
                        crestArtRt.anchorMax = new Vector2(0.86f, 0.86f);
                        crestArtRt.offsetMin = Vector2.zero;
                        crestArtRt.offsetMax = Vector2.zero;
                        var crestArtImg = crestArt.AddComponent<Image>();
                        crestArtImg.sprite = GameBootstrapper.GetSpiritCrestSprite();
                        crestArtImg.color = Color.Lerp(spiritCatCol, Color.white, 0.25f);
                        crestArtImg.preserveAspect = true;
                        crestArtImg.raycastTarget = false;
                    }

                    // 2. Commander Spirit Relic Card Frame Overlay ON TOP of the circular amulet
                    var frameObj = new GameObject("FrameOverlay");
                    frameObj.transform.SetParent(frameContainer.transform, false);
                    var rectFrame = frameObj.AddComponent<RectTransform>();
                    rectFrame.anchorMin = Vector2.zero;
                    rectFrame.anchorMax = Vector2.one;
                    rectFrame.offsetMin = Vector2.zero;
                    rectFrame.offsetMax = Vector2.zero;
                    var frameImg = frameObj.AddComponent<Image>();
                    frameImg.sprite = spiritCardFrame;
                    frameImg.color = Color.white;
                    frameImg.preserveAspect = false;
                    frameImg.raycastTarget = false;

                    // 3. Mana Cost inscribed dead-center inside the built-in top-left sapphire diamond (cx=0.152, cy=0.855)
                    var gmHand = GameManager.Instance;
                    int effHandCost = (gmHand != null && gmHand.humanPlayer != null) ? gmHand.humanPlayer.GetEffectiveCardCost(card) : card.cost;
                    Color costNumCol = effHandCost < card.cost ? new Color(0.45f, 1f, 0.55f) : new Color(0.96f, 0.98f, 1f);
                    var txtCost = GameBootstrapper.CreateText(frameContainer.transform, "CostText", effHandCost.ToString(), 15,
                        costNumCol, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(28f, 28f));
                    txtCost.rectTransform.anchorMin = new Vector2(0.152f, 0.855f);
                    txtCost.rectTransform.anchorMax = new Vector2(0.152f, 0.855f);
                    txtCost.rectTransform.anchoredPosition = Vector2.zero;
                    txtCost.fontStyle = FontStyle.Bold;
                    txtCost.raycastTarget = false;
                    GameBootstrapper.AddTextShadow(txtCost);
                }
                else
                {
                    // Legacy fallback if card_frame_commander_spirit.png is missing
                    var haloObj = GameBootstrapper.CreateCirclePanel(cardObj.transform, "LeaderMedallionHalo", Color.clear,
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 16f), new Vector2(134f, 134f));
                    haloObj.GetComponent<Image>().raycastTarget = false;
                    var haloOutline = haloObj.AddComponent<Outline>();
                    haloOutline.effectColor = Color.Lerp(spiritCatCol, Color.white, 0.55f);
                    haloOutline.effectDistance = new Vector2(2f, 2f);
                    haloOutline.enabled = false;

                    var discObj = new GameObject("LeaderMedallionDisc");
                    discObj.transform.SetParent(cardObj.transform, false);
                    var discRt = discObj.AddComponent<RectTransform>();
                    discRt.anchorMin = new Vector2(0.5f, 0.5f);
                    discRt.anchorMax = new Vector2(0.5f, 0.5f);
                    discRt.anchoredPosition = new Vector2(0f, 16f);
                    discRt.sizeDelta = new Vector2(134f, 134f);

                    if (customArt != null)
                    {
                        var artObj = new GameObject("CardArt");
                        artObj.transform.SetParent(discObj.transform, false);
                        var rectArt = artObj.AddComponent<RectTransform>();
                        rectArt.anchorMin = Vector2.zero;
                        rectArt.anchorMax = Vector2.one;
                        rectArt.sizeDelta = Vector2.zero;
                        rectArt.anchoredPosition = Vector2.zero;
                        var artImg = artObj.AddComponent<Image>();
                        artImg.sprite = GetTightCroppedLeaderSprite(customArt);
                        artImg.preserveAspect = true;
                        artImg.color = Color.white;
                        artImg.raycastTarget = false;
                    }

                    var costCircle = GameBootstrapper.CreateCirclePanel(cardObj.transform, "CostCircle", new Color(0.12f, 0.28f, 0.58f, 0.96f),
                        new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-12f, -12f), new Vector2(28f, 28f));
                    costCircle.GetComponent<Image>().raycastTarget = false;
                    var txtCost = GameBootstrapper.CreateText(costCircle.transform, "CostText", card.cost.ToString(), 14,
                        new Color(0.92f, 0.96f, 1f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(28f, 28f));
                    txtCost.fontStyle = FontStyle.Bold;
                    txtCost.raycastTarget = false;
                }
            }
            else if (card.cardType == CardType.Covenant)
            {
                // Right-Wing Altar Covenant Card (Octagonal Chained Blood Contract Frame)
                Sprite covFrame = MonsterArtLoader.GetCovenantFrameSprite();
                var cardImg = cardObj.GetComponent<Image>();
                Color covGold = new Color(0.96f, 0.78f, 0.32f, 1f);

                if (covFrame != null && cardImg != null)
                {
                    outline.enabled = false;
                    ApplyCovenantFrameWithArt(cardImg, customArt, Color.white, false);

                    if (customArt == null)
                    {
                        var emblem = GameBootstrapper.CreateText(cardObj.transform, "CovEmblem", $"⚖️\n#{card.id}", 16,
                            new Color(0.95f, 0.82f, 0.48f), TextAnchor.MiddleCenter, new Vector2(0f, 38f), new Vector2(78f, 44f));
                        emblem.fontStyle = FontStyle.Bold;
                        emblem.resizeTextForBestFit = true;
                        emblem.resizeTextMinSize = 11;
                        emblem.resizeTextMaxSize = 16;
                        emblem.raycastTarget = false;
                        GameBootstrapper.AddTextShadow(emblem);

                        string shortVowCat = string.IsNullOrEmpty(card.playstyle) ? "Altar Covenant" : card.playstyle;
                        var catTxt = GameBootstrapper.CreateText(cardObj.transform, "CovCatText", $"{shortVowCat} • T{Mathf.Max(1, card.tier_num)}", 8,
                            new Color(0.86f, 0.78f, 0.64f), TextAnchor.MiddleCenter, new Vector2(0f, 12f), new Vector2(76f, 16f));
                        catTxt.fontStyle = FontStyle.Bold;
                        catTxt.resizeTextForBestFit = true;
                        catTxt.resizeTextMinSize = 6;
                        catTxt.resizeTextMaxSize = 8;
                        catTxt.raycastTarget = false;
                        GameBootstrapper.AddTextShadow(catTxt);
                    }

                    // 2. Parchment Box directly above the Red Seal (y = -34f to -54f): Card Name & Pact Summary
                    string covDisplayName = LocalizationManager.IsLocalized
                        ? LocalizationManager.GetCardName(card)
                        : (string.IsNullOrEmpty(card.name) ? $"Covenant #{card.id}" : card.name);
                    var txtName = GameBootstrapper.CreateText(cardObj.transform, "NameText", covDisplayName, 9,
                        new Color(0.18f, 0.08f, 0.04f), TextAnchor.MiddleCenter, new Vector2(0f, -35f), new Vector2(78f, 22f));
                    txtName.font = LocalizationManager.GetActiveFont(false);
                    txtName.fontStyle = LocalizationManager.RecommendedBoldStyle;
                    txtName.resizeTextForBestFit = true;
                    txtName.resizeTextMinSize = 6;
                    txtName.resizeTextMaxSize = 9;
                    txtName.horizontalOverflow = HorizontalWrapMode.Wrap;
                    txtName.verticalOverflow = VerticalWrapMode.Truncate;
                    txtName.raycastTarget = false;

                    string covDesc;
                    if (LocalizationManager.IsLocalized)
                    {
                        covDesc = LocalizationManager.GetCardDescription(card, 20);
                    }
                    else
                    {
                        covDesc = card.description ?? "";
                        if (covDesc.Length > 52) covDesc = covDesc.Substring(0, 49) + "...";
                    }
                    var txtDesc = GameBootstrapper.CreateText(cardObj.transform, "DescText", covDesc, 7,
                        new Color(0.32f, 0.14f, 0.08f), TextAnchor.MiddleCenter, new Vector2(0f, -53f), new Vector2(76f, 16f));
                    txtDesc.font = LocalizationManager.GetActiveFont(false);
                    txtDesc.fontStyle = LocalizationManager.RecommendedBoldStyle;
                    txtDesc.resizeTextForBestFit = true;
                    txtDesc.resizeTextMinSize = 5;
                    txtDesc.resizeTextMaxSize = 7;
                    txtDesc.horizontalOverflow = HorizontalWrapMode.Wrap;
                    txtDesc.verticalOverflow = VerticalWrapMode.Truncate;
                    txtDesc.raycastTarget = false;

                    // 3. Bottom Red Runic Circle (Exact normalized center y = 0.068 from bottom): Summon Cost Number
                    var txtCost = GameBootstrapper.CreateText(cardObj.transform, "CostText", card.cost.ToString(), 16,
                        new Color(1f, 0.96f, 0.88f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(34f, 26f));
                    txtCost.rectTransform.anchorMin = new Vector2(0.5f, 0.068f);
                    txtCost.rectTransform.anchorMax = new Vector2(0.5f, 0.068f);
                    txtCost.rectTransform.anchoredPosition = Vector2.zero;
                    CardNumeralStyler.StyleCardNumeral(txtCost, CardNumeralStyler.SlotKind.CostMedallion);
                }
                else
                {
                    // Fallback when frame sprite is missing
                    Color covBg = new Color(0.18f, 0.06f, 0.08f, 0.98f);
                    var bgImg = cardObj.GetComponent<Image>();
                    if (bgImg != null) bgImg.color = covBg;

                    if (customArt != null)
                    {
                        var artObj = new GameObject("CardArt");
                        artObj.transform.SetParent(cardObj.transform, false);
                        var rectArt = artObj.AddComponent<RectTransform>();
                        rectArt.anchorMin = Vector2.zero;
                        rectArt.anchorMax = Vector2.one;
                        rectArt.sizeDelta = Vector2.zero;
                        rectArt.anchoredPosition = Vector2.zero;
                        var artImg = artObj.AddComponent<Image>();
                        artImg.sprite = customArt;
                        artImg.color = new Color(1f, 1f, 1f, 0.78f);
                        artImg.raycastTarget = false;
                    }

                    var costCircle = GameBootstrapper.CreateCirclePanel(cardObj.transform, "CostCircle", new Color(0.50f, 0.14f, 0.16f, 0.98f),
                        new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 18f), new Vector2(28f, 28f));
                    costCircle.GetComponent<Image>().raycastTarget = false;
                    var txtCost = GameBootstrapper.CreateText(costCircle.transform, "CostText", card.cost.ToString(), 14,
                        covGold, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(28f, 28f));
                    txtCost.fontStyle = FontStyle.Bold;
                    txtCost.raycastTarget = false;
                }
            }

            return cardRootObj;
        }

        private static string FormatCleanInspectorCardName(CardData data, MonsterInstance instance = null)
        {
            if (data == null) return string.Empty;
            string raw = LocalizationManager.IsLocalized
                ? LocalizationManager.GetCardName(data)
                : ((instance != null && !string.IsNullOrEmpty(instance.DisplayName)) ? instance.DisplayName : data.name);

            if (!string.IsNullOrWhiteSpace(raw))
            {
                // Strip any "Card #" prefix and trailing " #1234" ID suffix
                string cleaned = System.Text.RegularExpressions.Regex.Replace(raw.Trim(), @"^Card\s*#\s*", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
                cleaned = System.Text.RegularExpressions.Regex.Replace(cleaned, @"\s*#\d+\s*$", "").Trim();
                if (!string.IsNullOrWhiteSpace(cleaned))
                    return cleaned;
            }
            return data.id > 0 ? data.id.ToString() : string.Empty;
        }

        public void ShowMonsterDetails(CardData data, MonsterInstance instance, bool isPlayer)
        {
            if (data == null) return;
            if (mobileInspectOverlay == null && cardDetailsPanel != null) cardDetailsPanel.SetActive(true);

            if (detailCostText != null)
            {
                detailCostText.text = data.cost.ToString();
            }

            if (detailNameText != null)
            {
                detailNameText.font = LocalizationManager.GetActiveFont(true);
                detailNameText.fontStyle = LocalizationManager.RecommendedBoldStyle;
                detailNameText.alignment = TextAnchor.MiddleCenter;
                string displayName = FormatCleanInspectorCardName(data, instance);
                string evoTag = (instance != null && instance.isEvolving && instance.evoStage >= 2)
                    ? (LocalizationManager.IsLocalized ? $" [S{instance.evoStage}]" : $" [Stage {instance.evoStage}]")
                    : "";
                detailNameText.text = $"{displayName}{evoTag}";
                detailNameText.color = (instance != null && instance.isEvolving && instance.evoStage >= 3)
                    ? new Color(1f, 0.88f, 0.42f)
                    : (isPlayer ? new Color(0.88f, 0.94f, 1f) : new Color(0.95f, 0.62f, 0.64f));
            }

            if (detailMetaText != null)
            {
                detailMetaText.font = LocalizationManager.GetActiveFont(false);
                detailMetaText.alignment = TextAnchor.MiddleCenter;
                if (LocalizationManager.IsLocalized)
                {
                    detailMetaText.fontStyle = FontStyle.Normal;
                    string elemLoc = LocalizationManager.TRaw(data.element, data.element);
                    string tribeLoc = string.IsNullOrEmpty(data.tribe) ? "" : $" • {LocalizationManager.TRaw(data.tribe, data.tribe)}";
                    string sideLoc = LocalizationManager.TRaw(isPlayer ? "ALLIED" : "ENEMY", isPlayer ? "Allied" : "Enemy");
                    string costLbl = LocalizationManager.TRaw("COST_LABEL", "Cost");
                    string manaLbl = LocalizationManager.TRaw("MANA", "Mana");
                    detailMetaText.text = LocalizationManager.FormatText($"{elemLoc}{tribeLoc} ({sideLoc}) • {costLbl}: {data.cost} {manaLbl}");
                }
                else
                {
                    detailMetaText.fontStyle = FontStyle.Bold;
                    string tribePart = string.IsNullOrEmpty(data.tribe) ? "" : $" • {data.tribe}";
                    string sideStr = isPlayer ? "Allied" : "Enemy";
                    detailMetaText.text = $"{data.element}{tribePart} • {data.role} ({sideStr}) • {data.cost} Mana";
                }
                detailMetaText.color = LiftForDarkMarble(MonsterArtLoader.GetElementColor(data.element), 0.35f);
            }

            var gm = GameManager.Instance;
            var activeEnv = gm != null ? gm.activeEnvironment : null;
            int effAtk = (instance != null) ? instance.GetEffectiveAtk(activeEnv) : data.atk;
            int curDef = (instance != null) ? instance.currentDef : data.def;
            int maxDef = (instance != null && instance.baseDef > 0) ? instance.baseDef : data.def;
            float envMod = (instance != null) ? instance.GetEnvironmentModifier(activeEnv) : 1f;

            if (detailAtkText != null) detailAtkText.text = $"ATK  {effAtk}";
            if (detailDefText != null) detailDefText.text = $"DEF  {curDef}";

            if (detailStatsText != null)
            {
                string buffTag = "";
                if (envMod > 1.01f) buffTag = $" (Buffed +{Mathf.RoundToInt((envMod - 1f) * 100)}% ⬆️)";
                else if (envMod < 0.99f) buffTag = $" (Debuffed -{Mathf.RoundToInt((1f - envMod) * 100)}% ⬇️)";

                detailStatsText.text = $"ATK: {effAtk}{buffTag}  |  DEF: {curDef} / {maxDef}";
            }

            if (detailDescText != null)
            {
                if (LocalizationManager.IsLocalized)
                {
                    LocalizationManager.ApplyAdaptiveCardDescription(detailDescText, data, shortMaxSize: 24, medMaxSize: 19, longMaxSize: 15, minSize: 11, instance: instance);
                }
                else
                {
                    detailDescText.font = LocalizationManager.GetActiveFont(false);
                    ApplySmartInspectorBodyLayout(detailDescText, FormatMonsterAbilityRichText(data, instance));
                }
            }

            if (detailStatusText != null)
            {
                detailStatusText.supportRichText = true;
                detailStatusText.alignment = TextAnchor.MiddleCenter;
                if (instance != null)
                {
                    if (isPlayer)
                    {
                        string atkStatus;
                        Color statusCol;
                        if (instance.frozenTurns > 0)
                        {
                            atkStatus = $"❄️ Frozen ({instance.frozenTurns}T)";
                            statusCol = new Color(0.55f, 0.90f, 1f);
                        }
                        else if (instance.canAttack)
                        {
                            atkStatus = "⚔️ Ready to Attack!";
                            statusCol = new Color(0.2f, 1f, 0.5f);
                        }
                        else if (gm != null && instance.summonedTurn == gm.currentTurn)
                        {
                            atkStatus = "👣 Marching to battle (Ready next turn)";
                            statusCol = new Color(0.55f, 0.85f, 1f);
                        }
                        else
                        {
                            atkStatus = "⏳ Attacked this turn";
                            statusCol = new Color(0.9f, 0.7f, 0.3f);
                        }

                        string extraStatuses = BuildMonsterBoardStatusSummary(instance);
                        if (!string.IsNullOrEmpty(extraStatuses))
                            atkStatus = $"{atkStatus}\n{extraStatuses}";

                        if (instance.HasActiveSkill && CombatSystem.Instance != null && instance.currentSlot != null)
                        {
                            var st1 = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, instance.currentSlot.slotIndex, 0, out int c1, out string _);
                            if (instance.hasHiddenStance)
                            {
                                var st2 = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, instance.currentSlot.slotIndex, 1, out int c2, out string _);
                                string tagA = instance.hiddenStanceMode == 1
                                    ? "<color=#65FF9A>🔒 Stance A ARMED ✓</color>"
                                    : (st1 == CombatSystem.AbilityReadyState.Ready
                                        ? $"<color=#C4B5FD>🅰️ Arm Stance A ({c1}💧)</color>"
                                        : $"<color=#94A3B8>🅰️ Stance A ({c1}💧)</color>");
                                string tagB = instance.hiddenStanceMode == 2
                                    ? "<color=#65FF9A>🔒 Stance B ARMED ✓</color>"
                                    : (st2 == CombatSystem.AbilityReadyState.Ready
                                        ? $"<color=#FBBF24>🅱️ Arm Stance B ({c2}💧)</color>"
                                        : $"<color=#94A3B8>🅱️ Stance B ({c2}💧)</color>");
                                detailStatusText.text = $"{atkStatus}\n{tagA}   |   {tagB}";
                                detailStatusText.color = (st1 == CombatSystem.AbilityReadyState.Ready || st2 == CombatSystem.AbilityReadyState.Ready)
                                    ? new Color(0.95f, 0.90f, 1f)
                                    : statusCol;
                            }
                            else
                            {
                                string tag1 = st1 == CombatSystem.AbilityReadyState.Ready
                                    ? $"<color=#2EE6FF>🔵 Skill 1 Ready ({c1}💧)</color>"
                                    : (st1 == CombatSystem.AbilityReadyState.AlreadyUsed ? "<color=#78B890>🔵 Skill 1 Used ✓</color>" : $"<color=#8CA8C8>🔵 Skill 1 ({c1}💧)</color>");

                                if (instance.ActiveSkillCount >= 2)
                                {
                                    var st2 = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, instance.currentSlot.slotIndex, 1, out int c2, out string _);
                                    string tag2 = st2 == CombatSystem.AbilityReadyState.Ready
                                        ? $"<color=#FF5263>🔴 Skill 2 Ready ({c2}💧)</color>"
                                        : (st2 == CombatSystem.AbilityReadyState.AlreadyUsed ? "<color=#78B890>🔴 Skill 2 Used ✓</color>" : $"<color=#C88C94>🔴 Skill 2 ({c2}💧)</color>");
                                    detailStatusText.text = $"{atkStatus}\n{tag1}   |   {tag2}";
                                    detailStatusText.color = (st1 == CombatSystem.AbilityReadyState.Ready || st2 == CombatSystem.AbilityReadyState.Ready)
                                        ? new Color(0.88f, 0.96f, 1f)
                                        : statusCol;
                                }
                                else
                                {
                                    detailStatusText.text = $"{atkStatus}\n{tag1}";
                                    detailStatusText.color = (st1 == CombatSystem.AbilityReadyState.Ready) ? new Color(0.35f, 1f, 0.75f) : statusCol;
                                }
                            }
                        }
                        else
                        {
                            detailStatusText.text = atkStatus;
                            detailStatusText.color = statusCol;
                        }
                    }
                    else
                    {
                        string enemyBaseStatus;
                        Color enemyStatusCol;
                        if (instance.frozenTurns > 0)
                        {
                            enemyBaseStatus = $"❄️ Frozen Enemy ({instance.frozenTurns}T)";
                            enemyStatusCol = new Color(0.55f, 0.90f, 1f);
                        }
                        else if (!instance.canAttack && gm != null && instance.summonedTurn == gm.currentTurn)
                        {
                            enemyBaseStatus = "👣 Enemy marching to battle (Ready next turn)";
                            enemyStatusCol = new Color(0.75f, 0.85f, 1f);
                        }
                        else
                        {
                            enemyBaseStatus = "🎯 Hostile enemy on the battlefield";
                            enemyStatusCol = new Color(1f, 0.50f, 0.50f);
                        }

                        string enemyExtraStatuses = BuildMonsterBoardStatusSummary(instance);
                        if (!string.IsNullOrEmpty(enemyExtraStatuses))
                            enemyBaseStatus = $"{enemyBaseStatus}\n{enemyExtraStatuses}";

                        if (instance.HasActiveSkill && CombatSystem.Instance != null && instance.currentSlot != null && gm != null)
                        {
                            if (instance.hasHiddenStance)
                            {
                                // V4.2 Anti-Leakage: Show ONLY public Armed/Unarmed status, NEVER reveal A vs B!
                                string secLine = (instance.hiddenStanceMode == 1 || instance.hiddenStanceMode == 2)
                                    ? "<color=#FBBF24>❓ SECRET STANCE ARMED (A or B — Hidden until triggered!)</color>"
                                    : "<color=#C4B5FD>🔒 Hidden Stance (A / B — Unarmed)</color>";
                                detailStatusText.text = $"{enemyBaseStatus}\n{secLine}";
                                detailStatusText.color = enemyStatusCol;
                            }
                            else
                            {
                                var st1 = CombatSystem.Instance.GetAbilityState(gm.aiPlayer, gm.humanPlayer, instance.currentSlot.slotIndex, 0, out int c1, out string _);
                                string sName1 = CombatSystem.GetShortSkillName(instance.actives[0]);
                                string tag1 = st1 == CombatSystem.AbilityReadyState.AlreadyUsed
                                    ? $"<color=#65FF9A>🔵 {sName1}: USED ✓</color>"
                                    : $"<color=#2EE6FF>🔵 {sName1} ({c1}💧)</color>";

                                if (instance.ActiveSkillCount >= 2)
                                {
                                    var st2 = CombatSystem.Instance.GetAbilityState(gm.aiPlayer, gm.humanPlayer, instance.currentSlot.slotIndex, 1, out int c2, out string _);
                                    string sName2 = CombatSystem.GetShortSkillName(instance.actives[1]);
                                    string tag2 = st2 == CombatSystem.AbilityReadyState.AlreadyUsed
                                        ? $"<color=#65FF9A>🔴 {sName2}: USED ✓</color>"
                                        : $"<color=#FF5263>🔴 {sName2} ({c2}💧)</color>";
                                    detailStatusText.text = $"{enemyBaseStatus}\n{tag1}   |   {tag2}";
                                }
                                else
                                {
                                    detailStatusText.text = $"{enemyBaseStatus}\n{tag1}";
                                }
                                detailStatusText.color = enemyStatusCol;
                            }
                        }
                        else
                        {
                            detailStatusText.text = enemyBaseStatus;
                            detailStatusText.color = enemyStatusCol;
                        }
                    }
                }
                else
                {
                    detailStatusText.text = "🎴 In your hand — Ready to summon.";
                    detailStatusText.color = new Color(0.4f, 0.85f, 1f);
                }
            }
        }

        private static string BuildMonsterBoardStatusSummary(MonsterInstance m)
        {
            if (m == null) return string.Empty;
            var parts = new List<string>();
            if (m.burnDmg > 0) parts.Add($"<color=#FF9040>🔥 Burn -{m.burnDmg}/turn</color>");
            if (m.poisonDmg > 0) parts.Add($"<color=#5BFF7A>☠ Poison -{m.poisonDmg}/turn</color>");
            if (m.bleedDmg > 0) parts.Add($"<color=#FF4D6A>🩸 Bleed -{m.bleedDmg}/turn</color>");
            if (m.silencedTurns > 0) parts.Add($"<color=#CE82FF>🔇 Silenced ({m.silencedTurns}T)</color>");
            if (m.rootedTurns > 0) parts.Add($"<color=#9EE660>🌿 Rooted ({m.rootedTurns}T)</color>");
            else if (m.IsLocked) parts.Add("<color=#9EE660>⚓ Locked</color>");
            if (m.weakenedTurns > 0) parts.Add($"<color=#FF88B4>⚔ Weakened -30% ({m.weakenedTurns}T)</color>");
            else if (m.weakenedAtkFlat > 0) parts.Add($"<color=#FF88B4>⚔ Weakened (-{m.weakenedAtkFlat} ATK)</color>");
            if (V2CardMechanicsEngine.IsMonsterTaunt(m)) parts.Add("<color=#FFD666>🛡️ Taunted</color>");
            if (m.IsStealthed) parts.Add("<color=#A6C0FF>🌫️ Stealth</color>");
            if (m.spellImmuneGranted || m.spellImmuneTempTurns > 0) parts.Add("<color=#FFF0A8>✨ Spell Immune</color>");
            if (m.statusImmune) parts.Add("<color=#FFF0A8>🛡️ Status Immune</color>");
            if (m.shiftingCurseDmg > 0) parts.Add($"<color=#D478FF>☠️ Shifting Curse -{m.shiftingCurseDmg}/turn</color>");
            if (m.spyParasiteDmg > 0) parts.Add($"<color=#FF70A0>🕷️ Parasite -{m.spyParasiteDmg}/turn</color>");
            if (m.bonusReflectFlat > 0) parts.Add($"<color=#FFB86C>✴ +{m.bonusReflectFlat} Reflect</color>");
            if (m.bonusReflectPct > 0 || m.mon694ReflectPct > 0 || m.trDeTempReflect > 0)
                parts.Add($"<color=#FFB86C>✴ +{Mathf.Max(m.bonusReflectPct, Mathf.Max(m.mon694ReflectPct, m.trDeTempReflect))}% Reflect</color>");
            var gmBadge = GameManager.Instance;
            PlayerState badgeOwner = null;
            int badgeSlot = -1;
            if (gmBadge != null)
            {
                if (gmBadge.humanPlayer?.slots != null)
                {
                    for (int si = 0; si < gmBadge.humanPlayer.slots.Length; si++)
                        if (gmBadge.humanPlayer.slots[si]?.currentMonster == m) { badgeOwner = gmBadge.humanPlayer; badgeSlot = si; break; }
                }
                if (badgeOwner == null && gmBadge.aiPlayer?.slots != null)
                {
                    for (int si = 0; si < gmBadge.aiPlayer.slots.Length; si++)
                        if (gmBadge.aiPlayer.slots[si]?.currentMonster == m) { badgeOwner = gmBadge.aiPlayer; badgeSlot = si; break; }
                }
            }
            int effEvDisplay = CombatSystem.GetEffectiveDisplayEvasionPct(badgeOwner, badgeSlot, m, gmBadge != null ? gmBadge.activeEnvironment : null, out bool hasEvCharge);
            if (hasEvCharge) parts.Add("<color=#98FFC8>💨 Evade Charge</color>");
            else if (effEvDisplay > 0) parts.Add($"<color=#98FFC8>💨 {effEvDisplay}% Evade</color>");
            if (m.HasActiveBloodSiphon()) parts.Add($"<color=#FF5E8E>🩸 {m.GetTotalBloodSiphonPct()}% Blood Siphon</color>");
            else if (m.bonusLeechPct > 0) parts.Add($"<color=#FF6E88>🩸 +{m.bonusLeechPct}% Leech</color>");
            if (m.bonusPiercePct > 0 && m.silencedTurns > 0) parts.Add($"<color=#FFB090>🗡️ +{m.bonusPiercePct}% Pierce</color>");
            if (m.doubleStrike || m.tempMcDoubleStrike) parts.Add("<color=#60E8FF>⚔️×2 Double</color>");
            if (m.doubleSkillOneTurn) parts.Add("<color=#FFE066>⚡×2 2x Skill</color>");
            if (m.IsAllAttack) parts.Add("<color=#FF9E80>💥 All-Atk</color>");
            if (m.silencedTurns <= 0)
            {
                if (!m.spellImmuneGranted && m.spellImmuneTempTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(m, "spell_immune") || m.HasPassiveSubstr("Spell Ward") != null)) parts.Add("<color=#FFF0A8>✨ Spell Immune</color>");
                if (V2CardMechanicsEngine.UnitHasPassiveKind(m, "reflect") || V2CardMechanicsEngine.UnitHasPassiveKind(m, "taunt_reflect_pct") || m.HasPassiveSubstr("Reflect") != null || m.HasPassiveSubstr("Thorns") != null) parts.Add("<color=#FFB86C>✴ Reflect</color>");
                if (V2CardMechanicsEngine.UnitHasPassiveKind(m, "enrage") || m.HasPassiveSubstr("Enrage") != null) parts.Add("<color=#FF785A>🔥 Enrage</color>");
                if (V2CardMechanicsEngine.GetUnitPiercePct(m) > 0) parts.Add("<color=#FFB090>🗡️ Pierce</color>");
                if (V2CardMechanicsEngine.UnitHasPassiveKind(m, "cleave") || m.HasPassiveSubstr("Cleave") != null) parts.Add("<color=#FFA858>⚔ Cleave</color>");
                if (V2CardMechanicsEngine.UnitHasPassiveKind(m, "life_leech") || m.HasPassiveSubstr("Leech") != null) parts.Add("<color=#FF6E88>🩸 Leech</color>");
            }
            return parts.Count > 0 ? string.Join("  •  ", parts) : string.Empty;
        }

        public void ShowCardDetails(CardData data)
        {
            if (data == null) return;
            if (GameManager.Instance != null && GameManager.Instance.isSimulatorMode && CardSimulatorManager.Instance != null)
            {
                CardSimulatorManager.Instance.NotifyCardInspected(data);
            }
            if (mobileInspectOverlay == null && cardDetailsPanel != null) cardDetailsPanel.SetActive(true);

            if (detailCostText != null) detailCostText.text = data.cost.ToString();
            if (detailAtkText != null) detailAtkText.text = (data.cardType == CardType.Monster) ? $"ATK  {data.atk}" : "ATK  -";
            if (detailDefText != null) detailDefText.text = (data.cardType == CardType.Monster) ? $"DEF  {data.def}" : "DEF  -";

            string typeName = data.cardType switch
            {
                CardType.Spell => "Magic Spell 🔮",
                CardType.Environment => "Shared Environment 🌍",
                CardType.Leader => "Commander Spirit 👑",
                CardType.Covenant => "Altar Covenant ⚖️",
                _ => "Monster Card 🐉"
            };

            if (detailNameText != null)
            {
                detailNameText.font = LocalizationManager.GetActiveFont(true);
                detailNameText.fontStyle = LocalizationManager.RecommendedBoldStyle;
                detailNameText.alignment = TextAnchor.MiddleCenter;
                string cleanCardTitle = FormatCleanInspectorCardName(data);
                detailNameText.text = cleanCardTitle;
                if (data.cardType == CardType.Leader)
                    detailNameText.color = Color.Lerp(MonsterArtLoader.GetSpiritCategoryColor(data, true), Color.white, 0.48f);
                else if (data.cardType == CardType.Spell)
                    detailNameText.color = new Color(0.86f, 0.72f, 1f);
                else if (data.cardType == CardType.Covenant)
                    detailNameText.color = new Color(0.98f, 0.80f, 0.34f);
                else
                    detailNameText.color = new Color(0.95f, 0.97f, 0.99f);
            }

            var gmDetail = GameManager.Instance;
            int effDetailCost = (gmDetail != null && gmDetail.humanPlayer != null) ? gmDetail.humanPlayer.GetEffectiveCardCost(data) : data.cost;
            if (detailCostText != null) detailCostText.text = effDetailCost.ToString();

            if (detailMetaText != null)
            {
                detailMetaText.font = LocalizationManager.GetActiveFont(false);
                detailMetaText.alignment = TextAnchor.MiddleCenter;
                if (LocalizationManager.IsLocalized)
                {
                    detailMetaText.fontStyle = FontStyle.Normal;
                    string elemLoc = LocalizationManager.TRaw(data.element, data.element);
                    string tribeLoc = string.IsNullOrEmpty(data.tribe) ? "" : $" • {LocalizationManager.TRaw(data.tribe, data.tribe)}";
                    string typeKey = data.cardType switch
                    {
                        CardType.Spell => "TYPE_SPELL",
                        CardType.Environment => "TYPE_ENVIRONMENT",
                        CardType.Leader => "TYPE_LEADER",
                        CardType.Covenant => "TYPE_COVENANT",
                        _ => "TYPE_MONSTER"
                    };
                    string typeLoc = LocalizationManager.TRaw(typeKey, data.cardType.ToString());
                    string costLbl = LocalizationManager.TRaw("COST_LABEL", "Cost");
                    string manaLbl = LocalizationManager.TRaw("MANA", "Mana");
                    detailMetaText.text = LocalizationManager.FormatText($"{elemLoc}{tribeLoc} • {typeLoc} • {costLbl}: {effDetailCost} {manaLbl}");
                    detailMetaText.color = data.cardType == CardType.Spell
                        ? new Color(0.85f, 0.72f, 1f)
                        : (data.cardType == CardType.Covenant ? new Color(0.96f, 0.82f, 0.48f) : LiftForDarkMarble(MonsterArtLoader.GetElementColor(data.element), 0.35f));
                }
                else
                {
                    detailMetaText.fontStyle = FontStyle.Bold;
                    string costSuffix = effDetailCost != data.cost ? $"{effDetailCost} Mana (Base: {data.cost})" : $"{data.cost} Mana";
                    if (data.cardType == CardType.Leader)
                    {
                        string tribePart = string.IsNullOrEmpty(data.tribe) ? "Universal Clan" : $"{data.tribe} Clan";
                        detailMetaText.text = $"{tribePart} • Commander Spirit • {costSuffix}";
                        detailMetaText.color = LiftForDarkMarble(MonsterArtLoader.GetSpiritCategoryColor(data, true), 0.35f);
                    }
                    else if (data.cardType == CardType.Spell)
                    {
                        detailMetaText.text = $"Magic Spell • {FormatSpellTargetBadge(data)} • {costSuffix}";
                        detailMetaText.color = new Color(0.85f, 0.72f, 1f);
                    }
                    else if (data.cardType == CardType.Covenant)
                    {
                        detailMetaText.text = $"Altar Covenant • Passive Pact • {costSuffix}";
                        detailMetaText.color = new Color(0.96f, 0.82f, 0.48f);
                    }
                    else
                    {
                        string tribePart = string.IsNullOrEmpty(data.tribe) ? "" : $" • {data.tribe}";
                        detailMetaText.text = $"{data.element}{tribePart} • {typeName} • {costSuffix}";
                        detailMetaText.color = LiftForDarkMarble(MonsterArtLoader.GetElementColor(data.element), 0.35f);
                    }
                }
            }

            if (detailStatsText != null)
            {
                if (data.cardType == CardType.Monster)
                {
                    detailStatsText.text = $"Base ATK: {data.atk}  |  Base DEF: {data.def}";
                }
                else if (data.cardType == CardType.Spell)
                {
                    detailStatsText.text = $"🎯 Target Scope: {FormatSpellTargetBadge(data)}";
                }
                else if (data.cardType == CardType.Covenant)
                {
                    detailStatsText.text = "⛔ Restriction First (Red)  |  ✅ Covenant Blessing (Green)";
                }
                else if (data.cardType == CardType.Leader)
                {
                    detailStatsText.text = "Circular Spirit Altar • Passive Aura";
                }
                else
                {
                    if (data is EnvironmentCardData ecd && GameManager.Instance != null && GameManager.Instance.activeEnvironment == ecd)
                    {
                        detailStatsText.text = $"Active Level {ecd.level} • Permanent Shared Arena • Level 1-3 Escalation";
                    }
                    else
                    {
                        detailStatsText.text = "Permanent Shared Battlefield Arena • Level 1-3 Escalation";
                    }
                }
            }

            if (detailDescText != null)
            {
                if (LocalizationManager.IsLocalized)
                {
                    LocalizationManager.ApplyAdaptiveCardDescription(detailDescText, data, shortMaxSize: 24, medMaxSize: 19, longMaxSize: 15, minSize: 11, instance: null);
                }
                else
                {
                    detailDescText.font = LocalizationManager.GetActiveFont(false);
                    string formattedRich;
                    if (data.cardType == CardType.Monster)
                    {
                        formattedRich = FormatMonsterAbilityRichText(data, null);
                    }
                    else if (data.cardType == CardType.Spell)
                    {
                        string desc = string.IsNullOrEmpty(data.description)
                            ? "Immediate tactical spell effect."
                            : SanitizeAbilityText(data.description);
                        formattedRich = $"<color=#D8B8FF><b>SPELL EFFECT</b></color>\n<color=#EEF2F7>{desc}</color>";
                    }
                    else if (data.cardType == CardType.Covenant)
                    {
                        formattedRich = FormatCovenantRichText(data.description);
                    }
                    else if (data.cardType == CardType.Leader)
                    {
                        string desc = string.IsNullOrEmpty(data.description)
                            ? "Empowers allied clan monsters on the battlefield with passive aura bonuses."
                            : SanitizeAbilityText(data.description);
                        formattedRich = $"<color=#F2CE7E><b>COMMANDER AURA</b></color>\n<color=#EEF2F7>{desc}</color>";
                    }
                    else if (data.cardType == CardType.Environment)
                    {
                        string elemName = EnvironmentCardData.NormalizeElement(data.element);
                        int lvl = 1;
                        if (data is EnvironmentCardData ed) lvl = Mathf.Clamp(ed.level, 1, 3);
                        else if (GameManager.Instance != null && GameManager.Instance.activeEnvironment != null && GameManager.Instance.activeEnvironment.element == data.element)
                            lvl = GameManager.Instance.activeEnvironment.level;

                        if (EnvironmentCardData.TryGetProfile(elemName, out var prof))
                        {
                            formattedRich = $"<color=#68E89B><b>SHARED {elemName.ToUpper()} ARENA — LEVEL {lvl}</b></color>\n" +
                                $"<color=#F2CE7E>Arena Rules:</color> <color=#EEF2F7>{prof.perkDesc}</color>\n\n" +
                                $"<color=#9BA8B8><i>Permanent shared arena: playing the same element escalates +1 Level (up to Lv3); a different element lowers it by 1 Level.</i></color>";
                        }
                        else
                        {
                            string desc = string.IsNullOrEmpty(data.description)
                                ? "Alters the battlefield climate, buffing aligned elements."
                                : SanitizeAbilityText(data.description);
                            formattedRich = $"<color=#68E89B><b>ENVIRONMENT EFFECT</b></color>\n<color=#EEF2F7>{desc}</color>";
                        }
                    }
                    else
                    {
                        string desc = string.IsNullOrEmpty(data.description)
                            ? $"Strategic {typeName} card."
                            : SanitizeAbilityText(data.description);
                        formattedRich = $"<color=#D8E4F0><b>EFFECT</b></color>\n<color=#EEF2F7>{desc}</color>";
                    }
                    ApplySmartInspectorBodyLayout(detailDescText, formattedRich);
                }
            }

            if (detailStatusText != null)
            {
                detailStatusText.font = LocalizationManager.GetActiveFont(false);
                detailStatusText.alignment = TextAnchor.MiddleCenter;
                var gm = GameManager.Instance;
                bool canAfford = (gm != null && gm.humanPlayer.currentMana >= effDetailCost);
                if (data.cardType == CardType.Spell && gm != null)
                {
                    bool spellReady = gm.IsSpellPlayable(gm.humanPlayer, gm.aiPlayer, data, out string spellReason);
                    if (LocalizationManager.IsLocalized)
                    {
                        detailStatusText.fontStyle = FontStyle.Normal;
                        detailStatusText.text = spellReady
                            ? LocalizationManager.T("READY_TO_CAST", "Ready to cast")
                            : LocalizationManager.T("CANNOT_CAST_SPELL", "Cannot cast spell right now.");
                    }
                    else
                    {
                        detailStatusText.fontStyle = FontStyle.Bold;
                        detailStatusText.text = spellReady
                            ? "Ready to cast"
                            : spellReason;
                    }
                    detailStatusText.color = spellReady ? new Color(0.36f, 0.91f, 0.60f) : new Color(1.0f, 0.45f, 0.45f);
                }
                else
                {
                    if (LocalizationManager.IsLocalized)
                    {
                        detailStatusText.fontStyle = FontStyle.Normal;
                        detailStatusText.text = canAfford
                            ? LocalizationManager.T("READY_TO_PLAY", "Ready to play")
                            : LocalizationManager.FormatText(string.Format(LocalizationManager.TRaw("INSUFFICIENT_MANA_FMT", "Insufficient Mana (Need {0})"), effDetailCost));
                    }
                    else
                    {
                        detailStatusText.fontStyle = FontStyle.Bold;
                        detailStatusText.text = canAfford
                            ? "Ready to play"
                            : $"Insufficient Mana (Need {effDetailCost})";
                    }
                    detailStatusText.color = canAfford ? new Color(0.36f, 0.91f, 0.60f) : new Color(1.0f, 0.45f, 0.45f);
                }
            }
        }

        private static Color LiftForDarkMarble(Color c, float lift = 0.35f)
        {
            return new Color(
                Mathf.Lerp(c.r, 1f, lift),
                Mathf.Lerp(c.g, 1f, lift),
                Mathf.Lerp(c.b, 1f, lift),
                1f);
        }

        private static void ApplySmartInspectorBodyLayout(Text txt, string richText)
        {
            if (txt == null) return;
            txt.supportRichText = true;
            txt.horizontalOverflow = HorizontalWrapMode.Wrap;
            txt.verticalOverflow = VerticalWrapMode.Truncate;
            txt.resizeTextForBestFit = true;

            string plain = System.Text.RegularExpressions.Regex.Replace(richText ?? "", "<.*?>", "");
            int len = plain.Length;
            int lineCount = 1;
            for (int i = 0; i < plain.Length; i++)
            {
                if (plain[i] == '\n') lineCount++;
            }
            int effectiveLen = len + (lineCount - 1) * 28;

            bool isAr = LocalizationManager.IsRtl;
            bool isMobile = UILayoutProfile.IsMobile;
            // Unified BestFit with comfortable maximum cap: ALWAYS top-aligned & full-width so every card looks consistent!
            int minSz = isMobile ? 15 : 12;
            int maxSz = isMobile ? 27 : 20;
            txt.resizeTextMinSize = minSz;
            txt.resizeTextMaxSize = maxSz;
            txt.fontSize = maxSz;
            txt.lineSpacing = 1.12f;
            txt.alignment = isAr ? TextAnchor.UpperRight : TextAnchor.UpperLeft;
            txt.text = richText ?? "";
        }

        public void OnCardSelectedInHand(CardData card)
        {
            if (selectedCardForAction == card)
            {
                DeselectHandCards();
                LogCombatMessage("Card deselected.");
                return;
            }

            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSelect();

            ClearBoardSelection();
            selectedCardForAction = card;
            ShowCardDetails(card);

            if (playerHandContainer != null)
            {
                foreach (Transform child in playerHandContainer)
                {
                    var drag = child.GetComponent<DraggableCard>();
                    if (drag != null)
                    {
                        drag.SetSelected(drag.cardData == card);
                    }
                }
            }

            if (card.cardType == CardType.Monster)
            {
                HighlightAvailableSlots(true);
                LogCombatMessage($"Selected Monster: [{card.name}] (Cost: {card.cost}) — Click a slot to summon, or Right-Click to sacrifice (+1 Mana).");
            }
            else
            {
                HighlightAvailableSlots(false);
                if (card.cardType == CardType.Spell)
                {
                    LogCombatMessage($"Selected Spell: [{card.name}] (Cost: {card.cost}) — Click 'Cast Spell' or drag upward, or Right-Click to sacrifice.");
                }
                else if (card.cardType == CardType.Environment)
                {
                    LogCombatMessage($"Selected Environment: [{card.name}] (Cost: {card.cost}) — Drag to Shared Environment Slot or click 'Activate Environment'.");
                }
                else if (card.cardType == CardType.Leader)
                {
                    LogCombatMessage($"👑 Selected Commander Spirit: [{MonsterArtLoader.FormatSpiritTitle(card)}] (Cost: {card.cost}) — Drag to Circular Spirit Altar or click 'Summon Spirit'.");
                }
            }

            UpdatePlayCardButtonState();

            if (sacrificeButton != null)
            {
                var gm = GameManager.Instance;
                sacrificeButton.interactable = gm != null && gm.isPlayerTurn && !gm.humanPlayer.hasSacrificedThisTurn && gm.humanPlayer.denyDrawSacTurns <= 0;
            }
        }

        public void DeselectHandCards()
        {
            CancelPendingSpellTargeting();
            selectedCardForAction = null;
            HighlightAvailableSlots(false);

            if (playerHandContainer != null)
            {
                foreach (Transform child in playerHandContainer)
                {
                    var drag = child.GetComponent<DraggableCard>();
                    if (drag != null)
                    {
                        drag.SetSelected(false);
                    }
                }
            }

            UpdatePlayCardButtonState();

            if (sacrificeButton != null)
            {
                sacrificeButton.interactable = false;
            }
        }

        public void ClearBoardSelection()
        {
            CancelPendingAbilityTargeting();
            CancelPendingSpellTargeting();
            selectedBoardSlotIndex = -1;
            if (playerSlotViews != null)
            {
                for (int i = 0; i < playerSlotViews.Length; i++)
                {
                    if (playerSlotViews[i] != null) playerSlotViews[i].SetBoardSelected(false);
                }
            }
            UpdatePlayCardButtonState();
        }

        private void UpdatePlayCardButtonState()
        {
            if (playCardButton == null) return;
            var gm = GameManager.Instance;
            var txt = playCardButton.GetComponentInChildren<Text>();

            if (IsSelectingSpellTarget)
            {
                playCardButton.interactable = true;
                if (txt != null)
                {
                    txt.text = pendingSpellTargetMode switch
                    {
                        SpellTargetMode.Enemy => "🎯 Click Enemy Target (Cancel)",
                        SpellTargetMode.TwoEnemies => pendingSpellPrimarySelected
                            ? "🎯 Step 2/2: Click 2nd Enemy (Cancel)"
                            : "🎯 Step 1/2: Click 1st Enemy (Cancel)",
                        SpellTargetMode.Ally => "✨ Click Ally Target (Cancel)",
                        SpellTargetMode.TwoAllies => pendingSpellPrimarySelected
                            ? "✨ Step 2/2: Click 2nd Ally (Cancel)"
                            : "✨ Step 1/2: Click 1st Ally (Cancel)",
                        SpellTargetMode.Any => "🔄 Click Any Monster (Cancel)",
                        SpellTargetMode.EmptySlot => "💀 Click Empty Slot (Cancel)",
                        SpellTargetMode.AllyToEmptySlot => pendingSpellPrimarySelected
                            ? "📍 Step 2/2: Click Empty Slot (Cancel)"
                            : "🔄 Step 1/2: Click Ally to Move (Cancel)",
                        _ => "Cancel Targeting"
                    };
                }
                return;
            }

            if (IsSelectingAbilityTarget)
            {
                playCardButton.interactable = true;
                if (txt != null)
                {
                    if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.SingleEnemy)
                    {
                        txt.text = "🎯 Click Enemy Target (Cancel)";
                    }
                    else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                    {
                        txt.text = pendingAbilityPrimarySelected
                            ? "🎯 Step 2/2: Click 2nd Enemy (Cancel)"
                            : "🎯 Step 1/2: Click 1st Enemy (Cancel)";
                    }
                    else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.EmptySlot)
                    {
                        txt.text = "📍 Click Empty Slot to Move (Cancel)";
                    }
                    else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot)
                    {
                        txt.text = pendingAbilityPrimarySelected
                            ? "📍 Step 2/2: Click Empty Slot (Cancel)"
                            : "🔄 Step 1/2: Click Ally to Move (Cancel)";
                    }
                    else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoAllies)
                    {
                        txt.text = pendingAbilityPrimarySelected
                            ? "✨ Step 2/2: Click 2nd Ally (Cancel)"
                            : "✨ Step 1/2: Click 1st Ally (Cancel)";
                    }
                    else
                    {
                        var srcSlot = (gm != null && gm.humanPlayer != null && pendingAbilitySourceSlot >= 0 && pendingAbilitySourceSlot < gm.humanPlayer.slots.Length)
                            ? gm.humanPlayer.slots[pendingAbilitySourceSlot] : null;
                        var srcM = (srcSlot != null && srcSlot.IsOccupied) ? srcSlot.currentMonster : null;
                        bool isSac = CombatSystem.Instance != null && srcM != null && CombatSystem.Instance.IsSacrificeAllySkill(srcM, pendingAbilitySkillIndex);
                        txt.text = isSac ? "💀 Click Ally to Sacrifice (Cancel)" : "✨ Click Ally Target (Cancel)";
                    }
                }
                return;
            }

            if (selectedCardForAction != null)
            {
                bool isInstantPlayType = selectedCardForAction.cardType == CardType.Spell ||
                                         selectedCardForAction.cardType == CardType.Environment ||
                                         selectedCardForAction.cardType == CardType.Leader ||
                                         selectedCardForAction.cardType == CardType.Covenant;
                int effCost = gm != null && gm.humanPlayer != null ? gm.humanPlayer.GetEffectiveCardCost(selectedCardForAction) : selectedCardForAction.cost;
                bool canPlaySelected = gm != null && gm.isPlayerTurn && isInstantPlayType && effCost <= gm.humanPlayer.currentMana;
                string spellBlock = null;
                if (canPlaySelected && selectedCardForAction.cardType == CardType.Spell)
                {
                    canPlaySelected = gm.IsSpellPlayable(gm.humanPlayer, gm.aiPlayer, selectedCardForAction, out spellBlock);
                }

                playCardButton.interactable = canPlaySelected;
                if (txt != null)
                {
                    if (selectedCardForAction.cardType == CardType.Spell)
                        txt.text = !string.IsNullOrEmpty(spellBlock) ? "⚠️ No Valid Target" : $"Cast Spell ({effCost}💧)";
                    else if (selectedCardForAction.cardType == CardType.Environment)
                        txt.text = $"Activate Environment ({effCost}💧)";
                    else if (selectedCardForAction.cardType == CardType.Leader)
                        txt.text = $"Summon Spirit ({effCost}💧)";
                    else if (selectedCardForAction.cardType == CardType.Covenant)
                        txt.text = $"📜 Activate Covenant ({effCost}💧)";
                    else
                        txt.text = "Select Slot to Summon";
                }
                return;
            }

            if (selectedBoardSlotIndex >= 0 && gm != null && CombatSystem.Instance != null)
            {
                var state = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, selectedBoardSlotIndex, out int cost, out string stateReason);
                if (state != CombatSystem.AbilityReadyState.NoAbility)
                {
                    playCardButton.interactable = (state == CombatSystem.AbilityReadyState.Ready);
                    if (txt != null)
                    {
                        string noTargetLabel = "🎯 No Valid Target";
                        if (state == CombatSystem.AbilityReadyState.NoValidTarget && !string.IsNullOrEmpty(stateReason))
                        {
                            if (stateReason.Contains("Board is full")) noTargetLabel = "🚫 Board Full (Locked)";
                            else if (stateReason.Contains("Locked") || stateReason.Contains("Rooted")) noTargetLabel = "🔒 Locked (Cannot Move)";
                            else if (stateReason.Contains("Hand is full")) noTargetLabel = "✋ Hand Full (Max 7)";
                            else if (stateReason.Contains("other allied") || stateReason.Contains("attacking ally") || stateReason.Contains("non-Barrier ally")) noTargetLabel = "👥 Needs Other Ally";
                            else if (stateReason.Contains("draws")) noTargetLabel = "🚫 Extra Draw Blocked";
                            else if (stateReason.Contains("Aether")) noTargetLabel = "⚡ Aether Capped";
                            else if (stateReason.Contains("enemy")) noTargetLabel = "🎯 Needs Enemy Target";
                        }

                        txt.text = state switch
                        {
                            CombatSystem.AbilityReadyState.Ready => $"⚡ Activate Ability ({cost})",
                            CombatSystem.AbilityReadyState.AlreadyUsed => "✓ Ability Used This Turn",
                            CombatSystem.AbilityReadyState.NotEnoughMana => $"💧 Need {cost}💧 Mana",
                            CombatSystem.AbilityReadyState.NotEnoughPower => $"⚡ Need {cost}⚡ Aether",
                            CombatSystem.AbilityReadyState.NoValidTarget => noTargetLabel,
                            CombatSystem.AbilityReadyState.Silenced => "🔒 Ability Silenced",
                            CombatSystem.AbilityReadyState.Frozen => "❄️ Monster Frozen",
                            _ => $"⏳ Ability ({cost})"
                        };
                    }
                    return;
                }
            }

            playCardButton.interactable = false;
            if (txt != null) txt.text = "✨ Activate Card / Spell";
        }

        public void HighlightAvailableSlots(bool highlight)
        {
            if (playerSlotViews == null) return;
            for (int i = 0; i < playerSlotViews.Length; i++)
            {
                var sv = playerSlotViews[i];
                if (sv != null)
                {
                    sv.SetSummonHighlight(highlight);
                }
            }
        }

        private void AttachCoachInspectClick(GameObject cardObj, CardData card)
        {
            if (cardObj == null || card == null) return;
            var btn = cardObj.GetComponent<Button>();
            if (btn == null) btn = cardObj.AddComponent<Button>();
            var img = cardObj.GetComponent<Image>();
            if (img != null)
            {
                img.raycastTarget = true;
                btn.targetGraphic = img;
            }
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            var captured = card;
            btn.onClick.RemoveAllListeners();
            btn.onClick.AddListener(() => ShowCardDetails(captured));
        }

        public void OnSlotClicked(int slotIndex, bool isPlayerSide)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            var targetPlayer = isPlayerSide ? gm.humanPlayer : gm.aiPlayer;
            var slot = (slotIndex >= 0 && slotIndex < targetPlayer.slots.Length) ? targetPlayer.slots[slotIndex] : null;

            if (gm.isCoachReplayMode)
            {
                if (slot != null && slot.IsOccupied && slot.currentMonster != null)
                {
                    ShowMonsterDetails(slot.currentMonster.data, slot.currentMonster, isPlayerSide);
                }
                return;
            }

            // 0A. If currently in Spell Target Selection Mode, validate & execute or advance step!
            if (IsSelectingSpellTarget)
            {
                HandleSpellTargetSlotClick(slotIndex, isPlayerSide, slot);
                return;
            }

            // 0B. If currently in Ability Target Selection Mode, handle 1-step AND 2-step multi-target selection cleanly!
            if (IsSelectingAbilityTarget)
            {
                if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.SingleEnemy ||
                    pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                {
                    if (!isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                    {
                        string actText = "";
                        var srcSlot = (pendingAbilitySourceSlot >= 0 && gm.humanPlayer.slots != null && pendingAbilitySourceSlot < gm.humanPlayer.slots.Length)
                            ? gm.humanPlayer.slots[pendingAbilitySourceSlot] : null;
                        if (srcSlot != null && srcSlot.IsOccupied && srcSlot.currentMonster != null &&
                            pendingAbilitySkillIndex >= 0 && pendingAbilitySkillIndex < srcSlot.currentMonster.actives.Count)
                        {
                            actText = srcSlot.currentMonster.actives[pendingAbilitySkillIndex];
                        }
                        if (CombatSystem.Instance != null && !CombatSystem.Instance.SkillTargetsCanHitStealth(actText) &&
                            slot.currentMonster.HasPassiveSubstr("Night Stealth") != null)
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                            LogCombatMessage("🌑 That enemy monster is hidden in Night Stealth and cannot be targeted by this skill!");
                            return;
                        }
                        if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                        {
                            if (!pendingAbilityPrimarySelected)
                            {
                                pendingAbilityPrimarySlot = slotIndex;
                                pendingAbilityPrimarySelected = true;
                                RefreshAbilityTargetHighlights(); // Removes bracket from 1st target, keeps remaining enemies highlighted!
                                UpdatePlayCardButtonState();
                                LogCombatMessage($"🎯 Step 2/2: [{slot.currentMonster.data?.name}] locked! Now click the 2nd highlighted ENEMY monster.");
                                return;
                            }
                            if (slotIndex == pendingAbilityPrimarySlot)
                            {
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                                LogCombatMessage("🎯 That enemy is already selected! Click a different highlighted ENEMY monster.");
                                return;
                            }
                            int srcSlotIdx2 = pendingAbilitySourceSlot;
                            int sIdx2 = pendingAbilitySkillIndex;
                            int firstSlot2 = pendingAbilityPrimarySlot;
                            CancelPendingAbilityTargeting();
                            TryActivateBoardAbility(srcSlotIdx2, sIdx2, firstSlot2, slotIndex);
                            return;
                        }

                        int srcSlotIdx = pendingAbilitySourceSlot;
                        int sIdx = pendingAbilitySkillIndex;
                        CancelPendingAbilityTargeting();
                        TryActivateBoardAbility(srcSlotIdx, sIdx, slotIndex);
                        return;
                    }
                    else
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🎯 Please click a highlighted ENEMY monster slot, or right-click / press Cancel.");
                        return;
                    }
                }
                else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.SingleAlly ||
                         pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoAllies)
                {
                    if (isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                    {
                        var srcSlot = (pendingAbilitySourceSlot >= 0 && gm.humanPlayer.slots != null && pendingAbilitySourceSlot < gm.humanPlayer.slots.Length)
                            ? gm.humanPlayer.slots[pendingAbilitySourceSlot] : null;
                        var srcM = (srcSlot != null && srcSlot.IsOccupied) ? srcSlot.currentMonster : null;
                        string actText = (srcM != null && pendingAbilitySkillIndex >= 0 && pendingAbilitySkillIndex < srcM.actives.Count)
                            ? srcM.actives[pendingAbilitySkillIndex] : "";

                        if (CombatSystem.Instance != null && srcM != null &&
                            !CombatSystem.Instance.IsValidAllySkillTarget(srcM, pendingAbilitySourceSlot, pendingAbilitySkillIndex, actText, slot.currentMonster, slotIndex, out string rejectMsg))
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                            LogCombatMessage($"⚠️ {rejectMsg} (Right-click / press Cancel to abort.)");
                            return;
                        }
                        if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.TwoAllies)
                        {
                            if (!pendingAbilityPrimarySelected)
                            {
                                pendingAbilityPrimarySlot = slotIndex;
                                pendingAbilityPrimarySelected = true;
                                RefreshAbilityTargetHighlights(); // Removes bracket from 1st ally, keeps remaining allies highlighted!
                                UpdatePlayCardButtonState();
                                LogCombatMessage($"✨ Step 2/2: [{slot.currentMonster.data?.name}] locked! Now click the 2nd highlighted ALLIED monster.");
                                return;
                            }
                            if (slotIndex == pendingAbilityPrimarySlot)
                            {
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                                LogCombatMessage("✨ That ally is already selected! Click a different highlighted ALLIED monster.");
                                return;
                            }
                            int srcSlotIdx2 = pendingAbilitySourceSlot;
                            int sIdx2 = pendingAbilitySkillIndex;
                            int firstSlot2 = pendingAbilityPrimarySlot;
                            CancelPendingAbilityTargeting();
                            TryActivateBoardAbility(srcSlotIdx2, sIdx2, firstSlot2, slotIndex);
                            return;
                        }

                        int srcSlotIdx = pendingAbilitySourceSlot;
                        int sIdx = pendingAbilitySkillIndex;
                        CancelPendingAbilityTargeting();
                        TryActivateBoardAbility(srcSlotIdx, sIdx, slotIndex);
                        return;
                    }
                    else
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("✨ Please click one of the highlighted ALLIED monster slots on the board, or right-click / press Cancel.");
                        return;
                    }
                }
                else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.EmptySlot)
                {
                    if (isPlayerSide && slot != null && !slot.IsOccupied)
                    {
                        int srcSlotIdx = pendingAbilitySourceSlot;
                        int sIdx = pendingAbilitySkillIndex;
                        CancelPendingAbilityTargeting();
                        TryActivateBoardAbility(srcSlotIdx, sIdx, slotIndex);
                        return;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("📍 Please click a highlighted EMPTY allied slot to relocate into (or right-click to cancel).");
                    return;
                }
                else if (pendingAbilityTargetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot)
                {
                    if (!pendingAbilityPrimarySelected)
                    {
                        if (isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                        {
                            var srcSlot = (pendingAbilitySourceSlot >= 0 && gm.humanPlayer.slots != null && pendingAbilitySourceSlot < gm.humanPlayer.slots.Length)
                                ? gm.humanPlayer.slots[pendingAbilitySourceSlot] : null;
                            var srcM = (srcSlot != null && srcSlot.IsOccupied) ? srcSlot.currentMonster : null;
                            string actText = (srcM != null && pendingAbilitySkillIndex >= 0 && pendingAbilitySkillIndex < srcM.actives.Count)
                                ? srcM.actives[pendingAbilitySkillIndex] : "";
                            if (CombatSystem.Instance != null && srcM != null &&
                                !CombatSystem.Instance.IsValidAllySkillTarget(srcM, pendingAbilitySourceSlot, pendingAbilitySkillIndex, actText, slot.currentMonster, slotIndex, out string rejectMsg))
                            {
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                                LogCombatMessage($"⚠️ {rejectMsg}");
                                return;
                            }
                            pendingAbilityPrimarySlot = slotIndex;
                            pendingAbilityPrimarySelected = true;
                            RefreshAbilityTargetHighlights();
                            UpdatePlayCardButtonState();
                            LogCombatMessage($"📍 Step 2/2: Click any highlighted EMPTY allied slot to move [{slot.currentMonster.data?.name}] there!");
                            return;
                        }
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🔄 Step 1/2: Click a highlighted ALLIED monster to reposition.");
                        return;
                    }
                    else
                    {
                        if (isPlayerSide && slot != null && !slot.IsOccupied)
                        {
                            int srcSlotIdx = pendingAbilitySourceSlot;
                            int sIdx = pendingAbilitySkillIndex;
                            int firstSlot = pendingAbilityPrimarySlot;
                            CancelPendingAbilityTargeting();
                            TryActivateBoardAbility(srcSlotIdx, sIdx, firstSlot, slotIndex);
                            return;
                        }
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("📍 Step 2/2: Click a highlighted EMPTY allied slot to complete move (or right-click to cancel).");
                        return;
                    }
                }
            }

            // 1. If the slot is occupied by a monster, select & inspect it immediately
            if (slot != null && slot.IsOccupied && slot.currentMonster != null)
            {
                DeselectHandCards();
                selectedBoardSlotIndex = isPlayerSide ? slotIndex : -1;
                if (playerSlotViews != null)
                {
                    for (int i = 0; i < playerSlotViews.Length; i++)
                    {
                        if (playerSlotViews[i] != null) playerSlotViews[i].SetBoardSelected(i == selectedBoardSlotIndex);
                    }
                }
                ShowMonsterDetails(slot.currentMonster.data, slot.currentMonster, isPlayerSide);
                UpdatePlayCardButtonState();
                return;
            }

            // 2. If the slot is empty and the player has selected a monster card during their turn:
            if (!isPlayerSide || selectedCardForAction == null || !gm.CanHumanTakeAction) return;

            if (selectedCardForAction.cardType != CardType.Monster)
            {
                LogCombatMessage("⚠️ That card is not a monster! Spell and Weather cards do not occupy monster slots.");
                return;
            }

            var chosenCard = selectedCardForAction;
            Vector3 startHandPos = GetPlayerHandCardWorldPos(chosenCard);
            if (gm.humanPlayer.SummonMonster(chosenCard, slotIndex, gm.currentTurn))
            {
                OnPlayerMonsterSummoned(chosenCard, slotIndex, startHandPos, false);
            }
            else
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                string reason = !string.IsNullOrEmpty(gm.humanPlayer.lastSummonFailReason)
                    ? gm.humanPlayer.lastSummonFailReason
                    : $"Cannot summon monster to Slot {slotIndex + 1} (Check Mana & slot availability).";
                LogCombatMessage($"❌ {reason}");
                ShowBanner($"⚠️ {reason}", new Color(0.95f, 0.35f, 0.35f));
            }
        }

        public void OnPlayerMonsterSummoned(CardData chosenCard, int slotIndex, Vector3? explicitStartPos = null, bool isQuickDrop = false)
        {
            var gm = GameManager.Instance;
            if (gm == null || chosenCard == null) return;

            Vector3 startPos = explicitStartPos ?? GetPlayerHandCardWorldPos(chosenCard);

            if (MonsterCardGame.Audio.SoundManager.Instance != null)
                MonsterCardGame.Audio.SoundManager.Instance.PlayMonsterSummon(chosenCard);

            LogCombatMessage($"✅ Summoned [{chosenCard.name}] to Slot {slotIndex}.", chosenCard);
            DeselectHandCards();

            var summonedSlot = (slotIndex >= 0 && slotIndex < gm.humanPlayer.slots.Length) ? gm.humanPlayer.slots[slotIndex] : null;
            var summonedMonster = (summonedSlot != null) ? summonedSlot.currentMonster : null;

            if (summonedMonster != null && summonedMonster.HasActiveSkill)
            {
                selectedBoardSlotIndex = slotIndex;
                if (CombatSystem.Instance != null)
                {
                    var abState = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, slotIndex, out int cost, out string reason);
                    if (abState == CombatSystem.AbilityReadyState.Ready)
                    {
                        LogCombatMessage($"⚡ [{chosenCard.name}] Aura Awakened! Click its glowing ⚡ Flash Sigil (or Double-Click card) to unleash ({cost})!", chosenCard);
                    }
                    else
                    {
                        LogCombatMessage($"✨ [{chosenCard.name}] has Special Ability ({cost}): {reason}", chosenCard);
                    }
                }
            }
            else
            {
                selectedBoardSlotIndex = -1;
            }

            float flightDuration = 0f;
            if (slotIndex >= 0 && slotIndex < playerSlotViews.Length && playerSlotViews[slotIndex] != null)
            {
                flightDuration = isQuickDrop ? 0.24f : 0.40f;
                playerSlotViews[slotIndex].SetFlightHidden(true);
            }

            UpdateUI();

            if (flightDuration > 0f)
            {
                StartCoroutine(LaunchMonsterLandingFlight(chosenCard, slotIndex, startPos, flightDuration));
            }

            if (summonedMonster != null)
            {
                ShowMonsterDetails(summonedMonster.data, summonedMonster, true);
            }

            gm.EvaluateAutoEndTurn(0.65f + flightDuration);
        }

        public void OnSlotAbilityButtonClicked(int slotIndex, int skillIndex = 0)
        {
            // If clicking the exact same ability button while already selecting a target, toggle/cancel targeting
            if (IsSelectingAbilityTarget && pendingAbilitySourceSlot == slotIndex && pendingAbilitySkillIndex == skillIndex)
            {
                CancelPendingAbilityTargeting(silent: false);
                UpdatePlayCardButtonState();
                return;
            }

            CancelPendingAbilityTargeting();
            CancelPendingSpellTargeting();
            DeselectHandCards();
            selectedBoardSlotIndex = slotIndex;
            if (playerSlotViews != null)
            {
                for (int i = 0; i < playerSlotViews.Length; i++)
                {
                    if (playerSlotViews[i] != null) playerSlotViews[i].SetBoardSelected(i == selectedBoardSlotIndex);
                }
            }
            TryActivateBoardAbility(slotIndex, skillIndex, -1);
        }

        public void OnSlotSigilClickedNonActivate(int slotIndex, bool isPlayerSide, int skillIndex = 0)
        {
            // If player is currently choosing a target for an ability or spell, clicking a sigil on a target monster selects that monster!
            if (IsSelectingAnyTarget)
            {
                OnSlotClicked(slotIndex, isPlayerSide);
                return;
            }

            OnSlotClicked(slotIndex, isPlayerSide);

            var gm = GameManager.Instance;
            if (gm == null || CombatSystem.Instance == null) return;
            var owner = isPlayerSide ? gm.humanPlayer : gm.aiPlayer;
            var opp = isPlayerSide ? gm.aiPlayer : gm.humanPlayer;
            var slot = (slotIndex >= 0 && slotIndex < owner.slots.Length) ? owner.slots[slotIndex] : null;
            var m = (slot != null && slot.IsOccupied) ? slot.currentMonster : null;
            if (m != null && m.HasActiveSkillAt(skillIndex))
            {
                string actText = m.actives[skillIndex];
                string badge = skillIndex == 0 ? "🔵 [BLUE SIGIL]" : "🔴 [RED SIGIL]";
                var st = CombatSystem.Instance.GetAbilityState(owner, opp, slotIndex, skillIndex, out int cost, out string _);
                string statusTag = st == CombatSystem.AbilityReadyState.AlreadyUsed ? "USED THIS TURN ✓" : $"Cost: {cost}💧";
                LogCombatMessage($"💀 Enemy Monster #{m.data.name} — {badge} ({statusTag}): {actText}", m.data);
            }
        }

        public void NotifyAIMonsterSkillActivated(PlayerState caster, int slotIndex, MonsterInstance monster, int skillIndex, string actText, string logMsg)
        {
            if (monster == null || monster.data == null) return;

            var gm = GameManager.Instance;
            bool isPlayerSide = (gm != null && caster == gm.humanPlayer);
            string colorBadge = skillIndex == 0 ? "🔵 [BLUE SIGIL]" : "🔴 [RED SIGIL]";
            string shortSkillName = CombatSystem.GetShortSkillName(actText);

            LogCombatMessage(logMsg, monster.data);

            var canvas = GetComponentInParent<Canvas>();
            var sv = GetSlotView(slotIndex, isPlayerSide);
            if (sv != null)
            {
                sv.PlaySkillCastHighlight(skillIndex, shortSkillName);
                if (canvas != null)
                {
                    Color waveCol = skillIndex == 0 ? SlotView.Skill1BlueColor : SlotView.Skill2RedColor;
                    StartCoroutine(BattleAnimations.AnimateAbilityShockwave(canvas.transform, sv.transform, waveCol));
                }
            }

            string sidePrefix = isPlayerSide ? "" : "💀 ENEMY ";
            ShowAbilityBanner(monster.data, $"{sidePrefix}#{monster.data.name} {colorBadge} {actText}");
            ShowMonsterDetails(monster.data, monster, isPlayerSide);
        }

        public void TryActivateBoardAbility(int slotIndex, int skillIndex = 0, int explicitTargetSlot = -1, int explicitSecondarySlot = -1)
        {
            var gm = GameManager.Instance;
            if (gm == null || CombatSystem.Instance == null) return;

            var slot = (slotIndex >= 0 && slotIndex < gm.humanPlayer.slots.Length) ? gm.humanPlayer.slots[slotIndex] : null;
            var monster = (slot != null && slot.IsOccupied) ? slot.currentMonster : null;
            if (monster == null || !monster.HasActiveSkill) return;

            if (skillIndex < 0 || skillIndex >= monster.ActiveSkillCount)
            {
                skillIndex = 0;
            }
            string actText = monster.actives[skillIndex];
            string shortSkillName = CombatSystem.GetShortSkillName(actText);
            string colorBadge = skillIndex == 0 ? "🔵 [BLUE SIGIL]" : "🔴 [RED SIGIL]";

            // 1. Check if the chosen skill is ready before entering target selection or executing
            var readyState = CombatSystem.Instance.GetAbilityState(gm.humanPlayer, gm.aiPlayer, slotIndex, skillIndex, out int skillCost, out string notReadyReason);
            if (readyState != CombatSystem.AbilityReadyState.Ready)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage(notReadyReason);
                ShowMonsterDetails(monster.data, monster, true);
                UpdatePlayCardButtonState();
                return;
            }

            // 2. If this skill targets a specific monster (SingleEnemy or SingleAlly), enter Target Selection Mode for sacrifices/multi-target skills, or auto-target if non-sacrifice has 1 valid target.
            var targetMode = CombatSystem.Instance.GetResolvedSkillTargetMode(monster, skillIndex, gm.humanPlayer, gm.aiPlayer);
            if (explicitTargetSlot < 0 && targetMode != CombatSystem.AbilityTargetMode.None)
            {
                int validTargetCount = 0;
                int soleValidSlot = -1;
                bool isSacrificeAlly = false;

                if (targetMode == CombatSystem.AbilityTargetMode.SingleEnemy || targetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                {
                    var validList = CombatSystem.Instance.GetTargetableEnemySlots(gm.aiPlayer, actText);
                    validTargetCount = validList.Count;
                    if (validTargetCount == 1) soleValidSlot = validList[0].slotIndex;
                }
                else if (targetMode == CombatSystem.AbilityTargetMode.EmptySlot)
                {
                    var emptyList = GetEmptySlotIndices(gm.humanPlayer);
                    validTargetCount = emptyList.Count;
                    if (validTargetCount == 1) soleValidSlot = emptyList[0];
                }
                else
                {
                    isSacrificeAlly = CombatSystem.Instance.IsSacrificeAllySkill(monster, skillIndex, actText);
                    if (gm.humanPlayer != null && gm.humanPlayer.slots != null)
                    {
                        for (int i = 0; i < gm.humanPlayer.slots.Length; i++)
                        {
                            var ts = gm.humanPlayer.slots[i];
                            var cand = (ts != null && ts.IsOccupied) ? ts.currentMonster : null;
                            if (CombatSystem.Instance.IsValidAllySkillTarget(monster, slotIndex, skillIndex, actText, cand, i))
                            {
                                validTargetCount++;
                                soleValidSlot = i;
                            }
                        }
                    }
                }

                bool isTwoStepMode = targetMode == CombatSystem.AbilityTargetMode.TwoEnemies
                    || targetMode == CombatSystem.AbilityTargetMode.TwoAllies
                    || targetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot;

                if (validTargetCount == 0)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    string sideWord = (targetMode == CombatSystem.AbilityTargetMode.SingleEnemy || targetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                        ? "targetable enemy (Night Stealth blocks targeting)"
                        : (targetMode == CombatSystem.AbilityTargetMode.EmptySlot ? "empty allied slot" : "valid allied");
                    LogCombatMessage($"🎯 No {sideWord} on the board for [{shortSkillName}]!");
                    ShowMonsterDetails(monster.data, monster, true);
                    UpdatePlayCardButtonState();
                    return;
                }
                else if (validTargetCount == 1 && !isSacrificeAlly && !isTwoStepMode)
                {
                    // Auto-target only for non-sacrifice 1-target skills when a single valid target exists
                    explicitTargetSlot = soleValidSlot;
                }
                else
                {
                    pendingAbilitySourceSlot = slotIndex;
                    pendingAbilitySkillIndex = skillIndex;
                    pendingAbilityTargetMode = targetMode;
                    pendingAbilityPrimarySlot = -1;
                    pendingAbilityPrimarySelected = false;
                    RefreshAbilityTargetHighlights();
                    ShowMonsterDetails(monster.data, monster, true);
                    UpdatePlayCardButtonState();

                    if (targetMode == CombatSystem.AbilityTargetMode.TwoEnemies)
                        LogCombatMessage($"🎯 {colorBadge} [{shortSkillName}] Step 1/2: Click the 1st highlighted ENEMY monster (Right-click/Esc to cancel).", monster.data);
                    else if (targetMode == CombatSystem.AbilityTargetMode.TwoAllies)
                        LogCombatMessage($"✨ {colorBadge} [{shortSkillName}] Step 1/2: Click the 1st highlighted ALLIED monster (Right-click/Esc to cancel).", monster.data);
                    else if (targetMode == CombatSystem.AbilityTargetMode.EmptySlot)
                        LogCombatMessage($"📍 {colorBadge} [{shortSkillName}] Armed! Click a highlighted EMPTY allied slot to relocate there.", monster.data);
                    else if (targetMode == CombatSystem.AbilityTargetMode.AllyToEmptySlot)
                        LogCombatMessage($"🔄 {colorBadge} [{shortSkillName}] Step 1/2: Click the ALLIED monster you want to move.", monster.data);
                    else if (targetMode == CombatSystem.AbilityTargetMode.SingleEnemy)
                        LogCombatMessage($"🎯 {colorBadge} [{shortSkillName}] Armed! Click any highlighted ENEMY monster on the board to strike it (Right-click/Esc to cancel).", monster.data);
                    else if (isSacrificeAlly)
                        LogCombatMessage($"💀 {colorBadge} [{shortSkillName}] Armed! Click which highlighted ALLIED monster to SACRIFICE (Right-click/Esc to cancel).", monster.data);
                    else
                        LogCombatMessage($"✨ {colorBadge} [{shortSkillName}] Armed! Click any highlighted ALLIED monster on the board (Right-click/Esc to cancel).", monster.data);
                    return;
                }
            }

            // 3. Enforce mandatory 1.0s pacing cooldown between monster skill activations so VFX & effects remain smooth and readable
            if (Time.unscaledTime < nextAllowedSkillActivationTime)
            {
                float remain = nextAllowedSkillActivationTime - Time.unscaledTime;
                LogCombatMessage($"⏳ Please wait {remain:0.0}s before activating another monster skill...");
                return;
            }

            // 4. Execute the ability on the chosen target(s) (or immediately for AOE/Global skills)
            if (!CombatSystem.Instance.ActivateMonsterAbility(gm.humanPlayer, gm.aiPlayer, slotIndex, skillIndex, explicitTargetSlot, out string msg, explicitSecondarySlot))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage(msg);
                ShowMonsterDetails(monster.data, monster, true);
                UpdatePlayCardButtonState();
                return;
            }
            nextAllowedSkillActivationTime = Time.unscaledTime + PlayerSkillActivationCooldownSeconds;

            CancelPendingAbilityTargeting();

            int finalSlotIndex = (monster.currentSlot != null && monster.currentSlot.slotIndex >= 0)
                ? monster.currentSlot.slotIndex
                : slotIndex;
            if (selectedBoardSlotIndex == slotIndex && finalSlotIndex != slotIndex)
                selectedBoardSlotIndex = finalSlotIndex;

            if (MonsterCardGame.Audio.SoundManager.Instance != null)
                MonsterCardGame.Audio.SoundManager.Instance.PlayMonsterSkill(monster.data);

            LogCombatMessage(msg, monster.data);
            var canvas = GetComponentInParent<Canvas>();
            var sv = GetSlotView(finalSlotIndex, true);
            if (sv != null)
            {
                sv.PlaySkillCastHighlight(skillIndex, shortSkillName);
                if (canvas != null)
                {
                    Color waveCol = skillIndex == 0 ? SlotView.Skill1BlueColor : SlotView.Skill2RedColor;
                    StartCoroutine(BattleAnimations.AnimateAbilityShockwave(canvas.transform, sv.transform, waveCol));
                }
            }
            ShowAbilityBanner(monster.data, $"{colorBadge} {actText}");

            gm.CheckGameOver();
            UpdateUI();

            var refreshedSlot = (slotIndex >= 0 && slotIndex < gm.humanPlayer.slots.Length) ? gm.humanPlayer.slots[slotIndex] : null;
            if (refreshedSlot != null && refreshedSlot.IsOccupied && refreshedSlot.currentMonster != null)
            {
                ShowMonsterDetails(refreshedSlot.currentMonster.data, refreshedSlot.currentMonster, true);
            }
            else
            {
                ClearBoardSelection();
                UpdateUI();
            }
            gm.EvaluateAutoEndTurn();
        }

        private List<int> GetAliveAllySlotIndices(PlayerState p)
        {
            var res = new List<int>();
            if (p == null || p.slots == null) return res;
            for (int i = 0; i < p.slots.Length; i++)
            {
                if (p.slots[i] != null && p.slots[i].IsOccupied && p.slots[i].currentMonster != null && p.slots[i].currentMonster.IsAlive)
                    res.Add(i);
            }
            return res;
        }

        private List<int> GetEmptySlotIndices(PlayerState p)
        {
            var res = new List<int>();
            if (p == null || p.slots == null) return res;
            for (int i = 0; i < p.slots.Length; i++)
            {
                if (p.slots[i] != null && !p.slots[i].IsOccupied) res.Add(i);
            }
            return res;
        }

        private bool ExecuteSpellAndFinalize(CardData spellCard, Vector3 startPos, int primarySlot, int secondarySlot, bool primaryIsAlly)
        {
            var gm = GameManager.Instance;
            if (gm == null || spellCard == null) return false;
            if (!gm.CastSpell(gm.humanPlayer, gm.aiPlayer, spellCard, primarySlot, secondarySlot, primaryIsAlly))
                return false;

            CancelPendingSpellTargeting();
            // Spell card flight/reveal is handled once inside ShowSpellBanner (no duplicate flight).
            DeselectHandCards();
            UpdateUI();
            return true;
        }

        /// <summary>
        /// Initiates deterministic targeting for a player Spell:
        /// - Returns true ONLY if the spell immediately cast (Global or 1 sole valid target or valid explicit slot drop).
        /// - Returns false if unplayable OR if waiting for multi-target click on board (IsSelectingSpellTarget == true).
        /// </summary>
        public bool TryStartSpellCast(CardData spellCard, Vector3? explicitStartPos = null, int explicitSlot = -1, bool explicitIsAlly = false)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isPlayerTurn || spellCard == null || spellCard.cardType != CardType.Spell) return false;

            if (!gm.IsSpellPlayable(gm.humanPlayer, gm.aiPlayer, spellCard, out string reason))
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage($"❌ {reason}");
                return false;
            }

            CancelPendingAbilityTargeting();
            CancelPendingSpellTargeting();

            SpellDatabase.NormalizeSpellMetadata(spellCard);
            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(spellCard);
            Vector3 startPos = explicitStartPos ?? GetPlayerHandCardWorldPos(spellCard);

            var validEnemies = gm.GetValidSpellEnemies(gm.aiPlayer);
            var aliveAllies = GetAliveAllySlotIndices(gm.humanPlayer);
            var emptyAllies = GetEmptySlotIndices(gm.humanPlayer);

            if (explicitSlot >= 0 && explicitSlot < 6)
            {
                if (tmode == SpellTargetMode.Global)
                {
                    return ExecuteSpellAndFinalize(spellCard, startPos, -1, -1, false);
                }
                if (tmode == SpellTargetMode.TwoEnemies)
                {
                    if (!explicitIsAlly && validEnemies.Exists(e => e.slotIndex == explicitSlot))
                    {
                        if (validEnemies.Count <= 1)
                            return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, false);
                        pendingSpellCard = spellCard;
                        pendingSpellTargetMode = tmode;
                        pendingSpellPrimarySlot = explicitSlot;
                        pendingSpellPrimarySelected = true;
                        pendingSpellStartPos = startPos;
                        RefreshAbilityTargetHighlights();
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"🎯 [{spellCard.name}] Step 2/2: 1st enemy locked! Click the 2nd highlighted ENEMY monster.");
                        return false;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("🎯 Drop onto a valid ENEMY monster to select your 1st target!");
                    return false;
                }
                if (tmode == SpellTargetMode.TwoAllies)
                {
                    if (explicitIsAlly && aliveAllies.Contains(explicitSlot))
                    {
                        if (aliveAllies.Count <= 1)
                            return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, true);
                        pendingSpellCard = spellCard;
                        pendingSpellTargetMode = tmode;
                        pendingSpellPrimarySlot = explicitSlot;
                        pendingSpellPrimarySelected = true;
                        pendingSpellStartPos = startPos;
                        RefreshAbilityTargetHighlights();
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"✨ [{spellCard.name}] Step 2/2: 1st ally locked! Click the 2nd highlighted ALLIED monster.");
                        return false;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("✨ Drop onto a valid ALLIED monster to select your 1st target!");
                    return false;
                }

            if (tmode == SpellTargetMode.Enemy)
                {
                    if (!explicitIsAlly && validEnemies.Exists(e => e.slotIndex == explicitSlot))
                        return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, false);
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage(!explicitIsAlly
                        ? "🌑 That enemy cannot be targeted (check Night Stealth or empty slot)!"
                        : "🎯 Drop onto a valid ENEMY monster to cast this spell!");
                    return false;
                }
                if (tmode == SpellTargetMode.Ally)
                {
                    if (explicitIsAlly && aliveAllies.Contains(explicitSlot))
                        return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, true);
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("✨ Drop onto one of your ALLIED monsters to cast this spell!");
                    return false;
                }
                if (tmode == SpellTargetMode.Any)
                {
                    if (explicitIsAlly && aliveAllies.Contains(explicitSlot))
                        return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, true);
                    if (!explicitIsAlly && validEnemies.Exists(e => e.slotIndex == explicitSlot))
                        return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, false);
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("🔄 Drop onto any valid Ally or non-Stealthed Enemy monster!");
                    return false;
                }
                if (tmode == SpellTargetMode.EmptySlot)
                {
                    if (explicitIsAlly && emptyAllies.Contains(explicitSlot))
                        return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, -1, true);
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("💀 Drop onto an EMPTY allied slot to revive there!");
                    return false;
                }
                if (tmode == SpellTargetMode.AllyToEmptySlot)
                {
                    if (explicitIsAlly && aliveAllies.Contains(explicitSlot))
                    {
                        if (emptyAllies.Count == 1)
                            return ExecuteSpellAndFinalize(spellCard, startPos, explicitSlot, emptyAllies[0], true);
                        pendingSpellCard = spellCard;
                        pendingSpellTargetMode = tmode;
                        pendingSpellPrimarySlot = explicitSlot;
                        pendingSpellPrimarySelected = true;
                        pendingSpellStartPos = startPos;
                        RefreshAbilityTargetHighlights();
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"📍 [{spellCard.name}] Step 2/2: Click any highlighted EMPTY allied slot to relocate there!");
                        return false;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("🔄 Drop onto an ALLIED monster to relocate!");
                    return false;
                }
            }

            if (tmode == SpellTargetMode.Global)
            {
                return ExecuteSpellAndFinalize(spellCard, startPos, -1, -1, false);
            }

            if (tmode == SpellTargetMode.TwoEnemies)
            {
                if (validEnemies.Count <= 1)
                    return ExecuteSpellAndFinalize(spellCard, startPos, validEnemies.Count == 1 ? validEnemies[0].slotIndex : -1, -1, false);

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"🎯 [{spellCard.name}] Step 1/2: Click the 1st highlighted ENEMY monster (Right-click/Esc to cancel).", spellCard);
                return false;
            }

            if (tmode == SpellTargetMode.TwoAllies)
            {
                if (aliveAllies.Count <= 1)
                    return ExecuteSpellAndFinalize(spellCard, startPos, aliveAllies.Count == 1 ? aliveAllies[0] : -1, -1, true);

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"✨ [{spellCard.name}] Step 1/2: Click the 1st highlighted ALLIED monster (Right-click/Esc to cancel).", spellCard);
                return false;
            }

            if (tmode == SpellTargetMode.Enemy)
            {
                if (validEnemies.Count == 1)
                    return ExecuteSpellAndFinalize(spellCard, startPos, validEnemies[0].slotIndex, -1, false);

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"🎯 [{spellCard.name}] Armed! Click any highlighted ENEMY monster to strike (Right-click/Esc to cancel).", spellCard);
                return false;
            }

            if (tmode == SpellTargetMode.Ally)
            {
                if (aliveAllies.Count == 1)
                    return ExecuteSpellAndFinalize(spellCard, startPos, aliveAllies[0], -1, true);

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"✨ [{spellCard.name}] Armed! Click any highlighted ALLIED monster to buff (Right-click/Esc to cancel).", spellCard);
                return false;
            }

            if (tmode == SpellTargetMode.Any)
            {
                if (aliveAllies.Count + validEnemies.Count == 1)
                {
                    if (aliveAllies.Count == 1) return ExecuteSpellAndFinalize(spellCard, startPos, aliveAllies[0], -1, true);
                    return ExecuteSpellAndFinalize(spellCard, startPos, validEnemies[0].slotIndex, -1, false);
                }

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"🔄 [{spellCard.name}] Armed! Click ANY highlighted Ally or Enemy monster to invert its ATK/DEF.", spellCard);
                return false;
            }

            if (tmode == SpellTargetMode.EmptySlot)
            {
                if (emptyAllies.Count == 1)
                    return ExecuteSpellAndFinalize(spellCard, startPos, emptyAllies[0], -1, true);

                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = -1;
                pendingSpellPrimarySelected = false;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"💀 [{spellCard.name}] Armed! Click any highlighted EMPTY allied slot to revive into.", spellCard);
                return false;
            }

            // AllyToEmptySlot (#267)
            if (aliveAllies.Count == 1 && emptyAllies.Count == 1)
            {
                return ExecuteSpellAndFinalize(spellCard, startPos, aliveAllies[0], emptyAllies[0], true);
            }
            if (aliveAllies.Count == 1)
            {
                pendingSpellCard = spellCard;
                pendingSpellTargetMode = tmode;
                pendingSpellPrimarySlot = aliveAllies[0];
                pendingSpellPrimarySelected = true;
                pendingSpellStartPos = startPos;
                RefreshAbilityTargetHighlights();
                UpdatePlayCardButtonState();
                LogCombatMessage($"📍 [{spellCard.name}] Step 2/2: Click any highlighted EMPTY allied slot to relocate there.", spellCard);
                return false;
            }

            pendingSpellCard = spellCard;
            pendingSpellTargetMode = tmode;
            pendingSpellPrimarySlot = -1;
            pendingSpellPrimarySelected = false;
            pendingSpellStartPos = startPos;
            RefreshAbilityTargetHighlights();
            UpdatePlayCardButtonState();
            LogCombatMessage($"🔄 [{spellCard.name}] Step 1/2: Click the ALLIED monster you want to relocate.", spellCard);
            return false;
        }

        private void HandleSpellTargetSlotClick(int slotIndex, bool isPlayerSide, BoardSlot slot)
        {
            var gm = GameManager.Instance;
            if (gm == null || pendingSpellCard == null)
            {
                CancelPendingSpellTargeting();
                return;
            }

            var card = pendingSpellCard;
            var mode = pendingSpellTargetMode;
            Vector3 startPos = pendingSpellStartPos != Vector3.zero ? pendingSpellStartPos : GetPlayerHandCardWorldPos(card);

            if (mode == SpellTargetMode.TwoEnemies)
            {
                if (!isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                {
                    if (slot.currentMonster.HasPassiveSubstr("Night Stealth") != null)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🌑 That enemy monster is hidden in Night Stealth and cannot be targeted!");
                        return;
                    }
                    if (!pendingSpellPrimarySelected)
                    {
                        pendingSpellPrimarySlot = slotIndex;
                        pendingSpellPrimarySelected = true;
                        RefreshAbilityTargetHighlights(); // Turns off bracket on 1st enemy; remaining enemies stay highlighted!
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"🎯 [{card.name}] Step 2/2: [{slot.currentMonster.data?.name}] locked! Now click the 2nd highlighted ENEMY monster.");
                        return;
                    }
                    if (slotIndex == pendingSpellPrimarySlot)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🎯 That enemy is already selected! Click a different highlighted ENEMY monster.");
                        return;
                    }
                    ExecuteSpellAndFinalize(card, startPos, pendingSpellPrimarySlot, slotIndex, false);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("🎯 Please click a highlighted ENEMY monster (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.TwoAllies)
            {
                if (isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                {
                    if (!pendingSpellPrimarySelected)
                    {
                        pendingSpellPrimarySlot = slotIndex;
                        pendingSpellPrimarySelected = true;
                        RefreshAbilityTargetHighlights(); // Turns off bracket on 1st ally; remaining allies stay highlighted!
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"✨ [{card.name}] Step 2/2: [{slot.currentMonster.data?.name}] locked! Now click the 2nd highlighted ALLIED monster.");
                        return;
                    }
                    if (slotIndex == pendingSpellPrimarySlot)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("✨ That ally is already selected! Click a different highlighted ALLIED monster.");
                        return;
                    }
                    ExecuteSpellAndFinalize(card, startPos, pendingSpellPrimarySlot, slotIndex, true);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("✨ Please click a highlighted ALLIED monster (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.Enemy)
            {
                if (!isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                {
                    if (slot.currentMonster.HasPassiveSubstr("Night Stealth") != null)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🌑 That enemy monster is hidden in Night Stealth and cannot be targeted!");
                        return;
                    }
                    ExecuteSpellAndFinalize(card, startPos, slotIndex, -1, false);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("🎯 Please click a highlighted ENEMY monster (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.Ally)
            {
                if (isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                {
                    ExecuteSpellAndFinalize(card, startPos, slotIndex, -1, true);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("✨ Please click a highlighted ALLIED monster (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.Any)
            {
                if (slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                {
                    if (!isPlayerSide && slot.currentMonster.HasPassiveSubstr("Night Stealth") != null)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                        LogCombatMessage("🌑 That enemy monster is hidden in Night Stealth and cannot be targeted!");
                        return;
                    }
                    ExecuteSpellAndFinalize(card, startPos, slotIndex, -1, isPlayerSide);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("🔄 Please click any highlighted Ally or Enemy monster (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.EmptySlot)
            {
                if (isPlayerSide && slot != null && !slot.IsOccupied)
                {
                    ExecuteSpellAndFinalize(card, startPos, slotIndex, -1, true);
                    return;
                }
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("💀 Please click a highlighted EMPTY allied slot to revive into (or right-click / press Cancel).");
                return;
            }

            if (mode == SpellTargetMode.AllyToEmptySlot)
            {
                if (!pendingSpellPrimarySelected)
                {
                    if (isPlayerSide && slot != null && slot.IsOccupied && slot.currentMonster != null && slot.currentMonster.IsAlive)
                    {
                        var emptyAllies = GetEmptySlotIndices(gm.humanPlayer);
                        if (emptyAllies.Count == 1)
                        {
                            ExecuteSpellAndFinalize(card, startPos, slotIndex, emptyAllies[0], true);
                            return;
                        }
                        pendingSpellPrimarySlot = slotIndex;
                        pendingSpellPrimarySelected = true;
                        RefreshAbilityTargetHighlights();
                        UpdatePlayCardButtonState();
                        LogCombatMessage($"📍 [{card.name}] Step 2/2: Click any highlighted EMPTY allied slot to relocate [{slot.currentMonster.data.name}] there!");
                        return;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("🔄 Step 1/2: Please click one of your ALLIED monsters to relocate.");
                    return;
                }
                else
                {
                    if (isPlayerSide && slot != null && !slot.IsOccupied)
                    {
                        ExecuteSpellAndFinalize(card, startPos, pendingSpellPrimarySlot, slotIndex, true);
                        return;
                    }
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                    LogCombatMessage("📍 Step 2/2: Please click a highlighted EMPTY allied slot to complete relocation (or right-click to cancel).");
                    return;
                }
            }
        }

        private void OnPlayCardClicked()
        {
            if (IsSelectingSpellTarget)
            {
                CancelPendingSpellTargeting(silent: false);
                UpdatePlayCardButtonState();
                return;
            }
            if (IsSelectingAbilityTarget)
            {
                CancelPendingAbilityTargeting(silent: false);
                UpdatePlayCardButtonState();
                return;
            }

            var gm = GameManager.Instance;
            if (gm == null || !gm.isPlayerTurn) return;

            if (selectedCardForAction != null)
            {
                var chosenCard = selectedCardForAction;
                Vector3 startPos = GetPlayerHandCardWorldPos(chosenCard);
                if (chosenCard.cardType == CardType.Spell)
                {
                    TryStartSpellCast(chosenCard, startPos);
                }
                else if (chosenCard.cardType == CardType.Environment)
                {
                    if (gm.PlayEnvironmentCard(gm.humanPlayer, chosenCard))
                    {
                        LaunchPlayerUtilityCardFlight(chosenCard, startPos);
                        DeselectHandCards();
                        UpdateUI();
                    }
                }
                else if (chosenCard.cardType == CardType.Leader)
                {
                    if (gm.PlayLeaderCard(gm.humanPlayer, chosenCard))
                    {
                        if (playerSpiritController != null) playerSpiritController.TriggerSummonFlare();
                        LaunchPlayerUtilityCardFlight(chosenCard, startPos);
                        DeselectHandCards();
                        UpdateUI();
                    }
                }
                else if (chosenCard.cardType == CardType.Covenant)
                {
                    if (gm.PlayCovenantCard(gm.humanPlayer, chosenCard))
                    {
                        LaunchPlayerUtilityCardFlight(chosenCard, startPos);
                        DeselectHandCards();
                        UpdateUI();
                    }
                }
            }
            else if (selectedBoardSlotIndex >= 0)
            {
                TryActivateBoardAbility(selectedBoardSlotIndex);
            }
        }

        /// <summary>
        /// Direct sacrifice of any card in hand via Right-Click (+1 Power & +1 Mana).
        /// </summary>
        public bool SacrificeCardDirectly(CardData card, Vector3? explicitStartPos = null)
        {
            var gm = GameManager.Instance;
            if (gm == null) return false;

            if (!gm.isPlayerTurn || gm.currentPhase != GamePhase.ActionPhase)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("⚠️ You can only sacrifice cards during your Action Phase!");
                return false;
            }

            if (gm.humanPlayer.hasSacrificedThisTurn)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("⚠️ You already sacrificed a card this turn (1 sacrifice per turn, unbounded Aether).");
                return false;
            }
            if (gm.humanPlayer.denyDrawSacTurns > 0)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                LogCombatMessage("⚠️ Card sacrifice is currently blocked this turn.");
                return false;
            }

            if (card == null) return false;

            Vector3 startPos = explicitStartPos ?? GetPlayerHandCardWorldPos(card);

            if (gm.humanPlayer.SacrificeCard(card))
            {
                MonsterCardGame.Audio.SoundManager.Instance.PlayCardSacrifice();
                LogCombatMessage($"🔥 Sacrificed [{card.name}]! Gained +1 Aether & +1 Mana (Total Aether: {gm.humanPlayer.power}).", card);
                LaunchSacrificeFlight(card, startPos);
                sacrificeAltarFireVfx?.TriggerAltarBurnSurge(2.0f);
                DeselectHandCards();
                UpdateUI();
                gm.EvaluateAutoEndTurn();
                return true;
            }
            else
            {
                int cap = V2CardMechanicsEngine.GetPlayerManaCap(gm.humanPlayer);
                MonsterCardGame.Audio.SoundManager.Instance?.PlayInvalidAction();
                if (gm.humanPlayer.power >= cap)
                    LogCombatMessage($"⚠️ Cannot sacrifice: Active Covenant [{gm.humanPlayer.activeCovenant?.name}] caps your Aether at {cap}!");
                else
                    LogCombatMessage("⚠️ Cannot sacrifice this card right now.");
                return false;
            }
        }

        private void OnSacrificeClicked()
        {
            if (selectedCardForAction != null)
            {
                SacrificeCardDirectly(selectedCardForAction);
            }
            else
            {
                LogCombatMessage("⚠️ Right-Click any card in your hand to sacrifice it!");
            }
        }

        private void OnAttackClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            DeselectHandCards();
            ClearBoardSelection();
            LogCombatMessage("⚔️ Launching Combat Phase! Your monsters charge toward enemy lines...");
            gm.OnPlayerExecuteAttackButton();
            UpdateUI();
        }

        public void OnHourglassEndTurnClicked()
        {
            OnEndTurnClicked();
        }

        private void OnEndTurnClicked()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isPlayerTurn || gm.currentPhase != GamePhase.ActionPhase) return;

            MonsterCardGame.Audio.SoundManager.Instance?.PlayTurnEnd();
            DeselectHandCards();
            ClearBoardSelection();
            LogCombatMessage("⏳ Astral Hourglass activated — passing turn...");
            gm.OnPlayerEndTurn();
            UpdateUI();
        }

        public void ClearCombatLog()
        {
            logEntries.Clear();
            for (int i = 0; i < logEntryObjects.Count; i++)
            {
                if (logEntryObjects[i] != null) Destroy(logEntryObjects[i]);
            }
            logEntryObjects.Clear();

            if (combatLogText != null)
            {
                combatLogText.text = string.Empty;
            }
            if (combatLogScrollRect != null)
            {
                combatLogScrollRect.verticalNormalizedPosition = 1f;
            }
        }

        public void LogCombatMessage(string msg, CardData relatedCard = null)
        {
            if (string.IsNullOrEmpty(msg)) return;

            var gm = GameManager.Instance;
            string formattedMsg = msg;
            if (gm != null && gm.currentTurn > 0 && !msg.StartsWith("[T", StringComparison.Ordinal))
            {
                formattedMsg = $"[T{gm.currentTurn}] {msg}";
            }

            bool shouldAutoScroll = (combatLogScrollRect == null || logEntryObjects.Count <= 5 || combatLogScrollRect.verticalNormalizedPosition <= 0.18f);

            logEntries.Add(formattedMsg);
            while (logEntries.Count > MaxCombatLogEntries)
            {
                logEntries.RemoveAt(0);
            }

            if (combatLogContent != null)
            {
                if (combatLogText != null)
                {
                    combatLogText.text = string.Empty;
                    if (combatLogText.gameObject.activeSelf) combatLogText.gameObject.SetActive(false);
                }

                VerticalLayoutGroup vlg = combatLogContent.GetComponent<VerticalLayoutGroup>();
                if (vlg != null)
                {
                    vlg.childControlWidth = true;
                    vlg.childControlHeight = true;
                    vlg.childForceExpandWidth = true;
                    vlg.childForceExpandHeight = false;
                }

                while (logEntryObjects.Count >= MaxCombatLogEntries)
                {
                    GameObject oldest = logEntryObjects[0];
                    logEntryObjects.RemoveAt(0);
                    if (oldest != null) Destroy(oldest);
                }

                Font rowFont = (combatLogText != null && combatLogText.font != null)
                    ? combatLogText.font
                    : (detailDescText != null ? detailDescText.font : null);

                GameObject rowObj = new GameObject($"LogEntry_{logEntries.Count}", typeof(RectTransform), typeof(Image), typeof(HorizontalLayoutGroup));
                rowObj.transform.SetParent(combatLogContent, false);

                Image rowBg = rowObj.GetComponent<Image>();
                bool isClickable = (relatedCard != null);
                // Ultra-clean minimalist flat-translucent log row strictly bounded inside the Chronicle Marble Tablet (zero overflowing 9-slice plates!)
                rowBg.color = isClickable
                    ? new Color(0.12f, 0.15f, 0.22f, 0.58f)
                    : new Color(0.06f, 0.08f, 0.11f, 0.32f);

                HorizontalLayoutGroup hlg = rowObj.GetComponent<HorizontalLayoutGroup>();
                hlg.childControlWidth = true;
                hlg.childControlHeight = true;
                hlg.childForceExpandWidth = true;
                hlg.childForceExpandHeight = false;
                hlg.childAlignment = TextAnchor.MiddleLeft;
                hlg.spacing = 6f;
                hlg.padding = new RectOffset(8, 8, 6, 6);

                Color accentColor = Color.white;
                if (relatedCard != null)
                {
                    bool isPlayerCard = !msg.Contains("Enemy");
                    accentColor = (relatedCard.cardType == CardType.Leader)
                        ? MonsterArtLoader.GetSpiritCategoryColor(relatedCard, isPlayerCard)
                        : MonsterArtLoader.GetElementColor(relatedCard.element);

                    GameObject barObj = new GameObject("AccentBar", typeof(RectTransform), typeof(Image), typeof(LayoutElement));
                    barObj.transform.SetParent(rowObj.transform, false);
                    barObj.GetComponent<Image>().color = accentColor;
                    LayoutElement barLe = barObj.GetComponent<LayoutElement>();
                    barLe.minWidth = 3f;
                    barLe.preferredWidth = 3f;
                    barLe.flexibleWidth = 0f;
                    barLe.minHeight = 14f;
                    barLe.flexibleHeight = 1f;
                }

                GameObject textObj = new GameObject("LogText", typeof(RectTransform), typeof(Text), typeof(LayoutElement));
                textObj.transform.SetParent(rowObj.transform, false);
                Text entryText = textObj.GetComponent<Text>();
                if (rowFont != null) entryText.font = rowFont;
                entryText.fontSize = 13;
                entryText.lineSpacing = 1.12f;
                entryText.alignment = TextAnchor.MiddleLeft;
                entryText.horizontalOverflow = HorizontalWrapMode.Wrap;
                entryText.verticalOverflow = VerticalWrapMode.Overflow;
                entryText.supportRichText = true;
                entryText.color = isClickable
                    ? new Color(0.94f, 0.97f, 1f, 1f)
                    : new Color(0.80f, 0.86f, 0.94f, 0.95f);
                entryText.text = formattedMsg;
                entryText.raycastTarget = false;

                LayoutElement textLe = textObj.GetComponent<LayoutElement>();
                textLe.flexibleWidth = 1f;
                textLe.minWidth = 40f;

                if (relatedCard != null)
                {
                    Button btn = rowObj.AddComponent<Button>();
                    btn.targetGraphic = rowBg;
                    ColorBlock cb = btn.colors;
                    cb.normalColor = Color.white;
                    cb.highlightedColor = new Color(1.18f, 1.24f, 1.38f, 1f);
                    cb.pressedColor = new Color(0.85f, 0.92f, 1.05f, 1f);
                    btn.colors = cb;

                    CardData capturedCard = relatedCard;
                    btn.onClick.AddListener(() =>
                    {
                        ShowCardDetails(capturedCard);
                        if (MonsterCardGame.Audio.SoundManager.Instance != null)
                            MonsterCardGame.Audio.SoundManager.Instance.PlayCardSelect();
                    });
                }

                logEntryObjects.Add(rowObj);

                Canvas.ForceUpdateCanvases();
                LayoutRebuilder.ForceRebuildLayoutImmediate(combatLogContent);
                Canvas.ForceUpdateCanvases();

                if (shouldAutoScroll && combatLogScrollRect != null)
                {
                    combatLogScrollRect.verticalNormalizedPosition = 0f;
                    if (gameObject.activeInHierarchy)
                    {
                        StartCoroutine(ScrollCombatLogToBottomNextFrame());
                    }
                }
            }
            else if (combatLogText != null)
            {
                combatLogText.text = string.Join("\n", logEntries);
            }
            Debug.Log($"[LOG]: {formattedMsg}");
        }

        private System.Collections.IEnumerator ScrollCombatLogToBottomNextFrame()
        {
            yield return null;
            if (combatLogContent != null)
            {
                Canvas.ForceUpdateCanvases();
                LayoutRebuilder.ForceRebuildLayoutImmediate(combatLogContent);
                Canvas.ForceUpdateCanvases();
            }
            if (combatLogScrollRect != null)
            {
                combatLogScrollRect.verticalNormalizedPosition = 0f;
            }
        }

        public void ShowBanner(string text, Color color, float duration = 1.15f)
        {
            if (!IsBattleScreenVisible || string.IsNullOrWhiteSpace(text)) return;
            if (IsCovenantVfxActive)
            {
                deferredBannersWhileVfx.Enqueue(() => ShowBanner(text, color, duration));
                return;
            }

            // Strip raw emoji prefixes for a crisp Marble & Moon-Silver ribbon; shorten verbose mana warnings to "Insufficient Mana"
            bool isWarning = text.Contains("⚠️") || text.Contains("🚫");
            string cleanText = text.Replace("⚠️", "").Replace("🚫", "").Replace("🟢", "").Replace("🔴", "").Trim();
            if (cleanText.IndexOf("insufficient mana", StringComparison.OrdinalIgnoreCase) >= 0 ||
                cleanText.IndexOf("not enough mana", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                cleanText = "Insufficient Mana";
            }
            float finalDur = isWarning ? Mathf.Max(duration, 1.45f) : duration;

            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                StartCoroutine(BattleAnimations.AnimateTurnBanner(canvas, cleanText, color, finalDur));
            }
        }

        public void ShowSpellBanner(CardData spellCard, string casterName, bool casterIsHuman = true, int primaryTargetSlot = -1, bool primaryTargetIsAlly = false)
        {
            if (!IsBattleScreenVisible) return;
            // Auto-inspect enemy spells in Left-Wing Inspector
            if (spellCard != null && !casterIsHuman)
            {
                ShowCardDetails(spellCard);
            }

            // Pyro Playstyle: Concept 1 (0.50s Ember Incineration) -> seamlessly launches exact symmetric archetype impact!
            if (spellCard != null && string.Equals(spellCard.playstyle, "Pyro", StringComparison.OrdinalIgnoreCase))
            {
                PlayPyroCardActivationVfx(spellCard, casterIsHuman, primaryTargetSlot, primaryTargetIsAlly);
                return;
            }

            // Arcane Playstyle: Center-Outward Crystalline Lightning Vaporization -> Real-Time GPU Arcane VFX!
            if (spellCard != null && string.Equals(spellCard.playstyle, "Arcane", StringComparison.OrdinalIgnoreCase))
            {
                var arcaneArch = ResolveArcaneArchetype(spellCard);
                if (arcaneArch != ArcaneSpellVFX.ArcaneSpellArchetype.None)
                {
                    PlayArcaneCardActivationVfx(spellCard, arcaneArch, casterIsHuman, primaryTargetSlot, primaryTargetIsAlly);
                    return;
                }
            }

            // Alpha Playstyle: Rising Emerald-Gold Botanical Light Sublimation -> Real-Time GPU Alpha VFX!
            if (spellCard != null && string.Equals(spellCard.playstyle, "Alpha", StringComparison.OrdinalIgnoreCase))
            {
                var alphaArch = ResolveAlphaArchetype(spellCard);
                if (alphaArch != AlphaSpellVFX.AlphaSpellArchetype.None)
                {
                    PlayAlphaCardActivationVfx(spellCard, alphaArch, casterIsHuman, primaryTargetSlot, primaryTargetIsAlly);
                    return;
                }
            }

            // Sparta Playstyle: Forged-Steel Bilateral Clamp & Frost Shatter -> Real-Time GPU Sparta VFX!
            if (spellCard != null && string.Equals(spellCard.playstyle, "Sparta", StringComparison.OrdinalIgnoreCase))
            {
                var spartaArch = ResolveSpartaArchetype(spellCard);
                if (spartaArch != SpartaSpellVFX.SpartaSpellArchetype.None)
                {
                    PlaySpartaCardActivationVfx(spellCard, spartaArch, casterIsHuman, primaryTargetSlot, primaryTargetIsAlly);
                    return;
                }
            }

            // All other playstyles remain clean zero-VFX reveal until each style is designed
            PlayCleanSpellCardReveal(spellCard, casterIsHuman);
        }

        private static SpartaSpellVFX.SpartaSpellArchetype ResolveSpartaArchetype(CardData spellCard)
        {
            if (spellCard == null) return SpartaSpellVFX.SpartaSpellArchetype.None;
            switch (spellCard.id)
            {
                // Group 1: SpartaManaSiege (6 cards: #205, #214, #215, #217, #221, #226) — Rebuilt with Dark-Fantasy Glacial Iron Magic
                case 205: case 214: case 215: case 217: case 221: case 226:
                    return SpartaSpellVFX.SpartaSpellArchetype.ManaSiege;
                // Groups 2-7 paused until Group 1 visual identity & palette are approved, then rebuilt to the same AAA organic standard
                default:
                    return SpartaSpellVFX.SpartaSpellArchetype.None;
            }
        }

        private void PlaySpartaCardActivationVfx(
            CardData spellCard,
            SpartaSpellVFX.SpartaSpellArchetype archetype,
            bool casterIsHuman,
            int primaryTargetSlot,
            bool primaryTargetIsAlly)
        {
            if (spellCard == null) return;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            if (layer == null) return;

            Vector3 centerPos = GetCenterArenaWorldPos();
            Vector3 startPos = casterIsHuman
                ? GetPlayerHandCardWorldPos(spellCard)
                : (enemyHandContainer != null ? enemyHandContainer.position : GetDeckOriginWorldPos(false));

            var gm = GameManager.Instance;
            bool defenderIsPlayer = !casterIsHuman;
            PlayerState defenderState = gm != null ? (defenderIsPlayer ? gm.humanPlayer : gm.aiPlayer) : null;
            SlotView[] defenderSlots  = defenderIsPlayer ? playerSlotViews : enemySlotViews;

            Vector3 defenderDeckPos = GetDeckOriginWorldPos(defenderIsPlayer);
            Vector3 casterDeckPos   = GetDeckOriginWorldPos(casterIsHuman);

            Vector3 defenderHandPos = defenderIsPlayer
                ? (playerHandContainer != null ? playerHandContainer.position : centerPos + new Vector3(0f, -240f, 0f))
                : (enemyHandContainer  != null ? enemyHandContainer.position  : centerPos + new Vector3(0f, 240f, 0f));

            RectTransform defGyAnchor = defenderIsPlayer ? playerGraveyardAnchor : enemyGraveyardAnchor;
            Vector3 defenderGraveyardPos = defGyAnchor != null
                ? defGyAnchor.position
                : (defenderDeckPos + new Vector3(defenderIsPlayer ? -80f : 80f, 0f, 0f));

            // Opponent's Turn Mana & Permanent Aether Gem positions
            Text defManaTxt = defenderIsPlayer
                ? (playerPowerText != null ? playerPowerText : playerAetherText)
                : (enemyPowerText  != null ? enemyPowerText  : enemyAetherText);
            Vector3 defenderManaPos = defManaTxt != null
                ? defManaTxt.transform.position
                : (defenderIsPlayer
                    ? (playerPowerAnchor != null ? playerPowerAnchor.position : defenderDeckPos)
                    : (enemyPowerAnchor  != null ? enemyPowerAnchor.position  : defenderDeckPos));

            Text defAetherTxt = defenderIsPlayer
                ? (playerAetherText != null ? playerAetherText : playerPowerText)
                : (enemyAetherText  != null ? enemyAetherText  : enemyPowerText);
            Vector3 defenderAetherPos = defAetherTxt != null ? defAetherTxt.transform.position : defenderManaPos;

            // Caster's Turn Mana position (for #215 Power Siphon Rift)
            Text casterManaTxt = casterIsHuman
                ? (playerPowerText != null ? playerPowerText : playerAetherText)
                : (enemyPowerText  != null ? enemyPowerText  : enemyAetherText);
            Vector3 casterManaPos = casterManaTxt != null
                ? casterManaTxt.transform.position
                : (casterIsHuman
                    ? (playerPowerAnchor != null ? playerPowerAnchor.position : casterDeckPos)
                    : (enemyPowerAnchor  != null ? enemyPowerAnchor.position  : casterDeckPos));

            // Opponent & Caster Commander Portrait positions
            Transform defLeaderTr = GetLeaderTransform(defenderIsPlayer);
            Vector3 defenderLeaderFallback = defLeaderTr != null
                ? defLeaderTr.position
                : (centerPos + new Vector3(0f, defenderIsPlayer ? -260f : 260f, 0f));
            Image defAvatarImg = defenderIsPlayer ? playerAvatarImage : enemyAvatarImage;
            Vector3 defenderCommanderPos = (defAvatarImg != null) ? defAvatarImg.transform.position : defenderLeaderFallback;

            Transform casterLeaderTr = GetLeaderTransform(casterIsHuman);
            Vector3 casterLeaderFallback = casterLeaderTr != null
                ? casterLeaderTr.position
                : (centerPos + new Vector3(0f, casterIsHuman ? -260f : 260f, 0f));
            Image casterAvatarImg = casterIsHuman ? playerAvatarImage : enemyAvatarImage;
            Vector3 casterCommanderPos = (casterAvatarImg != null) ? casterAvatarImg.transform.position : casterLeaderFallback;

            // Opponent Covenant & Leader Card Art slots (for Group #7: #213, #219, #227, #229)
            Image defCovImg = defenderIsPlayer ? playerCovenantCardArt : enemyCovenantCardArt;
            Button defCovBtn = defenderIsPlayer ? playerCovenantSlotButton : enemyCovenantSlotButton;
            Vector3 defenderCovenantPos = (defCovImg != null)
                ? defCovImg.transform.position
                : (defCovBtn != null ? defCovBtn.transform.position : defenderCommanderPos + new Vector3(130f, 0f, 0f));

            Image defLeaderCardImg = defenderIsPlayer ? playerLeaderCardArt : enemyLeaderCardArt;
            Vector3 defenderLeaderCardPos = (defLeaderCardImg != null) ? defLeaderCardImg.transform.position : defenderCommanderPos;

            // Opponent Board Row geometry & occupied slots
            Vector3 defRowLeft  = (defenderSlots != null && defenderSlots.Length >= 6 && defenderSlots[0] != null) ? defenderSlots[0].transform.position : (centerPos + new Vector3(-340f, defenderIsPlayer ? -140f : 140f, 0f));
            Vector3 defRowRight = (defenderSlots != null && defenderSlots.Length >= 6 && defenderSlots[5] != null) ? defenderSlots[5].transform.position : (centerPos + new Vector3(340f, defenderIsPlayer ? -140f : 140f, 0f));
            Vector3 defRowMid   = (defRowLeft + defRowRight) * 0.5f;
            float defRowWidth   = Mathf.Max(760f, Vector3.Distance(defRowLeft, defRowRight) + 240f);

            List<Vector3> occupiedEnemySlots = new List<Vector3>();
            if (defenderState != null && defenderState.slots != null && defenderSlots != null)
            {
                for (int si = 0; si < Mathf.Min(6, Mathf.Min(defenderState.slots.Length, defenderSlots.Length)); si++)
                {
                    var m = defenderState.slots[si]?.currentMonster;
                    if (m != null && m.IsAlive && defenderSlots[si] != null)
                        occupiedEnemySlots.Add(defenderSlots[si].transform.position);
                }
            }

            // Single enemy target position (Group #3)
            int resolvedEnemySlot = primaryTargetSlot >= 0 ? primaryTargetSlot : FindFirstOccupiedSlot(defenderState);
            Vector3 targetEnemyPos = (resolvedEnemySlot >= 0 && defenderSlots != null && resolvedEnemySlot < defenderSlots.Length && defenderSlots[resolvedEnemySlot] != null)
                ? defenderSlots[resolvedEnemySlot].transform.position
                : defRowMid;

            // Group #4 target slot positions (#201 empty slot, #206 T1-3 monster, #212 flanks 0&5, #216 center 2&3)
            List<Vector3> frostLockPositions = new List<Vector3>();
            if (archetype == SpartaSpellVFX.SpartaSpellArchetype.FrostLaneLock && defenderSlots != null && defenderSlots.Length >= 6)
            {
                if (spellCard.id == 212) // Spartan Hook: Flank Slots 1 & 6 (indices 0 & 5)
                {
                    if (defenderSlots[0] != null) frostLockPositions.Add(defenderSlots[0].transform.position);
                    if (defenderSlots[5] != null) frostLockPositions.Add(defenderSlots[5].transform.position);
                }
                else if (spellCard.id == 216) // Vanguard Freeze: Center Slots 3 & 4 (indices 2 & 3)
                {
                    if (defenderSlots[2] != null) frostLockPositions.Add(defenderSlots[2].transform.position);
                    if (defenderSlots[3] != null) frostLockPositions.Add(defenderSlots[3].transform.position);
                }
                else if (spellCard.id == 201) // Lane Shackle: Empty enemy slot
                {
                    int emptyIdx = primaryTargetSlot;
                    if (emptyIdx < 0 && defenderState != null && defenderState.slots != null)
                    {
                        for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                        {
                            if (defenderState.slots[si]?.currentMonster == null) { emptyIdx = si; break; }
                        }
                    }
                    if (emptyIdx < 0) emptyIdx = 0;
                    if (emptyIdx < defenderSlots.Length && defenderSlots[emptyIdx] != null)
                        frostLockPositions.Add(defenderSlots[emptyIdx].transform.position);
                }
                else // #206 Frost Pin: Single enemy monster
                {
                    frostLockPositions.Add(targetEnemyPos);
                }
            }

            // Group #6 (#211 Forced Recall & #224 Titan Banish Bounce): Capture held-card visuals BEFORE spell resolves!
            List<(Vector3 startPos, GameObject heldVisual)> recallTargets = new List<(Vector3, GameObject)>();
            if (archetype == SpartaSpellVFX.SpartaSpellArchetype.ForcedRecall && defenderState != null && defenderState.slots != null && defenderSlots != null)
            {
                if (spellCard.id == 211)
                {
                    int rSlot = primaryTargetSlot;
                    if (rSlot < 0)
                    {
                        for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                        {
                            var m = defenderState.slots[si]?.currentMonster;
                            if (m == null || !m.IsAlive || m.spellImmuneGranted) continue;
                            int mt = m.data != null ? (m.data.tier_num > 0 ? m.data.tier_num : m.data.cost) : 1;
                            if (mt <= 3) { rSlot = si; break; }
                        }
                    }
                    if (rSlot < 0) rSlot = resolvedEnemySlot;
                    if (rSlot >= 0 && rSlot < defenderSlots.Length && defenderSlots[rSlot] != null)
                    {
                        var m = defenderState.slots[rSlot]?.currentMonster;
                        GameObject hv = (m != null && m.data != null) ? CreateFlyingCardVisual(m.data, false, out _) : null;
                        if (hv != null)
                        {
                            hv.transform.position = defenderSlots[rSlot].transform.position;
                            activeFlightVisuals.Add(hv);
                        }
                        recallTargets.Add((defenderSlots[rSlot].transform.position, hv));
                    }
                }
                else if (spellCard.id == 224) // Titan Banish Bounce: 2 strongest non-Spell-Immune enemy monsters
                {
                    var candidates = new List<(int atk, int def, int slot, CardData data)>();
                    for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                    {
                        var m = defenderState.slots[si]?.currentMonster;
                        if (m == null || !m.IsAlive || m.spellImmuneGranted) continue;
                        candidates.Add((m.GetEffectiveAtk(null), m.currentDef, si, m.data));
                    }
                    candidates.Sort((a, b) => a.atk != b.atk ? b.atk.CompareTo(a.atk) : b.def.CompareTo(a.def));
                    int take = Mathf.Min(2, candidates.Count);
                    for (int ci = 0; ci < take; ci++)
                    {
                        int si = candidates[ci].slot;
                        if (si >= 0 && si < defenderSlots.Length && defenderSlots[si] != null)
                        {
                            GameObject hv = candidates[ci].data != null ? CreateFlyingCardVisual(candidates[ci].data, false, out _) : null;
                            if (hv != null)
                            {
                                hv.transform.position = defenderSlots[si].transform.position;
                                activeFlightVisuals.Add(hv);
                            }
                            recallTargets.Add((defenderSlots[si].transform.position, hv));
                        }
                    }
                }
            }

            if (spellCard.id == 217 || spellCard.id == 230)
            {
                float cardLaunchTime = (casterIsHuman ? 0.19f : 0.25f) + (casterIsHuman ? 0.06f : 0.30f) + 0.28f;
                HoldLeaderHpVisualUntilImpact(defenderIsPlayer, cardLaunchTime + 0.48f);
            }

            int tier = spellCard.tier_num > 0 ? spellCard.tier_num : spellCard.cost;

            var visual = CreateFlyingCardVisual(spellCard, false, out _);
            if (visual == null) return;
            activeFlightVisuals.Add(visual);

            StartCoroutine(SpartaSpellVFX.AnimateSpartaCardActivation(
                this,
                visual,
                layer,
                startPos,
                centerPos,
                casterIsHuman,
                () => activeFlightVisuals.Remove(visual),
                () =>
                {
                    if (archetype == SpartaSpellVFX.SpartaSpellArchetype.ManaSiege)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaManaSiege(
                            this,
                            layer,
                            defenderManaPos,
                            defenderAetherPos,
                            casterManaPos,
                            defenderCommanderPos,
                            spellCard.id,
                            tier));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.HandDeckSiege)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaHandDeckSiege(
                            this,
                            layer,
                            defenderHandPos,
                            defenderDeckPos,
                            defenderGraveyardPos,
                            defenderAetherPos,
                            defenderCommanderPos,
                            casterIsHuman,
                            spellCard.id));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.SingleControl)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaSingleControl(
                            this,
                            layer,
                            targetEnemyPos,
                            spellCard.id,
                            tier));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.FrostLaneLock)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaFrostLaneLock(
                            this,
                            layer,
                            frostLockPositions,
                            spellCard.id));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.BoardSilencePurge)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaBoardSilencePurge(
                            this,
                            layer,
                            defRowMid,
                            defRowWidth,
                            occupiedEnemySlots,
                            casterIsHuman,
                            spellCard.id));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.ForcedRecall)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaForcedRecall(
                            this,
                            layer,
                            recallTargets,
                            defenderHandPos,
                            casterIsHuman,
                            (hv) => activeFlightVisuals.Remove(hv)));
                    }
                    else if (archetype == SpartaSpellVFX.SpartaSpellArchetype.RelicShatter)
                    {
                        StartCoroutine(SpartaSpellVFX.AnimateSpartaRelicShatter(
                            this,
                            layer,
                            defenderCovenantPos,
                            defenderLeaderCardPos,
                            defenderCommanderPos,
                            casterCommanderPos,
                            spellCard.id));
                    }
                }));
        }

        private static AlphaSpellVFX.AlphaSpellArchetype ResolveAlphaArchetype(CardData spellCard)
        {
            if (spellCard == null) return AlphaSpellVFX.AlphaSpellArchetype.None;
            switch (spellCard.id)
            {
                // Group 1: AlphaCommanderHeal (7 cards)
                case 171: case 178: case 182: case 184: case 187: case 189: case 197:
                    return AlphaSpellVFX.AlphaSpellArchetype.CommanderHeal;
                // Group 2: AlphaSingleAllyHeal (4 cards)
                case 172: case 173: case 179: case 198:
                    return AlphaSpellVFX.AlphaSpellArchetype.SingleAllyHeal;
                // Group 3: AlphaAllyBlessingWard (5 cards)
                case 174: case 180: case 186: case 188: case 190:
                    return AlphaSpellVFX.AlphaSpellArchetype.AllyBlessingWard;
                // Group 4: AlphaBoardHealCleanse (7 cards)
                case 175: case 176: case 183: case 185: case 192: case 193: case 199:
                    return AlphaSpellVFX.AlphaSpellArchetype.BoardHealCleanse;
                // Group 5: AlphaGrandSanctuary (3 cards: #195, #196, #200)
                case 195: case 196: case 200:
                    return AlphaSpellVFX.AlphaSpellArchetype.GrandSanctuary;
                // Group 6: AlphaRadiantSmiteSiphon (3 cards: #177, #191, #194)
                case 177: case 191: case 194:
                    return AlphaSpellVFX.AlphaSpellArchetype.RadiantSmiteSiphon;
                // Group 7: AlphaAllyRescue (1 card: #181 Dawn Radiance)
                case 181:
                    return AlphaSpellVFX.AlphaSpellArchetype.AllyRescue;
                default:
                    return AlphaSpellVFX.AlphaSpellArchetype.None;
            }
        }

        private void PlayAlphaCardActivationVfx(
            CardData spellCard,
            AlphaSpellVFX.AlphaSpellArchetype archetype,
            bool casterIsHuman,
            int primaryTargetSlot,
            bool primaryTargetIsAlly)
        {
            if (spellCard == null) return;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            if (layer == null) return;

            Vector3 centerPos = GetCenterArenaWorldPos();
            Vector3 startPos = casterIsHuman
                ? GetPlayerHandCardWorldPos(spellCard)
                : (enemyHandContainer != null ? enemyHandContainer.position : GetDeckOriginWorldPos(false));

            var gm = GameManager.Instance;
            PlayerState casterState   = gm != null ? (casterIsHuman ? gm.humanPlayer : gm.aiPlayer) : null;
            PlayerState defenderState = gm != null ? (casterIsHuman ? gm.aiPlayer : gm.humanPlayer) : null;
            SlotView[] allySlots      = casterIsHuman ? playerSlotViews : enemySlotViews;
            SlotView[] defenderSlots  = casterIsHuman ? enemySlotViews  : playerSlotViews;

            Vector3 casterHandPos = casterIsHuman
                ? (playerHandContainer != null ? playerHandContainer.position : centerPos + new Vector3(0f, -240f, 0f))
                : (enemyHandContainer != null ? enemyHandContainer.position : centerPos + new Vector3(0f, 240f, 0f));

            Transform defLeaderTr = GetLeaderTransform(!casterIsHuman);
            Vector3 defenderLeaderPos = defLeaderTr != null
                ? defLeaderTr.position
                : (centerPos + new Vector3(0f, casterIsHuman ? 260f : -260f, 0f));

            Transform casterLeaderTr = GetLeaderTransform(casterIsHuman);
            Vector3 casterLeaderPos = casterLeaderTr != null
                ? casterLeaderTr.position
                : (centerPos + new Vector3(0f, casterIsHuman ? -260f : 260f, 0f));
            Image casterAvatarImg = casterIsHuman ? playerAvatarImage : enemyAvatarImage;
            Vector3 casterPortraitPos = (casterAvatarImg != null) ? casterAvatarImg.transform.position : casterLeaderPos;

            Vector3 allyRowLeft  = (allySlots != null && allySlots.Length >= 6 && allySlots[0] != null) ? allySlots[0].transform.position : (centerPos + new Vector3(-340f, casterIsHuman ? -140f : 140f, 0f));
            Vector3 allyRowRight = (allySlots != null && allySlots.Length >= 6 && allySlots[5] != null) ? allySlots[5].transform.position : (centerPos + new Vector3(340f, casterIsHuman ? -140f : 140f, 0f));
            Vector3 allyRowMid   = (allyRowLeft + allyRowRight) * 0.5f;
            float allyRowWidth   = Mathf.Max(720f, Vector3.Distance(allyRowLeft, allyRowRight) + 220f);

            // Collect living ally positions (sorted by highest currentDef for #197 Restoring Meteor)
            List<Vector3> allySourcePts = new List<Vector3>();
            if (casterState != null && casterState.slots != null && allySlots != null)
            {
                var pairs = new List<(int def, Vector3 pos)>();
                for (int si = 0; si < Mathf.Min(6, Mathf.Min(casterState.slots.Length, allySlots.Length)); si++)
                {
                    var m = casterState.slots[si]?.currentMonster;
                    if (m != null && m.IsAlive && allySlots[si] != null)
                        pairs.Add((m.currentDef, allySlots[si].transform.position));
                }
                if (spellCard.id == 197)
                    pairs.Sort((a, b) => b.def.CompareTo(a.def));
                foreach (var pr in pairs) allySourcePts.Add(pr.pos);
            }

            // Resolve target ally slot (for #179 Gentle Renewal: auto-pick most injured ally!)
            int resolvedAllySlot = primaryTargetSlot;
            if (spellCard.id == 179 && casterState != null && casterState.slots != null)
            {
                int mostInjuredSlot = -1, maxMissing = -1;
                for (int si = 0; si < Mathf.Min(6, casterState.slots.Length); si++)
                {
                    var m = casterState.slots[si]?.currentMonster;
                    if (m == null || !m.IsAlive) continue;
                    int missing = Mathf.Max(0, m.baseDef - m.currentDef);
                    if (missing > maxMissing) { maxMissing = missing; mostInjuredSlot = si; }
                }
                if (mostInjuredSlot >= 0) resolvedAllySlot = mostInjuredSlot;
            }
            if (resolvedAllySlot < 0) resolvedAllySlot = FindFirstOccupiedSlot(casterState);
            SlotView targetAllySlotView = (resolvedAllySlot >= 0 && allySlots != null && resolvedAllySlot < allySlots.Length)
                ? allySlots[resolvedAllySlot]
                : null;
            Vector3 targetAllyPos = (targetAllySlotView != null)
                ? targetAllySlotView.transform.position
                : (centerPos + new Vector3(0f, casterIsHuman ? -140f : 140f, 0f));

            // Resolve enemy target for Group 6 (#177 targeted enemy, #191 strongest enemy monster)
            int resolvedEnemySlot = primaryTargetSlot;
            if (spellCard.id == 191 && defenderState != null && defenderState.slots != null)
            {
                int bestS = -1, bestScore = -1;
                for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                {
                    var m = defenderState.slots[si]?.currentMonster;
                    if (m == null || !m.IsAlive) continue;
                    int sc = m.GetEffectiveAtk(null) * 100 + m.currentDef;
                    if (sc > bestScore) { bestScore = sc; bestS = si; }
                }
                if (bestS >= 0) resolvedEnemySlot = bestS;
            }
            if (resolvedEnemySlot < 0) resolvedEnemySlot = FindFirstOccupiedSlot(defenderState);
            Vector3 targetEnemyPos = (resolvedEnemySlot >= 0 && defenderSlots != null && resolvedEnemySlot < defenderSlots.Length && defenderSlots[resolvedEnemySlot] != null)
                ? defenderSlots[resolvedEnemySlot].transform.position
                : (centerPos + new Vector3(0f, casterIsHuman ? 140f : -140f, 0f));

            // For #181 Dawn Radiance: hold a pixel-exact detached visual of the rescued ally on its slot until Dawn Vapor lifts it home!
            GameObject heldRescueVisual = null;
            if (spellCard.id == 181 && resolvedAllySlot >= 0 && casterState != null && casterState.slots != null && targetAllySlotView != null)
            {
                var rm = casterState.slots[resolvedAllySlot]?.currentMonster;
                if (rm != null && rm.data != null)
                {
                    heldRescueVisual = CreateFlyingCardVisual(rm.data, false, out _);
                    if (heldRescueVisual != null)
                    {
                        var rrt = heldRescueVisual.GetComponent<RectTransform>();
                        var srcRt = targetAllySlotView.TokenRectTransform;
                        if (rrt != null && srcRt != null && srcRt.rect.width > 10f && srcRt.rect.height > 10f)
                            rrt.sizeDelta = srcRt.rect.size;
                        if (srcRt != null && layer != null)
                        {
                            Vector3 srcLs = srcRt.lossyScale;
                            Vector3 dstLs = layer.lossyScale;
                            float sx = Mathf.Abs(dstLs.x) > 0.0001f ? (srcLs.x / dstLs.x) : 1f;
                            float sy = Mathf.Abs(dstLs.y) > 0.0001f ? (srcLs.y / dstLs.y) : 1f;
                            heldRescueVisual.transform.localScale = new Vector3(sx, sy, 1f);
                        }
                        heldRescueVisual.transform.position = targetAllyPos;
                        activeFlightVisuals.Add(heldRescueVisual);
                    }
                }
            }

            if (archetype == AlphaSpellVFX.AlphaSpellArchetype.RadiantSmiteSiphon)
            {
                float cardLaunchTime = (casterIsHuman ? 0.20f : 0.26f) + (casterIsHuman ? 0.06f : 0.32f) + 0.31f;
                float impactOffset = (spellCard.id == 191) ? 0.24f : 0.14f;
                pendingSpellDeathDelay = cardLaunchTime + impactOffset;
                pendingSpellDeathFrame = Time.frameCount;
                if (spellCard.id == 194)
                    HoldLeaderHpVisualUntilImpact(!casterIsHuman, cardLaunchTime + 0.18f);
            }

            int tier = spellCard.tier_num > 0 ? spellCard.tier_num : spellCard.cost;

            var visual = CreateFlyingCardVisual(spellCard, false, out _);
            if (visual == null) return;
            activeFlightVisuals.Add(visual);

            StartCoroutine(AlphaSpellVFX.AnimateAlphaCardActivation(
                this,
                visual,
                layer,
                startPos,
                centerPos,
                casterIsHuman,
                () => activeFlightVisuals.Remove(visual),
                () =>
                {
                    if (archetype == AlphaSpellVFX.AlphaSpellArchetype.CommanderHeal)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaCommanderHeal(
                            this,
                            layer,
                            centerPos,
                            casterLeaderPos,
                            allySourcePts,
                            spellCard.id,
                            tier));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.SingleAllyHeal)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaSingleAllyHeal(
                            this,
                            layer,
                            casterLeaderPos,
                            targetAllyPos,
                            spellCard.id));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.AllyBlessingWard)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaAllyBlessingWard(
                            this,
                            layer,
                            casterLeaderPos,
                            targetAllyPos,
                            spellCard.id));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.BoardHealCleanse)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaBoardHealCleanse(
                            this,
                            layer,
                            allyRowMid,
                            allyRowWidth,
                            casterPortraitPos,
                            allySourcePts,
                            spellCard.id));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.GrandSanctuary)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaGrandSanctuary(
                            this,
                            layer,
                            allyRowMid,
                            allyRowWidth,
                            casterPortraitPos,
                            allySourcePts,
                            spellCard.id,
                            casterIsHuman));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.RadiantSmiteSiphon)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaRadiantSmiteSiphon(
                            this,
                            layer,
                            centerPos,
                            casterPortraitPos,
                            targetAllyPos,
                            targetEnemyPos,
                            defenderLeaderPos,
                            spellCard.id));
                    }
                    else if (archetype == AlphaSpellVFX.AlphaSpellArchetype.AllyRescue)
                    {
                        StartCoroutine(AlphaSpellVFX.AnimateAlphaAllyRescue(
                            this,
                            layer,
                            targetAllyPos,
                            casterHandPos,
                            heldRescueVisual,
                            () => { if (heldRescueVisual != null) activeFlightVisuals.Remove(heldRescueVisual); }));
                    }
                }));
        }

        private static ArcaneSpellVFX.ArcaneSpellArchetype ResolveArcaneArchetype(CardData spellCard)
        {
            if (spellCard == null) return ArcaneSpellVFX.ArcaneSpellArchetype.None;
            switch (spellCard.id)
            {
                // Group 1: ArcaneManaSurge (5 cards)
                case 441: case 448: case 454: case 456: case 467:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.ManaSurge;
                // Group 2: ArcaneDrawTutor (5 cards)
                case 442: case 446: case 447: case 453: case 463:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.DrawTutor;
                // Group 3: ArcaneHandEmpower (6 cards: Discount #443/#451/#459 + Echo/Copy #452/#457/#465)
                case 443: case 451: case 452: case 457: case 459: case 465:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.HandEmpower;
                // Group 4: ArcaneSingleStrike (3 cards: #444 Mana Overload, #460 Archive of Wisdom, #469 Arcane Apocalypse)
                case 444: case 460: case 469:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.SingleStrike;
                // Group 5: ArcaneCommanderBeam (1 card: #455 Mind Storm)
                case 455:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.CommanderBeam;
                // Group 6: ArcaneMultiVolley (4 cards: #450 Arcane Bolt, #458 Arcane Cleave, #461 Starfall Volley, #462 Divine Power Burst)
                case 450: case 458: case 461: case 462:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.MultiVolley;
                // Group 7: ArcaneRowTempest (5 cards: #445, #464, #466, #468, #470)
                case 445: case 464: case 466: case 468: case 470:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.RowTempest;
                // Group 8: ArcaneAllySurge (1 card: #449 Mana Recycler)
                case 449:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.AllySurge;
                default:
                    return ArcaneSpellVFX.ArcaneSpellArchetype.None;
            }
        }

        private void PlayArcaneCardActivationVfx(
            CardData spellCard,
            ArcaneSpellVFX.ArcaneSpellArchetype archetype,
            bool casterIsHuman,
            int primaryTargetSlot,
            bool primaryTargetIsAlly)
        {
            if (spellCard == null) return;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            if (layer == null) return;

            Vector3 centerPos = GetCenterArenaWorldPos();
            Vector3 startPos = casterIsHuman
                ? GetPlayerHandCardWorldPos(spellCard)
                : (enemyHandContainer != null ? enemyHandContainer.position : GetDeckOriginWorldPos(false));

            Vector3 deckPos = GetDeckOriginWorldPos(casterIsHuman);
            Vector3 handPos = casterIsHuman
                ? (playerHandContainer != null ? playerHandContainer.position : centerPos + new Vector3(0f, -240f, 0f))
                : (enemyHandContainer != null ? enemyHandContainer.position : centerPos + new Vector3(0f, 240f, 0f));
            Vector3 defenderHandPos = casterIsHuman
                ? (enemyHandContainer != null ? enemyHandContainer.position : centerPos + new Vector3(0f, 240f, 0f))
                : (playerHandContainer != null ? playerHandContainer.position : centerPos + new Vector3(0f, -240f, 0f));

            bool defenderIsPlayer = !casterIsHuman;
            SlotView[] defenderSlots = defenderIsPlayer ? playerSlotViews : enemySlotViews;
            SlotView[] allySlots     = casterIsHuman    ? playerSlotViews : enemySlotViews;
            var gm = GameManager.Instance;
            PlayerState defenderState = gm != null ? (defenderIsPlayer ? gm.humanPlayer : gm.aiPlayer) : null;
            PlayerState casterState   = gm != null ? (casterIsHuman ? gm.humanPlayer : gm.aiPlayer) : null;

            Vector3 defRowLeft  = (defenderSlots != null && defenderSlots.Length >= 6 && defenderSlots[0] != null) ? defenderSlots[0].transform.position : (centerPos + new Vector3(-340f, casterIsHuman ? 140f : -140f, 0f));
            Vector3 defRowRight = (defenderSlots != null && defenderSlots.Length >= 6 && defenderSlots[5] != null) ? defenderSlots[5].transform.position : (centerPos + new Vector3(340f, casterIsHuman ? 140f : -140f, 0f));
            Vector3 defRowMid   = (defRowLeft + defRowRight) * 0.5f;
            float defRowWidth   = Mathf.Max(720f, Vector3.Distance(defRowLeft, defRowRight) + 220f);

            int resolvedAllySlot = primaryTargetSlot >= 0 ? primaryTargetSlot : FindFirstOccupiedSlot(casterState);
            Vector3 targetAllyPos = (resolvedAllySlot >= 0 && allySlots != null && resolvedAllySlot < allySlots.Length && allySlots[resolvedAllySlot] != null)
                ? allySlots[resolvedAllySlot].transform.position
                : (centerPos + new Vector3(0f, casterIsHuman ? -140f : 140f, 0f));

            // Resolve single-strike enemy target slot (for #444, #469, and #460 highest-Tier T1-5 enemy)
            int resolvedEnemySlot = primaryTargetSlot;
            MonsterInstance bouncedMonster = null;
            if (spellCard.id == 460 && defenderState != null && defenderState.slots != null)
            {
                int bestSlot = -1, bestTier = -1, bestAtk = -1;
                for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                {
                    var m = defenderState.slots[si]?.currentMonster;
                    if (m == null || !m.IsAlive || m.spellImmuneGranted || m.IsLocked) continue;
                    int mt = m.data != null ? (m.data.tier_num > 0 ? m.data.tier_num : m.data.cost) : 1;
                    if (mt > 5) continue;
                    int ma = m.GetEffectiveAtk(null);
                    if (mt > bestTier || (mt == bestTier && ma > bestAtk))
                    {
                        bestTier = mt; bestAtk = ma; bestSlot = si; bouncedMonster = m;
                    }
                }
                if (bestSlot >= 0) resolvedEnemySlot = bestSlot;
            }
            if (resolvedEnemySlot < 0) resolvedEnemySlot = FindFirstOccupiedSlot(defenderState);
            SlotView targetSlotView = (resolvedEnemySlot >= 0 && defenderSlots != null && resolvedEnemySlot < defenderSlots.Length)
                ? defenderSlots[resolvedEnemySlot]
                : null;
            Vector3 targetEnemyPos = (targetSlotView != null)
                ? targetSlotView.transform.position
                : centerPos + new Vector3(0f, casterIsHuman ? 140f : -140f, 0f);

            // For #460 Archive of Wisdom: hold a pixel-exact detached visual of the bounced enemy monster
            // on its slot UNTIL the Arcane vortex hits it, then whisk it straight into the opponent's deck!
            GameObject heldBounceVisual = null;
            if (spellCard.id == 460 && bouncedMonster != null && bouncedMonster.data != null && targetSlotView != null)
            {
                heldBounceVisual = CreateFlyingCardVisual(bouncedMonster.data, false, out _);
                if (heldBounceVisual != null)
                {
                    var brt = heldBounceVisual.GetComponent<RectTransform>();
                    var srcRt = targetSlotView.TokenRectTransform;
                    if (brt != null && srcRt != null && srcRt.rect.width > 10f && srcRt.rect.height > 10f)
                        brt.sizeDelta = srcRt.rect.size;
                    if (srcRt != null && layer != null)
                    {
                        Vector3 srcLs = srcRt.lossyScale;
                        Vector3 dstLs = layer.lossyScale;
                        float sx = Mathf.Abs(dstLs.x) > 0.0001f ? (srcLs.x / dstLs.x) : 1f;
                        float sy = Mathf.Abs(dstLs.y) > 0.0001f ? (srcLs.y / dstLs.y) : 1f;
                        heldBounceVisual.transform.localScale = new Vector3(sx, sy, 1f);
                    }
                    heldBounceVisual.transform.position = targetEnemyPos;
                    activeFlightVisuals.Add(heldBounceVisual);
                }
            }

            int spellsCastThisTurn = casterState != null ? Mathf.Max(1, casterState.spellsPlayedThisTurn) : 1;
            int handSpellCount = 1;
            if (casterState != null && casterState.hand != null)
            {
                int cnt = 0;
                foreach (var hc in casterState.hand)
                    if (hc != null && hc.cardType == CardType.Spell) cnt++;
                handSpellCount = Mathf.Max(1, cnt);
            }

            Transform defLeaderTr = GetLeaderTransform(defenderIsPlayer);
            Vector3 defenderLeaderPos = defLeaderTr != null
                ? defLeaderTr.position
                : (centerPos + new Vector3(0f, defenderIsPlayer ? -260f : 260f, 0f));

            // Snapshot defender slots & Commander HP BEFORE CastSpell so multi-target spells (#450/#458/#461/#462)
            // hit 100% EXACTLY the monsters/Commander that actually took damage!
            MonsterInstance[] preDefMonsters = new MonsterInstance[6];
            int[] preDefHealth = new int[6];
            int preDefLeaderHp = defenderState != null ? defenderState.currentHp : 0;
            if (defenderState != null && defenderState.slots != null)
            {
                for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                {
                    var m = defenderState.slots[si]?.currentMonster;
                    if (m != null && m.IsAlive) { preDefMonsters[si] = m; preDefHealth[si] = m.currentDef; }
                }
            }

            // Default fallback target list for Group 6 (#458 primary + adjacent neighbors; #450/#461/#462 occupied slots or leader)
            List<Vector3> fallbackMultiTargets = new List<Vector3>();
            if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.MultiVolley)
            {
                if (spellCard.id == 458) // Arcane Cleave: primary + left/right adjacent
                {
                    if (resolvedEnemySlot >= 0 && defenderSlots != null)
                    {
                        if (resolvedEnemySlot < defenderSlots.Length && defenderSlots[resolvedEnemySlot] != null)
                            fallbackMultiTargets.Add(defenderSlots[resolvedEnemySlot].transform.position);
                        if (resolvedEnemySlot - 1 >= 0 && defenderSlots[resolvedEnemySlot - 1] != null)
                            fallbackMultiTargets.Add(defenderSlots[resolvedEnemySlot - 1].transform.position);
                        if (resolvedEnemySlot + 1 < defenderSlots.Length && defenderSlots[resolvedEnemySlot + 1] != null)
                            fallbackMultiTargets.Add(defenderSlots[resolvedEnemySlot + 1].transform.position);
                    }
                }
                else
                {
                    fallbackMultiTargets = CollectOccupiedSlotPositions(defenderState, defenderSlots);
                    if (fallbackMultiTargets.Count == 0) fallbackMultiTargets.Add(defenderLeaderPos);
                }
            }

            if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.SingleStrike
                || archetype == ArcaneSpellVFX.ArcaneSpellArchetype.CommanderBeam
                || archetype == ArcaneSpellVFX.ArcaneSpellArchetype.MultiVolley
                || archetype == ArcaneSpellVFX.ArcaneSpellArchetype.RowTempest)
            {
                float cardLaunchTime = (casterIsHuman ? 0.20f : 0.26f) + (casterIsHuman ? 0.06f : 0.32f) + 0.31f;
                float impactOffset = (spellCard.id == 461 || spellCard.id == 470) ? 0.24f : 0.10f;
                pendingSpellDeathDelay = cardLaunchTime + impactOffset;
                pendingSpellDeathFrame = Time.frameCount;

                if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.CommanderBeam
                    || spellCard.id == 450 || spellCard.id == 461 || spellCard.id == 462 || spellCard.id == 468)
                {
                    HoldLeaderHpVisualUntilImpact(defenderIsPlayer, cardLaunchTime + impactOffset);
                }
            }

            bool targetsPermanentAether = (spellCard.id == 448 || spellCard.id == 454 || spellCard.id == 456 || spellCard.id == 467);
            Text manaTextTarget = casterIsHuman
                ? (targetsPermanentAether ? (playerAetherText != null ? playerAetherText : playerPowerText) : (playerPowerText != null ? playerPowerText : playerAetherText))
                : (targetsPermanentAether ? (enemyAetherText != null ? enemyAetherText : enemyPowerText) : (enemyPowerText != null ? enemyPowerText : enemyAetherText));
            Vector3 manaChamberPos = manaTextTarget != null
                ? manaTextTarget.transform.position
                : (casterIsHuman
                    ? (playerPowerAnchor != null ? playerPowerAnchor.position : deckPos)
                    : (enemyPowerAnchor != null ? enemyPowerAnchor.position : deckPos));

            int tier = spellCard.tier_num > 0 ? spellCard.tier_num : spellCard.cost;

            var visual = CreateFlyingCardVisual(spellCard, false, out _);
            if (visual == null) return;
            activeFlightVisuals.Add(visual);

            StartCoroutine(ArcaneSpellVFX.AnimateArcaneCardActivation(
                this,
                visual,
                layer,
                startPos,
                centerPos,
                casterIsHuman,
                () => activeFlightVisuals.Remove(visual),
                () =>
                {
                    if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.ManaSurge)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneManaSurge(
                            this,
                            layer,
                            centerPos,
                            manaChamberPos,
                            deckPos,
                            handPos,
                            spellCard.id,
                            tier));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.DrawTutor)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneDrawTutor(
                            this,
                            layer,
                            centerPos,
                            deckPos,
                            handPos,
                            spellCard.id));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.HandEmpower)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneHandEmpower(
                            this,
                            layer,
                            centerPos,
                            deckPos,
                            handPos,
                            spellCard.id));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.SingleStrike)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneSingleStrike(
                            this,
                            layer,
                            centerPos,
                            targetEnemyPos,
                            defenderHandPos,
                            handPos,
                            spellCard.id,
                            spellsCastThisTurn,
                            heldBounceVisual,
                            () => { if (heldBounceVisual != null) activeFlightVisuals.Remove(heldBounceVisual); }));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.CommanderBeam)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneCommanderBeam(
                            this,
                            layer,
                            centerPos,
                            defenderLeaderPos,
                            handSpellCount));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.MultiVolley)
                    {
                        List<Vector3> exactVolleyTargets = new List<Vector3>();
                        if (defenderState != null && defenderState.slots != null && defenderSlots != null)
                        {
                            for (int si = 0; si < Mathf.Min(6, Mathf.Min(defenderState.slots.Length, defenderSlots.Length)); si++)
                            {
                                if (preDefMonsters[si] == null || defenderSlots[si] == null) continue;
                                var nowM = defenderState.slots[si]?.currentMonster;
                                bool killed = (nowM == null || nowM != preDefMonsters[si] || !nowM.IsAlive);
                                bool damaged = (!killed && nowM.currentDef < preDefHealth[si]);
                                if (killed || damaged)
                                    exactVolleyTargets.Add(defenderSlots[si].transform.position);
                            }
                        }
                        if (spellCard.id != 458 && defenderState != null && defenderState.currentHp < preDefLeaderHp)
                            exactVolleyTargets.Add(defenderLeaderPos);
                        if (exactVolleyTargets.Count == 0)
                            exactVolleyTargets = fallbackMultiTargets;

                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneMultiVolley(
                            this,
                            layer,
                            centerPos,
                            targetEnemyPos,
                            exactVolleyTargets,
                            spellCard.id));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.RowTempest)
                    {
                        List<Vector3> rowHitPts = new List<Vector3>();
                        int killedCnt = 0;
                        if (defenderState != null && defenderState.slots != null && defenderSlots != null)
                        {
                            for (int si = 0; si < Mathf.Min(6, Mathf.Min(defenderState.slots.Length, defenderSlots.Length)); si++)
                            {
                                if (preDefMonsters[si] == null || defenderSlots[si] == null) continue;
                                var nowM = defenderState.slots[si]?.currentMonster;
                                bool killed = (nowM == null || nowM != preDefMonsters[si] || !nowM.IsAlive);
                                bool damaged = (!killed && nowM.currentDef < preDefHealth[si]);
                                bool transformed = (spellCard.id == 466 && nowM != null && nowM != preDefMonsters[si]);
                                if (killed || damaged || transformed)
                                {
                                    rowHitPts.Add(defenderSlots[si].transform.position);
                                    if (killed && !transformed) killedCnt++;
                                }
                            }
                        }
                        if (rowHitPts.Count == 0)
                            rowHitPts = CollectOccupiedSlotPositions(defenderState, defenderSlots);

                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneRowTempest(
                            this,
                            layer,
                            centerPos,
                            defRowMid,
                            defRowWidth,
                            defenderLeaderPos,
                            handPos,
                            rowHitPts,
                            spellCard.id,
                            spellsCastThisTurn,
                            killedCnt));
                    }
                    else if (archetype == ArcaneSpellVFX.ArcaneSpellArchetype.AllySurge)
                    {
                        StartCoroutine(ArcaneSpellVFX.AnimateArcaneAllySurge(
                            this,
                            layer,
                            centerPos,
                            targetAllyPos,
                            spellsCastThisTurn));
                    }
                }));
        }

        private static BattleAnimations.PyroSpellArchetype ResolvePyroArchetype(CardData spellCard, out bool alsoHitsLeader)
        {
            alsoHitsLeader = false;
            if (spellCard == null) return BattleAnimations.PyroSpellArchetype.SingleFireball;
            switch (spellCard.id)
            {
                // Group 1: Single Target Monster (7 cards)
                case 231: case 234: case 235: case 237: case 254:
                    return BattleAnimations.PyroSpellArchetype.SingleFireball;
                case 233: case 243: // Piercing Bolt & Overkill Cannon (excess carries to leader)
                    alsoHitsLeader = true;
                    return BattleAnimations.PyroSpellArchetype.SingleFireball;

                // Group 2: Direct Enemy Commander Fire-Lance (6 cards)
                case 232: case 238: case 239: case 247: case 248: case 255:
                    return BattleAnimations.PyroSpellArchetype.CommanderFireLance;

                // Group 3: Explosive Multi-Target / Cleave Blasts (4 cards)
                case 240: case 244: case 251: case 257:
                    return BattleAnimations.PyroSpellArchetype.ClusterExplosions;

                // Group 4a: AoE Enemy Row Flame Wave (5 cards)
                case 245: case 246: case 249:
                    return BattleAnimations.PyroSpellArchetype.AoEFlameWave;
                case 250: case 252: // Volcanic Eruption & Solar Sacrifice also hit Enemy Commander
                    alsoHitsLeader = true;
                    return BattleAnimations.PyroSpellArchetype.AoEFlameWave;

                // Group 4b: Meteor Rain / Cataclysm (3 cards)
                case 258:
                    return BattleAnimations.PyroSpellArchetype.MeteorCataclysm;
                case 259: case 260: // Pyro Apocalypse (conditional on kills) & Starfire Cataclysm hit Enemy Commander too
                    alsoHitsLeader = true;
                    return BattleAnimations.PyroSpellArchetype.MeteorCataclysm;

                // Group 5: Burn Detonate / Fan the Flames (2 cards)
                case 242: case 253:
                    return BattleAnimations.PyroSpellArchetype.BurnDetonate;

                // Group 6: Ally Golden Flame Surge (3 cards)
                case 236: case 241: case 256:
                    return BattleAnimations.PyroSpellArchetype.AllyGoldenSurge;

                default:
                    return BattleAnimations.PyroSpellArchetype.SingleFireball;
            }
        }

        private void PlayPyroCardActivationVfx(CardData spellCard, bool casterIsHuman, int primaryTargetSlot, bool primaryTargetIsAlly)
        {
            if (spellCard == null) return;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            if (layer == null) return;

            Vector3 centerPos = GetCenterArenaWorldPos();
            Vector3 startPos = casterIsHuman
                ? GetPlayerHandCardWorldPos(spellCard)
                : (enemyHandContainer != null ? enemyHandContainer.position : GetDeckOriginWorldPos(false));

            // 100% Symmetric side resolution:
            //   - Defender side = Enemy when Human casts, Human when Enemy casts
            //   - Ally side     = Human when Human casts, Enemy when Enemy casts
            bool defenderIsPlayer = !casterIsHuman;
            bool allyIsPlayer = casterIsHuman;
            SlotView[] defenderSlots = defenderIsPlayer ? playerSlotViews : enemySlotViews;
            SlotView[] allySlots = allyIsPlayer ? playerSlotViews : enemySlotViews;
            var gm = GameManager.Instance;
            PlayerState defenderState = defenderIsPlayer ? gm?.humanPlayer : gm?.aiPlayer;
            PlayerState allyState = allyIsPlayer ? gm?.humanPlayer : gm?.aiPlayer;

            Vector3 rowLeftPos = centerPos + new Vector3(-260f, defenderIsPlayer ? -120f : 120f, 0f);
            Vector3 rowRightPos = centerPos + new Vector3(260f, defenderIsPlayer ? -120f : 120f, 0f);
            if (defenderSlots != null && defenderSlots.Length >= 6 && defenderSlots[0] != null && defenderSlots[5] != null)
            {
                rowLeftPos = defenderSlots[0].transform.position;
                rowRightPos = defenderSlots[5].transform.position;
            }
            Vector3 rowMidPos = (rowLeftPos + rowRightPos) * 0.5f;

            Transform defLeaderTr = GetLeaderTransform(defenderIsPlayer);
            Vector3 defenderLeaderPos = defLeaderTr != null ? defLeaderTr.position : (rowMidPos + new Vector3(0f, defenderIsPlayer ? -110f : 110f, 0f));

            BattleAnimations.PyroSpellArchetype archetype = ResolvePyroArchetype(spellCard, out bool alsoHitsLeader);
            int tier = spellCard.tier_num > 0 ? spellCard.tier_num : spellCard.cost;
            bool isHeavyTier = tier >= 4;
            bool isConditionalOverkillToLeader = (spellCard.id == 233 || spellCard.id == 243 || spellCard.id == 259);
            int preCastDefenderLeaderHp = defenderState != null ? defenderState.currentHp : 0;

            // Snapshot every defender slot (and ally slots for #259 Pyro Apocalypse) BEFORE CastSpell applies damage
            // so multi-target & AoE spells hit 100% EXACTLY the cards that took damage!
            MonsterInstance[] preDefMonsters = new MonsterInstance[6];
            int[] preDefHealth = new int[6];
            if (defenderState != null && defenderState.slots != null)
            {
                for (int si = 0; si < Mathf.Min(6, defenderState.slots.Length); si++)
                {
                    var m = defenderState.slots[si]?.currentMonster;
                    if (m != null && m.IsAlive)
                    {
                        preDefMonsters[si] = m;
                        preDefHealth[si] = m.currentDef;
                    }
                }
            }
            MonsterInstance[] preAllyMonsters = new MonsterInstance[6];
            int[] preAllyHealth = new int[6];
            if (spellCard.id == 259 && allyState != null && allyState.slots != null)
            {
                for (int si = 0; si < Mathf.Min(6, allyState.slots.Length); si++)
                {
                    var m = allyState.slots[si]?.currentMonster;
                    if (m != null && m.IsAlive)
                    {
                        preAllyMonsters[si] = m;
                        preAllyHealth[si] = m.currentDef;
                    }
                }
            }

            // Sync monster death dissolve to the exact moment the Pyro impact arrives (never before!)
            float cardLaunchTime = (casterIsHuman ? 0.22f : 0.28f) + (casterIsHuman ? 0.06f : 0.34f) + 0.36f;
            float impactTravel = 0.05f;
            switch (archetype)
            {
                case BattleAnimations.PyroSpellArchetype.SingleFireball:    impactTravel = 0.26f; break;
                case BattleAnimations.PyroSpellArchetype.CommanderFireLance: impactTravel = 0.22f; break;
                case BattleAnimations.PyroSpellArchetype.ClusterExplosions: impactTravel = 0.24f; break;
                case BattleAnimations.PyroSpellArchetype.AoEFlameWave:      impactTravel = 0.16f; break;
                case BattleAnimations.PyroSpellArchetype.MeteorCataclysm:   impactTravel = 0.24f; break;
                case BattleAnimations.PyroSpellArchetype.BurnDetonate:      impactTravel = 0.04f; break;
            }
            pendingSpellDeathDelay = cardLaunchTime + impactTravel;
            pendingSpellDeathFrame = Time.frameCount;

            // Sync Commander HP bar drop & damage number to the exact moment the blast reaches the Commander!
            bool hitsDefenderLeader = archetype == BattleAnimations.PyroSpellArchetype.CommanderFireLance
                || alsoHitsLeader
                || ((archetype == BattleAnimations.PyroSpellArchetype.SingleFireball || archetype == BattleAnimations.PyroSpellArchetype.ClusterExplosions)
                    && FindFirstOccupiedSlot(defenderState) < 0);
            if (hitsDefenderLeader)
            {
                float leaderImpactDelay = cardLaunchTime + impactTravel;
                if (archetype == BattleAnimations.PyroSpellArchetype.SingleFireball && alsoHitsLeader)
                    leaderImpactDelay += 0.20f; // excess lance flies after primary impact
                else if (archetype == BattleAnimations.PyroSpellArchetype.AoEFlameWave && alsoHitsLeader)
                    leaderImpactDelay += 0.06f; // lance launches directly from under the card (0.22s travel)
                else if (archetype == BattleAnimations.PyroSpellArchetype.MeteorCataclysm && alsoHitsLeader)
                    leaderImpactDelay += 0.35f;
                HoldLeaderHpVisualUntilImpact(defenderIsPlayer, leaderImpactDelay);
            }

            // Resolve exact primary target & multi-target world positions symmetrically!
            Vector3 primaryTargetPos = rowMidPos;
            List<Vector3> targetPositions = new List<Vector3>();

            if (archetype == BattleAnimations.PyroSpellArchetype.AllyGoldenSurge)
            {
                if (spellCard.id == 256) // Supernova Surge: ALL living attacking allied monsters
                {
                    if (allyState != null && allyState.slots != null && allySlots != null)
                    {
                        for (int i = 0; i < Mathf.Min(allyState.slots.Length, allySlots.Length); i++)
                        {
                            var m = allyState.slots[i]?.currentMonster;
                            if (m != null && m.IsAlive && !m.IsBarrier && m.GetEffectiveAtk(null) > 0 && allySlots[i] != null)
                                targetPositions.Add(allySlots[i].transform.position);
                        }
                    }
                    if (targetPositions.Count == 0 && allySlots != null && allySlots.Length >= 4 && allySlots[2] != null)
                        targetPositions.Add(allySlots[2].transform.position);
                }
                else
                {
                    int slotIdx = primaryTargetSlot >= 0 ? primaryTargetSlot : FindFirstOccupiedSlot(allyState);
                    if (slotIdx >= 0 && allySlots != null && slotIdx < allySlots.Length && allySlots[slotIdx] != null)
                        primaryTargetPos = allySlots[slotIdx].transform.position;
                    targetPositions.Add(primaryTargetPos);
                }
            }
            else if (archetype == BattleAnimations.PyroSpellArchetype.ClusterExplosions)
            {
                if (spellCard.id == 240) // Ember Splash: primary + adjacent neighbors
                {
                    int s = primaryTargetSlot >= 0 ? primaryTargetSlot : FindFirstOccupiedSlot(defenderState);
                    if (s >= 0 && defenderSlots != null)
                    {
                        if (s < defenderSlots.Length && defenderSlots[s] != null)
                            targetPositions.Add(defenderSlots[s].transform.position);
                        if (s - 1 >= 0 && defenderSlots[s - 1] != null)
                            targetPositions.Add(defenderSlots[s - 1].transform.position);
                        if (s + 1 < defenderSlots.Length && defenderSlots[s + 1] != null)
                            targetPositions.Add(defenderSlots[s + 1].transform.position);
                    }
                }
                else if (spellCard.id == 257) // Epicenter Annihilation: center lanes (Slots 3 & 4 -> indices 2 & 3)
                {
                    if (defenderSlots != null && defenderSlots.Length >= 4)
                    {
                        if (defenderSlots[2] != null) targetPositions.Add(defenderSlots[2].transform.position);
                        if (defenderSlots[3] != null) targetPositions.Add(defenderSlots[3].transform.position);
                    }
                }
                else // #244 Chain Firebolt (4 blasts) & #251 Triple Blaze (3 blasts)
                {
                    int desired = spellCard.id == 244 ? 4 : 3;
                    List<Vector3> occupied = CollectOccupiedSlotPositions(defenderState, defenderSlots);
                    if (occupied.Count == 0)
                    {
                        for (int k = 0; k < desired; k++)
                            targetPositions.Add(defenderLeaderPos + new Vector3(UnityEngine.Random.Range(-22f, 22f), UnityEngine.Random.Range(-18f, 18f), 0f));
                    }
                    else
                    {
                        for (int k = 0; k < desired; k++)
                            targetPositions.Add(occupied[k % occupied.Count]);
                    }
                }
                if (targetPositions.Count > 0) primaryTargetPos = targetPositions[0];
            }
            else if (archetype == BattleAnimations.PyroSpellArchetype.BurnDetonate)
            {
                if (defenderState != null && defenderState.slots != null && defenderSlots != null)
                {
                    for (int i = 0; i < Mathf.Min(defenderState.slots.Length, defenderSlots.Length); i++)
                    {
                        var m = defenderState.slots[i]?.currentMonster;
                        if (m != null && m.IsAlive && m.burnTurns > 0 && defenderSlots[i] != null)
                            targetPositions.Add(defenderSlots[i].transform.position);
                    }
                }
                if (targetPositions.Count == 0)
                    targetPositions = CollectOccupiedSlotPositions(defenderState, defenderSlots);
                if (targetPositions.Count > 0) primaryTargetPos = targetPositions[0];
            }
            else if (archetype == BattleAnimations.PyroSpellArchetype.MeteorCataclysm)
            {
                if (spellCard.id == 259) // Pyro Apocalypse hits BOTH boards!
                {
                    targetPositions.Add(Vector3.Lerp(rowLeftPos, rowRightPos, 0.22f));
                    targetPositions.Add(Vector3.Lerp(rowLeftPos, rowRightPos, 0.78f));
                    if (allySlots != null && allySlots.Length >= 6 && allySlots[0] != null && allySlots[5] != null)
                    {
                        targetPositions.Add(Vector3.Lerp(allySlots[0].transform.position, allySlots[5].transform.position, 0.30f));
                        targetPositions.Add(Vector3.Lerp(allySlots[0].transform.position, allySlots[5].transform.position, 0.72f));
                    }
                    targetPositions.Add(rowMidPos);
                }
                else
                {
                    int drops = spellCard.id == 260 ? 5 : 4;
                    for (int k = 0; k < drops; k++)
                    {
                        float frac = drops > 1 ? (0.10f + 0.80f * (k / (float)(drops - 1))) : 0.5f;
                        targetPositions.Add(Vector3.Lerp(rowLeftPos, rowRightPos, frac));
                    }
                }
            }
            else if (archetype == BattleAnimations.PyroSpellArchetype.AoEFlameWave)
            {
                targetPositions = CollectOccupiedSlotPositions(defenderState, defenderSlots);
            }
            else // SingleFireball or CommanderFireLance
            {
                int slotIdx = primaryTargetSlot >= 0 ? primaryTargetSlot : FindFirstOccupiedSlot(defenderState);
                if (slotIdx >= 0 && defenderSlots != null && slotIdx < defenderSlots.Length && defenderSlots[slotIdx] != null)
                    primaryTargetPos = defenderSlots[slotIdx].transform.position;
                else
                    primaryTargetPos = defenderLeaderPos;
            }

            var visual = CreateFlyingCardVisual(spellCard, false, out _);
            if (visual == null) return;
            activeFlightVisuals.Add(visual);

            StartCoroutine(BattleAnimations.AnimatePyroCardActivation(
                visual,
                layer,
                startPos,
                centerPos,
                casterIsHuman,
                () => activeFlightVisuals.Remove(visual),
                () =>
                {
                    // For conditional overkill spells (#233 Piercing Bolt, #243 Overkill Cannon),
                    // ONLY fire the secondary bolt to the Commander if excess damage ACTUALLY hit the Commander!
                    bool finalAlsoHitsLeader = alsoHitsLeader;
                    if (isConditionalOverkillToLeader)
                    {
                        finalAlsoHitsLeader = (defenderState != null && defenderState.currentHp < preCastDefenderLeaderHp);
                    }

                    // Resolve 100% EXACT damaged/killed slots for multi-target/AoE/Meteor spells so NO card dies without a hit!
                    List<Vector3> finalTargets = targetPositions;
                    if ((archetype == BattleAnimations.PyroSpellArchetype.ClusterExplosions
                         || archetype == BattleAnimations.PyroSpellArchetype.AoEFlameWave
                         || archetype == BattleAnimations.PyroSpellArchetype.MeteorCataclysm
                         || archetype == BattleAnimations.PyroSpellArchetype.BurnDetonate)
                        && defenderState != null && defenderState.slots != null && defenderSlots != null)
                    {
                        var exactHits = new List<Vector3>();
                        for (int si = 0; si < Mathf.Min(6, Mathf.Min(defenderState.slots.Length, defenderSlots.Length)); si++)
                        {
                            if (preDefMonsters[si] == null || defenderSlots[si] == null) continue;
                            var nowM = defenderState.slots[si]?.currentMonster;
                            bool killed = (nowM == null || nowM != preDefMonsters[si] || !nowM.IsAlive);
                            bool damaged = (!killed && nowM.currentDef < preDefHealth[si]);
                            if (killed || damaged)
                            {
                                exactHits.Add(defenderSlots[si].transform.position);
                            }
                        }
                        if (spellCard.id == 259 && allyState != null && allyState.slots != null && allySlots != null)
                        {
                            for (int si = 0; si < Mathf.Min(6, Mathf.Min(allyState.slots.Length, allySlots.Length)); si++)
                            {
                                if (preAllyMonsters[si] == null || allySlots[si] == null) continue;
                                var nowM = allyState.slots[si]?.currentMonster;
                                bool killed = (nowM == null || nowM != preAllyMonsters[si] || !nowM.IsAlive);
                                bool damaged = (!killed && nowM.currentDef < preAllyHealth[si]);
                                if (killed || damaged)
                                {
                                    exactHits.Add(allySlots[si].transform.position);
                                }
                            }
                        }
                        if (exactHits.Count > 0)
                        {
                            finalTargets = exactHits;
                            primaryTargetPos = exactHits[0];
                        }
                    }

                    StartCoroutine(BattleAnimations.AnimatePyroSpellImpact(
                        this,
                        layer,
                        archetype,
                        centerPos,
                        primaryTargetPos,
                        defenderLeaderPos,
                        rowLeftPos,
                        rowRightPos,
                        finalTargets,
                        casterIsHuman,
                        isHeavyTier,
                        finalAlsoHitsLeader));
                }));
        }

        private static int FindFirstOccupiedSlot(PlayerState side)
        {
            if (side == null || side.slots == null) return -1;
            for (int i = 0; i < side.slots.Length; i++)
            {
                if (side.slots[i] != null && side.slots[i].IsOccupied && side.slots[i].currentMonster != null && side.slots[i].currentMonster.IsAlive)
                    return i;
            }
            return -1;
        }

        private static List<Vector3> CollectOccupiedSlotPositions(PlayerState side, SlotView[] views)
        {
            var pts = new List<Vector3>();
            if (side == null || side.slots == null || views == null) return pts;
            for (int i = 0; i < Mathf.Min(side.slots.Length, views.Length); i++)
            {
                if (side.slots[i] != null && side.slots[i].IsOccupied && side.slots[i].currentMonster != null && side.slots[i].currentMonster.IsAlive && views[i] != null)
                    pts.Add(views[i].transform.position);
            }
            return pts;
        }

        private void PlayCleanSpellCardReveal(CardData spellCard, bool casterIsHuman)
        {
            if (spellCard == null) return;
            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            if (layer == null) return;

            Vector3 centerPos = GetCenterArenaWorldPos();
            Vector3 startPos = casterIsHuman
                ? GetPlayerHandCardWorldPos(spellCard)
                : (enemyHandContainer != null ? enemyHandContainer.position : GetDeckOriginWorldPos(false));

            var visual = CreateFlyingCardVisual(spellCard, false, out _);
            if (visual == null) return;
            activeFlightVisuals.Add(visual);

            float flyDur = casterIsHuman ? 0.30f : 0.38f;
            float holdDur = casterIsHuman ? 0.22f : 0.65f;
            float endScale = casterIsHuman ? 1.04f : 1.12f;

            StartCoroutine(BattleAnimations.AnimateBoardCardFlight(
                visual,
                startPos,
                centerPos,
                flyDur,
                0.76f,
                endScale,
                casterIsHuman ? 28f : -28f,
                null,
                holdDur,
                () => activeFlightVisuals.Remove(visual)));
        }

        private void PlayPyroSpellSequenceVfx(CardData spellCard, bool casterIsHuman, int primaryTargetSlot, bool primaryTargetIsAlly)
        {
            if (spellCard == null || centerBoardRect == null) return;

            Transform fxLayer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            Vector3 centerPos = centerBoardRect.position;
            Vector3 startPos = casterIsHuman
                ? (playerHandContainer != null ? playerHandContainer.position : centerPos + new Vector3(0f, -260f, 0f))
                : centerPos + new Vector3(0f, 260f, 0f);

            // Resolve target row bounds (enemy row by default, or allied row for ally buffs)
            bool targetRowIsPlayer = primaryTargetIsAlly ? casterIsHuman : !casterIsHuman;
            SlotView[] rowArr = targetRowIsPlayer ? playerSlotViews : enemySlotViews;
            Vector3 rowLeftPos = centerPos + new Vector3(-260f, targetRowIsPlayer ? -120f : 120f, 0f);
            Vector3 rowRightPos = centerPos + new Vector3(260f, targetRowIsPlayer ? -120f : 120f, 0f);
            if (rowArr != null && rowArr.Length >= 6 && rowArr[0] != null && rowArr[5] != null)
            {
                rowLeftPos = rowArr[0].transform.position;
                rowRightPos = rowArr[5].transform.position;
            }
            Vector3 rowMidPos = (rowLeftPos + rowRightPos) * 0.5f;

            // Resolve exact primary impact point
            Vector3 targetPos = rowMidPos;
            string descLow = (spellCard.description ?? "").ToLowerInvariant();
            if (primaryTargetSlot >= 0)
            {
                var sv = GetSlotView(primaryTargetSlot, targetRowIsPlayer);
                if (sv != null) targetPos = sv.transform.position;
            }
            else if (descLow.Contains("commander") || descLow.Contains("leader"))
            {
                var ldr = GetLeaderTransform(!casterIsHuman);
                if (ldr != null) targetPos = ldr.position;
            }

            // Determine 3-Tier Pyro Intensity Level:
            //   Level 3 (Apex Cataclysm): Tier 6-7
            //   Level 2 (AoE / Row Sweep): Tier 4-5 OR Multi-target/AoE spell
            //   Level 1 (Single Target Bolt): Tier 1-3 single target
            int tier = spellCard.tier_num > 0 ? spellCard.tier_num : spellCard.cost;
            bool isMultiTarget = descLow.Contains("all enemy") || descLow.Contains("all allied") ||
                                 descLow.Contains("adjacent") || descLow.Contains("every ") ||
                                 descLow.Contains("all monsters") || descLow.Contains("board");
            int pyroLevel = tier >= 6 ? 3 : ((tier >= 4 || isMultiTarget) ? 2 : 1);

            var flyingCard = CreateFlyingCardVisual(spellCard, false, out _);
            if (flyingCard != null) activeFlightVisuals.Add(flyingCard);

            StartCoroutine(BattleAnimations.AnimatePyroSpellSequence(
                this,
                flyingCard,
                fxLayer,
                startPos,
                centerPos,
                targetPos,
                rowLeftPos,
                rowRightPos,
                pyroLevel,
                casterIsHuman,
                () =>
                {
                    if (flyingCard != null) activeFlightVisuals.Remove(flyingCard);
                }));
        }

        public void PlayBattlefieldSpellMirage(CardData spellCard)
        {
            if (centerBoardRect == null) return;
            Color elemColor = spellCard != null ? MonsterArtLoader.GetElementColor(spellCard.element) : new Color(0.55f, 0.78f, 1.0f);
            StartCoroutine(BattleAnimations.AnimateBattlefieldMirage(centerBoardRect, elemColor, 1.55f));
        }

        [NonSerialized] private float pendingSpellDeathDelay = 0f;
        [NonSerialized] private int pendingSpellDeathFrame = -1;

        /// <summary>
        /// Detaches a clean visual snapshot of a dying monster at its board slot and plays the &lt;2s death dissolution VFX,
        /// allowing the real board slot to clear cleanly right away without leaving any red or stale boxes behind.
        /// If a spell VFX was just launched on this exact frame, holds the card visibly in its slot until impact arrives!
        /// </summary>
        public void PlayMonsterDeathEffect(PlayerState owner, int slotIndex, MonsterInstance deadMonster)
        {
            if (deadMonster == null || deadMonster.data == null) return;

            var gm = GameManager.Instance;
            bool isPlayerSide = (gm != null && owner == gm.humanPlayer);
            var sv = GetSlotView(slotIndex, isPlayerSide);
            if (sv == null) return;

            Transform layer = (cardFlightLayer != null) ? cardFlightLayer : transform;
            var visual = CreateFlyingCardVisual(deadMonster.data, false, out _);
            if (visual != null)
            {
                var rt = visual.GetComponent<RectTransform>();
                var srcRt = sv.TokenRectTransform;
                if (rt != null)
                {
                    Vector2 exactSize = (srcRt != null && srcRt.rect.width > 10f && srcRt.rect.height > 10f)
                        ? srcRt.rect.size
                        : new Vector2(148f, 184f);
                    rt.sizeDelta = exactSize;
                }
                if (srcRt != null && layer != null)
                {
                    Vector3 srcLs = srcRt.lossyScale;
                    Vector3 dstLs = layer.lossyScale;
                    float sx = Mathf.Abs(dstLs.x) > 0.0001f ? (srcLs.x / dstLs.x) : 1f;
                    float sy = Mathf.Abs(dstLs.y) > 0.0001f ? (srcLs.y / dstLs.y) : 1f;
                    visual.transform.localScale = new Vector3(sx, sy, 1f);
                }
                visual.transform.position = sv.transform.position;
                activeFlightVisuals.Add(visual);
            }

            bool isBarrier = deadMonster.data.is_barrier;
            Color elemColor = MonsterArtLoader.GetElementColor(deadMonster.data.element);
            float impactDelay = (pendingSpellDeathFrame == Time.frameCount && pendingSpellDeathDelay > 0f)
                ? pendingSpellDeathDelay
                : 0f;

            // Find ATK & DEF numerals on the detached dying card visual so it NEVER shows stale full base DEF!
            Text visualAtkTxt = null;
            Text visualDefTxt = null;
            if (visual != null)
            {
                foreach (var txt in visual.GetComponentsInChildren<Text>(true))
                {
                    if (txt == null) continue;
                    if (txt.name == "AtkText") visualAtkTxt = txt;
                    else if (txt.name == "DefText") visualDefTxt = txt;
                }
            }
            if (visualAtkTxt != null)
            {
                string liveAtk = !string.IsNullOrEmpty(sv.DisplayedAtkText)
                    ? sv.DisplayedAtkText
                    : Mathf.Max(0, deadMonster.baseAtk + deadMonster.bonusAtk).ToString();
                CardNumeralStyler.ApplyFormattedNumber(visualAtkTxt, liveAtk, CardNumeralStyler.SlotKind.StatSocket);
            }

            if (impactDelay > 0f)
            {
                // While spell projectile is in flight, show the monster's real pre-hit DEF (never reset to full base DEF!)
                if (visualDefTxt != null && !string.IsNullOrEmpty(sv.DisplayedDefText))
                {
                    CardNumeralStyler.ApplyFormattedNumber(visualDefTxt, sv.DisplayedDefText, CardNumeralStyler.SlotKind.StatSocket);
                    visualDefTxt.color = sv.DisplayedDefColor;
                }
                if (visual != null) visual.transform.SetAsFirstSibling();
                StartCoroutine(DelayedMonsterDeathRoutine(
                    visual,
                    visualDefTxt,
                    layer,
                    sv.transform,
                    slotIndex,
                    isPlayerSide,
                    isBarrier,
                    elemColor,
                    impactDelay,
                    1.05f,
                    () =>
                    {
                        if (visual != null) activeFlightVisuals.Remove(visual);
                    }));
            }
            else
            {
                // Immediate death: snap DEF to 0 (crimson) so dying monster never shows full DEF!
                if (visualDefTxt != null)
                {
                    CardNumeralStyler.ApplyFormattedNumber(visualDefTxt, "0", CardNumeralStyler.SlotKind.StatSocket);
                    visualDefTxt.color = new Color(1f, 0.30f, 0.28f, 1f);
                }
                StartCoroutine(BattleAnimations.AnimateMonsterDeath(
                    visual,
                    layer,
                    sv.transform.position,
                    elemColor,
                    1.05f,
                    () =>
                    {
                        if (visual != null) activeFlightVisuals.Remove(visual);
                    }));
            }
        }

        private System.Collections.IEnumerator DelayedMonsterDeathRoutine(
            GameObject visual,
            Text visualDefTxt,
            Transform layer,
            Transform slotTransform,
            int slotIndex,
            bool isPlayerSide,
            bool isBarrier,
            Color elemColor,
            float delaySeconds,
            float deathDuration,
            Action onComplete)
        {
            float phase = slotIndex * 1.37f + (isPlayerSide ? 0.0f : 2.15f);
            bool shouldFloat = SlotView.EnableMonsterHoverFloat && !isBarrier;
            Vector3 currentPos = slotTransform != null ? slotTransform.position : Vector3.zero;
            float elapsed = 0f;

            while (elapsed < delaySeconds)
            {
                if (visual == null)
                {
                    onComplete?.Invoke();
                    yield break;
                }
                Vector3 basePos = slotTransform != null ? slotTransform.position : currentPos;
                float liftY = 0f;
                if (shouldFloat)
                {
                    float wave = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 1.65f + phase);
                    float scaleY = slotTransform != null ? slotTransform.lossyScale.y : 1f;
                    liftY = (0.6f + wave * 4.6f) * scaleY;
                }
                currentPos = basePos + new Vector3(0f, liftY, 0f);
                visual.transform.position = currentPos;
                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }

            // At exact moment of lethal impact: drop DEF to 0 (crimson) right as the death dissolve begins!
            if (visualDefTxt != null)
            {
                CardNumeralStyler.ApplyFormattedNumber(visualDefTxt, "0", CardNumeralStyler.SlotKind.StatSocket);
                visualDefTxt.color = new Color(1f, 0.30f, 0.28f, 1f);
            }

            yield return StartCoroutine(BattleAnimations.AnimateMonsterDeath(
                visual,
                layer,
                currentPos,
                elemColor,
                deathDuration,
                onComplete));
        }

        public void ShowAbilityBanner(CardData monsterData, string abilityText)
        {
            if (!IsBattleScreenVisible) return;
            // Zero popup banner spam — battlefield pulse + Chronicle log handle ability feedback cleanly!
            if (BattlefieldAtmosphereEngine.Instance != null && monsterData != null)
            {
                Color c = MonsterArtLoader.GetElementColor(monsterData.element);
                BattlefieldAtmosphereEngine.Instance.TriggerActionPulse(c, 1.35f);
            }
        }

        public void ShowEnvironmentBanner(EnvironmentCardData envData, string activatorName, string actionVerb = "activated")
        {
            if (!IsBattleScreenVisible) return;
            // Zero popup banner spam — live arena atmosphere + right-wing Environment socket handle visual feedback!
            if (BattlefieldAtmosphereEngine.Instance != null && envData != null)
            {
                Color c = MonsterArtLoader.GetElementColor(envData.element);
                BattlefieldAtmosphereEngine.Instance.TriggerActionPulse(c, 1.6f);
            }
        }

        [NonSerialized] private int lastTrackedPlayerHp = -1;
        [NonSerialized] private int lastTrackedEnemyHp = -1;
        [NonSerialized] private float lastExplicitPlayerLeaderDmgTime = -10f;
        [NonSerialized] private float lastExplicitEnemyLeaderDmgTime = -10f;
        [NonSerialized] private float playerHpVisualHoldUntil = -1f;
        [NonSerialized] private int playerHpVisualHoldValue = -1;
        [NonSerialized] private float enemyHpVisualHoldUntil = -1f;
        [NonSerialized] private int enemyHpVisualHoldValue = -1;
        private Coroutine playerHpHoldReleaseCo;
        private Coroutine enemyHpHoldReleaseCo;

        /// <summary>
        /// Freezes the target Commander's displayed HP bar &amp; damage popup at its pre-hit value
        /// until the spell projectile/blast visually arrives at the Commander HP bar.
        /// </summary>
        private void HoldLeaderHpVisualUntilImpact(bool isPlayerSide, float delaySeconds)
        {
            var gm = GameManager.Instance;
            if (gm == null || delaySeconds <= 0f) return;
            if (isPlayerSide && gm.humanPlayer != null)
            {
                if (Time.unscaledTime >= playerHpVisualHoldUntil)
                    playerHpVisualHoldValue = gm.humanPlayer.currentHp;
                playerHpVisualHoldUntil = Mathf.Max(playerHpVisualHoldUntil, Time.unscaledTime + delaySeconds);
                if (playerHpHoldReleaseCo != null) StopCoroutine(playerHpHoldReleaseCo);
                playerHpHoldReleaseCo = StartCoroutine(ReleaseLeaderHpVisualHoldRoutine(true, delaySeconds));
            }
            else if (!isPlayerSide && gm.aiPlayer != null)
            {
                if (Time.unscaledTime >= enemyHpVisualHoldUntil)
                    enemyHpVisualHoldValue = gm.aiPlayer.currentHp;
                enemyHpVisualHoldUntil = Mathf.Max(enemyHpVisualHoldUntil, Time.unscaledTime + delaySeconds);
                if (enemyHpHoldReleaseCo != null) StopCoroutine(enemyHpHoldReleaseCo);
                enemyHpHoldReleaseCo = StartCoroutine(ReleaseLeaderHpVisualHoldRoutine(false, delaySeconds));
            }
        }

        private System.Collections.IEnumerator ReleaseLeaderHpVisualHoldRoutine(bool isPlayerSide, float delaySeconds)
        {
            yield return new WaitForSecondsRealtime(delaySeconds);
            if (isPlayerSide)
            {
                playerHpVisualHoldUntil = -1f;
                playerHpVisualHoldValue = -1;
                playerHpHoldReleaseCo = null;
            }
            else
            {
                enemyHpVisualHoldUntil = -1f;
                enemyHpVisualHoldValue = -1;
                enemyHpHoldReleaseCo = null;
            }
            UpdateUI();
        }

        public struct BoardDiffSnapshot
        {
            public bool valid;
            public int humanHp;
            public int aiHp;
            public int[] humanSlotSig;
            public int[] aiSlotSig;
            public int[] humanSlotDef;
            public int[] aiSlotDef;
        }

        private static int ComputeMonsterStateSig(MonsterInstance m)
        {
            if (m == null || !m.IsAlive) return -999999;
            unchecked
            {
                int h = m.currentDef * 31 + (m.baseAtk + m.bonusAtk) * 17;
                h = h * 13 + m.burnDmg + m.poisonDmg * 3 + m.bleedDmg * 5 + m.contagionTurns * 7;
                h = h * 13 + m.frozenTurns * 11 + m.silencedTurns * 13 + m.rootedTurns * 17 + m.weakenedTurns * 19;
                h = h * 13 + m.vulnerableTurns * 23 + m.disarmTurns * 29 + m.skillLockedTurns * 31;
                h = h * 13 + m.blindTurns * 37 + m.sleepTurns * 41 + m.antiHealTurns * 43 + m.berserkTurns * 47;
                h = h * 13 + (m.tauntGranted ? 53 : 0) + (m.covTauntApplied ? 55 : 0)
                           + (m.spellImmuneGranted ? 59 : 0) + (m.spellImmuneTempTurns * 60)
                           + (m.doubleStrike ? 61 : 0) + (m.tempMcDoubleStrike ? 63 : 0)
                           + (m.doubleSkillOneTurn ? 67 : 0) + (m.spellReflectShield ? 71 : 0)
                           + (m.stealthGranted ? 73 : 0) + (m.stealthTurns * 75) + (m.bubbleShield ? 77 : 0)
                           + (m.undyingTurns * 79) + (m.deathProphecyTurns * 83) + (m.sharedPainTurns * 89)
                           + (m.elixirRevive ? 97 : 0) + (m.cocoonTurns * 101) + (m.bonusEvasionPct * 103)
                           + (m.evasionTurns * 127) + (m.monTempEv * 131) + (m.evoTempEvasion * 137)
                           + (m.trHyEvadeCharges * 139) + (m.trAbEvadeCharges * 149)
                           + (m.bonusReflectFlat * 107) + (m.bonusReflectPct * 151) + (m.mon694ReflectPct * 157) + (m.trDeTempReflect * 163)
                           + (m.bonusLeechPct * 109) + (m.bonusBloodSiphonPct * 113);
                return h;
            }
        }

        public BoardDiffSnapshot CaptureBoardDiffSnapshot()
        {
            var snap = new BoardDiffSnapshot();
            var gm = GameManager.Instance;
            if (!IsBattleScreenVisible || gm == null || gm.humanPlayer == null || gm.aiPlayer == null) return snap;

            snap.valid = true;
            snap.humanHp = gm.humanPlayer.currentHp;
            snap.aiHp = gm.aiPlayer.currentHp;
            snap.humanSlotSig = new int[6];
            snap.aiSlotSig = new int[6];
            snap.humanSlotDef = new int[6];
            snap.aiSlotDef = new int[6];
            for (int i = 0; i < 6; i++)
            {
                var hs = (gm.humanPlayer.slots != null && i < gm.humanPlayer.slots.Length) ? gm.humanPlayer.slots[i] : null;
                var es = (gm.aiPlayer.slots != null && i < gm.aiPlayer.slots.Length) ? gm.aiPlayer.slots[i] : null;
                snap.humanSlotSig[i] = (hs != null && hs.IsOccupied) ? ComputeMonsterStateSig(hs.currentMonster) : -999999;
                snap.aiSlotSig[i]    = (es != null && es.IsOccupied) ? ComputeMonsterStateSig(es.currentMonster) : -999999;
                snap.humanSlotDef[i] = (hs != null && hs.IsOccupied && hs.currentMonster != null && hs.currentMonster.IsAlive) ? hs.currentMonster.currentDef : 0;
                snap.aiSlotDef[i]    = (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive) ? es.currentMonster.currentDef : 0;
            }
            return snap;
        }

        /// <summary>
        /// Fires braided ethereal mist tethers (0.30s) from the casting Monster to every affected target,
        /// AND triggers tactile micro-feedback: Damage = subtle caster recoil + target hit shake; Buff/Heal = smooth harmonic swell!
        /// </summary>
        public void FireSkillTethersFromDiff(
            int casterSlotIdx,
            bool casterIsHuman,
            BoardDiffSnapshot before,
            Color beamColor,
            int explicitTargetSlot = -1,
            bool explicitTargetIsHuman = false)
        {
            if (!IsBattleScreenVisible || !before.valid || !gameObject.activeInHierarchy) return;
            var gm = GameManager.Instance;
            var canvas = GetComponentInParent<Canvas>();
            if (gm == null || canvas == null || gm.humanPlayer == null || gm.aiPlayer == null) return;

            var casterSv = GetSlotView(casterSlotIdx, casterIsHuman);
            if (casterSv == null) return;
            Vector3 startPos = casterSv.transform.position;

            var targetEntries = new List<(Vector3 pos, bool isDamage)>(8);
            bool explicitAdded = false;
            bool dealtOffensiveHit = false;
            bool appliedBuffOrHeal = false;

            // 1. Check all 6 Human slots & all 6 AI slots for any state change
            for (int i = 0; i < 6; i++)
            {
                var hs = (gm.humanPlayer.slots != null && i < gm.humanPlayer.slots.Length) ? gm.humanPlayer.slots[i] : null;
                int curHSig = (hs != null && hs.IsOccupied) ? ComputeMonsterStateSig(hs.currentMonster) : -999999;
                int curHDef = (hs != null && hs.IsOccupied && hs.currentMonster != null && hs.currentMonster.IsAlive) ? hs.currentMonster.currentDef : 0;
                if (curHSig != before.humanSlotSig[i])
                {
                    var sv = GetSlotView(i, true);
                    bool isAllyTarget = casterIsHuman;
                    bool tookDmg = !isAllyTarget && (curHDef < before.humanSlotDef[i]);
                    if (!isAllyTarget)
                    {
                        dealtOffensiveHit = true;
                        if (tookDmg && sv != null)
                            sv.PlayHitFlashAndShake(new Color(1f, 0.35f, 0.25f), 7f);
                    }
                    else
                    {
                        appliedBuffOrHeal = true;
                        if (sv != null && i != casterSlotIdx) sv.PlayBuffSwellFeedback(beamColor);
                    }
                    if (!(casterIsHuman && i == casterSlotIdx) && sv != null)
                    {
                        targetEntries.Add((sv.transform.position, tookDmg));
                        if (explicitTargetSlot == i && explicitTargetIsHuman) explicitAdded = true;
                    }
                }

                var es = (gm.aiPlayer.slots != null && i < gm.aiPlayer.slots.Length) ? gm.aiPlayer.slots[i] : null;
                int curESig = (es != null && es.IsOccupied) ? ComputeMonsterStateSig(es.currentMonster) : -999999;
                int curEDef = (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive) ? es.currentMonster.currentDef : 0;
                if (curESig != before.aiSlotSig[i])
                {
                    var sv = GetSlotView(i, false);
                    bool isAllyTarget = !casterIsHuman;
                    bool tookDmg = !isAllyTarget && (curEDef < before.aiSlotDef[i]);
                    if (!isAllyTarget)
                    {
                        dealtOffensiveHit = true;
                        if (tookDmg && sv != null)
                            sv.PlayHitFlashAndShake(new Color(1f, 0.35f, 0.25f), 7f);
                    }
                    else
                    {
                        appliedBuffOrHeal = true;
                        if (sv != null && i != casterSlotIdx) sv.PlayBuffSwellFeedback(beamColor);
                    }
                    if (!(!casterIsHuman && i == casterSlotIdx) && sv != null)
                    {
                        targetEntries.Add((sv.transform.position, tookDmg));
                        if (explicitTargetSlot == i && !explicitTargetIsHuman) explicitAdded = true;
                    }
                }
            }

            // 2. Include explicit target slot if it wasn't already captured
            if (explicitTargetSlot >= 0 && !explicitAdded && !(explicitTargetIsHuman == casterIsHuman && explicitTargetSlot == casterSlotIdx))
            {
                var expSv = GetSlotView(explicitTargetSlot, explicitTargetIsHuman);
                if (expSv != null)
                {
                    bool isEnemyExplicit = explicitTargetIsHuman != casterIsHuman;
                    targetEntries.Add((expSv.transform.position, isEnemyExplicit));
                    if (!isEnemyExplicit)
                    {
                        appliedBuffOrHeal = true;
                        expSv.PlayBuffSwellFeedback(beamColor);
                    }
                    else
                    {
                        dealtOffensiveHit = true;
                    }
                }
            }

            // 3. Check Player & Enemy Commander HP changes (damage or heal!)
            if (gm.humanPlayer.currentHp != before.humanHp)
            {
                var ldr = GetLeaderTransform(true);
                bool dmgLdr = !casterIsHuman && gm.humanPlayer.currentHp < before.humanHp;
                if (ldr != null) targetEntries.Add((ldr.position, dmgLdr));
                if (dmgLdr) dealtOffensiveHit = true;
                else if (casterIsHuman && gm.humanPlayer.currentHp > before.humanHp) appliedBuffOrHeal = true;
            }
            if (gm.aiPlayer.currentHp != before.aiHp)
            {
                var ldr = GetLeaderTransform(false);
                bool dmgLdr = casterIsHuman && gm.aiPlayer.currentHp < before.aiHp;
                if (ldr != null) targetEntries.Add((ldr.position, dmgLdr));
                if (dmgLdr) dealtOffensiveHit = true;
                else if (!casterIsHuman && gm.aiPlayer.currentHp > before.aiHp) appliedBuffOrHeal = true;
            }

            // 4. Caster tactile micro-feedback: Damage/Debuff = subtle recoil tremor; Buff/Heal = smooth harmonic swell!
            if (dealtOffensiveHit)
                casterSv.PlaySkillCastRecoil();
            else if (appliedBuffOrHeal)
                casterSv.PlayBuffSwellFeedback(beamColor);

            // 5. Fire simultaneous flowing braided mist ribbons (~0.44s) — with light curling smoke on damage hits only!
            for (int t = 0; t < targetEntries.Count; t++)
            {
                StartCoroutine(BattleAnimations.AnimateSkillEnergyTether(
                    canvas.transform, startPos, targetEntries[t].pos, beamColor, targetEntries[t].isDamage));
            }
        }

        public void SpawnStatDeltaNumber(Vector3 worldPos, int delta, BattleAnimations.CombatNumKind kind, bool moveDownward = false)
        {
            if (!IsBattleScreenVisible || delta == 0) return;
            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                StartCoroutine(BattleAnimations.AnimateFloatingStatDelta(canvas.transform, worldPos, delta, kind, moveDownward));
            }
        }

        public void SpawnDamageNumber(Vector3 worldPos, int damage, bool isLeaderHit)
        {
            if (!IsBattleScreenVisible || damage <= 0) return;
            Vector3 spawnPos = worldPos;
            bool moveDownward = false;
            if (!isLeaderHit)
            {
                // Snap monster damage cleanly right above the target monster's DEF circle!
                SlotView nearest = FindNearestSlotView(worldPos);
                if (nearest != null)
                {
                    spawnPos = nearest.GetDefSocketWorldPos() + new Vector3(0f, 14f, 0f);
                }
            }
            else
            {
                bool isEnemyLeaderHit = false;
                // Record explicit leader damage timestamp so UpdateUI delta tracker never spawns a duplicate -HP!
                if (playerHpText != null && enemyHpText != null)
                {
                    float dPlayer = (worldPos - playerHpText.transform.position).sqrMagnitude;
                    float dEnemy  = (worldPos - enemyHpText.transform.position).sqrMagnitude;
                    if (dPlayer <= dEnemy) lastExplicitPlayerLeaderDmgTime = Time.unscaledTime;
                    else
                    {
                        lastExplicitEnemyLeaderDmgTime = Time.unscaledTime;
                        isEnemyLeaderHit = true;
                    }
                }
                else
                {
                    lastExplicitPlayerLeaderDmgTime = Time.unscaledTime;
                    lastExplicitEnemyLeaderDmgTime = Time.unscaledTime;
                }
                // On Mobile (20:9), Enemy Commander HP sits near the top edge — float downward so it never clips off-screen!
                moveDownward = isEnemyLeaderHit && UILayoutProfile.IsMobile;
                spawnPos = worldPos + new Vector3(28f, moveDownward ? -12f : 8f, 0f);
            }

            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                StartCoroutine(BattleAnimations.AnimateFloatingDamage(canvas.transform, spawnPos, damage, isLeaderHit, moveDownward));
            }
            if (BattlefieldAtmosphereEngine.Instance != null)
            {
                Color pulseCol = isLeaderHit ? new Color(1f, 0.25f, 0.2f) : new Color(1f, 0.65f, 0.25f);
                BattlefieldAtmosphereEngine.Instance.TriggerActionPulse(pulseCol, isLeaderHit ? 1.4f : 0.85f);
            }
        }

        private SlotView FindNearestSlotView(Vector3 worldPos)
        {
            SlotView best = null;
            float bestDistSq = 95f * 95f;
            if (playerSlotViews != null)
            {
                for (int i = 0; i < playerSlotViews.Length; i++)
                {
                    var sv = playerSlotViews[i];
                    if (sv == null) continue;
                    float dSq = (sv.transform.position - worldPos).sqrMagnitude;
                    if (dSq < bestDistSq) { bestDistSq = dSq; best = sv; }
                }
            }
            if (enemySlotViews != null)
            {
                for (int i = 0; i < enemySlotViews.Length; i++)
                {
                    var sv = enemySlotViews[i];
                    if (sv == null) continue;
                    float dSq = (sv.transform.position - worldPos).sqrMagnitude;
                    if (dSq < bestDistSq) { bestDistSq = dSq; best = sv; }
                }
            }
            return best;
        }

        public void ShakeScreen()
        {
            if (!IsBattleScreenVisible) return;
            Transform target = battleScreenRoot != null ? battleScreenRoot.transform : GetComponentInParent<Canvas>()?.transform;
            if (target != null)
            {
                StartCoroutine(BattleAnimations.AnimateScreenShake(target));
            }
        }

        public void TriggerHitShake(Transform target, Color color)
        {
            if (target == null) return;

            var sv = target.GetComponent<SlotView>();
            if (sv != null)
            {
                sv.PlayHitFlashAndShake(color);
                return;
            }

            StartCoroutine(BattleAnimations.AnimateHitShake(target, color));
        }

        public SlotView GetSlotView(int index, bool isPlayer)
        {
            var arr = isPlayer ? playerSlotViews : enemySlotViews;
            if (arr != null && index >= 0 && index < arr.Length)
            {
                return arr[index];
            }
            return null;
        }

        public Transform GetLeaderTransform(bool isPlayer)
        {
            return isPlayer
                ? (playerHpText != null ? playerHpText.transform.parent : null)
                : (enemyHpText != null ? enemyHpText.transform.parent : null);
        }

        #region In-Battle Quick Settings & Game Over Conclusion

        public void ToggleBattleSettingsModal()
        {
            if (battleSettingsPanel == null) return;
            if (battleSettingsPanel.activeSelf) CloseBattleSettingsModal();
            else OpenBattleSettingsModal();
        }

        private float _settingsSnapSfx = 0.88f;
        private float _settingsSnapAmb = 0.75f;
        private bool _settingsSnapSfxMuted = false;
        private bool _settingsSnapAmbMuted = false;
        private bool _settingsSnapFullScreen = true;

        public void OpenBattleSettingsModal()
        {
            if (battleSettingsPanel == null) return;
            if (gameOverPanel != null && gameOverPanel.activeSelf) return;

            var sm = MonsterCardGame.Audio.SoundManager.Instance;
            if (sm != null)
            {
                _settingsSnapSfx = sm.sfxVolume;
                _settingsSnapAmb = sm.ambientVolume;
                _settingsSnapSfxMuted = sm.IsSfxMuted;
                _settingsSnapAmbMuted = sm.IsAmbientMuted;
            }
            _settingsSnapFullScreen = Screen.fullScreen;

            RefreshBattleSettingsUI();
            battleSettingsPanel.SetActive(true);
            battleSettingsPanel.transform.SetAsLastSibling();
            Time.timeScale = 0f;

            if (battleSettingsModalBox != null)
            {
                if (modalPopInRoutine != null) StopCoroutine(modalPopInRoutine);
                modalPopInRoutine = StartCoroutine(AnimateModalPopInUnscaled(battleSettingsModalBox));
            }
        }

        public void SaveAndCloseBattleSettingsModal()
        {
            PlayerPrefs.Save();
            CloseBattleSettingsModal(resumeTime: true);
        }

        public void CancelAndCloseBattleSettingsModal()
        {
            var sm = MonsterCardGame.Audio.SoundManager.Instance;
            if (sm != null)
            {
                sm.SetSfxVolume(_settingsSnapSfx);
                sm.SetAmbientVolume(_settingsSnapAmb);
                if (sm.IsSfxMuted != _settingsSnapSfxMuted) sm.ToggleSfxMute();
                if (sm.IsAmbientMuted != _settingsSnapAmbMuted) sm.ToggleAmbientMute();
            }
            if (Screen.fullScreen != _settingsSnapFullScreen)
            {
                ToggleFullScreen();
            }
            RefreshBattleSettingsUI();
            CloseBattleSettingsModal(resumeTime: true);
        }

        public void CloseBattleSettingsModal(bool resumeTime = true)
        {
            if (battleSettingsPanel != null)
            {
                battleSettingsPanel.SetActive(false);
            }
            if (resumeTime)
            {
                bool inMenuOrOverlay = CardGalleryUIManager.Instance != null && CardGalleryUIManager.Instance.IsAnyOverlayActive;
                if (!inMenuOrOverlay) Time.timeScale = 1f;
            }
        }

        public void RefreshBattleSettingsUI()
        {
            var sm = MonsterCardGame.Audio.SoundManager.Instance;
            if (sm != null)
            {
                if (settingsSfxSlider != null) settingsSfxSlider.SetValueWithoutNotify(sm.sfxVolume);
                if (settingsSfxPercentText != null)
                {
                    settingsSfxPercentText.text = sm.IsSfxMuted ? "MUTED" : $"{Mathf.RoundToInt(sm.sfxVolume * 100f)}%";
                    settingsSfxPercentText.color = sm.IsSfxMuted ? new Color(0.95f, 0.56f, 0.52f) : new Color(0.99f, 0.89f, 0.60f);
                }
                if (settingsSfxMuteText != null)
                {
                    settingsSfxMuteText.text = sm.IsSfxMuted ? "MUTED" : "ON";
                    settingsSfxMuteText.color = sm.IsSfxMuted ? new Color(0.96f, 0.68f, 0.64f) : new Color(0.93f, 0.86f, 0.70f);
                }

                if (settingsAmbSlider != null) settingsAmbSlider.SetValueWithoutNotify(sm.ambientVolume);
                if (settingsAmbPercentText != null)
                {
                    settingsAmbPercentText.text = sm.IsAmbientMuted ? "MUTED" : $"{Mathf.RoundToInt(sm.ambientVolume * 100f)}%";
                    settingsAmbPercentText.color = sm.IsAmbientMuted ? new Color(0.95f, 0.56f, 0.52f) : new Color(0.99f, 0.89f, 0.60f);
                }
                if (settingsAmbMuteText != null)
                {
                    settingsAmbMuteText.text = sm.IsAmbientMuted ? "MUTED" : "ON";
                    settingsAmbMuteText.color = sm.IsAmbientMuted ? new Color(0.96f, 0.68f, 0.64f) : new Color(0.93f, 0.86f, 0.70f);
                }
            }

            if (settingsFullscreenText != null)
            {
                settingsFullscreenText.text = Screen.fullScreen ? "DISPLAY: FULLSCREEN" : "DISPLAY: WINDOWED";
            }
        }

        public void OnRestartFromSettings()
        {
            CloseBattleSettingsModal(resumeTime: true);
            OnRestartClicked();
        }

        /// <summary>
        /// Completely isolates and cleans all transient battle modals, banners, floating text,
        /// flying cards, dragged cards, Covenant VFX, and Spell VFX whenever exiting to menus.
        /// </summary>
        public void ResetAndIsolateForMenuExit()
        {
            CloseBattleSettingsModal(resumeTime: false);
            CloseMobileInspectPopup();
            if (gameOverPanel != null) gameOverPanel.SetActive(false);
            if (combatLogPanelObj != null) combatLogPanelObj.SetActive(false);

            CancelPendingAbilityTargeting(silent: true);
            CancelPendingSpellTargeting(silent: true);
            HighlightSacrificeDropZone(false, false);

            if (activeDraggingCard != null)
            {
                if (activeDraggingCard.gameObject != null)
                {
                    Destroy(activeDraggingCard.gameObject);
                }
                activeDraggingCard = null;
            }

            if (covenantVfxRoutine != null)
            {
                StopCoroutine(covenantVfxRoutine);
                covenantVfxRoutine = null;
            }
            CleanupActiveCovenantVfx();
            deferredBannersWhileVfx.Clear();

            // Clear every transient battle banner, floating damage/status text, shockwave, and flying card
            ClearTransformChildren(battleTransientVfxLayer);
            ClearTransformChildren(cardFlightLayer);
            activeFlightVisuals.Clear();

            if (SpellVFXSystem.Instance != null)
            {
                SpellVFXSystem.Instance.Clear();
            }

            if (battleScreenRoot != null)
            {
                battleScreenRoot.transform.localPosition = Vector3.zero;
            }

            // Safety-belt sweep: remove any stray transient battle overlays accidentally sitting directly on MainCanvas
            var rootCanvas = GetComponentInParent<Canvas>();
            if (rootCanvas != null)
            {
                rootCanvas.transform.localPosition = Vector3.zero;
                for (int i = rootCanvas.transform.childCount - 1; i >= 0; i--)
                {
                    var child = rootCanvas.transform.GetChild(i);
                    if (child == null) continue;
                    string n = child.name;
                    if (n == "TurnBanner" || n == "SpellCastBanner" || n == "EnvShiftBanner" ||
                        n == "AbilityCastBanner" || n == "FloatingDamage" || n == "FloatingStatus" ||
                        n == "FloatingHealText" || n == "AbilityShockwaveRing" || n == "AbilityBurstFlash")
                    {
                        Destroy(child.gameObject);
                    }
                }
            }
        }

        private static void ClearTransformChildren(Transform parent)
        {
            if (parent == null) return;
            for (int i = parent.childCount - 1; i >= 0; i--)
            {
                var c = parent.GetChild(i);
                if (c != null) Destroy(c.gameObject);
            }
        }

        public void OnReturnToMainMenuClicked()
        {
            StopGameOverRevealIfRunning();
            var gm = GameManager.Instance;
            if (gm != null && (gm.currentPhase == GamePhase.GameOver ||
                (gm.humanPlayer != null && !gm.humanPlayer.IsAlive) ||
                (gm.aiPlayer != null && !gm.aiPlayer.IsAlive)))
            {
                gm.currentPhase = GamePhase.GameOver;
                gm.isMatchStarted = false;
            }
            ResetAndIsolateForMenuExit();

            if (CardGalleryUIManager.Instance != null)
            {
                CardGalleryUIManager.Instance.ShowMainMenu();
            }
            else
            {
                OnQuitClicked();
            }
        }

        private IEnumerator AnimateModalPopInUnscaled(Transform target)
        {
            if (target == null) yield break;
            target.localScale = Vector3.one * 0.82f;
            float t = 0f;
            const float dur = 0.22f;
            while (t < dur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float p = Mathf.Clamp01(t / dur);
                float ease = 1f - Mathf.Pow(1f - p, 3f);
                target.localScale = Vector3.one * Mathf.Lerp(0.82f, 1f, ease);
                yield return null;
            }
            target.localScale = Vector3.one;
            modalPopInRoutine = null;
        }

        private static string StripTrailingWeatherEmoji(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return "Stable Weather";
            string cleaned = raw.Replace("☀️", "").Replace("☀", "").Replace("🔥", "").Replace("💧", "").Replace("❄️", "").Replace("⚡", "").Replace("🌪️", "").Trim();
            return string.IsNullOrEmpty(cleaned) ? "Stable Weather" : cleaned;
        }

        private Coroutine gameOverRevealRoutine;

        public void ShowGameOverScreen(bool isVictory, int turns, int playerHp, int enemyHp, int monstersSummoned, int spellsCast, string envName, int finalPower)
        {
            if (gameOverPanel == null) return;

            CloseBattleSettingsModal(resumeTime: false);
            CloseMobileInspectPopup();
            Time.timeScale = 1f;
            StopGameOverRevealIfRunning();

            var gm = GameManager.Instance;
            string currentOppName = (gm != null && gm.aiPlayer != null) ? gm.aiPlayer.playerName : "Opponent";

            // Swap bespoke 21:9 Black Marble & Moon-Silver Victory / Defeat artwork + heraldic crest!
            if (gameOverHeroArtImage != null)
            {
                if (cachedVictoryArtTex == null) cachedVictoryArtTex = MarbleUITheme.GetTexture(MarbleUITheme.VictoryBgWide) ?? Resources.Load<Texture2D>("UI/victory_art");
                if (cachedDefeatArtTex == null) cachedDefeatArtTex = MarbleUITheme.GetTexture(MarbleUITheme.DefeatBgWide) ?? Resources.Load<Texture2D>("UI/defeat_art");
                Texture2D targetArt = isVictory ? cachedVictoryArtTex : cachedDefeatArtTex;
                if (targetArt != null) gameOverHeroArtImage.texture = targetArt;

                Transform crestTr = gameOverHeroArtImage.transform.parent != null
                    ? gameOverHeroArtImage.transform.parent.Find("GameOverCrestBadge")
                    : null;
                if (crestTr != null)
                {
                    var crestImg = crestTr.GetComponent<Image>();
                    if (crestImg != null)
                    {
                        MarbleUITheme.ApplySprite(crestImg, isVictory ? MarbleUITheme.VictoryCrest : MarbleUITheme.DefeatCrest, true);
                    }
                }
            }

            if (gameOverTitleText != null)
            {
                gameOverTitleText.font = LocalizationManager.GetActiveFont(true);
                gameOverTitleText.fontStyle = FontStyle.Normal;
                gameOverTitleText.text = LocalizationManager.T(isVictory ? "VICTORY" : "DEFEAT", isVictory ? "VICTORY" : "DEFEAT");
                gameOverTitleText.color = isVictory ? new Color(0.99f, 0.89f, 0.60f) : new Color(0.97f, 0.48f, 0.48f);
            }

            if (gameOverSubtitleText != null)
            {
                gameOverSubtitleText.font = LocalizationManager.GetActiveFont(false);
                gameOverSubtitleText.fontStyle = FontStyle.Normal;
                string subFmt = LocalizationManager.TRaw(isVictory ? "VICTORY_SUBTITLE" : "DEFEAT_SUBTITLE",
                    isVictory
                        ? "You triumphed over {0} and claimed dominion over the arena."
                        : "{0} prevailed in battle. Regroup your forces and strike back.");
                gameOverSubtitleText.text = LocalizationManager.FormatText(string.Format(subFmt, currentOppName));
                gameOverSubtitleText.color = isVictory ? new Color(0.94f, 0.92f, 0.86f) : new Color(0.95f, 0.86f, 0.86f);
            }

            if (restartGameButton != null)
            {
                var btnTxt = restartGameButton.GetComponentInChildren<Text>();
                if (btnTxt != null)
                {
                    LocalizationManager.ApplyToText(btnTxt, "PLAY_AGAIN", "PLAY AGAIN", true);
                }
            }

            // Calm dramatic settle before fading in smoothly so the final blow & battlefield breathe first!
            gameOverPanel.SetActive(true);
            gameOverPanel.transform.SetAsLastSibling();
            var cg = gameOverPanel.GetComponent<CanvasGroup>() ?? gameOverPanel.AddComponent<CanvasGroup>();
            cg.alpha = 0f;
            cg.interactable = false;
            cg.blocksRaycasts = false;
            gameOverRevealRoutine = StartCoroutine(FadeInGameOverRoutine(cg));
        }

        private IEnumerator FadeInGameOverRoutine(CanvasGroup cg)
        {
            if (cg == null) yield break;
            Transform modalTr = gameOverPanel != null ? gameOverPanel.transform.Find("ModalBox") : null;
            if (modalTr != null) modalTr.localScale = Vector3.one * 0.96f;

            // Let the battlefield calm down for 1.15 seconds before gracefully fading in Victory / Defeat
            yield return new WaitForSecondsRealtime(1.15f);

            const float fadeDur = 0.70f;
            float t = 0f;
            while (t < fadeDur)
            {
                if (gameOverPanel == null || !gameOverPanel.activeInHierarchy)
                {
                    gameOverRevealRoutine = null;
                    yield break;
                }
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float p = Mathf.Clamp01(t / fadeDur);
                float smooth = p * p * (3f - 2f * p);
                cg.alpha = smooth;
                if (modalTr != null)
                {
                    float sc = Mathf.Lerp(0.96f, 1.0f, smooth);
                    modalTr.localScale = Vector3.one * sc;
                }
                if (p >= 0.45f)
                {
                    cg.interactable = true;
                    cg.blocksRaycasts = true;
                }
                yield return null;
            }

            cg.alpha = 1f;
            cg.interactable = true;
            cg.blocksRaycasts = true;
            if (modalTr != null) modalTr.localScale = Vector3.one;
            gameOverRevealRoutine = null;
        }

        private void StopGameOverRevealIfRunning()
        {
            if (gameOverRevealRoutine != null)
            {
                StopCoroutine(gameOverRevealRoutine);
                gameOverRevealRoutine = null;
            }
        }

        public void OnRestartClicked()
        {
            StopGameOverRevealIfRunning();
            CloseBattleSettingsModal(resumeTime: true);
            if (gameOverPanel != null) gameOverPanel.SetActive(false);
            var gm = GameManager.Instance;
            if (gm != null && !gm.isSimulatorMode)
            {
                gm.RestartGame();
            }
        }

        #endregion

        #region Covenant Battlefield Cut-In VFX (Light Translucent Veil + Exact-Arena Soft Vignette + Card Settle)

        private RectTransform covenantCutInHost;
        private Image covenantSpotlightDimmer;
        private RawImage covenantVfxOverlayImage;
        private VideoPlayer covenantVfxPlayer;
        private RenderTexture covenantVfxRenderTex;
        private Material covenantBlackKeyMaterial;
        private Coroutine covenantVfxRoutine;
        private readonly Queue<Action> deferredBannersWhileVfx = new Queue<Action>();
        public bool IsCovenantVfxActive => covenantVfxRoutine != null;

        public static bool HasCovenantVfxVideo(int cardId)
        {
            return ResolveCovenantCutInVideoPath(cardId) != null;
        }

        private void FlushDeferredBannersAfterVfx()
        {
            while (deferredBannersWhileVfx.Count > 0)
            {
                var act = deferredBannersWhileVfx.Dequeue();
                act?.Invoke();
            }
        }

        public void PlayCovenantVfxOverlay(CardData covCard, bool isPlayerSide = true)
        {
            if (!IsBattleScreenVisible) return;
            if (covCard == null) return;
            string videoPath = ResolveCovenantCutInVideoPath(covCard.id);
            if (string.IsNullOrEmpty(videoPath)) return;

            CleanupActiveCovenantVfx();
            ClearTransientBannersForCovenantVfx();
            covenantVfxRoutine = StartCoroutine(PlayCovenantCutInRoutine(covCard, videoPath, isPlayerSide));
        }

        private void ClearTransientBannersForCovenantVfx()
        {
            Transform overlayHost = (centerBoardRect != null && centerBoardRect.parent != null)
                ? centerBoardRect.parent
                : (GetComponentInParent<Canvas>()?.transform);
            if (overlayHost == null) return;
            string[] bannerNames = { "TurnBanner", "SpellCastBanner", "EnvShiftBanner", "AbilityCastBanner" };
            foreach (string bn in bannerNames)
            {
                Transform t = overlayHost.Find(bn);
                if (t != null) Destroy(t.gameObject);
            }
        }

        private void CleanupActiveCovenantVfx()
        {
            if (covenantVfxRoutine != null)
            {
                StopCoroutine(covenantVfxRoutine);
                covenantVfxRoutine = null;
            }
            if (covenantVfxPlayer != null && covenantVfxPlayer.isPlaying)
                covenantVfxPlayer.Stop();
            if (covenantCutInHost != null)
                covenantCutInHost.gameObject.SetActive(false);
            if (covenantVfxOverlayImage != null)
                covenantVfxOverlayImage.gameObject.SetActive(false);
            if (covenantSpotlightDimmer != null)
            {
                covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0f);
                covenantSpotlightDimmer.gameObject.SetActive(false);
            }
        }

        private static string ResolveCovenantCutInVideoPath(int cardId)
        {
            if (cardId <= 0) return null;
            string[] roots =
            {
                Path.Combine(Application.streamingAssetsPath, "VFX", "Covenants"),
                @"D:\deck game\UnityGame\Assets\StreamingAssets\VFX\Covenants",
                @"D:\deck game\Builds\Game_Windows_Exe\MonsterCardGame_Data\StreamingAssets\VFX\Covenants"
            };
            string[] exts = { ".mp4", ".webm" };
            foreach (var r in roots)
            {
                if (string.IsNullOrEmpty(r) || !Directory.Exists(r)) continue;
                foreach (var ext in exts)
                {
                    string p = Path.Combine(r, cardId.ToString() + ext);
                    if (File.Exists(p)) return p;
                }
            }
            return null;
        }

        private void EnsureCovenantCutInInitialized()
        {
            if (covenantVfxOverlayImage != null && covenantVfxPlayer != null && covenantSpotlightDimmer != null && covenantCutInHost != null) return;

            Transform screenHost = (centerBoardRect != null && centerBoardRect.parent != null)
                ? centerBoardRect.parent
                : (GetComponentInParent<Canvas>()?.transform ?? FindFirstObjectByType<Canvas>()?.transform);
            if (screenHost == null) return;

            // Create a masked arena-exact host ABOVE BattleSlotsOverlay (cards) and BELOW CardFlightLayer!
            var hostObj = new GameObject("CovenantCutInArenaHost");
            hostObj.transform.SetParent(screenHost, false);
            covenantCutInHost = hostObj.AddComponent<RectTransform>();
            covenantCutInHost.anchorMin = new Vector2(0.2289f, 0.1850f);
            covenantCutInHost.anchorMax = new Vector2(0.7711f, 0.8150f);
            covenantCutInHost.offsetMin = Vector2.zero;
            covenantCutInHost.offsetMax = Vector2.zero;
            hostObj.AddComponent<RectMask2D>();
            PositionCovenantHostAboveBoardCards();

            // 1. Light Translucent Arena Veil (22% tint) covering the EXACT inner battlefield above all monster cards
            var dimObj = new GameObject("CovenantSpotlightDimmer");
            dimObj.transform.SetParent(covenantCutInHost, false);
            var dimRt = dimObj.AddComponent<RectTransform>();
            dimRt.anchorMin = Vector2.zero;
            dimRt.anchorMax = Vector2.one;
            dimRt.offsetMin = Vector2.zero;
            dimRt.offsetMax = Vector2.zero;
            covenantSpotlightDimmer = dimObj.AddComponent<Image>();
            covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0f);
            covenantSpotlightDimmer.raycastTarget = false;
            dimObj.SetActive(false);

            // 2. Full-HD 16:9 Cut-In Video Layer fitted edge-to-edge inside CovenantCutInArenaHost
            var overlayObj = new GameObject("CovenantVfxOverlay");
            overlayObj.transform.SetParent(covenantCutInHost, false);
            var rt = overlayObj.AddComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var fitter = overlayObj.AddComponent<AspectRatioFitter>();
            fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
            fitter.aspectRatio = 16f / 9f;

            covenantVfxOverlayImage = overlayObj.AddComponent<RawImage>();
            covenantVfxOverlayImage.raycastTarget = false;
            covenantVfxOverlayImage.color = new Color(1f, 1f, 1f, 0f);

            Shader vigShader = Shader.Find("UI/BlackKeyOverlay");
            if (vigShader != null)
            {
                covenantBlackKeyMaterial = new Material(vigShader);
                covenantVfxOverlayImage.material = covenantBlackKeyMaterial;
            }

            covenantVfxRenderTex = new RenderTexture(1280, 720, 0, RenderTextureFormat.ARGB32);
            covenantVfxRenderTex.Create();
            covenantVfxOverlayImage.texture = covenantVfxRenderTex;

            covenantVfxPlayer = overlayObj.AddComponent<VideoPlayer>();
            covenantVfxPlayer.playOnAwake = false;
            covenantVfxPlayer.isLooping = false;
            covenantVfxPlayer.renderMode = VideoRenderMode.RenderTexture;
            covenantVfxPlayer.targetTexture = covenantVfxRenderTex;
            covenantVfxPlayer.audioOutputMode = VideoAudioOutputMode.Direct;
            covenantVfxPlayer.source = VideoSource.Url;

            overlayObj.SetActive(false);
            hostObj.SetActive(false);
        }

        private void PositionCovenantHostAboveBoardCards()
        {
            if (covenantCutInHost == null || covenantCutInHost.parent == null) return;
            Transform parent = covenantCutInHost.parent;
            Transform slotsTr = parent.Find("BattleSlotsOverlay");
            Transform flightTr = (cardFlightLayer != null) ? cardFlightLayer : parent.Find("CardFlightLayer");
            if (flightTr != null && flightTr.parent == parent)
            {
                covenantCutInHost.SetSiblingIndex(Mathf.Max(0, flightTr.GetSiblingIndex() - 1));
            }
            else if (slotsTr != null)
            {
                covenantCutInHost.SetSiblingIndex(slotsTr.GetSiblingIndex() + 1);
            }
            else
            {
                covenantCutInHost.SetAsLastSibling();
            }
        }

        private IEnumerator PlayCovenantCutInRoutine(CardData covCard, string videoPath, bool isPlayerSide)
        {
            EnsureCovenantCutInInitialized();
            if (covenantVfxOverlayImage == null || covenantVfxPlayer == null || covenantSpotlightDimmer == null)
            {
                covenantVfxRoutine = null;
                FlushDeferredBannersAfterVfx();
                yield break;
            }

            if (covenantVfxRenderTex != null)
            {
                RenderTexture prevActive = RenderTexture.active;
                RenderTexture.active = covenantVfxRenderTex;
                GL.Clear(true, true, Color.clear);
                RenderTexture.active = prevActive;
            }

            covenantVfxOverlayImage.material = covenantBlackKeyMaterial;
            PositionCovenantHostAboveBoardCards();
            covenantCutInHost.gameObject.SetActive(true);
            covenantSpotlightDimmer.transform.SetAsLastSibling();
            covenantVfxOverlayImage.transform.SetAsLastSibling();

            covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0f);
            covenantSpotlightDimmer.gameObject.SetActive(true);
            covenantVfxOverlayImage.color = new Color(1f, 1f, 1f, 0f);
            covenantVfxOverlayImage.gameObject.SetActive(true);

            string uri = videoPath.StartsWith("http", StringComparison.OrdinalIgnoreCase)
                ? videoPath
                : "file:///" + videoPath.Replace("\\", "/");
            covenantVfxPlayer.Stop();
            covenantVfxPlayer.url = uri;
            float vol = (MonsterCardGame.Audio.SoundManager.Instance != null)
                ? (MonsterCardGame.Audio.SoundManager.Instance.IsSfxMuted ? 0f : MonsterCardGame.Audio.SoundManager.Instance.signatureSfxVolume)
                : 0.95f;
            covenantVfxPlayer.SetDirectAudioVolume(0, vol);
            covenantVfxPlayer.Prepare();

            // Smoothly fade in a light 22% translucent veil while video prepares (0.18s) so board & cards stay visible
            float prepTimeout = 1.5f;
            float dimTime = 0f;
            while ((!covenantVfxPlayer.isPrepared || dimTime < 0.16f) && prepTimeout > 0f)
            {
                float dt = Time.unscaledDeltaTime;
                prepTimeout -= dt;
                dimTime += dt;
                float da = Mathf.Clamp01(dimTime / 0.18f) * 0.22f;
                covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, da);
                yield return null;
            }

            if (!covenantVfxPlayer.isPrepared)
            {
                CleanupActiveCovenantVfx();
                FlushDeferredBannersAfterVfx();
                yield break;
            }

            covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0.22f);
            MonsterCardGame.Audio.SoundManager.Instance?.DuckBgm(2.55f, 0.24f);
            covenantVfxPlayer.Play();

            float maxDuration = 2.50f;
            float fadeInDur = 0.14f;
            float fadeOutStart = maxDuration - 0.34f;
            float elapsed = 0f;
            bool launchedSettleCard = false;

            Button targetSlotBtn = isPlayerSide ? playerCovenantSlotButton : enemyCovenantSlotButton;

            while (elapsed < maxDuration && (covenantVfxPlayer.isPlaying || elapsed < 0.25f))
            {
                if (elapsed < fadeInDur)
                {
                    covenantVfxOverlayImage.color = new Color(1f, 1f, 1f, Mathf.Clamp01(elapsed / fadeInDur));
                }
                else if (elapsed >= fadeOutStart)
                {
                    if (!launchedSettleCard)
                    {
                        launchedSettleCard = true;
                        LaunchCovenantSettleFlight(covCard, targetSlotBtn);
                    }
                    float u = Mathf.Clamp01((elapsed - fadeOutStart) / (maxDuration - fadeOutStart));
                    covenantVfxOverlayImage.color = new Color(1f, 1f, 1f, Mathf.Clamp01(1f - u));
                    covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0.22f * Mathf.Clamp01(1f - u));
                }
                else
                {
                    covenantVfxOverlayImage.color = Color.white;
                    covenantSpotlightDimmer.color = new Color(0.01f, 0.01f, 0.02f, 0.22f);
                }

                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }

            if (!launchedSettleCard)
            {
                LaunchCovenantSettleFlight(covCard, targetSlotBtn);
            }

            CleanupActiveCovenantVfx();
            FlushDeferredBannersAfterVfx();
        }

        private void LaunchCovenantSettleFlight(CardData covCard, Button targetSlotBtn)
        {
            if (covCard == null) return;
            Vector3 startPos = (centerBoardRect != null) ? centerBoardRect.position : transform.position;
            Vector3 targetPos = (targetSlotBtn != null) ? targetSlotBtn.transform.position : startPos;
            var visual = CreateFlyingCardVisual(covCard, false, out _);
            if (visual == null) return;
            StartCoroutine(BattleAnimations.AnimateBoardCardFlight(
                visual,
                startPos,
                targetPos,
                0.38f,
                0.92f,
                0.42f,
                26f,
                null,
                0.08f,
                () =>
                {
                    if (targetSlotBtn != null)
                        StartCoroutine(PulseCovenantSlotLanding(targetSlotBtn.transform));
                }));
        }

        private IEnumerator PulseCovenantSlotLanding(Transform slotTr)
        {
            if (slotTr == null) yield break;
            float t = 0f;
            float d = 0.24f;
            while (t < d && slotTr != null)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / d);
                float s = 1f + 0.18f * Mathf.Sin(u * Mathf.PI);
                slotTr.localScale = new Vector3(s, s, 1f);
                yield return null;
            }
            if (slotTr != null) slotTr.localScale = Vector3.one;
        }

        #endregion
    }
}
