using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Dedicated Tribe-Path Hybrids Mechanics (tr_hy_* — 43 cards, 86 unique ops) for Unity.
    /// 1-to-1 mirror of Arena_Lab_V2/engine/hybrids_mechanics.py.
    /// </summary>
    public static partial class TribeMechanicsEngine
    {
        private static bool IsHybrid(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null &&
                   string.Equals(u.data.tribe, "Hybrids", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingHybrids(PlayerState p, MonsterInstance exclude = null)
        {
            var res = new List<MonsterInstance>();
            foreach (var u in Living(p))
                if (IsHybrid(u) && u != exclude) res.Add(u);
            return res;
        }

        private static bool IsLoneHybrid(PlayerState p, MonsterInstance u)
        {
            return IsHybrid(u) && LivingHybrids(p, u).Count == 0;
        }

        private static bool HyHasPositiveBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            return u.tauntGranted || u.stealthGranted || u.stealthTurns > 0 || u.tempTurnAtk > 0
                || u.statusImmuneTurns > 0 || u.doubleStrike || u.tempMcDoubleStrike
                || u.trHyEvadeCharges > 0 || u.trHyTempDr > 0;
        }

        private static bool HyGrantEvade1(MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.IsBarrier) return false;
            if (u.trHyEvadeCharges <= 0)
            {
                u.trHyEvadeCharges = 1;
                return true;
            }
            return false;
        }

        private static void HyReduceCurrentDef(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || u.currentDef <= 1 || amt <= 0) return;
            u.currentDef = Mathf.Max(1, u.currentDef - amt);
        }

        private static void HyStripOneBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return;
            if (u.trHyEvadeCharges > 0) { u.trHyEvadeCharges = 0; return; }
            if (u.trHyTempDr > 0) { u.trHyTempDr = 0; return; }
            StripOneBuff(u);
        }

        private static void GrantHyTempDefNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.trHyTempDefNext += amt;
        }

        private static void GrantHyTempAtkNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.tempTurnAtk += amt;
            u.trHyTempAtkNext += amt;
        }

        private static void HyNotifyDebuffApplied(PlayerState srcSide, PlayerState oppSide, MonsterInstance target)
        {
            if (target == null || !target.IsAlive) return;
            foreach (var h in LivingHybrids(srcSide))
            {
                if (!h.IsAlive || h.silencedTurns > 0 || !target.IsAlive) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(h);
                if (ops?.passives != null && ops.passives.Exists(pa => pa != null && pa.kind == "tr_hy_488_p2"))
                {
                    if (OnceTurn(h, "tr_hy_488_p2"))
                        DamageUnit(oppSide, srcSide, target, 2, h);
                }
            }
        }

        private static void DamageLeader(PlayerState targetOwner, PlayerState srcOwner, int amt)
        {
            if (targetOwner != null && amt > 0) targetOwner.TakeLeaderDamage(amt);
        }

        private static void HyDrawOrBurnLeader(PlayerState p, PlayerState opp, int fallbackDmg)
        {
            if (p == null) return;
            if (p.hand != null && p.hand.Count >= 7)
            {
                if (fallbackDmg > 0) DamageLeader(opp, p, fallbackDmg);
            }
            else
            {
                DrawExtraCard(p, opp);
            }
        }

        private static MonsterInstance HyStrongestNonBarrier(List<MonsterInstance> list)
        {
            var nb = list.FindAll(e => e != null && e.IsAlive && !e.IsBarrier);
            return nb.Count > 0 ? Strongest(nb) : null;
        }

        // =====================================================================
        // 1. ON SUMMON
        // =====================================================================
        private static void HyOnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return;
            var others = LivingHybrids(player, u);
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_hy_493_p1" || k == "tr_hy_711_p1" || k == "tr_hy_1257_p1" ||
                    k == "tr_hy_760_p1" || k == "tr_hy_960_p1" || k == "tr_hy_955_p1")
                {
                    u.tauntGranted = true;
                }
                else if (k == "tr_hy_1360_p1")
                {
                    u.tauntGranted = true;
                    HyGrantEvade1(u);
                }
                else if (k == "tr_hy_1277_p1")
                {
                    HyGrantEvade1(u);
                    if (others.Count > 0 && OnceTurn(u, "tr_hy_1277_p1"))
                    {
                        var tgt = Strongest(others);
                        if (tgt != null && tgt.trHy1277Gained < 6)
                        {
                            int add = Mathf.Min(2, 6 - tgt.trHy1277Gained);
                            tgt.baseAtk += add;
                            tgt.baseDef += add;
                            tgt.currentDef += add;
                            tgt.trHy1277Gained += add;
                        }
                    }
                }
                else if (k == "tr_hy_1344_p1")
                {
                    HyGrantEvade1(u);
                }
                else if (k == "tr_hy_1407_p1" || k == "tr_hy_1136_p1" || k == "tr_hy_662_p1")
                {
                    u.hasHaste = true;
                }
                else if (k == "tr_hy_1172_p1")
                {
                    if (others.Count > 0) u.hasHaste = true;
                }
                else if (k == "tr_hy_1022_p1")
                {
                    if (others.Count > 0) u.stealthTurns = Mathf.Max(u.stealthTurns, 1);
                }
                else if (k == "tr_hy_1120_p1")
                {
                    bool anyDeb = Living(opponent).Exists(HasAnyDebuff);
                    if (others.Count > 0 || anyDeb) u.stealthTurns = Mathf.Max(u.stealthTurns, 1);
                }
                else if (k == "tr_hy_1321_p1")
                {
                    if (others.Count > 0)
                    {
                        var wk = Weakest(others);
                        if (wk != null)
                        {
                            HyGrantEvade1(wk);
                            RestoreDef(player, wk, 3);
                        }
                    }
                }
            }
        }

        // =====================================================================
        // 2. TURN START & TURN END
        // =====================================================================
        private static void HyOnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            activePlayer.trHySkillsTurn = 0;
            foreach (var u in Living(activePlayer))
            {
                if (u.trHyTempDefNext > 0)
                {
                    u.baseDef = Mathf.Max(1, u.baseDef - u.trHyTempDefNext);
                    u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                    u.trHyTempDefNext = 0;
                }
                if (u.trHyTempDr > 0) u.trHyTempDr = 0;
                if (u.trHyTempTaunt)
                {
                    u.trHyTempTaunt = false;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                    bool permTaunt = ops?.passives != null && ops.passives.Exists(pa => pa != null &&
                        (pa.kind == "taunt" || pa.kind == "tr_hy_493_p1" || pa.kind == "tr_hy_711_p1" ||
                         pa.kind == "tr_hy_1360_p1" || pa.kind == "tr_hy_1257_p1" || pa.kind == "tr_hy_760_p1" ||
                         pa.kind == "tr_hy_960_p1" || pa.kind == "tr_hy_955_p1"));
                    if (!permTaunt) u.tauntGranted = false;
                }
                if (u.trHyTempAtkNext > 0)
                {
                    u.tempTurnAtk += u.trHyTempAtkNext;
                    u.trHyTempAtkNext = 0;
                }
                if (u.trHy955PierceNext)
                {
                    u.trHy955PierceNext = false;
                    u.trTempPierce = true;
                }
            }
        }

        private static void HyOnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null || otherPlayer == null) return;
            int hySkills = activePlayer.trHySkillsTurn;
            foreach (var u in LivingHybrids(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind;
                    if (k == "tr_hy_1430_p1")
                    {
                        var wounded = LivingHybrids(activePlayer).FindAll(IsWounded);
                        if (wounded.Count > 0)
                        {
                            var wk = Weakest(wounded);
                            if (wk != null) { RestoreDef(activePlayer, wk, 4); CleanseOne(activePlayer, otherPlayer, wk); }
                        }
                        else
                        {
                            var st = HyStrongestNonBarrier(Living(otherPlayer));
                            if (st != null) { ApplyBleed(otherPlayer, st, 2); HyNotifyDebuffApplied(activePlayer, otherPlayer, st); }
                        }
                    }
                    else if (k == "tr_hy_1240_p1")
                    {
                        var others = LivingHybrids(activePlayer, u);
                        if (others.Count > 0)
                        {
                            if (hySkills >= 1)
                            {
                                var st = Strongest(others);
                                if (st != null) { GrantHyTempAtkNext(st, 3); HyGrantEvade1(st); }
                            }
                            else
                            {
                                var wounded = LivingHybrids(activePlayer).FindAll(IsWounded);
                                if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 6);
                                else HealLeader(activePlayer, 4);
                                var deb = LivingHybrids(activePlayer).FindAll(HasAnyDebuff);
                                if (deb.Count > 0) CleanseOne(activePlayer, otherPlayer, Weakest(deb));
                            }
                        }
                    }
                    else if (k == "tr_hy_760_p2")
                    {
                        var debE = Living(otherPlayer).FindAll(HasAnyDebuff);
                        if (debE.Count >= 2)
                        {
                            RestoreDef(activePlayer, u, 5);
                            CleanseOne(activePlayer, otherPlayer, u);
                        }
                    }
                    else if (k == "tr_hy_833_p2")
                    {
                        if (hySkills == 0 && activePlayer.trHy833P2Turn != CurrentTurn)
                        {
                            activePlayer.trHy833P2Turn = CurrentTurn;
                            var hybs = LivingHybrids(activePlayer);
                            var wk = Weakest(hybs);
                            if (wk != null) HyGrantEvade1(wk);
                            foreach (var h in hybs) CleanseOne(activePlayer, otherPlayer, h);
                        }
                    }
                    else if (k == "tr_hy_955_p2")
                    {
                        var others = LivingHybrids(activePlayer, u);
                        if (others.Count > 0)
                        {
                            var st = Strongest(others);
                            if (st != null)
                            {
                                if (st.trHy955AtkGained < 9)
                                {
                                    int add = Mathf.Min(3, 9 - st.trHy955AtkGained);
                                    st.baseAtk += add;
                                    st.trHy955AtkGained += add;
                                }
                                CleanseOne(activePlayer, otherPlayer, st);
                            }
                        }
                        else
                        {
                            if (u.trHy955SelfAtk < 12)
                            {
                                int add = Mathf.Min(4, 12 - u.trHy955SelfAtk);
                                u.baseAtk += add;
                                u.trHy955SelfAtk += add;
                            }
                            u.trHy955PierceNext = true;
                        }
                    }
                }
            }
        }

        // =====================================================================
        // 3. MANUAL ACTIVE SKILL HOOK
        // =====================================================================
        private static void HyOnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || opponent == null || caster == null) return;

            // A) Enemy monster manual skill -> triggers opponent's #1310 P1 & #645 P1
            foreach (var h in LivingHybrids(opponent))
            {
                if (!h.IsAlive || h.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(h);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_hy_1310_p1" && OnceTurn(h, "tr_hy_1310_p1"))
                    {
                        ApplyWeaken(player, caster, 2, 1);
                        HyNotifyDebuffApplied(opponent, player, caster);
                        HyGrantEvade1(h);
                    }
                    else if (pa.kind == "tr_hy_645_p1" && OnceTurn(h, "tr_hy_645_p1"))
                    {
                        ApplyWeaken(player, caster, 2, 2);
                        HyNotifyDebuffApplied(opponent, player, caster);
                        if (opponent.hand != null && opponent.hand.Count >= 7) RestoreDef(opponent, h, 4);
                        else DrawExtraCard(opponent, player);
                    }
                }
            }

            // B) Allied Hybrid manual skill
            if (!IsHybrid(caster)) return;
            int prevSkills = player.trHySkillsTurn;
            player.trHySkillsTurn = prevSkills + 1;
            int curSkills = player.trHySkillsTurn;
            caster.trHySkillsBeforeCast = prevSkills;

            // #778 P1 (1/turn across all copies on 1st allied Hybrid manual skill)
            if (curSkills == 1 && player.trHy778UsedTurn != CurrentTurn)
            {
                bool has778 = LivingHybrids(player).Exists(h => h.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_778_p1") == true);
                if (has778)
                {
                    player.trHy778UsedTurn = CurrentTurn;
                    if (caster.trHy778AtkGained < 6)
                    {
                        int add = Mathf.Min(2, 6 - caster.trHy778AtkGained);
                        caster.baseAtk += add;
                        caster.trHy778AtkGained += add;
                    }
                    player.leaderSfNextSummonDisc = Mathf.Max(player.leaderSfNextSummonDisc, 1);
                    player.leaderSfNextSummonDiscTurn = CurrentTurn;
                }
            }

            // #833 P1 (1/turn across all copies on 2nd allied Hybrid manual skill)
            if (curSkills == 2 && player.trHy833P1Turn != CurrentTurn)
            {
                bool has833 = LivingHybrids(player).Exists(h => h.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_833_p1") == true);
                if (has833)
                {
                    player.trHy833P1Turn = CurrentTurn;
                    player.currentMana = Mathf.Min(10, player.currentMana + 1);
                    var others = LivingHybrids(player, caster);
                    var tgt = others.Count > 0 ? Strongest(others) : caster;
                    if (tgt != null) { GrantHyTempAtkNext(tgt, 3); GrantHyTempDefNext(tgt, 3); }
                }
            }

            foreach (var h in LivingHybrids(player))
            {
                if (!h.IsAlive || h.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(h);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind;
                    if (k == "tr_hy_845_p1" && OnceTurn(h, "tr_hy_845_p1"))
                    {
                        var others = LivingHybrids(player, caster);
                        var benef = others.Count > 0 ? Strongest(others) : caster;
                        if (benef != null) { benef.tempTurnAtk += 3; benef.trTempPierce = true; }
                        if (LivingHybrids(player).Count >= 3) DamageLeader(opponent, player, 3);
                    }
                    else if (k == "tr_hy_1242_p1" && h != caster && OnceTurn(h, "tr_hy_1242_p1"))
                    {
                        h.tempTurnAtk += 3;
                        CleanseOne(player, opponent, h);
                    }
                    else if (k == "tr_hy_1342_p1")
                    {
                        if (!h.attackedThisTurn && !h.doubleStrike && !h.tempMcDoubleStrike)
                            h.tempMcDoubleStrike = true;
                    }
                    else if (k == "tr_hy_645_p2" && OnceTurn(h, "tr_hy_645_p2"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) HyReduceCurrentDef(st, 2);
                    }
                }
            }
        }

        // =====================================================================
        // 4. COMBAT ATTACK BONUS & PRE-HIT SNAPSHOTS
        // =====================================================================
        private static int HyAttackBonusDmg(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || defender == null || !attacker.IsAlive) return 0;
            int bonus = 0;
            int hySkills = atkSide != null ? atkSide.trHySkillsTurn : 0;

            // #1321 P1 continuous non-stacking +2 ATK aura for other allied Hybrids
            if (IsHybrid(attacker) && Living(atkSide).Count >= Living(defSide).Count)
            {
                bool hasOther1321 = LivingHybrids(atkSide, attacker).Exists(h => h.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_1321_p1") == true);
                if (hasOther1321) bonus += 2;
            }

            // Pre-hit snapshots
            attacker.trHyPreWounded = IsWounded(defender);
            attacker.trHyPreDebuffed = HasAnyDebuff(defender);
            attacker.trHyPrePb = (defender.poisonDmg > 0 || defender.bleedTurns > 0);
            attacker.trHyPrePbw = (defender.poisonDmg > 0 || defender.bleedTurns > 0 || defender.weakenedTurns > 0);
            attacker.trHyPreBurn = (defender.burnDmg > 0);
            attacker.trHyPreFrozen = (defender.frozenTurns > 0);
            attacker.trHyPreWeakened = (defender.weakenedTurns > 0);
            attacker.trHyPreStealth = (attacker.stealthGranted || attacker.stealthTurns > 0);
            attacker.trHyPreBuffed = HyHasPositiveBuff(defender);
            attacker.trHyPreDefGe18 = (defender.currentDef >= 18 || defender.tauntGranted || defender.IsBarrier);
            attacker.trHyPreAtkGeSelf = (defender.GetEffectiveAtk(null) >= attacker.GetEffectiveAtk(null));
            attacker.trHyPreEnemiesCnt = Living(defSide).Count;

            if (attacker.silencedTurns > 0) return bonus;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return bonus;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_hy_1071_p1" && OnceTurn(attacker, "tr_hy_1071_p1"))
                {
                    bool preOk = attacker.trHyPreWounded || defender.poisonDmg > 0 || defender.bleedTurns > 0 || defender.burnDmg > 0 || defender.weakenedTurns > 0;
                    if (defender.baseDef > 1)
                    {
                        int sMax = Mathf.Min(2, defender.baseDef - 1);
                        defender.baseDef -= sMax;
                        defender.currentDef = Mathf.Max(1, Mathf.Min(defender.currentDef - sMax, defender.baseDef));
                        int add = Mathf.Min(sMax, Mathf.Max(0, 6 - attacker.trHy1071DefGained));
                        if (add > 0)
                        {
                            attacker.baseDef += add;
                            attacker.currentDef += add;
                            attacker.trHy1071DefGained += add;
                        }
                    }
                    if (preOk) { bonus += 3; HealLeader(atkSide, 2); }
                }
                else if (k == "tr_hy_1407_p1")
                {
                    if (attacker.trHyPrePb) bonus += 3;
                }
                else if (k == "tr_hy_516_p1")
                {
                    if (LivingHybrids(atkSide, attacker).Count > 0) attacker.tempCleave1t = true;
                    if (attacker.trHyPreBurn || attacker.trHyPreWounded)
                    {
                        bonus += 3;
                        if (OnceTurn(attacker, "tr_hy_516_heal")) RestoreDef(atkSide, attacker, 3);
                    }
                }
                else if (k == "tr_hy_1007_p1")
                {
                    bool fullForm = (attacker.currentDef >= attacker.baseDef);
                    attacker.trHy1007Form = fullForm ? 1 : 2;
                    if (fullForm && (defender.IsBarrier || defender.tauntGranted || HasAnyDr(defSide, defender)))
                        bonus += 4;
                }
                else if (k == "tr_hy_1022_p1")
                {
                    if (attacker.trHyPreStealth || defender.rootedTurns > 0)
                    {
                        bonus += 4;
                        if (OnceTurn(attacker, "tr_hy_1022_dr"))
                            attacker.trHyTempDr = Mathf.Max(attacker.trHyTempDr, 2);
                    }
                }
                else if (k == "tr_hy_891_p1")
                {
                    if (attacker.trHyPreDebuffed && OnceTurn(attacker, "tr_hy_891_p1"))
                    {
                        bonus += 4;
                        attacker.trHy891FreezeArmed = true;
                    }
                }
                else if (k == "tr_hy_1172_p1")
                {
                    if (attacker.trHyPreBuffed)
                    {
                        HyStripOneBuff(defender);
                        bonus += 4;
                        attacker.trHy1172Stripped = true;
                    }
                    else attacker.trHy1172Stripped = false;
                }
                else if (k == "tr_hy_836_p1" && OnceTurn(attacker, "tr_hy_836_p1"))
                {
                    if (hySkills >= 1)
                    {
                        attacker.trTempPierce = true;
                        DamageLeader(defSide, atkSide, 3);
                    }
                    else
                    {
                        GrantHyTempAtkNext(attacker, 3);
                        GrantHyTempDefNext(attacker, 3);
                        RestoreDef(atkSide, attacker, 4);
                    }
                }
                else if (k == "tr_hy_1120_p2")
                {
                    if ((attacker.trHyPreStealth || attacker.trHyPrePbw) && OnceTurn(attacker, "tr_hy_1120_p2"))
                    {
                        bonus += 5;
                        HealLeader(atkSide, 3);
                    }
                }
                else if (k == "tr_hy_1136_p1")
                {
                    if (attacker.trHyPreWounded || attacker.trHyPreAtkGeSelf)
                    {
                        bonus += 5;
                        HyStripOneBuff(defender);
                    }
                }
                else if (k == "tr_hy_1413_p1")
                {
                    if (attacker.trHyPreEnemiesCnt >= 3)
                    {
                        attacker.trHy1413Form = 1;
                        attacker.tempCleave1t = true;
                    }
                    else
                    {
                        attacker.trHy1413Form = 2;
                        attacker.trTempPierce = true;
                        bonus += 4;
                    }
                }
                else if (k == "tr_hy_932_p1")
                {
                    if (IsLoneHybrid(atkSide, attacker))
                    {
                        attacker.trTempPierce = true;
                        if (OnceTurn(attacker, "tr_hy_932_lone")) RestoreDef(atkSide, attacker, 5);
                    }
                    else if (attacker.trHyPreDebuffed && OnceTurn(attacker, "tr_hy_932_pack"))
                    {
                        bonus += 5;
                        attacker.trHy932FreezeArmed = true;
                    }
                }
                else if (k == "tr_hy_662_p1")
                {
                    if (attacker.trHyPreWounded || attacker.trHyPreDebuffed)
                    {
                        attacker.trTempPierce = true;
                        bonus += 6;
                    }
                }
                else if (k == "tr_hy_964_p1")
                {
                    if (attacker.trHyPreWounded || attacker.trHyPreDebuffed)
                    {
                        if (OnceTurn(attacker, "tr_hy_964_exec"))
                        {
                            attacker.trTempPierce = true;
                            bonus += 6;
                            DamageLeader(defSide, atkSide, 4);
                        }
                    }
                    else if (attacker.trHyPreEnemiesCnt >= 3)
                    {
                        if (OnceTurn(attacker, "tr_hy_964_sweep"))
                        {
                            attacker.tempCleave1t = true;
                            attacker.trHy964SweepArmed = true;
                        }
                    }
                    else
                    {
                        if (OnceTurn(attacker, "tr_hy_964_sov"))
                        {
                            HyStripOneBuff(defender);
                            attacker.trHyTempDr = Mathf.Max(attacker.trHyTempDr, 3);
                        }
                    }
                }
            }
            return bonus;
        }

        // =====================================================================
        // 5. AFTER COMBAT ATTACK & ON HIT LEADER
        // =====================================================================
        private static void HyOnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null) return;

            // Allied Hybrid passive hooks (#1344 P2, #1422 P1)
            if (IsHybrid(attacker) && defender != null)
            {
                if (attacker.trHyPreWeakened)
                {
                    foreach (var h in LivingHybrids(atkSide))
                    {
                        if (h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_1344_p2") == true)
                            if (OnceTurn(h, "tr_hy_1344_p2")) HyDrawOrBurnLeader(atkSide, defSide, 3);
                    }
                }
                if (attacker.trHyPrePb && defender.IsAlive && !defender.IsBarrier)
                {
                    foreach (var h in LivingHybrids(atkSide))
                    {
                        if (h.silencedTurns <= 0 && V2CardMechanicsEngine.GetMonsterOps(h)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_1422_p1") == true)
                        {
                            if (OnceTurn(h, "tr_hy_1422_p1"))
                            {
                                ApplyAntiHeal(defSide, defender, 2);
                                HyReduceCurrentDef(defender, 2);
                            }
                        }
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
                if (k == "tr_hy_518_p1" && defender != null)
                {
                    if (attacker.trHyPreDefGe18)
                    {
                        if (defender.IsAlive)
                        {
                            ApplyWeaken(defSide, defender, 2, 2);
                            HyNotifyDebuffApplied(atkSide, defSide, defender);
                            HyStripOneBuff(defender);
                        }
                    }
                    else
                    {
                        if (defender.IsAlive) { ApplyBurn(defSide, defender, 3, 2); HyNotifyDebuffApplied(atkSide, defSide, defender); }
                        if (LivingHybrids(atkSide, attacker).Count > 0 && OnceTurn(attacker, "tr_hy_518_ldr"))
                            DamageLeader(defSide, atkSide, 2);
                    }
                }
                else if (k == "tr_hy_1407_p1" && defender != null && defender.IsAlive)
                {
                    ApplyBleed(defSide, defender, 2);
                    HyNotifyDebuffApplied(atkSide, defSide, defender);
                }
                else if (k == "tr_hy_1407_p2")
                {
                    if (attacker.IsAlive && OnceTurn(attacker, "tr_hy_1407_p2"))
                    {
                        int add = Mathf.Min(2, Mathf.Max(0, 6 - attacker.trHy1407Gained));
                        if (add > 0)
                        {
                            attacker.baseAtk += add;
                            attacker.baseDef += add;
                            attacker.currentDef += add;
                            attacker.trHy1407Gained += add;
                        }
                        if (!attacker.trHy1407StealthUsed && LivingHybrids(atkSide, attacker).Count > 0 && !attacker.stealthGranted && attacker.stealthTurns <= 0)
                        {
                            attacker.stealthTurns = 1;
                            attacker.trHy1407StealthUsed = true;
                        }
                    }
                }
                else if (k == "tr_hy_488_p1" && defender != null)
                {
                    bool hasUnlockedActive = HasActiveSkill(defender) && defender.skillLockedTurns <= 0;
                    if (hasUnlockedActive || defender.GetEffectiveAtk(null) >= 10)
                    {
                        if (defender.IsAlive) ApplySkillLock(defSide, defender, 1);
                        if (OnceTurn(attacker, "tr_hy_488_p1_ldr")) DamageLeader(defSide, atkSide, 2);
                    }
                    else
                    {
                        if (defender.IsAlive) { ApplyBurn(defSide, defender, 3, 2); HyNotifyDebuffApplied(atkSide, defSide, defender); }
                        attacker.tempTurnAtk += 2;
                    }
                }
                else if (k == "tr_hy_1007_p1")
                {
                    if (attacker.trHy1007Form == 1)
                    {
                        if (defender != null && defender.IsAlive) ApplyRoot(defSide, defender, 1);
                    }
                    else
                    {
                        if (attacker.IsAlive && OnceTurn(attacker, "tr_hy_1007_heal")) RestoreDef(atkSide, attacker, 3);
                    }
                }
                else if (k == "tr_hy_891_p1")
                {
                    if (attacker.trHy891FreezeArmed)
                    {
                        attacker.trHy891FreezeArmed = false;
                        if (defender != null && defender.IsAlive) ApplyFreeze(defSide, defender, 1);
                    }
                }
                else if (k == "tr_hy_891_p2")
                {
                    if (attacker.IsAlive && attacker.trHyPreFrozen && OnceTurn(attacker, "tr_hy_891_p2"))
                    {
                        RestoreDef(atkSide, attacker, 4);
                        GrantHyTempAtkNext(attacker, 2);
                    }
                }
                else if (k == "tr_hy_1172_p1")
                {
                    if (!attacker.trHy1172Stripped && OnceTurn(attacker, "tr_hy_1172_blind"))
                    {
                        if (defender != null && defender.IsAlive) ApplyBlind(defSide, defender, 1);
                        HealLeader(atkSide, 3);
                    }
                }
                else if (k == "tr_hy_1242_p2" && defender != null && OnceTurn(attacker, "tr_hy_1242_p2"))
                {
                    if (atkSide.currentHp <= defSide.currentHp) HealLeader(atkSide, 4);
                    else DamageLeader(defSide, atkSide, 3);
                }
                else if (k == "tr_hy_1342_p2")
                {
                    if ((defender == null || !defender.IsAlive) && OnceTurn(attacker, "tr_hy_1342_p2"))
                        HyDrawOrBurnLeader(atkSide, defSide, 2);
                }
                else if (k == "tr_hy_1120_p1" && defender != null && defender.IsAlive)
                {
                    ApplyPoison(defSide, defender, 3);
                    HyNotifyDebuffApplied(atkSide, defSide, defender);
                }
                else if (k == "tr_hy_1136_p2")
                {
                    if (attacker.IsAlive && defender != null && !defender.IsAlive && OnceTurn(attacker, "tr_hy_1136_p2"))
                    {
                        int add = Mathf.Min(3, Mathf.Max(0, 6 - attacker.trHy1136Gained));
                        if (add > 0)
                        {
                            attacker.baseAtk += add;
                            attacker.baseDef += add;
                            attacker.currentDef += add;
                            attacker.trHy1136Gained += add;
                        }
                        var rem = HyStrongestNonBarrier(Living(defSide));
                        if (rem != null) { ApplyWeaken(defSide, rem, 3, 1); HyNotifyDebuffApplied(atkSide, defSide, rem); }
                    }
                }
                else if (k == "tr_hy_1413_p1")
                {
                    if (attacker.trHy1413Form == 1 && defender != null && defender.IsAlive)
                    {
                        ApplyBleed(defSide, defender, 2);
                        HyNotifyDebuffApplied(atkSide, defSide, defender);
                    }
                }
                else if (k == "tr_hy_1413_p2" && attacker.IsAlive && defender != null)
                {
                    bool cond = attacker.trHyPreWounded || attacker.trHyPrePb;
                    if (!cond && attacker.trHy1413Form == 1)
                    {
                        int dSlot = SlotOf(defSide, defender);
                        foreach (var adj in AdjUnits(defSide, dSlot))
                            if (IsWounded(adj) || adj.poisonDmg > 0 || adj.bleedTurns > 0) { cond = true; break; }
                    }
                    if (cond && OnceTurn(attacker, "tr_hy_1413_p2"))
                    {
                        RestoreDef(atkSide, attacker, 4);
                        attacker.trHyTempDr = Mathf.Max(attacker.trHyTempDr, 2);
                    }
                }
                else if (k == "tr_hy_932_p1")
                {
                    if (attacker.trHy932FreezeArmed)
                    {
                        attacker.trHy932FreezeArmed = false;
                        if (defender != null && defender.IsAlive) ApplyFreeze(defSide, defender, 1);
                    }
                }
                else if (k == "tr_hy_662_p2")
                {
                    if (attacker.IsAlive && defender != null && !defender.IsAlive && OnceTurn(attacker, "tr_hy_662_p2"))
                    {
                        attacker.stealthTurns = Mathf.Max(attacker.stealthTurns, 1);
                        DrawExtraCard(atkSide, defSide);
                        DamageLeader(defSide, atkSide, 4);
                    }
                }
                else if (k == "tr_hy_964_p1")
                {
                    if (attacker.trHy964SweepArmed)
                    {
                        attacker.trHy964SweepArmed = false;
                        if (defender != null && defender.IsAlive) ApplyFreeze(defSide, defender, 1);
                    }
                }
            }
        }

        private static void HyOnHitLeader(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker)
        {
            if (attacker == null || !attacker.IsAlive || attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives != null && ops.passives.Exists(pa => pa != null && pa.kind == "tr_hy_1342_p2"))
                if (OnceTurn(attacker, "tr_hy_1342_p2")) HyDrawOrBurnLeader(atkSide, defSide, 2);
        }

        // =====================================================================
        // 6. COMBAT DR, ON DEFENDED, EVASION & ON EVADE
        // =====================================================================
        private static int HyGetCombatDmgReduce(PlayerState defSide, MonsterInstance defender)
        {
            if (defender == null || !defender.IsAlive) return 0;
            int red = defender.trHyTempDr;
            if (defender.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_hy_1041_p1" || pa.kind == "tr_hy_955_p1") red += 2;
                        else if (pa.kind == "tr_hy_1007_p1" && IsWounded(defender)) red += 2;
                        else if (pa.kind == "tr_hy_932_p1" && IsLoneHybrid(defSide, defender)) red += 2;
                    }
                }
            }
            if (IsHybrid(defender) && defSide != null)
            {
                int slot = SlotOf(defSide, defender);
                foreach (var adj in AdjUnits(defSide, slot))
                {
                    if (adj.IsAlive && adj.silencedTurns <= 0 &&
                        V2CardMechanicsEngine.GetMonsterOps(adj)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_1257_p1") == true)
                    {
                        red += 2;
                        break;
                    }
                }
            }
            return red;
        }

        private static void HyOnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null) return;

            // #1310 P1: enemy attacked an adjacent allied Hybrid
            if (IsHybrid(defender) && attacker != null && attacker.IsAlive)
            {
                int slot = SlotOf(defSide, defender);
                foreach (var adj in AdjUnits(defSide, slot))
                {
                    if (adj.IsAlive && adj.silencedTurns <= 0 &&
                        V2CardMechanicsEngine.GetMonsterOps(adj)?.passives?.Exists(pa => pa != null && pa.kind == "tr_hy_1310_p1") == true)
                    {
                        if (OnceTurn(adj, "tr_hy_1310_p1"))
                        {
                            ApplyWeaken(atkSide, attacker, 2, 1);
                            HyNotifyDebuffApplied(defSide, atkSide, attacker);
                            HyGrantEvade1(adj);
                        }
                    }
                }
            }

            if (!defender.IsAlive || defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;
            int atkEff = attacker != null ? attacker.GetEffectiveAtk(null) : 0;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "tr_hy_493_p1" && OnceTurn(defender, "tr_hy_493_p1"))
                {
                    int add = Mathf.Min(2, Mathf.Max(0, 6 - defender.trHy493Gained));
                    if (add > 0)
                    {
                        defender.baseAtk += add;
                        defender.baseDef += add;
                        defender.currentDef += add;
                        defender.trHy493Gained += add;
                    }
                    if (attacker != null && attacker.IsAlive)
                    {
                        bool wasBurning = attacker.burnDmg > 0;
                        ApplyBurn(atkSide, attacker, 2, 2);
                        HyNotifyDebuffApplied(defSide, atkSide, attacker);
                        if (wasBurning && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 2, defender);
                    }
                }
                else if (k == "tr_hy_711_p1" && OnceTurn(defender, "tr_hy_711_p1"))
                {
                    if (atkEff >= 12)
                    {
                        defender.trHyTempDr = Mathf.Max(defender.trHyTempDr, 2);
                        if (attacker != null && attacker.IsAlive) ApplyRoot(atkSide, attacker, 1);
                    }
                    else
                    {
                        if (attacker != null && attacker.IsAlive) { ApplyPoison(atkSide, attacker, 3); HyNotifyDebuffApplied(defSide, atkSide, attacker); }
                        RestoreDef(defSide, defender, 3);
                    }
                }
                else if (k == "tr_hy_891_p2" && OnceTurn(defender, "tr_hy_891_p2"))
                {
                    RestoreDef(defSide, defender, 4);
                    GrantHyTempAtkNext(defender, 2);
                }
                else if (k == "tr_hy_1360_p2" && OnceTurn(defender, "tr_hy_1360_p2"))
                {
                    var others = LivingHybrids(defSide, defender);
                    if (others.Count > 0) GrantHyTempAtkNext(Strongest(others), 3);
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 3, defender);
                }
                else if (k == "tr_hy_1257_p2" && OnceTurn(defender, "tr_hy_1257_p2"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyBlind(atkSide, attacker, 1);
                    if (IsWounded(defender))
                    {
                        RestoreDef(defSide, defender, 4);
                        var others = LivingHybrids(defSide, defender);
                        if (others.Count > 0) GrantHyTempAtkNext(Strongest(others), 2);
                    }
                }
                else if (k == "tr_hy_760_p1" && actualDealt > 0 && attacker != null && attacker.IsAlive)
                {
                    string key = "tr_hy_760_p1_" + System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(attacker);
                    if (OnceTurn(defender, key))
                    {
                        ApplyPoison(atkSide, attacker, 3);
                        HyNotifyDebuffApplied(defSide, atkSide, attacker);
                    }
                }
                else if (k == "tr_hy_960_p1" && OnceTurn(defender, "tr_hy_960_p1"))
                {
                    if (attacker != null && attacker.IsAlive && attacker.frozenTurns <= 0) ApplyFreeze(atkSide, attacker, 1);
                    var others = LivingHybrids(defSide, defender);
                    if (others.Count > 0)
                    {
                        var st = Strongest(others);
                        if (st != null && st.trHy960DefGained < 6)
                        {
                            int add = Mathf.Min(3, 6 - st.trHy960DefGained);
                            st.baseDef += add;
                            st.currentDef += add;
                            st.trHy960DefGained += add;
                        }
                    }
                }
                else if (k == "tr_hy_1041_p1" && OnceTurn(defender, "tr_hy_1041_p1"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, 4, defender);
                        if (attacker.IsAlive) ApplyRoot(atkSide, attacker, 1);
                    }
                }
                else if (k == "tr_hy_955_p1" && OnceTurn(defender, "tr_hy_955_p1"))
                {
                    if (atkEff >= 15)
                    {
                        if (attacker != null && attacker.IsAlive)
                        {
                            ApplyFreeze(atkSide, attacker, 1);
                            ApplyWeaken(atkSide, attacker, 4, 2);
                            HyNotifyDebuffApplied(defSide, atkSide, attacker);
                        }
                    }
                    else
                    {
                        if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 5, defender);
                        RestoreDef(defSide, defender, 5);
                    }
                }
            }
        }

        private static int HyGetEvasionBonus(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return 0;
            return u.trHyEvadeCharges > 0 ? 100 : 0;
        }

        private static void HyOnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (evader == null || !evader.IsAlive) return;
            if (evader.trHyEvadeCharges > 0) evader.trHyEvadeCharges = 0;
            if (evader.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(evader);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                if (pa.kind == "tr_hy_1277_p1" && OnceTurn(evader, "tr_hy_1277_p1"))
                {
                    var others = LivingHybrids(defSide, evader);
                    if (others.Count > 0)
                    {
                        var tgt = Strongest(others);
                        if (tgt != null && tgt.trHy1277Gained < 6)
                        {
                            int add = Mathf.Min(2, 6 - tgt.trHy1277Gained);
                            tgt.baseAtk += add;
                            tgt.baseDef += add;
                            tgt.currentDef += add;
                            tgt.trHy1277Gained += add;
                        }
                    }
                }
                else if (pa.kind == "tr_hy_1344_p1" && OnceTurn(evader, "tr_hy_1344_p1"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, 3, evader);
                        if (attacker.IsAlive) { ApplyWeaken(atkSide, attacker, 2, 1); HyNotifyDebuffApplied(defSide, atkSide, attacker); }
                    }
                }
                else if (pa.kind == "tr_hy_1360_p2" && OnceTurn(evader, "tr_hy_1360_p2"))
                {
                    var others = LivingHybrids(defSide, evader);
                    if (others.Count > 0) GrantHyTempAtkNext(Strongest(others), 3);
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 3, evader);
                }
            }
        }

        // =====================================================================
        // 7. ACTIVE SKILLS (33 UNIQUE tr_hy_*_a* OPS)
        // =====================================================================
        private static bool HyExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            if (op == null || string.IsNullOrEmpty(op.kind) || !op.kind.StartsWith("tr_hy_")) return false;
            string k = op.kind;
            var enemies = Living(opponent);
            var allies = Living(player);
            var hybs = LivingHybrids(player);
            var otherHybs = LivingHybrids(player, u);
            int hySkills = player != null ? player.trHySkillsTurn : 0;

            if (k == "tr_hy_602_a1")
            {
                RestoreDef(player, u, 4);
                if (enemies.Count > allies.Count)
                {
                    DrawExtraCard(player, opponent);
                    var wk = Weakest(otherHybs);
                    if (wk != null && wk.trHy602DefGained < 6)
                    {
                        int add = Mathf.Min(2, 6 - wk.trHy602DefGained);
                        wk.baseDef += add;
                        wk.currentDef += add;
                        wk.trHy602DefGained += add;
                    }
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 4, u);
                        if (st.IsAlive) { ApplyWeaken(opponent, st, 2, 1); HyNotifyDebuffApplied(player, opponent, st); }
                    }
                }
            }
            else if (k == "tr_hy_778_a1")
            {
                var wk = Weakest(enemies);
                if (wk != null) DamageUnit(opponent, player, wk, 3, u);
                var stH = Strongest(otherHybs);
                if (stH != null) { stH.tempTurnAtk += 2; ApplyTempDef(stH, 2); }
            }
            else if (k == "tr_hy_1277_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 4, u);
                    if (st.IsAlive) { ApplyWeaken(opponent, st, 2, 1); HyNotifyDebuffApplied(player, opponent, st); }
                }
                if (Living(player).Count > Living(opponent).Count) HyGrantEvade1(u);
            }
            else if (k == "tr_hy_488_a1")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var t = top2[i];
                    DamageUnit(opponent, player, t, 4, u);
                    if (t.IsAlive && HyHasPositiveBuff(t)) HyStripOneBuff(t);
                }
            }
            else if (k == "tr_hy_1022_a1")
            {
                bool wasStealth = u.stealthGranted || u.stealthTurns > 0;
                var st = HyStrongestNonBarrier(enemies);
                if (st != null)
                {
                    ApplyRoot(opponent, st, 1);
                    ApplyWeaken(opponent, st, 2, 2);
                    HyNotifyDebuffApplied(player, opponent, st);
                    if (wasStealth && st.IsAlive) DamageUnit(opponent, player, st, 4, u);
                }
            }
            else if (k == "tr_hy_1310_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 4, u);
                    if (st.IsAlive)
                    {
                        HyStripOneBuff(st);
                        if (Living(player).Count > Living(opponent).Count) ApplyDisarm(opponent, st, 1);
                    }
                }
            }
            else if (k == "tr_hy_1344_a1")
            {
                var wkE = enemies.FindAll(e => e.weakenedTurns > 0);
                var tgt = wkE.Count > 0 ? Strongest(wkE) : Strongest(enemies);
                if (tgt != null)
                {
                    bool preWk = tgt.weakenedTurns > 0;
                    DamageUnit(opponent, player, tgt, preWk ? 7 : 4, u);
                    if (preWk)
                    {
                        if (tgt.IsAlive) HyStripOneBuff(tgt);
                        HyGrantEvade1(u);
                    }
                }
            }
            else if (k == "tr_hy_496_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 5, u);
                    if (st.IsAlive)
                    {
                        ApplyBurn(opponent, st, 3, 2);
                        HyNotifyDebuffApplied(player, opponent, st);
                        if (otherHybs.Count > 0) HyStripOneBuff(st);
                    }
                }
            }
            else if (k == "tr_hy_496_a2")
            {
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, e.burnDmg > 0 || e.weakenedTurns > 0));
                foreach (var item in snap)
                    if (item.e.IsAlive) DamageUnit(opponent, player, item.e, item.boosted ? 6 : 4, u);
                if (hySkills >= 2)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) ApplySkillLock(opponent, st, 1);
                }
            }
            else if (k == "tr_hy_984_a1")
            {
                bool wounded = IsWounded(u);
                u.tauntGranted = true;
                u.trHyTempTaunt = true;
                u.trHyTempDr = Mathf.Max(u.trHyTempDr, 3);
                if (wounded) RestoreDef(player, u, 5);
            }
            else if (k == "tr_hy_984_a2")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var t = top2[i];
                    DamageUnit(opponent, player, t, 5, u);
                    if (t.IsAlive) ApplyRoot(opponent, t, 1);
                }
                if (otherHybs.Count >= 2)
                {
                    var wk = Weakest(otherHybs);
                    if (wk != null) wk.trHyTempDr = Mathf.Max(wk.trHyTempDr, 2);
                }
            }
            else if (k == "tr_hy_1242_a1")
            {
                bool hasFullOther = otherHybs.Exists(h => h.currentDef >= h.baseDef);
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (hasFullOther && st.IsAlive) ApplyBlind(opponent, st, 1);
                }
                if (hasFullOther) RestoreDef(player, u, 3);
            }
            else if (k == "tr_hy_1342_a1")
            {
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 4, u);
                u.trTempPierce = true;
            }
            else if (k == "tr_hy_1360_a1")
            {
                RestoreDef(player, u, 5);
                HyGrantEvade1(u);
                if (otherHybs.Count >= 2) HyGrantEvade1(Weakest(otherHybs));
            }
            else if (k == "tr_hy_1389_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool preCond = IsWounded(st) || st.bleedTurns > 0 || st.poisonDmg > 0;
                    DamageUnit(opponent, player, st, preCond ? 10 : 6, u);
                    if (!st.IsAlive)
                    {
                        RestoreDef(player, u, 4);
                        if (u.trHy1389AtkGained < 6)
                        {
                            int add = Mathf.Min(3, 6 - u.trHy1389AtkGained);
                            u.baseAtk += add;
                            u.trHy1389AtkGained += add;
                        }
                    }
                }
            }
            else if (k == "tr_hy_1422_a1")
            {
                var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                var snap = new List<(MonsterInstance t, bool prePb)>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    snap.Add((top2[i], top2[i].bleedTurns > 0 || top2[i].poisonDmg > 0));
                foreach (var item in snap)
                {
                    if (!item.t.IsAlive) continue;
                    ApplyBleed(opponent, item.t, 2);
                    HyNotifyDebuffApplied(player, opponent, item.t);
                    DamageUnit(opponent, player, item.t, 3, u);
                    if (item.prePb && item.t.IsAlive) { ApplyWeaken(opponent, item.t, 2, 2); HyNotifyDebuffApplied(player, opponent, item.t); }
                }
            }
            else if (k == "tr_hy_836_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool preDeb = HasAnyDebuff(st);
                    DamageUnit(opponent, player, st, 6, u);
                    if (st.IsAlive) HyStripOneBuff(st);
                    if (preDeb)
                    {
                        var wkO = Weakest(Living(opponent).FindAll(e => e != st));
                        if (wkO != null) DamageUnit(opponent, player, wkO, 3, u);
                    }
                }
            }
            else if (k == "tr_hy_836_a2")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    DamageUnit(opponent, player, top2[i], 5, u);
                if (hySkills >= 2)
                {
                    var stH = Strongest(otherHybs);
                    if (stH != null) { HyGrantEvade1(stH); stH.tempTurnAtk += 3; }
                }
            }
            else if (k == "tr_hy_1120_a1")
            {
                var st = HyStrongestNonBarrier(enemies);
                if (st != null)
                {
                    ApplyPoison(opponent, st, 3);
                    HyNotifyDebuffApplied(player, opponent, st);
                    ApplyWeaken(opponent, st, 2, 2);
                    HyNotifyDebuffApplied(player, opponent, st);
                }
                if (IsWounded(u) && !u.trHy1120StealthUsed && !u.stealthGranted && u.stealthTurns <= 0)
                {
                    u.stealthTurns = 1;
                    u.trHy1120StealthUsed = true;
                }
            }
            else if (k == "tr_hy_1134_a1")
            {
                int nonB = enemies.FindAll(e => !e.IsBarrier).Count;
                bool branchDrain = (nonB >= 2 || IsWounded(u));
                u.tauntGranted = true;
                u.trHyTempTaunt = true;
                u.trHyTempDr = Mathf.Max(u.trHyTempDr, 3);
                if (branchDrain)
                {
                    var top2 = SortStrongest(enemies);
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) HyReduceCurrentDef(top2[i], 2);
                    RestoreDef(player, u, 5);
                    var stNb = HyStrongestNonBarrier(Living(opponent));
                    if (stNb != null) { ApplyPoison(opponent, stNb, 3); HyNotifyDebuffApplied(player, opponent, stNb); }
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 7, u);
                        if (st.IsAlive) ApplyAntiHeal(opponent, st, 2);
                    }
                }
            }
            else if (k == "tr_hy_645_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (st.IsAlive)
                    {
                        HyStripOneBuff(st);
                        if (player.hand != null && player.hand.Count >= 5) ApplySkillLock(opponent, st, 1);
                    }
                }
            }
            else if (k == "tr_hy_645_a2")
            {
                var validBounce = enemies.FindAll(e => !e.IsBarrier && e.data != null && e.data.tier_num <= 4 &&
                    V2CardMechanicsEngine.GetMonsterOps(e)?.passives?.Exists(pa => pa != null && (pa.kind == "unshakeable" || pa.kind == "bounce_immune")) != true);
                if (validBounce.Count > 0)
                {
                    var wk = Weakest(validBounce);
                    if (wk != null) BounceEnemy(player, opponent, wk);
                }
                else
                {
                    var top2 = SortStrongest(enemies);
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        DamageUnit(opponent, player, top2[i], 6, u);
                        if (top2[i].IsAlive) { ApplyWeaken(opponent, top2[i], 2, 1); HyNotifyDebuffApplied(player, opponent, top2[i]); }
                    }
                }
            }
            else if (k == "tr_hy_760_a1")
            {
                var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    ApplyRoot(opponent, top2[i], 1);
                    ApplyPoison(opponent, top2[i], 3);
                    HyNotifyDebuffApplied(player, opponent, top2[i]);
                }
                var wounded = hybs.FindAll(IsWounded);
                if (wounded.Count > 0) RestoreDef(player, Weakest(wounded), 4);
            }
            else if (k == "tr_hy_760_a2")
            {
                u.trHyTempDr = Mathf.Max(u.trHyTempDr, 3);
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, e.poisonDmg > 0 || e.rootedTurns > 0));
                foreach (var item in snap)
                    if (item.e.IsAlive) DamageUnit(opponent, player, item.e, item.boosted ? 7 : 4, u);
            }
            else if (k == "tr_hy_960_a1")
            {
                RestoreDef(player, u, 6);
                u.trHyTempDr = Mathf.Max(u.trHyTempDr, 3);
                var frz = enemies.FindAll(e => e.frozenTurns > 0);
                if (frz.Count > 0)
                {
                    foreach (var e in frz) if (e.IsAlive) DamageUnit(opponent, player, e, 6, u);
                    DrawExtraCard(player, opponent);
                }
            }
            else if (k == "tr_hy_1041_a1")
            {
                u.tauntGranted = true;
                u.trHyTempTaunt = true;
                foreach (var h in otherHybs) GrantHyTempDefNext(h, 3);
                var deb = hybs.FindAll(HasAnyDebuff);
                if (deb.Count > 0) CleanseOne(player, opponent, Weakest(deb));
            }
            else if (k == "tr_hy_1041_a2")
            {
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, e.IsBarrier || e.tauntGranted || e.rootedTurns > 0));
                foreach (var item in snap)
                    if (item.e.IsAlive) DamageUnit(opponent, player, item.e, item.boosted ? 8 : 5, u);
            }
            else if (k == "tr_hy_662_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 7, u);
                    if (st.IsAlive) HyReduceCurrentDef(st, 3);
                }
            }
            else if (k == "tr_hy_662_a2")
            {
                var qual = enemies.FindAll(e => IsWounded(e) || HasAnyDebuff(e));
                if (qual.Count >= 2)
                {
                    var top2 = SortStrongest(enemies);
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        DamageUnit(opponent, player, top2[i], 8, u);
                        if (top2[i].IsAlive) HyStripOneBuff(top2[i]);
                    }
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 6, u);
                }
            }
            else if (k == "tr_hy_709_a1")
            {
                if (allies.Count > enemies.Count || hybs.Count >= 3)
                {
                    foreach (var h in hybs) { h.tempTurnAtk += 3; h.trTempPierce = true; }
                    var top2 = SortStrongest(enemies);
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], 6, u);
                }
                else
                {
                    RestoreDef(player, u, 10);
                    u.tempCleave1t = true;
                    u.trHyTempDr = Mathf.Max(u.trHyTempDr, 3);
                    var top2 = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        ApplyPoison(opponent, top2[i], 4);
                        HyNotifyDebuffApplied(player, opponent, top2[i]);
                        ApplyRoot(opponent, top2[i], 1);
                    }
                }
            }
            else if (k == "tr_hy_833_a1")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (st.IsAlive) ApplySkillLock(opponent, st, 1);
                }
                if (otherHybs.Count >= 2)
                {
                    foreach (var h in otherHybs) h.tempTurnAtk += 2;
                    DrawExtraCard(player, opponent);
                }
            }
            else if (k == "tr_hy_964_a1")
            {
                bool preFrozen = enemies.Exists(e => e.frozenTurns > 0);
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    DamageUnit(opponent, player, top2[i], 7, u);
                    if (top2[i].IsAlive) { ApplyWeaken(opponent, top2[i], 3, 2); HyNotifyDebuffApplied(player, opponent, top2[i]); }
                }
                if (preFrozen)
                {
                    var nonFrz = Living(opponent).FindAll(e => !e.IsBarrier && e.frozenTurns <= 0 && !e.statusImmune && e.statusImmuneTurns <= 0);
                    var tgtF = Strongest(nonFrz);
                    if (tgtF != null)
                    {
                        ApplyFreeze(opponent, tgtF, 1);
                        if (tgtF.frozenTurns > 0) u.tempTurnAtk += 4;
                    }
                }
            }
            else if (k == "tr_hy_964_a2")
            {
                int skillsBefore = u.trHySkillsBeforeCast;
                var snap = new List<(MonsterInstance e, bool boosted)>();
                foreach (var e in enemies) snap.Add((e, HasAnyDebuff(e)));
                foreach (var item in snap)
                    if (item.e.IsAlive) DamageUnit(opponent, player, item.e, item.boosted ? 9 : 6, u);
                if (skillsBefore >= 1 || LivingHybrids(player).Count >= 3)
                {
                    foreach (var h in LivingHybrids(player)) { h.tempTurnAtk += 3; HyGrantEvade1(h); }
                }
                else
                {
                    RestoreDef(player, u, 8);
                    if (!u.attackedThisTurn && !u.doubleStrike && !u.tempMcDoubleStrike)
                        u.tempMcDoubleStrike = true;
                }
            }
            else return false;
            return true;
        }
    }
}
