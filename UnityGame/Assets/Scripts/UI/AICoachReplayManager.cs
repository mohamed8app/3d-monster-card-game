using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    [Serializable]
    public class FeaturedReplayMatch
    {
        public string title;
        public string subtitle;
        public string deck_a_name;
        public string deck_b_name;
        public int[] deck_a_ids;
        public int[] deck_b_ids;
        public int seed;
        public int python_turns;
        public int python_skills;
        public string python_winner;
    }

    [Serializable]
    public class FeaturedReplayLibrary
    {
        public string generated_at;
        public string model_tier;
        public FeaturedReplayMatch[] matches;
    }

    /// <summary>
    /// Interactive Step-by-Step AI Coach Replay Simulator (`AICoachReplayManager`):
    ///   - Pits MasterFighter V3 against MasterFighter V3 right on the live AAA Battlefield
    ///     with BOTH players' hands revealed face-up and clickable to inspect every card.
    ///   - Previews the AI's NEXT planned move + Top-3 candidate actions (%) + Eval + Lethal%
    ///     in a center-seam AI Brain X-Ray strip BEFORE executing each step.
    ///   - Provides Step-by-Step controls: NEXT STEP [Space], NEXT TURN, AUTO PLAY / PAUSE,
    ///     1x/2x speed, RESTART SAME DEAL (deterministic seed), NEW DEAL, Deck A/B pickers,
    ///     and Python Featured Match presets (`StreamingAssets/Replays/featured_matches.json`).
    /// </summary>
    public class AICoachReplayManager : MonoBehaviour
    {
        public static AICoachReplayManager Instance { get; private set; }

        private GameObject coachRoot;
        private V3MasterFighterBrain brain;

        // Matchup & Deck Roster state
        private readonly List<V2ModelEntry> deckRoster = new List<V2ModelEntry>();
        private int deckIndexA = 0;
        private int deckIndexB = 1;
        private int currentSeed = 20261205;
        private List<int> activeDeckIdsA = null;
        private List<int> activeDeckIdsB = null;
        private string activeNameA = "Bottom AI";
        private string activeNameB = "Top AI";
        private string activeFeaturedBanner = "";

        // Featured Python Replay presets
        private readonly List<FeaturedReplayMatch> featuredMatches = new List<FeaturedReplayMatch>();
        private int featuredIndex = -1;

        // Live Step Execution state
        private int actionsThisTurn = 0;
        private int totalStepsExecuted = 0;
        private readonly HashSet<int> rejectedThisTurn = new HashSet<int>();
        private bool isExecutingStep = false;
        private bool autoPlayActive = false;
        private bool fastSpeed = false;
        private bool runUntilTurnEnd = false;
        private int turnEndStopTargetTurn = -1;
        private Coroutine autoLoopRoutine = null;

        // Cached preview of the next AI decision (computed before user clicks NEXT STEP)
        private bool hasPlannedAction = false;
        private int plannedAction = 0;
        private float plannedEval = 0f;
        private float plannedLethalProb = 0f;
        private float plannedConfPct = 100f;
        private string plannedMainLine = "";
        private string plannedAltLine = "";
        private bool matchEnded = false;

        // UI references
        private UnityEngine.UI.Text headerStepText;
        private UnityEngine.UI.Text xrayLine1Text;
        private UnityEngine.UI.Text xrayLine2Text;
        private UnityEngine.UI.Text deckALabelText;
        private UnityEngine.UI.Text deckBLabelText;
        private UnityEngine.UI.Text autoBtnText;
        private UnityEngine.UI.Text speedBtnText;
        private UnityEngine.UI.Button nextStepBtn;
        private UnityEngine.UI.Button nextTurnBtn;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        public static AICoachReplayManager AttachToBattleScreen(Transform screenRoot, BattleUIManager ui)
        {
            if (screenRoot == null) return null;
            var existing = screenRoot.GetComponentInChildren<AICoachReplayManager>(true);
            if (existing != null) return existing;

            var hostObj = new GameObject("AICoachReplayOverlay");
            hostObj.transform.SetParent(screenRoot, false);
            var rect = hostObj.AddComponent<RectTransform>();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.sizeDelta = Vector2.zero;
            rect.anchoredPosition = Vector2.zero;

            var mgr = hostObj.AddComponent<AICoachReplayManager>();
            mgr.coachRoot = hostObj;
            mgr.BuildCoachUI(hostObj.transform);
            hostObj.SetActive(false);
            return mgr;
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isCoachReplayMode || coachRoot == null || !coachRoot.activeSelf)
                return;

            // Convenient Coach hotkeys: Space / RightArrow = Next Step, Return = Next Turn, P = Auto/Pause
            if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.RightArrow))
            {
                if (autoPlayActive) SetAutoPlay(false);
                else OnNextStepClicked();
            }
            else if (Input.GetKeyDown(KeyCode.Return))
            {
                OnNextTurnClicked();
            }
            else if (Input.GetKeyDown(KeyCode.P))
            {
                SetAutoPlay(!autoPlayActive);
            }
        }

        // =========================================================================
        // LIFECYCLE: ENTER / EXIT COACH REPLAY MODE
        // =========================================================================
        public void EnterCoachReplay(bool loadFeaturedIfAvailable = true)
        {
            if (coachRoot != null)
            {
                coachRoot.SetActive(true);
                coachRoot.transform.SetAsLastSibling();
            }

            StopAutoLoop();
            isExecutingStep = false;
            matchEnded = false;
            hasPlannedAction = false;

            brain = V3MasterFighterBrain.Load("master_fighter_v3");
            RefreshDeckRoster();
            LoadFeaturedReplayLibrary();

            if (loadFeaturedIfAvailable && featuredMatches.Count > 0)
            {
                featuredIndex = 0;
                StartFeaturedMatch(featuredIndex);
            }
            else
            {
                featuredIndex = -1;
                activeFeaturedBanner = "";
                currentSeed = (int)(DateTime.UtcNow.Ticks & 0x7FFFFFFF);
                StartLiveRosterMatch(currentSeed);
            }
        }

        public void ExitCoachReplayUI()
        {
            StopAutoLoop();
            StopAllCoroutines();
            isExecutingStep = false;
            hasPlannedAction = false;
            if (coachRoot != null)
            {
                coachRoot.SetActive(false);
            }
        }

        private void RefreshDeckRoster()
        {
            deckRoster.Clear();
            var gm = GameManager.Instance;
            if (gm == null) return;
            var roster = gm.LoadV2Roster41(forceReload: false);
            if (roster != null && roster.models != null)
            {
                foreach (var m in roster.models)
                {
                    if (m != null && m.card_ids != null && m.card_ids.Length > 0)
                    {
                        deckRoster.Add(m);
                    }
                }
            }
            if (deckRoster.Count > 0)
            {
                deckIndexA = Mathf.Clamp(deckIndexA, 0, deckRoster.Count - 1);
                deckIndexB = Mathf.Clamp(deckIndexB, 0, deckRoster.Count - 1);
                if (deckRoster.Count > 1 && deckIndexA == deckIndexB)
                    deckIndexB = (deckIndexA + 1) % deckRoster.Count;
            }
            RefreshDeckLabels();
        }

        private void LoadFeaturedReplayLibrary()
        {
            featuredMatches.Clear();
            string[] candidatePaths =
            {
                Path.Combine(Application.streamingAssetsPath, "Replays", "featured_matches.json"),
                Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "Arena_Lab_V2", "Replays", "featured_matches.json")),
                Path.GetFullPath(Path.Combine(Application.dataPath, "..", "StreamingAssets", "Replays", "featured_matches.json")),
            };
            foreach (string path in candidatePaths)
            {
                try
                {
                    if (!File.Exists(path)) continue;
                    string raw = File.ReadAllText(path, System.Text.Encoding.UTF8);
                    var lib = JsonUtility.FromJson<FeaturedReplayLibrary>(raw);
                    if (lib != null && lib.matches != null && lib.matches.Length > 0)
                    {
                        featuredMatches.AddRange(lib.matches);
                        Debug.Log($"🎬 [AI Coach Replay] Loaded {featuredMatches.Count} featured matchups from: {path}");
                        return;
                    }
                }
                catch (Exception ex)
                {
                    Debug.LogWarning($"⚠️ Could not parse featured_matches.json at {path}: {ex.Message}");
                }
            }
        }

        private void StartLiveRosterMatch(int seed)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            StopAutoLoop();
            StopAllCoroutines();
            isExecutingStep = false;
            matchEnded = false;
            totalStepsExecuted = 0;
            currentSeed = seed;
            activeFeaturedBanner = "";

            if (deckRoster.Count > 0)
            {
                var entryA = deckRoster[Mathf.Clamp(deckIndexA, 0, deckRoster.Count - 1)];
                var entryB = deckRoster[Mathf.Clamp(deckIndexB, 0, deckRoster.Count - 1)];
                activeDeckIdsA = new List<int>(entryA.card_ids);
                activeDeckIdsB = new List<int>(entryB.card_ids);
                activeNameA = $"{entryA.display_name} [V3]";
                activeNameB = $"{entryB.display_name} [V3]";
            }
            else
            {
                activeDeckIdsA = null;
                activeDeckIdsB = null;
                activeNameA = "Bottom AI [Master V3]";
                activeNameB = "Top AI [Master V3]";
            }

            RefreshDeckLabels();
            gm.StartCoachReplayMode(activeDeckIdsA, activeDeckIdsB, activeNameA, activeNameB, currentSeed);
            BattleUIManager.Instance?.UpdateUI();
        }

        private void StartFeaturedMatch(int idx)
        {
            var gm = GameManager.Instance;
            if (gm == null || featuredMatches.Count == 0) return;
            idx = ((idx % featuredMatches.Count) + featuredMatches.Count) % featuredMatches.Count;
            featuredIndex = idx;
            var fm = featuredMatches[idx];

            StopAutoLoop();
            StopAllCoroutines();
            isExecutingStep = false;
            matchEnded = false;
            totalStepsExecuted = 0;
            currentSeed = fm.seed != 0 ? fm.seed : 20261205;
            activeDeckIdsA = fm.deck_a_ids != null ? new List<int>(fm.deck_a_ids) : null;
            activeDeckIdsB = fm.deck_b_ids != null ? new List<int>(fm.deck_b_ids) : null;
            activeNameA = string.IsNullOrEmpty(fm.deck_a_name) ? "Featured A [V3]" : $"{fm.deck_a_name} [V3]";
            activeNameB = string.IsNullOrEmpty(fm.deck_b_name) ? "Featured B [V3]" : $"{fm.deck_b_name} [V3]";
            activeFeaturedBanner = $"⭐ FEATURED {idx + 1}/{featuredMatches.Count}: {fm.title} ({fm.subtitle})";

            RefreshDeckLabels();
            gm.StartCoachReplayMode(activeDeckIdsA, activeDeckIdsB, activeNameA, activeNameB, currentSeed);
            BattleUIManager.Instance?.LogCombatMessage(activeFeaturedBanner);
            BattleUIManager.Instance?.UpdateUI();
        }

        private void RestartSameDeal()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            StopAutoLoop();
            StopAllCoroutines();
            isExecutingStep = false;
            matchEnded = false;
            totalStepsExecuted = 0;
            gm.StartCoachReplayMode(activeDeckIdsA, activeDeckIdsB, activeNameA, activeNameB, currentSeed);
            BattleUIManager.Instance?.UpdateUI();
        }

        // =========================================================================
        // TURN CALLBACKS & AI BRAIN X-RAY PREVIEW
        // =========================================================================
        public void OnTurnReady(int turnNum, bool isBottomTurn)
        {
            actionsThisTurn = 0;
            rejectedThisTurn.Clear();
            matchEnded = false;

            if (runUntilTurnEnd && turnNum != turnEndStopTargetTurn)
            {
                runUntilTurnEnd = false;
                turnEndStopTargetTurn = -1;
            }

            PlanNextDecisionPreview();
            RefreshCoachHUD();

            if (autoPlayActive && autoLoopRoutine == null)
            {
                autoLoopRoutine = StartCoroutine(AutoPlayLoopCoroutine());
            }
        }

        public void OnMatchEnded(bool bottomWon, string winnerName, int finalTurn, int bottomHp, int topHp)
        {
            matchEnded = true;
            hasPlannedAction = false;
            runUntilTurnEnd = false;
            SetAutoPlay(false);
            plannedMainLine = $"🏁 MATCH COMPLETE (Turn {finalTurn}) • WINNER: {winnerName}  |  Bottom {bottomHp} HP vs Top {topHp} HP";
            plannedAltLine = "Inspect both open hands & final board freely — press SAME DEAL to replay or NEW DEAL for a fresh battle.";
            RefreshCoachHUD();
        }

        private void PlanNextDecisionPreview()
        {
            var gm = GameManager.Instance;
            if (gm == null || !gm.isCoachReplayMode || gm.currentPhase == GamePhase.GameOver || matchEnded)
            {
                hasPlannedAction = false;
                return;
            }

            if (brain == null)
            {
                brain = V3MasterFighterBrain.Load("master_fighter_v3");
            }

            var acting = gm.isPlayerTurn ? gm.humanPlayer : gm.aiPlayer;
            var opp = gm.isPlayerTurn ? gm.aiPlayer : gm.humanPlayer;
            string sideTag = gm.isPlayerTurn ? "BOTTOM" : "TOP";

            if (brain == null)
            {
                hasPlannedAction = true;
                plannedAction = 0;
                plannedEval = 0f;
                plannedLethalProb = 0f;
                plannedConfPct = 100f;
                plannedMainLine = "⚠️ master_fighter_v3.bytes not found — press NEXT STEP to enter Combat & pass turn.";
                plannedAltLine = "Export master_fighter_v3.bytes to StreamingAssets/AI_V3 to enable full neural AI replay.";
                return;
            }

            bool[] mask123 = V3MasterFighterBrain.BuildLegalActionMask123(acting, opp, gm, actionsThisTurn);
            foreach (int bad in rejectedThisTurn)
            {
                if (bad > 0 && bad < mask123.Length) mask123[bad] = false;
            }

            plannedAction = brain.SelectAction(
                acting, opp, mask123,
                out plannedEval, out plannedLethalProb, out plannedConfPct, actionsThisTurn
            );
            hasPlannedAction = true;

            string mainDesc = V3MasterFighterBrain.DescribeActionV3(plannedAction, acting, opp);
            plannedMainLine =
                $"▶ NEXT [T{gm.currentTurn} • {sideTag} | Mana {acting.currentMana}/{acting.power}]: " +
                $"{mainDesc} ({plannedConfPct:0}%)  |  Eval: {plannedEval:+0.00;-0.00}  |  Lethal: {plannedLethalProb * 100f:0}%";

            var alts = new List<string>();
            for (int k = 1; k < brain.LastTopCount; k++)
            {
                int altAct = brain.LastTopActions[k];
                float altPct = brain.LastTopProbsPct[k];
                string altDesc = V3MasterFighterBrain.DescribeActionV3(altAct, acting, opp);
                alts.Add($"Alt #{k + 1}: {altDesc} ({altPct:0}%)");
            }
            if (alts.Count > 0)
            {
                plannedAltLine = string.Join("   •   ", alts);
            }
            else
            {
                plannedAltLine = string.IsNullOrEmpty(activeFeaturedBanner)
                    ? "Only 1 legal move available • Click ANY card in EITHER open hand or board to inspect full stats."
                    : activeFeaturedBanner;
            }
        }

        // =========================================================================
        // STEP-BY-STEP EXECUTION (SINGLE ACTION OR FULL TURN)
        // =========================================================================
        public void OnNextStepClicked()
        {
            if (isExecutingStep || matchEnded) return;
            var gm = GameManager.Instance;
            if (gm == null || !gm.isCoachReplayMode || gm.currentPhase != GamePhase.ActionPhase) return;
            runUntilTurnEnd = false;
            StartCoroutine(ExecuteSinglePlannedStepCoroutine());
        }

        public void OnNextTurnClicked()
        {
            if (isExecutingStep || matchEnded) return;
            var gm = GameManager.Instance;
            if (gm == null || !gm.isCoachReplayMode || gm.currentPhase != GamePhase.ActionPhase) return;
            SetAutoPlay(false);
            runUntilTurnEnd = true;
            turnEndStopTargetTurn = gm.currentTurn;
            StartCoroutine(ExecuteCurrentTurnCoroutine());
        }

        private void SetAutoPlay(bool enable)
        {
            autoPlayActive = enable && !matchEnded;
            if (!autoPlayActive)
            {
                StopAutoLoop();
            }
            else if (autoLoopRoutine == null)
            {
                autoLoopRoutine = StartCoroutine(AutoPlayLoopCoroutine());
            }
            RefreshCoachHUD();
        }

        private void StopAutoLoop()
        {
            autoPlayActive = false;
            runUntilTurnEnd = false;
            if (autoLoopRoutine != null)
            {
                StopCoroutine(autoLoopRoutine);
                autoLoopRoutine = null;
            }
        }

        private IEnumerator AutoPlayLoopCoroutine()
        {
            while (autoPlayActive && !matchEnded)
            {
                var gm = GameManager.Instance;
                if (gm == null || !gm.isCoachReplayMode || gm.currentPhase == GamePhase.GameOver)
                    break;

                if (!isExecutingStep && gm.currentPhase == GamePhase.ActionPhase)
                {
                    yield return ExecuteSinglePlannedStepCoroutine();
                }
                yield return new WaitForSeconds(fastSpeed ? 0.16f : 0.65f);
            }
            autoLoopRoutine = null;
            autoPlayActive = false;
            RefreshCoachHUD();
        }

        private IEnumerator ExecuteCurrentTurnCoroutine()
        {
            var gm = GameManager.Instance;
            int targetTurn = gm != null ? gm.currentTurn : -1;
            while (runUntilTurnEnd && !matchEnded && gm != null && gm.isCoachReplayMode && gm.currentTurn == targetTurn && gm.currentPhase == GamePhase.ActionPhase)
            {
                yield return ExecuteSinglePlannedStepCoroutine();
                yield return new WaitForSeconds(fastSpeed ? 0.08f : 0.22f);
            }
            runUntilTurnEnd = false;
            RefreshCoachHUD();
        }

        private IEnumerator ExecuteSinglePlannedStepCoroutine()
        {
            var gm = GameManager.Instance;
            var ui = BattleUIManager.Instance;
            if (gm == null || !gm.isCoachReplayMode || gm.currentPhase != GamePhase.ActionPhase || matchEnded)
                yield break;

            isExecutingStep = true;
            RefreshCoachHUD();

            if (!hasPlannedAction)
            {
                PlanNextDecisionPreview();
            }

            var acting = gm.isPlayerTurn ? gm.humanPlayer : gm.aiPlayer;
            var opp = gm.isPlayerTurn ? gm.aiPlayer : gm.humanPlayer;
            bool actingIsBottom = gm.isPlayerTurn;
            string sideTag = actingIsBottom ? "BOTTOM" : "TOP";
            float animScale = fastSpeed ? 0.50f : 1.0f;

            int act = plannedAction;
            V3MasterFighterBrain.DecodeActionV3(act, out int actType, out int a, out int b, out int c);
            totalStepsExecuted++;

            // 0: End Action Phase -> Execute Combat -> Advance Turn
            if (actType == 0)
            {
                if (ui != null)
                {
                    ui.LogCombatMessage(
                        $"🎬 [T{gm.currentTurn} {sideTag}] Enters Combat & Ends Turn (Mana left: {acting.currentMana}/{acting.power} | Eval {plannedEval:+0.00;-0.00}, {plannedConfPct:0}%).");
                    ui.UpdateUI();
                }

                bool hasAttackers = CombatSystem.Instance != null &&
                                    CombatSystem.Instance.HasAnyLegalAttacker(acting, opp, gm.activeEnvironment);
                if (hasAttackers)
                {
                    gm.currentPhase = GamePhase.CombatPhase;
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCombatStart();
                    bool combatDone = false;
                    yield return CombatSystem.Instance.ExecuteCombatPhaseAnimated(acting, opp, gm.activeEnvironment, () =>
                    {
                        combatDone = true;
                    });
                    while (!combatDone) yield return null;
                }

                gm.CheckGameOver();
                isExecutingStep = false;
                if (gm.currentPhase != GamePhase.GameOver && !matchEnded)
                {
                    gm.EndTurn();
                }
                else
                {
                    RefreshCoachHUD();
                }
                yield break;
            }

            bool executed = false;

            // 1..7: Sacrifice hand[a]
            if (actType == 1)
            {
                if (a >= 0 && a < acting.hand.Count && acting.hand[a] != null && !acting.hasSacrificedThisTurn && acting.denyDrawSacTurns <= 0)
                {
                    var sacCard = acting.hand[a];
                    if (acting.SacrificeCard(sacCard))
                    {
                        executed = true;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                        ui?.ShowCardDetails(sacCard);
                        ui?.LogCombatMessage(
                            $"🎬 [T{gm.currentTurn} {sideTag}] Sacrificed [{sacCard.name}] (+1 Aether/+1 Mana -> {acting.currentMana}/{acting.power} | {plannedConfPct:0}%).",
                            sacCard);
                        ui?.UpdateUI();
                        yield return new WaitForSeconds(0.24f * animScale);
                    }
                }
            }
            // 8..49: Play hand[a] at slot b
            else if (actType == 2)
            {
                if (a >= 0 && a < acting.hand.Count && acting.hand[a] != null)
                {
                    var card = acting.hand[a];
                    int effCost = acting.GetEffectiveCardCost(card);
                    ui?.ShowCardDetails(card);

                    if (card.cardType == CardType.Monster)
                    {
                        if (b >= 0 && b < 6 && acting.slots[b] != null && !acting.slots[b].IsOccupied)
                        {
                            var slotViews = actingIsBottom ? ui?.playerSlotViews : ui?.enemySlotViews;
                            if (ui != null && slotViews != null && b < slotViews.Length && slotViews[b] != null)
                            {
                                yield return ui.AnimateEnemyCardPlayRoutine(card, slotViews[b].transform.position, 0.34f * animScale, 0f, 1.0f);
                            }
                            if (acting.SummonMonster(card, b, gm.currentTurn))
                            {
                                executed = true;
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(card);
                                ui?.LogCombatMessage(
                                    $"🎬 [T{gm.currentTurn} {sideTag}] Summoned [{card.name}] -> Slot {b + 1} (-{effCost}M | {plannedConfPct:0}%).",
                                    card);
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(0.20f * animScale);
                            }
                        }
                    }
                    else if (card.cardType == CardType.Environment)
                    {
                        if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnvironmentTargetWorldPos(), 0.34f * animScale, 0.05f, 0.85f);
                        if (gm.PlayEnvironmentCard(acting, card))
                        {
                            executed = true;
                            ui?.LogCombatMessage($"🎬 [T{gm.currentTurn} {sideTag}] Shifted Arena to [{card.name}] ({plannedConfPct:0}%).", card);
                            ui?.UpdateUI();
                            yield return new WaitForSeconds(0.22f * animScale);
                        }
                    }
                    else if (card.cardType == CardType.Leader)
                    {
                        if (ui != null)
                        {
                            Vector3 pos = actingIsBottom ? ui.GetPlayerLeaderTargetWorldPos() : ui.GetEnemyLeaderTargetWorldPos();
                            yield return ui.AnimateEnemyCardPlayRoutine(card, pos, 0.36f * animScale, 0.05f, 0.90f);
                        }
                        gm.PlayLeaderCard(acting, card);
                        executed = true;
                        ui?.LogCombatMessage($"🎬 [T{gm.currentTurn} {sideTag}] Invoked Leader [{card.name}] ({plannedConfPct:0}%).", card);
                        ui?.UpdateUI();
                        yield return new WaitForSeconds(0.24f * animScale);
                    }
                    else if (card.cardType == CardType.Covenant)
                    {
                        if (gm.PlayCovenantCard(acting, card))
                        {
                            executed = true;
                            ui?.LogCombatMessage($"🎬 [T{gm.currentTurn} {sideTag}] Bound Covenant [{card.name}] ({plannedConfPct:0}%).", card);
                            ui?.UpdateUI();
                            yield return new WaitForSeconds(0.24f * animScale);
                        }
                    }
                    else if (card.cardType == CardType.Spell)
                    {
                        SpellDatabase.NormalizeSpellMetadata(card);
                        int ts = V3MasterFighterBrain.GetTargetSideCodeForSpell(card);
                        SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(card);
                        int priSlot = ts == 0 ? -1 : b;
                        int secSlot = -1;
                        bool priIsAlly = (ts == 1) || (ts == 0 && tmode == SpellTargetMode.Ally);
                        if (tmode == SpellTargetMode.AllyToEmptySlot)
                        {
                            for (int s2 = 0; s2 < 6; s2++)
                            {
                                if (acting.slots[s2] != null && !acting.slots[s2].IsOccupied) { secSlot = s2; break; }
                            }
                        }
                        if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetCenterArenaWorldPos(), 0.34f * animScale, 0.10f, 1.05f);
                        if (gm.CastSpell(acting, opp, card, priSlot, secSlot, priIsAlly))
                        {
                            executed = true;
                            string tgtNote = ts == 2 ? $" -> Enemy Slot {priSlot + 1}" : (ts == 1 ? $" -> Ally Slot {priSlot + 1}" : "");
                            ui?.LogCombatMessage($"🎬 [T{gm.currentTurn} {sideTag}] Cast [{card.name}]{tgtNote} (-{effCost}M | {plannedConfPct:0}%).", card);
                            ui?.UpdateUI();
                            yield return new WaitForSeconds(0.24f * animScale);
                        }
                    }
                }
            }
            // 50..121: Active Skill (casterSlot=a, skillIdx=b, targetSlot=c)
            else if (actType == 3 && CombatSystem.Instance != null)
            {
                var pSlot = (a >= 0 && a < 6) ? acting.slots[a] : null;
                var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                if (m != null && m.IsAlive && m.HasActiveSkillAt(b) && !m.IsActiveSkillUsed(b, acting))
                {
                    string actText = m.actives[b];
                    var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, b);
                    int tSide = (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                        ? V3MasterFighterBrain.GetTargetSideCodeForActive(v2op.kind)
                        : 0;
                    int targetSlot = (tSide == 1 || tSide == 2) ? c : -1;
                    ui?.ShowMonsterDetails(m.data, m, actingIsBottom);

                    if (CombatSystem.Instance.ActivateMonsterAbility(acting, opp, a, b, targetSlot, out string msg))
                    {
                        executed = true;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSkill(m.data);
                        if (ui != null)
                        {
                            ui.NotifyAIMonsterSkillActivated(acting, a, m, b, actText, msg);
                            ui.UpdateUI();
                        }
                        yield return new WaitForSeconds(0.36f * animScale);
                    }
                }
            }
            // 122: Aether Draw
            else if (actType == 4)
            {
                if (acting.TryAetherDraw(out _))
                {
                    executed = true;
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                    ui?.LogCombatMessage(
                        $"🎬 [T{gm.currentTurn} {sideTag}] Aether Draw (-{PlayerState.AetherDrawCost}M -> +1 Card | Mana: {acting.currentMana}/{acting.power} | Hand: {acting.hand.Count}/{acting.maxHandSize} | {plannedConfPct:0}%).");
                    ui?.UpdateUI();
                    yield return new WaitForSeconds(0.22f * animScale);
                }
            }

            if (executed)
            {
                actionsThisTurn++;
            }
            else
            {
                rejectedThisTurn.Add(act);
            }

            gm.CheckGameOver();
            isExecutingStep = false;

            if (gm.currentPhase != GamePhase.GameOver && !matchEnded)
            {
                PlanNextDecisionPreview();
                RefreshCoachHUD();
            }
            else
            {
                RefreshCoachHUD();
            }
        }

        // =========================================================================
        // COACH REPLAY UI CONSTRUCTION (Zero-Overlap AAA English uGUI)
        // =========================================================================
        private void BuildCoachUI(Transform root)
        {
            // 1. Center-Seam AI Brain X-Ray Strip (sits cleanly in the empty corridor between Top & Bottom Armies!)
            var xrayPanel = CreateAnchoredBox(root, "CoachBrainXRayStrip",
                new Color(0.04f, 0.06f, 0.11f, 0.94f),
                new Vector2(0.236f, 0.464f), new Vector2(0.764f, 0.538f), true);
            var xrayOut = xrayPanel.AddComponent<UnityEngine.UI.Outline>();
            xrayOut.effectColor = new Color(0.88f, 0.72f, 0.30f, 0.92f);
            xrayOut.effectDistance = new Vector2(1.5f, 1.5f);

            xrayLine1Text = CreateAnchoredText(xrayPanel.transform, "XRayMainLine",
                "🎬 AI COACH REPLAY READY — Press NEXT STEP [Space] to execute action-by-action",
                14, new Color(1.0f, 0.92f, 0.58f), TextAnchor.MiddleLeft,
                new Vector2(0.015f, 0.50f), new Vector2(0.985f, 0.96f), true);

            xrayLine2Text = CreateAnchoredText(xrayPanel.transform, "XRayAltLine",
                "Both hands are revealed face-up • Click any card in either hand or board to inspect",
                12, new Color(0.74f, 0.90f, 1.0f), TextAnchor.MiddleLeft,
                new Vector2(0.015f, 0.04f), new Vector2(0.985f, 0.50f), false);

            // 2. Bottom-Right Coach Control Deck (replaces unused human Hourglass/Aether buttons cleanly!)
            var deckPanel = CreateAnchoredBox(root, "CoachControlDeck",
                new Color(0.04f, 0.06f, 0.11f, 0.96f),
                new Vector2(0.782f, 0.012f), new Vector2(0.994f, 0.224f), true);
            var deckOut = deckPanel.AddComponent<UnityEngine.UI.Outline>();
            deckOut.effectColor = new Color(0.42f, 0.76f, 0.96f, 0.92f);
            deckOut.effectDistance = new Vector2(1.8f, 1.8f);

            // Row 0: Header + Turn/Step counter
            headerStepText = CreateAnchoredText(deckPanel.transform, "CoachHeader",
                "🎬 AI COACH REPLAY • T1 • Step 0",
                13, new Color(0.96f, 0.86f, 0.52f), TextAnchor.MiddleCenter,
                new Vector2(0.02f, 0.84f), new Vector2(0.98f, 0.98f), true);

            // Row 1: Giant NEXT STEP primary button
            nextStepBtn = CreateAnchoredButton(deckPanel.transform, "BtnCoachNextStep",
                "▶  NEXT STEP   [SPACE]",
                new Color(0.12f, 0.52f, 0.28f, 0.98f), Color.white, 15,
                new Vector2(0.03f, 0.61f), new Vector2(0.97f, 0.82f),
                () => OnNextStepClicked());

            // Row 2: NEXT TURN | AUTO PLAY | SPEED (1x/2x)
            nextTurnBtn = CreateAnchoredButton(deckPanel.transform, "BtnCoachNextTurn",
                "⏭ NEXT TURN",
                new Color(0.16f, 0.36f, 0.62f, 0.98f), Color.white, 12,
                new Vector2(0.03f, 0.43f), new Vector2(0.45f, 0.59f),
                () => OnNextTurnClicked());

            var autoBtn = CreateAnchoredButton(deckPanel.transform, "BtnCoachAuto",
                "⏯ AUTO",
                new Color(0.46f, 0.30f, 0.12f, 0.98f), new Color(1f, 0.95f, 0.82f), 12,
                new Vector2(0.47f, 0.43f), new Vector2(0.76f, 0.59f),
                () => SetAutoPlay(!autoPlayActive));
            autoBtnText = autoBtn.GetComponentInChildren<UnityEngine.UI.Text>();

            var speedBtn = CreateAnchoredButton(deckPanel.transform, "BtnCoachSpeed",
                "1x",
                new Color(0.20f, 0.24f, 0.34f, 0.98f), new Color(0.86f, 0.94f, 1f), 12,
                new Vector2(0.78f, 0.43f), new Vector2(0.97f, 0.59f),
                () => { fastSpeed = !fastSpeed; RefreshCoachHUD(); });
            speedBtnText = speedBtn.GetComponentInChildren<UnityEngine.UI.Text>();

            // Row 3: SAME DEAL | NEW DEAL | FEATURED
            CreateAnchoredButton(deckPanel.transform, "BtnCoachSameDeal",
                "↺ SAME DEAL",
                new Color(0.22f, 0.26f, 0.38f, 0.98f), Color.white, 11,
                new Vector2(0.03f, 0.26f), new Vector2(0.35f, 0.41f),
                () => RestartSameDeal());

            CreateAnchoredButton(deckPanel.transform, "BtnCoachNewDeal",
                "🎲 NEW DEAL",
                new Color(0.20f, 0.34f, 0.44f, 0.98f), Color.white, 11,
                new Vector2(0.37f, 0.26f), new Vector2(0.67f, 0.41f),
                () =>
                {
                    featuredIndex = -1;
                    StartLiveRosterMatch((int)(DateTime.UtcNow.Ticks & 0x7FFFFFFF));
                });

            CreateAnchoredButton(deckPanel.transform, "BtnCoachFeatured",
                "⭐ FEATURED",
                new Color(0.48f, 0.36f, 0.08f, 0.98f), new Color(1f, 0.96f, 0.76f), 11,
                new Vector2(0.69f, 0.26f), new Vector2(0.97f, 0.41f),
                () =>
                {
                    LoadFeaturedReplayLibrary();
                    if (featuredMatches.Count > 0)
                        StartFeaturedMatch(featuredIndex + 1);
                    else
                        BattleUIManager.Instance?.LogCombatMessage("⚠️ No featured_matches.json found yet — starting a fresh live AI match.");
                });

            // Row 4: Deck A ◀▶  |  Deck B ◀▶  |  MENU
            CreateAnchoredButton(deckPanel.transform, "BtnDeckAPrev", "◀",
                new Color(0.16f, 0.22f, 0.32f, 0.98f), Color.white, 11,
                new Vector2(0.03f, 0.04f), new Vector2(0.11f, 0.23f),
                () => CycleDeck(isBottom: true, delta: -1));

            deckALabelText = CreateAnchoredText(deckPanel.transform, "DeckALabel",
                "Bot: Pyro", 10, new Color(0.55f, 0.95f, 0.72f), TextAnchor.MiddleCenter,
                new Vector2(0.11f, 0.04f), new Vector2(0.34f, 0.23f), true);

            CreateAnchoredButton(deckPanel.transform, "BtnDeckANext", "▶",
                new Color(0.16f, 0.22f, 0.32f, 0.98f), Color.white, 11,
                new Vector2(0.34f, 0.04f), new Vector2(0.42f, 0.23f),
                () => CycleDeck(isBottom: true, delta: 1));

            CreateAnchoredButton(deckPanel.transform, "BtnDeckBPrev", "◀",
                new Color(0.16f, 0.22f, 0.32f, 0.98f), Color.white, 11,
                new Vector2(0.44f, 0.04f), new Vector2(0.52f, 0.23f),
                () => CycleDeck(isBottom: false, delta: -1));

            deckBLabelText = CreateAnchoredText(deckPanel.transform, "DeckBLabel",
                "Top: Cryo", 10, new Color(1.0f, 0.68f, 0.45f), TextAnchor.MiddleCenter,
                new Vector2(0.52f, 0.04f), new Vector2(0.75f, 0.23f), true);

            CreateAnchoredButton(deckPanel.transform, "BtnDeckBNext", "▶",
                new Color(0.16f, 0.22f, 0.32f, 0.98f), Color.white, 11,
                new Vector2(0.75f, 0.04f), new Vector2(0.83f, 0.23f),
                () => CycleDeck(isBottom: false, delta: 1));

            CreateAnchoredButton(deckPanel.transform, "BtnCoachMenu", "EXIT",
                new Color(0.48f, 0.14f, 0.16f, 0.98f), Color.white, 11,
                new Vector2(0.85f, 0.04f), new Vector2(0.97f, 0.23f),
                () =>
                {
                    ExitCoachReplayUI();
                    GameManager.Instance?.ExitCoachReplayMode();
                    CardGalleryUIManager.Instance?.ShowMainMenu();
                });
        }

        private void CycleDeck(bool isBottom, int delta)
        {
            if (deckRoster.Count == 0) RefreshDeckRoster();
            if (deckRoster.Count == 0) return;

            if (isBottom)
                deckIndexA = (deckIndexA + delta + deckRoster.Count) % deckRoster.Count;
            else
                deckIndexB = (deckIndexB + delta + deckRoster.Count) % deckRoster.Count;

            featuredIndex = -1;
            StartLiveRosterMatch((int)(DateTime.UtcNow.Ticks & 0x7FFFFFFF));
        }

        private void RefreshDeckLabels()
        {
            string shortA = ShortDeckName(activeNameA);
            string shortB = ShortDeckName(activeNameB);
            if (deckALabelText != null) deckALabelText.text = $"B: {shortA}";
            if (deckBLabelText != null) deckBLabelText.text = $"T: {shortB}";
        }

        private static string ShortDeckName(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return "Deck";
            string s = raw.Replace("[V3]", "").Replace("[Style]", "").Replace("[Elem]", "").Replace("[Tribe]", "").Replace("[Free]", "").Trim();
            if (s.Length > 11) s = s.Substring(0, 11);
            return s;
        }

        private void RefreshCoachHUD()
        {
            var gm = GameManager.Instance;
            int turnNum = gm != null ? gm.currentTurn : 1;
            string side = (gm != null && gm.isPlayerTurn) ? "BOTTOM" : "TOP";

            if (headerStepText != null)
            {
                headerStepText.text = matchEnded
                    ? $"🏁 MATCH OVER • T{turnNum} • {totalStepsExecuted} Steps"
                    : $"🎬 COACH • T{turnNum} ({side}) • Step {totalStepsExecuted}";
            }
            if (xrayLine1Text != null && !string.IsNullOrEmpty(plannedMainLine))
                xrayLine1Text.text = plannedMainLine;
            if (xrayLine2Text != null && !string.IsNullOrEmpty(plannedAltLine))
                xrayLine2Text.text = plannedAltLine;
            if (autoBtnText != null)
                autoBtnText.text = autoPlayActive ? "⏸ PAUSE" : "⏯ AUTO";
            if (speedBtnText != null)
                speedBtnText.text = fastSpeed ? "2x" : "1x";
            if (nextStepBtn != null)
                nextStepBtn.interactable = !isExecutingStep && !matchEnded;
            if (nextTurnBtn != null)
                nextTurnBtn.interactable = !isExecutingStep && !matchEnded;
        }

        private static GameObject CreateAnchoredBox(Transform parent, string name, Color color, Vector2 aMin, Vector2 aMax, bool raycast)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(parent, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = aMin;
            rt.anchorMax = aMax;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            var img = obj.AddComponent<UnityEngine.UI.Image>();
            img.color = color;
            img.raycastTarget = raycast;
            return obj;
        }

        private static UnityEngine.UI.Text CreateAnchoredText(
            Transform parent, string name, string text, int fontSize, Color color, TextAnchor align,
            Vector2 aMin, Vector2 aMax, bool bold)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(parent, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = aMin;
            rt.anchorMax = aMax;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            var txt = obj.AddComponent<UnityEngine.UI.Text>();
            txt.font = GameBootstrapper.GetFont();
            txt.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            txt.text = text;
            txt.fontSize = fontSize;
            txt.color = color;
            txt.alignment = align;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = 8;
            txt.resizeTextMaxSize = fontSize;
            txt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(txt);
            return txt;
        }

        private static UnityEngine.UI.Button CreateAnchoredButton(
            Transform parent, string name, string label, Color bg, Color fg, int fontSize,
            Vector2 aMin, Vector2 aMax, Action onClick)
        {
            var obj = CreateAnchoredBox(parent, name, bg, aMin, aMax, true);
            var outl = obj.AddComponent<UnityEngine.UI.Outline>();
            outl.effectColor = new Color(0.86f, 0.78f, 0.52f, 0.55f);
            outl.effectDistance = new Vector2(1f, 1f);

            var btn = obj.AddComponent<UnityEngine.UI.Button>();
            btn.targetGraphic = obj.GetComponent<UnityEngine.UI.Image>();
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            if (onClick != null) btn.onClick.AddListener(() => onClick());

            CreateAnchoredText(obj.transform, "Label", label, fontSize, fg, TextAnchor.MiddleCenter,
                new Vector2(0.04f, 0.04f), new Vector2(0.96f, 0.96f), true);
            return btn;
        }
    }
}
