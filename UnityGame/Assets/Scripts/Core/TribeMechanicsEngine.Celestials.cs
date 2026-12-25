using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public static partial class TribeMechanicsEngine
    {
        private static bool IsCelestial(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null &&
                   string.Equals(u.data.tribe, "Celestials", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingCelestials(PlayerState p, MonsterInstance exclude = null)
        {
            var res = new List<MonsterInstance>();
            foreach (var u in Living(p))
                if (IsCelestial(u) && u != exclude) res.Add(u);
            return res;
        }

        private static bool IsFullDef(MonsterInstance u) => u != null && u.IsAlive && u.currentDef >= u.baseDef;

        private static bool HasPositiveBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            return u.stealthTurns > 0 || u.stealthGranted || u.tempTurnAtk > 0 || u.monTempDefExp > 0
                || u.statusImmuneTurns > 0 || u.doubleStrike || u.barUndyingReady || u.monTempEv > 0;
        }

        private static bool HpGe70(PlayerState p) => p != null && p.currentHp * 100 >= Mathf.Max(1, p.maxHp) * 70;

        private static void GrantTempDefNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.trCeTempDefNext += amt;
        }

        private static void CelNotifyStrip(PlayerState owner, PlayerState opp)
        {
            if (owner == null) return;
            foreach (var ally in Living(owner))
            {
                if (!ally.IsAlive || ally.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa.kind == "tr_ce_828_verdict_overload_spark" && OnceTurn(ally, "tr_ce_828_p2"))
                    {
                        var st = Strongest(Living(opp));
                        if (st != null) DamageUnit(opp, owner, st, 4, ally);
                        ally.tempTurnAtk += 3;
                    }
                    else if (pa.kind == "tr_ce_1230_celestial_court_verdict" && OnceTurn(ally, "tr_ce_1230_p1"))
                    {
                        var st = Strongest(Living(opp));
                        if (st != null) ApplyVulnerable(opp, st, 2);
                        opp?.TakeLeaderDamage(3);
                    }
                }
            }
        }

        private static bool CelStripOneBuff(PlayerState owner, PlayerState opp, MonsterInstance target)
        {
            if (target == null || !target.IsAlive) return false;
            bool ok = StripOneBuffBool(target);
            if (ok) CelNotifyStrip(owner, opp);
            return ok;
        }

        private static void CelNotifyAscension(PlayerState owner, PlayerState opp, string kind, MonsterInstance targetU = null, int amt = 0)
        {
            if (owner == null) return;
            foreach (var ally in Living(owner))
            {
                if (!ally.IsAlive || ally.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa.kind == "tr_ce_1221_ascension_beacon_smite" && OnceTurn(ally, "tr_ce_1221_p1"))
                    {
                        var st = Strongest(Living(opp));
                        if (st != null) DamageUnit(opp, owner, st, 3, ally);
                        var tgt = Strongest(LivingCelestials(owner, ally)) ?? ally;
                        tgt.tempTurnAtk += 2;
                    }
                    else if (pa.kind == "tr_ce_638_tidal_purity_grace" && kind == "cleanse" && targetU != null && OnceTurn(ally, "tr_ce_638_p2"))
                    {
                        targetU.tempTurnAtk += 3;
                        var st = Strongest(Living(opp));
                        if (st != null) DamageUnit(opp, owner, st, 3, ally);
                    }
                    else if (pa.kind == "tr_ce_758_ascension_radiance_verdict" && (kind == "cleanse" || (kind == "heal" && amt >= 4)) && OnceTurn(ally, "tr_ce_758_p2"))
                    {
                        var st = Strongest(Living(opp));
                        if (st != null) DamageUnit(opp, owner, st, 5, ally);
                        var other = Strongest(LivingCelestials(owner, ally));
                        if (other != null) other.tempTurnAtk += 3;
                    }
                }
            }
        }

        private static int CelRestoreDef(PlayerState owner, PlayerState opp, MonsterInstance target, int amt)
        {
            if (target == null || !target.IsAlive || amt <= 0) return 0;
            int healed = RestoreDef(owner, target, amt);
            if (healed > 0 && IsCelestial(target)) CelNotifyAscension(owner, opp, "restore", target, healed);
            return healed;
        }

        private static bool CelCleanseOne(PlayerState owner, PlayerState opp, MonsterInstance target)
        {
            if (target == null || !target.IsAlive) return false;
            bool ok = CleanseOne(owner, opp, target);
            if (ok && IsCelestial(target)) CelNotifyAscension(owner, opp, "cleanse", target, 1);
            return ok;
        }

        private static int CelHealLeader(PlayerState owner, PlayerState opp, int amt)
        {
            if (owner == null || amt <= 0) return 0;
            int before = owner.currentHp;
            HealLeader(owner, amt);
            int actual = Mathf.Max(0, owner.currentHp - before);
            if (actual > 0) CelNotifyAscension(owner, opp, "heal", null, actual);
            return actual;
        }

        private static void CelOnEnemyAction(PlayerState enemySide, PlayerState defSide)
        {
            if (enemySide == null || defSide == null) return;
            foreach (var u in Living(defSide))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa.kind == "tr_ce_817_astral_law_interdict" && OnceTurn(u, "tr_ce_817_p1"))
                    {
                        var st = Strongest(Living(enemySide));
                        if (st != null)
                        {
                            CelStripOneBuff(defSide, enemySide, st);
                            if (st.IsAlive) DamageUnit(enemySide, defSide, st, 6, u);
                        }
                        var livingE = SortStrongest(Living(enemySide));
                        var withSk = livingE.FindAll(e => HasActiveSkill(e) && !e.IsBarrier);
                        if (withSk.Count > 0) ApplySkillLock(enemySide, withSk[0], 1);
                        else
                        {
                            var nb = livingE.FindAll(e => !e.IsBarrier);
                            if (nb.Count > 0) ApplyDisarm(enemySide, nb[0], 1);
                        }
                    }
                }
            }
        }

        private static void CeOnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return;
            int mySlot = SlotOf(player, u);
            var enemies = Living(opponent);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_ce_1283_zephyr_steed_vigil" || k == "tr_ce_745_seraph_thorn_aegis" ||
                    k == "tr_ce_924_frost_gate_sentinel" || k == "tr_ce_775_volt_vanguard_aegis" ||
                    k == "tr_ce_919_eclipse_glacier_bulwark" || k == "tr_ce_1445_star_sand_bastion" ||
                    k == "tr_ce_934_glacial_archon_throne")
                    u.tauntGranted = true;
                if (k == "tr_ce_921_glacial_constellation_ward" || k == "tr_ce_758_eternal_sanctum_aura" ||
                    k == "tr_ce_817_astral_law_interdict")
                    u.spellImmuneGranted = true;

                if (k == "tr_ce_530_solar_monolith_verdict")
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        if (CelStripOneBuff(player, opponent, st)) opponent?.TakeLeaderDamage(2);
                        if (st.IsAlive && !st.IsBarrier) ApplyBurn(opponent, st, 3, 2);
                    }
                }
                else if (k == "tr_ce_1021_astral_steed_alignment")
                {
                    if (LivingCelestials(player, u).Count >= 1) { u.canAttack = true; ApplyTempDef(u, 2); }
                }
                else if (k == "tr_ce_644_starlight_tide_draw")
                {
                    if (HpGe70(player) || LivingCelestials(player, u).Count >= 1)
                    {
                        DrawExtraCard(player, opponent);
                        var tgt = Strongest(LivingCelestials(player, u)) ?? u;
                        tgt.tempTurnAtk += 2;
                    }
                }
                else if (k == "tr_ce_717_verdant_gate_ambush")
                {
                    u.stealthGranted = true;
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "tr_ce_606_sanctum_tide_strip")
                {
                    var st = Strongest(enemies);
                    if (st != null && CelStripOneBuff(player, opponent, st))
                    {
                        if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                        if (CurrentTurn - u.trCe606LastDrawTurn >= 2)
                        {
                            u.trCe606LastDrawTurn = CurrentTurn;
                            DrawExtraCard(player, opponent);
                        }
                    }
                }
                else if (k == "tr_ce_638_seraph_constellation_draw")
                {
                    int fullCnt = 0;
                    foreach (var a in Living(player)) if (IsFullDef(a)) fullCnt++;
                    if (fullCnt >= 2)
                    {
                        DrawExtraCard(player, opponent);
                        foreach (var c in LivingCelestials(player, u)) GrantTempDefNext(c, 2);
                    }
                }
                else if (k == "tr_ce_828_star_forged_interdict")
                {
                    var livingE = SortStrongest(enemies);
                    var withSk = livingE.FindAll(e => HasActiveSkill(e) && !e.IsBarrier);
                    if (withSk.Count > 0) ApplySkillLock(opponent, withSk[0], 1);
                    else
                    {
                        var nb = livingE.FindAll(e => !e.IsBarrier);
                        if (nb.Count > 0) ApplyDisarm(opponent, nb[0], 1);
                    }
                    var st = Strongest(enemies);
                    if (st != null) CelStripOneBuff(player, opponent, st);
                }
                else if (k == "tr_ce_1111_eclipse_dragon_ambush")
                {
                    if (enemies.Exists(e => IsWounded(e) || HasPositiveBuff(e))) u.canAttack = true;
                }
                else if (k == "tr_ce_639_archon_astral_command")
                {
                    DrawExtraCard(player, opponent);
                    var other = Strongest(LivingCelestials(player, u));
                    if (other != null) { other.tempTurnAtk += 3; other.trTempPierce = true; }
                }
                else if (k == "tr_ce_988_stellar_monolith_seal")
                {
                    LockLeftmostEmptySlot(opponent, 2);
                    var oppU = OppUnit(opponent, mySlot);
                    if (oppU != null && !oppU.IsBarrier) ApplyRoot(opponent, oppU, 2);
                    else
                    {
                        var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0) ApplyRoot(opponent, nb[0], 2);
                    }
                }
                else if (k == "tr_ce_1260_starlight_duelist_haste")
                {
                    if (HpGe70(player) || LivingCelestials(player, u).Count >= 1) u.canAttack = true;
                }
                else if (k == "tr_ce_561_meteor_empress_haste")
                {
                    if (enemies.Exists(e => e.burnTurns > 0 || IsWounded(e))) u.canAttack = true;
                }
                else if (k == "tr_ce_1067_terran_archon_pierce")
                {
                    LockLeftmostEmptySlot(opponent, 2);
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 5, u);
                }
            }
        }

        private static void CeOnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive) continue;
                if (u.trCeTempTaunt)
                {
                    u.trCeTempTaunt = false;
                    u.tauntGranted = false;
                }
                if (u.trCeTempDefNext > 0)
                {
                    int d = u.trCeTempDefNext;
                    u.trCeTempDefNext = 0;
                    u.baseDef = Mathf.Max(1, u.baseDef - d);
                    u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                }
                if (u.trCeTempAtkNext > 0)
                {
                    u.tempTurnAtk += u.trCeTempAtkNext;
                    u.trCeTempAtkNext = 0;
                }
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    string k = pa.kind;
                    if (k == "tr_ce_921_glacial_constellation_ward" && (IsFullDef(u) || HpGe70(activePlayer)) && OnceTurn(u, "tr_ce_921_p1"))
                    {
                        var enemies = Living(otherPlayer);
                        var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0) ApplyWeaken(otherPlayer, nb[0], 2, 2);
                        var st = Strongest(enemies);
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 3, u);
                    }
                    else if (k == "tr_ce_1034_sanctum_pillar_alignment" && OnceTurn(u, "tr_ce_1034_p1"))
                    {
                        if (IsFullDef(u)) LockLeftmostEmptySlot(otherPlayer, 1);
                        foreach (var adj in AdjUnits(activePlayer, SlotOf(activePlayer, u)))
                            if (IsCelestial(adj)) { adj.tempTurnAtk += 2; GrantTempDefNext(adj, 3); }
                    }
                    else if (k == "tr_ce_1289_zephyr_monolith_aura" && OnceTurn(u, "tr_ce_1289_p1"))
                    {
                        var others = LivingCelestials(activePlayer, u);
                        var fulls = others.FindAll(IsFullDef);
                        if (fulls.Count > 0) foreach (var c in fulls) c.tempTurnAtk += 3;
                        else if (others.Count > 0) Strongest(others).tempTurnAtk += 2;
                    }
                    else if (k == "tr_ce_758_eternal_sanctum_aura" && OnceTurn(u, "tr_ce_758_p1"))
                    {
                        foreach (var c in LivingCelestials(activePlayer, u)) { c.tempTurnAtk += 2; GrantTempDefNext(c, 3); }
                    }
                }
            }
        }

        private static void CeOnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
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
                    if (k == "tr_ce_644_celestial_current_mend" && OnceTurn(u, "tr_ce_644_p2"))
                    {
                        var wounded = LivingCelestials(activePlayer).FindAll(IsWounded);
                        if (wounded.Count > 0 && CelRestoreDef(activePlayer, otherPlayer, Weakest(wounded), 3) > 0)
                            CelHealLeader(activePlayer, otherPlayer, 2);
                    }
                    else if (k == "tr_ce_1221_sanctum_purity_shield" && !HasAnyDebuff(u) && OnceTurn(u, "tr_ce_1221_p2"))
                    {
                        CelHealLeader(activePlayer, otherPlayer, 3);
                    }
                    else if (k == "tr_ce_606_ebb_disruption_aura" && OnceTurn(u, "tr_ce_606_p2"))
                    {
                        var enemies = Living(otherPlayer);
                        int deb = enemies.FindAll(HasAnyDebuff).Count;
                        if ((otherPlayer?.hand != null && otherPlayer.hand.Count >= 4) || deb >= 2)
                        {
                            var st = Strongest(enemies);
                            if (st != null) { DamageUnit(otherPlayer, activePlayer, st, 3, u); if (st.IsAlive) ApplyWeaken(otherPlayer, st, 2, 2); }
                        }
                    }
                    else if (k == "tr_ce_988_sanctum_gravity_tax" && OnceTurn(u, "tr_ce_988_p2"))
                    {
                        int lck = otherPlayer != null ? otherPlayer.GetLockedLaneCount() : 0;
                        int rw = Living(otherPlayer).FindAll(e => e.rootedTurns > 0 || IsWeakened(e)).Count;
                        if (lck >= 2 || rw >= 2)
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) DamageUnit(otherPlayer, activePlayer, st, 4, u);
                            GrantTempDefNext(u, 3);
                        }
                    }
                    else if (k == "tr_ce_552_helios_pyre_detonation" && OnceTurn(u, "tr_ce_552_p2"))
                    {
                        var snap = Living(otherPlayer).FindAll(e => e.burnTurns > 0);
                        foreach (var e in snap) if (e.IsAlive) DamageUnit(otherPlayer, activePlayer, e, 3, u);
                        if (snap.Count > 0) otherPlayer?.TakeLeaderDamage(Mathf.Min(6, snap.Count * 2));
                    }
                    else if (k == "tr_ce_817_sovereign_verdict_arc" && OnceTurn(u, "tr_ce_817_p2"))
                    {
                        var enemies = Living(otherPlayer);
                        if (enemies.FindAll(HasAnyDebuff).Count >= 2 || HpGe70(activePlayer))
                        {
                            var top2 = SortStrongest(enemies);
                            for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(otherPlayer, activePlayer, top2[i], 5, u);
                            otherPlayer?.TakeLeaderDamage(3);
                        }
                    }
                }
            }
        }

        private static void CeOnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || caster == null) return;
            if (IsCelestial(caster))
            {
                foreach (var ally in Living(player))
                {
                    if (!ally.IsAlive || ally.silencedTurns > 0 || ally == caster) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(ally);
                    if (ops?.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa.kind == "tr_ce_775_astral_arc_conduit" && OnceTurn(ally, "tr_ce_775_p2"))
                        {
                            CelRestoreDef(player, opponent, ally, 4);
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, 3, ally);
                        }
                    }
                }
            }
            CelOnEnemyAction(player, opponent);
        }

        private static void CeOnSpellCast(PlayerState player, PlayerState opponent)
        {
            CelOnEnemyAction(player, opponent);
        }

        private static int CeAttackBonusDmg(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return 0;
            int bonus = 0;

            if (IsCelestial(attacker) && (defender.frozenTurns > 0 || defender.disarmTurns > 0 || IsWeakened(defender)))
            {
                foreach (var ally in Living(atkSide))
                {
                    if (ally.silencedTurns > 0) continue;
                    var aOps = V2CardMechanicsEngine.GetMonsterOps(ally);
                    if (aOps?.passives == null) continue;
                    foreach (var pa in aOps.passives)
                        if (pa.kind == "tr_ce_924_frozen_verdict_aura" && OnceTurn(ally, "tr_ce_924_p2")) bonus += 3;
                }
            }

            attacker.trCePreFullDef = IsFullDef(attacker);
            attacker.trCePreBurn = defender.burnTurns > 0;
            attacker.trCePreBleed = defender.bleedTurns > 0;
            attacker.trCePrePoisRoot = defender.poisonDmg > 0 || defender.rootedTurns > 0;
            attacker.trCePreBlindVuln = defender.blindTurns > 0 || defender.vulnerableTurns > 0;
            attacker.trCePreWoundedDeb = IsWounded(defender) || HasAnyDebuff(defender);
            attacker.trCePreStealthOrBuff = attacker.stealthTurns > 0 || attacker.stealthGranted || HasPositiveBuff(defender);

            bool otherCelAttacked = atkSide != null && atkSide.trCeAttackedTurn == CurrentTurn && atkSide.trCeFirstAttacker != null && atkSide.trCeFirstAttacker != attacker;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return bonus;
            int mySlot = SlotOf(atkSide, attacker);

            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_ce_530_radiant_pyre_focus" && (attacker.trCePreFullDef || LivingCelestials(atkSide, attacker).Count >= 1) && OnceTurn(attacker, "tr_ce_530_p2_b"))
                    bonus += 3;
                else if (k == "tr_ce_1021_constellation_impact" && (attacker.trCePreFullDef || defender.IsBarrier || defender.rootedTurns > 0) && OnceTurn(attacker, "tr_ce_1021_p2_b"))
                    bonus += 3;
                else if (k == "tr_ce_572_astral_tide_lancer" && attacker.trCePreFullDef && OnceTurn(attacker, "tr_ce_572_p1_b"))
                    bonus += 3;
                else if (k == "tr_ce_717_verdant_gate_ambush" && attacker.trCePreStealthOrBuff && OnceTurn(attacker, "tr_ce_717_p1_b"))
                {
                    CelStripOneBuff(atkSide, defSide, defender);
                    bonus += 4;
                }
                else if (k == "tr_ce_1345_gale_seraph_verdict" && (OppLaneEmpty(defSide, mySlot) || attacker.trCePreFullDef) && OnceTurn(attacker, "tr_ce_1345_p1_b"))
                    bonus += 3;
                else if (k == "tr_ce_507_eclipse_solar_cleave" && (IsWounded(defender) || attacker.trCePreBurn) && OnceTurn(attacker, "tr_ce_507_p1_b"))
                    bonus += 4;
                else if (k == "tr_ce_609_astral_empress_lance" && (HpGe70(atkSide) || (atkSide?.hand != null && atkSide.hand.Count >= 4)) && OnceTurn(attacker, "tr_ce_609_p1_b"))
                    bonus += 4;
                else if (k == "tr_ce_1111_eclipse_dragon_ambush" && attacker.trCePreWoundedDeb && OnceTurn(attacker, "tr_ce_1111_p1_b"))
                    bonus += 4;
                else if (k == "tr_ce_1399_dune_gate_executioner" && (attacker.trCePreFullDef || attacker.trCePreBleed) && OnceTurn(attacker, "tr_ce_1399_p1_b"))
                    bonus += 4;
                else if (k == "tr_ce_639_sovereign_tide_cleave" && otherCelAttacked && OnceTurn(attacker, "tr_ce_639_p2_b"))
                    bonus += 5;
                else if (k == "tr_ce_1230_radiant_lance_blind" && attacker.trCePreBlindVuln && OnceTurn(attacker, "tr_ce_1230_p2_b"))
                    bonus += 4;
                else if (k == "tr_ce_1260_radiant_execution_edge" && attacker.trCePreFullDef && OnceTurn(attacker, "tr_ce_1260_p2_b"))
                    bonus += 4;
                else if (k == "tr_ce_552_solar_seraph_cleave" && (attacker.trCePreFullDef || attacker.trCePreBurn) && OnceTurn(attacker, "tr_ce_552_p1_b"))
                    bonus += 5;
                else if (k == "tr_ce_757_verdant_warden_pierce" && attacker.trCePrePoisRoot && OnceTurn(attacker, "tr_ce_757_p1_b"))
                    bonus += 5;
                else if (k == "tr_ce_766_empress_vitality_surge" && attacker.trCePreFullDef && OnceTurn(attacker, "tr_ce_766_p1_b"))
                    bonus += 4;
                else if (k == "tr_ce_1067_tectonic_dominion_strike" && OnceTurn(attacker, "tr_ce_1067_p2_b"))
                    bonus += Mathf.Min(6, (defSide != null ? defSide.GetLockedLaneCount() : 0) * 3);
            }
            return bonus;
        }

        private static void CeOnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender, int dmg, int defPreDef)
        {
            if (atkSide != null && IsCelestial(attacker) && atkSide.trCeAttackedTurn != CurrentTurn)
            {
                atkSide.trCeAttackedTurn = CurrentTurn;
                atkSide.trCeFirstAttacker = attacker;
            }
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return;
            int mySlot = SlotOf(atkSide, attacker);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if ((k == "tr_ce_572_astral_tide_lancer" || k == "tr_ce_609_astral_empress_lance" ||
                     k == "tr_ce_1399_dune_gate_executioner" || k == "tr_ce_1230_radiant_lance_blind" ||
                     k == "tr_ce_757_verdant_warden_pierce" || k == "tr_ce_1067_terran_archon_pierce") && !defender.IsAlive)
                {
                    int ov = Mathf.Max(0, dmg - defPreDef);
                    if (ov > 0) defSide?.TakeLeaderDamage(ov);
                }
                if (k == "tr_ce_507_eclipse_solar_cleave" || k == "tr_ce_639_sovereign_tide_cleave" || k == "tr_ce_552_solar_seraph_cleave")
                {
                    int clDmg = Mathf.Max(1, (dmg * 40) / 100);
                    foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                        if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                }

                if (k == "tr_ce_530_radiant_pyre_focus" && defender.IsAlive && (attacker.trCePreFullDef || LivingCelestials(atkSide, attacker).Count >= 1) && OnceTurn(attacker, "tr_ce_530_p2_a"))
                    ApplyBurn(defSide, defender, 3, 2);
                else if (k == "tr_ce_717_verdant_gate_ambush" && defender.IsAlive && attacker.trCePreStealthOrBuff && OnceTurn(attacker, "tr_ce_717_p1_a"))
                    ApplyPoison(defSide, defender, 3);
                else if (k == "tr_ce_1345_gale_seraph_verdict" && defender.IsAlive && (OppLaneEmpty(defSide, mySlot) || attacker.trCePreFullDef) && OnceTurn(attacker, "tr_ce_1345_p1_a"))
                    PushAdjLeftFirst(defSide, atkSide, defender);
                else if (k == "tr_ce_507_eclipse_solar_cleave" && defender.IsAlive && (IsWounded(defender) || attacker.trCePreBurn) && OnceTurn(attacker, "tr_ce_507_p1_a"))
                    ApplyBurn(defSide, defender, 4, 2);
                else if (k == "tr_ce_1111_eclipse_dragon_ambush" && defender.IsAlive && attacker.trCePreWoundedDeb && OnceTurn(attacker, "tr_ce_1111_p1_a"))
                    ApplyAntiHeal(defSide, defender, 2);
                else if (k == "tr_ce_1399_dune_gate_executioner" && defender.IsAlive && (attacker.trCePreFullDef || attacker.trCePreBleed) && OnceTurn(attacker, "tr_ce_1399_p1_a"))
                    ApplyBleed(defSide, defender, 3);
                else if (k == "tr_ce_639_sovereign_tide_cleave" && defender.IsAlive && atkSide != null && atkSide.trCeAttackedTurn == CurrentTurn && atkSide.trCeFirstAttacker != attacker && OnceTurn(attacker, "tr_ce_639_p2_a"))
                    ApplyWeaken(defSide, defender, 3, 2);
                else if (k == "tr_ce_1230_radiant_lance_blind" && defender.IsAlive && OnceTurn(attacker, "tr_ce_1230_p2_a"))
                    ApplyBlind(defSide, defender, 1);
                else if (k == "tr_ce_552_solar_seraph_cleave" && defender.IsAlive && (attacker.trCePreFullDef || attacker.trCePreBurn) && OnceTurn(attacker, "tr_ce_552_p1_a"))
                    ApplyBurn(defSide, defender, 4, 2);
                else if (k == "tr_ce_757_verdant_warden_pierce" && attacker.trCePrePoisRoot && attacker.IsAlive && OnceTurn(attacker, "tr_ce_757_p1_a"))
                    CelRestoreDef(atkSide, defSide, attacker, 4);
                else if (k == "tr_ce_766_empress_vitality_surge" && defender.IsAlive && attacker.trCePreFullDef && OnceTurn(attacker, "tr_ce_766_p1_a"))
                    ApplyPoison(defSide, defender, 4);
            }
        }

        private static int CeGetCombatDmgReduce(MonsterInstance defender)
        {
            if (defender == null || defender.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return 0;
            int dr = 0;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_ce_921_glacial_constellation_ward" || k == "tr_ce_1221_ascension_beacon_smite" ||
                    k == "tr_ce_775_volt_vanguard_aegis" || k == "tr_ce_919_eclipse_glacier_bulwark" ||
                    k == "tr_ce_1445_star_sand_bastion" || k == "tr_ce_758_eternal_sanctum_aura" ||
                    k == "tr_ce_817_astral_law_interdict")
                    dr += 2;
                else if (k == "tr_ce_934_glacial_archon_throne")
                    dr += 3;
            }
            return dr;
        }

        private static void CeOnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null || !defender.IsAlive || actualDealt <= 0 || defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;
            bool preBleed = attacker != null && attacker.bleedTurns > 0;
            bool preWkDis = attacker != null && (IsWeakened(attacker) || attacker.disarmTurns > 0);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_ce_1283_zephyr_steed_vigil" && OnceTurn(defender, "tr_ce_1283_p1"))
                {
                    if (attacker != null && attacker.IsAlive && !attacker.IsBarrier && attacker.rootedTurns <= 0) PushAdjLeftFirst(atkSide, defSide, attacker);
                    var other = Strongest(LivingCelestials(defSide, defender));
                    if (other != null) other.trCeTempAtkNext += 3;
                }
                else if (k == "tr_ce_745_seraph_thorn_aegis" && OnceTurn(defender, "tr_ce_745_p1"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyPoison(atkSide, attacker, 3);
                    if (defender.currentDef * 2 > defender.baseDef)
                    {
                        var other = Strongest(LivingCelestials(defSide, defender));
                        if (other != null) other.trCeTempAtkNext += 3;
                    }
                }
                else if (k == "tr_ce_924_frost_gate_sentinel" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_ce_924_p1"))
                {
                    if (attacker.GetEffectiveAtk(null) >= 10) ApplyDisarm(atkSide, attacker, 1);
                    else ApplyWeaken(atkSide, attacker, 2, 2);
                }
                else if (k == "tr_ce_775_volt_vanguard_aegis" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_ce_775_p1"))
                {
                    DamageUnit(atkSide, defSide, attacker, 4, defender);
                    if (attacker.IsAlive)
                    {
                        if (HasActiveSkill(attacker)) ApplySkillLock(atkSide, attacker, 1);
                        else ApplyDisarm(atkSide, attacker, 1);
                    }
                }
                else if (k == "tr_ce_919_eclipse_glacier_bulwark" && OnceTurn(defender, "tr_ce_919_p1"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyWeaken(atkSide, attacker, 3, 2);
                    if (defender.currentDef * 5 > defender.baseDef * 3)
                    {
                        var st = Strongest(Living(atkSide));
                        if (st != null) DamageUnit(atkSide, defSide, st, 4, defender);
                        var frz = SortStrongest(Living(atkSide).FindAll(e => !e.IsBarrier && e.frozenTurns <= 0));
                        if (frz.Count > 0) ApplyFreeze(atkSide, frz[0], 1);
                    }
                }
                else if (k == "tr_ce_1445_star_sand_bastion" && OnceTurn(defender, "tr_ce_1445_p1"))
                {
                    if (preBleed) CelRestoreDef(defSide, atkSide, defender, 4);
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, 4, defender);
                        if (attacker.IsAlive) ApplyBleed(atkSide, attacker, 3);
                    }
                }
                else if (k == "tr_ce_934_glacial_archon_throne" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_ce_934_p1"))
                {
                    if (preWkDis) ApplyFreeze(atkSide, attacker, 1);
                    ApplyWeaken(atkSide, attacker, 3, 2);
                }
            }
        }

        private static int CeGetEvasionBonus(MonsterInstance u)
        {
            if (u == null || u.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return 0;
            int ev = 0;
            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_ce_1283_zephyr_steed_vigil" || pa.kind == "tr_ce_1345_gale_seraph_verdict") ev += 15;
                else if (pa.kind == "tr_ce_1289_zephyr_monolith_aura") ev += 20;
            }
            return ev;
        }

        private static void CeOnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (evader == null || !evader.IsAlive || evader.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(evader);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_ce_1283_zephyr_steed_vigil" && OnceTurn(evader, "tr_ce_1283_p1"))
                {
                    if (attacker != null && attacker.IsAlive && !attacker.IsBarrier && attacker.rootedTurns <= 0) PushAdjLeftFirst(atkSide, defSide, attacker);
                    var other = Strongest(LivingCelestials(defSide, evader));
                    if (other != null) other.trCeTempAtkNext += 3;
                }
                else if (pa.kind == "tr_ce_1289_astral_gale_reposition" && OnceTurn(evader, "tr_ce_1289_p2"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        if (!attacker.IsBarrier && attacker.rootedTurns <= 0) PushAdjLeftFirst(atkSide, defSide, attacker);
                        DamageUnit(atkSide, defSide, attacker, 4, evader);
                    }
                    var wounded = LivingCelestials(defSide).FindAll(IsWounded);
                    if (wounded.Count > 0) CelRestoreDef(defSide, atkSide, Weakest(wounded), 4);
                }
            }
        }

        private static void CeOnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit)
        {
            if (killerUnit == null || !killerUnit.IsAlive || killerUnit.silencedTurns > 0 || owner == opp) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_ce_1021_constellation_impact") CelRestoreDef(opp, owner, killerUnit, 3);
                else if (k == "tr_ce_572_astral_tide_lancer" && CurrentTurn - killerUnit.trCe572LastDrawTurn >= 2)
                {
                    killerUnit.trCe572LastDrawTurn = CurrentTurn;
                    DrawExtraCard(opp, owner);
                }
                else if (k == "tr_ce_609_astral_empress_lance")
                {
                    CelRestoreDef(opp, owner, killerUnit, 4);
                    var other = Strongest(LivingCelestials(opp, killerUnit));
                    if (other != null) other.tempTurnAtk += 2;
                }
                else if (k == "tr_ce_1111_eclipse_dragon_ambush")
                {
                    killerUnit.stealthGranted = true;
                    killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 2);
                    CelHealLeader(opp, owner, 4);
                }
                else if (k == "tr_ce_1399_dune_gate_executioner" && OnceTurn(killerUnit, "tr_ce_1399_kill") && killerUnit.trCe1399AtkGained < 6)
                {
                    int add = Mathf.Min(2, 6 - killerUnit.trCe1399AtkGained);
                    killerUnit.baseAtk += add;
                    killerUnit.trCe1399AtkGained += add;
                }
                else if (k == "tr_ce_1260_radiant_execution_edge")
                {
                    killerUnit.stealthGranted = true;
                    killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 2);
                    CelRestoreDef(opp, owner, killerUnit, 4);
                }
                else if (k == "tr_ce_561_cinder_crown_execution" && OnceTurn(killerUnit, "tr_ce_561_kill"))
                {
                    killerUnit.stealthGranted = true;
                    killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 2);
                    owner?.TakeLeaderDamage(4);
                }
                else if (k == "tr_ce_766_astral_overgrowth_crown" && OnceTurn(killerUnit, "tr_ce_766_kill"))
                {
                    if (killerUnit.trCe766AtkGained < 6)
                    {
                        int add = Mathf.Min(3, 6 - killerUnit.trCe766AtkGained);
                        killerUnit.baseAtk += add;
                        killerUnit.trCe766AtkGained += add;
                    }
                    CelHealLeader(opp, owner, 4);
                }
                else if (k == "tr_ce_1067_tectonic_dominion_strike")
                {
                    int vSlot = SlotOf(owner, u);
                    if (vSlot >= 0 && owner?.laneLockedTurns != null && vSlot < owner.laneLockedTurns.Length)
                        owner.laneLockedTurns[vSlot] = Mathf.Max(owner.laneLockedTurns[vSlot], 1);
                }
            }
        }

        private static bool CeExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            string k = op != null ? op.kind : "";
            if (string.IsNullOrEmpty(k) || !k.StartsWith("tr_ce_")) return false;
            var enemies = Living(opponent);

            if (k == "tr_ce_1009_eclipse_sanctum_bolster")
            {
                var wounded = LivingCelestials(player).FindAll(IsWounded);
                int restored = 0;
                if (wounded.Count > 0) restored = CelRestoreDef(player, opponent, Weakest(wounded), 4);
                else ApplyTempDef(Strongest(LivingCelestials(player, u)) ?? u, 3);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                if (nb.Count > 0) ApplyRoot(opponent, nb[0], 1);
                if (restored > 0) (Strongest(LivingCelestials(player, u)) ?? u).tempTurnAtk += 3;
            }
            else if (k == "tr_ce_1207_starlight_aegis_pulse")
            {
                u.tauntGranted = true;
                u.trCeTempTaunt = true;
                GrantTempDefNext(u, 4);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                if (nb.Count > 0) ApplyBlind(opponent, nb[0], 1);
                if (HpGe70(player))
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 3, u);
                    var other = Strongest(LivingCelestials(player, u));
                    if (other != null) other.tempTurnAtk += 2;
                }
            }
            else if (k == "tr_ce_1385_eclipse_sand_verdict")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = IsWounded(st) || HasPositiveBuff(st);
                    DamageUnit(opponent, player, st, pre ? 7 : 4, u);
                    if (st.IsAlive) ApplyBleed(opponent, st, 3);
                    else { CelHealLeader(player, opponent, 3); u.tempTurnAtk += 2; }
                }
            }
            else if (k == "tr_ce_644_astral_ebb_banish")
            {
                var cands = enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 2);
                bool bounced = false;
                if (cands.Count > 0)
                {
                    cands.Sort((a, b) =>
                    {
                        int cmp = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1);
                        if (cmp != 0) return cmp;
                        cmp = (a.GetEffectiveAtk(null) + a.currentDef).CompareTo(b.GetEffectiveAtk(null) + b.currentDef);
                        return cmp != 0 ? cmp : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0);
                    });
                    bounced = BounceEnemy(player, opponent, cands[0]);
                }
                if (!bounced)
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 5, u);
                    CelRestoreDef(player, opponent, u, 3);
                }
            }
            else if (k == "tr_ce_745_blossom_ascension_mend")
            {
                int restored = CelRestoreDef(player, opponent, u, 6);
                bool cleansed = CelCleanseOne(player, opponent, u);
                if (restored > 0 || cleansed)
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 4, u); if (st.IsAlive) ApplyRoot(opponent, st, 1); }
                }
            }
            else if (k == "tr_ce_792_astral_bolt_snipe")
            {
                bool preFull = IsFullDef(u);
                var wk = Weakest(enemies);
                if (wk != null) { DamageUnit(opponent, player, wk, preFull ? 8 : 5, u); if (wk.IsAlive) ApplyDisarm(opponent, wk, 1); }
            }
            else if (k == "tr_ce_792_gate_verdict_surge")
            {
                var tgt = PickEnemy(opponent, explicitTargetSlot);
                if (tgt != null)
                {
                    bool stripped = CelStripOneBuff(player, opponent, tgt);
                    DamageUnit(opponent, player, tgt, stripped ? 10 : 7, u);
                    if (!tgt.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); }
                }
            }
            else if (k == "tr_ce_924_glacier_seal_decree")
            {
                var frz = SortStrongest(enemies.FindAll(e => !e.IsBarrier && e.frozenTurns <= 0));
                if (frz.Count > 0) ApplyFreeze(opponent, frz[0], 1);
                else { var st = Strongest(enemies); if (st != null) DamageUnit(opponent, player, st, 5, u); }
                GrantTempDefNext(u, 4);
            }
            else if (k == "tr_ce_1221_radiant_purge_beam")
            {
                var debs = LivingCelestials(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CelCleanseOne(player, opponent, Strongest(debs));
                else
                {
                    var wounded = LivingCelestials(player).FindAll(IsWounded);
                    if (wounded.Count > 0) CelRestoreDef(player, opponent, Weakest(wounded), 4);
                }
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, 5, u);
                var nb = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (nb.Count > 0) ApplyBlind(opponent, nb[0], 1);
            }
            else if (k == "tr_ce_1345_tempest_verdict_sweep")
            {
                var st = Strongest(enemies);
                bool stripped = st != null && CelStripOneBuff(player, opponent, st);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], 4, u);
                if (stripped) { u.monTempEv = Mathf.Max(u.monTempEv, 20); opponent?.TakeLeaderDamage(3); }
            }
            else if (k == "tr_ce_507_corona_verdict_burst")
            {
                var top2 = SortStrongest(enemies);
                int n = Mathf.Min(2, top2.Count);
                bool killedAny = false;
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < n; i++)
                {
                    DamageUnit(opponent, player, top2[i], 5, u);
                    if (!top2[i].IsAlive) killedAny = true;
                    else if (!top2[i].IsBarrier) surv.Add(top2[i]);
                }
                if (killedAny) { u.tempTurnAtk += 3; opponent?.TakeLeaderDamage(4); }
                else if (surv.Count > 0) ApplyBurn(opponent, Strongest(surv), 3, 2);
            }
            else if (k == "tr_ce_606_constellation_undertow")
            {
                var cands = enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 3);
                bool bounced = false;
                if (cands.Count > 0)
                {
                    cands.Sort((a, b) =>
                    {
                        int cmp = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1);
                        if (cmp != 0) return cmp;
                        cmp = (a.GetEffectiveAtk(null) + a.currentDef).CompareTo(b.GetEffectiveAtk(null) + b.currentDef);
                        return cmp != 0 ? cmp : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0);
                    });
                    bounced = BounceEnemy(player, opponent, cands[0]);
                }
                if (!bounced)
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 6, u); if (st.IsAlive) ApplyWeaken(opponent, st, 2, 2); }
                }
            }
            else if (k == "tr_ce_638_celestial_spring_decree")
            {
                var debs = LivingCelestials(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CelCleanseOne(player, opponent, Strongest(debs));
                var wounded = LivingCelestials(player).FindAll(IsWounded);
                if (wounded.Count > 0) CelRestoreDef(player, opponent, Weakest(wounded), 5);
                CelHealLeader(player, opponent, 4);
            }
            else if (k == "tr_ce_828_astral_circuit_jolt")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.disarmTurns > 0 || st.skillLockedTurns > 0 || st.blindTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 9 : 6, u);
                    if (st.IsAlive) ApplyDisarm(opponent, st, 1);
                }
            }
            else if (k == "tr_ce_886_empress_glacial_corona")
            {
                var top2 = SortStrongest(enemies);
                int n = Mathf.Min(2, top2.Count);
                int preImp = 0;
                for (int i = 0; i < n; i++) if (top2[i].frozenTurns > 0 || IsWeakened(top2[i]) || top2[i].disarmTurns > 0) preImp++;
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < n; i++)
                {
                    DamageUnit(opponent, player, top2[i], 7, u);
                    if (top2[i].IsAlive && !top2[i].IsBarrier && top2[i].frozenTurns <= 0) surv.Add(top2[i]);
                }
                if (preImp > 0) opponent?.TakeLeaderDamage(Mathf.Min(6, preImp * 3));
                if (surv.Count > 0) ApplyFreeze(opponent, Strongest(surv), 1);
                u.tempTurnAtk += 3;
            }
            else if (k == "tr_ce_988_constellation_quake_bind")
            {
                var st = Strongest(enemies);
                if (st != null) CelStripOneBuff(player, opponent, st);
                var top2 = SortStrongest(Living(opponent));
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    DamageUnit(opponent, player, top2[i], 6, u);
                    if (top2[i].IsAlive) surv.Add(top2[i]);
                }
                if (surv.Count > 0 && HasLockedSlot(opponent)) ApplyVulnerable(opponent, Strongest(surv), 2);
            }
            else if (k == "tr_ce_1146_eclipse_siphon_decree")
            {
                var wounded = enemies.FindAll(IsWounded);
                var tgt = wounded.Count > 0 ? Weakest(wounded) : Strongest(enemies);
                if (tgt != null)
                {
                    bool pre = IsWounded(tgt) || HasAnyDebuff(tgt);
                    DamageUnit(opponent, player, tgt, pre ? 12 : 8, u);
                    if (!tgt.IsAlive) { CelHealLeader(player, opponent, 5); u.tempTurnAtk += 3; }
                }
            }
            else if (k == "tr_ce_1146_umbral_verdict_collapse")
            {
                int preWa = enemies.FindAll(e => IsWounded(e) || e.antiHealTurns > 0).Count;
                int preAh = enemies.FindAll(e => e.antiHealTurns > 0).Count;
                foreach (var e in enemies) if (!e.IsBarrier) ApplyAntiHeal(opponent, e, 2);
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, preWa >= 2 ? 10 : 6, u);
                if (preAh > 0) CelHealLeader(player, opponent, Mathf.Min(6, preAh * 3));
            }
            else if (k == "tr_ce_1230_judgment_halo_purge")
            {
                var top2 = SortStrongest(enemies);
                int n = Mathf.Min(2, top2.Count);
                for (int i = 0; i < n; i++) CelStripOneBuff(player, opponent, top2[i]);
                for (int i = 0; i < n; i++) if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], 5, u);
                var debs = LivingCelestials(player).FindAll(HasAnyDebuff);
                if (debs.Count > 0) CelCleanseOne(player, opponent, Strongest(debs));
            }
            else if (k == "tr_ce_1260_celestial_blink_strike")
            {
                bool pre = u.stealthTurns > 0 || u.stealthGranted || IsFullDef(u);
                var wk = Weakest(enemies);
                if (wk != null)
                {
                    DamageUnit(opponent, player, wk, pre ? 14 : 10, u);
                    if (!wk.IsAlive) opponent?.TakeLeaderDamage(4);
                }
            }
            else if (k == "tr_ce_1289_constellation_wind_lift")
            {
                var mov = SortStrongest(enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0));
                var tgt = mov.Count > 0 ? mov[0] : Strongest(enemies);
                if (tgt != null)
                {
                    if (!tgt.IsBarrier && tgt.rootedTurns <= 0) PushAdjLeftFirst(opponent, player, tgt);
                    DamageUnit(opponent, player, tgt, 5, u);
                }
                var other = Strongest(LivingCelestials(player, u));
                if (other != null) { other.monTempEv = Mathf.Max(other.monTempEv, 20); other.tempTurnAtk += 3; }
            }
            else if (k == "tr_ce_1445_celestial_dune_verdict")
            {
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                if (snap.Count > 0)
                {
                    for (int i = 0; i < Mathf.Min(3, snap.Count); i++)
                        if (snap[i].IsAlive) DamageUnit(opponent, player, snap[i], 5, u);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 6, u); if (st.IsAlive) ApplyBleed(opponent, st, 3); }
                }
                GrantTempDefNext(u, 5);
            }
            else if (k == "tr_ce_561_starfire_assassinate")
            {
                var wk = Weakest(enemies);
                if (wk != null) DamageUnit(opponent, player, wk, (IsWounded(wk) || wk.burnTurns > 0) ? 14 : 10, u);
            }
            else if (k == "tr_ce_561_solar_veil_blaze")
            {
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyBurn(opponent, nb[i], 4, 2);
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 5, u);
                CelRestoreDef(player, opponent, u, 4);
            }
            else if (k == "tr_ce_757_astral_briar_lock")
            {
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) { ApplyRoot(opponent, nb[i], 2); ApplyPoison(opponent, nb[i], 4); }
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 5, u);
            }
            else if (k == "tr_ce_757_canopy_star_bloom")
            {
                var snap = SortStrongest(enemies.FindAll(e => e.poisonDmg > 0 || e.rootedTurns > 0));
                if (snap.Count > 0)
                {
                    foreach (var e in snap) if (e.IsAlive) DamageUnit(opponent, player, e, 8, u);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) { DamageUnit(opponent, player, st, 9, u); if (st.IsAlive) ApplyPoison(opponent, st, 4); }
                }
            }
            else if (k == "tr_ce_766_emerald_purge_lance")
            {
                if (HasAnyDebuff(u)) CelCleanseOne(player, opponent, u);
                else
                {
                    var debs = LivingCelestials(player).FindAll(HasAnyDebuff);
                    if (debs.Count > 0) CelCleanseOne(player, opponent, Strongest(debs));
                }
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, 9, u);
            }
            else if (k == "tr_ce_766_starlight_pollen_wave")
            {
                foreach (var e in Living(opponent)) DamageUnit(opponent, player, e, 6, u);
                foreach (var c in LivingCelestials(player).FindAll(IsWounded)) CelRestoreDef(player, opponent, c, 4);
            }
            else if (k == "tr_ce_934_absolute_zero_decree")
            {
                GrantTempDefNext(u, 6);
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], 6, u);
                var frz = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier && e.frozenTurns <= 0));
                if (frz.Count > 0) ApplyFreeze(opponent, frz[0], 1);
            }
            else if (k == "tr_ce_758_sanctum_mass_cleanse")
            {
                foreach (var c in LivingCelestials(player).FindAll(HasAnyDebuff)) CelCleanseOne(player, opponent, c);
                CelHealLeader(player, opponent, 6);
            }
            else if (k == "tr_ce_758_constellation_renewal_pulse")
            {
                var wounded = LivingCelestials(player).FindAll(IsWounded);
                if (wounded.Count > 0) CelRestoreDef(player, opponent, Weakest(wounded), 8);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyRoot(opponent, nb[i], 2);
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 6, u);
            }
            else if (k == "tr_ce_1067_monolith_breaker_slam")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt") || st.rootedTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 15 : 11, u);
                }
            }
            else if (k == "tr_ce_1067_astral_cataclysm_seal")
            {
                foreach (var e in Living(opponent)) DamageUnit(opponent, player, e, 7, u);
                LockLeftmostEmptySlot(opponent, 1);
            }
            else if (k == "tr_ce_1459_hourglass_verdict_storm")
            {
                u.tauntGranted = true;
                u.trCeTempTaunt = true;
                GrantTempDefNext(u, 8);
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                if (snap.Count > 0)
                {
                    foreach (var e in snap) if (e.IsAlive) DamageUnit(opponent, player, e, 7, u);
                }
                else
                {
                    var st = Strongest(enemies);
                    if (st != null) DamageUnit(opponent, player, st, 8, u);
                    var nb = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                    for (int i = 0; i < Mathf.Min(2, nb.Count); i++) { ApplyBleed(opponent, nb[i], 3); ApplyBlind(opponent, nb[i], 1); }
                }
                CelRestoreDef(player, opponent, u, 6);
            }
            else if (k == "tr_ce_551_solar_archon_coronation")
            {
                int fullOthers = LivingCelestials(player, u).FindAll(IsFullDef).Count;
                foreach (var c in LivingCelestials(player)) { c.tempTurnAtk += 4; c.trTempPierce = true; }
                CelHealLeader(player, opponent, 6);
                foreach (var e in Living(opponent))
                {
                    DamageUnit(opponent, player, e, 8, u);
                    if (e.IsAlive && !e.IsBarrier) ApplyBurn(opponent, e, 4, 2);
                }
                if (fullOthers > 0) opponent?.TakeLeaderDamage(Mathf.Min(6, fullOthers * 2));
            }
            else return false;
            return true;
        }
    }
}
