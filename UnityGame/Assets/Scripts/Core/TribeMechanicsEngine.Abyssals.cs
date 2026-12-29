using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Dedicated Tribe-Path Abyssals Mechanics (tr_ab_* — 43 cards, 86 unique ops) for Unity.
    /// 1-to-1 mirror of Arena_Lab_V2/engine/abyssals_mechanics.py.
    /// </summary>
    public static partial class TribeMechanicsEngine
    {
        private static bool IsAbyssal(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null &&
                   string.Equals(u.data.tribe, "Abyssals", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingAbyssals(PlayerState p, MonsterInstance exclude = null)
        {
            var res = new List<MonsterInstance>();
            foreach (var u in Living(p))
                if (IsAbyssal(u) && u != exclude) res.Add(u);
            return res;
        }

        private static bool AbHasPositiveBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            return u.tauntGranted || u.stealthGranted || u.stealthTurns > 0 || u.tempTurnAtk > 0
                || u.statusImmuneTurns > 0 || u.doubleStrike || u.tempMcDoubleStrike
                || u.trAbEvadeCharges > 0 || u.trAbTempDr > 0;
        }

        private static bool AbGrantEvade1(MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.IsBarrier) return false;
            if (u.trAbEvadeCharges <= 0) { u.trAbEvadeCharges = 1; return true; }
            return false;
        }

        private static void AbReduceCurrentDef(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || u.currentDef <= 1 || amt <= 0) return;
            u.currentDef = Mathf.Max(1, u.currentDef - amt);
        }

        private static bool AbStripOneBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive || !AbHasPositiveBuff(u)) return false;
            if (u.trAbEvadeCharges > 0) { u.trAbEvadeCharges = 0; return true; }
            if (u.trAbTempDr > 0) { u.trAbTempDr = 0; return true; }
            StripOneBuff(u);
            return true;
        }

        private static void GrantAbTempDefNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.trAbTempDefNext += amt;
        }

        private static void GrantAbTempAtkNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.tempTurnAtk += amt;
            u.trAbTempAtkNext += amt;
        }

        private static MonsterInstance AbStrongestNonBarrier(List<MonsterInstance> list)
        {
            var nb = list.FindAll(e => e != null && e.IsAlive && !e.IsBarrier);
            return nb.Count > 0 ? Strongest(nb) : null;
        }

        private static MonsterInstance AbSpawnToken(PlayerState owner, PlayerState opp, string name, int atk, int deff, bool taunt, int preferredSlot = -1)
        {
            if (owner == null || owner.slots == null) return null;
            var slotsToTry = new List<int>();
            if (preferredSlot >= 0 && preferredSlot < owner.slots.Length) slotsToTry.Add(preferredSlot);
            for (int sl = 0; sl < owner.slots.Length; sl++)
                if (sl != preferredSlot) slotsToTry.Add(sl);
            foreach (int sl in slotsToTry)
            {
                if (IsEmptyLane(owner, sl))
                {
                    var cd = new CardData
                    {
                        id = 99910, name = name, cardType = CardType.Monster, card_type = "monster",
                        element = "Dark", tribe = "Abyssals", role = taunt ? "Defender" : "Attacker",
                        tier_num = 1, cost = 1, atk = atk, def = deff
                    };
                    var tok = new MonsterInstance(cd, CurrentTurn) { isSummonedSpawn = true, tauntGranted = taunt };
                    owner.slots[sl].PlaceMonster(tok);
                    return tok;
                }
            }
            return null;
        }

        private static MonsterInstance AbSpawnMirrorShard(PlayerState owner, PlayerState opp, int preferredSlot = -1)
            => AbSpawnToken(owner, opp, "Mirror Shard", 3, 5, true, preferredSlot);

        private static MonsterInstance AbSpawnAbyssalOoze(PlayerState owner, PlayerState opp, int preferredSlot = -1)
            => AbSpawnToken(owner, opp, "Abyssal Ooze", 3, 6, false, preferredSlot);

        private static bool AbValidStatusTarget(MonsterInstance u)
            => u != null && u.IsAlive && !u.IsBarrier && !u.statusImmune && u.statusImmuneTurns <= 0;

        private static void AbNotifyStatus(PlayerState srcSide, PlayerState oppSide, MonsterInstance target, string kind)
        {
            if (target == null || !target.IsAlive) return;
            foreach (var h in LivingAbyssals(srcSide))
            {
                if (!h.IsAlive || h.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(h);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_ab_499_p1" && (kind == "silence" || kind == "contagion") && OnceTurn(h, "tr_ab_499_p1"))
                    {
                        if (target.IsAlive) DamageUnit(oppSide, srcSide, target, 2, h);
                        var others = LivingAbyssals(srcSide, h);
                        if (others.Count > 0) Strongest(others).tempTurnAtk += 2;
                    }
                    else if (pa.kind == "tr_ab_987_p2" && (kind == "silence" || kind == "sleep") && OnceTurn(h, "tr_ab_987_p2"))
                    {
                        var st = Strongest(Living(oppSide));
                        if (st != null) AbReduceCurrentDef(st, 2);
                    }
                    else if (pa.kind == "tr_ab_1061_p1" && (kind == "silence" || kind == "sleep" || kind == "contagion") && OnceTurn(h, "tr_ab_1061_p1"))
                    {
                        var unrooted = Living(oppSide).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0);
                        if (unrooted.Count > 0) ApplyRoot(oppSide, Strongest(unrooted), 1);
                        var st = Strongest(Living(oppSide));
                        if (st != null) AbReduceCurrentDef(st, 2);
                    }
                }
            }
        }

        private static void AbNotifyMill(PlayerState srcSide, PlayerState oppSide)
        {
            if (srcSide == null) return;
            if (srcSide.trAb1152P1Turn != CurrentTurn)
            {
                bool has1152 = LivingAbyssals(srcSide).Exists(h => h.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1152_p1") == true);
                if (has1152)
                {
                    srcSide.trAb1152P1Turn = CurrentTurn;
                    HealLeader(srcSide, 3);
                    var wk = Weakest(LivingAbyssals(srcSide));
                    if (wk != null && wk.trAb1152DefGained < 6)
                    {
                        int add = Mathf.Min(2, 6 - wk.trAb1152DefGained);
                        wk.baseDef += add; wk.currentDef += add; wk.trAb1152DefGained += add;
                    }
                }
            }
            foreach (var h in LivingAbyssals(srcSide))
            {
                if (!h.IsAlive || h.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(h);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_ab_987_p2" && OnceTurn(h, "tr_ab_987_p2"))
                    {
                        var st = Strongest(Living(oppSide));
                        if (st != null) AbReduceCurrentDef(st, 2);
                    }
                    else if (pa.kind == "tr_ab_1061_p1" && OnceTurn(h, "tr_ab_1061_p1"))
                    {
                        var unrooted = Living(oppSide).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0);
                        if (unrooted.Count > 0) ApplyRoot(oppSide, Strongest(unrooted), 1);
                        var st = Strongest(Living(oppSide));
                        if (st != null) AbReduceCurrentDef(st, 2);
                    }
                }
            }
        }

        private static void AbNotifyCopySuccess(PlayerState srcSide)
        {
            if (srcSide == null) return;
            if (srcSide.trAb1152P1Turn != CurrentTurn)
            {
                bool has1152 = LivingAbyssals(srcSide).Exists(h => h.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1152_p1") == true);
                if (has1152)
                {
                    srcSide.trAb1152P1Turn = CurrentTurn;
                    HealLeader(srcSide, 3);
                    var wk = Weakest(LivingAbyssals(srcSide));
                    if (wk != null && wk.trAb1152DefGained < 6)
                    {
                        int add = Mathf.Min(2, 6 - wk.trAb1152DefGained);
                        wk.baseDef += add; wk.currentDef += add; wk.trAb1152DefGained += add;
                    }
                }
            }
            foreach (var h in LivingAbyssals(srcSide))
            {
                if (!h.IsAlive || h.silencedTurns > 0) continue;
                if (V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1219_p2") == true && OnceTurn(h, "tr_ab_1219_p2"))
                {
                    var others = LivingAbyssals(srcSide, h);
                    AbGrantEvade1(others.Count > 0 ? Strongest(others) : h);
                }
            }
        }

        private static int AbMillOpp(PlayerState srcSide, PlayerState oppSide, int count)
        {
            if (oppSide == null || oppSide.deck == null) return 0;
            int milled = 0;
            for (int i = 0; i < count; i++)
            {
                if (oppSide.deck.Count == 0) break;
                var c = oppSide.deck[0];
                oppSide.deck.RemoveAt(0);
                if (oppSide.graveyard != null) oppSide.graveyard.Add(c);
                milled++;
            }
            if (milled > 0) AbNotifyMill(srcSide, oppSide);
            return milled;
        }

        private static bool AbCopyFromOpp(PlayerState srcSide, PlayerState oppSide, int minTier, int maxTier, string source = "deck")
        {
            if (srcSide == null || oppSide == null || srcSide.hand == null || srcSide.hand.Count >= srcSide.maxHandSize) return false;
            var pools = new List<List<CardData>>();
            if (source == "deck") { if (oppSide.deck != null) pools.Add(oppSide.deck); }
            else if (source == "grave") { if (oppSide.graveyard != null) pools.Add(oppSide.graveyard); }
            else { if (oppSide.graveyard != null) pools.Add(oppSide.graveyard); if (oppSide.deck != null) pools.Add(oppSide.deck); }
            foreach (var pool in pools)
            {
                var cands = pool.FindAll(c => c != null && c.tier_num >= minTier && c.tier_num <= maxTier);
                if (cands.Count > 0)
                {
                    var chosen = cands[UnityEngine.Random.Range(0, cands.Count)];
                    srcSide.hand.Add(chosen);
                    AbNotifyCopySuccess(srcSide);
                    return true;
                }
            }
            return false;
        }

        private static void AbApplySilence(PlayerState srcSide, PlayerState oppSide, MonsterInstance t, int dur)
        {
            if (!AbValidStatusTarget(t)) return;
            t.silencedTurns = Mathf.Max(t.silencedTurns, dur);
            AbNotifyStatus(srcSide, oppSide, t, "silence");
        }

        private static void AbApplySleep(PlayerState srcSide, PlayerState oppSide, MonsterInstance t, int dur)
        {
            if (!AbValidStatusTarget(t)) return;
            t.sleepTurns = Mathf.Max(t.sleepTurns, dur);
            AbNotifyStatus(srcSide, oppSide, t, "sleep");
        }

        private static void AbApplyContagion(PlayerState srcSide, PlayerState oppSide, MonsterInstance t, int dur)
        {
            if (!AbValidStatusTarget(t)) return;
            ApplyContagion(oppSide, t, dur);
            AbNotifyStatus(srcSide, oppSide, t, "contagion");
        }

        private static void TryAb607P1(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0 || u.trAb607Used) return;
            var enemies = Living(opponent);
            if (enemies.Count >= 3)
            {
                if (AbSpawnMirrorShard(player, opponent) != null) u.trAb607Used = true;
            }
            else if (enemies.Count >= 1 && enemies.Count <= 2)
            {
                var others = LivingAbyssals(player, u);
                if (others.Count > 0)
                {
                    var st = Strongest(others);
                    if (st != null)
                    {
                        int add = Mathf.Min(3, Mathf.Max(0, 6 - st.trAb607DefGained));
                        if (add > 0) { st.baseDef += add; st.currentDef += add; st.trAb607DefGained += add; }
                        AbGrantEvade1(st);
                        u.trAb607Used = true;
                    }
                }
            }
        }

        // =====================================================================
        // 1. ON SUMMON
        // =====================================================================
        private static void AbOnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return;
            var enemies = Living(opponent);
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_ab_819_p1" || k == "tr_ab_657_p1" || k == "tr_ab_1206_p1" || k == "tr_ab_585_p1" ||
                    k == "tr_ab_1158_p1" || k == "tr_ab_1243_p1" || k == "tr_ab_1457_p1" || k == "tr_ab_933_p1")
                    u.tauntGranted = true;
                else if (k == "tr_ab_1279_p1" || k == "tr_ab_864_p1" || k == "tr_ab_809_p1" || k == "tr_ab_1227_p1")
                    u.hasHaste = true;
                else if (k == "tr_ab_1318_p1")
                    AbGrantEvade1(u);
                else if (k == "tr_ab_671_p1")
                {
                    var st = AbStrongestNonBarrier(enemies);
                    if (st != null) AbApplyContagion(player, opponent, st, 3);
                }
                else if (k == "tr_ab_987_p1")
                {
                    var st = AbStrongestNonBarrier(enemies);
                    if (st != null) { ApplyRoot(opponent, st, 1); ApplyVulnerable(opponent, st, 1); }
                }
                else if (k == "tr_ab_1072_p1")
                    AbMillOpp(player, opponent, 2);
                else if (k == "tr_ab_912_p1")
                {
                    if (enemies.Exists(e => e.frozenTurns > 0 || e.sleepTurns > 0 || e.contagionTurns > 0))
                        u.stealthTurns = Mathf.Max(u.stealthTurns, 1);
                }
                else if (k == "tr_ab_936_p1" && enemies.Count > 0)
                {
                    int maxE = 0;
                    foreach (var e in enemies) maxE = Mathf.Max(maxE, e.GetEffectiveAtk(null));
                    int myA = u.GetEffectiveAtk(null);
                    if (maxE > myA) GrantAbTempAtkNext(u, Mathf.Clamp((maxE - myA) / 2, 1, 6));
                }
                else if (k == "tr_ab_607_p1")
                    TryAb607P1(player, opponent, u);
            }
        }

        // =====================================================================
        // 2. TURN START & TURN END
        // =====================================================================
        private static void AbOnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (u.trAbTempDefNext > 0)
                {
                    u.baseDef = Mathf.Max(1, u.baseDef - u.trAbTempDefNext);
                    u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                    u.trAbTempDefNext = 0;
                }
                if (u.trAbTempDr > 0) u.trAbTempDr = 0;
                if (u.trAbTempTaunt)
                {
                    u.trAbTempTaunt = false;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                    bool perm = ops?.passives != null && ops.passives.Exists(pa => pa != null &&
                        (pa.kind == "taunt" || pa.kind == "tr_ab_819_p1" || pa.kind == "tr_ab_657_p1" ||
                         pa.kind == "tr_ab_1206_p1" || pa.kind == "tr_ab_585_p1" || pa.kind == "tr_ab_1158_p1" ||
                         pa.kind == "tr_ab_1243_p1" || pa.kind == "tr_ab_1457_p1" || pa.kind == "tr_ab_933_p1"));
                    if (!perm) u.tauntGranted = false;
                }
                if (u.trAbTempAtkNext > 0) { u.tempTurnAtk += u.trAbTempAtkNext; u.trAbTempAtkNext = 0; }
            }
        }

        private static void AbOnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null || otherPlayer == null) return;
            foreach (var u in LivingAbyssals(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                var enemies = Living(otherPlayer);
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind;
                    if (k == "tr_ab_671_p1" && OnceTurn(u, "tr_ab_671_eot"))
                    {
                        if (enemies.Exists(e => e.contagionTurns > 0 || e.poisonDmg > 0 || e.silencedTurns > 0))
                        {
                            var wounded = LivingAbyssals(activePlayer).FindAll(IsWounded);
                            if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 3);
                            else HealLeader(activePlayer, 2);
                        }
                    }
                    else if (k == "tr_ab_1072_p1" && OnceTurn(u, "tr_ab_1072_eot"))
                    {
                        if (otherPlayer.graveyard != null && otherPlayer.graveyard.Count >= 5)
                        {
                            var others = LivingAbyssals(activePlayer, u);
                            if (others.Count > 0) GrantAbTempAtkNext(Strongest(others), 2);
                            DamageLeader(otherPlayer, activePlayer, 2);
                        }
                    }
                    else if (k == "tr_ab_915_p1" && OnceTurn(u, "tr_ab_915_eot"))
                    {
                        if (enemies.Exists(e => e.frozenTurns > 0 || e.sleepTurns > 0 || e.silencedTurns > 0))
                        {
                            var others = LivingAbyssals(activePlayer, u);
                            if (others.Count > 0)
                            {
                                var st = Strongest(others);
                                GrantAbTempAtkNext(st, 3);
                                st.trAbTempDr = Mathf.Max(st.trAbTempDr, 2);
                            }
                        }
                        else
                        {
                            var stE = AbStrongestNonBarrier(enemies);
                            if (stE != null) ApplyWeaken(otherPlayer, stE, 2, 2);
                        }
                    }
                    else if (k == "tr_ab_1158_p2" && OnceTurn(u, "tr_ab_1158_p2"))
                    {
                        int cnt = enemies.FindAll(e => e.contagionTurns > 0).Count;
                        if (cnt > 0)
                        {
                            RestoreDef(activePlayer, u, Mathf.Min(6, cnt * 2));
                            DamageLeader(otherPlayer, activePlayer, Mathf.Min(3, cnt));
                        }
                    }
                    else if (k == "tr_ab_607_p1")
                        TryAb607P1(activePlayer, otherPlayer, u);
                    else if (k == "tr_ab_933_p2" && OnceTurn(u, "tr_ab_933_p2"))
                    {
                        int uniq = enemies.FindAll(e => e.contagionTurns > 0 || e.frozenTurns > 0 || e.sleepTurns > 0 || e.silencedTurns > 0).Count;
                        if (uniq >= 2) { RestoreDef(activePlayer, u, 6); DrawExtraCard(activePlayer, otherPlayer); }
                        else { var stE = AbStrongestNonBarrier(enemies); if (stE != null) ApplyFreeze(otherPlayer, stE, 1); }
                    }
                }
            }
        }

        // =====================================================================
        // 3. MANUAL ACTIVE SKILL HOOK
        // =====================================================================
        private static void AbOnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || opponent == null || caster == null) return;
            var abOpp = LivingAbyssals(opponent);
            if (abOpp.Count > 0)
            {
                if (opponent.trAb819P2Turn != CurrentTurn)
                {
                    var src = abOpp.Find(h => h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_819_p2") == true);
                    if (src != null)
                    {
                        opponent.trAb819P2Turn = CurrentTurn;
                        if (caster.IsAlive) DamageUnit(player, opponent, caster, 3, src);
                        AbMillOpp(opponent, player, 1);
                    }
                }
                if (opponent.trAb1152P2Turn != CurrentTurn)
                {
                    var src = abOpp.Find(h => h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1152_p2") == true);
                    if (src != null)
                    {
                        opponent.trAb1152P2Turn = CurrentTurn;
                        if (caster.IsAlive) ApplyVulnerable(player, caster, 1);
                    }
                }
                if (opponent.trAb557P1Turn != CurrentTurn)
                {
                    var src = abOpp.Find(h => h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_557_p1") == true);
                    if (src != null)
                    {
                        opponent.trAb557P1Turn = CurrentTurn;
                        if (caster.IsAlive) ApplyBurn(player, caster, 3, 2);
                        DamageLeader(player, opponent, 3);
                    }
                }
            }
            if (IsAbyssal(caster) && caster.silencedTurns <= 0 &&
                V2CardMechanicsEngine.GetMonsterOps(caster)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1219_p2") == true &&
                OnceTurn(caster, "tr_ab_1219_p2"))
            {
                var others = LivingAbyssals(player, caster);
                AbGrantEvade1(others.Count > 0 ? Strongest(others) : caster);
            }
        }

        // =====================================================================
        // 4. COMBAT ATTACK BONUS & PRE-HIT SNAPSHOTS
        // =====================================================================
        private static int AbAttackBonusDmg(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || defender == null || !attacker.IsAlive) return 0;
            int bonus = 0;
            int oppGrave = (defSide != null && defSide.graveyard != null) ? defSide.graveyard.Count : 0;
            bool oppDeckEmpty = (defSide != null && defSide.deck != null && defSide.deck.Count == 0);

            attacker.trAbPreMental = (defender.silencedTurns > 0 || defender.sleepTurns > 0 || defender.contagionTurns > 0 || defender.skillLockedTurns > 0);
            attacker.trAbPreSilSlp = (defender.silencedTurns > 0 || defender.sleepTurns > 0);
            attacker.trAbPreSlpVB = (defender.sleepTurns > 0 || defender.vulnerableTurns > 0 || defender.blindTurns > 0);
            attacker.trAbPreCSV = (defender.contagionTurns > 0 || defender.silencedTurns > 0 || defender.vulnerableTurns > 0);
            attacker.trAbPreFSS = (defender.frozenTurns > 0 || defender.sleepTurns > 0 || defender.silencedTurns > 0);
            attacker.trAbPreSFC = (defender.silencedTurns > 0 || defender.frozenTurns > 0 || defender.contagionTurns > 0);
            attacker.trAbPreCP = (defender.contagionTurns > 0 || defender.poisonDmg > 0);
            attacker.trAbPreBuffed = AbHasPositiveBuff(defender);
            attacker.trAbPreAtkHigher = (defender.GetEffectiveAtk(null) > attacker.GetEffectiveAtk(null));
            attacker.trAbPreOppGrave = oppGrave;
            attacker.trAbPreOppDeckEmpty = oppDeckEmpty;

            if (attacker.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return 0;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_ab_476_p1" && attacker.trAbPreMental && OnceTurn(attacker, "tr_ab_476_p1"))
                { bonus += 4; attacker.trAb476Armed = true; }
                else if (k == "tr_ab_687_p1" && attacker.trAbPreAtkHigher && OnceTurn(attacker, "tr_ab_687_p1"))
                { bonus += 4; attacker.trAb687Armed = true; }
                else if (k == "tr_ab_1197_p1" && attacker.trAbPreAtkHigher && OnceTurn(attacker, "tr_ab_1197_p1"))
                {
                    int diff = defender.GetEffectiveAtk(null) - attacker.GetEffectiveAtk(null);
                    bonus += Mathf.Clamp(diff / 2, 1, 5);
                    attacker.trAb1197Armed = true;
                }
                else if (k == "tr_ab_1279_p1" && attacker.trAbPreSlpVB) bonus += 4;
                else if (k == "tr_ab_1384_p1" && !defender.IsBarrier && attacker.trAbPreCSV)
                { bonus += 4; attacker.trAb1384Armed = true; }
                else if (k == "tr_ab_788_p1")
                {
                    bonus += Mathf.Min(6, oppGrave / 2);
                    if (Living(defSide).Exists(e => e.silencedTurns > 0 || e.skillLockedTurns > 0)) attacker.trTempPierce = true;
                }
                else if (k == "tr_ab_912_p1" && attacker.trAbPreFSS) { attacker.trTempPierce = true; bonus += 5; }
                else if (k == "tr_ab_533_p1" && OnceTurn(attacker, "tr_ab_533_p1"))
                {
                    if (attacker.trAbPreBuffed)
                    {
                        AbStripOneBuff(defender);
                        attacker.tempTurnAtk += 4;
                        attacker.trTempPierce = true;
                        attacker.trAb533BurnArmed = false;
                    }
                    else attacker.trAb533BurnArmed = LivingAbyssals(atkSide, attacker).Count > 0;
                }
                else if (k == "tr_ab_738_p1" && OnceTurn(attacker, "tr_ab_738_p1"))
                {
                    if (attacker.trAbPreCP) { bonus += 5; RestoreDef(atkSide, attacker, 4); attacker.trAb738ContagionArmed = false; }
                    else attacker.trAb738ContagionArmed = true;
                }
                else if (k == "tr_ab_864_p1")
                {
                    if (defender.currentDef > attacker.currentDef || HasActiveSkill(defender))
                    { attacker.trTempPierce = true; bonus += 5; }
                }
                else if (k == "tr_ab_1109_p1")
                {
                    if (LivingAbyssals(atkSide, attacker).Count > 0) attacker.tempCleave1t = true;
                }
                else if (k == "tr_ab_809_p1")
                {
                    if (defender.silencedTurns > 0 || defender.sleepTurns > 0 || defender.skillLockedTurns > 0 || defender.vulnerableTurns > 0 || oppGrave >= 8)
                    { attacker.trTempPierce = true; bonus += 5; }
                }
                else if (k == "tr_ab_1219_p1" && OnceTurn(attacker, "tr_ab_1219_p1"))
                {
                    int maxE = 0;
                    foreach (var e in Living(defSide)) maxE = Mathf.Max(maxE, e.GetEffectiveAtk(null));
                    int myA = attacker.GetEffectiveAtk(null);
                    if (maxE > myA) bonus += Mathf.Clamp((maxE - myA) / 2, 1, 6);
                    else attacker.trTempPierce = true;
                }
                else if (k == "tr_ab_636_p1")
                {
                    bonus += Mathf.Min(8, oppGrave / 2);
                    if (oppGrave >= 10 || oppDeckEmpty) { attacker.tempCleave1t = true; attacker.trTempPierce = true; }
                }
                else if (k == "tr_ab_1227_p1")
                {
                    attacker.trTempPierce = true;
                    bonus += oppDeckEmpty ? 8 : Mathf.Min(8, oppGrave / 2);
                }
            }
            return bonus;
        }

        // =====================================================================
        // 5. AFTER COMBAT ATTACK, ON UNIT DEATH & ON HIT LEADER
        // =====================================================================
        private static void AbOnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null) return;
            if (IsAbyssal(attacker) && defender != null && attacker.trAbPreSilSlp)
            {
                foreach (var h in LivingAbyssals(atkSide))
                {
                    if (h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_659_p1") == true && OnceTurn(h, "tr_ab_659_p1"))
                    {
                        var othersE = Living(defSide).FindAll(e => e != defender);
                        if (othersE.Count > 0) AbReduceCurrentDef(Strongest(othersE), 3);
                        h.trAbTempDr = Mathf.Max(h.trAbTempDr, 2);
                    }
                }
            }
            if (attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_ab_476_p1" && attacker.trAb476Armed) { attacker.trAb476Armed = false; if (defender != null && defender.IsAlive) ApplyBurn(defSide, defender, 2, 2); }
                else if (k == "tr_ab_687_p1" && attacker.trAb687Armed) { attacker.trAb687Armed = false; if (defender != null && defender.IsAlive) ApplyPoison(defSide, defender, 2); }
                else if (k == "tr_ab_1197_p1" && attacker.trAb1197Armed) { attacker.trAb1197Armed = false; if (defender != null && defender.IsAlive) AbStripOneBuff(defender); }
                else if (k == "tr_ab_1384_p1" && attacker.trAb1384Armed) { attacker.trAb1384Armed = false; if (defender != null && defender.IsAlive) ApplyBleed(defSide, defender, 2); }
                else if (k == "tr_ab_936_p2" && attacker.IsAlive && defender != null && !attacker.trAb936ShardUsed && attacker.trAbPreSFC)
                { if (AbSpawnMirrorShard(atkSide, defSide) != null) attacker.trAb936ShardUsed = true; }
                else if (k == "tr_ab_533_p1" && attacker.trAb533BurnArmed) { attacker.trAb533BurnArmed = false; if (defender != null && defender.IsAlive) ApplyBurn(defSide, defender, 3, 2); }
                else if (k == "tr_ab_738_p1" && attacker.trAb738ContagionArmed) { attacker.trAb738ContagionArmed = false; if (defender != null && defender.IsAlive) AbApplyContagion(atkSide, defSide, defender, 4); }
                else if (k == "tr_ab_1227_p1" && defender != null && defender.IsAlive) AbStripOneBuff(defender);
            }
        }

        private static void AbOnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit)
        {
            if (u == null) return;
            // #687 P2
            if (!u.isSummonedSpawn && u.silencedTurns <= 0 &&
                V2CardMechanicsEngine.GetMonsterOps(u)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_687_p2") == true)
            {
                if (LivingAbyssals(owner, u).Count > 0)
                {
                    int sl = SlotOf(owner, u);
                    AbSpawnAbyssalOoze(owner, opp, sl);
                    if (killerUnit != null && killerUnit.IsAlive) AbApplyContagion(owner, opp, killerUnit, 2);
                }
            }

            if (killerUnit == null || !killerUnit.IsAlive || killerUnit.silencedTurns > 0 || opp == null) return;
            var kops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
            if (kops?.passives == null) return;
            int deadGrave = (owner != null && owner.graveyard != null) ? owner.graveyard.Count : 0;
            bool deadDeckEmpty = (owner != null && owner.deck != null && owner.deck.Count == 0);

            foreach (var pa in kops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_ab_1279_p2" && OnceTurn(killerUnit, "tr_ab_1279_p2"))
                { AbMillOpp(opp, owner, 2); killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 1); }
                else if (k == "tr_ab_912_p1" && OnceTurn(killerUnit, "tr_ab_912_kill"))
                    HealLeader(opp, 4);
                else if (k == "tr_ab_864_p1" && OnceTurn(killerUnit, "tr_ab_864_kill"))
                { var rem = AbStrongestNonBarrier(Living(owner)); if (rem != null) AbApplySilence(opp, owner, rem, 1); }
                else if (k == "tr_ab_1109_p2" && OnceTurn(killerUnit, "tr_ab_1109_p2"))
                {
                    if (deadGrave >= 6)
                    {
                        int add = Mathf.Min(3, Mathf.Max(0, 6 - killerUnit.trAb1109Gained));
                        if (add > 0) { killerUnit.baseAtk += add; killerUnit.baseDef += add; killerUnit.currentDef += add; killerUnit.trAb1109Gained += add; }
                        HealLeader(opp, 3);
                    }
                    else AbMillOpp(opp, owner, 2);
                }
                else if (k == "tr_ab_809_p2" && OnceTurn(killerUnit, "tr_ab_809_p2"))
                {
                    if (deadDeckEmpty) { DamageLeader(owner, opp, 5); killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 1); }
                    else AbMillOpp(opp, owner, 2);
                }
                else if (k == "tr_ab_1227_p2" && OnceTurn(killerUnit, "tr_ab_1227_p2"))
                {
                    DamageLeader(owner, opp, 5);
                    AbGrantEvade1(killerUnit);
                    if (!killerUnit.trAb1227ShardUsed && AbSpawnMirrorShard(opp, owner) != null) killerUnit.trAb1227ShardUsed = true;
                }
            }
        }

        private static void AbOnHitLeader(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker)
        {
            if (attacker == null || !attacker.IsAlive || attacker.silencedTurns > 0) return;
            if (V2CardMechanicsEngine.GetMonsterOps(attacker)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1227_p2") == true &&
                OnceTurn(attacker, "tr_ab_1227_p2"))
            {
                DamageLeader(defSide, atkSide, 5);
                AbGrantEvade1(attacker);
                if (!attacker.trAb1227ShardUsed && AbSpawnMirrorShard(atkSide, defSide) != null) attacker.trAb1227ShardUsed = true;
            }
        }

        // =====================================================================
        // 6. COMBAT DR, ON DEFENDED, EVASION & ON EVADE
        // =====================================================================
        private static int AbGetCombatDmgReduce(MonsterInstance defender)
        {
            if (defender == null || !defender.IsAlive) return 0;
            int red = defender.trAbTempDr;
            if (defender.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (ops?.passives != null)
                    foreach (var pa in ops.passives)
                        if (pa != null && (pa.kind == "tr_ab_1404_p1" || pa.kind == "tr_ab_1061_p2" || pa.kind == "tr_ab_1243_p1" || pa.kind == "tr_ab_933_p1"))
                            red += 2;
            }
            return red;
        }

        private static void AbOnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null || !defender.IsAlive || defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;
            int atkEff = attacker != null ? attacker.GetEffectiveAtk(null) : 0;
            int defEff = defender.GetEffectiveAtk(null);
            int atkGrave = (atkSide != null && atkSide.graveyard != null) ? atkSide.graveyard.Count : 0;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_ab_819_p1" && OnceTurn(defender, "tr_ab_819_p1"))
                { if (attacker != null && attacker.IsAlive) AbApplySilence(defSide, atkSide, attacker, 1); }
                else if (k == "tr_ab_657_p1" && OnceTurn(defender, "tr_ab_657_p1"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, 3, defender);
                        if (attacker.IsAlive) ApplyWeaken(atkSide, attacker, 2, 1);
                    }
                }
                else if (k == "tr_ab_657_p2" && !defender.trAb657ShardUsed)
                { if (AbSpawnMirrorShard(defSide, atkSide) != null) defender.trAb657ShardUsed = true; }
                else if (k == "tr_ab_1206_p1" && OnceTurn(defender, "tr_ab_1206_p1"))
                { if (attacker != null && attacker.IsAlive) ApplyBlind(atkSide, attacker, 1); RestoreDef(defSide, defender, 3); }
                else if (k == "tr_ab_1318_p1" && OnceTurn(defender, "tr_ab_1318_p1"))
                {
                    if (attacker != null && attacker.IsAlive) AbApplyContagion(defSide, atkSide, attacker, 4);
                    var others = LivingAbyssals(defSide, defender);
                    if (others.Count > 0) RestoreDef(defSide, Weakest(others), 3);
                }
                else if (k == "tr_ab_1384_p2" && !defender.trAb1384VeilUsed)
                {
                    if (actualDealt > 0 && IsWounded(defender) && (defender.currentDef + actualDealt) >= defender.baseDef)
                    {
                        defender.trAb1384VeilUsed = true;
                        defender.stealthTurns = Mathf.Max(defender.stealthTurns, 1);
                        AbMillOpp(defSide, atkSide, 1);
                    }
                }
                else if (k == "tr_ab_585_p1" && OnceTurn(defender, "tr_ab_585_p1"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyWeaken(atkSide, attacker, 2, 2);
                    GrantAbTempAtkNext(defender, 2);
                    if (atkGrave >= 6) RestoreDef(defSide, defender, 4);
                }
                else if (k == "tr_ab_1158_p1" && actualDealt > 0 && attacker != null && attacker.IsAlive)
                {
                    string key = "tr_ab_1158_p1_" + System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(attacker);
                    if (OnceTurn(defender, key)) AbApplyContagion(defSide, atkSide, attacker, 4);
                }
                else if (k == "tr_ab_1404_p1" && OnceTurn(defender, "tr_ab_1404_p1"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyRoot(atkSide, attacker, 1);
                    if (atkEff > defEff)
                    {
                        RestoreDef(defSide, defender, 4);
                        if (attacker != null && attacker.IsAlive) ApplyBleed(atkSide, attacker, 2);
                    }
                }
                else if (k == "tr_ab_1243_p2" && OnceTurn(defender, "tr_ab_1243_p2"))
                {
                    bool preNoSkOrSil = attacker != null && (!HasActiveSkill(attacker) || attacker.silencedTurns > 0);
                    if (attacker != null && attacker.IsAlive) { AbApplySilence(defSide, atkSide, attacker, 1); ApplyBlind(atkSide, attacker, 1); }
                    RestoreDef(defSide, defender, 5);
                    if (preNoSkOrSil) DamageLeader(atkSide, defSide, 4);
                }
                else if (k == "tr_ab_1457_p1" && OnceTurn(defender, "tr_ab_1457_p1"))
                {
                    if (attacker != null && attacker.IsAlive) { AbApplyContagion(defSide, atkSide, attacker, 4); ApplyBleed(atkSide, attacker, 2); }
                    RestoreDef(defSide, defender, 5);
                    if (!defender.trAb1457OozeUsed && atkGrave >= 8 && AbSpawnAbyssalOoze(defSide, atkSide) != null)
                        defender.trAb1457OozeUsed = true;
                }
                else if (k == "tr_ab_933_p1" && actualDealt > 0 && attacker != null && attacker.IsAlive)
                {
                    string key = "tr_ab_933_p1_" + System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(attacker);
                    if (OnceTurn(defender, key)) AbApplyContagion(defSide, atkSide, attacker, 4);
                }
            }
        }

        private static int AbGetEvasionBonus(MonsterInstance u)
            => (u != null && u.IsAlive && u.trAbEvadeCharges > 0) ? 100 : 0;

        private static void AbOnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (evader == null || !evader.IsAlive) return;
            if (evader.trAbEvadeCharges > 0) evader.trAbEvadeCharges = 0;
            if (evader.silencedTurns > 0) return;
            if (V2CardMechanicsEngine.GetMonsterOps(evader)?.passives?.Exists(pa => pa != null && pa.kind == "tr_ab_1318_p1") == true &&
                OnceTurn(evader, "tr_ab_1318_p1"))
            {
                if (attacker != null && attacker.IsAlive)
                {
                    AbApplyContagion(defSide, atkSide, attacker, 4);
                    if (attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 4, evader);
                }
                var others = Living(defSide).FindAll(a => a != evader);
                if (others.Count > 0) RestoreDef(defSide, Weakest(others), 7);
            }
        }

        // =====================================================================
        // 7. ACTIVE SKILLS (34 UNIQUE tr_ab_*_a* OPS)
        // =====================================================================
        private static bool AbExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            if (op == null || string.IsNullOrEmpty(op.kind) || !op.kind.StartsWith("tr_ab_")) return false;
            string k = op.kind;
            var enemies = Living(opponent);
            var otherAbs = LivingAbyssals(player, u);
            int oppGrave = (opponent != null && opponent.graveyard != null) ? opponent.graveyard.Count : 0;
            int oppHand = (opponent != null && opponent.hand != null) ? opponent.hand.Count : 0;
            bool oppDeckEmpty = (opponent != null && opponent.deck != null && opponent.deck.Count == 0);

            if (k == "tr_ab_476_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 4, u);
                    AbMillOpp(player, opponent, 1);
                    if (otherAbs.Count > 0 && st.IsAlive) ApplyVulnerable(opponent, st, 1);
                }
                else AbMillOpp(player, opponent, 1);
            }
            else if (k == "tr_ab_582_a1")
            {
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 4, u);
                AbCopyFromOpp(player, opponent, 1, 2, "deck");
                if (otherAbs.Count > 0)
                {
                    var othersNb = Living(opponent).FindAll(e => e != st && !e.IsBarrier);
                    if (othersNb.Count > 0) AbApplySleep(player, opponent, Weakest(othersNb), 1);
                }
            }
            else if (k == "tr_ab_1098_a1")
            {
                var st = AbStrongestNonBarrier(enemies);
                if (st != null)
                {
                    bool pre = st.contagionTurns > 0 || st.silencedTurns > 0 || st.sleepTurns > 0;
                    AbApplySilence(player, opponent, st, 1);
                    ApplyVulnerable(opponent, st, 1);
                    AbMillOpp(player, opponent, 2);
                    if (pre && st.IsAlive) { DamageUnit(opponent, player, st, 4, u); HealLeader(player, 2); }
                }
                else AbMillOpp(player, opponent, 2);
            }
            else if (k == "tr_ab_499_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.contagionTurns > 0 || st.silencedTurns > 0 || st.sleepTurns > 0;
                    var snap = enemies.FindAll(e => !e.IsBarrier && HasAnyDebuff(e));
                    DamageUnit(opponent, player, st, 4, u);
                    if (pre) foreach (var e in snap) if (e.IsAlive) ApplyBurn(opponent, e, 3, 2);
                }
            }
            else if (k == "tr_ab_657_a1")
            {
                RestoreDef(player, u, 4);
                AbCopyFromOpp(player, opponent, 1, 3, "deck");
            }
            else if (k == "tr_ab_695_a1")
            {
                var st = AbStrongestNonBarrier(enemies);
                if (st != null) AbApplyContagion(player, opponent, st, 4);
                AbMillOpp(player, opponent, 1);
                if (Living(opponent).FindAll(e => e.contagionTurns > 0).Count >= 2) HealLeader(player, 3);
            }
            else if (k == "tr_ab_695_a2")
            {
                var st = AbStrongestNonBarrier(enemies);
                if (st != null)
                {
                    bool preCp = st.contagionTurns > 0 || st.poisonDmg > 0;
                    AbApplySleep(player, opponent, st, 1);
                    if (preCp) ApplyVulnerable(opponent, st, 2);
                }
            }
            else if (k == "tr_ab_1197_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool preSv = st.silencedTurns > 0 || st.vulnerableTurns > 0;
                    DamageUnit(opponent, player, st, 5, u);
                    if (st.IsAlive) ApplyBlind(opponent, st, 1);
                    if (preSv) RestoreDef(player, u, 4);
                }
            }
            else if (k == "tr_ab_1206_a1")
            {
                u.trAbTempDr = Mathf.Max(u.trAbTempDr, 2);
                var st = AbStrongestNonBarrier(enemies);
                if (st != null) AbApplySilence(player, opponent, st, 1);
            }
            else if (k == "tr_ab_1384_a1")
            {
                bool preG5 = oppGrave >= 5;
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 5, u);
                    if (st.IsAlive) { ApplyVulnerable(opponent, st, 1); if (preG5) ApplyBleed(opponent, st, 2); }
                }
            }
            else if (k == "tr_ab_900_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.contagionTurns > 0 || st.sleepTurns > 0 || st.silencedTurns > 0;
                    DamageUnit(opponent, player, st, 5, u);
                    if (pre) { if (st.IsAlive) ApplyFreeze(opponent, st, 1); RestoreDef(player, u, 4); }
                }
            }
            else if (k == "tr_ab_900_a2")
            {
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, e.frozenTurns > 0 || e.contagionTurns > 0));
                bool killedAny = false;
                foreach (var item in snap)
                {
                    if (!item.e.IsAlive) continue;
                    DamageUnit(opponent, player, item.e, item.boosted ? 7 : 4, u);
                    if (!item.e.IsAlive) killedAny = true;
                }
                if (killedAny) DrawExtraCard(player, opponent);
            }
            else if (k == "tr_ab_936_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool preBuff = AbHasPositiveBuff(st);
                    DamageUnit(opponent, player, st, 5, u);
                    if (preBuff) { if (st.IsAlive) AbStripOneBuff(st); GrantAbTempDefNext(u, 3); AbGrantEvade1(u); }
                }
            }
            else if (k == "tr_ab_1152_a1")
            {
                bool preG6 = oppGrave >= 6;
                AbCopyFromOpp(player, opponent, 1, 3, "grave_then_deck");
                if (preG6) DamageLeader(opponent, player, 3);
            }
            else if (k == "tr_ab_1158_a1")
            {
                var nonB = enemies.FindAll(e => !e.IsBarrier);
                var uninf = nonB.FindAll(e => e.contagionTurns <= 0);
                var tgt = uninf.Count > 0 ? Strongest(uninf) : (nonB.Count > 0 ? Strongest(nonB) : null);
                if (tgt != null) AbApplyContagion(player, opponent, tgt, 4);
                foreach (var e in Living(opponent)) if (e.IsAlive && e.contagionTurns > 0) DamageUnit(opponent, player, e, 3, u);
            }
            else if (k == "tr_ab_512_a1")
            {
                int gain = Mathf.Clamp(oppHand / 2, 2, 5);
                var tgt = otherAbs.Count > 0 ? Strongest(otherAbs) : u;
                if (tgt != null) { tgt.tempTurnAtk += gain; RestoreDef(player, tgt, 5); }
                if (oppHand >= 5)
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 5, u); if (st.IsAlive) ApplyBurn(opponent, st, 3, 2); }
                }
            }
            else if (k == "tr_ab_533_a1")
            {
                bool preG8 = oppGrave >= 8;
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (preG8) foreach (var e in Living(opponent)) if (e != st && e.IsAlive) DamageUnit(opponent, player, e, 4, u);
                }
            }
            else if (k == "tr_ab_557_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.silencedTurns > 0 || st.skillLockedTurns > 0 || st.vulnerableTurns > 0;
                    DamageUnit(opponent, player, st, 5, u);
                    if (pre) { if (st.IsAlive) ApplyDisarm(opponent, st, 1); AbMillOpp(player, opponent, 1); }
                }
            }
            else if (k == "tr_ab_557_a2")
            {
                var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                int cnt = Mathf.Min(2, top2.Count);
                for (int i = 0; i < cnt; i++) { ApplySkillLock(opponent, top2[i], 1); ApplyVulnerable(opponent, top2[i], 1); }
                if (otherAbs.Count >= 2) for (int i = 0; i < cnt; i++) if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], 4, u);
            }
            else if (k == "tr_ab_607_a1")
            {
                var wounded = LivingAbyssals(player).FindAll(IsWounded);
                if (wounded.Count > 0) { var wk = Weakest(wounded); RestoreDef(player, wk, 6); CleanseOne(player, opponent, wk); }
                if (oppHand > (player.hand != null ? player.hand.Count : 0)) DrawExtraCard(player, opponent);
            }
            else if (k == "tr_ab_659_a1")
            {
                var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                if (top2.Count >= 1) AbApplySleep(player, opponent, top2[0], 1);
                if (top2.Count >= 2) ApplyWeaken(opponent, top2[1], 2, 2);
            }
            else if (k == "tr_ab_659_a2")
            {
                var valid = enemies.FindAll(e => !e.IsBarrier && e.data != null && e.data.tier_num <= 4 &&
                    V2CardMechanicsEngine.GetMonsterOps(e)?.passives?.Exists(pa => pa != null && (pa.kind == "unshakeable" || pa.kind == "bounce_immune")) != true);
                if (valid.Count > 0) BounceEnemy(player, opponent, Weakest(valid));
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 6, u); if (st.IsAlive) AbApplySilence(player, opponent, st, 1); }
                }
            }
            else if (k == "tr_ab_738_a1")
            {
                var snap = enemies.FindAll(e => e.contagionTurns > 0 || e.poisonDmg > 0);
                foreach (var e in snap) if (e.IsAlive) DamageUnit(opponent, player, e, 4, u);
                if (snap.Count >= 2) foreach (var e in snap) if (e.IsAlive) ApplyAntiHeal(opponent, e, 2);
            }
            else if (k == "tr_ab_738_a2")
            {
                var st = AbStrongestNonBarrier(enemies);
                if (st != null) { AbApplyContagion(player, opponent, st, 4); ApplyPoison(opponent, st, 3); }
                AbSpawnAbyssalOoze(player, opponent);
            }
            else if (k == "tr_ab_1109_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.silencedTurns > 0 || st.sleepTurns > 0 || st.contagionTurns > 0 || st.vulnerableTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 9 : 6, u);
                }
            }
            else if (k == "tr_ab_809_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 7, u);
                    if (st.IsAlive) { AbStripOneBuff(st); ApplySkillLock(opponent, st, 1); }
                }
            }
            else if (k == "tr_ab_1061_a1")
            {
                if (oppDeckEmpty) DamageLeader(opponent, player, 4);
                else AbMillOpp(player, opponent, 2);
                var st = Strongest(Living(opponent));
                if (st != null) { DamageUnit(opponent, player, st, 5, u); if (st.IsAlive) ApplyVulnerable(opponent, st, 1); }
            }
            else if (k == "tr_ab_1061_a2")
            {
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, e.rootedTurns > 0 || e.silencedTurns > 0));
                foreach (var item in snap) if (item.e.IsAlive) DamageUnit(opponent, player, item.e, item.boosted ? 8 : 5, u);
            }
            else if (k == "tr_ab_1219_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (st.IsAlive && AbStripOneBuff(st)) RestoreDef(player, u, 5);
                }
            }
            else if (k == "tr_ab_1219_a2")
            {
                AbCopyFromOpp(player, opponent, 1, 4, "grave_then_deck");
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], 6, u);
            }
            else if (k == "tr_ab_636_a1")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], 7, u);
                int milled = AbMillOpp(player, opponent, 3);
                int missing = 3 - milled;
                if (missing > 0) DamageLeader(opponent, player, missing * 3);
                AbSpawnMirrorShard(player, opponent);
            }
            else if (k == "tr_ab_933_a1")
            {
                var slept = AbStrongestNonBarrier(enemies);
                if (slept != null) AbApplySleep(player, opponent, slept, 1);
                var snapOthers = enemies.FindAll(e => e != slept && (e.contagionTurns > 0 || e.frozenTurns > 0));
                foreach (var e in snapOthers) if (e.IsAlive) DamageUnit(opponent, player, e, 6, u);
            }
            else if (k == "tr_ab_1064_a1")
            {
                u.tauntGranted = true; u.trAbTempTaunt = true; u.trAbTempDr = Mathf.Max(u.trAbTempDr, 3);
                RestoreDef(player, u, 8);
                var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { AbApplySilence(player, opponent, top2[i], 1); ApplyRoot(opponent, top2[i], 1); }
                foreach (var e in Living(opponent)) if (e.IsAlive) DamageUnit(opponent, player, e, 6, u);
                int curG = (opponent != null && opponent.graveyard != null) ? opponent.graveyard.Count : 0;
                bool curEmpty = (opponent != null && opponent.deck != null && opponent.deck.Count == 0);
                if (curG >= 10 || curEmpty) DamageLeader(opponent, player, 4);
            }
            else if (k == "tr_ab_1160_a1")
            {
                foreach (var e in enemies) if (!e.IsBarrier) { AbApplySilence(player, opponent, e, 1); ApplyVulnerable(opponent, e, 2); }
                int milled = AbMillOpp(player, opponent, 2);
                int missing = 2 - milled;
                if (missing > 0) DamageLeader(opponent, player, missing * 3);
                foreach (var e in Living(opponent)) if (e.IsAlive) DamageUnit(opponent, player, e, 4, u);
                AbCopyFromOpp(player, opponent, 3, 6, "grave");
            }
            else return false;
            return true;
        }
    }
}
