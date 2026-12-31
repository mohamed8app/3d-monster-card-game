using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;
using MonsterCardGame.UI;

namespace MonsterCardGame.Core
{
    public enum DuoPingType
    {
        FocusTarget = 0,
        GuardHere = 1,
        NeedAssist = 2,
        HoldTrap = 3,
        Respect = 4
    }

    /// <summary>
    /// Independent per-player resource & deck state for one seat in 2v2 Duo Mode.
    /// Board slots (0..5) and Team HP (600) remain shared on the team's PlayerState.
    /// </summary>
    [Serializable]
    public class DuoSeatState
    {
        public int seatIndex;      // 0: You (A1), 1: AI Partner (A2), 2: AI Enemy 1 (B1), 3: AI Enemy 2 (B2)
        public int teamIndex;      // 0: Team A (Bottom), 1: Team B (Top)
        public string seatName;
        public int minSlot;        // 0 for A1/B1, 3 for A2/B2
        public int maxSlot;        // 2 for A1/B1, 5 for A2/B2

        // Independent Resources
        public int power = 0;
        public int currentMana = 0;
        public int lockedManaNext = 0;
        public int lockedManaThisTurn = 0;
        public bool hasSacrificedThisTurn = false;
        public bool hasAetherDrawnThisTurn = false;
        public int fatigueCount = 0;
        public int deckCycleCount = 1;
        public int bonusTempManaPending = 0; // Granted via Veil Portal Aether Conduit

        // Independent Collections
        public List<CardData> baseDeck = new List<CardData>();
        public List<CardData> deck = new List<CardData>();
        public List<CardData> hand = new List<CardData>();
        public List<CardData> graveyard = new List<CardData>();
        public Dictionary<CardData, int> handDrawnTurn = new Dictionary<CardData, int>();
        public HashSet<CardData> copiedHandCards = new HashSet<CardData>();
        public Dictionary<CardData, int> exactCardManaDiscounts = new Dictionary<CardData, int>();
        public Dictionary<CardData, int> exactCardManaTaxes = new Dictionary<CardData, int>();
        public HashSet<CardData> exactCardManaCap1 = new HashSet<CardData>();
        public Dictionary<int, int> discountedCardIds = new Dictionary<int, int>();
        public HashSet<int> recalledDiscountedIds = new HashSet<int>();

        // Independent Per-Seat Turn / Spell / Tax State
        public int nextSpellRepeats = 0;
        public int nextSpellBonusPower = 0;
        public int tempSpellPowerBonus = 0;
        public int firstSpellDisc1t = 0;
        public int evoFirstMageDisc = 0;
        public int spellsPlayedThisTurn = 0;
        public int cardsPlayedThisTurn = 0;
        public int monstersSummonedThisTurn = 0;
        public int manaSpentThisTurn = 0;
        public int cardsDrawnThisTurn = 0;
        public int spellTaxTurns = 0;
        public int spellTaxAmt = 0;
        public int monsterTaxTurns = 0;
        public int monsterTaxAmt = 0;
        public int skillTaxTurns = 0;
        public int skillTaxAmt = 0;
        public int noSacTurns = 0;
        public int denyDrawSacTurns = 0;
        public int noDrawTurns = 0;

        // Independent Leader & Covenant (scoped to owner)
        public CardData activeLeader = null;
        public CardData activeCovenant = null;
        public bool leaderExorcised = false;
        public int leaderBetrayedTurns = 0;
        public int leaderMutedTurns = 0;
        public bool covenantDestroyed = false;
        public int covenantMutedTurns = 0;
        public int covenantPlayedRound = 0;

        public bool OwnsSlot(int slotIndex) => slotIndex >= minSlot && slotIndex <= maxSlot;
    }

    /// <summary>
    /// Official 2v2 Tag-Team Duo Mode Manager (Deck of Veils v1.5 Blueprint).
    /// Runs cleanly on top of the existing 6-slot engine (3+3 unified frontline, 600 shared Team HP)
    /// with ZERO modifications to the 1,500 cards or 1v1 mode.
    /// </summary>
    public class DuoModeManager : MonoBehaviour
    {
        public static DuoModeManager Instance { get; private set; }

        public const int DuoTeamMaxHp = 600;
        public const int VeilPortalManaCost = 2;
        public const int EnvironmentLockTurns = 2; // 2v2 exclusive: 1 full turn per team

        [NonSerialized] public readonly DuoSeatState[] seats = new DuoSeatState[4];
        [NonSerialized] public int activeTeamASeat = 0; // 0 = Human (A1), 1 = AI Partner (A2)
        [NonSerialized] public int activeTeamBSeat = 2; // 2 = AI Enemy 1 (B1), 3 = AI Enemy 2 (B2)
        [NonSerialized] public bool isPartnerTurnExecuting = false;
        [NonSerialized] public bool isPartnerAtomicAction = false;
        [NonSerialized] public bool isEnemyDuoTurnExecuting = false;
        private Coroutine partnerConcurrentRoutine = null;
        private Coroutine enemyDuoRoutine = null;

        // 2v2 Exclusive Mechanics State
        [NonSerialized] public int environmentLockTurnsRemaining = 0;
        [NonSerialized] public bool veilPortalUsedThisTurn = false;
        [NonSerialized] public int lentSlotForPartner = -1; // -1 = none, 0..2 = empty slot lent by Human to AI Partner
        [NonSerialized] public DuoPingType? lastPartnerPing = null;
        [NonSerialized] public int lastPingTurn = -1;

        public DuoSeatState HumanSeat => seats[0];
        public DuoSeatState PartnerSeat => seats[1];
        public DuoSeatState Enemy1Seat => seats[2];
        public DuoSeatState Enemy2Seat => seats[3];

        public bool IsEnvironmentLocked => environmentLockTurnsRemaining > 0;

        public static DuoModeManager EnsureInstance()
        {
            if (Instance != null) return Instance;
            var gm = GameManager.Instance;
            if (gm != null)
            {
                var existing = gm.GetComponent<DuoModeManager>();
                if (existing != null)
                {
                    Instance = existing;
                    return Instance;
                }
                Instance = gm.gameObject.AddComponent<DuoModeManager>();
                return Instance;
            }
            var go = new GameObject("DuoModeManager");
            Instance = go.AddComponent<DuoModeManager>();
            return Instance;
        }

        private void Awake()
        {
            if (Instance == null) Instance = this;
            else if (Instance != this) Destroy(this);
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        /// <summary>
        /// Initializes a fresh 2v2 match: 4 independent 40-card decks (no duplicate Leaders per team),
        /// 600 shared Team HP per side, 3+3 frontline ownership, and clean 2v2 state.
        /// </summary>
        public void InitializeDuoMatch(
            GameManager gm,
            List<CardData> humanDeck,
            List<CardData> partnerDeck,
            List<CardData> enemy1Deck,
            List<CardData> enemy2Deck)
        {
            if (gm == null || gm.humanPlayer == null || gm.aiPlayer == null) return;

            EnsureNoDuplicateLeadersInTeam(humanDeck, partnerDeck, gm);
            EnsureNoDuplicateLeadersInTeam(enemy1Deck, enemy2Deck, gm);

            seats[0] = CreateSeat(0, 0, "YOU (A1)", 0, 2, humanDeck);
            seats[1] = CreateSeat(1, 0, "ALLY AI (A2)", 3, 5, partnerDeck);
            seats[2] = CreateSeat(2, 1, "FOE AI-1 (B1)", 0, 2, enemy1Deck);
            seats[3] = CreateSeat(3, 1, "FOE AI-2 (B2)", 3, 5, enemy2Deck);

            activeTeamASeat = 0;
            activeTeamBSeat = 2;
            isPartnerTurnExecuting = false;
            isEnemyDuoTurnExecuting = false;
            environmentLockTurnsRemaining = 0;
            veilPortalUsedThisTurn = false;
            lentSlotForPartner = -1;
            lastPartnerPing = null;
            lastPingTurn = -1;

            // Shared Team HP: 600 / 600
            gm.humanPlayer.maxHp = DuoTeamMaxHp;
            gm.humanPlayer.currentHp = DuoTeamMaxHp;
            gm.aiPlayer.maxHp = DuoTeamMaxHp;
            gm.aiPlayer.currentHp = DuoTeamMaxHp;

            // Draw opening hands for Partner (Seat 1: 5 cards like P1) & Enemy 2 (Seat 3: 6 cards like P2)
            // Note: Seat 0 (humanPlayer) & Seat 2 (aiPlayer) are drawn by GameManager.StartGame(),
            // then captured into seats[0] & seats[2] right after opening draws.
            int p1Draws = Mathf.Max(0, gm.firstPlayerOpeningHand);
            int p2Draws = Mathf.Max(0, gm.secondPlayerOpeningHand);
            DrawOpeningCardsForSeat(seats[1], p1Draws);
            DrawOpeningCardsForSeat(seats[3], p2Draws);
        }

        /// <summary>
        /// Captures GameManager's post-opening-draw state for Seat 0 and Seat 2.
        /// </summary>
        public void SyncInitialPrimarySeats(GameManager gm)
        {
            if (gm == null) return;
            CaptureSeatFromPlayerState(seats[0], gm.humanPlayer);
            CaptureSeatFromPlayerState(seats[2], gm.aiPlayer);
        }

        private DuoSeatState CreateSeat(int idx, int team, string name, int minS, int maxS, List<CardData> deckList)
        {
            var s = new DuoSeatState
            {
                seatIndex = idx,
                teamIndex = team,
                seatName = name,
                minSlot = minS,
                maxSlot = maxS,
                power = 0,
                currentMana = 0,
                deckCycleCount = 1
            };
            if (deckList != null)
            {
                s.baseDeck = new List<CardData>(deckList);
                s.deck = new List<CardData>(deckList);
                ShuffleList(s.deck);
            }
            return s;
        }

        private void DrawOpeningCardsForSeat(DuoSeatState seat, int count)
        {
            if (seat == null) return;
            seat.hand.Clear();
            for (int i = 0; i < count && seat.deck.Count > 0 && seat.hand.Count < PlayerState.DefaultMaxHandSize; i++)
            {
                var c = seat.deck[0];
                seat.deck.RemoveAt(0);
                if (c != null) seat.hand.Add(c);
            }
            seat.handDrawnTurn.Clear();
        }

        private void EnsureNoDuplicateLeadersInTeam(List<CardData> primaryDeck, List<CardData> secondaryDeck, GameManager gm)
        {
            if (primaryDeck == null || secondaryDeck == null || gm == null || gm.allLeaders == null || gm.allLeaders.Count == 0)
                return;

            var primaryLeaderIds = new HashSet<int>();
            foreach (var c in primaryDeck)
                if (c != null && c.cardType == CardType.Leader) primaryLeaderIds.Add(c.id);

            if (primaryLeaderIds.Count == 0) return;

            for (int i = 0; i < secondaryDeck.Count; i++)
            {
                var c = secondaryDeck[i];
                if (c != null && c.cardType == CardType.Leader && primaryLeaderIds.Contains(c.id))
                {
                    // Replace with a distinct Leader so teammates never duplicate the exact same Leader
                    foreach (var cand in gm.allLeaders)
                    {
                        if (cand != null && !primaryLeaderIds.Contains(cand.id))
                        {
                            secondaryDeck[i] = gm.CloneCardById(cand.id) ?? cand;
                            primaryLeaderIds.Add(cand.id);
                            break;
                        }
                    }
                }
            }
        }

        private static void ShuffleList<T>(List<T> list)
        {
            for (int i = list.Count - 1; i > 0; i--)
            {
                int j = UnityEngine.Random.Range(0, i + 1);
                T tmp = list[i];
                list[i] = list[j];
                list[j] = tmp;
            }
        }

        // =========================================================================
        // SEAT SWAP ENGINE (Shared 6-Slot Board + 600 HP, Independent Hand/Mana/Leader/Covenant)
        // =========================================================================

        public void CaptureSeatFromPlayerState(DuoSeatState seat, PlayerState ps)
        {
            if (seat == null || ps == null) return;
            seat.power = ps.power;
            seat.currentMana = ps.currentMana;
            seat.lockedManaNext = ps.lockedManaNext;
            seat.lockedManaThisTurn = ps.lockedManaThisTurn;
            seat.hasSacrificedThisTurn = ps.hasSacrificedThisTurn;
            seat.hasAetherDrawnThisTurn = ps.hasAetherDrawnThisTurn;
            seat.fatigueCount = ps.fatigueCount;
            seat.deckCycleCount = ps.deckCycleCount;

            seat.baseDeck = new List<CardData>(ps.baseDeck);
            seat.deck = new List<CardData>(ps.deck);
            seat.hand = new List<CardData>(ps.hand);
            seat.graveyard = new List<CardData>(ps.graveyard);
            seat.handDrawnTurn = new Dictionary<CardData, int>(ps.handDrawnTurn);
            seat.copiedHandCards = new HashSet<CardData>(ps.copiedHandCards);
            seat.exactCardManaDiscounts = new Dictionary<CardData, int>(ps.exactCardManaDiscounts);
            seat.exactCardManaTaxes = new Dictionary<CardData, int>(ps.exactCardManaTaxes);
            seat.exactCardManaCap1 = new HashSet<CardData>(ps.exactCardManaCap1);
            seat.discountedCardIds = new Dictionary<int, int>(ps.discountedCardIds);
            seat.recalledDiscountedIds = new HashSet<int>(ps.recalledDiscountedIds);

            seat.nextSpellRepeats = ps.nextSpellRepeats;
            seat.nextSpellBonusPower = ps.nextSpellBonusPower;
            seat.tempSpellPowerBonus = ps.tempSpellPowerBonus;
            seat.firstSpellDisc1t = ps.firstSpellDisc1t;
            seat.evoFirstMageDisc = ps.evoFirstMageDisc;
            seat.spellsPlayedThisTurn = ps.spellsPlayedThisTurn;
            seat.cardsPlayedThisTurn = ps.cardsPlayedThisTurn;
            seat.monstersSummonedThisTurn = ps.monstersSummonedThisTurn;
            seat.manaSpentThisTurn = ps.manaSpentThisTurn;
            seat.cardsDrawnThisTurn = ps.cardsDrawnThisTurn;
            seat.spellTaxTurns = ps.spellTaxTurns;
            seat.spellTaxAmt = ps.spellTaxAmt;
            seat.monsterTaxTurns = ps.monsterTaxTurns;
            seat.monsterTaxAmt = ps.monsterTaxAmt;
            seat.skillTaxTurns = ps.skillTaxTurns;
            seat.skillTaxAmt = ps.skillTaxAmt;
            seat.noSacTurns = ps.noSacTurns;
            seat.denyDrawSacTurns = ps.denyDrawSacTurns;
            seat.noDrawTurns = ps.noDrawTurns;

            seat.activeLeader = ps.activeLeader;
            seat.activeCovenant = ps.activeCovenant;
            seat.leaderExorcised = ps.leaderExorcised;
            seat.leaderBetrayedTurns = ps.leaderBetrayedTurns;
            seat.leaderMutedTurns = ps.leaderMutedTurns;
            seat.covenantDestroyed = ps.covenantDestroyed;
            seat.covenantMutedTurns = ps.covenantMutedTurns;
            seat.covenantPlayedRound = ps.covenantPlayedRound;
        }

        public void RestoreSeatToPlayerState(DuoSeatState seat, PlayerState ps)
        {
            if (seat == null || ps == null) return;
            ps.power = seat.power;
            ps.currentMana = seat.currentMana;
            ps.lockedManaNext = seat.lockedManaNext;
            ps.lockedManaThisTurn = seat.lockedManaThisTurn;
            ps.hasSacrificedThisTurn = seat.hasSacrificedThisTurn;
            ps.hasAetherDrawnThisTurn = seat.hasAetherDrawnThisTurn;
            ps.fatigueCount = seat.fatigueCount;
            ps.deckCycleCount = seat.deckCycleCount;

            ps.baseDeck = new List<CardData>(seat.baseDeck);
            ps.deck = new List<CardData>(seat.deck);
            ps.hand = new List<CardData>(seat.hand);
            ps.graveyard = new List<CardData>(seat.graveyard);
            ps.handDrawnTurn.Clear();
            foreach (var kv in seat.handDrawnTurn)
                ps.handDrawnTurn[kv.Key] = kv.Value;
            ps.copiedHandCards.Clear();
            foreach (var c in seat.copiedHandCards) ps.copiedHandCards.Add(c);
            ps.exactCardManaDiscounts.Clear();
            foreach (var kv in seat.exactCardManaDiscounts) ps.exactCardManaDiscounts[kv.Key] = kv.Value;
            ps.exactCardManaTaxes.Clear();
            foreach (var kv in seat.exactCardManaTaxes) ps.exactCardManaTaxes[kv.Key] = kv.Value;
            ps.exactCardManaCap1.Clear();
            foreach (var c in seat.exactCardManaCap1) ps.exactCardManaCap1.Add(c);
            ps.discountedCardIds.Clear();
            foreach (var kv in seat.discountedCardIds) ps.discountedCardIds[kv.Key] = kv.Value;
            ps.recalledDiscountedIds.Clear();
            foreach (var id in seat.recalledDiscountedIds) ps.recalledDiscountedIds.Add(id);

            ps.nextSpellRepeats = seat.nextSpellRepeats;
            ps.nextSpellBonusPower = seat.nextSpellBonusPower;
            ps.tempSpellPowerBonus = seat.tempSpellPowerBonus;
            ps.firstSpellDisc1t = seat.firstSpellDisc1t;
            ps.evoFirstMageDisc = seat.evoFirstMageDisc;
            ps.spellsPlayedThisTurn = seat.spellsPlayedThisTurn;
            ps.cardsPlayedThisTurn = seat.cardsPlayedThisTurn;
            ps.monstersSummonedThisTurn = seat.monstersSummonedThisTurn;
            ps.manaSpentThisTurn = seat.manaSpentThisTurn;
            ps.cardsDrawnThisTurn = seat.cardsDrawnThisTurn;
            ps.spellTaxTurns = seat.spellTaxTurns;
            ps.spellTaxAmt = seat.spellTaxAmt;
            ps.monsterTaxTurns = seat.monsterTaxTurns;
            ps.monsterTaxAmt = seat.monsterTaxAmt;
            ps.skillTaxTurns = seat.skillTaxTurns;
            ps.skillTaxAmt = seat.skillTaxAmt;
            ps.noSacTurns = seat.noSacTurns;
            ps.denyDrawSacTurns = seat.denyDrawSacTurns;
            ps.noDrawTurns = seat.noDrawTurns;

            ps.activeLeader = seat.activeLeader;
            ps.activeCovenant = seat.activeCovenant;
            ps.leaderExorcised = seat.leaderExorcised;
            ps.leaderBetrayedTurns = seat.leaderBetrayedTurns;
            ps.leaderMutedTurns = seat.leaderMutedTurns;
            ps.covenantDestroyed = seat.covenantDestroyed;
            ps.covenantMutedTurns = seat.covenantMutedTurns;
            ps.covenantPlayedRound = seat.covenantPlayedRound;
        }

        public DuoSeatState GetActiveSeatForPlayer(PlayerState ps)
        {
            var gm = GameManager.Instance;
            if (gm == null || ps == null) return seats[0];
            if (ps == gm.humanPlayer) return seats[activeTeamASeat];
            if (ps == gm.aiPlayer) return seats[activeTeamBSeat];
            return seats[0];
        }

        // =========================================================================
        // 3+3 SLOT OWNERSHIP & LEND SLOT RULES
        // =========================================================================

        public bool CanCurrentSeatSummonInSlot(PlayerState ps, int slotIndex, out string reason)
        {
            reason = string.Empty;
            var seat = GetActiveSeatForPlayer(ps);
            if (seat == null) return true;

            if (seat.OwnsSlot(slotIndex)) return true;

            // Partner (Seat 1) can summon into Human's lent slot if explicitly lent this turn
            if (seat.seatIndex == 1 && lentSlotForPartner == slotIndex)
                return true;

            if (seat.seatIndex == 0)
                reason = $"Slots 4-6 belong to your AI Partner! Summon in Slots 1-3.";
            else
                reason = $"Slot {slotIndex + 1} belongs to teammate.";
            return false;
        }

        public bool CanCurrentSeatActivateSlot(PlayerState ps, int slotIndex)
        {
            var seat = GetActiveSeatForPlayer(ps);
            if (seat == null) return true;
            if (seat.OwnsSlot(slotIndex)) return true;
            if (seat.seatIndex == 1 && lentSlotForPartner == slotIndex) return true;
            return false;
        }

        public bool ToggleLendSlot(out string message)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isDuoMode || !gm.isPlayerTurn || isPartnerTurnExecuting)
            {
                message = "Can only lend a slot during your Action Phase.";
                return false;
            }

            if (lentSlotForPartner >= 0)
            {
                int prev = lentSlotForPartner;
                lentSlotForPartner = -1;
                message = $"🔒 Reclaimed Slot {prev + 1} from AI Partner.";
                BattleUIManager.Instance?.LogCombatMessage(message);
                return true;
            }

            // Pick the first empty slot in 0..2 (prefer Slot 3 / index 2 adjacent to Partner!)
            int[] prefOrder = { 2, 1, 0 };
            foreach (int sl in prefOrder)
            {
                if (gm.humanPlayer.slots != null && sl < gm.humanPlayer.slots.Length &&
                    gm.humanPlayer.slots[sl] != null && !gm.humanPlayer.slots[sl].IsOccupied &&
                    !gm.humanPlayer.IsSlotLocked(sl))
                {
                    lentSlotForPartner = sl;
                    message = $"🔓 Lent empty Slot {sl + 1} to your AI Partner for this turn!";
                    BattleUIManager.Instance?.LogCombatMessage(message);
                    return true;
                }
            }

            message = "⚠️ No empty slot in Slots 1-3 available to lend.";
            BattleUIManager.Instance?.LogCombatMessage(message);
            return false;
        }

        // =========================================================================
        // ENVIRONMENT LOCK (2v2 EXCLUSIVE — 2 TEAM TURNS)
        // =========================================================================

        public void OnEnvironmentChangedInDuo()
        {
            environmentLockTurnsRemaining = EnvironmentLockTurns;
            BattleUIManager.Instance?.LogCombatMessage($"🌪️ [2v2 Environment Lock] Arena weather locked for {EnvironmentLockTurns} team turns!");
        }

        public void OnTeamTurnStart(bool isTeamATurn, int currentTurn)
        {
            if (environmentLockTurnsRemaining > 0)
            {
                environmentLockTurnsRemaining--;
            }

            veilPortalUsedThisTurn = false;
            if (isTeamATurn)
            {
                lentSlotForPartner = -1;
                // Prepare Partner (Seat 1) resources for this Team A turn
                AdvanceSeatStartTurn(seats[1], currentTurn, skipDraw: (currentTurn == 1), isSecondTeamTurn2Bonus: false);
            }
            else
            {
                // Prepare Enemy 2 (Seat 3) resources for this Team B turn
                AdvanceSeatStartTurn(seats[3], currentTurn, skipDraw: (currentTurn == 2), isSecondTeamTurn2Bonus: (currentTurn == 2));
            }
        }

        private void AdvanceSeatStartTurn(DuoSeatState seat, int currentTurn, bool skipDraw, bool isSecondTeamTurn2Bonus)
        {
            if (seat == null) return;
            seat.hasSacrificedThisTurn = false;
            seat.hasAetherDrawnThisTurn = false;
            seat.spellsPlayedThisTurn = 0;
            seat.cardsPlayedThisTurn = 0;
            seat.monstersSummonedThisTurn = 0;
            seat.manaSpentThisTurn = 0;
            seat.cardsDrawnThisTurn = 0;
            seat.tempSpellPowerBonus = 0;
            seat.firstSpellDisc1t = 0;
            seat.evoFirstMageDisc = 0;
            if (seat.spellTaxTurns > 0) seat.spellTaxTurns--;
            if (seat.monsterTaxTurns > 0) seat.monsterTaxTurns--;
            if (seat.skillTaxTurns > 0) seat.skillTaxTurns--;
            if (seat.noSacTurns > 0) seat.noSacTurns--;
            if (seat.denyDrawSacTurns > 0) seat.denyDrawSacTurns--;
            if (seat.noDrawTurns > 0) seat.noDrawTurns--;
            seat.lockedManaThisTurn = seat.lockedManaNext;
            seat.lockedManaNext = 0;

            int baseMana = 1 + seat.power - seat.lockedManaThisTurn;
            seat.currentMana = Mathf.Max(0, baseMana) + seat.bonusTempManaPending;
            seat.bonusTempManaPending = 0;

            if (isSecondTeamTurn2Bonus)
                seat.currentMana += 1;

            if (!skipDraw)
            {
                if (seat.deck.Count == 0 && seat.baseDeck.Count > 0)
                {
                    seat.deck = new List<CardData>(seat.baseDeck);
                    ShuffleList(seat.deck);
                    seat.deckCycleCount++;
                }
                if (seat.deck.Count > 0 && seat.hand.Count < PlayerState.DefaultMaxHandSize)
                {
                    var drawn = seat.deck[0];
                    seat.deck.RemoveAt(0);
                    if (drawn != null)
                    {
                        seat.hand.Add(drawn);
                        seat.handDrawnTurn[drawn] = currentTurn;
                    }
                }
            }
        }

        // =========================================================================
        // VEIL PORTAL (1x PER TEAM TURN, 2 MANA — PASS CARD OR +1 MANA TO PARTNER)
        // =========================================================================

        public bool TryVeilPortalPassCard(CardData card, out string reason)
        {
            reason = string.Empty;
            var gm = GameManager.Instance;
            if (gm == null || !gm.isDuoMode || !gm.isPlayerTurn || isPartnerTurnExecuting)
            {
                reason = "Veil Portal is only available during your Action Phase.";
                return false;
            }
            if (veilPortalUsedThisTurn)
            {
                reason = "Veil Portal was already used this turn (1x per team turn).";
                return false;
            }
            if (card == null || !gm.humanPlayer.hand.Contains(card))
            {
                reason = "Select a card from your hand to pass through Veil Portal.";
                return false;
            }
            if (gm.humanPlayer.currentMana < VeilPortalManaCost)
            {
                reason = $"Need {VeilPortalManaCost} Mana to open Veil Portal (Available: {gm.humanPlayer.currentMana}).";
                return false;
            }
            if (PartnerSeat.hand.Count >= PlayerState.DefaultMaxHandSize)
            {
                reason = "AI Partner's hand is full (7/7)!";
                return false;
            }

            gm.humanPlayer.currentMana -= VeilPortalManaCost;
            gm.humanPlayer.hand.Remove(card);
            PartnerSeat.hand.Add(card);
            veilPortalUsedThisTurn = true;

            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
            string msg = $"🌀 [Veil Portal] Sent [{card.name}] to AI Partner (-{VeilPortalManaCost} Mana | Partner Hand: {PartnerSeat.hand.Count}/7)!";
            BattleUIManager.Instance?.LogCombatMessage(msg, card);
            BattleUIManager.Instance?.ShowBanner("🌀 VEIL PORTAL: CARD SENT TO PARTNER", new Color(0.36f, 0.78f, 1.0f), 1.35f);
            BattleUIManager.Instance?.UpdateUI();
            return true;
        }

        public bool TryVeilPortalGrantMana(out string reason)
        {
            reason = string.Empty;
            var gm = GameManager.Instance;
            if (gm == null || !gm.isDuoMode || !gm.isPlayerTurn || isPartnerTurnExecuting)
            {
                reason = "Veil Portal is only available during your Action Phase.";
                return false;
            }
            if (veilPortalUsedThisTurn)
            {
                reason = "Veil Portal was already used this turn (1x per team turn).";
                return false;
            }
            if (gm.humanPlayer.currentMana < VeilPortalManaCost)
            {
                reason = $"Need {VeilPortalManaCost} Mana to channel Aether Conduit (Available: {gm.humanPlayer.currentMana}).";
                return false;
            }

            gm.humanPlayer.currentMana -= VeilPortalManaCost;
            PartnerSeat.currentMana += 1;
            veilPortalUsedThisTurn = true;

            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
            string msg = $"🌀 [Veil Portal — Aether Conduit] Granted +1 Mana to AI Partner (Partner Mana: {PartnerSeat.currentMana})!";
            BattleUIManager.Instance?.LogCombatMessage(msg);
            BattleUIManager.Instance?.ShowBanner("🌀 VEIL PORTAL: +1 MANA TO PARTNER", new Color(0.95f, 0.84f, 0.45f), 1.35f);
            BattleUIManager.Instance?.UpdateUI();
            return true;
        }

        // =========================================================================
        // TACTICAL MARBLE PINGS (5 NON-TOXIC SIGNALS)
        // =========================================================================

        public void SendPartnerPing(DuoPingType ping)
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isDuoMode) return;
            lastPartnerPing = ping;
            lastPingTurn = gm.currentTurn;

            string text;
            Color col;
            switch (ping)
            {
                case DuoPingType.FocusTarget:
                    text = "🎯 PING: Focus fire on enemy threats!";
                    col = new Color(0.95f, 0.30f, 0.35f);
                    break;
                case DuoPingType.GuardHere:
                    text = "🛡️ PING: Hold the line & protect Team HP!";
                    col = new Color(0.22f, 0.86f, 0.56f);
                    break;
                case DuoPingType.NeedAssist:
                    text = "🔮 PING: Need support / combo setup!";
                    col = new Color(0.32f, 0.72f, 1.0f);
                    break;
                case DuoPingType.HoldTrap:
                    text = "⏳ PING: Holding A/B trap — play around it!";
                    col = new Color(0.95f, 0.82f, 0.44f);
                    break;
                default:
                    text = "👏 PING: Great play, Partner!";
                    col = new Color(0.84f, 0.88f, 0.94f);
                    break;
            }

            BattleUIManager.Instance?.LogCombatMessage($"💬 [Duo Ping] {text}");
            BattleUIManager.Instance?.ShowBanner(text, col, 1.25f);
        }

        // =========================================================================
        // DUAL-SEAT TURN EXECUTION COROUTINES
        // =========================================================================

        /// <summary>
        /// Immediately launches the AI Partner's turn concurrently at the START of Team A's turn
        /// so the partner plays live alongside the human without waiting for End Turn AND without
        /// ever swapping the human's bottom hand bar.
        /// </summary>
        public void StartPartnerConcurrentTurn(GameManager gm)
        {
            if (partnerConcurrentRoutine != null)
            {
                StopCoroutine(partnerConcurrentRoutine);
                partnerConcurrentRoutine = null;
            }
            isPartnerTurnExecuting = false;
            isPartnerAtomicAction = false;
            if (gm == null || !gm.isDuoMode || !gm.isPlayerTurn) return;
            partnerConcurrentRoutine = StartCoroutine(RunPartnerConcurrentTurnCoroutine(gm));
        }

        public void StopAllDuoTurnCoroutines()
        {
            StopPartnerConcurrentTurn();
            if (enemyDuoRoutine != null)
            {
                StopCoroutine(enemyDuoRoutine);
                enemyDuoRoutine = null;
            }
            isEnemyDuoTurnExecuting = false;
        }

        public void StartEnemyDuoTurn(GameManager gm, Action onTurnFinished)
        {
            if (enemyDuoRoutine != null)
            {
                StopCoroutine(enemyDuoRoutine);
                enemyDuoRoutine = null;
            }
            isEnemyDuoTurnExecuting = false;
            if (gm == null || !gm.isDuoMode)
            {
                onTurnFinished?.Invoke();
                return;
            }
            enemyDuoRoutine = StartCoroutine(ExecuteEnemyDuoTurnCoroutine(gm, onTurnFinished));
        }

        public void StopPartnerConcurrentTurn()
        {
            if (partnerConcurrentRoutine != null)
            {
                StopCoroutine(partnerConcurrentRoutine);
                partnerConcurrentRoutine = null;
            }
            isPartnerTurnExecuting = false;
            isPartnerAtomicAction = false;
        }

        private IEnumerator RunPartnerConcurrentTurnCoroutine(GameManager gm)
        {
            isPartnerTurnExecuting = true;
            yield return new WaitForSeconds(1.15f);

            int maxSteps = 16;
            int maxFailedRetries = 4;
            int successfulSteps = 0;
            int failedRetries = 0;
            var rejectedThisTurn = new HashSet<int>();

            while (successfulSteps < maxSteps)
            {
                if (gm == null || !gm.isDuoMode || !gm.isPlayerTurn ||
                    gm.currentPhase != GamePhase.ActionPhase ||
                    gm.humanPlayer == null || gm.aiPlayer == null ||
                    !gm.humanPlayer.IsAlive || !gm.aiPlayer.IsAlive)
                {
                    break;
                }

                // Never execute a partner action while the human is mid-drag
                while (BattleUIManager.Instance != null && BattleUIManager.Instance.IsDraggingHandCard)
                {
                    yield return null;
                    if (!gm.isPlayerTurn || gm.currentPhase != GamePhase.ActionPhase) break;
                }
                if (!gm.isPlayerTurn || gm.currentPhase != GamePhase.ActionPhase) break;

                // Single-frame atomic swap -> execute 1 partner action -> immediate restore to human seat!
                bool executed = false;
                bool stopTurn = false;
                int summonedSlot = -1;
                float stepDelay = 1.25f;

                isPartnerAtomicAction = true;
                CaptureSeatFromPlayerState(seats[0], gm.humanPlayer);
                activeTeamASeat = 1;
                RestoreSeatToPlayerState(seats[1], gm.humanPlayer);

                try
                {
                    if (gm.aiOpponent != null)
                    {
                        executed = gm.aiOpponent.ExecuteOneDuoSeatActionImmediate(
                            acting: gm.humanPlayer,
                            opp: gm.aiPlayer,
                            seatLabel: "AI PARTNER (A2)",
                            currentTurn: gm.currentTurn,
                            rejectedThisTurn: rejectedThisTurn,
                            successfulSteps: successfulSteps,
                            out summonedSlot,
                            out stopTurn,
                            out stepDelay
                        );
                    }
                    else
                    {
                        stopTurn = true;
                    }
                }
                finally
                {
                    CaptureSeatFromPlayerState(seats[1], gm.humanPlayer);
                    activeTeamASeat = 0;
                    RestoreSeatToPlayerState(seats[0], gm.humanPlayer);
                    isPartnerAtomicAction = false;
                }

                if (stopTurn) break;

                if (executed)
                {
                    successfulSteps++;
                    var ui = BattleUIManager.Instance;
                    if (ui != null)
                    {
                        ui.UpdateUI();
                        if (summonedSlot >= 0 && ui.playerSlotViews != null &&
                            summonedSlot < ui.playerSlotViews.Length && ui.playerSlotViews[summonedSlot] != null)
                        {
                            ui.StartCoroutine(BattleAnimations.AnimateCardSettle(ui.playerSlotViews[summonedSlot].transform, 0.16f));
                        }
                    }
                    DuoModeHUD.Instance?.RefreshNow();

                    if (!gm.humanPlayer.IsAlive || !gm.aiPlayer.IsAlive)
                    {
                        gm.CheckGameOver();
                        break;
                    }
                    yield return new WaitForSeconds(Mathf.Max(1.0f, stepDelay));
                }
                else
                {
                    failedRetries++;
                    if (failedRetries >= maxFailedRetries) break;
                    yield return null;
                }
            }

            isPartnerTurnExecuting = false;
            partnerConcurrentRoutine = null;
            DuoModeHUD.Instance?.RefreshNow();
        }

        /// <summary>
        /// Called when Human clicks End Turn in 2v2:
        /// Since AI Partner already plays concurrently at the start of the turn, this simply waits
        /// briefly if Partner still has an action finishing, then starts Unified Team A Auto-Combat (0 -> 5).
        /// </summary>
        public IEnumerator WaitForPartnerThenCombat(GameManager gm, Action onTeamAActionsFinished)
        {
            while (isPartnerTurnExecuting && gm != null && gm.isPlayerTurn && gm.currentPhase == GamePhase.ActionPhase)
            {
                yield return null;
            }
            onTeamAActionsFinished?.Invoke();
        }

        /// <summary>
        /// Runs Team B's Dual Action Phase:
        /// 1. Enemy 1 (Seat 2) plays Slots 0..2.
        /// 2. Enemy 2 (Seat 3) plays Slots 3..5.
        /// 3. Unified Team B Auto-Combat (0 -> 5) -> EndTurn.
        /// </summary>
        public IEnumerator ExecuteEnemyDuoTurnCoroutine(GameManager gm, Action onTurnFinished)
        {
            if (gm == null || gm.aiPlayer == null || gm.humanPlayer == null)
            {
                onTurnFinished?.Invoke();
                yield break;
            }

            int expectedTurn = gm.currentTurn;
            isEnemyDuoTurnExecuting = true;

            // Seat 2: Enemy 1 (Slots 0..2)
            activeTeamBSeat = 2;
            BattleUIManager.Instance?.ShowBanner("⚔️ ENEMY DUO — FOE 1 (SLOTS 1–3)", new Color(0.95f, 0.42f, 0.34f), 1.10f);
            if (gm.aiOpponent != null && gm.aiPlayer.IsAlive && gm.humanPlayer.IsAlive && gm.currentPhase != GamePhase.GameOver && !gm.isPlayerTurn && gm.currentTurn == expectedTurn)
            {
                yield return gm.aiOpponent.PlayDuoSeatActionsOnlyCoroutine(
                    acting: gm.aiPlayer,
                    opp: gm.humanPlayer,
                    seatLabel: "FOE AI-1 (B1)",
                    isAllySide: false,
                    currentTurn: gm.currentTurn
                );
            }
            CaptureSeatFromPlayerState(seats[2], gm.aiPlayer);
            if (gm.isPlayerTurn || gm.currentTurn != expectedTurn || gm.currentPhase == GamePhase.GameOver)
            {
                isEnemyDuoTurnExecuting = false;
                yield break;
            }

            // Seat 3: Enemy 2 (Slots 3..5)
            if (gm.aiPlayer.IsAlive && gm.humanPlayer.IsAlive && gm.currentPhase != GamePhase.GameOver)
            {
                yield return new WaitForSeconds(0.75f);
                if (gm.isPlayerTurn || gm.currentTurn != expectedTurn || gm.currentPhase == GamePhase.GameOver)
                {
                    isEnemyDuoTurnExecuting = false;
                    yield break;
                }
                activeTeamBSeat = 3;
                RestoreSeatToPlayerState(seats[3], gm.aiPlayer);
                BattleUIManager.Instance?.ShowBanner("⚔️ ENEMY DUO — FOE 2 (SLOTS 4–6)", new Color(0.98f, 0.32f, 0.42f), 1.15f);
                BattleUIManager.Instance?.UpdateUI();

                if (gm.aiOpponent != null)
                {
                    yield return gm.aiOpponent.PlayDuoSeatActionsOnlyCoroutine(
                        acting: gm.aiPlayer,
                        opp: gm.humanPlayer,
                        seatLabel: "FOE AI-2 (B2)",
                        isAllySide: false,
                        currentTurn: gm.currentTurn
                    );
                }
                CaptureSeatFromPlayerState(seats[3], gm.aiPlayer);
                activeTeamBSeat = 2;
                RestoreSeatToPlayerState(seats[2], gm.aiPlayer);
            }

            isEnemyDuoTurnExecuting = false;
            if (gm.isPlayerTurn || gm.currentTurn != expectedTurn || gm.currentPhase == GamePhase.GameOver)
            {
                yield break;
            }
            BattleUIManager.Instance?.UpdateUI();
            yield return new WaitForSeconds(0.85f);

            // Unified Team B Combat Phase (0 -> 5)
            if (!gm.isPlayerTurn && gm.currentTurn == expectedTurn && gm.aiPlayer.IsAlive && gm.humanPlayer.IsAlive && gm.currentPhase != GamePhase.GameOver &&
                CombatSystem.Instance != null && CombatSystem.Instance.HasAnyLegalAttacker(gm.aiPlayer, gm.humanPlayer, gm.activeEnvironment))
            {
                yield return CombatSystem.Instance.ExecuteCombatPhaseAnimated(gm.aiPlayer, gm.humanPlayer, gm.activeEnvironment, onTurnFinished);
            }
            else if (!gm.isPlayerTurn && gm.currentTurn == expectedTurn && gm.currentPhase != GamePhase.GameOver)
            {
                onTurnFinished?.Invoke();
            }
        }
    }
}
