using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public static partial class TribeMechanicsEngine
    {
        private static bool IsGiant(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null &&
                   string.Equals(u.data.tribe, "Giants", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingGiants(PlayerState p, MonsterInstance exclude = null)
        {
            var res = new List<MonsterInstance>();
            foreach (var u in Living(p))
                if (IsGiant(u) && u != exclude) res.Add(u);
            return res;
        }

        private static MonsterInstance HighestDefGiant(PlayerState p, MonsterInstance exclude = null)
        {
            MonsterInstance best = null;
            foreach (var g in LivingGiants(p, exclude))
            {
                if (best == null || g.currentDef > best.currentDef || (g.currentDef == best.currentDef && g.GetEffectiveAtk(null) > best.GetEffectiveAtk(null)))
                    best = g;
            }
            return best;
        }

        private static bool HasAnyDr(PlayerState owner, MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            return GetCombatDmgReduce(owner, u) > 0 || MonsterMechanicsEngine.GetCombatDmgReduce(owner, u, null) > 0;
        }

        private static void GrantGiTempDefNext(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.trGiTempDefNext += amt;
        }

        private static void GiOnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return;
            int mySlot = SlotOf(player, u);
            var enemies = Living(opponent);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_gi_1448_sand_colossus_wall" || k == "tr_gi_835_thunder_treant_bulwark" ||
                    k == "tr_gi_1095_siege_fortress_hull" || k == "tr_gi_550_molten_bastion_hull" ||
                    k == "tr_gi_1241_dawn_titan_monolith" || k == "tr_gi_854_storm_fortress_bulwark" ||
                    k == "tr_gi_751_world_root_titan")
                    u.tauntGranted = true;
                if (k == "tr_gi_827_rune_golem_capacitor" || k == "tr_gi_698_rune_moss_carapace" ||
                    k == "tr_gi_898_crystal_golem_chill" || k == "tr_gi_1166_primordial_dread_weight" ||
                    k == "tr_gi_751_world_root_titan")
                    u.spellImmuneGranted = true;

                if (k == "tr_gi_1174_dawn_troll_glare")
                {
                    var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                    if (nb.Count > 0) ApplyBlind(opponent, nb[0], 1);
                    var oppU = OppUnit(opponent, mySlot);
                    if (oppU != null && !oppU.IsBarrier) ApplyWeaken(opponent, oppU, 2, 2);
                    else if (nb.Count > 0) ApplyWeaken(opponent, nb[0], 2, 2);
                }
                else if (k == "tr_gi_1198_cyclops_gaze_pierce")
                {
                    var oppU = OppUnit(opponent, mySlot);
                    if (oppU != null && !oppU.IsBarrier) ApplyVulnerable(opponent, oppU, 1);
                    else
                    {
                        var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0) ApplyVulnerable(opponent, nb[0], 1);
                    }
                }
                else if (k == "tr_gi_1317_gale_cyclops_shove")
                {
                    var oppU = OppUnit(opponent, mySlot);
                    var tgt = (oppU != null && !oppU.IsBarrier && oppU.rootedTurns <= 0) ? oppU : null;
                    if (tgt == null)
                    {
                        var mov = SortStrongest(enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0));
                        if (mov.Count > 0) tgt = mov[0];
                    }
                    if (tgt != null) { PushAdjLeftFirst(opponent, player, tgt); DamageUnit(opponent, player, tgt, 2, u); }
                }
                else if (k == "tr_gi_577_tide_treant_undermine")
                {
                    var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                    if (nb.Count > 0) ApplyWeaken(opponent, nb[0], 2, 2);
                    LockLeftmostEmptySlot(opponent, 1);
                }
                else if (k == "tr_gi_725_canopy_treant_ambush")
                {
                    u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "tr_gi_944_frost_cyclops_sight")
                {
                    if (enemies.Exists(e => e.frozenTurns > 0 || IsWeakened(e) || e.vulnerableTurns > 0)) u.canAttack = true;
                }
                else if (k == "tr_gi_511_ember_cyclops_ambush")
                {
                    if (enemies.Exists(e => e.burnTurns > 0 || IsWounded(e))) u.canAttack = true;
                }
                else if (k == "tr_gi_714_six_arm_stalker_ambush")
                {
                    u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "tr_gi_954_frost_monolith_lockdown")
                {
                    LockLeftmostEmptySlot(opponent, 2);
                    var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                    for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyWeaken(opponent, nb[i], 3, 2);
                }
                else if (k == "tr_gi_1275_sky_ram_ambush")
                {
                    if (OppLaneEmpty(opponent, mySlot) || enemies.Exists(e => e.IsBarrier || e.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(e, "taunt"))) u.canAttack = true;
                }
                else if (k == "tr_gi_1070_tectonic_sovereign_aura")
                {
                    LockLeftmostEmptySlot(opponent, 2);
                    foreach (var g in LivingGiants(player, u)) { g.tempTurnAtk += 4; g.trTempPierce = true; }
                }
            }
        }

        private static void GiOnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive) continue;
                if (u.trGiTempTaunt) { u.trGiTempTaunt = false; u.tauntGranted = false; }
                if (u.trGiTempDefNext > 0)
                {
                    int d = u.trGiTempDefNext; u.trGiTempDefNext = 0;
                    u.baseDef = Mathf.Max(1, u.baseDef - d);
                    u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                }
                if (u.trGiTempAtkNext > 0) { u.tempTurnAtk += u.trGiTempAtkNext; u.trGiTempAtkNext = 0; }
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    string k = pa.kind;
                    if (k == "tr_gi_1317_titan_path_beacon" && OnceTurn(u, "tr_gi_1317_p2"))
                    {
                        var big = HighestDefGiant(activePlayer, u);
                        if (big != null)
                        {
                            big.tempTurnAtk += 2;
                            GrantGiTempDefNext(big, 2);
                            if ((big.data != null ? big.data.tier_num : 1) >= 4) big.monTempEv = Mathf.Max(big.monTempEv, 15);
                        }
                    }
                    else if (k == "tr_gi_592_marsh_troll_tide_draw")
                    {
                        var others = LivingGiants(activePlayer, u);
                        if (others.Exists(g => g.currentDef >= 20 || (g.data != null && g.data.tier_num >= 4)) && OnceTurn(u, "tr_gi_592_p1"))
                        {
                            var wounded = LivingGiants(activePlayer).FindAll(IsWounded);
                            if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 4);
                            HealLeader(activePlayer, 3);
                            if (Living(activePlayer).Count <= 3 && CurrentTurn - u.trGi592LastDrawTurn >= 2)
                            {
                                u.trGi592LastDrawTurn = CurrentTurn;
                                DrawExtraCard(activePlayer, otherPlayer);
                            }
                        }
                    }
                    else if (k == "tr_gi_991_crag_ogre_tremor" && HasLockedSlot(otherPlayer) && OnceTurn(u, "tr_gi_991_p1"))
                    {
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 3, u);
                        if (u.trGi991DefGained < 4) { int add = Mathf.Min(2, 4 - u.trGi991DefGained); u.baseDef += add; u.currentDef += add; u.trGi991DefGained += add; }
                    }
                    else if (k == "tr_gi_898_crystal_golem_chill" && OnceTurn(u, "tr_gi_898_p1"))
                    {
                        var enemies = Living(otherPlayer);
                        var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0 && u.currentDef > nb[0].currentDef)
                        {
                            if (nb[0].frozenTurns <= 0) ApplyFreeze(otherPlayer, nb[0], 1);
                            else ApplyWeaken(otherPlayer, nb[0], 3, 2);
                            var st = Strongest(enemies);
                            if (st != null) DamageUnit(otherPlayer, activePlayer, st, 3, u);
                        }
                    }
                    else if (k == "tr_gi_1166_primordial_dread_weight" && OnceTurn(u, "tr_gi_1166_p1"))
                    {
                        var enemies = Living(otherPlayer);
                        var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0)
                        {
                            ApplyWeaken(otherPlayer, nb[0], 3, 2);
                            ApplyAntiHeal(otherPlayer, nb[0], 2);
                            if (enemies.Count > 0 && enemies.TrueForAll(e => u.currentDef > e.currentDef))
                                ApplyVulnerable(otherPlayer, nb[0], 2);
                        }
                    }
                    else if (k == "tr_gi_1031_mountain_plate_command" && Living(activePlayer).Count <= 3 && OnceTurn(u, "tr_gi_1031_p1"))
                    {
                        foreach (var g in LivingGiants(activePlayer)) { g.tempTurnAtk += 3; GrantGiTempDefNext(g, 4); }
                    }
                }
            }
        }

        private static void GiOnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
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
                    if (k == "tr_gi_1174_dawn_troll_glare" && OnceTurn(u, "tr_gi_1174_eot"))
                    {
                        var st = Strongest(Living(otherPlayer));
                        if (st != null && u.currentDef > st.currentDef) DamageUnit(otherPlayer, activePlayer, st, 2, u);
                    }
                    else if (k == "tr_gi_698_golem_vital_pulse" && Living(activePlayer).Count <= 3 && OnceTurn(u, "tr_gi_698_eot"))
                    {
                        var wounded = LivingGiants(activePlayer).FindAll(IsWounded);
                        if (wounded.Count > 0) RestoreDef(activePlayer, Weakest(wounded), 4);
                        var nb = SortStrongest(Living(otherPlayer).FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0) ApplyPoison(otherPlayer, nb[0], 3);
                    }
                    else if (k == "tr_gi_1095_battering_ram_toll" && u.currentDef * 2 > u.baseDef && OnceTurn(u, "tr_gi_1095_eot"))
                    {
                        otherPlayer?.TakeLeaderDamage(3);
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 3, u);
                    }
                    else if (k == "tr_gi_550_furnace_weight_surge" && Living(activePlayer).Count <= 3 && OnceTurn(u, "tr_gi_550_eot"))
                    {
                        RestoreDef(activePlayer, u, 4);
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 3, u);
                    }
                    else if (k == "tr_gi_1241_dawn_titan_monolith" && u.currentDef * 2 > u.baseDef && OnceTurn(u, "tr_gi_1241_eot"))
                    {
                        RestoreDef(activePlayer, u, 5);
                        var nb = SortStrongest(Living(otherPlayer).FindAll(e => !e.IsBarrier));
                        if (nb.Count > 0) ApplyBlind(otherPlayer, nb[0], 1);
                        var others = LivingGiants(activePlayer, u);
                        if (others.Count > 0) foreach (var g in others) g.trGiTempAtkNext += 3;
                        else u.trGiTempAtkNext += 3;
                    }
                    else if (k == "tr_gi_1070_colossal_weight_law" && otherPlayer != null && otherPlayer.GetLockedLaneCount() >= 1 && OnceTurn(u, "tr_gi_1070_eot"))
                    {
                        int lck = otherPlayer.GetLockedLaneCount();
                        var big = HighestDefGiant(activePlayer);
                        if (big != null && big.trGi1070AtkGained < 6)
                        {
                            int add = Mathf.Min(Mathf.Min(4, lck * 2), 6 - big.trGi1070AtkGained);
                            big.baseAtk += add;
                            big.trGi1070AtkGained += add;
                        }
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 4, u);
                    }
                }
            }
        }

        private static int GiAttackBonusDmg(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return 0;
            int bonus = 0;

            if (IsGiant(attacker) && (IsWeakened(defender) || defender.vulnerableTurns > 0 || defender.antiHealTurns > 0))
            {
                foreach (var ally in Living(atkSide))
                {
                    if (ally == attacker || ally.silencedTurns > 0) continue;
                    var aOps = V2CardMechanicsEngine.GetMonsterOps(ally);
                    if (aOps?.passives == null) continue;
                    foreach (var pa in aOps.passives)
                        if (pa.kind == "tr_gi_1115_iron_dread_aura" && OnceTurn(ally, "tr_gi_1115_p1")) { bonus += 3; HealLeader(atkSide, 2); }
                }
            }

            bool defTaunt = defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt");
            attacker.trGiPre727 = defender.IsBarrier || defTaunt || attacker.currentDef > defender.currentDef;
            attacker.trGiPre1135 = defender.IsBarrier || defTaunt || HasAnyDr(defSide, defender);
            attacker.trGiPre725 = defender.rootedTurns > 0 || defender.currentDef > attacker.currentDef;
            attacker.trGiPre513 = Living(defSide).Count >= 3;
            attacker.trGiPre1185 = attacker.currentDef > defender.currentDef || defender.blindTurns > 0 || defender.vulnerableTurns > 0;
            attacker.trGiPre714 = attacker.stealthTurns > 0 || attacker.stealthGranted || defender.poisonDmg > 0 || defender.rootedTurns > 0;
            attacker.trGiPre1363 = Living(atkSide).Count <= 3 || attacker.currentDef > defender.currentDef;
            attacker.trGiPre1166 = IsWeakened(defender) || defender.antiHealTurns > 0 || defender.vulnerableTurns > 0;
            attacker.trGiPre1460 = IsWounded(defender) || defender.bleedTurns > 0;

            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return bonus;
            int mySlot = SlotOf(atkSide, attacker);
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_gi_727_briar_ogre_trample" && attacker.trGiPre727 && OnceTurn(attacker, "tr_gi_727_p1_b")) bonus += 3;
                else if (k == "tr_gi_1135_dread_ogre_breaker" && attacker.trGiPre1135 && OnceTurn(attacker, "tr_gi_1135_p1_b")) bonus += 4;
                else if (k == "tr_gi_1198_colossus_focus_strike" && (defender.vulnerableTurns > 0 || defender.blindTurns > 0) && OnceTurn(attacker, "tr_gi_1198_p2_b")) bonus += 3;
                else if (k == "tr_gi_725_canopy_treant_ambush" && attacker.trGiPre725 && OnceTurn(attacker, "tr_gi_725_p1_b")) bonus += 4;
                else if (k == "tr_gi_747_cyclops_canopy_trample" && (attacker.currentDef > defender.currentDef || defender.IsBarrier) && OnceTurn(attacker, "tr_gi_747_p1_b")) bonus += 3;
                else if (k == "tr_gi_944_shatter_eye_finisher" && (defender.frozenTurns > 0 || IsWeakened(defender) || defender.vulnerableTurns > 0) && OnceTurn(attacker, "tr_gi_944_p2_b")) bonus += 4;
                else if (k == "tr_gi_511_ember_cyclops_ambush" && (defender.burnTurns > 0 || IsWounded(defender)) && OnceTurn(attacker, "tr_gi_511_p1_b")) bonus += 4;
                else if (k == "tr_gi_513_four_arm_magma_cleave" && attacker.trGiPre513 && OnceTurn(attacker, "tr_gi_513_p1_b")) bonus += 4;
                else if (k == "tr_gi_646_tidal_cyclops_breaker" && ((atkSide?.hand != null && atkSide.hand.Count >= 4) || (defSide?.hand != null && defSide.hand.Count <= 2)) && OnceTurn(attacker, "tr_gi_646_p1_b")) bonus += 4;
                else if (k == "tr_gi_1185_radiant_arms_cleave" && attacker.trGiPre1185 && OnceTurn(attacker, "tr_gi_1185_p1_b")) bonus += 4;
                else if (k == "tr_gi_714_six_arm_stalker_ambush" && attacker.trGiPre714 && OnceTurn(attacker, "tr_gi_714_p1_b")) bonus += 5;
                else if (k == "tr_gi_935_frost_armor_shatter" && (defender.frozenTurns > 0 || IsWeakened(defender) || defender.disarmTurns > 0) && OnceTurn(attacker, "tr_gi_935_p1_b")) bonus += 5;
                else if (k == "tr_gi_1275_gale_siege_breach" && (OppLaneEmpty(defSide, mySlot) || defender.IsBarrier || defTaunt) && OnceTurn(attacker, "tr_gi_1275_p2_b")) bonus += 5;
                else if (k == "tr_gi_1363_tempest_plate_colossus" && attacker.trGiPre1363 && OnceTurn(attacker, "tr_gi_1363_p1_b")) bonus += 5;
                else if (k == "tr_gi_1057_fortress_breaker_cleave" && (defender.IsBarrier || defTaunt || HasAnyDr(defSide, defender) || attacker.currentDef > defender.currentDef) && OnceTurn(attacker, "tr_gi_1057_p1_b")) bonus += 5;
                else if (k == "tr_gi_1166_titan_dominion_crush" && attacker.trGiPre1166 && OnceTurn(attacker, "tr_gi_1166_p2_b")) bonus += 5;
                else if (k == "tr_gi_1460_six_arm_dune_reaper" && attacker.trGiPre1460 && OnceTurn(attacker, "tr_gi_1460_p1_b")) bonus += 5;
            }
            return bonus;
        }

        private static void GiOnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender, int dmg, int defPreDef)
        {
            if (attacker == null || defender == null || attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if ((k == "tr_gi_1198_cyclops_gaze_pierce" || k == "tr_gi_747_cyclops_canopy_trample" ||
                     k == "tr_gi_646_tidal_cyclops_breaker" || k == "tr_gi_935_frost_armor_shatter" ||
                     k == "tr_gi_1057_fortress_breaker_cleave") && !defender.IsAlive)
                {
                    int ov = Mathf.Max(0, dmg - defPreDef);
                    if (ov > 0) defSide?.TakeLeaderDamage(ov);
                }
                if (k == "tr_gi_513_four_arm_magma_cleave" || k == "tr_gi_1185_radiant_arms_cleave" ||
                    k == "tr_gi_1363_tempest_plate_colossus" || k == "tr_gi_1057_fortress_breaker_cleave" ||
                    k == "tr_gi_1460_six_arm_dune_reaper")
                {
                    int clDmg = Mathf.Max(1, (dmg * 40) / 100);
                    foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                        if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                }

                if (k == "tr_gi_727_briar_ogre_trample" && defender.IsAlive && attacker.trGiPre727 && OnceTurn(attacker, "tr_gi_727_p1_a")) ApplyPoison(defSide, defender, 3);
                else if (k == "tr_gi_1135_dread_ogre_breaker" && defender.IsAlive && attacker.trGiPre1135 && OnceTurn(attacker, "tr_gi_1135_p1_a")) ApplyAntiHeal(defSide, defender, 2);
                else if (k == "tr_gi_725_canopy_treant_ambush" && defender.IsAlive && attacker.trGiPre725 && OnceTurn(attacker, "tr_gi_725_p1_a")) ApplyRoot(defSide, defender, 1);
                else if (k == "tr_gi_513_four_arm_magma_cleave" && defender.IsAlive && attacker.trGiPre513 && OnceTurn(attacker, "tr_gi_513_p1_a")) ApplyBurn(defSide, defender, 4, 2);
                else if (k == "tr_gi_1185_radiant_arms_cleave" && defender.IsAlive && attacker.trGiPre1185 && OnceTurn(attacker, "tr_gi_1185_p1_a")) ApplyBlind(defSide, defender, 1);
                else if (k == "tr_gi_714_six_arm_stalker_ambush" && defender.IsAlive && attacker.trGiPre714 && OnceTurn(attacker, "tr_gi_714_p1_a")) ApplyPoison(defSide, defender, 4);
                else if (k == "tr_gi_1363_tempest_plate_colossus" && defender.IsAlive && attacker.trGiPre1363 && OnceTurn(attacker, "tr_gi_1363_p1_a")) PushAdjLeftFirst(defSide, atkSide, defender);
                else if (k == "tr_gi_1166_titan_dominion_crush" && attacker.trGiPre1166 && OnceTurn(attacker, "tr_gi_1166_p2_h")) HealLeader(atkSide, 4);
                else if (k == "tr_gi_1460_six_arm_dune_reaper" && defender.IsAlive && attacker.trGiPre1460 && OnceTurn(attacker, "tr_gi_1460_p1_a")) ApplyBleed(defSide, defender, 3);
            }
        }

        private static int GiGetCombatDmgReduce(MonsterInstance defender)
        {
            if (defender == null || defender.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return 0;
            int dr = 0;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_gi_827_rune_golem_capacitor" || k == "tr_gi_1115_iron_dread_aura" ||
                    k == "tr_gi_1448_sand_colossus_wall" || k == "tr_gi_835_thunder_treant_bulwark" ||
                    k == "tr_gi_898_crystal_golem_chill" || k == "tr_gi_1095_siege_fortress_hull" ||
                    k == "tr_gi_1282_gale_golem_bulwark" || k == "tr_gi_935_glacial_plate_retort" ||
                    k == "tr_gi_1166_primordial_dread_weight" || k == "tr_gi_1031_mountain_plate_command" ||
                    k == "tr_gi_1070_tectonic_sovereign_aura") dr += 2;
                else if (k == "tr_gi_550_molten_bastion_hull" || k == "tr_gi_1241_dawn_titan_monolith" ||
                         k == "tr_gi_854_storm_fortress_bulwark" || k == "tr_gi_751_world_root_titan") dr += 3;
            }
            return dr;
        }

        private static int GiGetAoeDmgReduce(PlayerState defSide, MonsterInstance defender)
        {
            if (!IsGiant(defender)) return 0;
            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
            {
                if (adj.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                    if (pa.kind == "tr_gi_698_rune_moss_carapace" || pa.kind == "tr_gi_854_lightning_siege_grid") return 3;
            }
            return 0;
        }

        private static void GiOnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null || !defender.IsAlive || actualDealt <= 0 || defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_gi_827_rune_golem_capacitor" && OnceTurn(defender, "tr_gi_827_p1"))
                {
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 4, defender);
                    if (defender.trGi827AtkGained < 6) { int add = Mathf.Min(2, 6 - defender.trGi827AtkGained); defender.baseAtk += add; defender.trGi827AtkGained += add; }
                }
                else if (k == "tr_gi_1448_sand_colossus_wall" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_gi_1448_p1"))
                {
                    ApplyBleed(atkSide, attacker, 3);
                    if (defender.currentDef > attacker.currentDef) DamageUnit(atkSide, defSide, attacker, 3, defender);
                }
                else if (k == "tr_gi_835_thunder_treant_bulwark" && OnceTurn(defender, "tr_gi_835_p1"))
                {
                    if (attacker != null && attacker.IsAlive) { DamageUnit(atkSide, defSide, attacker, 4, defender); if (attacker.IsAlive) ApplyDisarm(atkSide, attacker, 1); }
                    var others = Living(atkSide).FindAll(e => e != attacker);
                    if (others.Count > 0) DamageUnit(atkSide, defSide, Strongest(others), 3, defender);
                }
                else if (k == "tr_gi_1095_siege_fortress_hull" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_gi_1095_p1"))
                {
                    ApplyAntiHeal(atkSide, attacker, 2); ApplyWeaken(atkSide, attacker, 2, 2);
                }
                else if (k == "tr_gi_1282_wind_pillar_deflect" && OnceTurn(defender, "tr_gi_1282_p2"))
                {
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, 3, null);
                    var big = HighestDefGiant(defSide, defender);
                    if (big != null) big.monTempEv = Mathf.Max(big.monTempEv, 15);
                }
                else if (k == "tr_gi_935_glacial_plate_retort" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_gi_935_p2"))
                {
                    ApplyWeaken(atkSide, attacker, 3, 2); DamageUnit(atkSide, defSide, attacker, 3, defender);
                }
                else if (k == "tr_gi_550_molten_bastion_hull" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_gi_550_p1"))
                {
                    DamageUnit(atkSide, defSide, attacker, 3, null);
                    if (attacker.IsAlive) ApplyBurn(atkSide, attacker, 4, 2);
                }
                else if (k == "tr_gi_854_storm_fortress_bulwark" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_gi_854_p1"))
                {
                    DamageUnit(atkSide, defSide, attacker, 5, defender);
                    if (attacker.IsAlive) { if (HasActiveSkill(attacker)) ApplySkillLock(atkSide, attacker, 1); else ApplyDisarm(atkSide, attacker, 1); }
                }
                else if (k == "tr_gi_751_world_root_titan" && OnceTurn(defender, "tr_gi_751_p1"))
                {
                    if (attacker != null && attacker.IsAlive) { ApplyRoot(atkSide, attacker, 1); ApplyPoison(atkSide, attacker, 4); }
                    if (defender.trGi751AtkGained < 9) { int add = Mathf.Min(3, 9 - defender.trGi751AtkGained); defender.baseAtk += add; defender.trGi751AtkGained += add; }
                }
            }
        }

        private static int GiGetEvasionBonus(MonsterInstance u)
        {
            if (u == null || u.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops?.passives == null) return 0;
            int ev = 0;
            foreach (var pa in ops.passives)
            {
                if (pa.kind == "tr_gi_1282_gale_golem_bulwark") ev += 20;
                else if (pa.kind == "tr_gi_1363_tempest_plate_colossus") ev += 15;
            }
            return ev;
        }

        private static void GiOnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (evader == null || !evader.IsAlive || evader.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(evader);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
                if (pa.kind == "tr_gi_1282_gale_golem_bulwark" && OnceTurn(evader, "tr_gi_1282_p1") && attacker != null && attacker.IsAlive)
                {
                    if (!attacker.IsBarrier && attacker.rootedTurns <= 0) PushAdjLeftFirst(atkSide, defSide, attacker);
                    DamageUnit(atkSide, defSide, attacker, 4, evader);
                }
        }

        private static void GiOnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit)
        {
            if (killerUnit == null || !killerUnit.IsAlive || killerUnit.silencedTurns > 0 || owner == opp || u == null || u.IsBarrier) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                string k = pa.kind;
                if (k == "tr_gi_1135_heavy_club_shockwave" && OnceTurn(killerUnit, "tr_gi_1135_kill"))
                {
                    var rem = Living(owner).FindAll(e => e != u);
                    if (rem.Count > 0) DamageUnit(owner, opp, Strongest(rem), 3, killerUnit);
                    if (killerUnit.trGi1135DefGained < 4) { int add = Mathf.Min(2, 4 - killerUnit.trGi1135DefGained); killerUnit.baseDef += add; killerUnit.currentDef += add; killerUnit.trGi1135DefGained += add; }
                }
                else if (k == "tr_gi_1198_colossus_focus_strike" && OnceTurn(killerUnit, "tr_gi_1198_kill"))
                {
                    (HighestDefGiant(opp, killerUnit) ?? killerUnit).tempTurnAtk += 2;
                }
                else if (k == "tr_gi_747_boulder_eye_shockwave" && OnceTurn(killerUnit, "tr_gi_747_kill"))
                {
                    var rem = SortStrongest(Living(owner).FindAll(e => e != u && !e.IsBarrier));
                    if (rem.Count > 0) { ApplyPoison(owner, rem[0], 3); PushAdjLeftFirst(owner, opp, rem[0]); }
                }
                else if (k == "tr_gi_944_shatter_eye_finisher" && OnceTurn(killerUnit, "tr_gi_944_kill"))
                    owner?.TakeLeaderDamage(3);
                else if (k == "tr_gi_511_ember_cyclops_ambush" && OnceTurn(killerUnit, "tr_gi_511_kill"))
                {
                    var rem = Living(owner).FindAll(e => e != u);
                    if (rem.Count > 0) { var st = Strongest(rem); DamageUnit(owner, opp, st, 4, killerUnit); if (st.IsAlive) ApplyBurn(owner, st, 3, 2); }
                }
                else if (k == "tr_gi_513_deep_forge_overwhelm" && OnceTurn(killerUnit, "tr_gi_513_kill") && killerUnit.trGi513AtkGained < 6)
                {
                    int add = Mathf.Min(3, 6 - killerUnit.trGi513AtkGained); killerUnit.baseAtk += add; killerUnit.trGi513AtkGained += add;
                }
                else if (k == "tr_gi_646_surge_gaze_draw" && OnceTurn(killerUnit, "tr_gi_646_kill"))
                {
                    if (CurrentTurn - killerUnit.trGi646LastDrawTurn >= 2) { killerUnit.trGi646LastDrawTurn = CurrentTurn; DrawExtraCard(opp, owner); }
                    RestoreDef(opp, killerUnit, 3);
                }
                else if (k == "tr_gi_935_frost_armor_shatter" && OnceTurn(killerUnit, "tr_gi_935_kill"))
                {
                    var rem = SortStrongest(Living(owner).FindAll(e => e != u && !e.IsBarrier && e.frozenTurns <= 0));
                    if (rem.Count > 0) ApplyFreeze(owner, rem[0], 1);
                }
                else if (k == "tr_gi_1275_gale_siege_breach" && OnceTurn(killerUnit, "tr_gi_1275_kill"))
                    owner?.TakeLeaderDamage(4);
            }
        }

        private static bool GiExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            string k = op != null ? op.kind : "";
            if (string.IsNullOrEmpty(k) || !k.StartsWith("tr_gi_")) return false;
            var enemies = Living(opponent);
            int mySlot = SlotOf(player, u);

            if (k == "tr_gi_490_ogre_hearth_stoke")
            {
                var ally = HighestDefGiant(player, u) ?? u;
                int preAllyDef = ally.currentDef;
                var st = Strongest(enemies);
                bool preCond = (ally.data != null && ally.data.tier_num >= 4) || (st != null && preAllyDef > st.currentDef);
                ally.tempTurnAtk += 3; ApplyTempDef(ally, 3);
                if (st != null) { DamageUnit(opponent, player, st, 3, u); if (preCond && st.IsAlive && !st.IsBarrier) ApplyBurn(opponent, st, 3, 2); }
            }
            else if (k == "tr_gi_727_troll_club_smash")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt") || st.rootedTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 6 : 4, u);
                    if (st.IsAlive) ApplyRoot(opponent, st, 1);
                }
            }
            else if (k == "tr_gi_1184_living_monolith_stand")
            {
                u.tauntGranted = true; u.trGiTempTaunt = true; GrantGiTempDefNext(u, 5);
                if (Living(player).Count <= 3)
                {
                    RestoreDef(player, u, 3);
                    var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                    if (nb.Count > 0) ApplyWeaken(opponent, nb[0], 2, 2);
                }
            }
            else if (k == "tr_gi_577_monolith_undertow_heave")
            {
                var cands = enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 2);
                bool bounced = false;
                if (cands.Count > 0)
                {
                    cands.Sort((a, b) => { int c = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1); if (c != 0) return c; c = (a.GetEffectiveAtk(null) + a.currentDef).CompareTo(b.GetEffectiveAtk(null) + b.currentDef); return c != 0 ? c : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0); });
                    bounced = BounceEnemy(player, opponent, cands[0]);
                }
                if (!bounced) { var st = Strongest(enemies); if (st != null) DamageUnit(opponent, player, st, 5, u); if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1); }
            }
            else if (k == "tr_gi_725_strangler_root_snap")
            {
                var wk = Weakest(enemies);
                if (wk != null)
                {
                    bool pre = wk.rootedTurns > 0 || wk.poisonDmg > 0;
                    DamageUnit(opponent, player, wk, pre ? 9 : 6, u);
                    if (!wk.IsAlive && u.trGi725DefGained < 4) { int add = Mathf.Min(2, 4 - u.trGi725DefGained); u.baseDef += add; u.currentDef += add; u.trGi725DefGained += add; }
                }
            }
            else if (k == "tr_gi_747_timber_boulder_hurl")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt");
                    DamageUnit(opponent, player, st, pre ? 9 : 6, u);
                    if (st.IsAlive) ApplyWeaken(opponent, st, 2, 2);
                }
            }
            else if (k == "tr_gi_791_storm_giant_thunderclap")
            {
                bool preGe3 = enemies.Count >= 3;
                var top2 = SortStrongest(enemies);
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], 4, u); if (top2[i].IsAlive && !top2[i].IsBarrier) surv.Add(top2[i]); }
                var withSk = SortStrongest(surv.FindAll(HasActiveSkill));
                if (withSk.Count > 0) ApplySkillLock(opponent, withSk[0], 1);
                else if (surv.Count > 0) ApplyDisarm(opponent, Strongest(surv), 1);
                if (preGe3) opponent?.TakeLeaderDamage(3);
            }
            else if (k == "tr_gi_944_glacial_spear_toss")
            {
                var wk = Weakest(enemies);
                if (wk != null)
                {
                    DamageUnit(opponent, player, wk, 6, u);
                    if (wk.IsAlive) ApplyWeaken(opponent, wk, 2, 2);
                    else { var frz = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier && e.frozenTurns <= 0)); if (frz.Count > 0) ApplyFreeze(opponent, frz[0], 1); }
                }
            }
            else if (k == "tr_gi_991_fissure_stomp_lock")
            {
                LockLeftmostEmptySlot(opponent, 2);
                var st = Strongest(enemies);
                if (st != null) { DamageUnit(opponent, player, st, 5, u); if (st.IsAlive) ApplyRoot(opponent, st, 1); }
            }
            else if (k == "tr_gi_1115_armored_dread_mark")
            {
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                if (nb.Count > 0) { ApplyVulnerable(opponent, nb[0], 2); ApplyAntiHeal(opponent, nb[0], 2); }
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 4, u);
                GrantGiTempDefNext(u, 4);
            }
            else if (k == "tr_gi_1448_dune_quake_slam")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], (IsWounded(top2[i]) || top2[i].bleedTurns > 0) ? 7 : 5, u);
                GrantGiTempDefNext(u, 4);
            }
            else if (k == "tr_gi_513_multi_arm_cinder_sweep")
            {
                var top2 = SortStrongest(enemies);
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], 5, u); if (top2[i].IsAlive && !top2[i].IsBarrier && top2[i].rootedTurns <= 0) surv.Add(top2[i]); }
                if (surv.Count > 0) PushAdjLeftFirst(opponent, player, Strongest(surv));
            }
            else if (k == "tr_gi_646_abyssal_boulder_wave")
            {
                var st = Strongest(enemies);
                if (st != null) { DamageUnit(opponent, player, st, 6, u); if (st.IsAlive) StripOneBuff(st); }
                var oppU = OppUnit(opponent, mySlot);
                if (oppU != null && !oppU.IsBarrier && oppU.rootedTurns <= 0) PushAdjLeftFirst(opponent, player, oppU);
            }
            else if (k == "tr_gi_698_rune_bark_fortify")
            {
                var debOthers = LivingGiants(player, u).FindAll(HasAnyDebuff);
                if (debOthers.Count > 0)
                {
                    MonsterInstance best = debOthers[0];
                    foreach (var g in debOthers) if (g.currentDef > best.currentDef) best = g;
                    CleanseOne(player, opponent, best);
                }
                else if (HasAnyDebuff(u)) CleanseOne(player, opponent, u);
                var big = HighestDefGiant(player) ?? u;
                GrantGiTempDefNext(big, 5);
                big.trTempPierce = true;
            }
            else if (k == "tr_gi_1095_dread_siege_barrage")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt") || st.antiHealTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 9 : 6, u);
                }
                GrantGiTempDefNext(u, 5);
            }
            else if (k == "tr_gi_1185_six_arm_halo_slam")
            {
                var top2 = SortStrongest(enemies);
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], 5, u); if (top2[i].IsAlive) surv.Add(top2[i]); }
                if (surv.Count > 0) ApplyVulnerable(opponent, Strongest(surv), 1);
                HealLeader(player, 4);
            }
            else if (k == "tr_gi_634_deep_tide_bulwark")
            {
                u.tauntGranted = true; u.trGiTempTaunt = true; GrantGiTempDefNext(u, 6); RestoreDef(player, u, 5);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyWeaken(opponent, nb[i], 3, 2);
            }
            else if (k == "tr_gi_634_abyssal_undertow_crush")
            {
                var cands = enemies.FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 3);
                bool bounced = false;
                if (cands.Count > 0)
                {
                    cands.Sort((a, b) => { int c = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1); if (c != 0) return c; c = (a.GetEffectiveAtk(null) + a.currentDef).CompareTo(b.GetEffectiveAtk(null) + b.currentDef); return c != 0 ? c : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0); });
                    bounced = BounceEnemy(player, opponent, cands[0]);
                }
                if (bounced) { var st = Strongest(Living(opponent)); if (st != null) DamageUnit(opponent, player, st, 6, u); }
                else
                {
                    var top2 = SortStrongest(enemies);
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], 6, u);
                    if (CurrentTurn - u.trGi634LastDrawTurn >= 2) { u.trGi634LastDrawTurn = CurrentTurn; DrawExtraCard(player, opponent); }
                }
            }
            else if (k == "tr_gi_714_entangling_arms_snare")
            {
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                if (nb.Count > 0) { ApplyRoot(opponent, nb[0], 2); ApplyPoison(opponent, nb[0], 4); }
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 6, u);
            }
            else if (k == "tr_gi_714_canopy_colossus_execute")
            {
                var wk = Weakest(enemies);
                if (wk != null)
                {
                    bool pre = wk.poisonDmg > 0 || wk.rootedTurns > 0 || IsWounded(wk);
                    DamageUnit(opponent, player, wk, pre ? 14 : 10, u);
                    if (!wk.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); HealLeader(player, 4); }
                }
            }
            else if (k == "tr_gi_935_blizzard_colossus_cleave")
            {
                var top2 = SortStrongest(enemies);
                int n = Mathf.Min(2, top2.Count), preFw = 0;
                for (int i = 0; i < n; i++) if (top2[i].frozenTurns > 0 || IsWeakened(top2[i])) preFw++;
                for (int i = 0; i < n; i++) DamageUnit(opponent, player, top2[i], 6, u);
                if (preFw > 0) opponent?.TakeLeaderDamage(Mathf.Min(6, preFw * 3));
            }
            else if (k == "tr_gi_954_permafrost_root_seal")
            {
                var frz = SortStrongest(enemies.FindAll(e => !e.IsBarrier && e.frozenTurns <= 0));
                if (frz.Count > 0) ApplyFreeze(opponent, frz[0], 1);
                else { var st = Strongest(enemies); if (st != null) DamageUnit(opponent, player, st, 6, u); }
                LockLeftmostEmptySlot(opponent, 1);
            }
            else if (k == "tr_gi_954_winter_bough_shatter")
            {
                var snap = SortStrongest(enemies.FindAll(e => e.frozenTurns > 0 || IsWeakened(e) || e.rootedTurns > 0));
                if (snap.Count > 0) { for (int i = 0; i < Mathf.Min(3, snap.Count); i++) if (snap[i].IsAlive) DamageUnit(opponent, player, snap[i], 6, u); }
                else { var st = Strongest(enemies); if (st != null) { DamageUnit(opponent, player, st, 7, u); if (st.IsAlive) ApplyDisarm(opponent, st, 1); } }
            }
            else if (k == "tr_gi_995_rune_colossus_demolish")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt") || HasAnyDr(opponent, st) || u.currentDef > st.currentDef;
                    int vSlot = SlotOf(opponent, st);
                    DamageUnit(opponent, player, st, pre ? 15 : 10, u);
                    if (st.IsAlive) StripOneBuff(st);
                    else
                    {
                        if (vSlot >= 0 && opponent?.laneLockedTurns != null && vSlot < opponent.laneLockedTurns.Length)
                            opponent.laneLockedTurns[vSlot] = Mathf.Max(opponent.laneLockedTurns[vSlot], 1);
                        GrantGiTempDefNext(u, 4);
                    }
                }
            }
            else if (k == "tr_gi_1275_wind_battering_ram")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, 9, u);
                    if (st.IsAlive && !st.IsBarrier && st.rootedTurns <= 0)
                    {
                        int oldSl = SlotOf(opponent, st);
                        if (PushAdjLeftFirst(opponent, player, st) && SlotOf(opponent, st) != oldSl)
                        {
                            ApplyVulnerable(opponent, st, 2);
                            u.monTempEv = Mathf.Max(u.monTempEv, 20);
                        }
                    }
                }
            }
            else if (k == "tr_gi_550_siege_mortar_salvo")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = st.IsBarrier || st.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(st, "taunt") || st.burnTurns > 0;
                    DamageUnit(opponent, player, st, pre ? 11 : 7, u);
                }
            }
            else if (k == "tr_gi_550_iron_caldera_fortify")
            {
                GrantGiTempDefNext(u, 6);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyBurn(opponent, nb[i], 4, 2);
            }
            else if (k == "tr_gi_1057_tectonic_ram_breach")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    StripOneBuff(st);
                    int vSlot = SlotOf(opponent, st);
                    DamageUnit(opponent, player, st, 10, u);
                    if (!st.IsAlive)
                    {
                        if (vSlot >= 0 && opponent?.laneLockedTurns != null && vSlot < opponent.laneLockedTurns.Length)
                            opponent.laneLockedTurns[vSlot] = Mathf.Max(opponent.laneLockedTurns[vSlot], 2);
                        foreach (var e in Living(opponent)) DamageUnit(opponent, player, e, 4, u);
                    }
                }
            }
            else if (k == "tr_gi_1460_sand_flurry_sweep")
            {
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], 6, u); if (top2[i].IsAlive) ApplyBleed(opponent, top2[i], 3); }
            }
            else if (k == "tr_gi_1460_colossus_burial_crush")
            {
                var snap = SortStrongest(enemies.FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                if (snap.Count > 0) { for (int i = 0; i < Mathf.Min(3, snap.Count); i++) if (snap[i].IsAlive) DamageUnit(opponent, player, snap[i], 8, u); }
                else { var st = Strongest(enemies); if (st != null) { DamageUnit(opponent, player, st, 10, u); if (st.IsAlive) ApplyBlind(opponent, st, 1); } }
            }
            else if (k == "tr_gi_566_caldera_titan_obliterate")
            {
                var st = Strongest(enemies);
                if (st != null)
                {
                    bool pre = u.currentDef > st.currentDef || IsWounded(st) || st.IsBarrier || Living(player).Count <= 2;
                    DamageUnit(opponent, player, st, pre ? 19 : 13, u);
                    if (!st.IsAlive)
                    {
                        foreach (var e in Living(opponent)) { DamageUnit(opponent, player, e, 6, u); if (e.IsAlive && !e.IsBarrier) ApplyBurn(opponent, e, 4, 2); }
                    }
                    else if (!st.IsBarrier)
                    {
                        ApplyVulnerable(opponent, st, 2);
                        if (st.rootedTurns <= 0) PushAdjLeftFirst(opponent, player, st);
                    }
                }
            }
            else if (k == "tr_gi_854_thunder_rampart_charge")
            {
                GrantGiTempDefNext(u, 6);
                var top2 = SortStrongest(enemies);
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], 6, u);
            }
            else if (k == "tr_gi_854_colossal_arc_discharge")
            {
                var snap = SortStrongest(enemies.FindAll(e => e.disarmTurns > 0 || e.skillLockedTurns > 0 || IsWeakened(e)));
                if (snap.Count > 0) { foreach (var e in snap) if (e.IsAlive) DamageUnit(opponent, player, e, 8, u); }
                else { var st = Strongest(enemies); if (st != null) { DamageUnit(opponent, player, st, 9, u); if (st.IsAlive) ApplyDisarm(opponent, st, 1); } }
            }
            else if (k == "tr_gi_1031_seismic_bastion_surge")
            {
                var wounded = LivingGiants(player).FindAll(IsWounded);
                if (wounded.Count > 0) RestoreDef(player, Weakest(wounded), 8);
                LockLeftmostEmptySlot(opponent, 2);
                var st = Strongest(enemies);
                if (st != null) DamageUnit(opponent, player, st, 7, u);
            }
            else if (k == "tr_gi_751_primordial_canopy_mend")
            {
                RestoreDef(player, u, 10); CleanseOne(player, opponent, u); HealLeader(player, 6);
            }
            else if (k == "tr_gi_751_world_tree_cataclysm")
            {
                int aoe = Mathf.Clamp((u.currentDef * 25) / 100, 6, 12);
                var surv = new List<MonsterInstance>();
                foreach (var e in Living(opponent)) { DamageUnit(opponent, player, e, aoe, u); if (e.IsAlive && !e.IsBarrier) surv.Add(e); }
                if (surv.Count > 0) ApplyRoot(opponent, Strongest(surv), 1);
            }
            else if (k == "tr_gi_1070_deep_earth_upheaval")
            {
                var top2 = SortStrongest(enemies);
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], 8, u); if (top2[i].IsAlive && !top2[i].IsBarrier && top2[i].rootedTurns <= 0) surv.Add(top2[i]); }
                if (surv.Count > 0) PushAdjLeftFirst(opponent, player, Strongest(surv));
            }
            else if (k == "tr_gi_1070_continental_lockdown")
            {
                LockLeftmostEmptySlot(opponent, 2); LockLeftmostEmptySlot(opponent, 2);
                var nb = SortStrongest(enemies.FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, nb.Count); i++) ApplyRoot(opponent, nb[i], 2);
                foreach (var g in LivingGiants(player).FindAll(IsWounded)) RestoreDef(player, g, 6);
            }
            else return false;
            return true;
        }
    }
}
