using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.Editor
{
    public static class CovenantAuditRunner
    {
        private static int passed = 0;
        private static int failed = 0;

        private static void Assert(bool cond, string label)
        {
            if (cond)
            {
                passed++;
            }
            else
            {
                failed++;
                Debug.LogError($"[COV_TEST_FAIL] {label}");
            }
        }

        private static PlayerState MakePlayer(GameObject host, string name, bool isHuman)
        {
            var go = new GameObject(name);
            go.transform.SetParent(host.transform);
            var p = go.AddComponent<PlayerState>();
            p.playerName = name;
            p.maxHp = 500;
            p.currentHp = 500;
            p.power = 10;
            p.currentMana = 10;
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
            for (int i = 0; i < 20; i++)
            {
                var dummy = new CardData { id = 1000 + i, name = $"Filler_{i}", cardType = CardType.Monster, card_type = "monster", cost = 2, atk = 5, def = 8 };
                p.deck.Add(dummy);
                p.baseDeck.Add(dummy);
            }
            p.hand = new List<CardData>();
            p.graveyard = new List<CardData>();
            return p;
        }

        private static CardData MakeMonster(int id, int cost, int atk, int def, string passives = "", string tribe = "Warriors")
        {
            return new CardData
            {
                id = id,
                name = $"Mon_{id}",
                cardType = CardType.Monster,
                card_type = "monster",
                cost = cost,
                atk = atk,
                def = def,
                tribe = tribe,
                element = "Fire",
                description = passives
            };
        }

        private static bool PlayCovFresh(PlayerState p, CardData cov, string label)
        {
            p.currentMana = 20;
            p.cardsPlayedThisTurn = 0;
            p.hand.Add(cov);
            bool ok = V2CardMechanicsEngine.PlayCovenantCard(p, cov);
            Assert(ok, label);
            return ok;
        }

        [MenuItem("Tools/DeckGame/Run Covenant Audit Tests")]
        public static void RunAll()
        {
            passed = 0;
            failed = 0;

            var jsonAsset = Resources.Load<TextAsset>("cards_10000");
            Assert(jsonAsset != null && !string.IsNullOrEmpty(jsonAsset.text), "Loaded cards_10000.json");
            var root = JsonUtility.FromJson<AllCardsDatabaseWrapper>(jsonAsset.text);
            Assert(root != null && root.cards != null, "Parsed cards_10000 catalog wrapper");

            var covById = new Dictionary<int, CardData>();
            foreach (var c in root.cards)
            {
                if (c == null) continue;
                if (c.cardType == CardType.Covenant || string.Equals(c.card_type, "covenant", StringComparison.OrdinalIgnoreCase))
                {
                    c.cardType = CardType.Covenant;
                    covById[c.id] = c;
                }
            }
            Assert(covById.Count == 100, $"Expected 100 Covenants in cards_10000.json, got {covById.Count}");

            // Ensure every single Covenant parses non-null V2CovenantOps
            foreach (var kv in covById)
            {
                var ops = V2CardMechanicsEngine.GetCovenantOps(kv.Value);
                Assert(ops != null, $"Covenant #{kv.Key} {kv.Value.name} failed GetCovenantOps");
            }

            // Prepare headless GameManager & CombatSystem for round/turn resolution
            var host = new GameObject("CovTestHost");
            var gm = host.AddComponent<GameManager>();
            var cs = host.AddComponent<CombatSystem>();
            typeof(GameManager).GetProperty("Instance").SetValue(null, gm);
            typeof(CombatSystem).GetProperty("Instance").SetValue(null, cs);

            try
            {
                var p1 = MakePlayer(host, "Human", true);
                var p2 = MakePlayer(host, "AI", false);
                gm.humanPlayer = p1;
                gm.aiPlayer = p2;
                gm.isPlayerTurn = true;
                gm.currentTurn = 1;
                gm.currentPhase = GamePhase.ActionPhase;

                // 1. rew_atk (#79), rew_def (#75), self_atk_pen (#71), self_def_pen (#91), rew_stat_pct (#118), self_atk_pct_pen (#115), self_def_pct_pen (#137)
                var mon = MakeMonster(501, 2, 10, 10);
                var inst = new MonsterInstance(mon, 1);
                p1.slots[0].PlaceMonster(inst);
                p1.hand.Add(covById[118]); // ban_self_spells, rew_def=10, rew_stat_pct=20
                Assert(V2CardMechanicsEngine.PlayCovenantCard(p1, covById[118]), "#118 plays cleanly");
                Assert(inst.GetEffectiveAtk(null, p1) == 12, $"#118 ATK 10 + 20% = 12 (got {inst.GetEffectiveAtk(null, p1)})");
                Assert(inst.baseDef == 22 && inst.currentDef == 22, $"#118 DEF 10 + 10 + 20% = 22 (got {inst.baseDef}/{inst.currentDef})");
                // Ban self spells check
                var atkSpell = new CardData { id = 241, name = "TestBolt", cardType = CardType.Spell, card_type = "spell", cost = 1, spellPower = 10, v2_ops_json = "{\"kind\":\"dmg_leader\",\"v1\":10}" };
                Assert(!gm.IsSpellPlayable(p1, p2, atkSpell, out _), "#118 ban_self_spells blocks spell");

                // Stand Alone mute restores DEF temporarily, then StartTurn unmutes and re-applies DEF!
                p1.covenantMutedTurns = 2;
                V2CardMechanicsEngine.SyncCovenantBoardEffects(p1);
                Assert(inst.baseDef == 10 && inst.GetEffectiveAtk(null, p1) == 10, $"Stand Alone mute restores stats cleanly (DEF={inst.baseDef}, ATK={inst.GetEffectiveAtk(null, p1)})");
                p1.covenantMutedTurns = 0;
                V2CardMechanicsEngine.SyncCovenantBoardEffects(p1);
                Assert(inst.baseDef == 22 && inst.GetEffectiveAtk(null, p1) == 12, $"Unmute re-applies Covenant #118 (DEF={inst.baseDef})");

                // self_def_pct_pen (#137: -20% DEF on already-on-board monster + on-summon)
                p1.hand.Add(covById[137]);
                p1.currentMana = 10;
                Assert(V2CardMechanicsEngine.PlayCovenantCard(p1, covById[137]), "#137 equips over #118 cleanly");
                Assert(inst.baseDef == 8 && inst.currentDef == 8, $"#137 -20% DEF on 10 DEF monster = 8 (got {inst.baseDef}/{inst.currentDef})");

                // 2. self_def_cap (#138: DEF cannot exceed 1, plus AddBonusDef cap, plus Oblivion restore)
                p1.hand.Add(covById[138]);
                p1.currentMana = 10;
                Assert(V2CardMechanicsEngine.PlayCovenantCard(p1, covById[138]), "#138 equips cleanly");
                Assert(inst.baseDef == 1 && inst.currentDef == 1, $"#138 caps DEF at 1 (got {inst.baseDef}/{inst.currentDef})");
                inst.AddBonusDef(5);
                Assert(inst.baseDef == 1 && inst.currentDef == 1, $"#138 keeps AddBonusDef capped at 1 (got {inst.baseDef}/{inst.currentDef})");
                Assert(inst.GetEffectiveAtk(null, p1) == 16, $"#138 +6 ATK gives 16 ATK (got {inst.GetEffectiveAtk(null, p1)})");
                var mon2 = MakeMonster(502, 2, 5, 12);
                p1.hand.Add(mon2);
                Assert(p1.SummonMonster(mon2, 1, 1), "Summon mon2 under #138");
                var inst2 = p1.slots[1].currentMonster;
                Assert(inst2.canAttack, "#138 rew_haste grants rush on summon");
                Assert(inst2.currentDef == 1, $"#138 caps summoned monster DEF at 1 (got {inst2.currentDef})");
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, true);
                Assert(inst2.baseDef == 12 && inst2.currentDef == 12, $"Removing #138 restores DEF to 12 (got {inst2.baseDef}/{inst2.currentDef})");
                p1.slots[1].ClearSlot();

                // 3. rew_burn (#91), rew_poison (#101), rew_bleed (#102) MUST NOT hurt ally, MUST inflict on enemy hit!
                p1.activeCovenant = null;
                inst.burnDmg = 0; inst.poisonDmg = 0; inst.bleedDmg = 0;
                var enemyMon = MakeMonster(601, 2, 5, 30);
                var enemyInst = new MonsterInstance(enemyMon, 1);
                p2.slots[0].PlaceMonster(enemyInst);

                p1.hand.Add(covById[91]); // self_def_pen=2, rew_burn=3
                V2CardMechanicsEngine.PlayCovenantCard(p1, covById[91]);
                Assert(inst.burnDmg == 0 && inst.poisonDmg == 0 && inst.bleedDmg == 0, "#91 MUST NOT put burnDmg on own monsters");
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p1, inst, p2, enemyInst, 10);
                Assert(enemyInst.burnDmg == 3, $"#91 inflicts +3 Burn on hit (got {enemyInst.burnDmg})");

                p1.hand.Add(covById[102]); // rew_bleed=3
                V2CardMechanicsEngine.PlayCovenantCard(p1, covById[102]);
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p1, inst, p2, enemyInst, 10);
                Assert(inst.bleedDmg == 0 && enemyInst.bleedDmg == 3, $"#102 inflicts +3 Bleed on hit (enemy bleed={enemyInst.bleedDmg}, self={inst.bleedDmg})");
                int preBleedDef = enemyInst.currentDef;
                cs.TriggerStartOfTurnPassives(p2, p1);
                Assert(enemyInst.currentDef == preBleedDef - 6, $"Start-of-turn ticks Burn(3)+Bleed(3)=6 (pre={preBleedDef}, post={enemyInst.currentDef})");

                // 4. ban_self_dots (#73) + rew_cleanse (#73)
                p1.hand.Add(covById[73]);
                V2CardMechanicsEngine.PlayCovenantCard(p1, covById[73]);
                int preEnemyPoison = enemyInst.poisonDmg;
                var pSpell = new CardData { id = 9991, name = "VenomBolt", cardType = CardType.Spell, card_type = "spell", cost = 1, v2_ops_json = "{\"kind\":\"poison_enemy\",\"v1\":5}" };
                V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, pSpell, 0);
                Assert(enemyInst.poisonDmg == preEnemyPoison, "#73 ban_self_dots blocks poison_enemy spell");
                inst.burnDmg = 4; inst.poisonDmg = 3; inst.bleedDmg = 2; inst.frozenTurns = 2; inst.canAttack = false;
                V2CardMechanicsEngine.ApplyCovenantPreTurnCleanse(p1);
                Assert(inst.burnDmg == 0 && inst.poisonDmg == 0 && inst.bleedDmg == 0 && inst.frozenTurns == 0, "#73 rew_cleanse clears all negative ailments before DoTs tick");

                // 5. rew_reflect (#111=4), rew_reflect_pct (#119=40%), ban_face_attack (#119), ban_face_spell (#111)
                PlayCovFresh(p1, covById[111], "#111 plays cleanly"); // ban_face_spell, rew_reflect=4
                Assert(!gm.IsSpellPlayable(p1, p2, atkSpell, out _), "#111 ban_face_spell blocks pure dmg_leader spell");
                int hpBeforeMixed = p2.currentHp;
                var mixedFace = new CardData { id = 9992, name = "MixedBlast", cardType = CardType.Spell, card_type = "spell", cost = 1, v2_ops_json = "{\"kind\":\"aoe_enemy\",\"v1\":5,\"face_match\":true}" };
                V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, mixedFace, 0);
                Assert(p2.currentHp == hpBeforeMixed, "#111 ban_face_spell blocks face_match damage on AoE spell");

                int enemyAtkPre = enemyInst.currentDef;
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p2, enemyInst, p1, inst, 10);
                Assert(enemyInst.currentDef == enemyAtkPre - 4, $"#111 reflects 4 damage back to attacker (pre={enemyAtkPre}, post={enemyInst.currentDef})");

                PlayCovFresh(p1, covById[119], "#119 plays cleanly"); // ban_face_attack, rew_reflect_pct=40
                inst.canAttack = true;
                p1.slots[2].PlaceMonster(new MonsterInstance(MakeMonster(503, 1, 6, 10), 0) { canAttack = true });
                Assert(!cs.ResolveCombatTargetForLane(2, p1, p2, null, out _, out _, out _), "#119 ban_face_attack blocks open-lane direct Commander attack");
                Assert(cs.ResolveCombatTargetForLane(0, p1, p2, null, out _, out _, out _), "#119 allows attacking occupied lane 0");
                int enemyReflPre = enemyInst.currentDef;
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p2, enemyInst, p1, inst, 10);
                Assert(enemyInst.currentDef == enemyReflPre - 4, $"#119 reflects 40% of 10 = 4 (pre={enemyReflPre}, post={enemyInst.currentDef})");
                p1.slots[2].ClearSlot();

                // 6. rew_leech_pct (#76=25% works, #78=50% blocked by ban_self_heal)
                p1.currentHp = 400;
                PlayCovFresh(p1, covById[76], "#76 plays cleanly");
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p1, inst, p2, enemyInst, 20);
                Assert(p1.currentHp == 405, $"#76 +25% leech heals +5 HP on 20 dmg (hp={p1.currentHp})");
                PlayCovFresh(p1, covById[78], "#78 plays cleanly");
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(p1, inst, p2, enemyInst, 20);
                Assert(p1.currentHp == 405, $"#78 ban_self_heal prevents HP recovery (hp={p1.currentHp})");

                // 7. rew_taunt (#116): open lane attacks redirect to Taunted ally!
                PlayCovFresh(p1, covById[116], "#116 plays cleanly");
                Assert(inst.covTauntApplied, "#116 sets covTauntApplied on ally");
                p2.slots[3].PlaceMonster(new MonsterInstance(MakeMonster(602, 2, 7, 10), 0) { canAttack = true });
                bool p2CanAtk = cs.ResolveCombatTargetForLane(3, p2, p1, null, out int redirSlot, out bool directLeader, out _);
                Assert(p2CanAtk && !directLeader && redirSlot == 0, $"#116 Taunt intercepts AI lane 3 -> redirects to Taunted slot 0 (dir={directLeader}, target={redirSlot})");
                p2.slots[3].ClearSlot();

                // 8. rew_dmg_reduce (#113=8) applies to spells too!
                PlayCovFresh(p2, covById[113], "#113 plays cleanly");
                int eDefBefore = enemyInst.currentDef;
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, true); // undo ban_self_spells from #116
                var sDmg = new CardData { id = 9993, name = "ArcBolt", cardType = CardType.Spell, card_type = "spell", cost = 1, v2_ops_json = "{\"kind\":\"dmg_single\",\"v1\":12}" };
                V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, sDmg, 0);
                Assert(enemyInst.currentDef == eDefBefore - 4, $"#113 rew_dmg_reduce=8 reduces 12 spell dmg -> 4 (before={eDefBefore}, after={enemyInst.currentDef})");
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p2, true);

                // 9. ban_normal_attack (#160), rew_double_skill (#160), ban_skill_gt1 (#87), single_attacker_turn (#154), self_hp_on_attack (#96)
                PlayCovFresh(p1, covById[160], "#160 plays cleanly");
                Assert(V2CardMechanicsEngine.IsNormalAttackBanned(p1) && !cs.HasAnyLegalAttacker(p1, p2, null), "#160 bans normal attacks");
                Assert(inst.GetMaxUsesPerSkill(p1) == 2, "#160 rew_double_skill allows 2 skill uses");

                inst.actives = new List<string> { "[2 Mana] Heavy Blast", "[1 Mana] Light Tap" };
                PlayCovFresh(p1, covById[87], "#87 plays cleanly");
                p1.currentMana = 10;
                Assert(cs.GetAbilityState(p1, p2, 0, 0, out _, out _) != CombatSystem.AbilityReadyState.Ready, "#87 ban_skill_gt1 blocks 2-Mana skill");
                Assert(cs.GetAbilityState(p1, p2, 0, 1, out _, out _) == CombatSystem.AbilityReadyState.Ready, "#87 allows 1-Mana skill");

                PlayCovFresh(p1, covById[154], "#154 plays cleanly");
                Assert(V2CardMechanicsEngine.IsSingleAttackerTurn(p1), "#154 single_attacker_turn active");

                PlayCovFresh(p1, covById[96], "#96 plays cleanly");
                Assert(V2CardMechanicsEngine.GetSelfHpOnAttack(p1) == 8, "#96 self_hp_on_attack=8");

                // 10. Full-Round Cadence (#89 discard_cheapest_2t + rew_disrupt_eot, #143 rew_extra_draw + sac_every_2nd, #121 rew_steal_copy spell -1 Mana, #168 skip_every_3rd, #127 delay_leader_turn5, #99 turn_limit_lose, #94 ally_dmg_eot, #81 self_hp_init_loss)
                p1.currentHp = 450;
                PlayCovFresh(p1, covById[81], "#81 plays cleanly");
                Assert(p1.currentHp == 435, $"#81 self_hp_init_loss=15 immediately reduces currentHp 450 -> 435 (got {p1.currentHp})");
                Assert(p2.lockedManaNext == 1, $"#81 rew_enemy_mana_loss=1 locks AI next turn Mana immediately (got {p2.lockedManaNext})");

                // #127 delay_leader_turn5 + #121 rew_steal_copy on fullRound=2 (human currentTurn=3 AND AI currentTurn=4!)
                p1.activeLeader = new CardData { id = 20, name = "Leader20", cardType = CardType.Leader, card_type = "leader", tribe = "Warriors", v2_ops_json = "{\"aura_atk\":5}" };
                PlayCovFresh(p1, covById[127], "#127 plays cleanly");
                gm.currentTurn = 7; // fullRound 4 (< 5)
                Assert(!V2CardMechanicsEngine.IsLeaderActiveForPlayer(p1), "#127 locks leader on fullRound 4 (T7)");
                gm.currentTurn = 9; // fullRound 5
                Assert(V2CardMechanicsEngine.IsLeaderActiveForPlayer(p1), "#127 unlocks leader on fullRound 5 (T9)");

                // Test steal_copy spell discount on human fullRound 2 (currentTurn = 3!)
                p2.hand.Clear();
                p2.hand.Add(atkSpell); // cost 1 Spell
                int hBeforeSteal = p1.hand.Count;
                gm.currentTurn = 3; // Human's 2nd turn!
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 3);
                Assert(p1.hand.Count == hBeforeSteal + 1, $"#127 rew_steal_copy steals on human fullRound 2 (T3). Hand {hBeforeSteal}->{p1.hand.Count}");
                Assert(p1.GetEffectiveCardCost(p1.hand[p1.hand.Count - 1]) == 0, $"Copied spell gets -1 Mana discount (effCost={p1.GetEffectiveCardCost(p1.hand[p1.hand.Count - 1])})");

                // Test #89 discard_cheapest_2t on fullRound 2 (currentTurn = 3)
                p1.hand.Clear();
                p1.hand.Add(new CardData { id = 8001, name = "ExpensiveCard", cardType = CardType.Monster, card_type = "monster", cost = 5 });
                p1.hand.Add(new CardData { id = 8002, name = "CheapCard", cardType = CardType.Monster, card_type = "monster", cost = 1 });
                PlayCovFresh(p1, covById[89], "#89 plays cleanly");
                p2.hand.Clear();
                p2.hand.Add(new CardData { id = 8003, name = "OppCard", cardType = CardType.Monster, card_type = "monster", cost = 3 });
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 3);
                Assert(p1.hand.Count == 1 && p1.hand[0].id == 8001, "#89 discard_cheapest_2t discards cost-1 CheapCard on Human T3");
                Assert(p2.hand.Count == 0, "#89 rew_disrupt_eot discards OppCard on Human T3");

                // Test #143 rew_extra_draw + #94 self_hp_turn (start) + ally_dmg_eot (end)
                p1.hand.Clear();
                PlayCovFresh(p1, covById[143], "#143 plays cleanly");
                int hPreDraw = p1.hand.Count;
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 1);
                Assert(p1.hand.Count == hPreDraw + 1, $"#143 rew_extra_draw=1 draws extra card on StartOfTurn (count {hPreDraw}->{p1.hand.Count})");

                PlayCovFresh(p1, covById[94], "#94 plays cleanly"); // self_hp_turn=15, ally_dmg_eot=6
                int hpPreTurn = p1.currentHp;
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 1);
                Assert(p1.currentHp == hpPreTurn - 15, $"#94 self_hp_turn=15 triggers at StartOfTurn ({hpPreTurn}->{p1.currentHp})");
                int defPreEot = inst.currentDef;
                V2CardMechanicsEngine.ApplyTurnEndV2Rules(p1, p2, 1);
                Assert(inst.currentDef == defPreEot - 6, $"#94 ally_dmg_eot=6 damages allies at EndOfTurn ({defPreEot}->{inst.currentDef})");

                // Test #168 skip_every_3rd on BOTH P1 (T5) and AI (T6)
                gm.currentTurn = 1;
                PlayCovFresh(p1, covById[168], "#168 plays cleanly");
                gm.currentTurn = 5; // P1 round 3
                Assert(!V2CardMechanicsEngine.CanPlayerPlayAnyCard(p1, out _), "#168 blocks P1 plays on fullRound 3 (T5)");
                Assert(V2CardMechanicsEngine.IsNormalAttackBanned(p1), "#168 blocks P1 attacks on fullRound 3 (T5)");
                gm.currentTurn = 3; // P1 round 2
                Assert(V2CardMechanicsEngine.CanPlayerPlayAnyCard(p1, out _), "#168 allows P1 plays on fullRound 2 (T3)");

                // Test #99 turn_limit_lose=10 allows fullRound 10 (T19), loses on fullRound 11 (T21)
                gm.currentTurn = 1;
                PlayCovFresh(p1, covById[99], "#99 plays cleanly");
                p1.currentHp = 300;
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 19);
                Assert(p1.IsAlive, "#99 survives fullRound 10 (T19)");
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 21);
                Assert(!p1.IsAlive, "#99 triggers instant defeat on fullRound 11 (T21 > 10)");

                // Reset phase after instant defeat test
                gm.currentPhase = GamePhase.ActionPhase;
                gm.currentTurn = 1;

                // Test #142 ban_self_revive & #117 max_board_self=2 blocking rew_token_turn
                p1.currentHp = 400;
                PlayCovFresh(p1, covById[142], "#142 plays cleanly");
                p1.graveyard.Add(mon);
                var revSpell = new CardData { id = 300, name = "Resurrect", cardType = CardType.Spell, card_type = "spell", cost = 2, spellType = SpellType.ReviveFromGraveyard, v2_ops_json = "{\"kind\":\"revive_board\",\"v1\":1}" };
                Assert(!gm.IsSpellPlayable(p1, p2, revSpell, out _), "#142 ban_self_revive blocks revive spell");

                // Clear active Covenant & test max_board_self + rew_token_turn cap
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, false);
                Assert(V2CardMechanicsEngine.CountAliveBoardMonsters(p1) <= 1, "Pre-check board count");
                var capTokenCov = new CardData
                {
                    id = 9999,
                    name = "TestCapTokenCov",
                    cardType = CardType.Covenant,
                    card_type = "covenant",
                    cost = 1,
                    v2_ops_json = "{\"max_board_self\":2,\"rew_token_turn\":3}"
                };
                PlayCovFresh(p1, capTokenCov, "capTokenCov plays cleanly");
                V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 1);
                Assert(V2CardMechanicsEngine.CountAliveBoardMonsters(p1) == 2, $"max_board_self=2 caps rew_token_turn at 2 total slots (got {V2CardMechanicsEngine.CountAliveBoardMonsters(p1)})");

                // Test #95 self_hp_extra_spell_dmg=25 inside CastSpell once per cast
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, false);
                p1.currentHp = 400;
                p1.currentMana = 10;
                p1.hand.Add(covById[95]);
                V2CardMechanicsEngine.PlayCovenantCard(p1, covById[95]);
                p1.hand.Add(atkSpell);
                Assert(gm.CastSpell(p1, p2, atkSpell), "Cast spell under #95 succeeds");
                Assert(p1.currentHp == 375, $"#95 self_hp_extra_spell_dmg=25 deducts 25 HP once per spell (got {p1.currentHp})");

                // 11. Exhaustive Smoke Sweep across ALL 100 Covenants (#71..#170)
                V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, false);
                int swept = 0;
                foreach (var kv in covById)
                {
                    gm.currentPhase = GamePhase.ActionPhase;
                    gm.currentTurn = 2; // fullRound 1
                    p1.maxHp = 500; p1.currentHp = 500;
                    p1.power = 10; p1.currentMana = 10;
                    p1.maxHandSize = 7;
                    p1.covPermHpLost = 0;
                    p1.cardsPlayedThisTurn = 0;
                    p1.monstersSummonedThisTurn = 0;
                    p1.lastCovEnemyManaLockTurn = -1;
                    p2.maxHp = 500; p2.currentHp = 500; p2.lockedManaNext = 0;
                    for (int s = 0; s < 6; s++) { p1.slots[s].ClearSlot(); p2.slots[s].ClearSlot(); }
                    p1.hand.Clear(); p2.hand.Clear();
                    var probeA = new MonsterInstance(MakeMonster(9001, 2, 10, 10), 1);
                    var probeB = new MonsterInstance(MakeMonster(9002, 2, 8, 25), 1);
                    p1.slots[0].PlaceMonster(probeA);
                    p2.slots[0].PlaceMonster(probeB);
                    p1.hand.Add(kv.Value);
                    p2.hand.Add(MakeMonster(9003, 2, 5, 5));

                    bool ok = V2CardMechanicsEngine.PlayCovenantCard(p1, kv.Value, bypassPlayLimit: true);
                    Assert(ok, $"All-100 Sweep: Play #{kv.Key} {kv.Value.name}");
                    V2CardMechanicsEngine.ApplyCovenantPreTurnCleanse(p1);
                    V2CardMechanicsEngine.ApplyCovenantStartOfTurn(p1, p2, 3); // fullRound 2 (even cadence)
                    V2CardMechanicsEngine.OnCovenantCombatHitDealt(p1, probeA, p2, probeB, 10);
                    V2CardMechanicsEngine.OnCovenantCombatHitDealt(p2, probeB, p1, probeA, 8);
                    V2CardMechanicsEngine.ApplyTurnEndV2Rules(p1, p2, 3);
                    V2CardMechanicsEngine.RemoveActiveCovenantEffects(p1, false);
                    Assert(p1.activeCovenant == null && p1.maxHandSize == 7, $"All-100 Sweep cleanup #{kv.Key}");
                    swept++;
                }
                Assert(swept == 100, $"Swept all 100 Covenants cleanly (swept={swept})");

                Debug.Log($"[COV_AUDIT_SUMMARY] PASSED={passed} FAILED={failed}");
                if (failed > 0)
                {
                    throw new Exception($"CovenantAuditRunner FAILED {failed} assertions!");
                }
            }
            finally
            {
                typeof(GameManager).GetProperty("Instance").SetValue(null, null);
                typeof(CombatSystem).GetProperty("Instance").SetValue(null, null);
                UnityEngine.Object.DestroyImmediate(host);
            }
        }
    }
}
