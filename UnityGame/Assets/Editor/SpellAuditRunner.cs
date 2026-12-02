using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using MonsterCardGame.Core;
using MonsterCardGame.Data;

namespace MonsterCardGame.Editor
{
    public static class SpellAuditRunner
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
                Debug.LogError($"[SPELL_TEST_FAIL] {label}");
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
                var dummy = new CardData
                {
                    id = 1000 + i,
                    name = $"Filler_{i}",
                    cardType = CardType.Monster,
                    card_type = "monster",
                    cost = 4,
                    atk = 6,
                    def = 10
                };
                p.deck.Add(dummy);
                p.baseDeck.Add(dummy);
            }
            p.hand = new List<CardData>();
            p.graveyard = new List<CardData>();
            return p;
        }

        private static MonsterInstance PutMonster(PlayerState owner, int slotIdx, int id, int cost, int atk, int def, string v2Json = "", string passives = "")
        {
            var cd = new CardData
            {
                id = id,
                name = $"Mon_{id}",
                cardType = CardType.Monster,
                card_type = "monster",
                cost = cost,
                atk = atk,
                def = def,
                tribe = "Warriors",
                element = "Fire",
                description = passives,
                v2_ops_json = v2Json
            };
            var inst = new MonsterInstance(cd, 1) { canAttack = true };
            owner.slots[slotIdx].ClearSlot();
            owner.slots[slotIdx].PlaceMonster(inst);
            return inst;
        }

        private static void ClearBoard(PlayerState p)
        {
            if (p?.slots == null) return;
            foreach (var s in p.slots) s?.ClearSlot();
        }

        [MenuItem("Tools/DeckGame/Run Spell Audit Tests")]
        public static void RunAll()
        {
            passed = 0;
            failed = 0;

            var host = new GameObject("SpellAuditHost");
            try
            {
                var gm = host.AddComponent<GameManager>();
                var cs = host.AddComponent<CombatSystem>();
                typeof(GameManager).GetProperty("Instance").SetValue(null, gm);
                typeof(CombatSystem).GetProperty("Instance").SetValue(null, cs);

                var p1 = MakePlayer(host, "Caster", true);
                var p2 = MakePlayer(host, "Target", false);
                gm.humanPlayer = p1;
                gm.aiPlayer = p2;
                gm.currentTurn = 4;

                // Load ALL 300 Spells (171..470) from cards_10000.json
                var jsonAsset = Resources.Load<TextAsset>("cards_10000");
                Assert(jsonAsset != null && !string.IsNullOrEmpty(jsonAsset.text), "Loaded cards_10000.json");
                var root = JsonUtility.FromJson<AllCardsDatabaseWrapper>(jsonAsset.text);
                Assert(root != null && root.cards != null, "Parsed cards_10000 catalog wrapper");
                var spells = new Dictionary<int, CardData>();
                if (root != null && root.cards != null)
                {
                    foreach (var c in root.cards)
                    {
                        if (c == null) continue;
                        if (c.cardType == CardType.Spell || string.Equals(c.card_type, "spell", StringComparison.OrdinalIgnoreCase))
                        {
                            c.cardType = CardType.Spell;
                            if (c.id >= 171 && c.id <= 470)
                            {
                                SpellDatabase.NormalizeSpellMetadata(c);
                                spells[c.id] = c;
                            }
                        }
                    }
                }
                Assert(spells.Count == 300, $"Loaded 300 V2 Spells (found {spells.Count})");

                // 0. Check every single one of 300 Spells deserializes cleanly & has a non-empty kind
                foreach (var kv in spells)
                {
                    var op = V2CardMechanicsEngine.GetSpellOps(kv.Value);
                    Assert(op != null && !string.IsNullOrEmpty(op.kind), $"Parse Spell #{kv.Key} {kv.Value.name}");
                }

                // 1. copy_enemy_hand (#277 -1 Mana, #341 2 cards -2 Mana)
                p1.hand.Clear(); p2.hand.Clear();
                p2.hand.Add(new CardData { id = 5001, name = "EnemySpell", cardType = CardType.Spell, card_type = "spell", cost = 4 });
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[277], -1), "#277 copy_enemy_hand exec");
                Assert(p1.hand.Count == 1 && p1.GetEffectiveCardCost(p1.hand[0]) == 3, $"#277 cost discount (got {p1.hand.Count}, cost={(p1.hand.Count > 0 ? p1.GetEffectiveCardCost(p1.hand[0]) : -1)})");
                p1.hand.Clear();
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[341], -1), "#341 copy_enemy_hand 2x -2");
                Assert(p1.hand.Count == 2 && p1.GetEffectiveCardCost(p1.hand[0]) == 2 && p1.GetEffectiveCardCost(p1.hand[1]) == 2, "#341 2 cards discounted by 2");

                // 2. detonate_dots (#282 x1 + draw 2, #286 x2 + leech)
                ClearBoard(p1); ClearBoard(p2);
                var dotEnemy = PutMonster(p2, 0, 5002, 3, 5, 50);
                dotEnemy.burnDmg = 5; dotEnemy.poisonDmg = 4; dotEnemy.bleedDmg = 3; // total = 12
                p1.hand.Clear(); p1.currentHp = 300;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[282], -1), "#282 detonate_dots exec");
                Assert(dotEnemy.currentDef == 38 && p1.hand.Count == 2, $"#282 def={dotEnemy.currentDef} hand={p1.hand.Count}");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[286], -1), "#286 detonate_dots x2 leech");
                Assert(dotEnemy.currentDef == 14 && p1.currentHp == 324, $"#286 def={dotEnemy.currentDef} hp={p1.currentHp}");

                // 3. drain_enemy_mana (#214, #226)
                ClearBoard(p2);
                var strongE = PutMonster(p2, 1, 5003, 5, 12, 20);
                p2.lockedManaNext = 0; p1.currentMana = 5;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[214], -1), "#214 drain_enemy_mana exec");
                Assert(p2.lockedManaNext == 2 && p1.currentMana == 7, $"#214 locked={p2.lockedManaNext} mana={p1.currentMana}");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[226], -1), "#226 drain_enemy_mana+freeze");
                Assert(p2.lockedManaNext == 5 && strongE.frozenTurns >= 1, $"#226 locked={p2.lockedManaNext} frozen={strongE.frozenTurns}");

                // 4. grave_to_hand (#391: -12 HP, 2 cards -1 Mana)
                p1.hand.Clear(); p1.graveyard.Clear(); p1.currentHp = 400;
                p1.graveyard.Add(new CardData { id = 11, name = "DeadMon1", cardType = CardType.Monster, card_type = "monster", cost = 5 });
                p1.graveyard.Add(new CardData { id = 174, name = "DeadSpell", cardType = CardType.Spell, card_type = "spell", cost = 3 });
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[391], -1), "#391 grave_to_hand exec");
                Assert(p1.currentHp == 388 && p1.hand.Count == 2 && p1.GetEffectiveCardCost(p1.hand[0]) == 4 && p1.GetEffectiveCardCost(p1.hand[1]) == 2,
                    $"#391 hp={p1.currentHp} hand={p1.hand.Count}");

                // 5. shifting_curse (#284 10 dmg enemy_only -> ticks & jumps on death)
                ClearBoard(p1); ClearBoard(p2);
                var host1 = PutMonster(p2, 0, 5004, 2, 4, 8);
                var host2 = PutMonster(p2, 1, 5005, 3, 5, 25);
                var safeAlly = PutMonster(p1, 0, 5006, 3, 5, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[284], 0), "#284 shifting_curse exec");
                Assert(host1.shiftingCurseDmg == 10 && host1.shiftingCurseEnemyOnly, "#284 inflicted 10 curse");
                cs.TriggerStartOfTurnPassives(p2, p1);
                Assert(!host1.IsAlive && host2.shiftingCurseDmg == 10 && safeAlly.shiftingCurseDmg == 0,
                    $"#284 jumped to host2={host2.shiftingCurseDmg} ally={safeAlly.shiftingCurseDmg}");

                // 6. counter_betrayal (#213) & counter_stand_alone (#219)
                p2.activeCovenant = new CardData { id = 71, name = "TestCov", cardType = CardType.Covenant, card_type = "covenant", v2_ops_json = "{}" };
                p2.covenantDestroyed = false; p2.leaderBetrayedTurns = 0; p1.currentHp = 200;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[213], -1), "#213 counter_betrayal exec");
                Assert(p1.currentHp == 160 && p2.activeCovenant == null && p2.covenantDestroyed && p2.leaderBetrayedTurns == 2, "#213 self40+shatter+betray");
                p2.leaderMutedTurns = 0; p2.covenantMutedTurns = 0;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[219], -1), "#219 counter_stand_alone exec");
                Assert(p2.leaderMutedTurns == 3 && p2.covenantMutedTurns == 3, $"#219 dur={p2.leaderMutedTurns}/{p2.covenantMutedTurns}");

                // 7. dmg_single fields: #206 cap=2, #238 bonus_if_dmg, #174 leech, #243 overkill, #450 mana_on_kill
                ClearBoard(p2);
                var bigE = PutMonster(p2, 0, 5007, 5, 6, 30);
                p1.currentMana = 20;
                Assert(!gm.IsSpellPlayable(p1, p2, spells[206], out _), "#206 IsSpellPlayable blocks when only cost>2 enemy exists");
                var cheapE = PutMonster(p2, 1, 5008, 2, 4, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[206], -1), "#206 targets cost<=2");
                Assert(cheapE.frozenTurns >= 1 && bigE.frozenTurns == 0, "#206 froze cheap enemy only");

                ClearBoard(p2);
                var wounded = PutMonster(p2, 0, 5009, 3, 5, 40);
                wounded.currentDef = 35; // wounded < baseDef 40
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[238], 0), "#238 bonus_if_dmg exec");
                Assert(wounded.currentDef == 7, $"#238 expected 35-28=7 got {wounded.currentDef}");

                p1.currentHp = 200; p2.currentHp = 300;
                wounded.currentDef = 10;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[243], 0), "#243 overkill exec (22 dmg on 10 DEF)");
                Assert(!wounded.IsAlive && p2.currentHp == 288, $"#243 enemyHp={p2.currentHp}");

                var fragE = PutMonster(p2, 2, 5010, 2, 4, 5);
                p1.currentHp = 200;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[174], 2), "#174 leech exec");
                Assert(!fragE.IsAlive && p1.currentHp == 208, $"#174 leech p1Hp={p1.currentHp}");

                var fragE2 = PutMonster(p2, 2, 5011, 2, 4, 10);
                p1.currentMana = 5;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[450], 2), "#450 mana_on_kill exec");
                Assert(!fragE2.IsAlive && p1.currentMana == 6, $"#450 mana={p1.currentMana}");

                // 8. aoe_enemy (#220 cnt=2, #469 face=26, #200 leech+heal) & melt_enemy_def (#225 aoe+dmg)
                ClearBoard(p2);
                var mA = PutMonster(p2, 0, 5012, 2, 2, 30);
                var mB = PutMonster(p2, 1, 5013, 4, 10, 40);
                var mC = PutMonster(p2, 2, 5014, 5, 12, 50);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[220], -1), "#220 aoe_enemy cnt=2");
                Assert(mA.frozenTurns == 0 && mA.rootedTurns == 0 && mB.frozenTurns == 2 && mB.rootedTurns == 2 && mC.frozenTurns == 2 && mC.rootedTurns == 2,
                    $"#220 freeze+root strongest 2 only mA=({mA.frozenTurns}/{mA.rootedTurns}) mB=({mB.frozenTurns}/{mB.rootedTurns}) mC=({mC.frozenTurns}/{mC.rootedTurns})");

                p2.currentHp = 300;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[469], -1), "#469 face=26 exec");
                Assert(p2.currentHp == 274, $"#469 enemyHp={p2.currentHp}");

                ClearBoard(p2);
                var mel1 = PutMonster(p2, 0, 5015, 2, 5, 40);
                var mel2 = PutMonster(p2, 1, 5016, 2, 5, 40);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[225], -1), "#225 melt_enemy_def aoe+dmg");
                Assert(mel1.currentDef == 6 && mel2.currentDef == 6, $"#225 40->20-14=6 got {mel1.currentDef}/{mel2.currentDef}");

                // 9. execute_enemy (#257 splash, #285 poison_all, #392 sac)
                ClearBoard(p1); ClearBoard(p2);
                var sacA = PutMonster(p1, 0, 5017, 2, 5, 10);
                var exTarget = PutMonster(p2, 0, 5018, 5, 8, 50);
                var bystander = PutMonster(p2, 1, 5019, 3, 5, 30);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[392], 0), "#392 execute_enemy+sac");
                Assert(!sacA.IsAlive && !exTarget.IsAlive, "#392 sacrificed ally & executed enemy");
                var exT2 = PutMonster(p2, 0, 5020, 4, 8, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[257], 0), "#257 execute+splash");
                Assert(!exT2.IsAlive && bystander.currentDef == 16, $"#257 splash def={bystander.currentDef}");
                var exT3 = PutMonster(p2, 0, 5021, 4, 8, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[285], 0), "#285 execute+poison_all");
                Assert(!exT3.IsAlive && bystander.poisonDmg == 6, $"#285 poison_all={bystander.poisonDmg}");

                // 10. buff_ally & aoe_ally keywords + fallback + req_skill (#421)
                ClearBoard(p1); ClearBoard(p2);
                var al = PutMonster(p1, 0, 5022, 3, 8, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[191], 0), "#191 fallback +2/+2");
                Assert(al.baseAtk + al.bonusAtk == 10 && al.currentDef == 22, $"#191 stats={al.baseAtk + al.bonusAtk}/{al.currentDef}");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[180], 0), "#180 purify imm no +2/+2");
                Assert(al.statusImmune && al.currentDef == 22, $"#180 statusImmune={al.statusImmune} def={al.currentDef}");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[310], 0), "#310 tauntGranted");
                Assert(V2CardMechanicsEngine.IsMonsterTaunt(al), "#310 IsMonsterTaunt true");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[322], 0), "#322 stealthGranted");
                Assert(al.IsStealthed && gm.GetValidSpellEnemies(p1).Count == 0, "#322 IsStealthed blocks GetValidSpellEnemies");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[426], 0), "#426 bypass 75% pierce");
                Assert(V2CardMechanicsEngine.GetUnitPiercePct(al, p1) == 75, "#426 pierce=75");

                p1.usedSkillThisTurn = false; p1.currentMana = 20;
                Assert(!gm.IsSpellPlayable(p1, p2, spells[421], out _), "#421 blocked before skill used");
                p1.usedSkillThisTurn = true;
                Assert(gm.IsSpellPlayable(p1, p2, spells[421], out _) && gm.CastSpell(p1, p2, spells[421], 0), "#421 playable & casts after skill");

                // 11. mind_control (#340 temporary EOT return, #347 V2 permanent)
                ClearBoard(p1); ClearBoard(p2);
                var vic = PutMonster(p2, 2, 5023, 3, 7, 15);
                p1.currentMana = 20;
                Assert(gm.IsSpellPlayable(p1, p2, spells[340], out _), "#340 playable");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[340], 2), "#340 temporary mind_control exec");
                Assert(p2.slots[2].currentMonster == null && p1.slots[0].currentMonster == vic, "#340 moved to p1");
                V2CardMechanicsEngine.ApplyTurnEndV2Rules(p1, p2, 4);
                Assert(p1.slots[0].currentMonster == null && p2.slots[2].currentMonster == vic, "#340 returned to p2 at EOT");

                var bigVic = PutMonster(p2, 3, 5024, 7, 12, 30);
                p1.currentMana = 20;
                Assert(gm.IsSpellPlayable(p1, p2, spells[347], out _), "#347 V2 Absolute Mind Control playable with 0 allies");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[347], 3), "#347 perm mind_control exec");
                V2CardMechanicsEngine.ApplyTurnEndV2Rules(p1, p2, 4);
                Assert(p1.slots[0].currentMonster == bigVic && p2.slots[3].currentMonster == null, "#347 stays permanently after EOT");

                // 12. double_skill_1t (#439 free), echo_next_spell (#465 +5 sp), random_bolts (#470 spells->1 Mana)
                ClearBoard(p1); ClearBoard(p2);
                var skUnit = PutMonster(p1, 0, 5025, 3, 5, 15);
                p1.turnSkillCostDiscount = 0; p1.currentMana = 20;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[439], 0), "#439 double_skill_1t free");
                Assert(skUnit.doubleSkillOneTurn && p1.turnSkillCostDiscount >= 5, "#439 discount active");
                Assert(cs.GetActiveSkillCost(p1, p2, 0, "Strike (Cost 3 Mana)") == 0, "#439 skill discounted to 0 Mana");

                var echoTarget = PutMonster(p2, 0, 5026, 4, 5, 60);
                p1.nextSpellRepeats = 0; p1.nextSpellBonusPower = 0; p1.currentMana = 20;
                Assert(gm.CastSpell(p1, p2, spells[465], -1), "#465 Grand Echo cast");
                Assert(p1.nextSpellRepeats == 1 && p1.nextSpellBonusPower == 5, "#465 queued echo + 5 bonus sp");
                Assert(gm.CastSpell(p1, p2, spells[450], 0), "#450 echoed with +5 sp"); // #450 deals 16 + 5 = 21 dmg x 2 = 42
                Assert(echoTarget.currentDef == 18 && p1.nextSpellBonusPower == 0, $"#465+#450 expected def=18 got {echoTarget.currentDef}, spCleared={p1.nextSpellBonusPower}");

                p1.hand.Clear();
                var hSpell = new CardData { id = 469, name = "Cost8Spell", cardType = CardType.Spell, card_type = "spell", cost = 8 };
                p1.hand.Add(hSpell);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[470], -1), "#470 disc_spells_to_1 exec");
                Assert(p1.GetEffectiveCardCost(hSpell) == 1, $"#470 hand spell discounted to 1 (got {p1.GetEffectiveCardCost(hSpell)})");

                // 13. revive_board (#402 from_enemy, full DEF), clone_board (#345 stealth), spy_plant_spell (#271), trigger_lb (#386)
                ClearBoard(p1); ClearBoard(p2);
                p1.graveyard.Clear(); p2.graveyard.Clear();
                p2.graveyard.Add(new CardData { id = 55, name = "EnemyFallen", cardType = CardType.Monster, card_type = "monster", cost = 5, atk = 10, def = 25 });
                Assert(gm.IsSpellPlayable(p1, p2, spells[402], out _), "#402 playable when only enemy graveyard has monster");
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[402], -1), "#402 from_enemy revive");
                Assert(p1.slots[0].IsOccupied && p1.slots[0].currentMonster.currentDef == 25, $"#402 revived full DEF={p1.slots[0].currentMonster?.currentDef}");

                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[345], 0), "#345 clone_board stealth");
                Assert(p1.slots[1].IsOccupied && p1.slots[1].currentMonster.IsStealthed, "#345 clone has stealth");

                ClearBoard(p2);
                var adjVictim = PutMonster(p2, 0, 5027, 2, 5, 20);
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[271], 1), "#271 spy_plant_spell on slot 1");
                Assert(p2.slots[1].IsOccupied && p2.slots[1].currentMonster.spyParasiteDmg == 3 && p2.slots[1].currentMonster.spyParasitePoison, "#271 Spy Parasite stats");
                cs.TriggerStartOfTurnPassives(p2, p1);
                Assert(adjVictim.currentDef == 17 && adjVictim.poisonDmg > 0, $"#271 Spy ticked adj def={adjVictim.currentDef} poison={adjVictim.poisonDmg}");

                ClearBoard(p1);
                var lbMon = PutMonster(p1, 0, 5028, 3, 6, 15, "{\"passives\":[{\"kind\":\"lb_mana\",\"v1\":2}]}");
                p1.currentMana = 3;
                Assert(V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, spells[386], 0), "#386 trigger_lb on lb_mana unit");
                Assert(lbMon.IsAlive && p1.currentMana == 5, $"#386 triggered lb_mana without killing mon (mana={p1.currentMana})");

                // 14. Sweep ALL 300 Spells end-to-end execution without exceptions
                int swept = 0;
                foreach (var kv in spells)
                {
                    ClearBoard(p1); ClearBoard(p2);
                    p1.hand.Clear(); p2.hand.Clear();
                    p1.graveyard.Clear(); p2.graveyard.Clear();
                    p1.activeCovenant = null; p2.activeCovenant = new CardData { id = 71, name = "SweepCov", cardType = CardType.Covenant, v2_ops_json = "{}" };
                    p1.currentHp = 500; p2.currentHp = 500;
                    p1.power = 10; p2.power = 10;
                    p1.currentMana = 20; p2.currentMana = 10;
                    p1.usedSkillThisTurn = true;
                    PutMonster(p1, 0, 8101, 2, 6, 20);
                    PutMonster(p1, 1, 8102, 3, 8, 25);
                    PutMonster(p2, 0, 8201, 2, 6, 20);
                    PutMonster(p2, 1, 8202, 4, 9, 25);
                    p1.graveyard.Add(new CardData { id = 12, name = "SweepDeadA", cardType = CardType.Monster, card_type = "monster", cost = 2, atk = 5, def = 10 });
                    p2.graveyard.Add(new CardData { id = 13, name = "SweepDeadE", cardType = CardType.Monster, card_type = "monster", cost = 3, atk = 6, def = 12 });
                    p2.hand.Add(new CardData { id = 14, name = "EnemyHandCard", cardType = CardType.Monster, card_type = "monster", cost = 3, atk = 5, def = 8 });

                    bool ok = V2CardMechanicsEngine.TryExecuteV2Spell(p1, p2, kv.Value, 0);
                    Assert(ok, $"All-300 Spell Sweep #{kv.Key} {kv.Value.name}");
                    swept++;
                }
                Assert(swept == 300, $"Swept all 300 Spells cleanly (swept={swept})");

                Debug.Log($"[SPELL_AUDIT_SUMMARY] PASSED={passed} FAILED={failed}");
                if (failed > 0)
                {
                    throw new Exception($"SpellAuditRunner FAILED {failed} assertions!");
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
