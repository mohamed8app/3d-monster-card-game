using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public enum AICombatStyle
    {
        Standard,
        Neural41
    }

    public class AIOpponent : MonoBehaviour
    {
        public PlayerState aiPlayer;
        public PlayerState humanPlayer;
        public AICombatStyle combatStyle = AICombatStyle.Neural41;

        [Header("Arena Lab V3 — Universal Master Fighter (Grandmaster + 5-Tier Ladder)")]
        public bool useV3MasterBrain = true;
        public string v3TierKey = "master_fighter_v3"; // master_fighter_v3 | tier1_novice .. tier5_grandmaster
        private V3MasterFighterBrain activeV3Brain = null;
        public bool IsV3MasterActive => useV3MasterBrain && activeV3Brain != null;

        [Header("Arena Lab V3 — Turn Pacing")]
        public float aiSkillActivationDelaySeconds = 1.05f;
        public float aiSpellCastDelaySeconds = 0.85f;

        [Header("Arena Lab V3 — Execution Diagnostics (P0-B2)")]
        public int lastTurnExecutedActions { get; private set; } = 0;
        public int lastTurnFailedExecutions { get; private set; } = 0;
        public readonly List<string> lastTurnFailureMessages = new List<string>();
#if UNITY_EDITOR || DEVELOPMENT_BUILD || P0B3_TEST_HOOKS
        internal Func<int, string> testActionRejector = null;
#endif

        internal void RecordFailedMasterStep(int actionId, string reason)
        {
            lastTurnFailedExecutions++;
            string msg = $"❌ [V3 Master Execution Rejected] Action #{actionId}: {(string.IsNullOrEmpty(reason) ? "Execution returned false" : reason)}";
            lastTurnFailureMessages.Add(msg);
            Debug.LogError(msg);
            MonsterCardGame.UI.BattleUIManager.Instance?.LogCombatMessage(msg);
        }

        [Header("Legacy V2 Neural Brain Fallback")]
        public bool useNeuralBrain = true;
        public string activeModelId = "style_pyro";
        public string activeModelDisplayName = "[Style] Pyro";
        private V2NeuralBrain activeNeuralBrain = null;

        public void SetV3DifficultyTier(string tierKey)
        {
            v3TierKey = string.IsNullOrEmpty(tierKey) ? "master_fighter_v3" : tierKey;
            activeV3Brain = useV3MasterBrain ? V3MasterFighterBrain.Load(v3TierKey) : null;
        }

        public void SetNeuralModel(string modelId, string displayName)
        {
            activeModelId = string.IsNullOrEmpty(modelId) ? "free_01" : modelId;
            activeModelDisplayName = string.IsNullOrEmpty(displayName) ? activeModelId : displayName;
            if (useV3MasterBrain)
            {
                activeV3Brain = V3MasterFighterBrain.Load(v3TierKey);
                if (activeV3Brain != null)
                {
                    Debug.Log($"🏆 [V3 Master Fighter] Loaded '{activeV3Brain.TierKey}' (123 explicit actions) for deck '{activeModelDisplayName}'.");
                    return;
                }
            }
            activeNeuralBrain = V2NeuralBrain.LoadForModel(activeModelId, forceLiveReload: true);
        }

        public void PlayTurn(int currentTurn, EnvironmentCardData activeEnv, Action onTurnFinished)
        {
            if (!aiPlayer.IsAlive) return;
            StartCoroutine(PlayTurnCoroutine(currentTurn, activeEnv, onTurnFinished));
        }

        private IEnumerator PlayTurnCoroutine(int currentTurn, EnvironmentCardData activeEnv, Action onTurnFinished)
        {
            if (useV3MasterBrain && activeV3Brain == null)
            {
                activeV3Brain = V3MasterFighterBrain.Load(v3TierKey);
            }

            if (useV3MasterBrain && activeV3Brain != null && GameManager.Instance != null)
            {
                yield return PlayV3MasterTurnCoroutine(currentTurn, activeEnv, onTurnFinished);
                yield break;
            }

            if (useNeuralBrain && activeNeuralBrain == null && !string.IsNullOrEmpty(activeModelId))
            {
                activeNeuralBrain = V2NeuralBrain.LoadForModel(activeModelId);
            }

            if (useNeuralBrain && activeNeuralBrain != null && GameManager.Instance != null)
            {
                yield return PlayNeuralTurnCoroutine(currentTurn, activeEnv, onTurnFinished);
                yield break;
            }

            string brainName = string.IsNullOrEmpty(activeModelDisplayName) ? "Arena_Lab_V2 AI" : activeModelDisplayName;
            Debug.Log($"🤖 [{brainName}] fallback heuristic turn...");
            yield return new WaitForSeconds(0.55f);

            // 1. Tactical Sacrifice (+1 Power & +1 Mana) with smooth card flight from hand to Enemy Power bar
            yield return DecideSacrificeCoroutine();

            // 2. Activate Environment Weather with visible flip & flight to Shared Environment Slot
            yield return DecideEnvironmentCoroutine();

            // 2.5 Summon Commander Spirit Medallion onto the Enemy Spirit Altar (empowers turn & army)
            yield return DecideCommanderSpiritCoroutine();
            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;

            // 3. Cast Tactical Spells step-by-step with flip & flight into the arena
            yield return DecideSpellsCoroutine();
            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;

            // 4. Field Summons step-by-step: each card flies visibly from Enemy Hand to its Battle Slot
            yield return DecideSummonsCoroutine(currentTurn);
            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;

            // 5. Execute Active Skills step-by-step with live Mana/Power UI refresh
            if (CombatSystem.Instance != null)
            {
                yield return CombatSystem.Instance.ExecuteActiveSkillsAnimated(aiPlayer, humanPlayer);
            }
            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;
            // 5.5 Fallback Aether Draw: spend 2 spare Mana for +1 Card when hand is running low
            if (aiPlayer.CanAetherDraw(out _) && aiPlayer.hand.Count <= 4)
            {
                if (aiPlayer.TryAetherDraw(out _))
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                    if (MonsterCardGame.UI.BattleUIManager.Instance != null)
                    {
                        MonsterCardGame.UI.BattleUIManager.Instance.LogCombatMessage($"✨ Enemy channeled Aether Well (-{PlayerState.AetherDrawCost} Mana -> +1 Card | Mana: {aiPlayer.currentMana}, Aether: {aiPlayer.power}).");
                        MonsterCardGame.UI.BattleUIManager.Instance.UpdateUI();
                    }
                    yield return new WaitForSeconds(0.28f);
                }
            }
            if (MonsterCardGame.UI.BattleUIManager.Instance != null) MonsterCardGame.UI.BattleUIManager.Instance.UpdateUI();
            yield return new WaitForSeconds(0.35f);

            // 6. Execute Animated Combat Phase (respects Covenant normal-attack & face-attack bans)
            if (CombatSystem.Instance != null && CombatSystem.Instance.HasAnyLegalAttacker(aiPlayer, humanPlayer, GameManager.Instance.activeEnvironment))
                yield return CombatSystem.Instance.ExecuteCombatPhaseAnimated(aiPlayer, humanPlayer, GameManager.Instance.activeEnvironment, onTurnFinished);
            else
                onTurnFinished?.Invoke();
        }

        /// <summary>
        /// Drives the AI's entire Action Phase using the graduated Arena Lab V3 Universal Master Fighter
        /// (3-Layer Pre-LN Transformer, 123 explicit-target actions, zero-leakage observation).
        /// </summary>
        private IEnumerator PlayV3MasterTurnCoroutine(int currentTurn, EnvironmentCardData activeEnv, Action onTurnFinished)
        {
            var gm = GameManager.Instance;
            var ui = MonsterCardGame.UI.BattleUIManager.Instance;
            string tierLabel = activeV3Brain != null ? activeV3Brain.TierKey : "master_fighter_v3";
            string modelLabel = $"V3 Apex Mythic ({tierLabel})";

            Debug.Log($"🏆 [{modelLabel}] thinking on Turn {currentTurn} (123 explicit actions)...");
            yield return new WaitForSeconds(0.42f);

            int maxSteps = 24;
            int maxFailedRetries = 4;
            int successfulSteps = 0;
            int failedRetries = 0;
            lastTurnExecutedActions = 0;
            lastTurnFailedExecutions = 0;
            lastTurnFailureMessages.Clear();
            var rejectedThisTurn = new HashSet<int>();

            while (successfulSteps < maxSteps)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive || gm.currentPhase == GamePhase.GameOver)
                    yield break;

                bool[] mask123 = V3MasterFighterBrain.BuildLegalActionMask123(aiPlayer, humanPlayer, gm, successfulSteps);
                foreach (int badAct in rejectedThisTurn)
                {
                    if (badAct > 0 && badAct < mask123.Length) mask123[badAct] = false;
                }

                int act = activeV3Brain.SelectAction(
                    aiPlayer, humanPlayer, mask123,
                    out float valEst, out float lethalProb, out float confPct, successfulSteps
                );
                V3MasterFighterBrain.DecodeActionV3(act, out int actType, out int a, out int b, out int c);

                if (actType == 0)
                {
                    if (successfulSteps == 0 && ui != null)
                        ui.LogCombatMessage($"🏆 [{modelLabel}] holds resources & enters Combat (Eval: {valEst:+0.00;-0.00} | Lethal: {lethalProb * 100f:0}% | {confPct:0}%).");
                    break;
                }

                bool executed = false;
                string failReason = string.Empty;

#if UNITY_EDITOR || DEVELOPMENT_BUILD || P0B3_TEST_HOOKS
                if (testActionRejector != null)
                {
                    string injectedFail = testActionRejector(act);
                    if (!string.IsNullOrEmpty(injectedFail))
                    {
                        failReason = injectedFail;
                        RecordFailedMasterStep(act, failReason);
                        rejectedThisTurn.Add(act);
                        failedRetries++;
                        if (failedRetries >= maxFailedRetries)
                        {
                            Debug.LogError($"❌ [{modelLabel}] reached maxFailedRetries ({maxFailedRetries}) — ending Action Phase cleanly.");
                            break;
                        }
                        continue;
                    }
                }
#endif

                // 1..7: Sacrifice hand[a]
                if (actType == 1)
                {
                    int h = a;
                    if (h < aiPlayer.hand.Count && aiPlayer.hand[h] != null && !aiPlayer.hasSacrificedThisTurn && aiPlayer.denyDrawSacTurns <= 0)
                    {
                        var sacCard = aiPlayer.hand[h];
                        if (ui != null) yield return ui.AnimateEnemyCardSacrificeRoutine();
                        if (aiPlayer.SacrificeCard(sacCard))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                            if (ui != null)
                            {
                                ui.LogCombatMessage($"🏆 [{modelLabel}] sacrificed a card (+1 Aether / +1 Mana -> {aiPlayer.currentMana}/{aiPlayer.power} | Eval {valEst:+0.00;-0.00}, {confPct:0}%).");
                                ui.UpdateUI();
                            }
                            yield return new WaitForSeconds(0.32f);
                        }
                        else failReason = $"SacrificeCard rejected [{sacCard.name}]";
                    }
                    else failReason = $"Sacrifice precondition failed at hand index {h}";
                }
                // 8..49: Play hand[a] at explicit slot b
                else if (actType == 2)
                {
                    int h = a;
                    int slot = b;
                    if (h < aiPlayer.hand.Count && aiPlayer.hand[h] != null)
                    {
                        var card = aiPlayer.hand[h];
                        if (card.cardType == CardType.Monster)
                        {
                            if (slot >= 0 && slot < 6 && aiPlayer.slots[slot] != null && !aiPlayer.slots[slot].IsOccupied)
                            {
                                if (ui != null && ui.enemySlotViews != null && slot < ui.enemySlotViews.Length && ui.enemySlotViews[slot] != null)
                                    yield return ui.AnimateEnemyCardPlayRoutine(card, ui.enemySlotViews[slot].transform.position, 0.48f, 0f, ui.enemySlotViews[slot].transform.localScale.x);

                                int effCost = aiPlayer.GetEffectiveCardCost(card);
                                if (aiPlayer.SummonMonster(card, slot, currentTurn))
                                {
                                    executed = true;
                                    MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(card);
                                    if (ui != null)
                                    {
                                        ui.LogCombatMessage($"🏆 [{modelLabel}] summoned [{card.name}] in Slot {slot + 1} (-{effCost} Mana | {confPct:0}%).", card);
                                        ui.UpdateUI();
                                        if (ui.enemySlotViews != null && slot < ui.enemySlotViews.Length && ui.enemySlotViews[slot] != null)
                                            ui.StartCoroutine(MonsterCardGame.UI.BattleAnimations.AnimateCardSettle(ui.enemySlotViews[slot].transform, 0.16f));
                                    }
                                    yield return new WaitForSeconds(0.28f);
                                }
                                else failReason = $"SummonMonster failed for [{card.name}] at slot {slot}";
                            }
                            else failReason = $"Monster slot {slot} occupied or invalid";
                        }
                        else if (card.cardType == CardType.Environment)
                        {
                            if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnvironmentTargetWorldPos(), 0.48f, 0.08f, 0.85f);
                            if (gm.PlayEnvironmentCard(aiPlayer, card))
                            {
                                executed = true;
                                if (ui != null)
                                {
                                    ui.LogCombatMessage($"🏆 [{modelLabel}] shifted Arena to [{card.name}] ({confPct:0}%).", card);
                                    ui.UpdateUI();
                                }
                                yield return new WaitForSeconds(0.32f);
                            }
                            else failReason = $"PlayEnvironmentCard rejected [{card.name}]";
                        }
                        else if (card.cardType == CardType.Leader)
                        {
                            if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnemyLeaderTargetWorldPos(), 0.50f, 0.08f, 0.90f);
                            gm.PlayLeaderCard(aiPlayer, card);
                            executed = true;
                            if (ui != null)
                            {
                                ui.LogCombatMessage($"🏆 [{modelLabel}] invoked Leader Spirit [{card.name}] ({confPct:0}%).", card);
                                ui.UpdateUI();
                            }
                            yield return new WaitForSeconds(0.34f);
                        }
                        else if (card.cardType == CardType.Covenant)
                        {
                            if (gm.PlayCovenantCard(aiPlayer, card))
                            {
                                executed = true;
                                if (ui != null) ui.UpdateUI();
                                yield return new WaitForSeconds(0.34f);
                            }
                            else failReason = $"PlayCovenantCard rejected [{card.name}]";
                        }
                        else if (card.cardType == CardType.Spell)
                        {
                            SpellDatabase.NormalizeSpellMetadata(card);
                            int ts = V3MasterFighterBrain.GetTargetSideCodeForSpell(card);
                            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(card);
                            int priSlot = ts == 0 ? -1 : slot;
                            int secSlot = -1;
                            bool priIsAlly = (ts == 1) || (ts == 0 && tmode == SpellTargetMode.Ally);
                            if (ts == 0 && (tmode == SpellTargetMode.Any || tmode == SpellTargetMode.AllyToEmptySlot))
                            {
                                PickTargetsForSpell(card, out priSlot, out secSlot, out priIsAlly);
                            }
                            else if (tmode == SpellTargetMode.AllyToEmptySlot)
                            {
                                for (int s2 = 0; s2 < 6; s2++)
                                {
                                    if (aiPlayer.slots != null && s2 < aiPlayer.slots.Length && aiPlayer.slots[s2] != null && !aiPlayer.slots[s2].IsOccupied)
                                    {
                                        secSlot = s2;
                                        break;
                                    }
                                }
                            }
                            // Enemy spell card reveal is handled once inside ShowSpellBanner (no duplicate flight).
                            if (gm.CastSpell(aiPlayer, humanPlayer, card, priSlot, secSlot, priIsAlly))
                            {
                                executed = true;
                                if (ui != null)
                                {
                                    string tgtNote = ts == 2 ? $" -> Enemy Slot {priSlot + 1}" : (ts == 1 ? $" -> Ally Slot {priSlot + 1}" : "");
                                    ui.LogCombatMessage($"🏆 [{modelLabel}] cast [{card.name}]{tgtNote} ({confPct:0}%).", card);
                                    ui.UpdateUI();
                                }
                                yield return new WaitForSeconds(aiSpellCastDelaySeconds);
                            }
                            else failReason = $"CastSpell rejected [{card.name}] (targetSlot={priSlot})";
                        }
                    }
                    else failReason = $"Invalid hand index {h}";
                }
                // 50..121: Active skill (casterSlot=a, skillIdx=b) targeting explicit slot c
                else if (actType == 3 && CombatSystem.Instance != null)
                {
                    int casterSlot = a;
                    int skillIdx = b;
                    int explicitTarget = c;
                    var pSlot = (casterSlot >= 0 && casterSlot < 6) ? aiPlayer.slots[casterSlot] : null;
                    var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                    if (m != null && m.IsAlive && m.HasActiveSkillAt(skillIdx) && !m.IsActiveSkillUsed(skillIdx, aiPlayer))
                    {
                        string actText = m.actives[skillIdx];
                        var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIdx);
                        int tSide = (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                            ? V3MasterFighterBrain.GetTargetSideCodeForActive(v2op.kind)
                            : 0;
                        int targetSlot = (tSide == 1 || tSide == 2)
                            ? explicitTarget
                            : -1;

                        if (CombatSystem.Instance.ActivateMonsterAbility(aiPlayer, humanPlayer, casterSlot, skillIdx, targetSlot, out string msg))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSkill(m.data);
                            if (ui != null)
                            {
                                ui.NotifyAIMonsterSkillActivated(aiPlayer, casterSlot, m, skillIdx, actText, msg);
                                ui.UpdateUI();
                            }
                            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive)
                            {
                                gm.CheckGameOver();
                                yield break;
                            }
                            yield return new WaitForSeconds(aiSkillActivationDelaySeconds);
                        }
                        else failReason = msg;
                    }
                    else failReason = $"Monster or skill unavailable at slot {casterSlot}, skill {skillIdx}";
                }
                // 122: Aether Well Extra Draw (2 Mana -> +1 Card)
                else if (actType == 4)
                {
                    if (aiPlayer.TryAetherDraw(out string aeReason))
                    {
                        executed = true;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                        if (ui != null)
                        {
                            ui.LogCombatMessage($"🏆 [{modelLabel}] channeled Aether Well (-{PlayerState.AetherDrawCost} Mana -> +1 Card | Mana: {aiPlayer.currentMana}/{aiPlayer.power} | {confPct:0}%).");
                            ui.UpdateUI();
                        }
                        yield return new WaitForSeconds(0.30f);
                    }
                    else failReason = aeReason;
                }

                if (executed)
                {
                    successfulSteps++;
                    lastTurnExecutedActions = successfulSteps;
                }
                else
                {
                    RecordFailedMasterStep(act, failReason);
                    rejectedThisTurn.Add(act);
                    failedRetries++;
                    if (failedRetries >= maxFailedRetries)
                    {
                        Debug.LogError($"❌ [{modelLabel}] reached maxFailedRetries ({maxFailedRetries}) — ending Action Phase cleanly.");
                        break;
                    }
                }
            }

            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive || gm.currentPhase == GamePhase.GameOver)
                yield break;

            if (ui != null) ui.UpdateUI();
            yield return new WaitForSeconds(0.30f);

            // Execute Animated Combat Phase
            yield return CombatSystem.Instance.ExecuteCombatPhaseAnimated(aiPlayer, humanPlayer, gm.activeEnvironment, onTurnFinished);
        }

        /// <summary>
        /// Executes a SINGLE synchronous action for a Duo seat (used by AI Partner A2 so it plays
        /// concurrently with the human player via single-frame atomic seat swaps, never flickering the human hand UI).
        /// </summary>
        public bool ExecuteOneDuoSeatActionImmediate(
            PlayerState acting,
            PlayerState opp,
            string seatLabel,
            int currentTurn,
            HashSet<int> rejectedThisTurn,
            int successfulSteps,
            out int summonedSlot,
            out bool shouldEndSeatTurn,
            out float recommendedDelay)
        {
            summonedSlot = -1;
            shouldEndSeatTurn = false;
            recommendedDelay = 1.15f;

            var gm = GameManager.Instance;
            var ui = MonsterCardGame.UI.BattleUIManager.Instance;
            if (gm == null || acting == null || opp == null || !acting.IsAlive || !opp.IsAlive || gm.currentPhase == GamePhase.GameOver)
            {
                shouldEndSeatTurn = true;
                return false;
            }

            if (useV3MasterBrain && activeV3Brain == null)
                activeV3Brain = V3MasterFighterBrain.Load(v3TierKey);

            if (activeV3Brain == null)
            {
                // Simple fallback if V3 brain is unavailable
                if (!acting.hasSacrificedThisTurn && acting.hand.Count > 0)
                {
                    var sac = acting.hand[acting.hand.Count - 1];
                    if (acting.SacrificeCard(sac))
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                        ui?.LogCombatMessage($"🤝 [{seatLabel}] sacrificed a card (+1 Aether -> {acting.currentMana}/{acting.power}).");
                        return true;
                    }
                }
                for (int hi = acting.hand.Count - 1; hi >= 0; hi--)
                {
                    var handCard = acting.hand[hi];
                    if (handCard == null || handCard.cardType != CardType.Monster) continue;
                    if (acting.GetEffectiveCardCost(handCard) > acting.currentMana) continue;
                    for (int sl = 0; sl < 6; sl++)
                    {
                        if (acting.slots[sl] != null && !acting.slots[sl].IsOccupied &&
                            (DuoModeManager.Instance == null || DuoModeManager.Instance.CanCurrentSeatSummonInSlot(acting, sl, out _)))
                        {
                            if (acting.SummonMonster(handCard, sl, currentTurn))
                            {
                                summonedSlot = sl;
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(handCard);
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] summoned [{handCard.name}] in Slot {sl + 1}.", handCard);
                                return true;
                            }
                        }
                    }
                }
                shouldEndSeatTurn = true;
                return false;
            }

            bool[] mask123 = V3MasterFighterBrain.BuildLegalActionMask123(acting, opp, gm, successfulSteps);
            if (rejectedThisTurn != null)
            {
                foreach (int badAct in rejectedThisTurn)
                    if (badAct > 0 && badAct < mask123.Length) mask123[badAct] = false;
            }

            int act = activeV3Brain.SelectAction(
                acting, opp, mask123,
                out float valEst, out float lethalProb, out float confPct, successfulSteps
            );
            V3MasterFighterBrain.DecodeActionV3(act, out int actType, out int a, out int b, out int c);

            if (actType == 0)
            {
                shouldEndSeatTurn = true;
                return false;
            }

            bool executed = false;

            if (actType == 1)
            {
                int h = a;
                if (h < acting.hand.Count && acting.hand[h] != null && !acting.hasSacrificedThisTurn && acting.denyDrawSacTurns <= 0)
                {
                    var sacCard = acting.hand[h];
                    if (acting.SacrificeCard(sacCard))
                    {
                        executed = true;
                        recommendedDelay = 1.05f;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                        ui?.LogCombatMessage($"🤝 [{seatLabel}] sacrificed a card (+1 Aether -> {acting.currentMana}/{acting.power}).");
                    }
                }
            }
            else if (actType == 2)
            {
                int h = a;
                int slot = b;
                if (h < acting.hand.Count && acting.hand[h] != null)
                {
                    var card = acting.hand[h];
                    if (card.cardType == CardType.Monster)
                    {
                        if (slot >= 0 && slot < 6 && acting.slots[slot] != null && !acting.slots[slot].IsOccupied)
                        {
                            int effCost = acting.GetEffectiveCardCost(card);
                            if (acting.SummonMonster(card, slot, currentTurn))
                            {
                                executed = true;
                                summonedSlot = slot;
                                recommendedDelay = 1.35f;
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(card);
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] summoned [{card.name}] in Slot {slot + 1} (-{effCost}💧).", card);
                            }
                        }
                    }
                    else if (card.cardType == CardType.Environment)
                    {
                        if (gm.PlayEnvironmentCard(acting, card))
                        {
                            executed = true;
                            recommendedDelay = 1.55f;
                            ui?.LogCombatMessage($"🤝 [{seatLabel}] shifted Arena to [{card.name}].", card);
                        }
                    }
                    else if (card.cardType == CardType.Leader)
                    {
                        if (gm.PlayLeaderCard(acting, card))
                        {
                            executed = true;
                            recommendedDelay = 1.55f;
                            ui?.LogCombatMessage($"🤝 [{seatLabel}] invoked Leader [{card.name}].", card);
                        }
                    }
                    else if (card.cardType == CardType.Covenant)
                    {
                        if (gm.PlayCovenantCard(acting, card))
                        {
                            executed = true;
                            recommendedDelay = 1.65f;
                        }
                    }
                    else if (card.cardType == CardType.Spell)
                    {
                        SpellDatabase.NormalizeSpellMetadata(card);
                        int ts = V3MasterFighterBrain.GetTargetSideCodeForSpell(card);
                        SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(card);
                        int priSlot = ts == 0 ? -1 : slot;
                        int secSlot = -1;
                        bool priIsAlly = (ts == 1) || (ts == 0 && tmode == SpellTargetMode.Ally);
                        if (tmode == SpellTargetMode.AllyToEmptySlot)
                        {
                            for (int s2 = 0; s2 < 6; s2++)
                            {
                                if (acting.slots != null && s2 < acting.slots.Length && acting.slots[s2] != null && !acting.slots[s2].IsOccupied)
                                {
                                    secSlot = s2;
                                    break;
                                }
                            }
                        }
                        if (gm.CastSpell(acting, opp, card, priSlot, secSlot, priIsAlly))
                        {
                            executed = true;
                            recommendedDelay = 1.75f;
                            ui?.LogCombatMessage($"🤝 [{seatLabel}] cast [{card.name}].", card);
                            ui?.ShowBanner($"🤝 PARTNER CAST: {card.name}", new Color(0.42f, 0.84f, 1.0f), 1.15f);
                        }
                    }
                }
            }
            else if (actType == 3 && CombatSystem.Instance != null)
            {
                int casterSlot = a;
                int skillIdx = b;
                int explicitTarget = c;
                var pSlot = (casterSlot >= 0 && casterSlot < 6) ? acting.slots[casterSlot] : null;
                var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                if (m != null && m.IsAlive && m.HasActiveSkillAt(skillIdx) && !m.IsActiveSkillUsed(skillIdx, acting))
                {
                    string actText = m.actives[skillIdx];
                    var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIdx);
                    int tSide = (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                        ? V3MasterFighterBrain.GetTargetSideCodeForActive(v2op.kind)
                        : 0;
                    int targetSlot = (tSide == 1 || tSide == 2) ? explicitTarget : -1;

                    if (CombatSystem.Instance.ActivateMonsterAbility(acting, opp, casterSlot, skillIdx, targetSlot, out string msg))
                    {
                        executed = true;
                        recommendedDelay = 1.65f;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSkill(m.data);
                        ui?.NotifyAIMonsterSkillActivated(acting, casterSlot, m, skillIdx, actText, msg);
                    }
                }
            }
            else if (actType == 4)
            {
                if (acting.TryAetherDraw(out _))
                {
                    executed = true;
                    recommendedDelay = 1.05f;
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                    ui?.LogCombatMessage($"🤝 [{seatLabel}] channeled Aether Well (-2💧 -> +1 Card).");
                }
            }

            if (!executed && rejectedThisTurn != null)
            {
                rejectedThisTurn.Add(act);
            }
            return executed;
        }

        /// <summary>
        /// 2v2 Duo Mode: Executes ONLY the Action Phase for a single Duo Seat (AI Partner A2, Enemy B1, or Enemy B2)
        /// using MasterFighterV3 Zero-Shot with Duo slot ownership masking, without triggering Combat.
        /// </summary>
        public IEnumerator PlayDuoSeatActionsOnlyCoroutine(
            PlayerState acting,
            PlayerState opp,
            string seatLabel,
            bool isAllySide,
            int currentTurn)
        {
            var gm = GameManager.Instance;
            var ui = MonsterCardGame.UI.BattleUIManager.Instance;
            if (gm == null || acting == null || opp == null) yield break;

            if (useV3MasterBrain && activeV3Brain == null)
                activeV3Brain = V3MasterFighterBrain.Load(v3TierKey);

            yield return new WaitForSeconds(0.80f);

            if (activeV3Brain == null)
            {
                // Lightweight fallback if V3 brain asset is missing: sacrifice 1 card + summon affordable monster in owned slots
                if (!acting.hasSacrificedThisTurn && acting.hand.Count > 0)
                {
                    var sac = acting.hand[acting.hand.Count - 1];
                    if (acting.SacrificeCard(sac))
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                        ui?.LogCombatMessage($"🤝 [{seatLabel}] sacrificed a card (+1 Aether -> {acting.currentMana}/{acting.power}).");
                        ui?.UpdateUI();
                        yield return new WaitForSeconds(0.22f);
                    }
                }
                for (int hi = acting.hand.Count - 1; hi >= 0; hi--)
                {
                    var c = acting.hand[hi];
                    if (c == null || c.cardType != CardType.Monster) continue;
                    if (acting.GetEffectiveCardCost(c) > acting.currentMana) continue;
                    for (int sl = 0; sl < 6; sl++)
                    {
                        if (acting.slots[sl] != null && !acting.slots[sl].IsOccupied &&
                            (DuoModeManager.Instance == null || DuoModeManager.Instance.CanCurrentSeatSummonInSlot(acting, sl, out _)))
                        {
                            if (acting.SummonMonster(c, sl, currentTurn))
                            {
                                MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(c);
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] summoned [{c.name}] in Slot {sl + 1}.", c);
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(0.24f);
                                break;
                            }
                        }
                    }
                }
                yield break;
            }

            int maxSteps = 16;
            int maxFailedRetries = 4;
            int successfulSteps = 0;
            int failedRetries = 0;
            var rejectedThisTurn = new HashSet<int>();
            var targetSlots = isAllySide ? (ui != null ? ui.playerSlotViews : null) : (ui != null ? ui.enemySlotViews : null);

            while (successfulSteps < maxSteps)
            {
                if (!acting.IsAlive || !opp.IsAlive || gm.currentPhase == GamePhase.GameOver)
                    yield break;

                bool[] mask123 = V3MasterFighterBrain.BuildLegalActionMask123(acting, opp, gm, successfulSteps);
                foreach (int badAct in rejectedThisTurn)
                    if (badAct > 0 && badAct < mask123.Length) mask123[badAct] = false;

                int act = activeV3Brain.SelectAction(
                    acting, opp, mask123,
                    out float valEst, out float lethalProb, out float confPct, successfulSteps
                );
                V3MasterFighterBrain.DecodeActionV3(act, out int actType, out int a, out int b, out int c);

                if (actType == 0) break;

                bool executed = false;

                if (actType == 1)
                {
                    int h = a;
                    if (h < acting.hand.Count && acting.hand[h] != null && !acting.hasSacrificedThisTurn && acting.denyDrawSacTurns <= 0)
                    {
                        var sacCard = acting.hand[h];
                        if (!isAllySide && ui != null) yield return ui.AnimateEnemyCardSacrificeRoutine();
                        if (acting.SacrificeCard(sacCard))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                            ui?.LogCombatMessage($"🤝 [{seatLabel}] sacrificed a card (+1 Aether -> {acting.currentMana}/{acting.power}).");
                            ui?.UpdateUI();
                            yield return new WaitForSeconds(0.85f);
                        }
                    }
                }
                else if (actType == 2)
                {
                    int h = a;
                    int slot = b;
                    if (h < acting.hand.Count && acting.hand[h] != null)
                    {
                        var card = acting.hand[h];
                        if (card.cardType == CardType.Monster)
                        {
                            if (slot >= 0 && slot < 6 && acting.slots[slot] != null && !acting.slots[slot].IsOccupied)
                            {
                                if (!isAllySide && ui != null && targetSlots != null && slot < targetSlots.Length && targetSlots[slot] != null)
                                    yield return ui.AnimateEnemyCardPlayRoutine(card, targetSlots[slot].transform.position, 0.48f, 0f, targetSlots[slot].transform.localScale.x);

                                int effCost = acting.GetEffectiveCardCost(card);
                                if (acting.SummonMonster(card, slot, currentTurn))
                                {
                                    executed = true;
                                    MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(card);
                                    if (ui != null)
                                    {
                                        ui.LogCombatMessage($"🤝 [{seatLabel}] summoned [{card.name}] in Slot {slot + 1} (-{effCost}💧).", card);
                                        ui.UpdateUI();
                                        if (targetSlots != null && slot < targetSlots.Length && targetSlots[slot] != null)
                                            ui.StartCoroutine(MonsterCardGame.UI.BattleAnimations.AnimateCardSettle(targetSlots[slot].transform, 0.16f));
                                    }
                                    yield return new WaitForSeconds(0.85f);
                                }
                            }
                        }
                        else if (card.cardType == CardType.Environment)
                        {
                            if (!isAllySide && ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnvironmentTargetWorldPos(), 0.48f, 0.08f, 0.85f);
                            if (gm.PlayEnvironmentCard(acting, card))
                            {
                                executed = true;
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] shifted Arena to [{card.name}].", card);
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(1.10f);
                            }
                        }
                        else if (card.cardType == CardType.Leader)
                        {
                            if (!isAllySide && ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnemyLeaderTargetWorldPos(), 0.50f, 0.08f, 0.90f);
                            if (gm.PlayLeaderCard(acting, card))
                            {
                                executed = true;
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] invoked Leader [{card.name}].", card);
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(1.10f);
                            }
                        }
                        else if (card.cardType == CardType.Covenant)
                        {
                            if (gm.PlayCovenantCard(acting, card))
                            {
                                executed = true;
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(1.20f);
                            }
                        }
                        else if (card.cardType == CardType.Spell)
                        {
                            SpellDatabase.NormalizeSpellMetadata(card);
                            int ts = V3MasterFighterBrain.GetTargetSideCodeForSpell(card);
                            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(card);
                            int priSlot = ts == 0 ? -1 : slot;
                            int secSlot = -1;
                            bool priIsAlly = (ts == 1) || (ts == 0 && tmode == SpellTargetMode.Ally);
                            if (tmode == SpellTargetMode.AllyToEmptySlot)
                            {
                                for (int s2 = 0; s2 < 6; s2++)
                                {
                                    if (acting.slots != null && s2 < acting.slots.Length && acting.slots[s2] != null && !acting.slots[s2].IsOccupied)
                                    {
                                        secSlot = s2;
                                        break;
                                    }
                                }
                            }
                            // Enemy spell card reveal is handled once inside ShowSpellBanner (no duplicate flight).
                            if (gm.CastSpell(acting, opp, card, priSlot, secSlot, priIsAlly))
                            {
                                executed = true;
                                ui?.LogCombatMessage($"🤝 [{seatLabel}] cast [{card.name}].", card);
                                ui?.UpdateUI();
                                yield return new WaitForSeconds(1.15f);
                            }
                        }
                    }
                }
                else if (actType == 3 && CombatSystem.Instance != null)
                {
                    int casterSlot = a;
                    int skillIdx = b;
                    int explicitTarget = c;
                    var pSlot = (casterSlot >= 0 && casterSlot < 6) ? acting.slots[casterSlot] : null;
                    var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                    if (m != null && m.IsAlive && m.HasActiveSkillAt(skillIdx) && !m.IsActiveSkillUsed(skillIdx, acting))
                    {
                        string actText = m.actives[skillIdx];
                        var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIdx);
                        int tSide = (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                            ? V3MasterFighterBrain.GetTargetSideCodeForActive(v2op.kind)
                            : 0;
                        int targetSlot = (tSide == 1 || tSide == 2) ? explicitTarget : -1;

                        if (CombatSystem.Instance.ActivateMonsterAbility(acting, opp, casterSlot, skillIdx, targetSlot, out string msg))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSkill(m.data);
                            if (ui != null)
                            {
                                ui.NotifyAIMonsterSkillActivated(acting, casterSlot, m, skillIdx, actText, msg);
                                ui.UpdateUI();
                            }
                            if (!acting.IsAlive || !opp.IsAlive)
                            {
                                gm.CheckGameOver();
                                yield break;
                            }
                            yield return new WaitForSeconds(1.35f);
                        }
                    }
                }
                else if (actType == 4)
                {
                    if (acting.TryAetherDraw(out _))
                    {
                        executed = true;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                        ui?.LogCombatMessage($"🤝 [{seatLabel}] channeled Aether Well (-2💧 -> +1 Card).");
                        ui?.UpdateUI();
                        yield return new WaitForSeconds(0.85f);
                    }
                }

                if (executed)
                {
                    successfulSteps++;
                }
                else
                {
                    rejectedThisTurn.Add(act);
                    failedRetries++;
                    if (failedRetries >= maxFailedRetries) break;
                }
            }
        }

        /// <summary>
        /// Drives the AI's entire Action Phase using the exact trained PyTorch FighterNet
        /// (OBS_DIM=220 -> ACTION_DIM=62) exported from Arena_Lab_V2!
        /// </summary>
        private IEnumerator PlayNeuralTurnCoroutine(int currentTurn, EnvironmentCardData activeEnv, Action onTurnFinished)
        {
            var gm = GameManager.Instance;
            var ui = MonsterCardGame.UI.BattleUIManager.Instance;
            string modelLabel = string.IsNullOrEmpty(activeModelDisplayName) ? activeModelId : activeModelDisplayName;

            Debug.Log($"🧠 [{modelLabel}] Neural Brain (OBS=220) thinking on Turn {currentTurn}...");
            yield return new WaitForSeconds(0.42f);

            int maxSteps = 22;
            var blockedThisTurn = new HashSet<int>();

            for (int step = 0; step < maxSteps; step++)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive || gm.currentPhase == GamePhase.GameOver)
                    yield break;

                float[] obs = V2NeuralBrain.BuildObservation220(aiPlayer, humanPlayer, currentTurn, gm.activeEnvironment);
                bool[] mask = V2NeuralBrain.BuildLegalActionMask62(aiPlayer, humanPlayer, gm);
                foreach (int badAct in blockedThisTurn)
                {
                    if (badAct > 0 && badAct < mask.Length) mask[badAct] = false;
                }

                float confPct;
                float valEst;
                int act = activeNeuralBrain.SelectAction(obs, mask, out confPct, out valEst, deterministic: true);
                if (act == 0)
                {
                    if (step == 0 && ui != null)
                        ui.LogCombatMessage($"🧠 [{modelLabel}] holds resources & enters Combat (Eval: {valEst:+0.00;-0.00} | {confPct:0}%).");
                    break;
                }

                bool executed = false;

                // 1..7: Sacrifice hand[h]
                if (act >= 1 && act <= 7)
                {
                    int h = act - 1;
                    if (h < aiPlayer.hand.Count && aiPlayer.hand[h] != null && !aiPlayer.hasSacrificedThisTurn && aiPlayer.denyDrawSacTurns <= 0)
                    {
                        var sacCard = aiPlayer.hand[h];
                        if (ui != null) yield return ui.AnimateEnemyCardSacrificeRoutine();
                        if (aiPlayer.SacrificeCard(sacCard))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                            if (ui != null)
                            {
                                ui.LogCombatMessage($"🧠 [{modelLabel}] sacrificed a card (+1 Aether / +1 Mana -> {aiPlayer.currentMana}/{aiPlayer.power} | Eval {valEst:+0.00;-0.00}, {confPct:0}%).");
                                ui.UpdateUI();
                            }
                            yield return new WaitForSeconds(0.32f);
                        }
                    }
                }
                // 8..49: Play hand[h] at slot s
                else if (act >= 8 && act <= 49)
                {
                    int h = (act - 8) / 6;
                    int slot = (act - 8) % 6;
                    if (h < aiPlayer.hand.Count && aiPlayer.hand[h] != null)
                    {
                        var card = aiPlayer.hand[h];
                        if (card.cardType == CardType.Monster)
                        {
                            if (slot >= 0 && slot < 6 && aiPlayer.slots[slot] != null && !aiPlayer.slots[slot].IsOccupied)
                            {
                                if (ui != null && ui.enemySlotViews != null && slot < ui.enemySlotViews.Length && ui.enemySlotViews[slot] != null)
                                    yield return ui.AnimateEnemyCardPlayRoutine(card, ui.enemySlotViews[slot].transform.position, 0.48f, 0f, ui.enemySlotViews[slot].transform.localScale.x);

                                int effCost = aiPlayer.GetEffectiveCardCost(card);
                                if (aiPlayer.SummonMonster(card, slot, currentTurn))
                                {
                                    executed = true;
                                    MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSummon(card);
                                    if (ui != null)
                                    {
                                        ui.LogCombatMessage($"🧠 [{modelLabel}] summoned [{card.name}] in Slot {slot + 1} (-{effCost} Mana | {confPct:0}%).", card);
                                        ui.UpdateUI();
                                        if (ui.enemySlotViews != null && slot < ui.enemySlotViews.Length && ui.enemySlotViews[slot] != null)
                                            ui.StartCoroutine(MonsterCardGame.UI.BattleAnimations.AnimateCardSettle(ui.enemySlotViews[slot].transform, 0.16f));
                                    }
                                    yield return new WaitForSeconds(0.28f);
                                }
                            }
                        }
                        else if (card.cardType == CardType.Environment)
                        {
                            if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnvironmentTargetWorldPos(), 0.48f, 0.08f, 0.85f);
                            if (gm.PlayEnvironmentCard(aiPlayer, card))
                            {
                                executed = true;
                                if (ui != null)
                                {
                                    ui.LogCombatMessage($"🧠 [{modelLabel}] shifted Arena to [{card.name}] ({confPct:0}%).", card);
                                    ui.UpdateUI();
                                }
                                yield return new WaitForSeconds(0.32f);
                            }
                        }
                        else if (card.cardType == CardType.Leader)
                        {
                            if (ui != null) yield return ui.AnimateEnemyCardPlayRoutine(card, ui.GetEnemyLeaderTargetWorldPos(), 0.50f, 0.08f, 0.90f);
                            gm.PlayLeaderCard(aiPlayer, card);
                            executed = true;
                            if (ui != null)
                            {
                                ui.LogCombatMessage($"🧠 [{modelLabel}] invoked Leader Spirit [{card.name}] ({confPct:0}%).", card);
                                ui.UpdateUI();
                            }
                            yield return new WaitForSeconds(0.34f);
                        }
                        else if (card.cardType == CardType.Covenant)
                        {
                            if (gm.PlayCovenantCard(aiPlayer, card))
                            {
                                executed = true;
                                if (ui != null) ui.UpdateUI();
                                yield return new WaitForSeconds(0.34f);
                            }
                        }
                        else if (card.cardType == CardType.Spell)
                        {
                            SpellDatabase.NormalizeSpellMetadata(card);
                            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(card);
                            int priSlot = slot;
                            int secSlot = -1;
                            bool priIsAlly = (tmode == SpellTargetMode.Ally);
                            if (tmode == SpellTargetMode.Any || tmode == SpellTargetMode.AllyToEmptySlot || tmode == SpellTargetMode.Global)
                            {
                                PickTargetsForSpell(card, out priSlot, out secSlot, out priIsAlly);
                            }
                            // Enemy spell card reveal is handled once inside ShowSpellBanner (no duplicate flight).
                            if (gm.CastSpell(aiPlayer, humanPlayer, card, priSlot, secSlot, priIsAlly))
                            {
                                executed = true;
                                if (ui != null)
                                {
                                    ui.LogCombatMessage($"🧠 [{modelLabel}] cast [{card.name}] ({confPct:0}%).", card);
                                    ui.UpdateUI();
                                }
                                yield return new WaitForSeconds(0.32f);
                            }
                        }
                    }
                }
                // 50..61: Active skill k on slot s
                else if (act >= 50 && act <= 61 && CombatSystem.Instance != null)
                {
                    int slot = (act - 50) / 2;
                    int skillIdx = (act - 50) % 2;
                    var pSlot = (slot >= 0 && slot < 6) ? aiPlayer.slots[slot] : null;
                    var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                    if (m != null && m.IsAlive && m.HasActiveSkillAt(skillIdx) && !m.IsActiveSkillUsed(skillIdx, aiPlayer))
                    {
                        string actText = m.actives[skillIdx];
                        int targetSlot = CombatSystem.Instance.ChooseSmartSkillTargetSlot(actText, slot, m, aiPlayer, humanPlayer, aiPlayer.freeSkillBonus);
                        if (CombatSystem.Instance.ActivateMonsterAbility(aiPlayer, humanPlayer, slot, skillIdx, targetSlot, out string msg))
                        {
                            executed = true;
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterSkill(m.data);
                            if (ui != null)
                            {
                                ui.NotifyAIMonsterSkillActivated(aiPlayer, slot, m, skillIdx, actText, msg);
                                ui.UpdateUI();
                            }
                            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive)
                            {
                                gm.CheckGameOver();
                                yield break;
                            }
                            yield return new WaitForSeconds(0.65f);
                        }
                    }
                }

                // 62: Aether Well Extra Draw (2 Mana -> +1 Card, once per turn)
                else if (act == 62)
                {
                    if (aiPlayer.TryAetherDraw(out _))
                    {
                        executed = true;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDraw();
                        if (ui != null)
                        {
                            ui.LogCombatMessage($"🧠 [{modelLabel}] channeled Aether Well (-{PlayerState.AetherDrawCost} Mana -> +1 Card | Mana: {aiPlayer.currentMana}/{aiPlayer.power} | {confPct:0}%).");
                            ui.UpdateUI();
                        }
                        yield return new WaitForSeconds(0.30f);
                    }
                }

                if (!executed)
                {
                    blockedThisTurn.Add(act);
                }
                else
                {
                    blockedThisTurn.Clear();
                }
            }

            if (!aiPlayer.IsAlive || !humanPlayer.IsAlive || gm.currentPhase == GamePhase.GameOver)
                yield break;

            if (ui != null) ui.UpdateUI();
            yield return new WaitForSeconds(0.30f);

            // Execute Animated Combat Phase
            yield return CombatSystem.Instance.ExecuteCombatPhaseAnimated(aiPlayer, humanPlayer, gm.activeEnvironment, onTurnFinished);
        }

        private IEnumerator DecideSacrificeCoroutine()
        {
            if (aiPlayer.hand.Count < 2 || aiPlayer.denyDrawSacTurns > 0)
                yield break;

            // Count affordable monsters & check whether AI actually needs mana or is overflowing hand
            int affordableMonsters = 0;
            bool hasHighCostMonster = false;

            CardData unplayableHighCost = null;
            CardData extraNonMonster = null;
            int highestUnplayableCost = -1;

            foreach (var card in aiPlayer.hand)
            {
                if (card == null) continue;
                if (card.cardType == CardType.Monster)
                {
                    if (card.cost <= aiPlayer.currentMana) affordableMonsters++;
                    else hasHighCostMonster = true;
                }
                else if (card.cost > aiPlayer.currentMana + 1)
                {
                    extraNonMonster = card;
                }

                if (card.cost > aiPlayer.currentMana + 2 && card.cost > highestUnplayableCost)
                {
                    highestUnplayableCost = card.cost;
                    unplayableHighCost = card;
                }
            }

            // Always sacrifice at 0 Power; otherwise sacrifice when AI needs Mana/Power to play its hand or has plenty of cards
            bool needsMana = (aiPlayer.power == 0)
                || (hasHighCostMonster && affordableMonsters == 0)
                || (aiPlayer.power < 8 && aiPlayer.hand.Count >= 5);

            if (!needsMana && aiPlayer.hand.Count < 7) yield break;

            CardData bestSacrifice = unplayableHighCost ?? extraNonMonster;
            if (bestSacrifice == null && (needsMana || aiPlayer.hand.Count >= 5) && aiPlayer.hand.Count > 0)
            {
                bestSacrifice = aiPlayer.hand[aiPlayer.hand.Count - 1];
            }

            if (bestSacrifice != null && aiPlayer.hand.Contains(bestSacrifice) && !aiPlayer.hasSacrificedThisTurn)
            {
                var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                if (ui != null)
                {
                    yield return ui.AnimateEnemyCardSacrificeRoutine();
                }

                if (aiPlayer.SacrificeCard(bestSacrifice))
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardSacrifice();
                    if (ui != null)
                    {
                        ui.LogCombatMessage(
                            $"🔥 Enemy sacrificed a card (+1 Aether / +1 Mana -> Mana: {aiPlayer.currentMana}, Aether: {aiPlayer.power}).");
                        ui.UpdateUI();
                    }
                }
                yield return new WaitForSeconds(0.35f);
            }
        }

        private float EvaluateEnvironmentScoreForAI(string envElement)
        {
            if (string.IsNullOrEmpty(envElement) || aiPlayer == null) return 0f;

            var probe = new EnvironmentCardData(envElement, 1);
            float score = 0f;

            if (aiPlayer.slots != null)
            {
                foreach (var s in aiPlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || s.currentMonster.data == null)
                        continue;
                    string el = s.currentMonster.data.element;
                    if (EnvironmentCardData.AreSameElement(probe.buffedElement, el)) score += 2.4f;
                    else if (probe.IsDebuffedElement(el)) score -= 2.0f;
                }
            }

            if (aiPlayer.hand != null)
            {
                foreach (var hc in aiPlayer.hand)
                {
                    if (hc == null) continue;
                    if (hc.cardType == CardType.Monster && aiPlayer.GetEffectiveCardCost(hc) <= aiPlayer.currentMana)
                    {
                        if (EnvironmentCardData.AreSameElement(probe.buffedElement, hc.element)) score += 1.5f;
                        else if (probe.IsDebuffedElement(hc.element)) score -= 1.0f;
                    }
                    else if (EnvironmentCardData.AreSameElement(envElement, "Sand") && hc.cardType == CardType.Monster && EnvironmentCardData.AreSameElement(hc.element, "Sand"))
                    {
                        score += 1.4f;
                    }
                }
            }

            if (humanPlayer != null && humanPlayer.slots != null)
            {
                foreach (var es in humanPlayer.slots)
                {
                    if (es == null || !es.IsOccupied || es.currentMonster == null || es.currentMonster.data == null)
                        continue;
                    string el = es.currentMonster.data.element;
                    if (probe.IsDebuffedElement(el)) score += 1.9f;
                    else if (EnvironmentCardData.AreSameElement(probe.buffedElement, el)) score -= 1.8f;
                }
            }

            return score;
        }

        private IEnumerator DecideEnvironmentCoroutine()
        {
            if (GameManager.Instance == null) yield break;

            int safety = 0;
            while (safety < 4)
            {
                safety++;
                CardData chosenEnv = null;
                var activeEnv = GameManager.Instance.activeEnvironment;

                if (activeEnv == null)
                {
                    float bestScore = float.MinValue;
                    foreach (var card in aiPlayer.hand)
                    {
                        if (card == null || card.cardType != CardType.Environment || aiPlayer.GetEffectiveCardCost(card) > aiPlayer.currentMana)
                            continue;
                        float s = EvaluateEnvironmentScoreForAI(card.element);
                        if (s >= 0.4f && s > bestScore)
                        {
                            bestScore = s;
                            chosenEnv = card;
                        }
                    }
                }
                else
                {
                    float activeScore = EvaluateEnvironmentScoreForAI(activeEnv.element);

                    // 1. Prefer escalating the active shared environment if it benefits the AI
                    if (activeScore >= 0.4f && activeEnv.level < 3)
                    {
                        foreach (var card in aiPlayer.hand)
                        {
                            if (card == null || card.cardType != CardType.Environment || aiPlayer.GetEffectiveCardCost(card) > aiPlayer.currentMana)
                                continue;
                            if (EnvironmentCardData.AreSameElement(activeEnv.buffedElement, card.element) ||
                                EnvironmentCardData.AreSameElement(activeEnv.element, card.element))
                            {
                                chosenEnv = card;
                                break;
                            }
                        }
                    }

                    // 2. Otherwise counter/downgrade an unfavorable active environment neutrally (no owner bias)
                    if (chosenEnv == null && activeScore <= -0.8f)
                    {
                        float bestCounterPriority = float.MinValue;
                        foreach (var card in aiPlayer.hand)
                        {
                            if (card == null || card.cardType != CardType.Environment || aiPlayer.GetEffectiveCardCost(card) > aiPlayer.currentMana)
                                continue;
                            if (EnvironmentCardData.AreSameElement(activeEnv.buffedElement, card.element) ||
                                EnvironmentCardData.AreSameElement(activeEnv.element, card.element))
                                continue;

                            // Prefer spending the lowest-value environment card in hand to downgrade unfavorable weather
                            float keepScore = EvaluateEnvironmentScoreForAI(card.element);
                            float priority = -keepScore;
                            if (priority > bestCounterPriority)
                            {
                                bestCounterPriority = priority;
                                chosenEnv = card;
                            }
                        }
                    }
                }

                if (chosenEnv == null) break;

                var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                if (ui != null)
                {
                    yield return ui.AnimateEnemyCardPlayRoutine(chosenEnv, ui.GetEnvironmentTargetWorldPos(), 0.50f, 0.08f, 0.85f);
                }

                if (!GameManager.Instance.PlayEnvironmentCard(aiPlayer, chosenEnv))
                    break;

                if (ui != null) ui.UpdateUI();
                yield return new WaitForSeconds(0.35f);
            }
        }

        private IEnumerator DecideCommanderSpiritCoroutine()
        {
            if (GameManager.Instance == null || aiPlayer == null || aiPlayer.hand == null) yield break;

            CardData chosenSpirit = null;
            float bestVal = -9999f;
            int enemyCount = 0;
            if (humanPlayer != null && humanPlayer.slots != null)
            {
                foreach (var es in humanPlayer.slots)
                {
                    if (es != null && es.IsOccupied) enemyCount++;
                }
            }

            foreach (var card in new List<CardData>(aiPlayer.hand))
            {
                if (card == null || card.cardType != CardType.Leader || card.cost > aiPlayer.currentMana)
                    continue;
                if (aiPlayer.activeLeader != null && card.id == aiPlayer.activeLeader.id)
                    continue;

                int clanBoard = 0;
                if (aiPlayer.slots != null)
                {
                    foreach (var al in aiPlayer.slots)
                    {
                        if (al != null && al.IsOccupied && al.currentMonster != null && al.currentMonster.data != null &&
                            string.Equals(al.currentMonster.data.tribe, card.tribe, System.StringComparison.OrdinalIgnoreCase))
                        {
                            clanBoard++;
                        }
                    }
                }
                int clanHand = 0;
                foreach (var hc in aiPlayer.hand)
                {
                    if (hc != null && hc.cardType == CardType.Monster &&
                        string.Equals(hc.tribe, card.tribe, System.StringComparison.OrdinalIgnoreCase))
                    {
                        clanHand++;
                    }
                }

                float val = 10f + clanBoard * 9f + clanHand * 3f + enemyCount * 1.8f + card.cost * 1.5f;
                int id = card.id;
                if (id == 451 || id == 453 || id == 455 || id == 456 || id == 457 || id == 458 || id == 464 || id == 467 || id == 468)
                {
                    val += 6f;
                }
                if (aiPlayer.activeLeader != null)
                {
                    int curClan = 0;
                    if (aiPlayer.slots != null)
                    {
                        foreach (var al in aiPlayer.slots)
                        {
                            if (al != null && al.IsOccupied && al.currentMonster != null && al.currentMonster.data != null &&
                                string.Equals(al.currentMonster.data.tribe, aiPlayer.activeLeader.tribe, System.StringComparison.OrdinalIgnoreCase))
                            {
                                curClan++;
                            }
                        }
                    }
                    val -= (14f + curClan * 8f);
                }

                if (val > 8f && val > bestVal)
                {
                    bestVal = val;
                    chosenSpirit = card;
                }
            }

            if (chosenSpirit != null)
            {
                var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                if (ui != null)
                {
                    yield return ui.AnimateEnemyCardPlayRoutine(chosenSpirit, ui.GetEnemyLeaderTargetWorldPos(), 0.55f, 0.08f, 0.90f);
                }

                GameManager.Instance.PlayLeaderCard(aiPlayer, chosenSpirit);
                if (ui != null) ui.UpdateUI();
                yield return new WaitForSeconds(0.40f);
            }

            // Also activate Right-Wing Altar Covenant if AI holds one and it differs from active covenant
            if (!aiPlayer.covenantDestroyed)
            {
                CardData chosenCov = null;
                foreach (var card in new List<CardData>(aiPlayer.hand))
                {
                    if (card != null && card.cardType == CardType.Covenant &&
                        V2CardMechanicsEngine.CanPlayCovenantUpgrade(aiPlayer, card) &&
                        aiPlayer.GetEffectiveCardCost(card) <= aiPlayer.currentMana)
                    {
                        chosenCov = card;
                        break;
                    }
                }
                if (chosenCov != null)
                {
                    GameManager.Instance.PlayCovenantCard(aiPlayer, chosenCov);
                    var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                    if (ui != null) ui.UpdateUI();
                    yield return new WaitForSeconds(0.35f);
                }
            }
        }

        private bool ShouldCastSpellForAI(CardData sp)
        {
            if (GameManager.Instance == null || !GameManager.Instance.IsSpellPlayable(aiPlayer, humanPlayer, sp, out _))
                return false;

            int cid = sp.id;
            var allies = new List<BoardSlot>();
            if (aiPlayer.slots != null)
            {
                foreach (var s in aiPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null) allies.Add(s);
                }
            }
            var enemiesAll = new List<BoardSlot>();
            var validEnemies = new List<BoardSlot>();
            if (humanPlayer != null && humanPlayer.slots != null)
            {
                foreach (var s in humanPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null)
                    {
                        enemiesAll.Add(s);
                        if (!s.currentMonster.IsStealthed)
                            validEnemies.Add(s);
                    }
                }
            }

            if (!string.IsNullOrEmpty(sp.v2_ops_json))
            {
                var v2op = V2CardMechanicsEngine.GetSpellOps(sp);
                if (v2op != null && v2op.kind == "heal_leader" && v2op.v1 >= 15 && !v2op.cleanse && v2op.draw == 0 &&
                    aiPlayer.currentHp > (aiPlayer.maxHp * 0.85f))
                    return false;
                if (v2op != null && (v2op.kind == "dmg_leader" || v2op.kind == "aoe_enemy") && v2op.self_dmg > 0 &&
                    aiPlayer.currentHp <= v2op.self_dmg + 10)
                    return false;
                if (v2op != null && v2op.hp_cost > 0 && aiPlayer.currentHp <= v2op.hp_cost + 15)
                    return false;
                return true;
            }

            int gyMonsters = 0;
            if (aiPlayer.graveyard != null)
            {
                foreach (var g in aiPlayer.graveyard)
                {
                    if (g != null && g.cardType == CardType.Monster && g.id < 9000) gyMonsters++;
                }
            }

            if (cid == 241) return aiPlayer.currentHp > 20 && aiPlayer.power < 10;
            if (cid == 245) return allies.Count >= 2 && aiPlayer.power < 9;
            if (cid == 246) return aiPlayer.currentHp > 110 && aiPlayer.hand.Count < 8 && aiPlayer.deck.Count > 0;
            if (cid == 248) return gyMonsters > 0;
            if (cid == 249) return gyMonsters > 0 || aiPlayer.currentHp < aiPlayer.maxHp * 0.70f;
            if (cid == 251) return gyMonsters >= 2;
            if (cid == 252) return aiPlayer.hasSacrificedThisTurn && aiPlayer.hand.Count >= 2;
            if (cid == 261)
            {
                foreach (var e in enemiesAll) if (e.currentMonster.data != null && e.currentMonster.data.cost >= 4) return true;
                return false;
            }
            if (cid == 264 || cid == 297 || cid == 299)
                return enemiesAll.Count >= 2 || (cid == 299 && humanPlayer.currentHp <= 15);
            if (cid == 267)
            {
                foreach (var a in allies)
                {
                    bool blocked = humanPlayer.slots[a.slotIndex] != null && humanPlayer.slots[a.slotIndex].IsOccupied;
                    if ((blocked && a.currentMonster.canAttack) || a.currentMonster.currentDef <= 12) return true;
                }
                return false;
            }
            if (cid == 271)
            {
                foreach (var a in allies)
                {
                    var m = a.currentMonster;
                    if (m.currentDef < m.baseDef || m.burnDmg > 0 || m.poisonDmg > 0 || m.frozenTurns > 0 || m.weakenedTurns > 0 || m.silencedTurns > 0)
                        return true;
                }
                return false;
            }
            if (cid == 272)
            {
                foreach (var a in allies) if (a.currentMonster.frozenTurns > 0 || !a.currentMonster.canAttack) return true;
                return false;
            }
            if (cid == 276) return aiPlayer.currentHp <= aiPlayer.maxHp - 25;
            if (cid == 277)
            {
                if (allies.Count >= 2) return true;
                foreach (var a in allies)
                {
                    var m = a.currentMonster;
                    if (m.burnDmg > 0 || m.poisonDmg > 0 || m.frozenTurns > 0 || m.weakenedTurns > 0 || m.silencedTurns > 0)
                        return true;
                }
                return false;
            }
            if (cid == 282)
            {
                foreach (var a in allies) if (a.currentMonster.currentDef - (a.currentMonster.baseAtk + a.currentMonster.bonusAtk) >= 8) return true;
                foreach (var e in validEnemies) if ((e.currentMonster.baseAtk + e.currentMonster.bonusAtk) - e.currentMonster.currentDef >= 8) return true;
                return false;
            }
            if (cid == 283)
            {
                foreach (var a in allies) if (a.currentMonster.currentDef >= 14) return true;
                return false;
            }
            if (cid == 284)
            {
                foreach (var a in allies) if (a.currentMonster.silencedTurns <= 0 && a.currentMonster.actives != null && a.currentMonster.actives.Count > 0) return true;
                return false;
            }
            if (cid == 285)
            {
                foreach (var a in allies) if (a.currentMonster.silencedTurns <= 0 && a.currentMonster.actives != null && a.currentMonster.actives.Count > 0 && !a.currentMonster.AreAllActiveSkillsUsed(aiPlayer)) return true;
                return false;
            }
            if (cid == 287)
            {
                var allBoard = new List<MonsterInstance>();
                foreach (var a in allies) allBoard.Add(a.currentMonster);
                foreach (var e in enemiesAll) allBoard.Add(e.currentMonster);
                if (allBoard.Count == 0) return false;
                int topAtk = 0;
                foreach (var m in allBoard) topAtk = Mathf.Max(topAtk, m.baseAtk + m.bonusAtk + m.tempTurnAtk);
                foreach (var a in allies) if (topAtk - (a.currentMonster.baseAtk + a.currentMonster.bonusAtk + a.currentMonster.tempTurnAtk) >= 6) return true;
                return false;
            }
            if (cid == 292)
            {
                foreach (var a in allies)
                {
                    bool open = humanPlayer.slots[a.slotIndex] == null || !humanPlayer.slots[a.slotIndex].IsOccupied;
                    if (a.currentMonster.currentDef >= 10 && (a.currentMonster.canAttack || open)) return true;
                }
                return false;
            }
            if (sp.spellType == SpellType.LeaderHeal && aiPlayer.currentHp > (aiPlayer.maxHp * 0.8f))
                return false;

            return true;
        }

        private void PickTargetsForSpell(CardData spell, out int primarySlot, out int secondarySlot, out bool primaryIsAlly)
        {
            primarySlot = -1;
            secondarySlot = -1;
            primaryIsAlly = false;
            if (GameManager.Instance == null || spell == null) return;

            SpellDatabase.NormalizeSpellMetadata(spell);
            SpellTargetMode tmode = SpellDatabase.GetResolvedTargetMode(spell);
            if (tmode == SpellTargetMode.Enemy)
            {
                primarySlot = GameManager.Instance.PickSpellEnemySlot(aiPlayer, humanPlayer, spell.id);
            }
            else if (tmode == SpellTargetMode.Ally)
            {
                primarySlot = GameManager.Instance.PickSpellAllySlot(aiPlayer, humanPlayer, spell.id);
                primaryIsAlly = true;
            }
            else if (tmode == SpellTargetMode.Any)
            {
                int bestAlSlot = -1, bestAlSc = int.MinValue;
                if (aiPlayer.slots != null)
                {
                    foreach (var s in aiPlayer.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null)
                        {
                            int sc = s.currentMonster.currentDef - (s.currentMonster.baseAtk + s.currentMonster.bonusAtk);
                            if (sc > bestAlSc) { bestAlSc = sc; bestAlSlot = s.slotIndex; }
                        }
                    }
                }
                int bestEnSlot = -1, bestEnSc = int.MinValue;
                foreach (var e in GameManager.Instance.GetValidSpellEnemies(humanPlayer))
                {
                    int sc = (e.currentMonster.baseAtk + e.currentMonster.bonusAtk) - e.currentMonster.currentDef;
                    if (sc > bestEnSc) { bestEnSc = sc; bestEnSlot = e.slotIndex; }
                }
                if (bestAlSlot >= 0 && (bestEnSlot < 0 || bestAlSc >= bestEnSc))
                {
                    primarySlot = bestAlSlot;
                    primaryIsAlly = true;
                }
                else
                {
                    primarySlot = bestEnSlot;
                    primaryIsAlly = false;
                }
            }
            else if (tmode == SpellTargetMode.AllyToEmptySlot)
            {
                var empSlots = new List<int>();
                var unblockedEmp = new List<int>();
                for (int i = 0; i < 6; i++)
                {
                    if (aiPlayer.slots[i] != null && !aiPlayer.slots[i].IsOccupied)
                    {
                        empSlots.Add(i);
                        if (humanPlayer.slots[i] == null || !humanPlayer.slots[i].IsOccupied) unblockedEmp.Add(i);
                    }
                }
                if (empSlots.Count > 0)
                {
                    int bestKey = int.MinValue;
                    for (int i = 0; i < 6; i++)
                    {
                        var s = aiPlayer.slots[i];
                        if (s == null || !s.IsOccupied || s.currentMonster == null) continue;
                        bool blocked = humanPlayer.slots[i] != null && humanPlayer.slots[i].IsOccupied;
                        int want = (s.currentMonster.canAttack && blocked && unblockedEmp.Count > 0) ? 10000 : 0;
                        int sc = want + s.currentMonster.baseAtk + s.currentMonster.bonusAtk;
                        if (sc > bestKey) { bestKey = sc; primarySlot = i; }
                    }
                    if (primarySlot >= 0)
                    {
                        primaryIsAlly = true;
                        var m = aiPlayer.slots[primarySlot].currentMonster;
                        secondarySlot = (unblockedEmp.Count > 0 && (m.canAttack || m.currentDef > 12)) ? unblockedEmp[0] : empSlots[0];
                    }
                }
            }
        }

        private IEnumerator DecideSpellsCoroutine()
        {
            if (GameManager.Instance == null) yield break;

            var spellCards = new List<CardData>();
            foreach (var c in aiPlayer.hand)
            {
                if (c != null && c.cardType == CardType.Spell && c.cost <= aiPlayer.currentMana)
                {
                    spellCards.Add(c);
                }
            }

            foreach (var spell in spellCards)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;
                if (!aiPlayer.hand.Contains(spell) || spell.cost > aiPlayer.currentMana) continue;
                if (!ShouldCastSpellForAI(spell)) continue;

                PickTargetsForSpell(spell, out int priSlot, out int secSlot, out bool priIsAlly);

                var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                // Enemy spell card reveal is handled once inside ShowSpellBanner (no duplicate flight).
                if (GameManager.Instance.CastSpell(aiPlayer, humanPlayer, spell, priSlot, secSlot, priIsAlly))
                {
                    if (ui != null) ui.UpdateUI();
                    yield return new WaitForSeconds(0.35f);
                }
            }
        }

        private IEnumerator DecideSummonsCoroutine(int currentTurn)
        {
            var monsterCards = new List<CardData>();
            foreach (var c in aiPlayer.hand)
            {
                if (c != null && c.cardType == CardType.Monster) monsterCards.Add(c);
            }

            monsterCards.Sort((a, b) => (b.cost + b.atk + b.def).CompareTo(a.cost + a.atk + a.def));

            foreach (var card in monsterCards)
            {
                if (!aiPlayer.IsAlive || !humanPlayer.IsAlive) yield break;
                int effCost = aiPlayer.GetEffectiveCardCost(card);
                if (effCost <= aiPlayer.currentMana)
                {
                    int bestSlot = FindBestSlotForCard(card);
                    if (bestSlot == -1) continue;

                    var ui = MonsterCardGame.UI.BattleUIManager.Instance;
                    if (ui != null && ui.enemySlotViews != null && bestSlot < ui.enemySlotViews.Length && ui.enemySlotViews[bestSlot] != null)
                    {
                        yield return ui.AnimateEnemyCardPlayRoutine(card, ui.enemySlotViews[bestSlot].transform.position, 0.52f, 0f, ui.enemySlotViews[bestSlot].transform.localScale.x);
                    }

                    if (aiPlayer.SummonMonster(card, bestSlot, currentTurn))
                    {
                        if (MonsterCardGame.Audio.SoundManager.Instance != null)
                        {
                            MonsterCardGame.Audio.SoundManager.Instance.PlayMonsterSummon(card);
                        }

                        if (ui != null)
                        {
                            ui.LogCombatMessage($"👹 Enemy summoned [{card.name}] (-{effCost} Mana | Left: {aiPlayer.currentMana}).", card);
                            ui.UpdateUI();
                            if (ui.enemySlotViews != null && bestSlot < ui.enemySlotViews.Length && ui.enemySlotViews[bestSlot] != null)
                            {
                                ui.StartCoroutine(MonsterCardGame.UI.BattleAnimations.AnimateCardSettle(ui.enemySlotViews[bestSlot].transform, 0.16f));
                            }
                        }

                        yield return new WaitForSeconds(0.30f);
                    }
                }
            }
        }

        private int FindBestSlotForCard(CardData card)
        {
            if (card.GetRoleEnum() == TacticalRole.PureShield)
            {
                int[] shieldSlots = { 2, 3, 0, 5, 1, 4 };
                foreach (int s in shieldSlots)
                {
                    if (!aiPlayer.slots[s].IsOccupied) return s;
                }
            }
            else if (card.GetRoleEnum() == TacticalRole.Attacker)
            {
                int[] attackSlots = { 0, 1, 4, 5, 2, 3 };
                foreach (int s in attackSlots)
                {
                    if (!aiPlayer.slots[s].IsOccupied) return s;
                }
            }
            else
            {
                int[] balancedSlots = { 2, 3, 1, 4, 0, 5 };
                foreach (int s in balancedSlots)
                {
                    if (!aiPlayer.slots[s].IsOccupied) return s;
                }
            }
            return -1;
        }
    }
}
