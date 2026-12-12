using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.Editor
{
    /// <summary>
    /// Headless Unity 1,500-Card Gameplay Parity & Fuzz Auditor.
    /// Run via: Unity.exe -batchmode -quit -projectPath "D:\deck game\UnityGame"
    ///          -executeMethod MonsterCardGame.Editor.UnityGameplayParityAuditor.RunFullAudit
    /// </summary>
    public static class UnityGameplayParityAuditor
    {
        private static int passed = 0;
        private static int failed = 0;
        private static readonly List<string> failures = new List<string>();
        private static readonly Dictionary<string, int> bugBuckets = new Dictionary<string, int>();

        private static void Pass() => passed++;

        private static void Fail(string bucket, string detail)
        {
            failed++;
            if (!bugBuckets.ContainsKey(bucket)) bugBuckets[bucket] = 0;
            bugBuckets[bucket]++;
            string line = $"[{bucket}] {detail}";
            if (failures.Count < 400) failures.Add(line);
            Debug.LogError($"[PARITY_FAIL] {line}");
        }

        private static void Assert(bool cond, string bucket, string detail)
        {
            if (cond) Pass();
            else Fail(bucket, detail);
        }

        private static void RunCoroutineSync(IEnumerator co, int maxSteps = 2000)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(co);
            int steps = 0;
            while (stack.Count > 0 && steps < maxSteps)
            {
                steps++;
                var top = stack.Peek();
                if (top.MoveNext())
                {
                    if (top.Current is IEnumerator nested)
                        stack.Push(nested);
                }
                else
                {
                    stack.Pop();
                }
            }
        }

        private static PlayerState MakePlayer(GameObject host, string name, bool isHuman, List<CardData> fillerPool)
        {
            var go = new GameObject(name);
            go.transform.SetParent(host.transform);
            var p = go.AddComponent<PlayerState>();
            p.playerName = name;
            p.maxHp = 500;
            p.currentHp = 500;
            p.power = 20;
            p.currentMana = 20;
            p.maxHandSize = 7;
            p.slots = new BoardSlot[6];
            for (int i = 0; i < 6; i++)
            {
                var sl = host.AddComponent<BoardSlot>();
                sl.Initialize(i, isHuman);
                p.slots[i] = sl;
            }
            p.deck = new List<CardData>();
            p.baseDeck = new List<CardData>();
            p.hand = new List<CardData>();
            p.graveyard = new List<CardData>();
            if (fillerPool != null && fillerPool.Count > 0)
            {
                for (int i = 0; i < 25; i++)
                {
                    var c = CloneCard(fillerPool[i % fillerPool.Count]);
                    p.deck.Add(c);
                    p.baseDeck.Add(CloneCard(c));
                }
            }
            return p;
        }

        private static CardData CloneCard(CardData src)
        {
            if (src == null) return null;
            string j = JsonUtility.ToJson(src);
            var c = JsonUtility.FromJson<CardData>(j);
            c.cardType = src.cardType;
            return c;
        }

        private static void ResetBoards(GameManager gm, PlayerState p1, PlayerState p2, List<CardData> fillerPool)
        {
            gm.activeEnvironment = null;
            gm.activeEnvironmentCard = null;
            gm.activeEnvironmentOwner = "";
            gm.currentTurn = 5;
            gm.currentPhase = GamePhase.ActionPhase;
            gm.isPlayerTurn = true;
            gm.isSimulatorMode = false;

            foreach (var p in new[] { p1, p2 })
            {
                p.maxHp = 500;
                p.currentHp = 400;
                p.power = 20;
                p.currentMana = 20;
                p.maxHandSize = 7;
                p.hasSacrificedThisTurn = false;
                p.hasAetherDrawnThisTurn = false;
                p.cardsPlayedThisTurn = 0;
                p.monstersSummonedThisTurn = 0;
                p.manaSpentThisTurn = 0;
                p.denyDrawSacTurns = 0;
                p.lockedManaNext = 0;
                p.teamImmuneTurns = 0;
                p.activeCovenant = null;
                p.covenantMutedTurns = 0;
                p.activeLeader = null;
                p.leaderMutedTurns = 0;
                p.hand.Clear();
                p.graveyard.Clear();
                p.deck.Clear();
                p.baseDeck.Clear();
                for (int i = 0; i < 6; i++)
                {
                    p.slots[i].ClearSlot();
                    p.laneLockedTurns[i] = 0;
                }
                for (int i = 0; i < 20; i++)
                {
                    var c = CloneCard(fillerPool[i % fillerPool.Count]);
                    p.deck.Add(c);
                    p.baseDeck.Add(CloneCard(c));
                }
            }
        }

        private static MonsterInstance PlaceTestMonster(PlayerState p, int slot, CardData card, int turn = 1)
        {
            var c = CloneCard(card);
            var m = new MonsterInstance(c, turn);
            m.canAttack = !m.IsBarrier;
            p.slots[slot].PlaceMonster(m);
            return m;
        }

        private static void CheckBoardInvariants(GameManager gm, PlayerState p1, PlayerState p2, string ctx)
        {
            foreach (var p in new[] { p1, p2 })
            {
                if (p.currentHp > p.maxHp)
                    Fail("INVARIANT_HP_OVER_MAX", $"{ctx} | {p.playerName} HP {p.currentHp} > maxHp {p.maxHp}");
                if (p.hand.Count > p.maxHandSize)
                    Fail("INVARIANT_HAND_OVER_MAX", $"{ctx} | {p.playerName} hand {p.hand.Count} > {p.maxHandSize}");

                for (int s = 0; s < 6; s++)
                {
                    var sl = p.slots[s];
                    if (sl == null || !sl.IsOccupied || sl.currentMonster == null) continue;
                    var m = sl.currentMonster;
                    if (!m.IsAlive) continue;

                    if (m.IsBarrier)
                    {
                        int effAtk = m.GetEffectiveAtk(gm.activeEnvironment, p);
                        if (effAtk != 0)
                            Fail("INVARIANT_BARRIER_ATK", $"{ctx} | Barrier [{m.DisplayName}] has effective ATK={effAtk} (must be 0)");
                    }

                    if (m.permBonusDef > MonsterInstance.MaxPermBonusDef)
                        Fail("INVARIANT_PERM_DEF_CAP", $"{ctx} | [{m.DisplayName}] permBonusDef={m.permBonusDef} > {MonsterInstance.MaxPermBonusDef}");

                    if (m.currentDef > m.baseDef)
                        Fail("INVARIANT_DEF_OVER_BASE", $"{ctx} | [{m.DisplayName}] currentDef={m.currentDef} > baseDef={m.baseDef}");

                    if (m.bonusAtk > MonsterInstance.MaxPermBonusAtk)
                        Fail("INVARIANT_PERM_ATK_CAP", $"{ctx} | [{m.DisplayName}] raw bonusAtk={m.bonusAtk} > {MonsterInstance.MaxPermBonusAtk}");
                }
            }
        }

        private static bool ExecuteDecodedV3Action(GameManager gm, PlayerState actor, PlayerState opp, int act, out string failReason)
        {
            failReason = "";
            V3MasterFighterBrain.DecodeActionV3(act, out int actType, out int a, out int b, out int c);
            if (actType == 0) return true;

            if (actType == 1)
            {
                if (a >= actor.hand.Count || actor.hand[a] == null) { failReason = $"Sacrifice invalid hand idx {a}"; return false; }
                var card = actor.hand[a];
                if (!actor.SacrificeCard(card)) { failReason = $"SacrificeCard rejected [{card.name}]"; return false; }
                return true;
            }
            if (actType == 2)
            {
                if (a >= actor.hand.Count || actor.hand[a] == null) { failReason = $"Play invalid hand idx {a}"; return false; }
                var card = actor.hand[a];
                if (card.cardType == CardType.Monster)
                {
                    if (!actor.SummonMonster(card, b, gm.currentTurn)) { failReason = $"SummonMonster rejected [{card.name}] slot={b}"; return false; }
                    return true;
                }
                if (card.cardType == CardType.Environment)
                {
                    if (!gm.PlayEnvironmentCard(actor, card)) { failReason = $"PlayEnvironmentCard rejected [{card.name}]"; return false; }
                    return true;
                }
                if (card.cardType == CardType.Leader)
                {
                    gm.PlayLeaderCard(actor, card);
                    return true;
                }
                if (card.cardType == CardType.Covenant)
                {
                    if (!gm.PlayCovenantCard(actor, card)) { failReason = $"PlayCovenantCard rejected [{card.name}]"; return false; }
                    return true;
                }
                if (card.cardType == CardType.Spell)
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
                            if (actor.slots[s2] != null && !actor.slots[s2].IsOccupied && !actor.IsSlotLocked(s2))
                            { secSlot = s2; break; }
                        }
                    }
                    if (!gm.CastSpell(actor, opp, card, priSlot, secSlot, priIsAlly))
                    {
                        failReason = $"CastSpell rejected [{card.name}] (#{card.id} ts={ts} tmode={tmode} priSlot={priSlot} secSlot={secSlot} priIsAlly={priIsAlly})";
                        return false;
                    }
                    return true;
                }
            }
            if (actType == 3)
            {
                var pSlot = (a >= 0 && a < 6) ? actor.slots[a] : null;
                var m = (pSlot != null && pSlot.IsOccupied) ? pSlot.currentMonster : null;
                if (m == null || !m.IsAlive || !m.HasActiveSkillAt(b))
                {
                    failReason = $"Active skill unavailable slot={a} skillIdx={b}";
                    return false;
                }
                var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, b);
                int tSide = (v2op != null && !string.IsNullOrEmpty(v2op.kind)) ? V3MasterFighterBrain.GetTargetSideCodeForActive(v2op.kind) : 0;
                int targetSlot = (tSide == 1 || tSide == 2) ? c : -1;
                if (!CombatSystem.Instance.ActivateMonsterAbility(actor, opp, a, b, targetSlot, out string msg))
                {
                    failReason = $"ActivateMonsterAbility rejected [{m.DisplayName}] (#{m.data?.id} kind={v2op?.kind} tSide={tSide} tgt={targetSlot}): {msg}";
                    return false;
                }
                return true;
            }
            if (actType == 4)
            {
                if (!actor.TryAetherDraw(out string aeReason))
                {
                    failReason = $"TryAetherDraw rejected: {aeReason}";
                    return false;
                }
                return true;
            }
            failReason = $"Unknown action {act}";
            return false;
        }

        [MenuItem("Tools/DeckGame/Run Full 1500-Card Gameplay Parity Audit")]
        public static void RunFullAudit()
        {
            passed = 0;
            failed = 0;
            failures.Clear();
            bugBuckets.Clear();

            var host = new GameObject("ParityAuditHost");
            var gm = host.AddComponent<GameManager>();
            var cs = host.AddComponent<CombatSystem>();
            typeof(GameManager).GetProperty("Instance").SetValue(null, gm);
            typeof(CombatSystem).GetProperty("Instance").SetValue(null, cs);

            try
            {
                gm.InitializeDatabaseAndCatalog();

                var allCards = new List<CardData>();
                var byId = new Dictionary<int, CardData>();
                var monsters = new List<CardData>();
                var barriers = new List<CardData>();
                var combatMonsters = new List<CardData>();
                var evolvingMonsters = new List<CardData>();
                var spells = new List<CardData>();
                var covenants = new List<CardData>();
                var leaders = new List<CardData>();
                var envs = new List<CardData>();

                for (int id = 1; id <= 1600; id++)
                {
                    var c = gm.CloneCardById(id);
                    if (c == null) continue;
                    allCards.Add(c);
                    byId[id] = c;
                    if (c.cardType == CardType.Monster)
                    {
                        monsters.Add(c);
                        if (c.is_barrier) barriers.Add(c);
                        else combatMonsters.Add(c);
                        if (c.is_evolving) evolvingMonsters.Add(c);
                    }
                    else if (c.cardType == CardType.Spell) spells.Add(c);
                    else if (c.cardType == CardType.Covenant) covenants.Add(c);
                    else if (c.cardType == CardType.Leader) leaders.Add(c);
                    else if (c.cardType == CardType.Environment) envs.Add(c);
                }

                // =========================================================================
                // SUITE 1: 1,500-Card Catalog & Evolving Specs Integrity
                // =========================================================================
                Assert(allCards.Count == 1500, "S1_CATALOG", $"Expected 1500 cards, got {allCards.Count}");
                Assert(envs.Count == 10 && leaders.Count == 60 && covenants.Count == 100 && spells.Count == 300,
                    "S1_CATALOG", $"Counts mismatch: envs={envs.Count} leaders={leaders.Count} cov={covenants.Count} spells={spells.Count}");
                Assert(monsters.Count == 1030 && barriers.Count == 200 && combatMonsters.Count == 830 && evolvingMonsters.Count == 30,
                    "S1_CATALOG", $"Monsters mismatch: total={monsters.Count} bar={barriers.Count} combat={combatMonsters.Count} evo={evolvingMonsters.Count}");

                foreach (var ec in evolvingMonsters)
                {
                    var spec = V2CardMechanicsEngine.GetEvoStagesSpec(ec);
                    Assert(spec != null && spec.stages != null && spec.stages.Count == 2,
                        "S1_EVO_SPEC", $"Evolving #{ec.id} missing 2 upgrade stages");
                    Assert(!string.IsNullOrEmpty(ec.evo_cond) && ec.evo_target_s2 > 0 && ec.evo_target_s3 > 0,
                        "S1_EVO_SPEC", $"Evolving #{ec.id} invalid cond/targets");
                }

                var fillerPool = combatMonsters.Take(40).ToList();
                var p1 = MakePlayer(host, "AuditP1", true, fillerPool);
                var p2 = MakePlayer(host, "AuditP2", false, fillerPool);
                gm.humanPlayer = p1;
                gm.aiPlayer = p2;

                // Helper vanilla combat monster & barrier
                CardData vanillaMon = combatMonsters.First(m => m.cost == 2 && m.atk >= 6 && m.def >= 12);
                CardData vanillaBarrier = barriers[0];
                CardData highCostMon = combatMonsters.First(m => m.cost >= 5 && m.atk >= 12 && m.def >= 25);

                // =========================================================================
                // SUITE 2: Exhaustive 70 Active Skills x 8 Edge States (Mask vs Execution)
                // =========================================================================
                var activeKindSample = new Dictionary<string, (CardData card, int skillIdx)>();
                foreach (var mc in combatMonsters)
                {
                    var ops = V2CardMechanicsEngine.GetMonsterOps(mc);
                    if (ops == null || ops.actives == null) continue;
                    for (int k = 0; k < ops.actives.Count; k++)
                    {
                        var op = ops.actives[k];
                        if (op != null && !string.IsNullOrEmpty(op.kind) && !activeKindSample.ContainsKey(op.kind))
                            activeKindSample[op.kind] = (mc, k);
                    }
                }
                Assert(activeKindSample.Count >= 68, "S2_COVERAGE", $"Expected ~70 active kinds, found {activeKindSample.Count}");

                string[] activeStates = { "Normal3v3", "FullHP500", "EmptyEnemy", "FullAlly6", "SoloAlly1", "EnemyStealthImmuneBarrier", "FullHand7_EmptyGrave", "EmptyHand0_Covenants" };
                int activeMaskChecks = 0;

                foreach (var kv in activeKindSample.OrderBy(x => x.Key))
                {
                    string kind = kv.Key;
                    CardData card = kv.Value.card;
                    int skillIdx = kv.Value.skillIdx;

                    foreach (string stName in activeStates)
                    {
                        try
                        {
                            ResetBoards(gm, p1, p2, fillerPool);
                            var caster = PlaceTestMonster(p1, 0, card, 1);

                            if (stName == "Normal3v3")
                            {
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                PlaceTestMonster(p1, 2, highCostMon, 1);
                                var e0 = PlaceTestMonster(p2, 0, vanillaMon, 1);
                                var e1 = PlaceTestMonster(p2, 1, highCostMon, 1);
                                e1.currentDef = Mathf.Max(1, e1.baseDef / 2); // wounded
                                e1.ApplyPermBuff(4, 4); // buffed
                                PlaceTestMonster(p2, 2, vanillaMon, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                                p1.hand.Add(CloneCard(spells[0]));
                                p2.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                                p2.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "FullHP500")
                            {
                                p1.currentHp = 500;
                                p2.currentHp = 500;
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                                p2.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "EmptyEnemy")
                            {
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "FullAlly6")
                            {
                                for (int s = 1; s < 6; s++) PlaceTestMonster(p1, s, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "SoloAlly1")
                            {
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "EnemyStealthImmuneBarrier")
                            {
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                var es0 = PlaceTestMonster(p2, 0, vanillaMon, 1); es0.stealthGranted = true;
                                var es1 = PlaceTestMonster(p2, 1, vanillaMon, 1); es1.abilityImmuneTurns = 2;
                                PlaceTestMonster(p2, 2, vanillaBarrier, 1);
                                p1.hand.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "FullHand7_EmptyGrave")
                            {
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                for (int h = 0; h < 7; h++) p1.hand.Add(CloneCard(vanillaMon));
                                p2.hand.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "EmptyHand0_Covenants")
                            {
                                PlaceTestMonster(p1, 1, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.graveyard.Add(CloneCard(vanillaMon));
                                // Equip ban_self_revive covenant if available
                                var banRev = covenants.FirstOrDefault(cv => V2CardMechanicsEngine.GetCovenantOps(cv)?.ban_self_revive == true);
                                if (banRev != null) p1.activeCovenant = CloneCard(banRev);
                            }

                            bool[] mask = V3MasterFighterBrain.BuildLegalActionMask123(p1, p2, gm, 0);
                            int baseAct = 50 + (0 * 2 + skillIdx) * 6;
                            for (int tgt = 0; tgt < 6; tgt++)
                            {
                                int actId = baseAct + tgt;
                                if (!mask[actId]) continue;

                                activeMaskChecks++;
                                // Re-setup exact same state before testing each legal target slot so executions don't interfere
                                if (tgt > 0)
                                {
                                    // Reset skill usage only if caster still alive; simplest is break after first legal target per state OR reset
                                    caster.ResetActiveSkillsUsage();
                                    p1.currentMana = 20;
                                    // Re-check mask since prior target may have mutated board
                                    var freshMask = V3MasterFighterBrain.BuildLegalActionMask123(p1, p2, gm, 0);
                                    if (!freshMask[actId]) continue;
                                }

                                bool ok = ExecuteDecodedV3Action(gm, p1, p2, actId, out string rej);
                                if (!ok)
                                    Fail("ACTIVE_MASK_VS_EXEC", $"kind={kind} card=#{card.id} state={stName} act={actId} tgt={tgt} -> {rej}");
                                else
                                    Pass();

                                CheckBoardInvariants(gm, p1, p2, $"Active:{kind}/{stName}/t{tgt}");
                            }
                        }
                        catch (Exception ex)
                        {
                            Fail("ACTIVE_EXCEPTION", $"kind={kind} card=#{card.id} state={stName} -> {ex.GetType().Name}: {ex.Message}");
                        }
                    }
                }

                // =========================================================================
                // SUITE 3: Exhaustive 300 Spells x 6 Edge States (Mask vs Execution)
                // =========================================================================
                string[] spellStates = { "Normal3v3", "FullHP500", "EmptyEnemy", "EmptyAlly", "FullAlly6", "FullHand7_EmptyGrave" };
                int spellMaskChecks = 0;

                foreach (var sp in spells)
                {
                    var sop = V2CardMechanicsEngine.GetSpellOps(sp);
                    string skind = sop != null ? sop.kind : "legacy";
                    foreach (string stName in spellStates)
                    {
                        try
                        {
                            ResetBoards(gm, p1, p2, fillerPool);
                            p1.hand.Add(CloneCard(sp));

                            if (stName == "Normal3v3")
                            {
                                PlaceTestMonster(p1, 0, vanillaMon, 1);
                                PlaceTestMonster(p1, 1, highCostMon, 1);
                                var e0 = PlaceTestMonster(p2, 0, vanillaMon, 1);
                                var e1 = PlaceTestMonster(p2, 1, highCostMon, 1);
                                e1.currentDef = Mathf.Max(1, e1.baseDef / 2);
                                e1.ApplyPermBuff(3, 3);
                                PlaceTestMonster(p2, 5, vanillaMon, 1); // flank enemy
                                p1.hand.Add(CloneCard(vanillaMon));
                                p2.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                                p2.graveyard.Add(CloneCard(vanillaMon));
                                p2.activeCovenant = CloneCard(covenants[0]);
                                p2.activeLeader = CloneCard(leaders[0]);
                            }
                            else if (stName == "FullHP500")
                            {
                                p1.currentHp = 500;
                                p2.currentHp = 500;
                                PlaceTestMonster(p1, 0, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.graveyard.Add(CloneCard(vanillaMon));
                                p2.hand.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "EmptyEnemy")
                            {
                                PlaceTestMonster(p1, 0, vanillaMon, 1);
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "EmptyAlly")
                            {
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                PlaceTestMonster(p2, 5, vanillaMon, 1);
                                p2.hand.Add(CloneCard(vanillaMon));
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "FullAlly6")
                            {
                                for (int s = 0; s < 6; s++) PlaceTestMonster(p1, s, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                                p1.graveyard.Add(CloneCard(vanillaMon));
                            }
                            else if (stName == "FullHand7_EmptyGrave")
                            {
                                for (int h = 0; h < 6; h++) p1.hand.Add(CloneCard(vanillaMon));
                                PlaceTestMonster(p1, 0, vanillaMon, 1);
                                PlaceTestMonster(p2, 0, vanillaMon, 1);
                            }

                            bool[] mask = V3MasterFighterBrain.BuildLegalActionMask123(p1, p2, gm, 0);
                            // Spell is at hand index 0 -> actions 8..13
                            for (int b = 0; b < 6; b++)
                            {
                                int actId = 8 + b;
                                if (!mask[actId]) continue;
                                spellMaskChecks++;
                                bool ok = ExecuteDecodedV3Action(gm, p1, p2, actId, out string rej);
                                if (!ok)
                                    Fail("SPELL_MASK_VS_EXEC", $"spell=#{sp.id} [{sp.name}] kind={skind} state={stName} act={actId} slot={b} -> {rej}");
                                else
                                    Pass();
                                CheckBoardInvariants(gm, p1, p2, $"Spell:#{sp.id}/{skind}/{stName}");
                                break; // Spell consumed from hand[0]; test next state
                            }
                        }
                        catch (Exception ex)
                        {
                            Fail("SPELL_EXCEPTION", $"spell=#{sp.id} [{sp.name}] kind={skind} state={stName} -> {ex.GetType().Name}: {ex.Message}");
                        }
                    }
                }

                // =========================================================================
                // SUITE 4: Buff Caps, Barrier 0-ATK, & All 30 Evolving Monsters S1->S2->S3
                // =========================================================================
                ResetBoards(gm, p1, p2, fillerPool);
                var capUnit = PlaceTestMonster(p1, 0, vanillaMon, 1);
                int origDef = capUnit.baseDef;
                int origAtk = capUnit.baseAtk;
                for (int i = 0; i < 6; i++) capUnit.ApplyPermBuff(8, 14);
                for (int i = 0; i < 5; i++) capUnit.HealDefense(20);
                Assert(capUnit.baseDef == origDef + MonsterInstance.MaxPermBonusDef, "S4_BUFF_CAP", $"Expected baseDef={origDef + 15}, got {capUnit.baseDef}");
                Assert(capUnit.currentDef == origDef + MonsterInstance.MaxPermBonusDef, "S4_BUFF_CAP", $"Expected currentDef={origDef + 15}, got {capUnit.currentDef}");
                Assert(capUnit.GetEffectiveAtk(null, p1) == origAtk + MonsterInstance.MaxPermBonusAtk, "S4_BUFF_CAP", $"Expected effAtk={origAtk + 10}, got {capUnit.GetEffectiveAtk(null, p1)}");

                var barUnit = PlaceTestMonster(p1, 1, vanillaBarrier, 1);
                barUnit.ApplyPermBuff(99, 99);
                Assert(barUnit.GetEffectiveAtk(null, p1) == 0, "S4_BARRIER_ATK", $"Barrier got ATK={barUnit.GetEffectiveAtk(null, p1)}");

                foreach (var ec in evolvingMonsters)
                {
                    ResetBoards(gm, p1, p2, fillerPool);
                    var eu = PlaceTestMonster(p1, 0, ec, 1);
                    int s1Def = eu.baseDef;
                    var spec = V2CardMechanicsEngine.GetEvoStagesSpec(ec);

                    // Silence pauses evolution without erasing progress
                    eu.silencedTurns = 1;
                    V2CardMechanicsEngine.AdvanceEvolution(p1, p2, eu, ec.evo_cond, ec.evo_target_s2);
                    Assert(eu.evoStage == 1 && eu.evoProgress == 0, "S4_EVO_SILENCE", $"#{ec.id} evolved while silenced!");
                    eu.silencedTurns = 0;

                    // Evolve S1 -> S2
                    V2CardMechanicsEngine.AdvanceEvolution(p1, p2, eu, ec.evo_cond, ec.evo_target_s2);
                    Assert(eu.evoStage == 2 && eu.evoEvolvedThisTurn, "S4_EVO_S2", $"#{ec.id} failed S1->S2 (stage={eu.evoStage})");
                    Assert(eu.baseDef == spec.stages[0].def, "S4_EVO_S2_DEF", $"#{ec.id} S2 baseDef={eu.baseDef} != {spec.stages[0].def}");

                    // Max 1 evolve per turn gate
                    V2CardMechanicsEngine.AdvanceEvolution(p1, p2, eu, ec.evo_cond, ec.evo_target_s3);
                    Assert(eu.evoStage == 2, "S4_EVO_1_PER_TURN", $"#{ec.id} double-evolved in 1 turn!");

                    // Next turn: Evolve S2 -> S3
                    eu.evoEvolvedThisTurn = false;
                    V2CardMechanicsEngine.AdvanceEvolution(p1, p2, eu, ec.evo_cond, ec.evo_target_s3);
                    Assert(eu.evoStage == 3, "S4_EVO_S3", $"#{ec.id} failed S2->S3 (stage={eu.evoStage})");
                    Assert(eu.baseDef == spec.stages[1].def, "S4_EVO_S3_DEF", $"#{ec.id} S3 baseDef={eu.baseDef} != {spec.stages[1].def}");

                    // Hard cap at Stage 3
                    eu.evoEvolvedThisTurn = false;
                    V2CardMechanicsEngine.AdvanceEvolution(p1, p2, eu, ec.evo_cond, 99);
                    Assert(eu.evoStage == 3, "S4_EVO_CAP", $"#{ec.id} exceeded Stage 3!");
                }

                // =========================================================================
                // SUITE 5: 25 Full Headless AI-vs-AI Matches using Real master_fighter_v3.bytes
                // =========================================================================
                var brain = V3MasterFighterBrain.Load("master_fighter_v3", preferFp16: false);
                Assert(brain != null && brain.Core != null, "S5_BRAIN_LOAD", "Failed to load V3Brains/master_fighter_v3.bytes");
                int totalAiActions = 0;
                int totalAiRejections = 0;
                int totalEvolutionsInFuzz = 0;

                if (brain != null && brain.Core != null)
                {
                    var rng = new System.Random(20261209);
                    for (int g = 0; g < 25; g++)
                    {
                        ResetBoards(gm, p1, p2, fillerPool);
                        p1.currentHp = 500; p2.currentHp = 500;
                        p1.power = 0; p1.currentMana = 0;
                        p2.power = 0; p2.currentMana = 0;

                        // Build diverse 40-card decks including Evolving monsters, spells, covenants, leaders, envs
                        foreach (var pl in new[] { p1, p2 })
                        {
                            pl.deck.Clear();
                            pl.baseDeck.Clear();
                            pl.hand.Clear();
                            pl.graveyard.Clear();
                            pl.deck.Add(CloneCard(leaders[rng.Next(leaders.Count)]));
                            pl.deck.Add(CloneCard(covenants[rng.Next(covenants.Count)]));
                            pl.deck.Add(CloneCard(envs[rng.Next(envs.Count)]));
                            for (int i = 0; i < 8; i++) pl.deck.Add(CloneCard(spells[rng.Next(spells.Count)]));
                            for (int i = 0; i < 4; i++) pl.deck.Add(CloneCard(barriers[rng.Next(barriers.Count)]));
                            for (int i = 0; i < 6; i++) pl.deck.Add(CloneCard(evolvingMonsters[rng.Next(evolvingMonsters.Count)]));
                            while (pl.deck.Count < 40) pl.deck.Add(CloneCard(combatMonsters[rng.Next(combatMonsters.Count)]));
                            // Shuffle
                            for (int i = pl.deck.Count - 1; i > 0; i--)
                            {
                                int j = rng.Next(i + 1);
                                var tmp = pl.deck[i]; pl.deck[i] = pl.deck[j]; pl.deck[j] = tmp;
                            }
                            foreach (var dc in pl.deck) pl.baseDeck.Add(CloneCard(dc));
                        }
                        for (int i = 0; i < 5; i++) p1.DrawCard();
                        for (int i = 0; i < 6; i++) p2.DrawCard();

                        gm.currentTurn = 1;
                        gm.isPlayerTurn = true;
                        gm.currentPhase = GamePhase.ActionPhase;

                        for (int turn = 1; turn <= 36; turn++)
                        {
                            if (!p1.IsAlive || !p2.IsAlive) break;
                            gm.currentTurn = turn;
                            gm.isPlayerTurn = (turn % 2 == 1);
                            var actor = gm.isPlayerTurn ? p1 : p2;
                            var opp = gm.isPlayerTurn ? p2 : p1;

                            if (opp.teamImmuneTurns > 0) opp.teamImmuneTurns--;
                            bool skipDraw = (turn == 1) || (turn == 2);
                            actor.StartTurn(turn, skipDraw);
                            if (turn == 2) actor.currentMana += 1;

                            cs.TriggerStartOfTurnPassives(actor, opp);
                            V2CardMechanicsEngine.ApplyLeaderStartOfTurn(actor, opp);
                            V2CardMechanicsEngine.ApplyCovenantStartOfTurn(actor, opp, turn);
                            if (!p1.IsAlive || !p2.IsAlive) break;

                            var rejected = new HashSet<int>();
                            int stepCount = 0;
                            while (stepCount < 16 && p1.IsAlive && p2.IsAlive)
                            {
                                bool[] mask = V3MasterFighterBrain.BuildLegalActionMask123(actor, opp, gm, stepCount);
                                foreach (int r in rejected) if (r > 0 && r < mask.Length) mask[r] = false;

                                int act = brain.SelectAction(actor, opp, mask, out float vEst, out float lProb, out float conf, stepCount);
                                if (float.IsNaN(vEst) || float.IsInfinity(vEst))
                                    Fail("S5_BRAIN_NAN", $"Game {g} T{turn}: NaN/Inf value estimate");
                                if (act == 0) break;

                                totalAiActions++;
                                bool ok = false;
                                string rej = "";
                                try
                                {
                                    ok = ExecuteDecodedV3Action(gm, actor, opp, act, out rej);
                                }
                                catch (Exception ex)
                                {
                                    rej = $"EXCEPTION {ex.GetType().Name}: {ex.Message}";
                                }

                                if (!ok)
                                {
                                    totalAiRejections++;
                                    rejected.Add(act);
                                    Fail("FUZZ_EXEC_REJECTED", $"Game {g} T{turn} step={stepCount} act={act} -> {rej}");
                                    if (rejected.Count >= 6) break;
                                }
                                else
                                {
                                    Pass();
                                    stepCount++;
                                    CheckBoardInvariants(gm, p1, p2, $"FuzzG{g}T{turn}s{stepCount}a{act}");
                                }
                            }

                            // Track evolutions reached
                            foreach (var pl in new[] { p1, p2 })
                            {
                                for (int s = 0; s < 6; s++)
                                {
                                    var m = pl.slots[s]?.currentMonster;
                                    if (m != null && m.IsAlive && m.isEvolving && m.evoStage >= 2)
                                        totalEvolutionsInFuzz++;
                                }
                            }

                            if (!p1.IsAlive || !p2.IsAlive) break;
                            RunCoroutineSync(cs.ExecuteCombatPhaseAnimated(actor, opp, gm.activeEnvironment, null));
                            V2CardMechanicsEngine.ApplyTurnEndV2Rules(actor, opp, turn);
                            CheckBoardInvariants(gm, p1, p2, $"FuzzEoT_G{g}T{turn}");
                        }
                    }
                }

                // Write structured report to scratch folder
                var sb = new StringBuilder();
                sb.AppendLine("=== UNITY 1,500-CARD GAMEPLAY PARITY & FUZZ AUDIT REPORT ===");
                sb.AppendLine($"Passed Assertions : {passed}");
                sb.AppendLine($"Failed Assertions : {failed}");
                sb.AppendLine($"Active Checks     : {activeMaskChecks} (across {activeKindSample.Count} active kinds x {activeStates.Length} edge states)");
                sb.AppendLine($"Spell Checks      : {spellMaskChecks} (across {spells.Count} spells x {spellStates.Length} edge states)");
                sb.AppendLine($"Fuzz AI Actions   : {totalAiActions} | Rejections: {totalAiRejections} | Evolved Unit Turns Observed: {totalEvolutionsInFuzz}");
                sb.AppendLine("\n--- BUG BUCKETS ---");
                if (bugBuckets.Count == 0) sb.AppendLine("  ZERO BUGS FOUND!");
                foreach (var kv in bugBuckets.OrderByDescending(x => x.Value))
                    sb.AppendLine($"  {kv.Key,-30} : {kv.Value}");
                sb.AppendLine("\n--- DETAILED FAILURES (up to 400) ---");
                foreach (var f in failures) sb.AppendLine("  " + f);

                string outPath = @"C:\Users\mohamed\.gemini\antigravity\brain\563354c0-e245-4d96-8865-0100275477f6\scratch\unity_parity_audit_report.txt";
                Directory.CreateDirectory(Path.GetDirectoryName(outPath));
                File.WriteAllText(outPath, sb.ToString(), Encoding.UTF8);
                Debug.Log(sb.ToString());
                Debug.Log($"[PARITY_AUDIT_COMPLETE] passed={passed} failed={failed} report={outPath}");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(host);
            }
        }
    }
}
