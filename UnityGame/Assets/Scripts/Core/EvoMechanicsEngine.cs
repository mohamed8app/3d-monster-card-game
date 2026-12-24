using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// V5.2 Evolving Monsters Refactor Engine (80 Evolving Monsters: 40 Element + 40 Tribe).
    /// 1-to-1 C# parity mirror of Arena_Lab_V2/engine/evo_mechanics.py:
    ///   - 72 evo_* passives
    ///   - 54 evo_* actives
    ///   - 15 new evo_cond evolution triggers
    ///   - Law #34 (damage/debuff preservation on evolution), Phase-Out (#653),
    ///     Echo (#1479), Per-Unit Undying Save (#1481), and Anti-Loop Contracts.
    /// </summary>
    public static class EvoMechanicsEngine
    {
        public struct PhasedOutEntry
        {
            public CardData card;
            public int evoStage;
            public int evoProgress;
            public int bonusAtk;
            public int permBonusDef;
            public int returnTurn;
            public int crushDmg;
        }

        public static bool InEvoHpPay = false;

        // =========================================================================
        // HELPERS
        // =========================================================================
        public static int CurrentTurn => GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

        public static PlayerState GetOpponent(PlayerState p)
        {
            if (p == null || GameManager.Instance == null) return null;
            return (p == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
        }

        public static bool SameTribe(MonsterInstance a, MonsterInstance b)
        {
            if (a == null || b == null || a.data == null || b.data == null) return false;
            if (V2CardMechanicsEngine.UnitHasPassiveKind(a, "chameleon") || V2CardMechanicsEngine.UnitHasPassiveKind(b, "chameleon"))
                return true;
            return !string.IsNullOrEmpty(a.data.tribe) &&
                   string.Equals(a.data.tribe, b.data.tribe, StringComparison.OrdinalIgnoreCase);
        }

        public static bool IsMage(MonsterInstance u)
        {
            if (u == null || u.data == null) return false;
            return string.Equals(u.data.tribe, "Mages", StringComparison.OrdinalIgnoreCase);
        }

        private static readonly List<V2CardMechanicsEngine.V2OpItem> EmptyPassives = new List<V2CardMechanicsEngine.V2OpItem>(0);

        public static List<V2CardMechanicsEngine.V2OpItem> GetPassives(MonsterInstance u)
        {
            if (u == null || u.silencedTurns > 0) return EmptyPassives;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            return (ops != null && ops.passives != null) ? ops.passives : EmptyPassives;
        }

        public static int GetSlotIndex(PlayerState p, MonsterInstance u)
        {
            if (p == null || p.slots == null || u == null) return -1;
            if (u.currentSlot != null && u.currentSlot.slotIndex >= 0 && u.currentSlot.slotIndex < p.slots.Length && p.slots[u.currentSlot.slotIndex].currentMonster == u)
                return u.currentSlot.slotIndex;
            for (int i = 0; i < p.slots.Length; i++)
                if (p.slots[i] != null && p.slots[i].currentMonster == u) return i;
            return -1;
        }

        public static List<MonsterInstance> LivingUnits(PlayerState p, bool includeSpies = false)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null) return res;
            for (int i = 0; i < p.slots.Length; i++)
            {
                var m = p.slots[i] != null ? p.slots[i].currentMonster : null;
                if (m != null && m.IsAlive && (includeSpies || !m.IsSpy))
                    res.Add(m);
            }
            return res;
        }

        public static List<MonsterInstance> AdjUnits(PlayerState p, int slotIdx)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null || slotIdx < 0) return res;
            int[] idxs = { slotIdx - 1, slotIdx + 1 };
            foreach (int i in idxs)
            {
                if (i >= 0 && i < p.slots.Length && p.slots[i] != null && p.slots[i].currentMonster != null && p.slots[i].currentMonster.IsAlive && !p.slots[i].currentMonster.IsSpy)
                    res.Add(p.slots[i].currentMonster);
            }
            return res;
        }

        public static MonsterInstance Strongest(List<MonsterInstance> units, bool byDef = false)
        {
            MonsterInstance best = null;
            int bestV1 = -999999, bestV2 = -999999;
            foreach (var u in units)
            {
                if (u == null || !u.IsAlive) continue;
                int v1 = byDef ? u.currentDef : (u.baseAtk + u.bonusAtk);
                int v2 = byDef ? (u.baseAtk + u.bonusAtk) : u.currentDef;
                if (best == null || v1 > bestV1 || (v1 == bestV1 && v2 > bestV2))
                {
                    best = u; bestV1 = v1; bestV2 = v2;
                }
            }
            return best;
        }

        public static MonsterInstance Weakest(List<MonsterInstance> units)
        {
            MonsterInstance best = null;
            int bestD = 999999;
            foreach (var u in units)
            {
                if (u == null || !u.IsAlive) continue;
                if (best == null || u.currentDef < bestD)
                {
                    best = u; bestD = u.currentDef;
                }
            }
            return best;
        }

        public static bool IsCursedOrWeakened(MonsterInstance u)
        {
            if (u == null) return false;
            return u.burnDmg > 0 || u.poisonDmg > 0 || u.bleedDmg > 0
                || u.contagionTurns > 0 || u.frozenTurns > 0 || u.silencedTurns > 0
                || u.rootedTurns > 0 || u.weakenedAtkFlat > 0 || u.vulnerableTurns > 0
                || u.blindTurns > 0 || u.sleepTurns > 0 || u.disarmTurns > 0 || u.antiHealTurns > 0;
        }

        public static void CorrodeUnit(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef = Mathf.Max(1, u.baseDef - amt);
            u.currentDef = Mathf.Max(1, u.currentDef - amt);
        }

        public static void WeakenUnitAtk(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0 || u.IsBarrier) return;
            u.weakenedAtkFlat += amt;
        }

        public static void DealDamageToUnit(PlayerState targetOwner, PlayerState srcOwner, MonsterInstance victim, int dmg, MonsterInstance srcUnit = null, bool isAoe = false)
        {
            if (victim == null || !victim.IsAlive || dmg <= 0) return;
            int slot = GetSlotIndex(targetOwner, victim);
            if (CombatSystem.Instance != null && slot >= 0)
            {
                CombatSystem.Instance.DealSpellOrSkillDamage(slot, victim, dmg, srcUnit, targetOwner, srcOwner, isSpell: false, showVfx: true);
            }
            else
            {
                V2CardMechanicsEngine.ApplyTargetDamageWithReduction(targetOwner, victim, dmg, isSpell: false, isAoe: isAoe);
            }
        }

        public static void DestroyUnitNow(PlayerState targetOwner, PlayerState killerOwner, MonsterInstance victim, MonsterInstance killerUnit = null)
        {
            if (victim == null || !victim.IsAlive) return;
            int slot = GetSlotIndex(targetOwner, victim);
            victim.currentDef = 0;
            if (CombatSystem.Instance != null && slot >= 0)
                CombatSystem.Instance.HandleMonsterDeath(targetOwner, killerOwner, slot, victim, killerUnit);
            else if (targetOwner != null && slot >= 0)
                targetOwner.slots[slot].ClearSlot();
        }

        public static void ApplyStatusSimple(MonsterInstance u, string fx, int val, int dur)
        {
            if (u == null || !u.IsAlive || u.statusImmune || u.statusImmuneTurns > 0) return;
            switch (fx)
            {
                case "burn": u.burnDmg = Mathf.Max(u.burnDmg, Mathf.Max(1, val)); u.burnTurns = Mathf.Max(u.burnTurns, Mathf.Max(1, dur)); break;
                case "poison": if (!u.IsBarrier) u.poisonDmg = Mathf.Max(u.poisonDmg, Mathf.Max(1, val)); break;
                case "bleed": if (!u.IsBarrier) { u.bleedDmg = Mathf.Max(u.bleedDmg, Mathf.Max(1, val)); u.bleedTurns = Mathf.Max(u.bleedTurns, Mathf.Max(1, dur)); } break;
                case "freeze": u.frozenTurns = Mathf.Max(u.frozenTurns, Mathf.Max(1, dur)); break;
                case "silence": u.silencedTurns = Mathf.Max(u.silencedTurns, Mathf.Max(1, dur)); break;
                case "root": u.rootedTurns = Mathf.Max(u.rootedTurns, Mathf.Max(1, dur)); break;
                case "blind": u.blindTurns = Mathf.Max(u.blindTurns, Mathf.Max(1, dur)); break;
                case "vulnerable": u.vulnerableTurns = Mathf.Max(u.vulnerableTurns, Mathf.Max(1, dur)); break;
                case "disarm": u.disarmTurns = Mathf.Max(u.disarmTurns, Mathf.Max(1, dur)); u.canAttack = false; break;
                case "weaken": WeakenUnitAtk(u, Mathf.Max(1, val)); break;
            }
        }

        // =========================================================================
        // TARGET MODE FOR ALL 54 EVO_* ACTIVES
        // =========================================================================
        public static CombatSystem.AbilityTargetMode GetEvoActiveTargetMode(string kind)
        {
            if (string.IsNullOrEmpty(kind) || !kind.StartsWith("evo_")) return CombatSystem.AbilityTargetMode.None;
            switch (kind)
            {
                case "evo_swap_ally_pos_buff":
                case "evo_protect_ally_1t":
                case "evo_trigger_tribe_lb_multi":
                    return CombatSystem.AbilityTargetMode.SingleAlly;

                case "evo_fragile_multi":
                case "evo_def_to_earth_strike":
                case "evo_electric_strike_chain":
                case "evo_fire_strike_burn":
                case "evo_freeze_and_corrode":
                case "evo_blind_corrode_enemy":
                case "evo_freeze_or_shatter":
                case "evo_swap_enemy_stats":
                case "evo_wounded_hunter_strike":
                case "evo_execute_below_pct":
                case "evo_execute_or_dmg":
                case "evo_bounce_enemy_tax_1t":
                case "evo_poison_single_spread":
                case "evo_swallow_crush":
                case "evo_abyssal_crush_weaken":
                    return CombatSystem.AbilityTargetMode.SingleEnemy;

                default:
                    return CombatSystem.AbilityTargetMode.None;
            }
        }

        // =========================================================================
        // 1. TURN START & TURN END HOOKS
        // =========================================================================
        public static void OnTurnStart(PlayerState p, PlayerState opp, int turn)
        {
            if (p == null) return;
            p.evoSkillsExecutedTurn = 0;
            p.evoEchoTribePrimed = false;
            p.evoNextSkillDisc = 0;
            p.evoFirstMageDisc = 0;
            p.evoTribeSummonsTurn.Clear();
            p.evoNextTribeSkillDisc.Clear();

            if (p.evoNextTurnMana > 0)
            {
                p.currentMana += p.evoNextTurnMana;
                p.evoNextTurnMana = 0;
            }

            // Expire 1-turn bounce taxes from previous turn
            if (p.evoTaxedHandCards.Count > 0)
            {
                var toRemove = new List<CardData>();
                foreach (var kv in p.evoTaxedHandCards)
                {
                    if (kv.Value.expireTurn < turn)
                    {
                        if (p.exactCardManaTaxes.TryGetValue(kv.Key, out int curTax))
                        {
                            int nextTax = curTax - kv.Value.taxAmt;
                            if (nextTax <= 0) p.exactCardManaTaxes.Remove(kv.Key);
                            else p.exactCardManaTaxes[kv.Key] = nextTax;
                        }
                        toRemove.Add(kv.Key);
                    }
                }
                foreach (var c in toRemove) p.evoTaxedHandCards.Remove(c);
            }

            // Return Phase-Out units (#653)
            if (p.evoPhasedOut.Count > 0)
            {
                for (int i = p.evoPhasedOut.Count - 1; i >= 0; i--)
                {
                    var entry = p.evoPhasedOut[i];
                    if (turn >= entry.returnTurn)
                    {
                        p.evoPhasedOut.RemoveAt(i);
                        var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(p);
                        if (emp != null && entry.card != null)
                        {
                            var nu = V2CardMechanicsEngine.SpawnRealCatalogMonster(p, opp, entry.card.id, haste: true,
                                fallbackAtk: entry.card.atk, fallbackDef: entry.card.def,
                                fallbackName: entry.card.name, fallbackTribe: entry.card.tribe ?? "",
                                overrideStats: false, forcedSlot: emp);
                            if (nu != null)
                            {
                                nu.evoStage = entry.evoStage;
                                nu.evoProgress = entry.evoProgress;
                                if (entry.bonusAtk > 0 || entry.permBonusDef > 0)
                                    nu.ApplyPermBuff(entry.bonusAtk, entry.permBonusDef);
                                if (entry.crushDmg > 0)
                                    DealDamageToUnit(p, opp, nu, entry.crushDmg, null);
                            }
                        }
                    }
                }
            }

            // Decay 1-turn evo buffs/debuffs
            foreach (var u in LivingUnits(p))
            {
                if (u.evoDmgImmuneTurns > 0) u.evoDmgImmuneTurns--;
                if (u.evoTempEvasion > 0) u.evoTempEvasion = 0;
                if (u.evoTempDmgRedDur > 0)
                {
                    u.evoTempDmgRedDur--;
                    if (u.evoTempDmgRedDur <= 0) u.evoTempDmgRed = 0;
                }
                if (u.evoAtkDamp1t > 0) u.evoAtkDamp1t = 0;
                if (u.evoTauntDur > 0)
                {
                    u.evoTauntDur--;
                    if (u.evoTauntDur <= 0) u.tauntGranted = false;
                }
            }

            // Turn-start passives
            var oppUnits = LivingUnits(opp);
            foreach (var u in LivingUnits(p))
            {
                var passives = GetPassives(u);
                if (passives == null) continue;
                foreach (var pa in passives)
                {
                    if (pa == null) continue;
                    string pk = pa.kind;
                    int v1 = pa.v1;
                    int v2 = pa.v2;
                    if (pk == "evo_turn_start_def")
                    {
                        u.ApplyPermBuff(0, v1);
                    }
                    else if (pk == "evo_turn_start_corrode_strongest")
                    {
                        var st = Strongest(oppUnits);
                        if (st != null) CorrodeUnit(st, v1);
                    }
                    else if (pk == "evo_turn_start_freeze_burn_strongest")
                    {
                        var st = Strongest(oppUnits);
                        if (st != null)
                        {
                            ApplyStatusSimple(st, "freeze", 1, 1);
                            ApplyStatusSimple(st, "burn", v1, 2);
                        }
                    }
                    else if (pk == "evo_turn_start_corrode_blind_strongest")
                    {
                        var st = Strongest(oppUnits);
                        if (st != null)
                        {
                            CorrodeUnit(st, v1);
                            ApplyStatusSimple(st, "blind", 1, 1);
                        }
                    }
                    else if (pk == "evo_turn_start_tribe_corrode_strongest")
                    {
                        int cnt = 0;
                        foreach (var au in LivingUnits(p)) if (SameTribe(au, u)) cnt++;
                        var st = Strongest(oppUnits);
                        if (st != null && cnt > 0) CorrodeUnit(st, cnt * v1);
                    }
                    else if (pk == "evo_turn_start_drain_mana_ping")
                    {
                        if (opp != null)
                        {
                            opp.lockedManaNext = Mathf.Min(3, opp.lockedManaNext + v1);
                            if (v2 > 0) opp.TakeLeaderDamage(v2);
                        }
                    }
                    else if (pk == "evo_turn_start_cleanse_heal_allies")
                    {
                        foreach (var au in LivingUnits(p))
                        {
                            au.CleanseAllDebuffs();
                            int healed = au.HealDef(v1);
                            if (healed > 0) OnActualHeal(p, opp, au, healed);
                        }
                    }
                    else if (pk == "evo_turn_start_tribe_atk_def")
                    {
                        foreach (var au in LivingUnits(p))
                            if (SameTribe(au, u)) au.ApplyPermBuff(v1, v2);
                    }
                    else if (pk == "evo_turn_start_hybrid_elems_buff")
                    {
                        var elems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                        foreach (var au in LivingUnits(p))
                            if (au.data != null && !string.IsNullOrEmpty(au.data.element)) elems.Add(au.data.element);
                        if (elems.Count > 0) u.ApplyPermBuff(elems.Count * v1, elems.Count * v2);
                    }
                    else if (pk == "evo_turn_start_poison_all_dmg")
                    {
                        foreach (var eu in LivingUnits(opp))
                            if (eu.poisonDmg > 0) DealDamageToUnit(opp, p, eu, v1, u, isAoe: true);
                    }
                    else if (pk == "evo_turn_start_tribe_grave_buff")
                    {
                        int gCnt = 0;
                        if (p.graveyard != null && u.data != null)
                        {
                            foreach (var gc in p.graveyard)
                                if (gc != null && gc.cardType == CardType.Monster && string.Equals(gc.tribe, u.data.tribe, StringComparison.OrdinalIgnoreCase))
                                    gCnt++;
                        }
                        if (gCnt > 0) u.ApplyPermBuff(Mathf.Min(12, gCnt * v1), Mathf.Min(12, gCnt * v2));
                    }
                    else if (pk == "evo_first_tribe_spell_or_skill_disc")
                    {
                        p.evoFirstMageDisc = Mathf.Max(p.evoFirstMageDisc, v1);
                    }
                    else if (pk == "evo_turn_start_swamp_mend")
                    {
                        u.poisonDmg = 0;
                        u.bleedDmg = 0;
                        u.bleedTurns = 0;
                        int healed = u.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, u, healed);
                    }
                    else if (pk == "evo_turn_sand_scour_opp")
                    {
                        int sl = GetSlotIndex(p, u);
                        if (sl >= 0 && opp != null && opp.slots != null && sl < opp.slots.Length)
                        {
                            var eu = opp.slots[sl].currentMonster;
                            if (eu != null && eu.IsAlive) DealDamageToUnit(opp, p, eu, Mathf.Max(1, v1), u);
                        }
                    }
                }
            }
        }

        public static void OnTurnEnd(PlayerState p, PlayerState opp, int turn)
        {
            if (p == null) return;
            var board = LivingUnits(p);
            var oppUnits = LivingUnits(opp);

            // EOT passives
            foreach (var u in board)
            {
                var passives = GetPassives(u);
                if (passives == null) continue;
                int slotIdx = GetSlotIndex(p, u);
                foreach (var pa in passives)
                {
                    if (pa == null) continue;
                    string pk = pa.kind;
                    int v1 = pa.v1;
                    int v2 = pa.v2;
                    if (pk == "evo_eot_regen_root")
                    {
                        int healed = u.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, u, healed);
                        if (slotIdx >= 0 && opp != null && opp.slots != null && slotIdx < opp.slots.Length)
                        {
                            var eu = opp.slots[slotIdx].currentMonster;
                            if (eu != null && eu.IsAlive) ApplyStatusSimple(eu, "root", 1, 1);
                        }
                    }
                    else if (pk == "evo_eot_self_heal_leader")
                    {
                        int healed = u.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, u, healed);
                        if (v2 > 0) p.HealLeader(v2, opp);
                    }
                    else if (pk == "evo_eot_heal_all_allies")
                    {
                        foreach (var au in LivingUnits(p))
                        {
                            int healed = au.HealDef(v1);
                            if (healed > 0) OnActualHeal(p, opp, au, healed);
                        }
                    }
                    else if (pk == "evo_eot_regen_cleanse_self")
                    {
                        u.CleanseAllDebuffs();
                        int healed = u.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, u, healed);
                    }
                    else if (pk == "evo_eot_adj_tribe_def")
                    {
                        foreach (var au in AdjUnits(p, slotIdx))
                            if (SameTribe(au, u)) au.ApplyPermBuff(0, v1);
                    }
                    else if (pk == "evo_eot_heal_weakest_tribe")
                    {
                        var tr = new List<MonsterInstance>();
                        foreach (var au in LivingUnits(p)) if (SameTribe(au, u)) tr.Add(au);
                        var wk = Weakest(tr);
                        if (wk != null)
                        {
                            int healed = wk.HealDef(v1);
                            if (healed > 0) OnActualHeal(p, opp, wk, healed);
                            if (v2 > 0) wk.ApplyPermBuff(0, v2);
                        }
                    }
                    else if (pk == "evo_eot_burn_all_opp")
                    {
                        foreach (var eu in LivingUnits(opp))
                            ApplyStatusSimple(eu, "burn", v1, 2);
                    }
                    else if (pk == "evo_eot_poison_weakest")
                    {
                        var wk = Weakest(oppUnits);
                        if (wk != null) ApplyStatusSimple(wk, "poison", 1, 99);
                    }
                    else if (pk == "evo_eot_corrode_all_enemies")
                    {
                        foreach (var eu in LivingUnits(opp)) CorrodeUnit(eu, v1);
                    }
                    else if (pk == "evo_eot_tribe_count_heal_leader")
                    {
                        int cnt = 0;
                        foreach (var au in LivingUnits(p)) if (SameTribe(au, u)) cnt++;
                        if (cnt > 0) p.HealLeader(cnt * v1, opp);
                    }
                    else if (pk == "evo_unspent_mana_ward")
                    {
                        if (p.currentMana > 0) u.ApplyPermBuff(0, v1);
                    }
                    else if (pk == "evo_eot_tribe_sand_strike_strongest")
                    {
                        int cnt = 0;
                        foreach (var au in LivingUnits(p)) if (SameTribe(au, u)) cnt++;
                        var st = Strongest(oppUnits);
                        if (st != null && cnt > 0) DealDamageToUnit(opp, p, st, cnt * Mathf.Max(1, v1), u);
                    }
                }
            }

            // 6 New EOT Tribe Evolution Conditions
            var elemsOnBoard = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var au in board)
                if (au.data != null && !string.IsNullOrEmpty(au.data.element)) elemsOnBoard.Add(au.data.element);

            foreach (var u in LivingUnits(p))
            {
                if (!u.isEvolving || u.evoStage >= 3) continue;
                int slotIdx = GetSlotIndex(p, u);
                int sameTribeCnt = 0;
                foreach (var au in LivingUnits(p)) if (SameTribe(au, u)) sameTribeCnt++;

                if (u.evoCond == "tribe_wide_board_4_eot" && sameTribeCnt >= 4)
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_wide_board_4_eot", 1);
                else if (u.evoCond == "tribe_wide_board_3_eot" && sameTribeCnt >= 3)
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_wide_board_3_eot", 1);
                else if (u.evoCond == "tribe_pair_eot" && sameTribeCnt >= 2)
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_pair_eot", 1);
                else if (u.evoCond == "tribe_adj_eot")
                {
                    bool hasAdj = false;
                    foreach (var au in AdjUnits(p, slotIdx)) if (SameTribe(au, u)) { hasAdj = true; break; }
                    if (hasAdj) V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_adj_eot", 1);
                }
                else if (u.evoCond == "tribe_hybrid_2elems_eot" && elemsOnBoard.Count >= 2)
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_hybrid_2elems_eot", 1);
                else if (u.evoCond == "tribe_hybrid_3elems_eot" && elemsOnBoard.Count >= 3)
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_hybrid_3elems_eot", 1);
            }
        }

        // =========================================================================
        // 2. EVENT HOOKS
        // =========================================================================
        public static void OnSummon(PlayerState p, PlayerState opp, MonsterInstance summoned)
        {
            if (p == null || summoned == null || summoned.IsSpy) return;
            int turn = CurrentTurn;
            string sTribe = summoned.data != null ? (summoned.data.tribe ?? "") : "";
            int cntNow = 0;
            if (!string.IsNullOrEmpty(sTribe))
            {
                p.evoTribeSummonsTurn.TryGetValue(sTribe, out cntNow);
                cntNow++;
                p.evoTribeSummonsTurn[sTribe] = cntNow;
            }

            foreach (var u in LivingUnits(p))
            {
                if (u.isEvolving && u.evoStage < 3 && SameTribe(u, summoned))
                {
                    if (u.evoCond == "tribe_ally_summons" && u != summoned)
                        V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_ally_summons", 1);
                    else if (u.evoCond == "tribe_turn_summon_burst" && cntNow >= 2 && u.evoBurstDoneTurn != turn)
                    {
                        u.evoBurstDoneTurn = turn;
                        V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_turn_summon_burst", 1);
                    }
                }
                var passives = GetPassives(u);
                if (passives == null) continue;
                foreach (var pa in passives)
                {
                    if (pa == null) continue;
                    string pk = pa.kind;
                    int v1 = pa.v1;
                    int v2 = pa.v2;
                    if (pk == "evo_summon_tribe_self_def" && u != summoned && SameTribe(u, summoned))
                        u.ApplyPermBuff(0, v1);
                    else if (pk == "evo_summon_tribe_buff_new" && u != summoned && SameTribe(u, summoned))
                        summoned.ApplyPermBuff(v1, v2);
                    else if (pk == "evo_summon_tribe_cleanse_heal" && u != summoned && SameTribe(u, summoned))
                    {
                        var wk = Weakest(LivingUnits(p));
                        if (wk != null)
                        {
                            wk.CleanseAllDebuffs();
                            int healed = wk.HealDef(v1);
                            if (healed > 0) OnActualHeal(p, opp, wk, healed);
                        }
                    }
                    else if (pk == "evo_summon_tribe_hp_pay_fire" && u != summoned && SameTribe(u, summoned))
                    {
                        int hpCost = pa.self_hp > 0 ? pa.self_hp : 8;
                        if (p.currentHp > hpCost)
                        {
                            InEvoHpPay = true;
                            p.TakeLeaderDamage(hpCost);
                            InEvoHpPay = false;
                            OnHpPaid(p, opp, hpCost);
                            var st = Strongest(LivingUnits(opp));
                            if (st != null) DealDamageToUnit(opp, p, st, v1, u);
                        }
                    }
                    else if (pk == "evo_summon_tribe_corrode_random" && u != summoned && SameTribe(u, summoned))
                    {
                        var eus = LivingUnits(opp);
                        if (eus.Count > 0) CorrodeUnit(eus[UnityEngine.Random.Range(0, eus.Count)], v1);
                    }
                }
            }
        }

        public static void OnSpellCast(PlayerState p, PlayerState opp)
        {
            if (p == null) return;
            foreach (var u in LivingUnits(p))
            {
                var passives = GetPassives(u);
                if (passives == null) continue;
                foreach (var pa in passives)
                {
                    if (pa == null) continue;
                    string pk = pa.kind;
                    int v1 = pa.v1;
                    int v2 = pa.v2;
                    if (pk == "evo_spell_weaken_strongest")
                    {
                        var st = Strongest(LivingUnits(opp));
                        if (st != null) WeakenUnitAtk(st, v1);
                    }
                    else if (pk == "evo_spell_ping_leader" && opp != null)
                        opp.TakeLeaderDamage(v1);
                    else if (pk == "evo_spell_heal_self_mana")
                    {
                        int healed = u.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, u, healed);
                        if (v2 > 0) p.currentMana += v2;
                    }
                    else if (pk == "evo_spell_buff_tribe")
                    {
                        foreach (var au in LivingUnits(p))
                            if (SameTribe(au, u)) au.ApplyPermBuff(v1, v2);
                    }
                }
            }
        }

        public static void OnHpPaid(PlayerState p, PlayerState opp, int hpAmount)
        {
            if (p == null || hpAmount <= 0) return;
            int turn = CurrentTurn;
            foreach (var u in LivingUnits(p))
            {
                if (u.isEvolving && u.evoStage < 3 && u.evoCond == "commander_hp_lost")
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "commander_hp_lost", 1);
                var passives = GetPassives(u);
                if (passives == null) continue;
                foreach (var pa in passives)
                {
                    if (pa != null && pa.kind == "evo_hp_pay_freeze_weakest" && u.evoHpFreezeTurn != turn)
                    {
                        var wk = Weakest(LivingUnits(opp));
                        if (wk != null)
                        {
                            u.evoHpFreezeTurn = turn;
                            ApplyStatusSimple(wk, "freeze", 1, Mathf.Max(1, pa.dur));
                        }
                    }
                }
            }
        }

        public static void OnEnemyBounced(PlayerState srcOwner, PlayerState oppOwner)
        {
            if (srcOwner == null) return;
            foreach (var u in LivingUnits(srcOwner))
            {
                var passives = GetPassives(u);
                if (passives == null) continue;
                foreach (var pa in passives)
                {
                    if (pa != null && pa.kind == "evo_on_enemy_bounce_mana_tax" && oppOwner != null)
                        oppOwner.lockedManaNext = Mathf.Min(3, oppOwner.lockedManaNext + Mathf.Max(1, pa.v1));
                }
            }
        }

        public static void OnActualHeal(PlayerState p, PlayerState opp, MonsterInstance healedUnit, int healedAmt)
        {
            if (p == null || healedUnit == null || healedAmt <= 0) return;
            var passives = GetPassives(healedUnit);
            if (passives == null) return;
            foreach (var pa in passives)
            {
                if (pa != null && pa.kind == "evo_on_actual_heal_atk")
                    healedUnit.ApplyPermBuff(Mathf.Max(1, pa.v1), 0);
            }
        }

        public static void OnRelocate(PlayerState p, PlayerState opp, MonsterInstance u)
        {
            if (p == null || u == null || !u.IsAlive) return;
            var passives = GetPassives(u);
            if (passives == null) return;
            foreach (var pa in passives)
            {
                if (pa != null && pa.kind == "evo_relocate_strike")
                {
                    int sl = GetSlotIndex(p, u);
                    MonsterInstance tgt = (sl >= 0 && opp != null && opp.slots != null && sl < opp.slots.Length) ? opp.slots[sl].currentMonster : null;
                    if (tgt == null || !tgt.IsAlive) tgt = Strongest(LivingUnits(opp));
                    if (tgt != null) DealDamageToUnit(opp, p, tgt, Mathf.Max(1, pa.v1), u);
                    else opp?.TakeLeaderDamage(Mathf.Max(1, pa.v1));
                }
            }
        }

        public static void OnEvade(PlayerState defOwner, PlayerState attOwner, MonsterInstance defender, MonsterInstance attacker)
        {
            if (defOwner == null || defender == null || !defender.IsAlive) return;
            var passives = GetPassives(defender);
            if (passives == null) return;
            foreach (var pa in passives)
            {
                if (pa == null) continue;
                if (pa.kind == "evo_evade_counter_dmg" && attacker != null && attacker.IsAlive)
                    DealDamageToUnit(attOwner, defOwner, attacker, Mathf.Max(1, pa.v1), defender);
                else if (pa.kind == "evo_evade_gain_atk")
                    defender.ApplyPermBuff(Mathf.Max(1, pa.v1), 0);
            }
        }

        public static int GetExtraEvasion(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null || !u.IsAlive || u.IsBarrier) return 0;
            int extra = u.evoTempEvasion;
            var ownP = GetPassives(u);
            if (ownP != null)
            {
                foreach (var pa in ownP)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_evasion_pct") extra += pa.pct;
                    else if (pa.kind == "evo_air_first_evade_pct" && u.evoFirstEvadeTurn != CurrentTurn)
                    {
                        u.evoFirstEvadeTurn = CurrentTurn;
                        extra += pa.pct > 0 ? pa.pct : 30;
                    }
                }
            }
            foreach (var au in LivingUnits(owner))
            {
                var ap = GetPassives(au);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa != null && pa.kind == "evo_tribe_evasion_aura" && SameTribe(au, u))
                        extra += pa.pct;
                }
            }
            return extra;
        }

        public static int GetExtraDamageReduction(PlayerState owner, MonsterInstance u, MonsterInstance attacker, bool isDot)
        {
            if (owner == null || u == null || !u.IsAlive || isDot) return 0;
            int red = u.evoTempDmgRed;
            var ownP = GetPassives(u);
            if (ownP != null)
            {
                foreach (var pa in ownP)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_flat_dmg_red") red += pa.v1;
                    else if (pa.kind == "evo_spell_dmg_reduce" && attacker == null) red += pa.v1;
                    else if (pa.kind == "evo_first_hit_armor" && u.evoFirstArmorTurn != CurrentTurn)
                    {
                        u.evoFirstArmorTurn = CurrentTurn;
                        red += pa.v1;
                    }
                }
            }
            int sl = GetSlotIndex(owner, u);
            foreach (var adj in AdjUnits(owner, sl))
            {
                var ap = GetPassives(adj);
                if (ap == null) continue;
                foreach (var pa in ap)
                    if (pa != null && pa.kind == "evo_adj_dmg_absorb") red += pa.v1;
            }
            return Mathf.Max(0, red);
        }

        public static bool CheckUndyingSave(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null || u.evoUndyingUsed) return false;
            int sl = GetSlotIndex(owner, u);
            foreach (var au in LivingUnits(owner))
            {
                var ap = GetPassives(au);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa == null || pa.kind != "evo_undying_scope") continue;
                    string sc = string.IsNullOrEmpty(pa.scope) ? "self" : pa.scope;
                    bool ok = (sc == "self" && au == u)
                           || (sc == "adj" && (au == u || Math.Abs(GetSlotIndex(owner, au) - sl) == 1))
                           || (sc == "all");
                    if (ok)
                    {
                        u.evoUndyingUsed = true;
                        return true;
                    }
                }
            }
            return false;
        }

        public static int GetAttackBonusDamage(PlayerState attOwner, PlayerState defOwner, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attOwner == null || attacker == null || defender == null) return 0;
            int bonus = 0;
            var ownP = GetPassives(attacker);
            if (ownP != null)
            {
                foreach (var pa in ownP)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_curse_bonus_dmg" && IsCursedOrWeakened(defender)) bonus += pa.v1;
                    else if (pa.kind == "evo_wounded_bonus_dmg" && defender.currentDef < defender.baseDef) bonus += pa.v1;
                    else if (pa.kind == "evo_wounded_sand_bonus_dmg" && defender.currentDef < defender.baseDef) bonus += pa.v1;
                    else if (pa.kind == "evo_barrier_bonus_dmg" && (defender.IsBarrier || defender.HasActiveTaunt())) bonus += pa.v1;
                }
            }
            foreach (var au in LivingUnits(attOwner))
            {
                var ap = GetPassives(au);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa != null && pa.kind == "evo_tribe_wounded_bonus_dmg" && SameTribe(au, attacker) && defender.currentDef < defender.baseDef)
                        bonus += pa.v1;
                }
            }
            return bonus;
        }

        public static void OnAttackAfter(PlayerState attOwner, PlayerState defOwner, MonsterInstance attacker, MonsterInstance defender, bool defWasWounded)
        {
            if (attOwner == null || attacker == null) return;
            int attSl = GetSlotIndex(attOwner, attacker);
            var ownP = GetPassives(attacker);
            if (ownP != null && attacker.IsAlive)
            {
                foreach (var pa in ownP)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_hit_corrode" && defender != null && defender.IsAlive)
                        CorrodeUnit(defender, pa.v1);
                    else if (pa.kind == "evo_hit_anti_heal" && defender != null && defender.IsAlive)
                        defender.antiHealTurns = Mathf.Max(defender.antiHealTurns, Mathf.Max(1, pa.dur));
                    else if (pa.kind == "evo_fragile_siphon_def" && defender != null && defender.IsAlive && defender.vulnerableTurns > 0)
                    {
                        CorrodeUnit(defender, pa.v1);
                        attacker.ApplyPermBuff(0, pa.v1);
                    }
                    else if (pa.kind == "evo_attack_adj_tribe_def")
                    {
                        foreach (var au in AdjUnits(attOwner, attSl))
                            if (SameTribe(au, attacker)) au.ApplyPermBuff(0, pa.v1);
                    }
                    else if (pa.kind == "evo_attack_zap_leader" && defOwner != null)
                        defOwner.TakeLeaderDamage(pa.v1);
                    else if (pa.kind == "evo_adj_tribe_attack_electric_splash" && defender != null)
                    {
                        bool hasAdjTribe = false;
                        foreach (var au in AdjUnits(attOwner, attSl)) if (SameTribe(au, attacker)) { hasAdjTribe = true; break; }
                        if (hasAdjTribe)
                        {
                            int defSl = GetSlotIndex(defOwner, defender);
                            foreach (var adjE in AdjUnits(defOwner, defSl))
                                DealDamageToUnit(defOwner, attOwner, adjE, pa.v1, attacker, isAoe: true);
                        }
                    }
                }
            }

            foreach (var u in LivingUnits(attOwner))
            {
                if (u.isEvolving && u.evoStage < 3 && SameTribe(u, attacker))
                {
                    if (u.evoCond == "tribe_attacks")
                        V2CardMechanicsEngine.AdvanceEvolution(attOwner, defOwner, u, "tribe_attacks", 1);
                    else if (u.evoCond == "tribe_attack_wounded" && defWasWounded)
                        V2CardMechanicsEngine.AdvanceEvolution(attOwner, defOwner, u, "tribe_attack_wounded", 1);
                }
                var ap = GetPassives(u);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_tribe_attack_self_atk" && u != attacker && SameTribe(u, attacker))
                        u.ApplyPermBuff(pa.v1, 0);
                    else if (pa.kind == "evo_tribe_attack_weaken_target" && SameTribe(u, attacker) && defender != null && defender.IsAlive)
                        WeakenUnitAtk(defender, pa.v1);
                }
            }
        }

        public static void OnDamageTaken(PlayerState owner, PlayerState srcOwner, MonsterInstance victim, MonsterInstance attacker, int dealt, int reducedAmt, bool isCombat)
        {
            if (owner == null || victim == null || !victim.IsAlive || dealt <= 0) return;
            var ownP = GetPassives(victim);
            if (ownP == null) return;
            foreach (var pa in ownP)
            {
                if (pa == null) continue;
                string pk = pa.kind;
                int v1 = pa.v1;
                if (pk == "evo_hit_gain_def")
                    victim.ApplyPermBuff(0, v1);
                else if (pk == "evo_hit_weaken_attacker" && attacker != null && attacker.IsAlive)
                    WeakenUnitAtk(attacker, v1);
                else if (pk == "evo_hit_burn_attacker" && isCombat && attacker != null && attacker.IsAlive)
                    ApplyStatusSimple(attacker, "burn", v1, 2);
                else if (pk == "evo_hit_freeze_attacker" && isCombat && attacker != null && attacker.IsAlive)
                    ApplyStatusSimple(attacker, "freeze", 1, Mathf.Max(1, pa.dur));
                else if (pk == "evo_hit_blind_attacker" && isCombat && attacker != null && attacker.IsAlive)
                    ApplyStatusSimple(attacker, "blind", 1, Mathf.Max(1, pa.dur));
                else if (pk == "evo_hit_poison_attacker" && isCombat && attacker != null && attacker.IsAlive)
                    ApplyStatusSimple(attacker, "poison", 1, 99);
                else if (pk == "evo_hit_reflect_flat" && isCombat && attacker != null && attacker.IsAlive)
                    DealDamageToUnit(srcOwner, owner, attacker, v1, victim);
                else if (pk == "evo_absorb_to_mana" && reducedAmt > 0)
                    owner.currentMana += Mathf.Max(1, v1);
            }
        }

        public static void OnUnitDeath(PlayerState deadOwner, PlayerState killerOwner, MonsterInstance deadM, MonsterInstance killerM)
        {
            if (deadOwner == null || deadM == null) return;
            var opp = GetOpponent(deadOwner);

            // Dead unit's own evo_lb_* passives
            var deadP = GetPassives(deadM);
            if (deadP != null)
            {
                foreach (var pa in deadP)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_lb_aoe_dark_dmg")
                    {
                        foreach (var eu in LivingUnits(opp))
                            DealDamageToUnit(opp, deadOwner, eu, pa.v1, deadM, isAoe: true);
                    }
                    else if (pa.kind == "evo_lb_buff_tribe_allies")
                    {
                        foreach (var au in LivingUnits(deadOwner))
                            if (SameTribe(au, deadM)) au.ApplyPermBuff(pa.v1, pa.v2);
                    }
                    else if (pa.kind == "evo_lb_spawn_tribe_token")
                    {
                        var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(deadOwner);
                        if (emp != null)
                            V2CardMechanicsEngine.SpawnRealCatalogMonster(deadOwner, opp, 0, haste: false,
                                fallbackAtk: Mathf.Max(1, pa.v1), fallbackDef: Mathf.Max(1, pa.v2),
                                fallbackName: "Undead Remnant", fallbackTribe: deadM.data != null ? (deadM.data.tribe ?? "") : "",
                                overrideStats: true, forcedSlot: emp);
                    }
                }
            }

            // Friendly board reactions to ally death
            foreach (var u in LivingUnits(deadOwner))
            {
                if (u == deadM) continue;
                if (u.isEvolving && u.evoStage < 3 && u.evoCond == "tribe_ally_deaths" && SameTribe(u, deadM))
                    V2CardMechanicsEngine.AdvanceEvolution(deadOwner, opp, u, "tribe_ally_deaths", 1);
                var ap = GetPassives(u);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa == null) continue;
                    if (pa.kind == "evo_ally_tribe_death_ping_leader" && SameTribe(u, deadM) && opp != null)
                        opp.TakeLeaderDamage(pa.v1);
                    else if (pa.kind == "evo_ally_tribe_death_buff_self" && SameTribe(u, deadM))
                        u.ApplyPermBuff(pa.v1, pa.v2);
                    else if (pa.kind == "evo_ally_tribe_death_mana" && SameTribe(u, deadM))
                        deadOwner.evoNextTurnMana += Mathf.Max(1, pa.v1);
                }
            }

            // Killer side reactions to enemy death
            if (killerOwner != null && killerOwner != deadOwner)
            {
                foreach (var u in LivingUnits(killerOwner))
                {
                    if (u.isEvolving && u.evoStage < 3 && u.evoCond == "tribe_kills" && killerM != null && SameTribe(u, killerM))
                        V2CardMechanicsEngine.AdvanceEvolution(killerOwner, deadOwner, u, "tribe_kills", 1);
                    var kp = GetPassives(u);
                    if (kp == null) continue;
                    foreach (var pa in kp)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "evo_tribe_kill_zap_leader" && killerM != null && SameTribe(u, killerM))
                            deadOwner.TakeLeaderDamage(pa.v1);
                        else if (pa.kind == "evo_cursed_kill_steal_atk" && u == killerM && IsCursedOrWeakened(deadM))
                        {
                            int pct = pa.pct > 0 ? pa.pct : 25;
                            int gain = Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(deadM.baseAtk, pct));
                            u.ApplyPermBuff(gain, 0);
                        }
                    }
                }
            }
        }

        public static void OnSkillActivated(PlayerState p, PlayerState opp, MonsterInstance caster, V2CardMechanicsEngine.V2OpItem op, bool isManual)
        {
            if (p == null || caster == null || !isManual) return;
            p.evoSkillsExecutedTurn++;
            int turn = CurrentTurn;

            if (caster.isEvolving && caster.evoStage < 3 && caster.evoCond == "self_ability_used")
                V2CardMechanicsEngine.AdvanceEvolution(p, opp, caster, "self_ability_used", 1);

            foreach (var u in LivingUnits(p))
            {
                if (u.isEvolving && u.evoStage < 3 && u.evoCond == "tribe_abilities_used" && SameTribe(u, caster))
                    V2CardMechanicsEngine.AdvanceEvolution(p, opp, u, "tribe_abilities_used", 1);
                var ap = GetPassives(u);
                if (ap == null) continue;
                foreach (var pa in ap)
                {
                    if (pa == null) continue;
                    string pk = pa.kind;
                    int v1 = pa.v1;
                    int v2 = pa.v2;
                    if (pk == "evo_tribe_skill_zap_weakest" && SameTribe(u, caster))
                    {
                        var wk = Weakest(LivingUnits(opp));
                        if (wk != null) DealDamageToUnit(opp, p, wk, v1, u);
                        else opp?.TakeLeaderDamage(v1);
                    }
                    else if (pk == "evo_skill_zap_strongest" && u == caster)
                    {
                        var st = Strongest(LivingUnits(opp));
                        if (st != null) DealDamageToUnit(opp, p, st, v1, u);
                        else opp?.TakeLeaderDamage(v1);
                    }
                    else if (pk == "evo_tribe_skill_def_buff" && SameTribe(u, caster))
                        caster.ApplyPermBuff(0, v1);
                    else if (pk == "evo_manual_skill_next_disc" && u.evoDiscTurn != turn)
                    {
                        u.evoDiscTurn = turn;
                        p.currentMana += Mathf.Max(1, v1);
                    }
                    else if (pk == "evo_tribe_skill_next_disc" && SameTribe(u, caster) && u.evoDiscTurn != turn)
                    {
                        u.evoDiscTurn = turn;
                        string tr = u.data != null ? (u.data.tribe ?? "") : "";
                        if (!string.IsNullOrEmpty(tr))
                        {
                            p.evoNextTribeSkillDisc.TryGetValue(tr, out int cur);
                            p.evoNextTribeSkillDisc[tr] = Mathf.Max(cur, Mathf.Max(1, v1));
                        }
                    }
                    else if (pk == "evo_skill_self_atk" && u == caster)
                        u.ApplyPermBuff(v1, v2);
                }
            }
        }

        // =========================================================================
        // 3. ACTIVE SKILL PRECONDITION & EXECUTION (ALL 54 EVO_* ACTIVES)
        // =========================================================================
        public static bool CanUseEvoActive(PlayerState p, PlayerState opp, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op)
        {
            if (p == null || u == null || op == null || string.IsNullOrEmpty(op.kind)) return false;
            string k = op.kind;
            var enemies = LivingUnits(opp);
            var allies = LivingUnits(p);
            switch (k)
            {
                case "evo_fragile_multi":
                case "evo_def_to_earth_strike":
                case "evo_electric_strike_chain":
                case "evo_fire_strike_burn":
                case "evo_freeze_and_corrode":
                case "evo_blind_corrode_enemy":
                case "evo_freeze_or_shatter":
                case "evo_wounded_hunter_strike":
                case "evo_execute_below_pct":
                case "evo_execute_or_dmg":
                case "evo_poison_single_spread":
                case "evo_corrode_all_enemies":
                case "evo_aoe_skills_used_electric":
                case "evo_all_enemies_atk_damp_1t":
                case "evo_max_tribe_def_ice_aoe":
                case "evo_poison_multi":
                case "evo_root_multi":
                case "evo_lane_lock_multi":
                case "evo_hybrid_elems_corrode_2":
                case "evo_hybrid_elems_sand_burst_2":
                case "evo_sand_blast_strongest_antiheal":
                case "evo_sandstorm_aoe_blind":
                case "evo_swallow_crush":
                case "evo_abyssal_crush_weaken":
                case "evo_each_tribe_freeze_opp":
                    return enemies.Count > 0;
                case "evo_swap_enemy_stats":
                    return enemies.Exists(e => !e.IsBarrier && !e.IsAbilityImmune && !e.IsStealthed);
                case "evo_bounce_enemy_tax_1t":
                    return enemies.Exists(e => e.rootedTurns <= 0 && !e.IsAbilityImmune && !e.IsStealthed);
                case "evo_blood_pact_ice_enemy":
                    return p.currentHp > (op.self_hp > 0 ? op.self_hp : 10) && enemies.Count > 0;
                case "evo_blood_pact_leader_dmg":
                    return p.currentHp > (op.self_hp > 0 ? op.self_hp : 10);
                case "evo_swap_ally_pos_buff":
                    return u.rootedTurns <= 0 && allies.Exists(a => a != u && a.rootedTurns <= 0);
                case "evo_protect_ally_1t":
                case "evo_recall_ally_disc":
                    return allies.Exists(a => a != u);
                case "evo_revive_strongest_tribe":
                    if (V2CardMechanicsEngine.IsSelfReviveBanned(p) || !V2CardMechanicsEngine.CanAddMonsterToBoard(p)) return false;
                    if (p.graveyard == null || u.data == null) return false;
                    return p.graveyard.Exists(g => g != null && g.cardType == CardType.Monster && string.Equals(g.tribe, u.data.tribe, StringComparison.OrdinalIgnoreCase));
                case "evo_trigger_tribe_lb_multi":
                    return allies.Exists(a => a != u && SameTribe(a, u) && a.silencedTurns <= 0 && HasAnyLbPassive(a));
                case "evo_prime_tribe_skill_echo":
                    return !p.evoEchoTribePrimed;
                default:
                    return true;
            }
        }

        private static bool HasAnyLbPassive(MonsterInstance u)
        {
            var ps = GetPassives(u);
            if (ps == null) return false;
            foreach (var pa in ps)
                if (pa != null && !string.IsNullOrEmpty(pa.kind) && (pa.kind.StartsWith("lb_") || pa.kind.StartsWith("evo_lb_")))
                    return true;
            return false;
        }

        public static bool ExecuteEvoActive(PlayerState p, PlayerState opp, int casterSlot, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int targetSlot)
        {
            if (p == null || u == null || op == null || string.IsNullOrEmpty(op.kind)) return false;
            string k = op.kind;
            int v1 = op.v1;
            int v2 = op.v2;
            int pct = op.pct;
            int cnt = op.count > 0 ? op.count : (op.cnt > 0 ? op.cnt : 1);
            int dur = op.dur > 0 ? op.dur : 1;
            int bonus = p.freeSkillBonus;
            var enemies = LivingUnits(opp);
            var allies = LivingUnits(p);

            MonsterInstance PickEnemy()
            {
                if (opp != null && opp.slots != null && targetSlot >= 0 && targetSlot < opp.slots.Length)
                {
                    var em = opp.slots[targetSlot].currentMonster;
                    if (em != null && em.IsAlive && !em.IsSpy && !em.IsStealthed && !em.IsAbilityImmune) return em;
                }
                return Strongest(enemies);
            }

            MonsterInstance PickAlly(bool excludeSelf = false)
            {
                if (p.slots != null && targetSlot >= 0 && targetSlot < p.slots.Length)
                {
                    var am = p.slots[targetSlot].currentMonster;
                    if (am != null && am.IsAlive && !am.IsSpy && (!excludeSelf || am != u)) return am;
                }
                foreach (var a in allies) if (!excludeSelf || a != u) return a;
                return null;
            }

            switch (k)
            {
                case "evo_blood_pact_leader_dmg":
                {
                    int hpC = op.self_hp > 0 ? op.self_hp : 10;
                    if (p.currentHp > hpC)
                    {
                        InEvoHpPay = true;
                        p.TakeLeaderDamage(hpC);
                        InEvoHpPay = false;
                        OnHpPaid(p, opp, hpC);
                        opp?.TakeLeaderDamage(Mathf.Max(1, v1 + bonus));
                    }
                    return true;
                }
                case "evo_blood_pact_ice_enemy":
                {
                    int hpC = op.self_hp > 0 ? op.self_hp : 10;
                    if (p.currentHp > hpC)
                    {
                        InEvoHpPay = true;
                        p.TakeLeaderDamage(hpC);
                        InEvoHpPay = false;
                        OnHpPaid(p, opp, hpC);
                        var t = PickEnemy();
                        if (t != null)
                        {
                            DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                            if (t.IsAlive) ApplyStatusSimple(t, "freeze", 1, dur);
                        }
                    }
                    return true;
                }
                case "evo_def_to_earth_strike":
                {
                    int dmg = Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(u.currentDef, pct > 0 ? pct : 50) + bonus);
                    var t = PickEnemy();
                    if (t != null) DealDamageToUnit(opp, p, t, dmg, u);
                    else opp?.TakeLeaderDamage(dmg);
                    return true;
                }
                case "evo_electric_strike_chain":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        int tSl = GetSlotIndex(opp, t);
                        DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                        int sp = op.splash > 0 ? op.splash : v2;
                        if (sp > 0)
                            foreach (var adjE in AdjUnits(opp, tSl))
                                DealDamageToUnit(opp, p, adjE, sp, u, isAoe: true);
                    }
                    return true;
                }
                case "evo_fire_strike_burn":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                        if (t.IsAlive && v2 > 0) ApplyStatusSimple(t, "burn", v2, 2);
                    }
                    return true;
                }
                case "evo_fragile_multi":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        ApplyStatusSimple(t, "vulnerable", 1, dur);
                        if (v1 > 0) DealDamageToUnit(opp, p, t, v1 + bonus, u);
                    }
                    int rem = cnt - 1;
                    foreach (var eu in enemies)
                    {
                        if (rem <= 0) break;
                        if (eu == t) continue;
                        ApplyStatusSimple(eu, "vulnerable", 1, dur);
                        rem--;
                    }
                    return true;
                }
                case "evo_freeze_and_corrode":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        ApplyStatusSimple(t, "freeze", 1, dur);
                        if (v1 > 0) CorrodeUnit(t, v1);
                    }
                    return true;
                }
                case "evo_blind_corrode_enemy":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        ApplyStatusSimple(t, "blind", 1, dur);
                        if (v1 > 0) CorrodeUnit(t, v1);
                    }
                    return true;
                }
                case "evo_freeze_or_shatter":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        if (t.frozenTurns > 0)
                            DealDamageToUnit(opp, p, t, Mathf.Max(1, (v2 > 0 ? v2 : v1 * 2) + bonus), u);
                        else
                        {
                            DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                            if (t.IsAlive) ApplyStatusSimple(t, "freeze", 1, dur);
                        }
                    }
                    return true;
                }
                case "evo_swap_enemy_stats":
                {
                    var t = PickEnemy();
                    if (t != null && !t.IsBarrier)
                    {
                        int oldAtk = Mathf.Max(1, t.baseAtk + t.bonusAtk);
                        int oldDef = Mathf.Max(1, t.currentDef);
                        t.baseAtk = oldDef;
                        t.bonusAtk = 0;
                        t.baseDef = oldAtk;
                        t.currentDef = oldAtk;
                    }
                    return true;
                }
                case "evo_wounded_hunter_strike":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        bool low = t.currentDef * 100 <= t.baseDef * 50;
                        int dmg = Mathf.Max(1, (low && v2 > 0 ? v2 : v1) + bonus);
                        DealDamageToUnit(opp, p, t, dmg, u);
                    }
                    return true;
                }
                case "evo_execute_below_pct":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        int thresh = op.def_pct > 0 ? op.def_pct : (pct > 0 ? pct : 50);
                        if (t.currentDef * 100 <= t.baseDef * thresh)
                            DestroyUnitNow(opp, p, t, u);
                        else if (v1 > 0)
                            DealDamageToUnit(opp, p, t, v1 + bonus, u);
                    }
                    return true;
                }
                case "evo_execute_or_dmg":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        int thresh = op.def_pct > 0 ? op.def_pct : (pct > 0 ? pct : 35);
                        if (t.currentDef * 100 <= t.baseDef * thresh)
                            DestroyUnitNow(opp, p, t, u);
                        else
                            DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                    }
                    return true;
                }
                case "evo_bounce_enemy_tax_1t":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        int dmgB = v1 > 0 ? v1 : 4;
                        DealDamageToUnit(opp, p, t, dmgB, u);
                        if (t.IsAlive && t.rootedTurns <= 0 && !V2CardMechanicsEngine.IsUnitBounceImmune(opp, t))
                        {
                            int tSl = GetSlotIndex(opp, t);
                            CardData cd = t.data;
                            if (tSl >= 0) opp.slots[tSl].ClearSlot();
                            if (cd != null && opp != null)
                            {
                                opp.AddCardToHandWithBurnLimit(cd);
                                OnEnemyBounced(p, opp);
                            }
                        }
                    }
                    return true;
                }
                case "evo_poison_single_spread":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        int tSl = GetSlotIndex(opp, t);
                        ApplyStatusSimple(t, "poison", 1, 99);
                        if (v1 > 0) DealDamageToUnit(opp, p, t, v1 + bonus, u);
                        foreach (var adjE in AdjUnits(opp, tSl))
                            ApplyStatusSimple(adjE, "poison", 1, 99);
                    }
                    return true;
                }
                case "evo_swap_ally_pos_buff":
                {
                    var a = PickAlly(excludeSelf: true);
                    if (a != null && u.rootedTurns <= 0 && a.rootedTurns <= 0)
                    {
                        int s1 = GetSlotIndex(p, u);
                        int s2 = GetSlotIndex(p, a);
                        if (s1 >= 0 && s2 >= 0)
                        {
                            p.slots[s1].currentMonster = a;
                            p.slots[s2].currentMonster = u;
                            a.currentSlot = p.slots[s1];
                            u.currentSlot = p.slots[s2];
                            if (v1 > 0 || v2 > 0)
                            {
                                u.ApplyPermBuff(v1, v2);
                                a.ApplyPermBuff(v1, v2);
                            }
                            OnRelocate(p, opp, u);
                        }
                    }
                    return true;
                }
                case "evo_protect_ally_1t":
                {
                    var a = PickAlly(excludeSelf: true);
                    if (a != null)
                    {
                        a.evoDmgImmuneTurns = Mathf.Max(a.evoDmgImmuneTurns, dur);
                        if (v1 > 0) a.ApplyPermBuff(0, v1);
                    }
                    return true;
                }
                case "evo_trigger_tribe_lb_multi":
                {
                    int turn = CurrentTurn;
                    var t = PickAlly(excludeSelf: true);
                    var targets = new List<MonsterInstance>();
                    if (t != null && SameTribe(t, u) && HasAnyLbPassive(t) && t.evoLbTriggeredTurn != turn)
                        targets.Add(t);
                    foreach (var a in allies)
                    {
                        if (targets.Count >= cnt) break;
                        if (a != u && a != t && SameTribe(a, u) && HasAnyLbPassive(a) && a.evoLbTriggeredTurn != turn)
                            targets.Add(a);
                    }
                    foreach (var lbU in targets)
                    {
                        lbU.evoLbTriggeredTurn = turn;
                        var ps = GetPassives(lbU);
                        if (ps == null) continue;
                        foreach (var pa in ps)
                        {
                            if (pa == null) continue;
                            if (pa.kind == "evo_lb_aoe_dark_dmg")
                                foreach (var eu in LivingUnits(opp)) DealDamageToUnit(opp, p, eu, pa.v1, lbU, isAoe: true);
                            else if (pa.kind == "evo_lb_buff_tribe_allies")
                                foreach (var au in LivingUnits(p)) if (SameTribe(au, lbU)) au.ApplyPermBuff(pa.v1, pa.v2);
                            else if (pa.kind == "evo_lb_spawn_tribe_token")
                            {
                                var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(p);
                                if (emp != null)
                                    V2CardMechanicsEngine.SpawnRealCatalogMonster(p, opp, 0, false, Mathf.Max(1, pa.v1), Mathf.Max(1, pa.v2), "Undead Remnant", lbU.data != null ? (lbU.data.tribe ?? "") : "", true, emp);
                            }
                            else if (pa.kind == "lb_dmg_opp" && opp != null)
                                opp.TakeLeaderDamage(Mathf.Max(1, pa.v1));
                            else if (pa.kind == "lb_heal_leader")
                                p.HealLeader(Mathf.Max(1, pa.v1), opp);
                        }
                    }
                    return true;
                }
                case "evo_self_and_adj_def":
                {
                    u.ApplyPermBuff(0, v1);
                    foreach (var adj in AdjUnits(p, casterSlot)) adj.ApplyPermBuff(0, v1);
                    return true;
                }
                case "evo_self_taunt_dur":
                {
                    u.tauntGranted = true;
                    u.evoTauntDur = Mathf.Max(u.evoTauntDur, dur);
                    if (v1 > 0) u.ApplyPermBuff(0, v1);
                    return true;
                }
                case "evo_transfer_def_to_adj":
                {
                    int amt = Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(u.currentDef, pct > 0 ? pct : 25));
                    foreach (var adj in AdjUnits(p, casterSlot)) adj.ApplyPermBuff(0, amt);
                    return true;
                }
                case "evo_phase_out_return":
                {
                    if (u.data != null && casterSlot >= 0)
                    {
                        p.evoPhasedOut.Add(new PhasedOutEntry
                        {
                            card = u.data,
                            evoStage = u.evoStage,
                            evoProgress = u.evoProgress,
                            bonusAtk = u.bonusAtk + v1,
                            permBonusDef = u.permBonusDef + v2,
                            returnTurn = CurrentTurn + 1
                        });
                        p.slots[casterSlot].ClearSlot();
                    }
                    return true;
                }
                case "evo_silence_multi":
                {
                    int n = 0;
                    foreach (var eu in enemies)
                    {
                        if (n >= cnt) break;
                        ApplyStatusSimple(eu, "silence", 1, dur);
                        n++;
                    }
                    return true;
                }
                case "evo_root_multi":
                {
                    int n = 0;
                    foreach (var eu in enemies)
                    {
                        if (n >= cnt) break;
                        ApplyStatusSimple(eu, "root", 1, dur);
                        n++;
                    }
                    return true;
                }
                case "evo_lane_lock_multi":
                {
                    int n = 0;
                    if (opp != null && opp.laneLockedTurns != null)
                    {
                        for (int s = 0; s < 6 && n < cnt; s++)
                        {
                            if (opp.slots[s] == null || !opp.slots[s].IsOccupied)
                            {
                                opp.laneLockedTurns[s] = Mathf.Max(opp.laneLockedTurns[s], dur);
                                n++;
                            }
                        }
                    }
                    return true;
                }
                case "evo_recall_ally_disc":
                {
                    var a = PickAlly(excludeSelf: true);
                    if (a != null && a.data != null)
                    {
                        int aSl = GetSlotIndex(p, a);
                        CardData cd = a.data;
                        if (aSl >= 0) p.slots[aSl].ClearSlot();
                        p.AddCardToHandWithBurnLimit(cd);
                        int discAmt = op.disc > 0 ? op.disc : Mathf.Max(1, v1);
                        p.exactCardManaDiscounts.TryGetValue(cd, out int curD);
                        p.exactCardManaDiscounts[cd] = curD + discAmt;
                    }
                    return true;
                }
                case "evo_heal_all_tribe":
                {
                    foreach (var au in allies)
                    {
                        if (!SameTribe(au, u)) continue;
                        int healed = au.HealDef(v1);
                        if (healed > 0) OnActualHeal(p, opp, au, healed);
                        if (v2 > 0) au.ApplyPermBuff(0, v2);
                    }
                    return true;
                }
                case "evo_hybrid_elems_corrode_2":
                {
                    var elems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    foreach (var au in allies) if (au.data != null && !string.IsNullOrEmpty(au.data.element)) elems.Add(au.data.element);
                    int amt = Mathf.Max(1, elems.Count * Mathf.Max(1, v1));
                    int n = 0;
                    foreach (var eu in enemies) { if (n >= 2) break; CorrodeUnit(eu, amt); n++; }
                    return true;
                }
                case "evo_tribe_next_skill_disc":
                {
                    string tr = u.data != null ? (u.data.tribe ?? "") : "";
                    if (!string.IsNullOrEmpty(tr))
                    {
                        p.evoNextTribeSkillDisc.TryGetValue(tr, out int cur);
                        p.evoNextTribeSkillDisc[tr] = Mathf.Max(cur, Mathf.Max(1, v1));
                    }
                    return true;
                }
                case "evo_revive_strongest_tribe":
                {
                    if (!V2CardMechanicsEngine.IsSelfReviveBanned(p) && p.graveyard != null && u.data != null)
                    {
                        CardData best = null;
                        int bestIdx = -1;
                        for (int i = p.graveyard.Count - 1; i >= 0; i--)
                        {
                            var gc = p.graveyard[i];
                            if (gc != null && gc.cardType == CardType.Monster && string.Equals(gc.tribe, u.data.tribe, StringComparison.OrdinalIgnoreCase))
                            {
                                if (best == null || gc.cost > best.cost) { best = gc; bestIdx = i; }
                            }
                        }
                        var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(p);
                        if (best != null && bestIdx >= 0 && emp != null)
                        {
                            p.graveyard.RemoveAt(bestIdx);
                            var rev = V2CardMechanicsEngine.SpawnRealCatalogMonster(p, opp, best.id, haste: true,
                                fallbackAtk: best.atk, fallbackDef: best.def, fallbackName: best.name, fallbackTribe: best.tribe ?? "",
                                overrideStats: false, forcedSlot: emp);
                            if (rev != null && (v1 > 0 || v2 > 0)) rev.ApplyPermBuff(v1, v2);
                        }
                    }
                    return true;
                }
                case "evo_tribe_count_fire_opp":
                {
                    int tc = 0;
                    foreach (var au in allies) if (SameTribe(au, u)) tc++;
                    int dmg = Mathf.Max(1, tc * Mathf.Max(1, v1) + bonus);
                    var t = Strongest(enemies);
                    if (t != null) DealDamageToUnit(opp, p, t, dmg, u);
                    else opp?.TakeLeaderDamage(dmg);
                    return true;
                }
                case "evo_aoe_skills_used_electric":
                {
                    int dmg = Mathf.Max(1, v1 + p.evoSkillsExecutedTurn * Mathf.Max(1, v2) + bonus);
                    foreach (var eu in enemies) DealDamageToUnit(opp, p, eu, dmg, u, isAoe: true);
                    return true;
                }
                case "evo_equalize_weakest_def":
                {
                    var st = Strongest(allies, byDef: true);
                    var wk = Weakest(allies);
                    if (st != null && wk != null && st != wk && st.currentDef > wk.currentDef)
                    {
                        int targetD = V2CardMechanicsEngine.StrictRoundPct(st.currentDef, pct > 0 ? pct : 80);
                        if (targetD > wk.currentDef)
                        {
                            wk.baseDef = Mathf.Max(wk.baseDef, targetD);
                            wk.currentDef = targetD;
                        }
                    }
                    return true;
                }
                case "evo_all_enemies_atk_damp_1t":
                {
                    foreach (var eu in enemies) eu.evoAtkDamp1t += Mathf.Max(1, v1);
                    return true;
                }
                case "evo_tribe_evasion_1t":
                {
                    foreach (var au in allies)
                        if (SameTribe(au, u)) au.evoTempEvasion = Mathf.Max(au.evoTempEvasion, pct > 0 ? pct : v1);
                    return true;
                }
                case "evo_grave_tribe_fire_strongest":
                {
                    int gCnt = 0;
                    if (p.graveyard != null && u.data != null)
                        foreach (var gc in p.graveyard)
                            if (gc != null && gc.cardType == CardType.Monster && string.Equals(gc.tribe, u.data.tribe, StringComparison.OrdinalIgnoreCase))
                                gCnt++;
                    int dmg = Mathf.Max(1, gCnt * Mathf.Max(1, v1) + bonus);
                    var st = Strongest(enemies);
                    if (st != null) DealDamageToUnit(opp, p, st, dmg, u);
                    else opp?.TakeLeaderDamage(dmg);
                    return true;
                }
                case "evo_each_tribe_freeze_opp":
                {
                    foreach (var au in allies)
                    {
                        if (!SameTribe(au, u)) continue;
                        int sl = GetSlotIndex(p, au);
                        if (sl >= 0 && opp != null && opp.slots != null && sl < opp.slots.Length)
                        {
                            var eu = opp.slots[sl].currentMonster;
                            if (eu != null && eu.IsAlive) ApplyStatusSimple(eu, "freeze", 1, dur);
                        }
                    }
                    return true;
                }
                case "evo_max_tribe_def_ice_aoe":
                {
                    int maxD = 0;
                    foreach (var au in allies) if (SameTribe(au, u) && au.currentDef > maxD) maxD = au.currentDef;
                    if (maxD > 0)
                    {
                        int dmg = Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(maxD, pct > 0 ? pct : 35) + bonus);
                        foreach (var eu in enemies) DealDamageToUnit(opp, p, eu, dmg, u, isAoe: true);
                    }
                    return true;
                }
                case "evo_pull_weakest_to_strongest_tribe":
                {
                    var tr = new List<MonsterInstance>();
                    foreach (var au in allies) if (SameTribe(au, u)) tr.Add(au);
                    var stA = Strongest(tr);
                    var movableE = enemies.FindAll(e => e.rootedTurns <= 0);
                    var wkE = Weakest(movableE);
                    if (stA != null && wkE != null && opp != null && opp.slots != null)
                    {
                        int dst = GetSlotIndex(p, stA);
                        int src = GetSlotIndex(opp, wkE);
                        if (dst >= 0 && src >= 0 && dst != src)
                        {
                            var occ = opp.slots[dst].currentMonster;
                            if (occ == null || occ.rootedTurns <= 0)
                            {
                                opp.slots[dst].currentMonster = wkE;
                                opp.slots[src].currentMonster = occ;
                                wkE.currentSlot = opp.slots[dst];
                                if (occ != null) occ.currentSlot = opp.slots[src];
                            }
                        }
                    }
                    return true;
                }
                case "evo_poison_multi":
                {
                    int n = 0;
                    foreach (var eu in enemies)
                    {
                        if (n >= cnt) break;
                        ApplyStatusSimple(eu, "poison", 1, 99);
                        n++;
                    }
                    return true;
                }
                case "evo_prime_tribe_skill_echo":
                {
                    p.evoEchoTribePrimed = true;
                    return true;
                }
                case "evo_corrode_all_enemies":
                {
                    foreach (var eu in enemies) CorrodeUnit(eu, Mathf.Max(1, v1));
                    return true;
                }
                case "evo_light_tribe_cleanse_shield":
                {
                    foreach (var au in allies)
                    {
                        if (!SameTribe(au, u)) continue;
                        au.CleanseAllDebuffs();
                        au.ApplyPermBuff(0, Mathf.Max(1, v1));
                    }
                    return true;
                }
                case "evo_swallow_crush":
                {
                    var t = PickEnemy();
                    if (t != null && t.rootedTurns <= 0 && t.data != null && opp != null)
                    {
                        int tSl = GetSlotIndex(opp, t);
                        opp.evoPhasedOut.Add(new PhasedOutEntry
                        {
                            card = t.data,
                            evoStage = t.evoStage,
                            evoProgress = t.evoProgress,
                            bonusAtk = 0,
                            permBonusDef = 0,
                            returnTurn = CurrentTurn + Mathf.Max(1, dur),
                            crushDmg = Mathf.Max(1, v1 + bonus)
                        });
                        if (tSl >= 0) opp.slots[tSl].ClearSlot();
                    }
                    return true;
                }
                case "evo_hybrid_elems_sand_burst_2":
                {
                    var elems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    foreach (var au in allies) if (SameTribe(au, u) && au.data != null && !string.IsNullOrEmpty(au.data.element)) elems.Add(au.data.element);
                    int dmg = Mathf.Max(1, elems.Count * Mathf.Max(1, v1) + bonus);
                    int n = 0;
                    foreach (var eu in enemies) { if (n >= 2) break; DealDamageToUnit(opp, p, eu, dmg, u, isAoe: true); n++; }
                    return true;
                }
                case "evo_sand_blast_strongest_antiheal":
                {
                    var st = Strongest(enemies);
                    if (st != null)
                    {
                        DealDamageToUnit(opp, p, st, Mathf.Max(1, v1 + bonus), u);
                        if (st.IsAlive) st.antiHealTurns = Mathf.Max(st.antiHealTurns, dur);
                    }
                    return true;
                }
                case "evo_sandstorm_aoe_blind":
                {
                    int dmg = Mathf.Max(1, v1 + bonus);
                    foreach (var eu in enemies) DealDamageToUnit(opp, p, eu, dmg, u, isAoe: true);
                    var wk = Weakest(LivingUnits(opp));
                    if (wk != null) ApplyStatusSimple(wk, "blind", 1, dur);
                    return true;
                }
                case "evo_abyssal_crush_weaken":
                {
                    var t = PickEnemy();
                    if (t != null)
                    {
                        DealDamageToUnit(opp, p, t, Mathf.Max(1, v1 + bonus), u);
                        if (t.IsAlive && v2 > 0) WeakenUnitAtk(t, v2);
                    }
                    return true;
                }
                case "evo_grant_tribe_haste_double":
                {
                    foreach (var au in allies)
                    {
                        if (!SameTribe(au, u)) continue;
                        au.hasHaste = true;
                        au.canAttack = true;
                        if (au.data == null || !au.data.is_all_attack)
                            au.doubleStrike = true;
                    }
                    return true;
                }
                case "evo_temp_dmg_red_allies":
                {
                    foreach (var au in allies)
                    {
                        au.evoTempDmgRed = Mathf.Max(au.evoTempDmgRed, Mathf.Max(1, v1));
                        au.evoTempDmgRedDur = Mathf.Max(au.evoTempDmgRedDur, dur);
                    }
                    return true;
                }
                case "evo_aoe_tribe_buff":
                {
                    foreach (var au in allies)
                        if (SameTribe(au, u)) au.ApplyPermBuff(v1, v2);
                    return true;
                }
                case "evo_spawn_tribe_tokens":
                {
                    for (int i = 0; i < cnt; i++)
                    {
                        var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(p);
                        if (emp == null) break;
                        V2CardMechanicsEngine.SpawnRealCatalogMonster(p, opp, 0, haste: false,
                            fallbackAtk: Mathf.Max(1, v1), fallbackDef: Mathf.Max(1, v2),
                            fallbackName: "Colony Swarm", fallbackTribe: u.data != null ? (u.data.tribe ?? "") : "",
                            overrideStats: true, forcedSlot: emp);
                    }
                    return true;
                }
                case "evo_heal_leader_and_self":
                {
                    if (v1 > 0) p.HealLeader(v1, opp);
                    if (v2 > 0)
                    {
                        int h = u.HealDef(v2);
                        if (h > 0) OnActualHeal(p, opp, u, h);
                    }
                    return true;
                }
                case "evo_cleanse_all_tribe_heal":
                {
                    foreach (var au in allies)
                    {
                        if (!SameTribe(au, u)) continue;
                        au.CleanseAllDebuffs();
                        if (v1 > 0)
                        {
                            int h = au.HealDef(v1);
                            if (h > 0) OnActualHeal(p, opp, au, h);
                        }
                    }
                    return true;
                }
                case "evo_gain_temp_mana_draw":
                {
                    if (v1 > 0) p.currentMana += v1;
                    if (v2 > 0 && !V2CardMechanicsEngine.IsExtraDrawBanned(p))
                        for (int i = 0; i < v2; i++) p.DrawCardAndReturn();
                    return true;
                }
                case "evo_next_skill_disc":
                {
                    p.evoNextSkillDisc = Mathf.Max(p.evoNextSkillDisc, Mathf.Max(1, v1));
                    return true;
                }
                case "evo_aoe_burn_all_enemies":
                {
                    foreach (var eu in enemies)
                    {
                        if (v1 > 0) DealDamageToUnit(opp, p, eu, v1 + bonus, u, isAoe: true);
                        if (eu.IsAlive && v2 > 0) ApplyStatusSimple(eu, "burn", v2, 2);
                    }
                    return true;
                }
                case "evo_aoe_water_heal_allies":
                {
                    foreach (var eu in enemies)
                        if (v1 > 0) DealDamageToUnit(opp, p, eu, v1 + bonus, u, isAoe: true);
                    foreach (var au in allies)
                        if (v2 > 0) { int h = au.HealDef(v2); if (h > 0) OnActualHeal(p, opp, au, h); }
                    return true;
                }
                case "evo_aoe_leader_and_board_dmg":
                {
                    int dmg = Mathf.Max(1, v1 + bonus);
                    foreach (var eu in enemies) DealDamageToUnit(opp, p, eu, dmg, u, isAoe: true);
                    opp?.TakeLeaderDamage(op.leader > 0 ? op.leader : dmg);
                    return true;
                }
                default:
                    return false;
            }
        }
    }
}
