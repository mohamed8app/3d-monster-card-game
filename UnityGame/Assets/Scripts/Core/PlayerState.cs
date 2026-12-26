using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public class PlayerState : MonoBehaviour
    {
        [Header("Leader Stats")]
        public string playerName = "Commander";
        public int currentHp = 400;
        public int maxHp = 400;
        public int shield = 0;

        [Header("Resources (Permanent Aether -> Generates Turn Mana)")]
        public const int AetherDrawCost = 2;
        public int power = 0;
        public int Aether { get => power; set => power = value; }
        public int currentMana = 0;
        public int lockedManaNext = 0;
        public int lockedManaThisTurn = 0;
        public bool hasSacrificedThisTurn = false;
        public bool hasAetherDrawnThisTurn = false;
        public int fatigueCount = 0;
        public int monstersSummonedTotal = 0;

        [Header("Tactical Status Effects")]
        [NonSerialized] public int denyDrawSacTurns = 0;
        [NonSerialized] public int noDrawTurns = 0;
        [NonSerialized] public int teamImmuneTurns = 0;
        [NonSerialized] public int freeSkillBonus = 0;
        [NonSerialized] public bool freeSkillManaZero = false;
        [NonSerialized] public int turnSkillCostDiscount = 0;
        [NonSerialized] public int tempSpellPowerBonus = 0;
        [NonSerialized] public int nextSpellRepeats = 0;
        [NonSerialized] public int nextSpellBonusPower = 0;
        [NonSerialized] public bool usedSkillThisTurn = false;
        [NonSerialized] public readonly Dictionary<int, int> discountedCardIds = new Dictionary<int, int>();
        [NonSerialized] public readonly Dictionary<CardData, int> exactCardManaDiscounts = new Dictionary<CardData, int>();
        [NonSerialized] public readonly Dictionary<CardData, int> exactCardManaTaxes = new Dictionary<CardData, int>();
        [NonSerialized] public readonly HashSet<CardData> exactCardManaCap1 = new HashSet<CardData>();
        [NonSerialized] public int[] laneLockedTurns = new int[6];
        // V4.3 Single-Effect Spell PlayerState
        [NonSerialized] public int[] slotTraps = new int[6];
        [NonSerialized] public int skillTaxTurns = 0;
        [NonSerialized] public int skillTaxAmt = 0;
        [NonSerialized] public int spellTaxTurns = 0;
        [NonSerialized] public int spellTaxAmt = 0;
        [NonSerialized] public int monsterTaxTurns = 0;
        [NonSerialized] public int monsterTaxAmt = 0;
        [NonSerialized] public int manaBurnTurns = 0;
        [NonSerialized] public int manaBurnDmg = 0;
        [NonSerialized] public bool mon658SoulDone = false;
        [NonSerialized] public bool mon739GraveDone = false;
        [NonSerialized] public int deathManaTurnRem = 0;
        [NonSerialized] public int nextSkillDisc1t = 0;
        [NonSerialized] public int skillManaRefundRem = 0;
        [NonSerialized] public int lastSpellPlayedId = 0;
        [NonSerialized] public HashSet<int> recalledDiscountedIds = new HashSet<int>();
        [NonSerialized] public int noSacTurns = 0;
        [NonSerialized] public int ignoreOppRefEvRound = -1;
        [NonSerialized] public int overplayPunishDmg = 0;
        [NonSerialized] public bool hsOppAttackedUnitTurn = false;
        [NonSerialized] public bool hsOppAttackedFaceTurn = false;
        [NonSerialized] public bool hsOppUsedSkillTurn = false;
        [NonSerialized] public bool hsOppPlayed4PlusMsTurn = false;
        [NonSerialized] public bool hsOppHeavyAtk10Turn = false;
        [NonSerialized] public bool hsOppAnyAttackTurn = false;
        [NonSerialized] public bool hsOppHealedTurn = false;
        [NonSerialized] public bool hsOppEnemyDiedTurn = false;
        [NonSerialized] public int hsOppAttacksTurn = 0;
        [NonSerialized] public int hsOppFirstInit = 0;
        [NonSerialized] public bool hsAllyDmgTakenOppTurn = false;
        [NonSerialized] public bool hsOppAttackedUnprotectedTurn = false;
        [NonSerialized] public bool hsOppAttackedTopAtkTurn = false;
        [NonSerialized] public bool hsOppFocusFiredTurn = false;
        [NonSerialized] public bool hsOppBroke50PctTurn = false;
        [NonSerialized] public int hsTotalOppDmgTurn = 0;
        [NonSerialized] public bool hsOppPlayedCardTurn = false;
        [NonSerialized] public bool hsOppExtraDrawTurn = false;
        [NonSerialized] public bool hsOppHeavyTierAtkTurn = false;
        [NonSerialized] public bool hsAnyDeathOppTurn = false;
        [NonSerialized] public bool hsOpp3PlusSsTurn = false;
        [NonSerialized] public bool hsOppAoeDmgTurn = false;
        [NonSerialized] public MonsterInstance hsWeakestAllyStartRef = null;
        [NonSerialized] public bool hsWeakestAllyDiedTurn = false;
        [NonSerialized] public HashSet<MonsterInstance> hsAttackedAlliesSet = new HashSet<MonsterInstance>();
        [NonSerialized] public int hsAllyDeathsOppTurn = 0;
        [NonSerialized] public bool hsOppSummonedTurn = false;
        [NonSerialized] public int hsOppCardsPlayedTurn = 0;
        [NonSerialized] public int hsOppGraveStartLen = 0;
        [NonSerialized] public bool hsOppSacOrDiscardTurn = false;
        [NonSerialized] public bool hsOppAttackedSkillAllyTurn = false;
        [NonSerialized] public bool hsOppSkillAttackerTurn = false;
        [NonSerialized] public bool hsOppSummonedSkillTurn = false;
        [NonSerialized] public bool hsOppCcAllyTurn = false;
        [NonSerialized] public int hsOppSkillsTurn = 0;
        [NonSerialized] public int hsNextSkillBonus = 0;
        [NonSerialized] public int hsNextSkillDisc = 0;
        [NonSerialized] public bool hsNextSkillCap1 = false;
        [NonSerialized] public bool hsOppDmgSpellTurn = false;
        [NonSerialized] public bool hsOppNonDmgSpellTurn = false;
        [NonSerialized] public bool hsOppSingleAllySpellTurn = false;
        [NonSerialized] public bool hsOppPreAtkSpellTurn = false;
        [NonSerialized] public bool hsOppAoeOrFaceSpellTurn = false;
        [NonSerialized] public bool hsOppHeavySpellTurn = false;
        [NonSerialized] public int hsNextSpellPower = 0;
        [NonSerialized] public bool hsNextEchoSpell = false;
        [NonSerialized] public int firstSpellDisc1t = 0;

        // V5.2 Evolving Monsters Refactor PlayerState fields
        [NonSerialized] public int evoSkillsExecutedTurn = 0;
        [NonSerialized] public int evoNextTurnMana = 0;
        [NonSerialized] public bool evoEchoTribePrimed = false;
        [NonSerialized] public int evoNextSkillDisc = 0;
        [NonSerialized] public int evoFirstMageDisc = 0;
        [NonSerialized] public readonly Dictionary<string, int> evoTribeSummonsTurn = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        [NonSerialized] public readonly Dictionary<string, int> evoNextTribeSkillDisc = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        [NonSerialized] public readonly List<EvoMechanicsEngine.PhasedOutEntry> evoPhasedOut = new List<EvoMechanicsEngine.PhasedOutEntry>();
        [NonSerialized] public int barManualSkillsTurn = 0;
        [NonSerialized] public int monManualSkillsTurn = 0;
        [NonSerialized] public bool mon774DiscUsed = false;
        [NonSerialized] public int monRelocatesTurn = 0;
        [NonSerialized] public int trLastTurnManualSkills = 0;
        [NonSerialized] public int trBeastSkillsTurn = 0;
        [NonSerialized] public int trWarSummonsTurn = 0;
        [NonSerialized] public readonly HashSet<MonsterInstance> trWarAttackersTurn = new HashSet<MonsterInstance>();
        [NonSerialized] public int trWarSkillsTurn = 0;
        [NonSerialized] public int trUnBoardDeathTurn = -1;
        [NonSerialized] public readonly HashSet<int> trUnRebirthUsedIds = new HashSet<int>();
        [NonSerialized] public readonly Dictionary<int, HashSet<string>> trUnOnceMatchIds = new Dictionary<int, HashSet<string>>();
        [NonSerialized] public int trMaLastTurnSpells = 0;
        [NonSerialized] public int trDeBloodPactTurn = -99;
        [NonSerialized] public MonsterInstance trDeFirstDemonSkillCaster = null;
        [NonSerialized] public int trDeFirstDemonSkillTurn = -99;
        [NonSerialized] public int trCeAttackedTurn = -99;
        [NonSerialized] public MonsterInstance trCeFirstAttacker = null;
        [NonSerialized] public int trHySkillsTurn = 0;
        [NonSerialized] public int trHy778UsedTurn = -99;
        [NonSerialized] public int trHy833P1Turn = -99;
        [NonSerialized] public int trHy833P2Turn = -99;
        [NonSerialized] public int trAb1152P1Turn = -99;
        [NonSerialized] public int trAb1152P2Turn = -99;
        [NonSerialized] public int trAb819P2Turn = -99;
        [NonSerialized] public int trAb557P1Turn = -99;
        [NonSerialized] public readonly Dictionary<CardData, (int taxAmt, int expireTurn)> evoTaxedHandCards = new Dictionary<CardData, (int taxAmt, int expireTurn)>();

        public bool IsSlotLocked(int idx)
            => laneLockedTurns != null && idx >= 0 && idx < laneLockedTurns.Length && laneLockedTurns[idx] > 0;

        public int GetOccupiedSlotCount()
        {
            int cnt = 0;
            if (slots != null)
            {
                for (int i = 0; i < slots.Length; i++)
                    if (slots[i] != null && slots[i].IsOccupied && slots[i].currentMonster != null && slots[i].currentMonster.IsAlive)
                        cnt++;
            }
            return cnt;
        }
        [NonSerialized] public readonly Dictionary<CardData, int> handDrawnTurn = new Dictionary<CardData, int>();

        public bool WasCardDrawnThisTurn(CardData card, int currentTurn)
            => card != null && handDrawnTurn.TryGetValue(card, out int t) && t == currentTurn;

        public const int DefaultMaxHandSize = 7;
        public const int MaxCopiesPerCard = 2;

        [Header("Card Collections")]
        public int maxHandSize = DefaultMaxHandSize;
        [NonSerialized] public List<CardData> baseDeck = new List<CardData>();
        [NonSerialized] public List<CardData> deck = new List<CardData>();
        [NonSerialized] public List<CardData> hand = new List<CardData>();
        [NonSerialized] public List<CardData> graveyard = new List<CardData>();
        [NonSerialized] public int deckCycleCount = 1;

        // Side Leader & Right-Wing Covenant Altar Slots (runtime-only)
        [NonSerialized] public CardData activeLeader = null;
        [NonSerialized] public CardData activeCovenant = null;
        [NonSerialized] public bool leaderExorcised = false;
        [NonSerialized] public int leaderBetrayedTurns = 0;
        [NonSerialized] public int leaderMutedTurns = 0;
        [NonSerialized] public bool covenantDestroyed = false;
        [NonSerialized] public int covenantMutedTurns = 0;
        [NonSerialized] public int covPermHpLost = 0;
        [NonSerialized] public int covManaBankNext = 0;
        [NonSerialized] public int covDeathManaNext = 0;
        // V4.3 Reform #7: Per-turn Tribal Leader engine trackers
        [NonSerialized] public int leaderTribeSummonsTurn = 0;
        [NonSerialized] public bool leaderSpellDiscUsedTurn = false;
        [NonSerialized] public int leaderKillTrigTurn = -1;
        [NonSerialized] public int leaderDeathDrawTurn = -1;
        [NonSerialized] public int leaderCleanseTurn = -1;
        [NonSerialized] public int leaderManaBankNext = 0;
        [NonSerialized] public int leaderFaceHitTurn = -1;
        [NonSerialized] public int leaderOppDeathDiscRound = -1;
        [NonSerialized] public int leaderSfCleaveTurn = -1;
        [NonSerialized] public int leaderSurvivePingTurn = -1;
        [NonSerialized] public int leaderDotHealTurn = -1;
        [NonSerialized] public int leaderSurviveContagionTurn = -1;
        [NonSerialized] public int leaderFaceStealTurn = -99;
        [NonSerialized] public int leaderCopiedPlayTurn = -1;
        [NonSerialized] public int leaderSfCopyDeckTurn = -1;
        [NonSerialized] public int leaderHandStealTurn = -99;
        [NonSerialized] public int leaderOppXDrawCopyTurn = -1;
        [NonSerialized] public int leaderOppSpellMirrorTurn = -1;
        [NonSerialized] public int leaderSfMirrorTokTurn = -1;
        [NonSerialized] public int leaderGraveCopyTurn = -99;
        [NonSerialized] public int leaderAdaptAtkTurn = -1;
        [NonSerialized] public int leaderSfHasteTurn = -1;
        [NonSerialized] public int leaderSpellSpawnTurn = -99;
        [NonSerialized] public int leaderSfDeathDrawTurn = -1;
        [NonSerialized] public int leaderSfKillSpawnTurn = -1;
        [NonSerialized] public int leaderSwarm4PingTurn = -1;
        [NonSerialized] public int leaderSplit50Turn = -1;
        [NonSerialized] public int leaderSfAllyDeathBuffTurn = -1;
        [NonSerialized] public int leaderDeathSpellRetTurn = -1;
        [NonSerialized] public int leaderSf3SpellRefundTurn = -1;
        [NonSerialized] public int leaderOppDeathRevTurn = -1;
        [NonSerialized] public int leaderSfKillG3DrawTurn = -1;
        [NonSerialized] public int leaderSfDeathHandTurn = -1;
        [NonSerialized] public int leaderBestGraveTurn = -99;
        [NonSerialized] public int leaderSfGraveRecDrawTurn = -1;
        [NonSerialized] public int leaderEntombTurn = -1;
        [NonSerialized] public int leaderDeathDiscHandTurn = -1;
        [NonSerialized] public int leaderEclipseDeathTurn = -99;
        [NonSerialized] public int leaderTribeSkillsTurn = 0;
        [NonSerialized] public int leaderAllSkillsTurn = 0;
        [NonSerialized] public int leaderSfSkillDefHealTurn = -1;
        [NonSerialized] public int leaderSkillDrawTurn = -1;
        [NonSerialized] public int leaderSfRecastTurn = -1;
        [NonSerialized] public int leaderSfSkillWeakenTurn = -1;
        [NonSerialized] public int leaderSfNextSummonDisc = 0;
        [NonSerialized] public int leaderSfNextSummonDiscTurn = -1;
        [NonSerialized] public int leaderPostSkillAtkTurn = -1;
        [NonSerialized] public int leaderSfSkillSelfBuffTurn = -1;
        [NonSerialized] public int leaderSkillManaRefTurn = -1;
        [NonSerialized] public int leader2ndSkillBuffTurn = -1;
        [NonSerialized] public int leaderSfSpellImmTurn = -1;
        [NonSerialized] public int leaderSfSpellPingDebTurn = -1;
        [NonSerialized] public int leaderSfSumDrawSpellTurn = -1;
        [NonSerialized] public int leader2ndSpellAoeTurn = -1;
        [NonSerialized] public int leaderSfSpellStrongTurn = -1;
        [NonSerialized] public int leaderSpellAllTribeTurn = -1;
        [NonSerialized] public int leaderSf2ndSpellDrawTurn = -1;
        [NonSerialized] public int leaderHeavySpellRefTurn = -1;
        [NonSerialized] public int leaderSfPostSpellAtkTurn = -1;
        [NonSerialized] public int covenantPlayedRound = 0;
        [NonSerialized] public int covKillCopyTurn = -1;
        [NonSerialized] public int covEchoCardId = 0;
        [NonSerialized] public int covEchoTurn = -1;
        [NonSerialized] public int covOppSumCopyTurn = -1;
        [NonSerialized] public int covTwinTurn = -1;
        [NonSerialized] public int covMirror2tTurn = -99;
        [NonSerialized] public int covHasteTurn = -1;
        [NonSerialized] public int covT12SpawnTurn = -1;
        [NonSerialized] public int covT13CloneTurn = -1;
        [NonSerialized] public int covAllyDeathsAcc = 0;
        [NonSerialized] public int covDeathReturnTurn = -1;
        [NonSerialized] public int covFirstDeathReviveTurn = -1;
        [NonSerialized] public int covEnemyDeathReviveTurn = -1;
        [NonSerialized] public int leaderSpellSkillImmuneTurns = 0;
        [NonSerialized] public int leaderFaceRecoilTurns = 0;
        [NonSerialized] public int attacksMadeTurn = 0;
        [NonSerialized] public int cardsDrawnThisTurn = 0;
        [NonSerialized] public HashSet<CardData> copiedHandCards = new HashSet<CardData>();
        [NonSerialized] public int spellsPlayedThisTurn = 0;
        [NonSerialized] public bool leaderHeavyManaTurn = false;
        [NonSerialized] public int lastCovEnemyManaLockTurn = -1;
        [NonSerialized] public int cardsPlayedThisTurn = 0;
        [NonSerialized] public int monstersSummonedThisTurn = 0;
        [NonSerialized] public int manaSpentThisTurn = 0;
        // V4.2 Hidden Dual-Stance & Mythic Evolution tracking
        [NonSerialized] public bool saviorSacrificeUsedMatch = false;
        [NonSerialized] public bool hsAllyDiedOppTurn = false;
        [NonSerialized] public bool hsSpecialPlayedTurn = false;
        [NonSerialized] public int hsFaceDmgTakenTurn = 0;
        [NonSerialized] public bool copyDiscUsedTurn = false;
        [NonSerialized] public string lastSummonFailReason = "";

        public int GetMaxHandTax()
        {
            int maxTax = 0;
            if (hand != null && exactCardManaTaxes != null && exactCardManaTaxes.Count > 0)
            {
                foreach (var c in hand)
                {
                    if (c != null && exactCardManaTaxes.TryGetValue(c, out int t) && t > maxTax)
                        maxTax = t;
                }
            }
            return maxTax;
        }

        public int GetLockedLaneCount()
        {
            int cnt = 0;
            if (laneLockedTurns != null)
            {
                for (int i = 0; i < laneLockedTurns.Length; i++)
                    if (laneLockedTurns[i] > 0) cnt++;
            }
            return cnt;
        }

        [Header("6 Board Slots")]
        public BoardSlot[] slots = new BoardSlot[6];

        // Non-repeating, escalating pity & fallen-comeback endless draw state
        public readonly HashSet<int> drawnCardIdsThisMatch = new HashSet<int>();
        public readonly HashSet<int> drawnCardIdsThisCycle = new HashSet<int>();
        public readonly Dictionary<int, int> fallenMonsterDeathCount = new Dictionary<int, int>();
        public readonly Dictionary<int, int> fallenMonsterDeathTurn = new Dictionary<int, int>();
        public readonly Dictionary<int, int> revivedFromDeathCount = new Dictionary<int, int>();
        private readonly Dictionary<int, int> cardTurnsWaiting = new Dictionary<int, int>();
        private int consecutiveNonMonsterDraws = 0;
        private int consecutiveMonsterDraws = 0;
        private string lastDrawnElement = "";
        private int lastDrawnCardId = -1;
        public int waveNumber = 1;

        public Func<PlayerState, List<CardData>> onDeckExhaustedRefill;
        public Func<int, float> getCardDrawWeightMultiplier;
        public Action<int> onCardDrawnCallback;
        public Action<PlayerState, CardData> onCardDrawnToHand;
        public Action<PlayerState, CardData, CardData> onOldestCardBurned;

        public bool IsAlive => currentHp > 0;

        public void RecordMonsterDeath(int monsterId, int turnNumber)
        {
            fallenMonsterDeathCount[monsterId] = (fallenMonsterDeathCount.TryGetValue(monsterId, out int c) ? c : 0) + 1;
            fallenMonsterDeathTurn[monsterId] = turnNumber;
        }

        public float GetFallenComebackWeight(int monsterId, int turnNumber)
        {
            if (!fallenMonsterDeathCount.TryGetValue(monsterId, out int deaths) || deaths <= 0)
                return 0f;

            int deathTurn = fallenMonsterDeathTurn.TryGetValue(monsterId, out int dt) ? dt : 0;
            if (turnNumber - deathTurn < 2)
                return 0.03f; // Brief cooldown right after dying

            int revives = revivedFromDeathCount.TryGetValue(monsterId, out int rc) ? rc : 0;
            return Mathf.Max(0.25f, (0.95f + Mathf.Min(deaths, 3) * 0.20f) / (1.0f + revives * 0.85f));
        }

        public void InitializeDeck(List<CardData> initialDeck)
        {
            baseDeck = new List<CardData>();
            deck = new List<CardData>();
            cardTurnsWaiting.Clear();
            drawnCardIdsThisMatch.Clear();
            drawnCardIdsThisCycle.Clear();
            fallenMonsterDeathCount.Clear();
            fallenMonsterDeathTurn.Clear();
            revivedFromDeathCount.Clear();
            consecutiveNonMonsterDraws = 0;
            consecutiveMonsterDraws = 0;
            lastDrawnElement = "";
            lastDrawnCardId = -1;
            waveNumber = 1;
            deckCycleCount = 1;

            var copyCounts = new Dictionary<int, int>();
            if (initialDeck != null)
            {
                foreach (var c in initialDeck)
                {
                    if (c == null) continue;
                    int curCopies = copyCounts.TryGetValue(c.id, out int cnt) ? cnt : 0;
                    // V2 Constitution Rule #3: Max 2 Copies of any card in the 50-card deck
                    if (curCopies < MaxCopiesPerCard)
                    {
                        copyCounts[c.id] = curCopies + 1;
                        baseDeck.Add(c);
                        deck.Add(c);
                        cardTurnsWaiting[c.id] = 0;
                    }
                }
            }

            ShuffleDeckAntiClump();
            hand.Clear();
            graveyard.Clear();
            activeLeader = null;
            activeCovenant = null;
            leaderExorcised = false;
            leaderBetrayedTurns = 0;
            leaderMutedTurns = 0;
            covenantDestroyed = false;
            covenantMutedTurns = 0;
            covPermHpLost = 0;
            lastCovEnemyManaLockTurn = -1;
            cardsPlayedThisTurn = 0;
            monstersSummonedThisTurn = 0;
            spellsPlayedThisTurn = 0;
            if (leaderSpellSkillImmuneTurns > 0) leaderSpellSkillImmuneTurns--;
            if (leaderFaceRecoilTurns > 0) leaderFaceRecoilTurns--;
            leaderManaBankNext = 0;
            leaderFaceHitTurn = -1;
            leaderOppDeathDiscRound = -1;
            leaderSfCleaveTurn = -1;
            leaderSurvivePingTurn = -1;
            leaderDotHealTurn = -1;
            leaderSurviveContagionTurn = -1;
            leaderFaceStealTurn = -99;
            leaderCopiedPlayTurn = -1;
            leaderSfCopyDeckTurn = -1;
            leaderHandStealTurn = -99;
            leaderOppXDrawCopyTurn = -1;
            leaderOppSpellMirrorTurn = -1;
            leaderSfMirrorTokTurn = -1;
            leaderGraveCopyTurn = -99;
            leaderAdaptAtkTurn = -1;
            leaderSfHasteTurn = -1;
            leaderSpellSpawnTurn = -99;
            leaderSfDeathDrawTurn = -1;
            leaderSfKillSpawnTurn = -1;
            leaderSwarm4PingTurn = -1;
            leaderSplit50Turn = -1;
            leaderSfAllyDeathBuffTurn = -1;
            leaderDeathSpellRetTurn = -1;
            leaderSf3SpellRefundTurn = -1;
            leaderOppDeathRevTurn = -1;
            leaderSfKillG3DrawTurn = -1;
            leaderSfDeathHandTurn = -1;
            leaderBestGraveTurn = -99;
            leaderSfGraveRecDrawTurn = -1;
            leaderEntombTurn = -1;
            leaderDeathDiscHandTurn = -1;
            leaderEclipseDeathTurn = -99;
            leaderTribeSkillsTurn = 0;
            leaderAllSkillsTurn = 0;
            leaderSfSkillDefHealTurn = -1;
            leaderSkillDrawTurn = -1;
            leaderSfRecastTurn = -1;
            leaderSfSkillWeakenTurn = -1;
            leaderSfNextSummonDisc = 0;
            leaderSfNextSummonDiscTurn = -1;
            leaderPostSkillAtkTurn = -1;
            leaderSfSkillSelfBuffTurn = -1;
            leaderSkillManaRefTurn = -1;
            leader2ndSkillBuffTurn = -1;
            leaderSfSpellImmTurn = -1;
            leaderSfSpellPingDebTurn = -1;
            leaderSfSumDrawSpellTurn = -1;
            leader2ndSpellAoeTurn = -1;
            leaderSfSpellStrongTurn = -1;
            leaderSpellAllTribeTurn = -1;
            leaderSf2ndSpellDrawTurn = -1;
            leaderHeavySpellRefTurn = -1;
            leaderSfPostSpellAtkTurn = -1;
            covenantPlayedRound = 0;
            covKillCopyTurn = -1;
            covEchoCardId = 0;
            covEchoTurn = -1;
            covOppSumCopyTurn = -1;
            covTwinTurn = -1;
            covMirror2tTurn = -99;
            covHasteTurn = -1;
            covT12SpawnTurn = -1;
            covT13CloneTurn = -1;
            covAllyDeathsAcc = 0;
            covDeathReturnTurn = -1;
            covFirstDeathReviveTurn = -1;
            covEnemyDeathReviveTurn = -1;
            leaderSpellSkillImmuneTurns = 0;
            leaderFaceRecoilTurns = 0;
            ignoreOppRefEvRound = -1;
            attacksMadeTurn = 0;
            cardsDrawnThisTurn = 0;
            copiedHandCards.Clear();
            manaSpentThisTurn = 0;
            maxHandSize = DefaultMaxHandSize;
            maxHp = 400;
            currentHp = maxHp;
            shield = 0;
            power = 0;
            currentMana = 0;
            lockedManaNext = 0;
            lockedManaThisTurn = 0;
            fatigueCount = 0;
            saviorSacrificeUsedMatch = false;
            hsAllyDiedOppTurn = false;
            hsSpecialPlayedTurn = false;
            hsFaceDmgTakenTurn = 0;
            copyDiscUsedTurn = false;
            monstersSummonedTotal = 0;
            hasSacrificedThisTurn = false;
            denyDrawSacTurns = 0;
            noDrawTurns = 0;
            teamImmuneTurns = 0;
            freeSkillBonus = 0;
            freeSkillManaZero = false;
            turnSkillCostDiscount = 0;
            tempSpellPowerBonus = 0;
            nextSpellRepeats = 0;
            nextSpellBonusPower = 0;
            usedSkillThisTurn = false;
            handDrawnTurn.Clear();
            discountedCardIds.Clear();
            exactCardManaDiscounts.Clear();
            exactCardManaTaxes.Clear();
            exactCardManaCap1.Clear();
            laneLockedTurns = new int[6];
        }

        public void AddRefillCardsToDeck(List<CardData> refillCards)
        {
            if (refillCards == null || refillCards.Count == 0) return;

            // Reset per-cycle draw tracking & wait counters when starting a fresh deck cycle
            // so Cycle 2+ shuffles genuinely unpredictably instead of replaying Cycle 1 FIFO order.
            if (deck.Count == 0)
            {
                drawnCardIdsThisCycle.Clear();
                cardTurnsWaiting.Clear();
            }

            var copyCounts = new Dictionary<int, int>();
            foreach (var c in deck)
            {
                if (c != null)
                    copyCounts[c.id] = (copyCounts.TryGetValue(c.id, out int ec) ? ec : 0) + 1;
            }

            foreach (var c in refillCards)
            {
                if (c == null) continue;
                // Omit already-active or consumed 1-time Leader / Covenant on Cycle 2+ refills (Python parity)
                if (c.cardType == CardType.Leader && (activeLeader != null || leaderExorcised)) continue;
                if (c.cardType == CardType.Covenant && (covenantDestroyed || (activeCovenant != null && c.cost <= activeCovenant.cost))) continue;
                int cur = copyCounts.TryGetValue(c.id, out int cc) ? cc : 0;
                if (cur < MaxCopiesPerCard)
                {
                    copyCounts[c.id] = cur + 1;
                    deck.Add(c);
                    if (!cardTurnsWaiting.ContainsKey(c.id))
                    {
                        cardTurnsWaiting[c.id] = 0;
                    }
                }
            }
            ShuffleDeckAntiClump();
        }

        public void ShuffleDeck()
        {
            ShuffleDeckAntiClump();
        }

        public void ShuffleDeckAntiClump()
        {
            for (int i = 0; i < deck.Count; i++)
            {
                int rnd = UnityEngine.Random.Range(i, deck.Count);
                var temp = deck[i];
                deck[i] = deck[rnd];
                deck[rnd] = temp;
            }
            // V2 Anti-Clump Golden Spacing: separate identical 2x copies by at least 4 cards
            for (int i = 0; i < deck.Count - 1; i++)
            {
                if (deck[i] != null && deck[i + 1] != null && deck[i].id == deck[i + 1].id)
                {
                    int swapIdx = (i + 5) % deck.Count;
                    var tmp = deck[i + 1];
                    deck[i + 1] = deck[swapIdx];
                    deck[swapIdx] = tmp;
                }
            }
        }

        public void StartTurn(int turnNumber, bool skipDraw = false)
        {
            // 1. Pure-Sacrifice Aether Economy: NO automatic +1 permanent Aether!
            // Every turn grants +1 baseline Mana on top of permanent Aether (Turn Mana = min(cap, Aether + 1) - locked).
            // Permanent Aether grows ONLY through Sacrifice (+1 Aether & +1 Mana) or Aether cards/skills.
            int manaCap = V2CardMechanicsEngine.GetPlayerManaCap(this);
            if (power > manaCap) power = manaCap;
            int locked = lockedManaNext;
            lockedManaNext = 0;
            lockedManaThisTurn = locked;
            int baseTurnMana = Mathf.Min(manaCap, power + (V2CardMechanicsEngine.HasFreezeMaxManaRamp(this) ? 0 : 1));
            currentMana = Mathf.Max(0, baseTurnMana - locked);
            hasSacrificedThisTurn = false;
            hasAetherDrawnThisTurn = false;
            cardsPlayedThisTurn = 0;
            monstersSummonedThisTurn = 0;
            spellsPlayedThisTurn = 0;
            if (leaderSpellSkillImmuneTurns > 0) leaderSpellSkillImmuneTurns--;
            if (leaderFaceRecoilTurns > 0) leaderFaceRecoilTurns--;
            cardsDrawnThisTurn = 0;
            manaSpentThisTurn = 0;
            if (leaderManaBankNext > 0)
            {
                currentMana += leaderManaBankNext;
                leaderManaBankNext = 0;
            }
            hsSpecialPlayedTurn = false;
            copyDiscUsedTurn = false;
            tempSpellPowerBonus = 0;
            turnSkillCostDiscount = 0;
            nextSpellRepeats = 0;
            nextSpellBonusPower = 0;
            usedSkillThisTurn = false;
            handDrawnTurn.Clear();

            if (leaderBetrayedTurns > 0) leaderBetrayedTurns--;
            if (leaderMutedTurns > 0) leaderMutedTurns--;
            if (covenantMutedTurns > 0) covenantMutedTurns--;
            if (laneLockedTurns != null)
            {
                for (int li = 0; li < laneLockedTurns.Length; li++)
                    if (laneLockedTurns[li] > 0) laneLockedTurns[li]--;
            }
            if (skillTaxTurns > 0)
            {
                skillTaxTurns--;
                if (skillTaxTurns <= 0) skillTaxAmt = 0;
            }
            if (spellTaxTurns > 0)
            {
                spellTaxTurns--;
                if (spellTaxTurns <= 0) spellTaxAmt = 0;
            }
            if (monsterTaxTurns > 0)
            {
                monsterTaxTurns--;
                if (monsterTaxTurns <= 0) monsterTaxAmt = 0;
            }
            if (noSacTurns > 0) noSacTurns--;

            // 2. Check Total Eclipse effect (denies draw & sacrifice for 1 turn) or explicit Turn-1 skip
            if (denyDrawSacTurns > 0)
            {
                denyDrawSacTurns--;
                hasSacrificedThisTurn = true;
                Debug.Log($"🌑 [{playerName}] is under Total Eclipse—cannot draw or sacrifice this turn!");
            }
            else if (noDrawTurns > 0)
            {
                noDrawTurns--;
                Debug.Log($"🚫 [{playerName}] natural draw denied this turn!");
            }
            else if (!skipDraw)
            {
                bool covSkipDraw = false;
                if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(this))
                {
                    var covSkD = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                    if (covSkD != null && covSkD.skip_draw_if_hand_ge4 > 0 && hand != null && hand.Count >= covSkD.skip_draw_if_hand_ge4)
                        covSkipDraw = true;
                }
                if (!covSkipDraw)
                {
                    DrawCard();
                }
            }

            // 3. Refresh monster attack readiness & reset evolution per-turn gates on BOTH boards
            foreach (var slot in slots)
            {
                if (slot != null && slot.IsOccupied)
                {
                    slot.currentMonster.ResetTurnReadiness(turnNumber);
                }
            }
            if (GameManager.Instance != null)
            {
                var opp = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                if (opp != null && opp.slots != null)
                {
                    opp.hsAllyDiedOppTurn = false;
                    opp.hsFaceDmgTakenTurn = 0;
                    foreach (var os in opp.slots)
                    {
                        if (os != null && os.IsOccupied && os.currentMonster != null)
                            os.currentMonster.evoEvolvedThisTurn = false;
                    }
                }
            }
        }

        public void RecordManaSpent(int amount)
        {
            if (amount <= 0) return;
            manaSpentThisTurn += amount;
            if (manaSpentThisTurn >= 10 && GameManager.Instance != null && slots != null)
            {
                int curTurn = GameManager.Instance.currentTurn;
                var opp = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                for (int i = 0; i < slots.Length; i++)
                {
                    var s = slots[i];
                    if (s == null || !s.IsOccupied || s.currentMonster == null) continue;
                    var u = s.currentMonster;
                    if (u.IsAlive && u.isEvolving && u.evoCond == "spend_10_mana_turn" && u.evoMana10DoneTurn != curTurn)
                    {
                        u.evoMana10DoneTurn = curTurn;
                        V2CardMechanicsEngine.AdvanceEvolution(this, opp, u, "spend_10_mana_turn", 1);
                    }
                }
            }
        }

        /// <summary>
        /// Adds an incoming card to the end (newest/rightmost) of hand while enforcing maxHandSize.
        /// If hand is already at capacity, burns the oldest card (index 0, leftmost) to graveyard first.
        /// </summary>
        public CardData AddCardToHandWithBurnLimit(CardData incomingCard)
        {
            if (incomingCard == null) return null;

            int cap = maxHandSize > 0 ? maxHandSize : DefaultMaxHandSize;
            CardData lastBurned = null;

            while (hand.Count >= cap && hand.Count > 0)
            {
                lastBurned = hand[0];
                hand.RemoveAt(0);
                if (lastBurned != null)
                {
                    graveyard.Add(lastBurned);
                    onOldestCardBurned?.Invoke(this, lastBurned, incomingCard);
                    Debug.Log($"🔥 [{playerName}] Hand limit ({cap}) exceeded! Burned oldest card [{lastBurned.name}] to graveyard for [{incomingCard.name}].");
                }
            }

            hand.Add(incomingCard);
            return lastBurned;
        }

        public bool DrawCard()
        {
            return DrawCardAndReturn() != null;
        }

        public CardData DrawCardAndReturn()
        {
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(this) && GameManager.Instance != null)
            {
                var covDr = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                if (covDr != null && covDr.cov_draw_from_opp_deck)
                {
                    var oppDr = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    if (oppDr != null && oppDr.deck != null && oppDr.deck.Count > 0)
                    {
                        int rIdx = UnityEngine.Random.Range(0, oppDr.deck.Count);
                        var stolenDeckCard = oppDr.deck[rIdx];
                        oppDr.deck.RemoveAt(rIdx);
                        if (stolenDeckCard != null)
                        {
                            AddCardToHandWithBurnLimit(stolenDeckCard);
                            copiedHandCards.Add(stolenDeckCard);
                            cardsDrawnThisTurn++;
                            return stolenDeckCard;
                        }
                    }
                    return null;
                }
                if (covDr != null && covDr.ban_own_deck_draw)
                    return null;
            }
            if (deck.Count == 0)
            {
                deckCycleCount++;
                if (baseDeck != null && baseDeck.Count > 0)
                {
                    AddRefillCardsToDeck(baseDeck);
                }
                else if (onDeckExhaustedRefill != null)
                {
                    var refill = onDeckExhaustedRefill.Invoke(this);
                    AddRefillCardsToDeck(refill);
                }
            }

            if (deck.Count > 0)
            {
                int chosenIndex = SelectWeightedNextCardIndex();
                var card = deck[chosenIndex];
                deck.RemoveAt(chosenIndex);
                cardTurnsWaiting.Remove(card.id);

                // Escalate wait counters for all remaining cards in deck so unseen cards keep rising in chance
                for (int i = 0; i < deck.Count; i++)
                {
                    var rem = deck[i];
                    if (rem != null)
                    {
                        cardTurnsWaiting[rem.id] = cardTurnsWaiting.TryGetValue(rem.id, out int cur) ? cur + 1 : 1;
                    }
                }

                bool wasFallenVeteran = card.cardType == CardType.Monster
                    && drawnCardIdsThisMatch.Contains(card.id)
                    && fallenMonsterDeathCount.TryGetValue(card.id, out int dc) && dc > 0;

                if (wasFallenVeteran)
                {
                    revivedFromDeathCount[card.id] = (revivedFromDeathCount.TryGetValue(card.id, out int rc) ? rc : 0) + 1;
                }

                drawnCardIdsThisMatch.Add(card.id);
                drawnCardIdsThisCycle.Add(card.id);
                lastDrawnCardId = card.id;
                lastDrawnElement = card.element ?? "";
                if (card.cardType == CardType.Monster)
                {
                    consecutiveNonMonsterDraws = 0;
                    consecutiveMonsterDraws++;
                }
                else
                {
                    consecutiveNonMonsterDraws++;
                    consecutiveMonsterDraws = 0;
                }

                onCardDrawnCallback?.Invoke(card.id);

                if (GameManager.Instance != null)
                    handDrawnTurn[card] = GameManager.Instance.currentTurn;
                AddCardToHandWithBurnLimit(card);
                cardsDrawnThisTurn++;
                if (cardsDrawnThisTurn > 1 && GameManager.Instance != null && GameManager.Instance.currentTurn >= 1)
                {
                    V2CardMechanicsEngine.OnPlayerExtraCardDrawn(this, card);
                }
                onCardDrawnToHand?.Invoke(this, card);
                if (MonsterCardGame.Audio.SoundManager.Instance != null)
                {
                    MonsterCardGame.Audio.SoundManager.Instance.PlayCardDraw();
                }
                if (wasFallenVeteran && MonsterCardGame.UI.BattleUIManager.Instance != null)
                {
                    MonsterCardGame.UI.BattleUIManager.Instance.LogCombatMessage($"🔥💀 [{playerName}] Comeback Draw! Fallen Monster #{card.name} returned for a rematch!", card);
                }
                Debug.Log($"[{playerName}] drew card #{card.name} ({card.cardType}) | Hand: {hand.Count}/{maxHandSize} | Deck left: {deck.Count} (Cycle #{deckCycleCount})");
                return card;
            }

            // V2 Constitution Rule #8 & #9: Infinite Shuffle-Bag — ZERO Deck-Out or Fatigue Damage!
            return null;
        }

        public CardData DrawSpecificFromDeck(Func<CardData, bool> predicate, Action<CardData> adjustBeforeAdd = null)
        {
            if (deck == null || predicate == null) return null;
            int idx = deck.FindIndex(c => c != null && predicate(c));
            if (idx < 0) return null;

            var card = deck[idx];
            deck.RemoveAt(idx);
            cardTurnsWaiting.Remove(card.id);
            drawnCardIdsThisMatch.Add(card.id);
            drawnCardIdsThisCycle.Add(card.id);
            lastDrawnCardId = card.id;
            adjustBeforeAdd?.Invoke(card);

            onCardDrawnCallback?.Invoke(card.id);
            if (GameManager.Instance != null)
                handDrawnTurn[card] = GameManager.Instance.currentTurn;
            AddCardToHandWithBurnLimit(card);
            onCardDrawnToHand?.Invoke(this, card);
            return card;
        }

        private int SelectWeightedNextCardIndex()
        {
            if (deck.Count <= 1) return 0;

            bool isFirstCycle = deckCycleCount <= 1;
            // Opening-hand smoothing applies ONLY to the true initial opening hand (first 5 draws of Cycle 1)
            bool isOpeningDraw = isFirstCycle && drawnCardIdsThisMatch.Count < 5;
            int openingMonsters = 0;
            int openingLowCost = 0;
            if (isOpeningDraw)
            {
                foreach (var hc in hand)
                {
                    if (hc == null) continue;
                    if (hc.cardType == CardType.Monster) openingMonsters++;
                    if (hc.cost <= 3) openingLowCost++;
                }
            }

            float[] weights = new float[deck.Count];
            float totalWeight = 0f;

            for (int i = 0; i < deck.Count; i++)
            {
                var c = deck[i];
                if (c == null)
                {
                    weights[i] = 0f;
                    continue;
                }

                // Per-cycle wait counter (reset cleanly at the start of every new deck cycle)
                int waited = cardTurnsWaiting.TryGetValue(c.id, out int w) ? w : 0;
                float waitBoost = 1.0f + Mathf.Min(3.0f, waited * 0.15f);

                // Cross-match pity applies ONLY on Cycle 1 to cards not yet drawn this match;
                // Cycle 2+ MUST NOT use global missed-draw counters or it replays Cycle 1 in FIFO order!
                bool unseenThisCycle = !drawnCardIdsThisCycle.Contains(c.id);
                bool unseenThisMatch = !drawnCardIdsThisMatch.Contains(c.id);
                float pityBoost = 1.0f;
                if (isFirstCycle && unseenThisMatch && getCardDrawWeightMultiplier != null)
                {
                    pityBoost = Mathf.Clamp(getCardDrawWeightMultiplier(c.id), 0.75f, 2.5f);
                }

                // Prioritize cards that have NOT appeared yet in the current cycle over 2nd copies,
                // while treating Monsters, Spells, Environments, and Covenants fairly (no Spell suppression!)
                float noveltyBoost = unseenThisCycle ? 3.2f : 1.0f;

                float patternBoost = 1.0f;
                if (c.id == lastDrawnCardId)
                    patternBoost *= 0.20f; // Prevent back-to-back duplicate draws

                if (isOpeningDraw)
                {
                    if (openingMonsters < 2 && c.cardType == CardType.Monster)
                        patternBoost *= 2.5f;
                    if (openingLowCost < 2 && c.cost <= 3)
                        patternBoost *= 2.2f;
                }
                else
                {
                    // Gentle anti-streak diversity (never buries Spells behind Monsters)
                    if (c.cardType == CardType.Monster && consecutiveNonMonsterDraws >= 3)
                        patternBoost *= 1.8f;
                    else if (c.cardType != CardType.Monster && consecutiveMonsterDraws >= 4)
                        patternBoost *= 1.8f;

                    if (!string.IsNullOrEmpty(lastDrawnElement) && c.element == lastDrawnElement)
                        patternBoost *= 0.70f;
                }

                // Fresh stochastic jitter guarantees genuinely unpredictable order every cycle
                float chaosJitter = UnityEngine.Random.Range(0.65f, 1.50f);

                float wVal = Mathf.Max(0.01f, waitBoost * pityBoost * noveltyBoost * patternBoost * chaosJitter);
                weights[i] = wVal;
                totalWeight += wVal;
            }

            if (totalWeight <= 0f) return UnityEngine.Random.Range(0, deck.Count);

            float roll = UnityEngine.Random.Range(0f, totalWeight);
            float cumulative = 0f;
            for (int i = 0; i < deck.Count; i++)
            {
                cumulative += weights[i];
                if (roll <= cumulative) return i;
            }

            return deck.Count - 1;
        }

        public bool SacrificeCard(CardData cardToSacrifice)
        {
            if (hasSacrificedThisTurn || noSacTurns > 0)
            {
                Debug.LogWarning("You cannot sacrifice a card this turn!");
                return false;
            }

            if (denyDrawSacTurns > 0)
            {
                Debug.LogWarning("Card sacrifice is blocked this turn!");
                return false;
            }
            if (V2CardMechanicsEngine.IsSelfSacrificeBanned(this))
            {
                Debug.LogWarning("Active Covenant forbids sacrificing cards for Aether!");
                return false;
            }

            int manaCap = V2CardMechanicsEngine.GetPlayerManaCap(this);
            if (power >= manaCap)
            {
                Debug.LogWarning($"Aether is capped by active Covenant ({manaCap})!");
                return false;
            }

            if (!hand.Contains(cardToSacrifice))
                return false;

            bool simKeepHand = GameManager.Instance != null
                && GameManager.Instance.isSimulatorMode
                && this == GameManager.Instance.humanPlayer;

            if (simKeepHand)
            {
                var gyCopy = GameManager.Instance.CloneCardById(cardToSacrifice.id) ?? cardToSacrifice;
                graveyard.Add(gyCopy);
                power = Mathf.Min(manaCap, power + 1);
                currentMana = Mathf.Max(20, currentMana + 1);
                hasSacrificedThisTurn = false;
            }
            else
            {
                hand.Remove(cardToSacrifice);
                graveyard.Add(cardToSacrifice);

                if (!V2CardMechanicsEngine.HasFreezeMaxManaRamp(this))
                    power = Mathf.Min(manaCap, power + 1);
                currentMana++;
                hasSacrificedThisTurn = true;
            }

            if (GameManager.Instance != null)
            {
                var opponent = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                CommanderSpiritEffects.OnCardSacrificed(this, opponent);
                int sacHpCost = V2CardMechanicsEngine.GetWorldCovenantSum(c => c.both_sac_hp_cost);
                if (sacHpCost > 0)
                {
                    TakeLeaderDamage(sacHpCost);
                    MonsterCardGame.UI.BattleUIManager.Instance?.LogCombatMessage($"🩸 Aether Blood Tax Covenant dealt {sacHpCost} Commander damage for sacrificing!");
                }
                V2CardMechanicsEngine.AdvanceBoardEvolution(this, opponent, "aether_well_actions", 1);
                V2CardMechanicsEngine.TryTriggerHiddenStances(opponent, this, "aether_sac");
            }

            Debug.Log($"[{playerName}] sacrificed [{cardToSacrifice.name}]. +1 Aether (Total Aether: {power}), +1 Mana (Current Mana: {currentMana})");
            return true;
        }

        public bool CanAetherDraw(out string reason)
        {
            reason = string.Empty;
            if (hasAetherDrawnThisTurn)
            {
                reason = "You already used Aether Draw this turn (1 per turn).";
                return false;
            }
            if (denyDrawSacTurns > 0)
            {
                reason = "Card drawing is blocked this turn.";
                return false;
            }
            if (V2CardMechanicsEngine.IsExtraDrawBanned(this))
            {
                reason = "Your active Covenant prevents extra card draws.";
                return false;
            }
            if (currentMana < AetherDrawCost)
            {
                reason = $"Need {AetherDrawCost} Mana to draw an extra card (Available: {currentMana}).";
                return false;
            }
            if (hand != null && hand.Count >= maxHandSize)
            {
                reason = $"Your hand is already full ({hand.Count}/{maxHandSize}).";
                return false;
            }
            return true;
        }

        public bool TryAetherDraw(out string reason)
        {
            if (!CanAetherDraw(out reason))
                return false;

            currentMana -= AetherDrawCost;
            hasAetherDrawnThisTurn = true;
            RecordManaSpent(AetherDrawCost);
            DrawCard();
            if (GameManager.Instance != null)
            {
                var opponent = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                V2CardMechanicsEngine.AdvanceBoardEvolution(this, opponent, "aether_well_actions", 1);
                V2CardMechanicsEngine.TryTriggerHiddenStances(opponent, this, "aether_draw");
            }
            Debug.Log($"✨ [{playerName}] used Aether Draw (-{AetherDrawCost} Mana -> +1 Card | Mana: {currentMana}/{power}).");
            return true;
        }

        public int GetEffectiveCardCost(CardData card)
        {
            if (card == null) return 0;
            int exactTax = exactCardManaTaxes.TryGetValue(card, out int et) ? et : 0;
            if (exactCardManaCap1.Contains(card))
                return Mathf.Max(0, Mathf.Min(1, card.cost) + exactTax + V2CardMechanicsEngine.GetCardCostDelta(this, card));
            int exactDisc = exactCardManaDiscounts.TryGetValue(card, out int ed) ? ed : 0;
            int idDisc = (discountedCardIds.TryGetValue(card.id, out int charges) && charges > 0) ? 1 : 0;
            int disc = Mathf.Max(exactDisc, idDisc);
            int covDelta = V2CardMechanicsEngine.GetCardCostDelta(this, card);
            int spTax = (card.cardType == CardType.Spell && spellTaxTurns > 0) ? spellTaxAmt : 0;
            int monTax = (card.cardType == CardType.Monster && monsterTaxTurns > 0) ? monsterTaxAmt : 0;
            int res = Mathf.Max(0, card.cost - disc + exactTax + covDelta + spTax + monTax);
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(this))
            {
                var covC = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                if (covC != null)
                {
                    if (covC.cov_first_play_free_0m && cardsPlayedThisTurn == 0)
                        return 0;
                    if (covC.cov_copied_cards_disc_2 > 0 && copiedHandCards.Contains(card))
                        res = (card.cardType == CardType.Monster) ? Mathf.Max(1, res - covC.cov_copied_cards_disc_2) : Mathf.Max(0, res - covC.cov_copied_cards_disc_2);
                    if (covC.orig_monster_tax > 0 && card.cardType == CardType.Monster && !copiedHandCards.Contains(card))
                        res += covC.orig_monster_tax;
                    if (covC.cov_topdeck_disc_1 && GameManager.Instance != null &&
                        handDrawnTurn.TryGetValue(card, out int dTurn) && dTurn == GameManager.Instance.currentTurn)
                        res = (card.cardType == CardType.Monster) ? Mathf.Max(1, res - 1) : Mathf.Max(0, res - 1);
                    if (covC.cov_second_play_half_cost && cardsPlayedThisTurn == 1 && res > 0)
                        res = (res + 1) / 2;
                    if (card.cardType == CardType.Spell)
                    {
                        if (covC.cov_first_spell_turn_disc_1 > 0 && spellsPlayedThisTurn == 0)
                            res = Mathf.Max(0, res - covC.cov_first_spell_turn_disc_1);
                        if (covC.cov_all_spells_double_cast_and_disc2 > 0)
                            res = Mathf.Max(1, res - covC.cov_all_spells_double_cast_and_disc2);
                    }
                    else if (card.cardType == CardType.Monster)
                    {
                        if (covC.tax_low_monsters_t13_plus1 > 0 && card.cost >= 1 && card.cost <= 3)
                            res += covC.tax_low_monsters_t13_plus1;
                        if (covC.tax_summon_before_spell_turn > 0 && spellsPlayedThisTurn == 0)
                            res += covC.tax_summon_before_spell_turn;
                    }
                }
            }
            if (card.cardType == CardType.Spell && firstSpellDisc1t > 0 && spellsPlayedThisTurn == 0)
                res = Mathf.Max(0, res - firstSpellDisc1t);
            if (card.cardType == CardType.Spell && evoFirstMageDisc > 0 && spellsPlayedThisTurn == 0)
                res = Mathf.Max(0, res - evoFirstMageDisc);
            if (card.cardType == CardType.Spell && spellsPlayedThisTurn == 0 && res > 1 && TribeMechanicsEngine.HasFirstSpellDiscountAura(this))
                res = Mathf.Max(1, res - 1);
            return res;
        }

        public bool CanAffordCardCost(int effCost)
        {
            if (effCost <= currentMana) return true;
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(this))
            {
                var covBm = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                if (covBm != null && covBm.cov_blood_mana_hp_per_mana > 0)
                {
                    int deficit = effCost - currentMana;
                    return deficit * covBm.cov_blood_mana_hp_per_mana < currentHp;
                }
            }
            return false;
        }

        public void SpendCardCostWithBloodMana(int effCost)
        {
            if (effCost <= currentMana)
            {
                currentMana -= effCost;
            }
            else
            {
                int deficit = effCost - currentMana;
                currentMana = 0;
                if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(this))
                {
                    var covBm = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                    if (covBm != null && covBm.cov_blood_mana_hp_per_mana > 0)
                        TakeLeaderDamage(deficit * covBm.cov_blood_mana_hp_per_mana);
                }
            }
            RecordManaSpent(effCost);
            if (effCost > 0 && V2CardMechanicsEngine.IsCovenantActiveForPlayer(this) && GameManager.Instance != null)
            {
                var covPx = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                if (covPx != null && covPx.cov_play_cost_x2_face_dmg > 0)
                {
                    var oppPx = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    oppPx?.TakeLeaderDamage(effCost * covPx.cov_play_cost_x2_face_dmg);
                }
            }
        }

        public void ConsumeCardDiscount(CardData card)
        {
            if (card == null) return;
            bool wasCopied = copiedHandCards.Remove(card);
            if (wasCopied && V2CardMechanicsEngine.IsCovenantActiveForPlayer(this))
            {
                var covCp = V2CardMechanicsEngine.GetCovenantOps(activeCovenant);
                if (covCp != null)
                {
                    if (covCp.self_hp_on_copied_play > 0) TakeLeaderDamage(covCp.self_hp_on_copied_play);
                    int curRcp = V2CardMechanicsEngine.GetCurrentFullRound();
                    if (covCp.cov_first_copied_echo_plus1 && covEchoTurn != curRcp)
                    {
                        covEchoTurn = curRcp;
                        covEchoCardId = card.id;
                    }
                }
            }
            exactCardManaCap1.Remove(card);
            exactCardManaDiscounts.Remove(card);
            exactCardManaTaxes.Remove(card);
            if (discountedCardIds.TryGetValue(card.id, out int rem) && rem > 0)
            {
                if (rem <= 1) discountedCardIds.Remove(card.id);
                else discountedCardIds[card.id] = rem - 1;
            }
            if (wasCopied)
            {
                V2CardMechanicsEngine.OnPlayerPlayedCopiedCard(this);
            }
        }

        public bool SummonMonster(CardData card, int targetSlotIndex, int currentTurn)
        {
            lastSummonFailReason = "";
            if (targetSlotIndex < 0 || targetSlotIndex >= slots.Length)
            {
                lastSummonFailReason = "Invalid board slot.";
                return false;
            }

            if (slots[targetSlotIndex].IsOccupied)
            {
                lastSummonFailReason = $"Slot {targetSlotIndex + 1} is already occupied!";
                Debug.LogWarning(lastSummonFailReason);
                return false;
            }

            if (IsSlotLocked(targetSlotIndex))
            {
                lastSummonFailReason = $"Slot {targetSlotIndex + 1} is frozen-locked for {laneLockedTurns[targetSlotIndex]} turn(s)!";
                Debug.LogWarning(lastSummonFailReason);
                return false;
            }

            if (GameManager.Instance != null && GameManager.Instance.isDuoMode && DuoModeManager.Instance != null)
            {
                if (!DuoModeManager.Instance.CanCurrentSeatSummonInSlot(this, targetSlotIndex, out string duoReason))
                {
                    lastSummonFailReason = duoReason;
                    Debug.LogWarning(duoReason);
                    return false;
                }
            }

            if (!V2CardMechanicsEngine.CanPlayerSummonMonsterInSlot(this, card, targetSlotIndex, out string covReason))
            {
                lastSummonFailReason = covReason;
                Debug.LogWarning(covReason);
                return false;
            }

            int effCost = GetEffectiveCardCost(card);
            if (!CanAffordCardCost(effCost))
            {
                lastSummonFailReason = $"Not enough Mana for [{card.name}]! Required: {effCost}💧, Available: {currentMana}💧";
                Debug.LogWarning(lastSummonFailReason);
                return false;
            }

            bool simKeepHand = GameManager.Instance != null
                && GameManager.Instance.isSimulatorMode
                && this == GameManager.Instance.humanPlayer;

            SpendCardCostWithBloodMana(effCost);
            ConsumeCardDiscount(card);
            if (!simKeepHand)
                hand.Remove(card);
            else
                currentMana = Mathf.Max(20, currentMana);

            monstersSummonedTotal++;
            monstersSummonedThisTurn++;
            cardsPlayedThisTurn++;

            CardData boardCard = simKeepHand ? (GameManager.Instance.CloneCardById(card.id) ?? card) : card;
            var instance = new MonsterInstance(boardCard, currentTurn);
            slots[targetSlotIndex].PlaceMonster(instance);

            if (GameManager.Instance != null)
            {
                var opponent = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(this, opponent, targetSlotIndex, instance);
                if (CombatSystem.Instance != null)
                {
                    CombatSystem.Instance.ApplyOnSummonPassives(this, opponent, targetSlotIndex, instance);
                }
                CommanderSpiritEffects.OnMonsterSummoned(this, opponent, targetSlotIndex, instance);
                V2CardMechanicsEngine.CheckBoardBurstEvolution(this, opponent, "turn_summon_burst", monstersSummonedThisTurn);
                V2CardMechanicsEngine.TryTriggerHiddenStances(opponent, this, "summon_unit", unit: instance);
            }

            Debug.Log($"[{playerName}] summoned Monster [{card.name}] in Slot {targetSlotIndex}");
            return true;
        }

        public void TakeLeaderDamage(int damage)
        {
            if (damage <= 0 || teamImmuneTurns > 0) return;
            if (damage < 9000 && GameManager.Instance != null)
            {
                var oppD2 = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                if (oppD2 != null && V2CardMechanicsEngine.IsCovenantActiveForPlayer(oppD2))
                {
                    var ocov2x = V2CardMechanicsEngine.GetCovenantOps(oppD2.activeCovenant);
                    if (ocov2x != null && ocov2x.cov_double_opp_leader_dmg)
                        damage *= 2;
                }
            }
            damage = V2CardMechanicsEngine.ModifyLeaderIncomingCommanderDamage(this, damage);

            if (slots != null)
            {
                foreach (var s in slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                        s.currentMonster.HasPassiveSubstr("Tectonic Guard") != null)
                    {
                        damage = Mathf.Max(0, damage - 5);
                        break;
                    }
                }
            }
            if (damage <= 0) return;

            // V2 Constitution Rule #20: Shield/Bubble/Armor are eliminated; all Commander damage applies directly to HP
            shield = 0;

            if (damage > 0)
            {
                if (!EvoMechanicsEngine.InEvoHpPay && GameManager.Instance != null && this == GameManager.Instance.ActivePlayer)
                {
                    var oppHp = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    EvoMechanicsEngine.OnHpPaid(this, oppHp, damage);
                    BarrierMechanicsEngine.OnHpPaid(this, oppHp, damage);
                }
                // V4.2 Mythic Evolution Passive: savior_sacrifice (once per match saves Commander from lethal!)
                if (currentHp - damage <= 0 && !saviorSacrificeUsedMatch && slots != null)
                {
                    for (int si = 0; si < slots.Length; si++)
                    {
                        var sl = slots[si];
                        if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                            sl.currentMonster.silencedTurns <= 0 && sl.currentMonster.saviorSacrificeHp > 0)
                        {
                            var savior = sl.currentMonster;
                            int saveHp = savior.saviorSacrificeHp;
                            saviorSacrificeUsedMatch = true;
                            currentHp = Mathf.Min(maxHp, Mathf.Max(1, saveHp));
                            savior.currentDef = 0;
                            var oppS = GameManager.Instance != null
                                ? ((this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer)
                                : null;
                            CombatSystem.Instance?.HandleMonsterDeath(this, oppS, si, savior, null);
                            MonsterCardGame.UI.BattleUIManager.Instance?.LogCombatMessage(
                                $"🛡️✨ [SAVIOR SACRIFICE] [{savior.DisplayName}] sacrificed itself to save [{playerName}] at {currentHp} HP!", savior.data);
                            return;
                        }
                    }
                }

                currentHp = Mathf.Max(0, currentHp - damage);
                Debug.Log($"🚨 [{playerName}] took {damage} direct Commander damage. Remaining HP: {currentHp}/{maxHp}");
                MonsterCardGame.Audio.SoundManager.Instance?.PlayHpDamage();

                if (GameManager.Instance != null && currentHp > 0 && GameManager.Instance.humanPlayer != null && GameManager.Instance.aiPlayer != null)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.UpdateBattleBgmIntensity(
                        GameManager.Instance.humanPlayer.currentHp, GameManager.Instance.humanPlayer.maxHp,
                        GameManager.Instance.aiPlayer.currentHp, GameManager.Instance.aiPlayer.maxHp,
                        GameManager.Instance.currentTurn);
                }

                // V4.2 HS-19A: Track Commander damage taken during opponent's turn
                if (GameManager.Instance != null && currentHp > 0)
                {
                    bool isDefendersOwnTurn = (this == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                              (this == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                    if (!isDefendersOwnTurn)
                    {
                        hsFaceDmgTakenTurn += damage;
                        hsTotalOppDmgTurn += damage;
                        var attackerP = (this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                        V2CardMechanicsEngine.TryTriggerHiddenStances(this, attackerP, "face_dmg_taken", amount: damage);
                    }
                }

                if (currentHp <= 0)
                {
                    GameManager.Instance?.CheckGameOver();
                }
            }
        }

        public int leaderAntiHealTurns = 0;

        public void HealLeader(int healAmount, PlayerState opponent = null)
        {
            if (healAmount <= 0) return;
            if (leaderAntiHealTurns > 0) return;
            if (V2CardMechanicsEngine.IsSelfHealBanned(this)) return;

            if (opponent != null)
            {
                foreach (var s in opponent.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster.HasPassiveSubstr("Spectral Presence") != null)
                    {
                        Debug.Log($"👻 [Spectral Presence] prevented healing for [{playerName}]!");
                        return;
                    }
                }
            }

            // V4.2 HS-16A: Enemy Hidden Stance can reverse Commander heal into damage!
            if (GameManager.Instance != null)
            {
                var oppP = opponent ?? ((this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer);
                bool isHealersTurn = (this == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                     (this == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                if (isHealersTurn && oppP != null && V2CardMechanicsEngine.TryTriggerHiddenStances(oppP, this, "enemy_heal", amount: healAmount))
                {
                    return;
                }
            }

            var covH = V2CardMechanicsEngine.IsCovenantActiveForPlayer(this) ? V2CardMechanicsEngine.GetCovenantOps(activeCovenant) : null;
            if (covH != null && covH.cov_double_all_healing) healAmount *= 2;
            int effMaxHp = (covH != null && covH.cov_uncap_hp_win_at_500 > 0) ? 9999 : maxHp;
            int previousHp = currentHp;
            int gained = Mathf.Min(healAmount, Mathf.Max(0, effMaxHp - currentHp));
            int overheal = Mathf.Max(0, healAmount - gained);
            currentHp += gained;
            Debug.Log($"💚 [{playerName}] healed Commander for {gained} HP (overheal {overheal}). Current HP: {currentHp}/{effMaxHp}");
            if (currentHp > previousHp)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayHpHeal();
            }
            var oppH = opponent ?? (GameManager.Instance != null
                ? ((this == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer)
                : null);
            V2CardMechanicsEngine.OnCommanderHealedCovenant(this, oppH, gained, overheal);
            // V4.2 Mythic Evolution Passive: overheal_to_shield triggers shield + enemy ping on Commander heal!
            if (slots != null)
            {
                V2CardMechanicsEngine.TriggerOverhealToShield(this, oppH);
            }
        }
    }
}
