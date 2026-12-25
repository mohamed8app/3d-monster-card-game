using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public static partial class TribeMechanicsEngine
    {
        private static bool IsDemon(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null &&
                   string.Equals(u.data.tribe, "Demons", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingDemons(PlayerState p, MonsterInstance exclude = null)
        {
            var res = new List<MonsterInstance>();
            foreach (var u in Living(p))
                if (IsDemon(u) && u != exclude) res.Add(u);
            return res;
        }

        private static bool StripOneBuffBool(MonsterInstance u)
        {
            if (u == null) return false;
            if (u.stealthTurns > 0 || u.stealthGranted) { u.stealthTurns = 0; u.stealthGranted = false; return true; }
            if (u.tempTurnAtk > 0) { u.tempTurnAtk = 0; return true; }
            if (u.monTempDefExp > 0) { int d = u.monTempDefExp; u.monTempDefExp = 0; u.baseDef = Mathf.Max(1, u.baseDef - d); u.currentDef = Mathf.Min(u.currentDef, u.baseDef); return true; }
            if (u.statusImmuneTurns > 0) { u.statusImmuneTurns = 0; return true; }
            if (u.tauntGranted) { u.tauntGranted = false; return true; }
            if (u.doubleStrike) { u.doubleStrike = false; return true; }
            if (u.barUndyingReady) { u.barUndyingReady = false; return true; }
            return false;
        }

        private static bool RelocateDemonTargetTo(PlayerState owner, PlayerState opp, MonsterInstance u, int dst)
        {
            if (owner == null || u == null || !u.IsAlive || u.IsBarrier || u.rootedTurns > 0) return false;
            int src = SlotOf(owner, u);
            if (src < 0 || src == dst || !IsEmptyLane(owner, dst)) return false;
            owner.slots[src].ClearSlot();
            owner.slots[dst].PlaceMonster(u);
            MonsterMechanicsEngine.OnRelocate(owner, opp, u);
            return true;
        }

        private static void Notify665DiscardOrBounce(PlayerState owner)
        {
            if (owner == null) return;
            foreach (var ally in Living(owner))
            {
                if (ally.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa.kind == "tr_de_665_abyssal_tide_tithe" && OnceTurn(ally, "tr_de_665_p1"))
                    {
                        HealLeader(owner, 4);
                        var other = Strongest(LivingDemons(owner, ally));
                        if (other != null)
                        {
                            other.tempTurnAtk += 3;
                            ApplyTempDef(other, 3);
                        }
                    }
                }
            }
        }

        private static bool PayDemonBloodPact(PlayerState owner, PlayerState opp, int amt)
        {
            if (owner == null || amt <= 0 || owner.currentHp <= amt) return false;
            owner.currentHp = Mathf.Max(1, owner.currentHp - amt);
            owner.trDeBloodPactTurn = CurrentTurn;

            foreach (var ally in Living(owner))
            {
                if (ally.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa.kind == "tr_de_570_blood_cinder_tithe" && OnceTurn(ally, "tr_de_570_p1"))
                    {
                        var sorted = SortStrongest(Living(opp));
                        int cnt = 0;
                        foreach (var t in sorted)
                        {
                            if (t.IsBarrier) continue;
                            ApplyBurn(opp, t, 4, 2);
                            if (++cnt >= 2) break;
                        }
                        ally.tempTurnAtk += 3;
                    }
                    else if (pa.kind == "tr_de_1165_blood_pact_siphon_aura" && OnceTurn(ally, "tr_de_1165_p1"))
                    {
                        var tgt = Strongest(LivingDemons(owner, ally)) ?? ally;
                        tgt.tempTurnAtk += 2;
                        ApplyTempDef(tgt, 2);
                    }
                }
            }
            return true;
        }

        private static bool ForceDiscardEnemy(PlayerState owner, PlayerState opp, bool highest = true)
        {
            if (opp == null || opp.hand == null || opp.hand.Count == 0) return false;
            int bestIdx = 0;
            int bestCost = opp.hand[0] != null ? opp.hand[0].cost : 0;
            int bestId = opp.hand[0] != null ? opp.hand[0].id : 0;
            for (int i = 1; i < opp.hand.Count; i++)
            {
                var c = opp.hand[i];
                int cost = c != null ? c.cost : 0;
                int id = c != null ? c.id : 0;
                bool better = highest
                    ? (cost > bestCost || (cost == bestCost && id > bestId))
                    : (cost < bestCost || (cost == bestCost && id < bestId));
                if (better) { bestIdx = i; bestCost = cost; bestId = id; }
            }
            var card = opp.hand[bestIdx];
            opp.hand.RemoveAt(bestIdx);
            if (card != null && opp.graveyard != null) opp.graveyard.Add(card);
            Notify665DiscardOrBounce(owner);
            return true;
        }

        private static bool DemonBounceEnemy(PlayerState owner, PlayerState opp, int maxTier)
        {
            var cands = new List<MonsterInstance>();
            foreach (var e in Living(opp))
            {
                int tier = e.data != null ? e.data.tier_num : 1;
                if (!e.IsBarrier && e.rootedTurns <= 0 && tier <= maxTier) cands.Add(e);
            }
            if (cands.Count == 0) return false;
            cands.Sort((a, b) =>
            {
                int ta = a.data != null ? a.data.tier_num : 1;
                int tb = b.data != null ? b.data.tier_num : 1;
                int cmp = ta.CompareTo(tb);
                if (cmp != 0) return cmp;
                cmp = (a.GetEffectiveAtk(null) + a.currentDef).CompareTo(b.GetEffectiveAtk(null) + b.currentDef);
                if (cmp != 0) return cmp;
                return (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0);
            });
            bool ok = BounceEnemy(owner, opp, cands[0]);
            if (ok) Notify665DiscardOrBounce(owner);
            return ok;
        }

        private static void DemonOnEnemyAction(PlayerState enemySide, PlayerState defSide, MonsterInstance caster, bool isSpell)
        {
            if (enemySide == null || defSide == null) return;
            foreach (var u in Living(defSide))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    string k = pa.kind;
                    if (k == "tr_de_1086_hellhound_skill_tax" && !isSpell && caster != null)
                    {
                        if (OnceTurn(u, "tr_de_1086_p1"))
                        {
                            if (caster.IsAlive)
                            {
                                DamageUnit(enemySide, defSide, caster, 4, u);
                                if (caster.IsAlive) ApplyAntiHeal(enemySide, caster, 2);
                            }
                            enemySide.TakeLeaderDamage(3);
                        }
                    }
                    else if (k == "tr_de_851_colossus_overload_punish")
                    {
                        if (OnceTurn(u, "tr_de_851_p1"))
                        {
                            u.trDe851P1Turn = CurrentTurn;
                            u.tempTurnAtk += 3;
                            u.trDe851AtkUntil = CurrentTurn + 1;
                            var wk = Weakest(Living(enemySide));
                            if (wk != null) DamageUnit(enemySide, defSide, wk, 4, u);
                        }
                    }
                    else if (k == "tr_de_1298_sovereign_pact_tax")
                    {
                        if (OnceTurn(u, "tr_de_1298_p1"))
                        {
                            ForceDiscardEnemy(defSide, enemySide, false);
                            var st = Strongest(Living(enemySide));
                            if (st != null) DamageUnit(enemySide, defSide, st, 5, u);
                            enemySide.TakeLeaderDamage(3);
                        }
                    }
                }
            }
        }

        private static void DeOnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return;
            int mySlot = SlotOf(player, u);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_de_1372_hellhound_barbed_hide" || k == "tr_de_632_abyss_hound_guard" ||
                    k == "tr_de_814_nightmare_volt_ward" || k == "tr_de_673_briar_fiend_retort" ||
                    k == "tr_de_1450_dune_gargoyle_bulwark" || k == "tr_de_707_blight_matriarch_ward" ||
                    k == "tr_de_505_cinder_overlord_bulwark" || k == "tr_de_1417_obsidian_dune_fortress")
                    u.tauntGranted = true;
                if (k == "tr_de_814_nightmare_volt_ward")
                    u.spellImmuneGranted = true;

                if (k == "tr_de_895_frost_imp_reckless")
                {
                    if (PayDemonBloodPact(player, opponent, 2)) u.canAttack = true;
                }
                else if (k == "tr_de_1017_crag_imp_snare")
                {
                    var tgt = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                    ApplyRoot(opponent, tgt, 2);
                    if (LivingDemons(player, u).Count >= 1) u.tempTurnAtk += 2;
                }
                else if (k == "tr_de_587_drowned_executioner")
                {
                    u.stealthGranted = true;
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "tr_de_635_tide_imp_ambush")
                {
                    if (opponent?.hand != null && opponent.hand.Count >= 3) u.canAttack = true;
                }
                else if (k == "tr_de_962_frost_dread_punisher")
                {
                    var top2 = SortStrongest(Living(opponent));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyWeaken(opponent, top2[i], 2, 2);
                }
                else if (k == "tr_de_1210_radiant_imp_trickster")
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) { StripOneBuff(st); ApplyBlind(opponent, st, 1); }
                }
                else if (k == "tr_de_1320_sky_gargoyle_ambush")
                {
                    if (Living(opponent).Count >= 3 || (opponent?.hand != null && opponent.hand.Count >= 4)) u.canAttack = true;
                }
                else if (k == "tr_de_1060_rift_overlord_seal")
                {
                    LockLeftmostEmptySlot(opponent, 2);
                    var tgt = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                    if (tgt != null) ApplyVulnerable(opponent, tgt, 2);
                }
                else if (k == "tr_de_643_abyssal_hand_stalker")
                {
                    if (opponent?.hand != null && opponent.hand.Count >= 3)
                    {
                        u.stealthGranted = true;
                        u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    }
                }
            }
        }

        private static void DeOnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive) continue;
                if (u.trDeTempReflect > 0) u.trDeTempReflect = 0;
                if (u.trDe851AtkUntil == CurrentTurn) { u.tempTurnAtk += 3; u.trDe851AtkUntil = -1; }
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    string k = pa.kind;
                    if (k == "tr_de_879_frost_gargoyle_pact")
                    {
                        var other = Strongest(LivingDemons(activePlayer, u));
                        if (other != null && activePlayer.currentHp > 2 && OnceTurn(u, "tr_de_879_p1"))
                        {
                            if (PayDemonBloodPact(activePlayer, otherPlayer, 2))
                            {
                                other.tempTurnAtk += 3;
                                var st = Strongest(Living(otherPlayer));
                                ApplyWeaken(otherPlayer, st, 2, 2);
                            }
                        }
                    }
                    else if (k == "tr_de_1173_penitent_hound_mend")
                    {
                        if (activePlayer.currentHp * 4 < Mathf.Max(1, activePlayer.maxHp) * 3 && OnceTurn(u, "tr_de_1173_p1"))
                        {
                            HealLeader(activePlayer, 4);
                            var wounded = LivingDemons(activePlayer).FindAll(IsWounded);
                            if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 3);
                        }
                    }
                    else if (k == "tr_de_1008_crag_queen_pact")
                    {
                        if (Living(otherPlayer).Count >= 3 && OnceTurn(u, "tr_de_1008_p1"))
                        {
                            var top2 = SortStrongest(LivingDemons(activePlayer, u));
                            for (int i = 0; i < Mathf.Min(2, top2.Count); i++) top2[i].tempTurnAtk += 3;
                            LockLeftmostEmptySlot(otherPlayer, 1);
                        }
                    }
                    else if (k == "tr_de_1366_gale_torment_tithe" && OnceTurn(u, "tr_de_1366_p1"))
                    {
                        int oh = otherPlayer?.hand != null ? otherPlayer.hand.Count : 0;
                        if (oh >= 4)
                        {
                            var top2 = SortStrongest(Living(otherPlayer));
                            for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(otherPlayer, activePlayer, top2[i], 3, u);
                            u.monTempEv = Mathf.Max(u.monTempEv, 20);
                        }
                        else if (oh <= 2) otherPlayer?.TakeLeaderDamage(4);
                    }
                    else if (k == "tr_de_1452_dune_blood_tax" && OnceTurn(u, "tr_de_1452_p1"))
                    {
                        int bleeders = 0;
                        foreach (var e in Living(otherPlayer)) if (e.bleedTurns > 0) bleeders++;
                        if (bleeders > 0) otherPlayer?.TakeLeaderDamage(Mathf.Min(4, bleeders * 2));
                    }
                }
            }
        }

        private static void DeOnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    string k = pa.kind;
                    if (k == "tr_de_962_frost_dread_punisher" && OnceTurn(u, "tr_de_962_eot"))
                    {
                        var wks = SortStrongest(Living(otherPlayer).FindAll(IsWeakened));
                        int n = Mathf.Min(2, wks.Count);
                        for (int i = 0; i < n; i++) DamageUnit(otherPlayer, activePlayer, wks[i], 3, u);
                        if (n >= 2) otherPlayer?.TakeLeaderDamage(3);
                    }
                    else if (k == "tr_de_712_cerberus_hide_aura" && LivingDemons(activePlayer, u).Count >= 1 && OnceTurn(u, "tr_de_712_eot"))
                    {
                        var wounded = LivingDemons(activePlayer).FindAll(IsWounded);
                        if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 4);
                    }
                    else if (k == "tr_de_1450_wounded_torment_aura" && OnceTurn(u, "tr_de_1450_eot"))
                    {
                        var snap = SortStrongest(Living(otherPlayer).FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                        for (int i = 0; i < Mathf.Min(2, snap.Count); i++)
                            if (snap[i].IsAlive) DamageUnit(otherPlayer, activePlayer, snap[i], 3, u);
                    }
                    else if (k == "tr_de_707_parasitic_overgrowth" && OnceTurn(u, "tr_de_707_eot"))
                    {
                        var snap = SortStrongest(Living(otherPlayer).FindAll(e => e.poisonDmg > 0 || e.rootedTurns > 0));
                        int affected = 0;
                        for (int i = 0; i < Mathf.Min(2, snap.Count); i++)
                        {
                            if (snap[i].IsAlive) { DamageUnit(otherPlayer, activePlayer, snap[i], 3, u); affected++; }
                        }
                        if (affected > 0 && u.IsAlive) RestoreDef(activePlayer, u, Mathf.Min(6, affected * 3));
                    }
                    else if (k == "tr_de_665_drowned_court_aura" && OnceTurn(u, "tr_de_665_eot"))
                    {
                        int oh = otherPlayer?.hand != null ? otherPlayer.hand.Count : 0;
                        if (oh <= 2)
                        {
                            if (CurrentTurn - u.trDe665LastDrawTurn >= 2)
                            {
                                u.trDe665LastDrawTurn = CurrentTurn;
                                DrawExtraCard(activePlayer, otherPlayer);
                            }
                        }
                        else if (oh >= 4)
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null)
                            {
                                DamageUnit(otherPlayer, activePlayer, st, 4, u);
                                if (st.IsAlive) ApplyWeaken(otherPlayer, st, 2, 2);
                            }
                        }
                    }
                    else if (k == "tr_de_1417_overlord_blood_tithe" && OnceTurn(u, "tr_de_1417_eot"))
                    {
                        int cnt = 0;
                        foreach (var e in Living(otherPlayer)) if (IsWounded(e) || e.bleedTurns > 0) cnt++;
                        if (cnt >= 2) { RestoreDef(activePlayer, u, 5); otherPlayer?.TakeLeaderDamage(3); }
                    }
                    else if (k == "tr_de_1165_crimson_chalice_vigil" && activePlayer.currentHp * 4 < Mathf.Max(1, activePlayer.maxHp) * 3 && OnceTurn(u, "tr_de_1165_p2"))
                    {
                        HealLeader(activePlayer, 3);
                    }
                    else if (k == "tr_de_1298_void_throne_dominion" && OnceTurn(u, "tr_de_1298_eot"))
                    {
                        var top2 = SortStrongest(Living(otherPlayer));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(otherPlayer, activePlayer, top2[i], 4, u);
                        int emptyOrLocked = 0;
                        if (otherPlayer?.slots != null)
                        {
                            for (int sl = 0; sl < otherPlayer.slots.Length; sl++)
                            {
                                bool isEmp = !otherPlayer.slots[sl].IsOccupied || otherPlayer.slots[sl].currentMonster == null || !otherPlayer.slots[sl].currentMonster.IsAlive;
                                bool isLck = otherPlayer.IsSlotLocked(sl);
                                if (isEmp || isLck) emptyOrLocked++;
                            }
                        }
                        int face = Mathf.Min(3, emptyOrLocked);
                        if (face > 0) otherPlayer?.TakeLeaderDamage(face);
                        int debCnt = 0;
                        foreach (var e in Living(otherPlayer)) if (HasAnyDebuff(e)) debCnt++;
                        if (debCnt >= 2) HealLeader(activePlayer, 4);
                    }
                }
            }
        }

        private static void DeOnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || caster == null) return;
            if (IsDemon(caster))
            {
                bool isSecondDistinct = (player.trDeFirstDemonSkillTurn == CurrentTurn && player.trDeFirstDemonSkillCaster != null && player.trDeFirstDemonSkillCaster != caster);
                if (player.trDeFirstDemonSkillTurn != CurrentTurn)
                {
                    player.trDeFirstDemonSkillTurn = CurrentTurn;
                    player.trDeFirstDemonSkillCaster = caster;
                }
                foreach (var ally in Living(player))
                {
                    if (!ally.IsAlive || ally.silencedTurns > 0) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                    if (ops?.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa.kind == "tr_de_843_infernal_volt_queen" && ally != caster && OnceTurn(ally, "tr_de_843_p1"))
                        {
                            ally.tempTurnAtk += 3;
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, 3, ally);
                        }
                        else if (pa.kind == "tr_de_849_volt_chain_conduit" && isSecondDistinct && OnceTurn(ally, "tr_de_849_p1"))
                        {
                            caster.tempTurnAtk += 3;
                            ApplyTempDef(caster, 3);
                            var enemies = SortStrongest(Living(opponent));
                            if (enemies.Count > 0)
                            {
                                var st = enemies[0];
                                bool preImp = st.disarmTurns > 0 || st.skillLockedTurns > 0;
                                DamageUnit(opponent, player, st, 3, ally);
                                if (preImp && enemies.Count >= 2 && enemies[1].IsAlive)
                                    DamageUnit(opponent, player, enemies[1], 3, ally);
                            }
                        }
                    }
                }
            }
            DemonOnEnemyAction(player, opponent, caster, false);
        }

        private static void DeOnSpellCast(PlayerState player, PlayerState opponent)
        {
            DemonOnEnemyAction(player, opponent, null, true);
        }

        private static int DeAttackBonusDmg(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return 0;
            attacker.trDePreBleed = defender.bleedTurns > 0;
            attacker.trDePreBurn = defender.burnTurns > 0;
            attacker.trDePreDebuffed = HasAnyDebuff(defender);
            attacker.trDePreWeakened = IsWeakened(defender);
            attacker.trDePreBlindWkVuln = defender.blindTurns > 0 || IsWeakened(defender) || defender.vulnerableTurns > 0;

            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return 0;
            int mySlot = SlotOf(atkSide, attacker);
            int bonus = 0;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_de_895_imp_chill_sting" && attacker.trDePreWeakened && OnceTurn(attacker, "tr_de_895_p2_b"))
                    bonus += 3;
                else if (k == "tr_de_1017_imp_armor_crack" && OnceTurn(attacker, "tr_de_1017_p2"))
                {
                    if (defender.IsBarrier || defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt") || defender.rootedTurns > 0)
                        bonus += 4;
                    else if (attacker.currentDef > 2)
                    {
                        DamageUnit(atkSide, defSide, attacker, 2, null);
                        bonus += 3;
                    }
                }
                else if (k == "tr_de_635_tide_imp_ambush" && defSide?.hand != null && defSide.hand.Count >= 4 && OnceTurn(attacker, "tr_de_635_p1_b"))
                    bonus += 3;
                else if (k == "tr_de_1210_radiant_imp_trickster" && defender.currentDef > attacker.currentDef && OnceTurn(attacker, "tr_de_1210_p1_b"))
                    bonus += 4;
                else if (k == "tr_de_1335_wind_torment_flank" && (OppLaneEmpty(defSide, mySlot) || attacker.trDePreDebuffed) && OnceTurn(attacker, "tr_de_1335_p2"))
                    bonus += 3;
                else if (k == "tr_de_519_inferno_gargoyle_cleave" && Living(defSide).Count >= 3 && OnceTurn(attacker, "tr_de_519_p1_b"))
                    bonus += 4;
                else if (k == "tr_de_1086_dread_hound_discard" && attacker.trDePreDebuffed && OnceTurn(attacker, "tr_de_1086_p2_b"))
                    bonus += 3;
                else if (k == "tr_de_1087_chain_executioner_leech" && attacker.trDePreDebuffed && OnceTurn(attacker, "tr_de_1087_p1_b"))
                    bonus += 4;
                else if (k == "tr_de_1320_sky_gargoyle_ambush" && OppLaneEmpty(defSide, mySlot) && OnceTurn(attacker, "tr_de_1320_p1_b"))
                    bonus += 4;
                else if (k == "tr_de_1060_seismic_dominion" && OnceTurn(attacker, "tr_de_1060_p2_b"))
                {
                    bool c1 = HasLockedSlot(defSide);
                    bool c2 = defender.IsBarrier || defender.rootedTurns > 0 || defender.vulnerableTurns > 0;
                    bonus += (c1 ? 3 : 0) + (c2 ? 3 : 0);
                }
                else if (k == "tr_de_643_abyssal_hand_stalker" && OnceTurn(attacker, "tr_de_643_p1_b"))
                    bonus += Mathf.Min(5, defSide?.hand != null ? defSide.hand.Count : 0);
                else if (k == "tr_de_1267_searing_halo_judgement" && attacker.trDePreBlindWkVuln && OnceTurn(attacker, "tr_de_1267_p1_b"))
                    bonus += 5;
                else if (k == "tr_de_1249_penitent_colossus_wrath")
                {
                    bool lowHp = atkSide != null && atkSide.currentHp * 100 < Mathf.Max(1, atkSide.maxHp) * 65;
                    bool paidBp = atkSide != null && atkSide.trDeBloodPactTurn == CurrentTurn;
                    if ((lowHp || paidBp) && OnceTurn(attacker, "tr_de_1249_p1_b")) bonus += 5;
                }
            }
            return bonus;
        }

        private static void DeOnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender, int dmg, int dealt, int defPreDef)
        {
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                // Static Pierce overkill
                if ((k == "tr_de_843_infernal_volt_queen" || k == "tr_de_1087_chain_executioner_leech" ||
                     k == "tr_de_1060_rift_overlord_seal" || k == "tr_de_1267_searing_halo_judgement") && !defender.IsAlive)
                {
                    int ov = Mathf.Max(0, dmg - defPreDef);
                    if (ov > 0) defSide?.TakeLeaderDamage(ov);
                }
                // Static 40% Cleave
                if (k == "tr_de_519_inferno_gargoyle_cleave" || k == "tr_de_851_chain_lightning_breaker" || k == "tr_de_1249_penitent_colossus_wrath")
                {
                    int clDmg = Mathf.Max(1, (dmg * 40) / 100);
                    foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                        if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                }

                if (k == "tr_de_895_imp_chill_sting" && defender.IsAlive && OnceTurn(attacker, "tr_de_895_p2_a"))
                    ApplyWeaken(defSide, defender, 2, 2);
                else if (k == "tr_de_1372_blood_sand_surge" && attacker.trDePreBleed && OnceTurn(attacker, "tr_de_1372_p2"))
                {
                    defSide?.TakeLeaderDamage(3);
                    if (attacker.IsAlive) RestoreDef(atkSide, attacker, 3);
                }
                else if (k == "tr_de_523_ember_imp_frenzy" && OnceTurn(attacker, "tr_de_523_p1"))
                {
                    if (defender.IsAlive) ApplyBurn(defSide, defender, 3, 2);
                    if (attacker.trDePreBurn) defSide?.TakeLeaderDamage(3);
                }
                else if (k == "tr_de_1210_radiant_imp_trickster" && defender.IsAlive && defender.currentDef > attacker.currentDef && OnceTurn(attacker, "tr_de_1210_p1_a"))
                    ApplyBlind(defSide, defender, 1);
                else if (k == "tr_de_519_inferno_gargoyle_cleave" && defender.IsAlive && Living(defSide).Count >= 3 && OnceTurn(attacker, "tr_de_519_p1_a"))
                    ApplyBurn(defSide, defender, 4, 2);
                else if (k == "tr_de_1087_chain_executioner_leech" && attacker.trDePreDebuffed && dealt > 0 && OnceTurn(attacker, "tr_de_1087_p1_l"))
                    HealLeader(atkSide, Mathf.Max(1, Mathf.RoundToInt(dealt * 0.30f)));
                else if (k == "tr_de_570_pyre_harvest_strike" && attacker.trDePreBurn && OnceTurn(attacker, "tr_de_570_p2"))
                {
                    var adjs = AdjUnits(defSide, SlotOf(defSide, defender)).FindAll(a => !a.IsBarrier);
                    if (adjs.Count > 0) ApplyBurn(defSide, Strongest(adjs), 3, 2);
                    HealLeader(atkSide, 4);
                }
                else if (k == "tr_de_851_chain_lightning_breaker" && defender.IsAlive && OnceTurn(attacker, "tr_de_851_p2_a"))
                    ApplyDisarm(defSide, defender, 1);
                else if (k == "tr_de_1267_searing_halo_judgement" && attacker.trDePreBlindWkVuln && OnceTurn(attacker, "tr_de_1267_p1_h"))
                    HealLeader(atkSide, 4);
                else if (k == "tr_de_1452_hemorrhage_warden" && defender.IsAlive && OnceTurn(attacker, "tr_de_1452_p2"))
                {
                    if (attacker.trDePreBleed) ApplyWeaken(defSide, defender, 3, 2);
                    ApplyBleed(defSide, defender, 3);
                }
                else if (k == "tr_de_1249_penitent_colossus_wrath" && defender.IsAlive)
                {
                    bool lowHp = atkSide != null && atkSide.currentHp * 100 < Mathf.Max(1, atkSide.maxHp) * 65;
                    bool paidBp = atkSide != null && atkSide.trDeBloodPactTurn == CurrentTurn;
                    if ((lowHp || paidBp) && OnceTurn(attacker, "tr_de_1249_p1_s")) StripOneBuff(defender);
                }
            }
        }

        private static int DeGetCombatDmgReduce(MonsterInstance defender)
        {
            if (defender == null || defender.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return 0;
            int dr = 0;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_de_632_abyss_hound_guard" || k == "tr_de_712_cerberus_hide_aura" ||
                    k == "tr_de_1450_dune_gargoyle_bulwark" || k == "tr_de_707_blight_matriarch_ward")
                    dr += 2;
                else if (k == "tr_de_505_cinder_overlord_bulwark" || k == "tr_de_1417_obsidian_dune_fortress")
                    dr += 3;
            }
            return dr;
        }

        private static int DeGetAoeDmgReduce(PlayerState defSide, MonsterInstance defender)
        {
            if (!IsDemon(defender)) return 0;
            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
            {
                if (adj.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                    if (pa.kind == "tr_de_712_cerberus_hide_aura") return 3;
            }
            return 0;
        }

        private static void DeOnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null || !defender.IsAlive || actualDealt <= 0) return;
            if (defender.trDeTempReflect > 0 && attacker != null && attacker.IsAlive)
                DamageUnit(atkSide, defSide, attacker, defender.trDeTempReflect, null);
            if (defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;

            bool preBleed = attacker != null && attacker.bleedTurns > 0;
            bool prePoisRoot = attacker != null && (attacker.poisonDmg > 0 || attacker.rootedTurns > 0);
            bool preBurn = attacker != null && attacker.burnTurns > 0;

            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_de_1372_blood_sand_surge" && preBleed && OnceTurn(defender, "tr_de_1372_p2"))
                {
                    atkSide?.TakeLeaderDamage(3);
                    RestoreDef(defSide, defender, 3);
                }
            }

            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_de_1372_hellhound_barbed_hide" && OnceTurn(defender, "tr_de_1372_p1"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, 3, null);
                        if (attacker.IsAlive) ApplyBleed(atkSide, attacker, 3);
                    }
                }
                else if (k == "tr_de_632_abyss_hound_guard" && attacker != null && attacker.GetEffectiveAtk(null) > defender.GetEffectiveAtk(null) && OnceTurn(defender, "tr_de_632_p1"))
                {
                    RestoreDef(defSide, defender, 4);
                    if (attacker.IsAlive) ApplyWeaken(atkSide, attacker, 2, 2);
                }
                else if (k == "tr_de_814_nightmare_volt_ward" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_de_814_p1"))
                {
                    if (HasActiveSkill(attacker)) ApplySkillLock(atkSide, attacker, 1);
                    else ApplyDisarm(atkSide, attacker, 1);
                }
                else if (k == "tr_de_673_briar_fiend_retort" && OnceTurn(defender, "tr_de_673_p1"))
                {
                    if (prePoisRoot) RestoreDef(defSide, defender, 5);
                    if (attacker != null && attacker.IsAlive) { ApplyPoison(atkSide, attacker, 3); ApplyRoot(atkSide, attacker, 1); }
                }
                else if (k == "tr_de_1450_dune_gargoyle_bulwark" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_de_1450_p1"))
                {
                    ApplyBleed(atkSide, attacker, 3);
                    ApplyBlind(atkSide, attacker, 1);
                }
                else if (k == "tr_de_707_blight_matriarch_ward" && OnceTurn(defender, "tr_de_707_p1"))
                {
                    if (attacker != null && attacker.IsAlive) { ApplyPoison(atkSide, attacker, 4); ApplyAntiHeal(atkSide, attacker, 2); }
                    var other = Weakest(LivingDemons(defSide, defender));
                    if (other != null && other.trDe707Buffed < 6)
                    {
                        int add = Mathf.Min(3, 6 - other.trDe707Buffed);
                        other.baseDef += add;
                        other.currentDef += add;
                        other.trDe707Buffed += add;
                    }
                }
                else if (k == "tr_de_505_cinder_overlord_bulwark" && OnceTurn(defender, "tr_de_505_p1"))
                {
                    if (preBurn) atkSide?.TakeLeaderDamage(3);
                    if (attacker != null && attacker.IsAlive) ApplyBurn(atkSide, attacker, 4, 2);
                }
                else if (k == "tr_de_1417_obsidian_dune_fortress" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_de_1417_p1"))
                {
                    DamageUnit(atkSide, defSide, attacker, 4, null);
                    if (attacker.IsAlive) ApplyBleed(atkSide, attacker, 3);
                }
            }
        }

        private static int DeGetEvasionBonus(MonsterInstance u)
        {
            if (u == null || u.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return 0;
            int ev = 0;
            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_de_1335_gale_fiend_evasion") ev += 20;
                else if (pa.kind == "tr_de_1298_sovereign_pact_tax") ev += 25;
            }
            return ev;
        }

        private static void DeOnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (evader == null || !evader.IsAlive || evader.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(evader);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_de_1335_gale_fiend_evasion" && OnceTurn(evader, "tr_de_1335_ev"))
                {
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 4, null);
                    atkSide?.TakeLeaderDamage(2);
                }
            }
        }

        private static void DeOnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit)
        {
            if (killerUnit == null || !killerUnit.IsAlive || killerUnit.silencedTurns > 0 || owner == opp) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_de_587_drowned_executioner" && OnceTurn(killerUnit, "tr_de_587_kill"))
                {
                    ForceDiscardEnemy(opp, owner, true);
                    if (CurrentTurn - killerUnit.trDe587LastDrawTurn >= 2)
                    {
                        killerUnit.trDe587LastDrawTurn = CurrentTurn;
                        DrawExtraCard(opp, owner);
                    }
                }
                else if (k == "tr_de_1086_dread_hound_discard" && OnceTurn(killerUnit, "tr_de_1086_kill"))
                {
                    ForceDiscardEnemy(opp, owner, false);
                }
                else if (k == "tr_de_1087_chain_executioner_leech" && killerUnit.trDe1087AtkGained < 6)
                {
                    int add = Mathf.Min(2, 6 - killerUnit.trDe1087AtkGained);
                    killerUnit.baseAtk += add;
                    killerUnit.trDe1087AtkGained += add;
                }
                else if (k == "tr_de_851_chain_lightning_breaker" && OnceTurn(killerUnit, "tr_de_851_kill"))
                {
                    var rem = Living(owner).FindAll(e => e != u);
                    var st = Strongest(rem);
                    if (st != null) DamageUnit(owner, opp, st, 5, killerUnit);
                    owner?.TakeLeaderDamage(3);
                }
                else if (k == "tr_de_1060_seismic_dominion" && OnceTurn(killerUnit, "tr_de_1060_kill"))
                {
                    if (killerUnit.trDe1060Gained < 6)
                    {
                        int add = Mathf.Min(2, 6 - killerUnit.trDe1060Gained);
                        killerUnit.baseAtk += add;
                        killerUnit.baseDef += add;
                        killerUnit.currentDef += add;
                        killerUnit.trDe1060Gained += add;
                    }
                    int vSlot = SlotOf(owner, u);
                    if (vSlot >= 0 && owner?.laneLockedTurns != null && vSlot < owner.laneLockedTurns.Length)
                        owner.laneLockedTurns[vSlot] = Mathf.Max(owner.laneLockedTurns[vSlot], 1);
                }
                else if (k == "tr_de_1267_radiant_chain_confiscate" && OnceTurn(killerUnit, "tr_de_1267_kill"))
                {
                    if (killerUnit.trDe1267AtkGained < 6)
                    {
                        int add = Mathf.Min(3, 6 - killerUnit.trDe1267AtkGained);
                        killerUnit.baseAtk += add;
                        killerUnit.trDe1267AtkGained += add;
                    }
                    var rem = Living(owner).FindAll(e => e != u && !e.IsBarrier);
                    var st = Strongest(rem);
                    if (st != null) ApplyBlind(owner, st, 1);
                }
            }
        }

        private static bool DeExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            string k = op != null ? op.kind : "";
            if (string.IsNullOrEmpty(k) || !k.StartsWith("tr_de_")) return false;
            var enemies = Living(opponent);
            int mySlot = SlotOf(player, u);

            if (k == "tr_de_889_frost_chain_punish")
            {
                u.tauntGranted = true;
                ApplyTempDef(u, 4);
                if (enemies.Count > Living(player).Count || IsWounded(u))
                {
                    ApplyWeaken(opponent, Strongest(enemies), 3, 2);
                    LockLeftmostEmptySlot(opponent, 1);
                }
            }
            else if (k == "tr_de_1104_gargoyle_spite_ward")
            {
                u.tauntGranted = true;
                u.trDeTempReflect = Mathf.Max(u.trDeTempReflect, 3);
                ApplyTempDef(u, 3);
                if (opponent?.hand != null && opponent.hand.Count >= 4)
                    ApplyVulnerable(opponent, Strongest(enemies), 1);
            }
            else if (k == "tr_de_523_infernal_pact_blast")
            {
                if (player.currentHp > 3 && PayDemonBloodPact(player, opponent, 3))
                {
                    var top2 = SortStrongest(Living(opponent));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        DamageUnit(opponent, player, top2[i], 6, u);
                        if (top2[i].IsAlive) ApplyBurn(opponent, top2[i], 3, 2);
                    }
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 4, u);
                }
            }
            else if (k == "tr_de_632_tidal_hound_snarl")
            {
                if (!DemonBounceEnemy(player, opponent, 2))
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 5, u);
                    HealLeader(player, 3);
                }
            }
            else if (k == "tr_de_635_reckless_surge_bite")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (tgt != null)
                {
                    int dmg = 5;
                    if (u.currentDef > 3) { DamageUnit(player, opponent, u, 3, null); dmg = 9; }
                    DamageUnit(opponent, player, tgt, dmg, u);
                    if (!tgt.IsAlive) DrawExtraCard(player, opponent);
                }
            }
            else if (k == "tr_de_814_static_dread_jolt")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, 5, u);
                    if (tgt.IsAlive) ApplyDisarm(opponent, tgt, 1);
                }
                if (opponent != null && player.currentHp < opponent.currentHp && u.IsAlive)
                    RestoreDef(player, u, 5);
            }
            else if (k == "tr_de_1173_radiant_chain_cleanse")
            {
                var debs = LivingDemons(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CleanseOne(player, opponent, Strongest(debs));
                var nb = enemies.FindAll(e => !e.IsBarrier);
                if (nb.Count > 0) ApplyBlind(opponent, Strongest(nb), 1);
                var ally = Strongest(LivingDemons(player, u)) ?? u;
                ally.tempTurnAtk += 3;
            }
            else if (k == "tr_de_1335_tempest_blood_rush")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (player.currentHp > 3 && PayDemonBloodPact(player, opponent, 3))
                {
                    if (tgt != null)
                    {
                        DamageUnit(opponent, player, tgt, 6, u);
                        if (tgt.IsAlive) PushAdjLeftFirst(opponent, player, tgt);
                    }
                    u.monTempEv = Mathf.Max(u.monTempEv, 20);
                }
                else if (tgt != null) DamageUnit(opponent, player, tgt, 4, u);
            }
            else if (k == "tr_de_673_venom_dread_pulse")
            {
                var top2 = SortStrongest(enemies);
                int n = Mathf.Min(2, top2.Count);
                int preCnt = 0;
                for (int i = 0; i < n; i++) if (top2[i].poisonDmg > 0 || top2[i].rootedTurns > 0) preCnt++;
                for (int i = 0; i < n; i++) DamageUnit(opponent, player, top2[i], 5, u);
                if (preCnt > 0) HealLeader(player, Mathf.Min(6, preCnt * 3));
            }
            else if (k == "tr_de_1008_obsidian_chain_bind")
            {
                var elig = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, elig.Count); i++) ApplyRoot(opponent, elig[i], 1);
                var wkD = Weakest(LivingDemons(player)) ?? u;
                ApplyTempDef(wkD, 5);
                if (Living(opponent).Count >= 3)
                    foreach (var e in Living(opponent)) DamageUnit(opponent, player, e, 4, u);
            }
            else if (k == "tr_de_1196_penitent_fiend_salve")
            {
                bool preLower = opponent != null && player.currentHp < opponent.currentHp;
                HealLeader(player, 6);
                var debs = LivingDemons(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CleanseOne(player, opponent, Strongest(debs));
                if (preLower)
                {
                    var ally = Strongest(LivingDemons(player, u)) ?? u;
                    ApplyTempDef(ally, 4);
                }
            }
            else if (k == "tr_de_1196_blinding_torment_ray")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, 6, u);
                    if (tgt.IsAlive) { StripOneBuff(tgt); ApplyBlind(opponent, tgt, 1); }
                }
            }
            else if (k == "tr_de_1320_gale_talon_snatch")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, 7, u);
                    if (tgt.IsAlive) PushAdjLeftFirst(opponent, player, tgt);
                    else
                    {
                        u.stealthGranted = true;
                        u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        opponent?.TakeLeaderDamage(4);
                    }
                }
            }
            else if (k == "tr_de_1450_scouring_sand_pact")
            {
                int wb = 0;
                foreach (var e in enemies) if (IsWounded(e) || e.bleedTurns > 0) wb++;
                RestoreDef(player, u, 6);
                var nb = enemies.FindAll(e => !e.IsBarrier);
                if (nb.Count > 0) ApplyBleed(opponent, Strongest(nb), 3);
                if (wb >= 2) opponent?.TakeLeaderDamage(4);
            }
            else if (k == "tr_de_570_crown_of_cinders")
            {
                if (player.currentHp > 4)
                {
                    int preBurn = 0;
                    foreach (var e in enemies) if (e.burnTurns > 0) preBurn++;
                    if (PayDemonBloodPact(player, opponent, 4))
                    {
                        foreach (var e in Living(opponent)) DamageUnit(opponent, player, e, 6, u);
                        if (preBurn > 0) opponent?.TakeLeaderDamage(Mathf.Min(9, preBurn * 3));
                    }
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 7, u);
                        if (st.IsAlive) ApplyBurn(opponent, st, 4, 2);
                    }
                }
            }
            else if (k == "tr_de_707_thorn_covenant_snare")
            {
                int debCnt = 0;
                foreach (var e in enemies) if (HasAnyDebuff(e)) debCnt++;
                var elig = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, elig.Count); i++) ApplyRoot(opponent, elig[i], 2);
                if (elig.Count > 0) DamageUnit(opponent, player, elig[0], 6, u);
                if (debCnt >= 2)
                {
                    HealLeader(player, 6);
                    foreach (var d in LivingDemons(player, u)) ApplyTempDef(d, 2);
                }
            }
            else if (k == "tr_de_849_surge_shackle_order")
            {
                var withSk = SortStrongest(enemies.FindAll(HasActiveSkill));
                if (withSk.Count > 0) ApplySkillLock(opponent, withSk[0], 1);
                else if (enemies.Count > 0) ApplyDisarm(opponent, Strongest(enemies), 1);
                var ally = Strongest(LivingDemons(player, u));
                if (ally != null) { ally.tempTurnAtk += 4; ally.trTempPierce = true; }
            }
            else if (k == "tr_de_849_blood_arc_overcharge")
            {
                if (player.currentHp > 4 && PayDemonBloodPact(player, opponent, 4))
                {
                    var top2 = SortStrongest(Living(opponent));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], 7, u);
                    var ally = Strongest(LivingDemons(player, u));
                    if (ally != null) ally.trDeNextSkillDisc = Mathf.Max(ally.trDeNextSkillDisc, 1);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 5, u);
                }
            }
            else if (k == "tr_de_851_tempest_pit_slam")
            {
                var st = Strongest(enemies);
                bool cond = (u.trDe851P1Turn >= CurrentTurn - 1) || (enemies.Count >= 3);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 9, u);
                    if (cond)
                    {
                        if (st.IsAlive) StripOneBuff(st);
                        foreach (var e in Living(opponent)) if (e != st) DamageUnit(opponent, player, e, 4, u);
                    }
                }
            }
            else if (k == "tr_de_1364_gale_chain_abduct")
            {
                var cands = SortStrongest(enemies.FindAll(e => SlotOf(opponent, e) != mySlot && !e.IsBarrier && e.rootedTurns <= 0));
                var tgt = cands.Count > 0 ? cands[0] : Strongest(enemies);
                if (tgt != null)
                {
                    if (SlotOf(opponent, tgt) != mySlot && !tgt.IsBarrier && tgt.rootedTurns <= 0 && IsEmptyLane(opponent, mySlot))
                        RelocateDemonTargetTo(opponent, player, tgt, mySlot);
                    DamageUnit(opponent, player, tgt, 6, u);
                    if (tgt.IsAlive) ApplyVulnerable(opponent, tgt, 1);
                }
                u.monTempEv = Mathf.Max(u.monTempEv, 25);
            }
            else if (k == "tr_de_1364_blood_gale_guillotine")
            {
                var wounded = enemies.FindAll(IsWounded);
                var tgt = wounded.Count > 0 ? Weakest(wounded) : Weakest(enemies);
                if (player.currentHp > 4 && PayDemonBloodPact(player, opponent, 4))
                {
                    if (tgt != null)
                    {
                        bool preBonus = OppLaneEmpty(opponent, mySlot) || HasAnyDebuff(tgt);
                        DamageUnit(opponent, player, tgt, preBonus ? 15 : 11, u);
                        if (!tgt.IsAlive)
                        {
                            u.stealthGranted = true;
                            u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                            ForceDiscardEnemy(player, opponent, true);
                        }
                    }
                }
                else if (tgt != null) DamageUnit(opponent, player, tgt, 7, u);
            }
            else if (k == "tr_de_1366_cyclone_scatter_roar")
            {
                var movables = SortStrongest(enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0));
                int n = Mathf.Min(2, movables.Count);
                bool movedAny = false;
                for (int i = 0; i < n; i++)
                {
                    var e = movables[i];
                    if (!e.IsAlive) continue;
                    int oldSl = SlotOf(opponent, e);
                    if (PushAdjLeftFirst(opponent, player, e) && SlotOf(opponent, e) != oldSl)
                    {
                        movedAny = true;
                        DamageUnit(opponent, player, e, 5, u);
                        if (e.IsAlive) ApplyDisarm(opponent, e, 1);
                    }
                }
                if (!movedAny)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) DamageUnit(opponent, player, st, 5, u);
                }
            }
            else if (k == "tr_de_1366_hollow_wind_extortion")
            {
                bool discOk = ForceDiscardEnemy(player, opponent, true);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyWeaken(opponent, top2[i], 3, 2);
                if (discOk) { HealLeader(player, 4); ApplyTempDef(u, 4); }
            }
            else if (k == "tr_de_1397_razor_sand_shackles")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    DamageUnit(opponent, player, top2[i], 5, u);
                    if (top2[i].IsAlive) { ApplyBleed(opponent, top2[i], 3); ApplyAntiHeal(opponent, top2[i], 2); }
                }
                ApplyTempDef(u, 3);
            }
            else if (k == "tr_de_1397_execution_sandstorm")
            {
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                bool killedAny = false;
                if (snap.Count > 0)
                {
                    var surv = new List<MonsterInstance>();
                    foreach (var e in snap)
                    {
                        if (!e.IsAlive) continue;
                        DamageUnit(opponent, player, e, 6, u);
                        if (!e.IsAlive) killedAny = true;
                        else surv.Add(e);
                    }
                    if (surv.Count > 0) ApplyBlind(opponent, Strongest(surv), 1);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 6, u);
                        if (!st.IsAlive) killedAny = true;
                        else ApplyBleed(opponent, st, 3);
                    }
                }
                if (killedAny)
                {
                    HealLeader(player, 5);
                    var ally = Strongest(LivingDemons(player, u));
                    if (ally != null && ally.trDe1397AtkGained < 6)
                    {
                        int add = Mathf.Min(3, 6 - ally.trDe1397AtkGained);
                        ally.baseAtk += add;
                        ally.trDe1397AtkGained += add;
                    }
                }
            }
            else if (k == "tr_de_505_hellfire_tithe_nova")
            {
                if (player.currentHp > 4)
                {
                    var preBurning = new HashSet<MonsterInstance>();
                    foreach (var e in enemies) if (e.burnTurns > 0) preBurning.Add(e);
                    if (PayDemonBloodPact(player, opponent, 4))
                    {
                        RestoreDef(player, u, 8);
                        foreach (var e in Living(opponent))
                            DamageUnit(opponent, player, e, preBurning.Contains(e) ? 8 : 6, u);
                    }
                }
                else
                {
                    RestoreDef(player, u, 6);
                    var st = Strongest(enemies);
                    if (st != null) ApplyBurn(opponent, st, 4, 2);
                }
            }
            else if (k == "tr_de_643_undertow_banish")
            {
                if (!DemonBounceEnemy(player, opponent, 3))
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 8, u);
                }
            }
            else if (k == "tr_de_643_drowned_extortion_strike")
            {
                var wk = Weakest(enemies);
                if (wk != null)
                {
                    DamageUnit(opponent, player, wk, 10, u);
                    if (!wk.IsAlive)
                    {
                        ForceDiscardEnemy(player, opponent, true);
                        if (CurrentTurn - u.trDe643LastDrawTurn >= 2)
                        {
                            u.trDe643LastDrawTurn = CurrentTurn;
                            DrawExtraCard(player, opponent);
                        }
                    }
                }
            }
            else if (k == "tr_de_1165_blood_chalice_tithe")
            {
                int debCnt = 0;
                foreach (var e in enemies) if (HasAnyDebuff(e)) debCnt++;
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 6, u);
                    if (st.IsAlive) ApplyAntiHeal(opponent, st, 2);
                }
                HealLeader(player, debCnt >= 2 ? 9 : 5);
                var debs = LivingDemons(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CleanseOne(player, opponent, Strongest(debs));
            }
            else if (k == "tr_de_1165_infernal_blood_coronation")
            {
                if (player.currentHp > 5 && PayDemonBloodPact(player, opponent, 5))
                {
                    foreach (var d in LivingDemons(player, u)) { d.tempTurnAtk += 4; d.trTempPierce = true; }
                    var top2 = SortStrongest(Living(opponent));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyVulnerable(opponent, top2[i], 2);
                }
                else
                {
                    var ally = Strongest(LivingDemons(player, u)) ?? u;
                    ally.tempTurnAtk += 4;
                }
            }
            else if (k == "tr_de_1267_penance_beam_execution")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool stripped = StripOneBuffBool(st);
                    DamageUnit(opponent, player, st, stripped ? 14 : 10, u);
                    if (st.IsAlive) ApplyBlind(opponent, st, 1);
                }
            }
            else if (k == "tr_de_1452_sand_shackle_silence")
            {
                var withSk = SortStrongest(enemies.FindAll(HasActiveSkill));
                var tgt = withSk.Count > 0 ? withSk[0] : Strongest(enemies);
                if (tgt != null)
                {
                    if (withSk.Count > 0) ApplySkillLock(opponent, tgt, 1);
                    else ApplyDisarm(opponent, tgt, 1);
                    DamageUnit(opponent, player, tgt, 6, u);
                    if (tgt.IsAlive) ApplyBleed(opponent, tgt, 3);
                }
            }
            else if (k == "tr_de_1452_crimson_dune_collapse")
            {
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                if (snap.Count > 0)
                {
                    for (int i = 0; i < Mathf.Min(2, snap.Count); i++)
                        if (snap[i].IsAlive) DamageUnit(opponent, player, snap[i], 8, u);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 8, u);
                        if (st.IsAlive) ApplyAntiHeal(opponent, st, 2);
                    }
                }
            }
            else if (k == "tr_de_665_tidal_pact_extortion")
            {
                bool discOk = ForceDiscardEnemy(player, opponent, true);
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, 6, u);
                if (discOk) LockLeftmostEmptySlot(opponent, 1);
            }
            else if (k == "tr_de_665_siren_queen_mana_lock")
            {
                if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                var wounded = LivingDemons(player).FindAll(IsWounded);
                if (wounded.Count > 0) RestoreDef(player, Weakest(wounded), 6);
                foreach (var d in LivingDemons(player, u)) d.tempTurnAtk += 2;
            }
            else if (k == "tr_de_1249_blinding_judgment_slam")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 9, u);
                    if (st.IsAlive) { ApplyBlind(opponent, st, 1); ApplyVulnerable(opponent, st, 1); }
                }
                HealLeader(player, 5);
            }
            else if (k == "tr_de_1249_solar_blood_cataclysm")
            {
                if (player.currentHp > 5 && PayDemonBloodPact(player, opponent, 5))
                {
                    int kills = 0;
                    var surv = new List<MonsterInstance>();
                    foreach (var e in Living(opponent))
                    {
                        DamageUnit(opponent, player, e, 8, u);
                        if (!e.IsAlive) kills++;
                        else if (!e.IsBarrier) surv.Add(e);
                    }
                    if (surv.Count > 0) ApplyBlind(opponent, Strongest(surv), 1);
                    if (kills > 0) HealLeader(player, Mathf.Min(8, kills * 4));
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, 9, u);
                        if (st.IsAlive) ApplyBlind(opponent, st, 1);
                    }
                    HealLeader(player, 5);
                }
            }
            else if (k == "tr_de_1417_scouring_chain_bastion")
            {
                ApplyTempDef(u, 6);
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyWeaken(opponent, top2[i], 3, 2);
            }
            else if (k == "tr_de_1417_desert_verdict_collapse")
            {
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                if (snap.Count > 0)
                {
                    foreach (var e in snap)
                    {
                        if (!e.IsAlive) continue;
                        DamageUnit(opponent, player, e, 7, u);
                        if (e.IsAlive) ApplyAntiHeal(opponent, e, 2);
                    }
                }
                else
                {
                    var top2 = SortStrongest(enemies);
                    var surv = new List<MonsterInstance>();
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        DamageUnit(opponent, player, top2[i], 7, u);
                        if (top2[i].IsAlive) surv.Add(top2[i]);
                    }
                    if (surv.Count > 0) ApplyBleed(opponent, Strongest(surv), 3);
                }
            }
            else if (k == "tr_de_1361_archdemon_sky_guillotine")
            {
                var debs = SortStrongest(enemies.FindAll(HasAnyDebuff));
                var tgt = debs.Count > 0 ? debs[0] : Strongest(enemies);
                if (tgt != null)
                {
                    bool preCond = HasAnyDebuff(tgt) || OppLaneEmpty(opponent, mySlot);
                    DamageUnit(opponent, player, tgt, preCond ? 19 : 14, u);
                    if (!tgt.IsAlive)
                    {
                        opponent?.TakeLeaderDamage(8);
                        ForceDiscardEnemy(player, opponent, true);
                        u.stealthGranted = true;
                        u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    }
                    else
                    {
                        ApplyDisarm(opponent, tgt, 1);
                        ApplyVulnerable(opponent, tgt, 2);
                        if (!tgt.IsBarrier && tgt.rootedTurns <= 0) PushAdjLeftFirst(opponent, player, tgt);
                    }
                }
            }
            else return false;
            return true;
        }
    }
}
