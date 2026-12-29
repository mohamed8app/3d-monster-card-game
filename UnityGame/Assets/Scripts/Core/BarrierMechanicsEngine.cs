using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Regular Barriers (120 Cards) — Dedicated Unity C# Mechanics Engine.
    /// 100% 1-to-1 parity with Arena_Lab_V2/engine/bar_mechanics.py.
    /// Covers all 112 `bar_*` passive ops across all 10 Elements with deterministic tie-breaking,
    /// once-per-turn caps, Silence checks, and Charter Laws #1-#47 compliance.
    /// </summary>
    public static class BarrierMechanicsEngine
    {
        private static int CurrentTurn => GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

        private static List<MonsterInstance> Living(PlayerState p)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null) return res;
            foreach (var s in p.slots)
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsSpy)
                    res.Add(s.currentMonster);
            return res;
        }

        private static int SlotOf(PlayerState p, MonsterInstance u)
        {
            if (u != null && u.currentSlot != null) return u.currentSlot.slotIndex;
            if (p == null || p.slots == null) return -1;
            for (int i = 0; i < p.slots.Length; i++)
                if (p.slots[i] != null && p.slots[i].currentMonster == u) return i;
            return -1;
        }

        private static MonsterInstance Strongest(List<MonsterInstance> list)
        {
            MonsterInstance best = null;
            int bestScore = -1, bestTier = -1, bestSlot = 999;
            foreach (var u in list)
            {
                int sc = u.GetEffectiveAtk(null) + u.currentDef;
                int tr = u.data != null ? u.data.tier_num : 0;
                int sl = u.currentSlot != null ? u.currentSlot.slotIndex : 99;
                if (best == null || sc > bestScore || (sc == bestScore && tr > bestTier) || (sc == bestScore && tr == bestTier && sl < bestSlot))
                {
                    best = u; bestScore = sc; bestTier = tr; bestSlot = sl;
                }
            }
            return best;
        }

        private static MonsterInstance Weakest(List<MonsterInstance> list)
        {
            MonsterInstance best = null;
            int bestDef = int.MaxValue, bestAtk = int.MaxValue, bestSlot = 999;
            foreach (var u in list)
            {
                int df = u.currentDef;
                int ak = u.GetEffectiveAtk(null);
                int sl = u.currentSlot != null ? u.currentSlot.slotIndex : 99;
                if (best == null || df < bestDef || (df == bestDef && ak < bestAtk) || (df == bestDef && ak == bestAtk && sl < bestSlot))
                {
                    best = u; bestDef = df; bestAtk = ak; bestSlot = sl;
                }
            }
            return best;
        }

        private static List<MonsterInstance> AdjAllies(PlayerState p, int slot)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null || slot < 0) return res;
            foreach (int s in new[] { slot - 1, slot + 1 })
                if (s >= 0 && s < p.slots.Length && p.slots[s] != null && p.slots[s].IsOccupied && p.slots[s].currentMonster != null && p.slots[s].currentMonster.IsAlive && !p.slots[s].currentMonster.IsSpy)
                    res.Add(p.slots[s].currentMonster);
            return res;
        }

        private static MonsterInstance OppUnit(PlayerState opp, int slot)
        {
            if (opp == null || opp.slots == null || slot < 0 || slot >= opp.slots.Length) return null;
            var s = opp.slots[slot];
            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsSpy)
                return s.currentMonster;
            return null;
        }

        private static bool HasDarkCurse(MonsterInstance u)
        {
            return u.vulnerableTurns > 0 || u.antiHealTurns > 0 || u.contagionTurns > 0 || u.silencedTurns > 0 || u.baseAtk < (u.data != null ? u.data.atk : u.baseAtk);
        }

        private static int DarkCurseCount(MonsterInstance u)
        {
            int c = 0;
            if (u.vulnerableTurns > 0) c++;
            if (u.antiHealTurns > 0) c++;
            if (u.contagionTurns > 0) c++;
            if (u.silencedTurns > 0) c++;
            if (u.data != null && u.baseAtk < u.data.atk) c++;
            return c;
        }

        private static bool HasAnyNegative(MonsterInstance u)
        {
            return u.burnTurns > 0 || u.poisonDmg > 0 || u.bleedTurns > 0 || u.contagionTurns > 0
                || u.frozenTurns > 0 || u.sleepTurns > 0 || u.silencedTurns > 0
                || u.disarmTurns > 0 || u.skillLockedTurns > 0 || u.rootedTurns > 0
                || u.blindTurns > 0 || u.vulnerableTurns > 0 || u.antiHealTurns > 0;
        }

        private static bool OnceTurn(MonsterInstance u, string tag)
        {
            if (u == null) return false;
            int t = CurrentTurn;
            if (u.barOnceTurns.TryGetValue(tag, out int prev) && prev == t) return false;
            u.barOnceTurns[tag] = t;
            return true;
        }

        private static bool IsStatusBlocked(PlayerState owner, MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return true;
            if ((u.statusImmune || u.statusImmuneTurns > 0 || HasAdjStatusImmune(owner, u)) && u.silencedTurns <= 0)
                return true;
            return false;
        }

        private static void ApplyWeaken(PlayerState owner, MonsterInstance u, int amt, int minAtk = 0)
        {
            if (u == null || u.IsBarrier || IsStatusBlocked(owner, u)) return;
            int dec = Mathf.Max(1, amt);
            u.baseAtk = Mathf.Max(minAtk, u.baseAtk - dec);
        }

        private static void ApplyStatus(PlayerState targetOwner, PlayerState srcOwner, MonsterInstance u, string fx, int dur)
        {
            if (IsStatusBlocked(targetOwner, u)) return;
            switch (fx)
            {
                case "burn": u.burnDmg = 6; u.burnTurns = Mathf.Max(u.burnTurns, dur > 0 ? dur : 2); break;
                case "poison": if (!u.IsBarrier) u.poisonDmg = 3; break;
                case "bleed": if (!u.IsBarrier) { u.bleedDmg = 5; u.bleedTurns = Mathf.Max(u.bleedTurns, dur > 0 ? dur : 3); } break;
                case "contagion": if (!u.IsBarrier) u.contagionTurns = Mathf.Max(u.contagionTurns, dur > 0 ? dur : 3); break;
                case "freeze": u.frozenTurns = Mathf.Max(u.frozenTurns, dur > 0 ? dur : 1); break;
                case "silence": u.silencedTurns = Mathf.Max(u.silencedTurns, dur > 0 ? dur : 1); break;
                case "root": u.rootedTurns = Mathf.Max(u.rootedTurns, dur > 0 ? dur : 1); break;
                case "disarm": if (!u.IsBarrier) u.disarmTurns = Mathf.Max(u.disarmTurns, dur > 0 ? dur : 1); break;
                case "skill_lock": u.skillLockedTurns = Mathf.Max(u.skillLockedTurns, dur > 0 ? dur : 1); break;
                case "blind": if (!u.IsBarrier) u.blindTurns = Mathf.Max(u.blindTurns, dur > 0 ? dur : 1); break;
                case "vulnerable": u.vulnerableTurns = Mathf.Max(u.vulnerableTurns, dur > 0 ? dur : 1); break;
                case "anti_heal": u.antiHealTurns = Mathf.Max(u.antiHealTurns, dur > 0 ? dur : 1); break;
            }
        }

        private static void DealDmg(PlayerState targetOwner, PlayerState srcOwner, MonsterInstance targetM, int dmg, MonsterInstance srcM, bool isAoe = false)
        {
            if (targetM == null || !targetM.IsAlive || dmg <= 0) return;
            int sl = SlotOf(targetOwner, targetM);
            if (CombatSystem.Instance != null && sl >= 0)
            {
                CombatSystem.Instance.DealSpellOrSkillDamage(sl, targetM, dmg, srcM, targetOwner, srcOwner, false, false, false, false, isAoe);
            }
            else
            {
                targetM.TakeDamage(dmg);
                if (!targetM.IsAlive && sl >= 0)
                    CombatSystem.Instance?.HandleMonsterDeath(targetOwner, srcOwner, sl, targetM, srcM);
            }
        }

        private static bool CleanseUnit(MonsterInstance u)
        {
            if (u == null || !HasAnyNegative(u)) return false;
            u.burnDmg = 0; u.burnTurns = 0;
            u.poisonDmg = 0;
            u.bleedDmg = 0; u.bleedTurns = 0;
            u.contagionTurns = 0;
            u.frozenTurns = 0; u.sleepTurns = 0;
            u.silencedTurns = 0; u.disarmTurns = 0; u.skillLockedTurns = 0;
            u.rootedTurns = 0; u.blindTurns = 0;
            u.vulnerableTurns = 0; u.antiHealTurns = 0;
            return true;
        }

        private static bool SameElement(MonsterInstance a, MonsterInstance b)
        {
            return a != null && b != null && a.data != null && b.data != null
                && !string.IsNullOrEmpty(a.data.element)
                && string.Equals(a.data.element, b.data.element, StringComparison.OrdinalIgnoreCase);
        }

        // =====================================================================
        // 1. ON SUMMON (Self, Ally Summon, Enemy Summon)
        // =====================================================================
        public static void OnSummon(PlayerState p, PlayerState opp, MonsterInstance u)
        {
            if (p == null || u == null || !u.IsAlive) return;
            int uSlot = SlotOf(p, u);

            if (u.silencedTurns <= 0)
            {
                foreach (var pa in EvoMechanicsEngine.GetPassives(u))
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("bar_summon_")) continue;
                    string k = pa.kind;
                    int v1 = pa.v1, dur = pa.dur > 0 ? pa.dur : 1, cnt = pa.count > 0 ? pa.count : 3;

                    switch (k)
                    {
                        case "bar_summon_adj_atk":
                            foreach (var au in AdjAllies(p, uSlot)) if (!au.IsBarrier) au.ApplyPermBuff(v1 > 0 ? v1 : 3, 0);
                            break;
                        case "bar_summon_adj_def":
                            foreach (var au in AdjAllies(p, uSlot)) au.ApplyPermBuff(0, v1 > 0 ? v1 : 3);
                            break;
                        case "bar_summon_burn_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null) ApplyStatus(opp, p, eu, "burn", 2); }
                            break;
                        case "bar_summon_burn_all_enemies":
                            foreach (var eu in Living(opp)) ApplyStatus(opp, p, eu, "burn", 2);
                            break;
                        case "bar_summon_bank_mana":
                            p.covManaBankNext += Mathf.Max(1, v1 > 0 ? v1 : 1);
                            break;
                        case "bar_summon_root_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null) ApplyStatus(opp, p, eu, "root", dur > 0 ? dur : 2); }
                            break;
                        case "bar_summon_freeze_lane_1":
                            if (opp != null && opp.slots != null && opp.laneLockedTurns != null)
                                for (int sl = 0; sl < opp.slots.Length && sl < opp.laneLockedTurns.Length; sl++)
                                    if (opp.slots[sl] != null && !opp.slots[sl].IsOccupied && opp.laneLockedTurns[sl] <= 0)
                                    { opp.laneLockedTurns[sl] = Mathf.Max(opp.laneLockedTurns[sl], dur > 0 ? dur : 2); break; }
                            break;
                        case "bar_summon_disarm_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null && !eu.IsBarrier) ApplyStatus(opp, p, eu, "disarm", dur); }
                            break;
                        case "bar_summon_weaken_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null) ApplyWeaken(opp, eu, v1 > 0 ? v1 : 3, 0); }
                            break;
                        case "bar_summon_freeze_weakest":
                            { var wk = Weakest(Living(opp)); if (wk != null) ApplyStatus(opp, p, wk, "freeze", dur); }
                            break;
                        case "bar_summon_skill_lock_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null) ApplyStatus(opp, p, eu, "skill_lock", dur); }
                            break;
                        case "bar_summon_vulnerable_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null) ApplyStatus(opp, p, eu, "vulnerable", dur); }
                            break;
                        case "bar_summon_deck_mill":
                            if (opp != null && opp.deck != null)
                                for (int mi = 0; mi < Mathf.Max(1, v1 > 0 ? v1 : 2) && opp.deck.Count > 0; mi++)
                                {
                                    var top = opp.deck[opp.deck.Count - 1]; opp.deck.RemoveAt(opp.deck.Count - 1);
                                    if (top != null) opp.graveyard?.Add(top);
                                }
                            break;
                        case "bar_summon_cleanse_heal_weakest":
                            {
                                var aff = Living(p).FindAll(HasAnyNegative);
                                var tgt = Weakest(aff);
                                if (tgt != null)
                                {
                                    if (CleanseUnit(tgt)) OnCleanse(p, opp, tgt);
                                    tgt.HealDefense(v1 > 0 ? v1 : 4);
                                }
                            }
                            break;
                        case "bar_summon_heal_leader":
                            p.HealLeader(v1 > 0 ? v1 : 6, opp);
                            break;
                        case "bar_summon_leader_sanctuary":
                            p.leaderSpellSkillImmuneTurns = Mathf.Max(p.leaderSpellSkillImmuneTurns, dur);
                            break;
                        case "bar_summon_grant_undying_strongest":
                            {
                                var cands = Living(p).FindAll(a => !a.IsBarrier && !a.barUndyingReady && !a.evoUndyingUsed);
                                var st = Strongest(cands);
                                if (st != null) st.barUndyingReady = true;
                            }
                            break;
                        case "bar_summon_grant_haste_weakest":
                            {
                                int ct = CurrentTurn;
                                var cands = Living(p).FindAll(a => a != u && !a.IsBarrier && a.summonedTurn == ct && !a.canAttack && !a.hsDidAttackTurn);
                                var wk = Weakest(cands);
                                if (wk != null) wk.canAttack = true;
                            }
                            break;
                        case "bar_summon_push_opp":
                            {
                                var eu = OppUnit(opp, uSlot);
                                if (eu != null)
                                {
                                    bool pushed = false;
                                    if (eu.rootedTurns <= 0 && opp != null && opp.slots != null)
                                    {
                                        foreach (int dst in new[] { uSlot - 1, uSlot + 1 })
                                        {
                                            if (dst >= 0 && dst < opp.slots.Length && opp.slots[dst] != null && !opp.slots[dst].IsOccupied && !opp.IsSlotLocked(dst))
                                            {
                                                opp.slots[uSlot].ClearSlot();
                                                opp.slots[dst].PlaceMonster(eu);
                                                OnRelocate(opp, p, eu);
                                                pushed = true;
                                                break;
                                            }
                                        }
                                    }
                                    if (!pushed) DealDmg(opp, p, eu, v1 > 0 ? v1 : 4, u);
                                }
                            }
                            break;
                        case "bar_summon_blind_opp":
                            { var eu = OppUnit(opp, uSlot); if (eu != null && !eu.IsBarrier) ApplyStatus(opp, p, eu, "blind", dur); }
                            break;
                        case "bar_summon_blind_dmg_top3":
                            {
                                var cands = Living(opp).FindAll(e => !e.IsBarrier);
                                cands.Sort((a, b) => (b.GetEffectiveAtk(null) + b.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(cnt, cands.Count); i++)
                                {
                                    ApplyStatus(opp, p, cands[i], "blind", dur);
                                    DealDmg(opp, p, cands[i], v1 > 0 ? v1 : 4, u, isAoe: true);
                                }
                            }
                            break;
                    }
                }
            }

            // On Ally Summon
            foreach (var b in Living(p))
            {
                if (b == u || b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                    if (pa != null && pa.kind == "bar_elem_ally_summon_zap_weakest" && SameElement(u, b))
                    {
                        var wk = Weakest(Living(opp));
                        if (wk != null) DealDmg(opp, p, wk, pa.v1 > 0 ? pa.v1 : 7, b);
                    }
            }

            // On Enemy Summon
            if (u.IsAlive && !u.IsSpy && opp != null)
            {
                foreach (var eb in Living(opp))
                {
                    if (eb.silencedTurns > 0) continue;
                    foreach (var pa in EvoMechanicsEngine.GetPassives(eb))
                        if (pa != null && pa.kind == "bar_enemy_summon_root_dmg_1x" && OnceTurn(eb, "en_sum"))
                        {
                            ApplyStatus(p, opp, u, "root", pa.dur > 0 ? pa.dur : 1);
                            if (u.IsAlive) DealDmg(p, opp, u, pa.v1 > 0 ? pa.v1 : 4, eb);
                        }
                }
            }
        }

        // =====================================================================
        // 2. TURN START & TURN END
        // =====================================================================
        public static void OnTurnStart(PlayerState p, PlayerState opp)
        {
            if (p == null) return;
            p.barManualSkillsTurn = 0;
            foreach (var au in Living(p))
                if (au.frozenTurns <= 0 && au.barFrzWkDone) au.barFrzWkDone = false;

            foreach (var b in Living(p))
            {
                if (b.silencedTurns > 0) continue;
                int bSlot = SlotOf(p, b);
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("bar_turn_start_")) continue;
                    int v1 = pa.v1, v2 = pa.v2, dur = pa.dur > 0 ? pa.dur : 1, cnt = pa.count > 0 ? pa.count : 3;
                    switch (pa.kind)
                    {
                        case "bar_turn_start_burn_opp":
                            { var eu = OppUnit(opp, bSlot); if (eu != null) ApplyStatus(opp, p, eu, "burn", 2); }
                            break;
                        case "bar_turn_start_high_def_mana":
                            if (b.baseDef > 0 && b.currentDef * 100 >= b.baseDef * (pa.pct > 0 ? pa.pct : 50))
                                p.currentMana += Mathf.Max(1, v1 > 0 ? v1 : 1);
                            break;
                        case "bar_turn_start_heal_self":
                            b.HealDefense(v1 > 0 ? v1 : 6);
                            break;
                        case "bar_turn_start_adj_def_heal":
                            foreach (var au in AdjAllies(p, bSlot)) { au.ApplyPermBuff(0, v1 > 0 ? v1 : 3); au.HealDefense(v2 > 0 ? v2 : 4); }
                            break;
                        case "bar_turn_start_heal_adj":
                            foreach (var au in AdjAllies(p, bSlot)) au.HealDefense(v1 > 0 ? v1 : 5);
                            break;
                        case "bar_turn_start_frozen_dmg_top3":
                            {
                                var frz = Living(opp).FindAll(e => e.frozenTurns > 0);
                                frz.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(cnt, frz.Count); i++) DealDmg(opp, p, frz[i], v1 > 0 ? v1 : 4, b, isAoe: true);
                            }
                            break;
                        case "bar_turn_start_frozen_opp_weaken_once":
                            {
                                var eu = OppUnit(opp, bSlot);
                                if (eu != null && eu.frozenTurns > 0 && !eu.barFrzWkDone)
                                { eu.barFrzWkDone = true; ApplyWeaken(opp, eu, v1 > 0 ? v1 : 3, 0); }
                            }
                            break;
                        case "bar_turn_start_weaken_strongest":
                            { var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier)); if (st != null) ApplyWeaken(opp, st, v1 > 0 ? v1 : 3, 1); }
                            break;
                        case "bar_turn_start_skill_lock_strongest":
                            {
                                var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier && e.data != null && e.data.active_skills != null && e.data.active_skills.Count > 0));
                                if (st != null) { ApplyStatus(opp, p, st, "skill_lock", dur); if (st.IsAlive) DealDmg(opp, p, st, v1 > 0 ? v1 : 4, b); }
                            }
                            break;
                        case "bar_turn_start_aoe_anti_heal":
                            foreach (var eu in Living(opp)) ApplyStatus(opp, p, eu, "anti_heal", dur);
                            break;
                        case "bar_turn_start_cleanse_adj":
                            foreach (var au in AdjAllies(p, bSlot)) if (CleanseUnit(au)) OnCleanse(p, opp, au);
                            break;
                        case "bar_turn_start_heal_leader":
                            p.HealLeader(v1 > 0 ? v1 : 4, opp);
                            break;
                        case "bar_turn_start_blind_top3_dmg":
                            {
                                var bl = Living(opp).FindAll(e => e.blindTurns > 0);
                                bl.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(cnt, bl.Count); i++) DealDmg(opp, p, bl[i], v1 > 0 ? v1 : 4, b, isAoe: true);
                            }
                            break;
                    }
                }
            }
        }

        public static void OnTurnEnd(PlayerState p, PlayerState opp)
        {
            if (p == null) return;
            int unspent = p.currentMana;
            foreach (var b in Living(p))
            {
                if (b.silencedTurns > 0) continue;
                int bSlot = SlotOf(p, b);
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind)) continue;
                    int v1 = pa.v1, v2 = pa.v2, cnt = pa.count > 0 ? pa.count : 3, cap = pa.cap > 0 ? pa.cap : 3;
                    switch (pa.kind)
                    {
                        case "bar_eot_burn_leader_ping":
                            {
                                var livE = Living(opp);
                                if (livE.Exists(e => e.burnTurns > 0)) opp?.TakeLeaderDamage(v1 > 0 ? v1 : 8);
                                else if (livE.Count > 0)
                                {
                                    livE.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                    ApplyStatus(opp, p, livE[0], "burn", 2);
                                }
                            }
                            break;
                        case "bar_eot_burn_extra_dmg":
                            {
                                var brn = Living(opp).FindAll(e => e.burnTurns > 0);
                                brn.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(cap, brn.Count); i++) DealDmg(opp, p, brn[i], v1 > 0 ? v1 : 4, b, isAoe: true);
                            }
                            break;
                        case "bar_unspent_mana_heal_self":
                            if (unspent >= Mathf.Max(1, v2 > 0 ? v2 : 1)) b.HealDefense(v1 > 0 ? v1 : 5);
                            break;
                        case "bar_unspent_mana_draw":
                            if (unspent >= Mathf.Max(1, v2 > 0 ? v2 : 2) && !V2CardMechanicsEngine.IsExtraDrawBanned(p)) p.DrawCardAndReturn();
                            break;
                        case "bar_eot_heal_self":
                            b.HealDefense(v1 > 0 ? v1 : 5);
                            break;
                        case "bar_eot_heal_all_and_leader":
                            foreach (var au in Living(p)) if (au.currentDef < au.baseDef) au.HealDefense(v1 > 0 ? v1 : 5);
                            p.HealLeader(v2 > 0 ? v2 : 5, opp);
                            break;
                        case "bar_eot_frozen_leader_ping":
                            if (Living(opp).Exists(e => e.frozenTurns > 0)) opp?.TakeLeaderDamage(v1 > 0 ? v1 : 3);
                            break;
                        case "bar_eot_heal_per_frozen":
                            {
                                int fc = Living(opp).FindAll(e => e.frozenTurns > 0).Count;
                                if (fc > 0) b.HealDefense(Mathf.Min(cap > 0 ? cap : 8, fc * (v1 > 0 ? v1 : 4)));
                            }
                            break;
                        case "bar_eot_aoe_per_manual_skill":
                            {
                                int used = Mathf.Min(cap > 0 ? cap : 3, p.barManualSkillsTurn);
                                if (used > 0) foreach (var eu in Living(opp)) DealDmg(opp, p, eu, used * (v1 > 0 ? v1 : 3), b, isAoe: true);
                            }
                            break;
                        case "bar_eot_dark_cursed_top3_dmg":
                            {
                                var cur = Living(opp).FindAll(HasDarkCurse);
                                cur.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(cnt, cur.Count); i++) DealDmg(opp, p, cur[i], v1 > 0 ? v1 : 3, b, isAoe: true);
                            }
                            break;
                        case "bar_eot_2dark_curses_leader_draw":
                            if (Living(opp).Exists(e => DarkCurseCount(e) >= 2))
                            {
                                opp?.TakeLeaderDamage(v1 > 0 ? v1 : 6);
                                if (!V2CardMechanicsEngine.IsExtraDrawBanned(p)) p.DrawCardAndReturn();
                            }
                            break;
                        case "bar_eot_high_hp_burn_strongest":
                            if (p.maxHp > 0 && p.currentHp * 100 >= p.maxHp * (pa.pct > 0 ? pa.pct : 70))
                            {
                                var st = Strongest(Living(opp).FindAll(e => e.burnTurns <= 0));
                                if (st != null) ApplyStatus(opp, p, st, "burn", 2);
                            }
                            break;
                        case "bar_eot_pure_board_buff_top2":
                            {
                                var allies = Living(p);
                                if (allies.Count > 0 && allies.TrueForAll(a => !HasAnyNegative(a)))
                                {
                                    var nb = allies.FindAll(a => !a.IsBarrier);
                                    nb.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                    for (int i = 0; i < Mathf.Min(2, nb.Count); i++) nb[i].ApplyPermBuff(v1 > 0 ? v1 : 2, v2 > 0 ? v2 : 2);
                                }
                            }
                            break;
                        case "bar_eot_wounded_opp_dmg":
                            { var eu = OppUnit(opp, bSlot); if (eu != null && eu.currentDef < eu.baseDef) DealDmg(opp, p, eu, v1 > 0 ? v1 : 4, b); }
                            break;
                        case "bar_eot_wounded_top2_dmg":
                            {
                                var wnd = Living(opp).FindAll(e => e.currentDef < e.baseDef);
                                wnd.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(pa.count > 0 ? pa.count : 2, wnd.Count); i++) DealDmg(opp, p, wnd[i], v1 > 0 ? v1 : 3, b, isAoe: true);
                            }
                            break;
                        case "bar_eot_blind_bleed_top3_and_buff":
                            {
                                var ts = Living(opp).FindAll(e => e.blindTurns > 0 || e.bleedTurns > 0);
                                ts.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                bool hit = false;
                                for (int i = 0; i < Mathf.Min(cnt, ts.Count); i++) { hit = true; DealDmg(opp, p, ts[i], v1 > 0 ? v1 : 4, b, isAoe: true); }
                                if (hit) { var wk = Weakest(Living(p).FindAll(a => !a.IsBarrier && SameElement(a, b))); if (wk != null) wk.ApplyPermBuff(v2 > 0 ? v2 : 2, 0); }
                            }
                            break;
                    }
                }
            }
        }

        // =====================================================================
        // 3. COMBAT RETALIATE & ON SURVIVE HIT
        // =====================================================================
        public static void OnCombatRetaliate(PlayerState defOwner, MonsterInstance defender, PlayerState attOwner, MonsterInstance attacker)
        {
            if (defender == null || defender.silencedTurns > 0 || attacker == null || !attacker.IsAlive) return;
            foreach (var pa in EvoMechanicsEngine.GetPassives(defender))
            {
                if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("bar_retaliate_")) continue;
                int v1 = pa.v1, dur = pa.dur > 0 ? pa.dur : 1;
                switch (pa.kind)
                {
                    case "bar_retaliate_burn": ApplyStatus(attOwner, defOwner, attacker, "burn", 2); break;
                    case "bar_retaliate_poison": if (!attacker.IsBarrier) ApplyStatus(attOwner, defOwner, attacker, "poison", 1); break;
                    case "bar_retaliate_root_thorns":
                        if (OnceTurn(defender, "ret_rt")) { ApplyStatus(attOwner, defOwner, attacker, "root", dur); if (attacker.IsAlive) DealDmg(attOwner, defOwner, attacker, v1 > 0 ? v1 : 4, defender); }
                        break;
                    case "bar_retaliate_weaken": ApplyWeaken(attOwner, attacker, v1 > 0 ? v1 : 2, 0); break;
                    case "bar_retaliate_flat_dmg": DealDmg(attOwner, defOwner, attacker, v1 > 0 ? v1 : 5, defender); break;
                    case "bar_retaliate_freeze_1x": if (OnceTurn(defender, "ret_frz")) ApplyStatus(attOwner, defOwner, attacker, "freeze", dur); break;
                    case "bar_retaliate_silence_1x": if (OnceTurn(defender, "ret_sil")) ApplyStatus(attOwner, defOwner, attacker, "silence", dur); break;
                    case "bar_retaliate_chain_2":
                        if (OnceTurn(defender, "ret_ch2"))
                        {
                            int dmg = v1 > 0 ? v1 : 4;
                            int aSlot = SlotOf(attOwner, attacker);
                            DealDmg(attOwner, defOwner, attacker, dmg, defender, isAoe: true);
                            foreach (var adj in AdjAllies(attOwner, aSlot)) { DealDmg(attOwner, defOwner, adj, dmg, defender, isAoe: true); break; }
                        }
                        break;
                    case "bar_retaliate_anti_heal": ApplyStatus(attOwner, defOwner, attacker, "anti_heal", dur > 0 ? dur : 2); break;
                    case "bar_retaliate_contagion_1x": if (!attacker.IsBarrier && OnceTurn(defender, "ret_cnt")) ApplyStatus(attOwner, defOwner, attacker, "contagion", dur > 0 ? dur : 3); break;
                    case "bar_retaliate_vulnerable_1x": if (OnceTurn(defender, "ret_vul")) ApplyStatus(attOwner, defOwner, attacker, "vulnerable", dur); break;
                    case "bar_retaliate_bounce_1x_match":
                        if (!defender.barBounceUsed && attacker.rootedTurns <= 0 && attacker.data != null && attacker.data.tier_num <= (pa.cap > 0 ? pa.cap : 5))
                        {
                            defender.barBounceUsed = true;
                            int aSlot = SlotOf(attOwner, attacker);
                            if (aSlot >= 0 && attOwner != null && attOwner.slots != null)
                            {
                                attOwner.slots[aSlot].ClearSlot();
                                if (!attacker.isSummonedSpawn && attacker.data.id > 0) attOwner.AddCardToHandWithBurnLimit(attacker.data);
                                OnEnemyBounce(defOwner, attOwner);
                            }
                        }
                        break;
                    case "bar_retaliate_bleed_1x": if (!attacker.IsBarrier && OnceTurn(defender, "ret_bld")) ApplyStatus(attOwner, defOwner, attacker, "bleed", dur > 0 ? dur : 3); break;
                    case "bar_retaliate_blind_weaken_1x":
                        if (OnceTurn(defender, "ret_blw"))
                        {
                            if (!attacker.IsBarrier) ApplyStatus(attOwner, defOwner, attacker, "blind", dur);
                            ApplyWeaken(attOwner, attacker, v1 > 0 ? v1 : 2, 1);
                        }
                        break;
                }
            }
        }

        public static void OnSurviveHit(PlayerState defOwner, PlayerState attOwner, MonsterInstance defender, MonsterInstance attacker, int dealt, bool isCombat)
        {
            if (dealt <= 0 || defender == null || !defender.IsAlive || defender.silencedTurns > 0) return;
            int dSlot = SlotOf(defOwner, defender);
            foreach (var pa in EvoMechanicsEngine.GetPassives(defender))
            {
                if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("bar_survive_")) continue;
                int v1 = pa.v1, dur = pa.dur > 0 ? pa.dur : 1;
                switch (pa.kind)
                {
                    case "bar_survive_hit_leader_ping": if (OnceTurn(defender, "surv_lp")) attOwner?.TakeLeaderDamage(v1 > 0 ? v1 : 5); break;
                    case "bar_survive_hit_adj_perm_def": if (OnceTurn(defender, "surv_ad")) foreach (var au in AdjAllies(defOwner, dSlot)) au.ApplyPermBuff(0, v1 > 0 ? v1 : 3); break;
                    case "bar_survive_combat_bank_mana": if (isCombat && OnceTurn(defender, "surv_bm") && defOwner != null) defOwner.covManaBankNext += Mathf.Max(1, v1 > 0 ? v1 : 1); break;
                    case "bar_survive_combat_disarm": if (isCombat && attacker != null && attacker.IsAlive && !attacker.IsBarrier && OnceTurn(defender, "surv_dis")) ApplyStatus(attOwner, defOwner, attacker, "disarm", dur); break;
                    case "bar_survive_combat_skill_lock_dmg":
                        if (isCombat && attacker != null && attacker.IsAlive && OnceTurn(defender, "surv_sl"))
                        { ApplyStatus(attOwner, defOwner, attacker, "skill_lock", dur); if (attacker.IsAlive) DealDmg(attOwner, defOwner, attacker, v1 > 0 ? v1 : 3, defender); }
                        break;
                    case "bar_survive_combat_blind_leader":
                        if (isCombat && attacker != null && attacker.IsAlive && OnceTurn(defender, "surv_bl"))
                        { if (!attacker.IsBarrier) ApplyStatus(attOwner, defOwner, attacker, "blind", dur); attOwner?.TakeLeaderDamage(v1 > 0 ? v1 : 3); }
                        break;
                }
            }
        }

        // =====================================================================
        // 4. LAST BREATH & UNIT DEATH
        // =====================================================================
        public static void OnUnitDeath(PlayerState deadOwner, PlayerState opp, MonsterInstance deadU, PlayerState killerOwner)
        {
            if (deadU == null || deadU.IsSpy) return;
            int dSlot = SlotOf(deadOwner, deadU);

            // A. Last Breath
            if (deadU.silencedTurns <= 0)
            {
                foreach (var pa in EvoMechanicsEngine.GetPassives(deadU))
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("bar_lb_")) continue;
                    int v1 = pa.v1, v2 = pa.v2, dur = pa.dur > 0 ? pa.dur : 1;
                    switch (pa.kind)
                    {
                        case "bar_lb_dmg_opp_or_leader":
                            { var eu = OppUnit(opp, dSlot); if (eu != null) DealDmg(opp, deadOwner, eu, v1 > 0 ? v1 : 8, deadU); else opp?.TakeLeaderDamage(v2 > 0 ? v2 : 5); }
                            break;
                        case "bar_lb_draw":
                            if (deadOwner != null && !V2CardMechanicsEngine.IsExtraDrawBanned(deadOwner)) deadOwner.DrawCardAndReturn();
                            break;
                        case "bar_lb_spawn_sprout":
                            if (deadOwner != null && deadOwner.slots != null && dSlot >= 0 && dSlot < deadOwner.slots.Length && !deadOwner.slots[dSlot].IsOccupied)
                            {
                                int spAtk = pa.atk > 0 ? pa.atk : 10;
                                int spDef = pa.deff > 0 ? pa.deff : 16;
                                var tokD = new CardData { id = 0, name = "Nature Sprout", cardType = CardType.Monster, card_type = "monster", element = "Nature", tribe = "Beasts", cost = 1, atk = spAtk, def = spDef };
                                var tok = new MonsterInstance(tokD, CurrentTurn) { isSummonedSpawn = true };
                                deadOwner.slots[dSlot].PlaceMonster(tok);
                            }
                            break;
                        case "bar_lb_poison_top2":
                            {
                                var cands = Living(opp).FindAll(e => !e.IsBarrier);
                                cands.Sort((a, c) => (c.GetEffectiveAtk(null) + c.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef));
                                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyStatus(opp, deadOwner, cands[i], "poison", 1);
                            }
                            break;
                        case "bar_lb_weakest_def_leader_hp":
                            { var wk = Weakest(Living(deadOwner)); if (wk != null) wk.ApplyPermBuff(0, v1 > 0 ? v1 : 6); deadOwner?.HealLeader(v2 > 0 ? v2 : 5, opp); }
                            break;
                        case "bar_lb_freeze_strongest":
                            { var st = Strongest(Living(opp)); if (st != null) ApplyStatus(opp, deadOwner, st, "freeze", dur); }
                            break;
                        case "bar_lb_chain_zap_2":
                            {
                                var cands = Living(opp);
                                cands.Sort((a, c) => a.currentDef.CompareTo(c.currentDef));
                                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) DealDmg(opp, deadOwner, cands[i], v1 > 0 ? v1 : 5, deadU, isAoe: true);
                            }
                            break;
                        case "bar_lb_vulnerable_dmg_strongest":
                            { var st = Strongest(Living(opp)); if (st != null) { ApplyStatus(opp, deadOwner, st, "vulnerable", dur); DealDmg(opp, deadOwner, st, v1 > 0 ? v1 : 4, deadU); } }
                            break;
                        case "bar_lb_heal_leader":
                            deadOwner?.HealLeader(v1 > 0 ? v1 : 10, opp);
                            break;
                        case "bar_lb_stealth_strongest":
                            { var st = Strongest(Living(deadOwner).FindAll(a => !a.IsBarrier && !a.tauntGranted)); if (st != null) { st.stealthGranted = true; st.stealthTurns = Mathf.Max(st.stealthTurns, dur); } }
                            break;
                        case "bar_lb_blind_dmg_strongest":
                            { var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier)); if (st != null) { ApplyStatus(opp, deadOwner, st, "blind", dur); if (st.IsAlive) DealDmg(opp, deadOwner, st, v1 > 0 ? v1 : 4, deadU); } }
                            break;
                    }
                }
            }

            // B. Friendly barriers watching ally death
            foreach (var b in Living(deadOwner))
            {
                if (b == deadU || b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                    if (pa != null && pa.kind == "bar_ally_death_heal_self" && OnceTurn(b, "ad_hs")) b.HealDefense(pa.v1 > 0 ? pa.v1 : 6);
            }

            // C. Opposing barriers watching enemy death
            foreach (var b in Living(opp))
            {
                if (b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null) continue;
                    if (pa.kind == "bar_enemy_burn_death_leader" && deadU.burnTurns > 0 && OnceTurn(b, "eb_dl"))
                        deadOwner?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 5);
                    else if (pa.kind == "bar_on_kill_leader_dmg" && killerOwner == opp && OnceTurn(b, "kl_ld"))
                        deadOwner?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 3);
                    else if (pa.kind == "bar_frozen_enemy_death_draw_heal" && deadU.frozenTurns > 0 && OnceTurn(b, "frz_dh"))
                    {
                        if (opp != null && !V2CardMechanicsEngine.IsExtraDrawBanned(opp)) opp.DrawCardAndReturn();
                        b.HealDefense(pa.v1 > 0 ? pa.v1 : 6);
                    }
                    else if (pa.kind == "bar_dark_cursed_death_heal_buff" && HasDarkCurse(deadU) && OnceTurn(b, "dc_dh"))
                    {
                        opp?.HealLeader(pa.v1 > 0 ? pa.v1 : 5, deadOwner);
                        var wk = Weakest(Living(opp).FindAll(a => !a.IsBarrier));
                        if (wk != null) wk.ApplyPermBuff(pa.v2 > 0 ? pa.v2 : 2, 0);
                    }
                }
            }
        }

        // =====================================================================
        // 5. EVENT HOOKS & CONTINUOUS AURAS
        // =====================================================================
        public static void OnManualSkill(PlayerState p, PlayerState opp, MonsterInstance caster)
        {
            if (p == null) return;
            p.barManualSkillsTurn++;
            foreach (var b in Living(p))
            {
                if (b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null) continue;
                    if (pa.kind == "bar_manual_skill_zap_weakest" && OnceTurn(b, "ms_zw"))
                    { var wk = Weakest(Living(opp)); if (wk != null) DealDmg(opp, p, wk, pa.v1 > 0 ? pa.v1 : 3, b); }
                    else if (pa.kind == "bar_elem_manual_skill_leader_zap" && SameElement(caster, b) && OnceTurn(b, "ems_lz"))
                        opp?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 3);
                    else if (pa.kind == "bar_first_manual_skill_temp_mana" && OnceTurn(b, "fms_tm"))
                        p.currentMana += Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 1);
                    else if (pa.kind == "bar_manual_skill_caster_atk" && caster != null && !caster.IsBarrier && OnceTurn(b, "ms_ca"))
                        caster.ApplyPermBuff(pa.v1 > 0 ? pa.v1 : 2, 0);
                    else if (pa.kind == "bar_two_manual_skills_draw" && p.barManualSkillsTurn >= 2 && OnceTurn(b, "tms_dr") && !V2CardMechanicsEngine.IsExtraDrawBanned(p))
                        p.DrawCardAndReturn();
                }
            }
        }

        public static void OnSpellCast(PlayerState p, PlayerState opp)
        {
            foreach (var b in Living(p))
            {
                if (b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null) continue;
                    if (pa.kind == "bar_on_spell_heal_self" && OnceTurn(b, "sp_hs")) b.HealDefense(pa.v1 > 0 ? pa.v1 : 5);
                    else if (pa.kind == "bar_on_spell_heal_leader" && OnceTurn(b, "sp_hl")) p?.HealLeader(pa.v1 > 0 ? pa.v1 : 3, opp);
                }
            }
        }

        public static void OnEnemyBounce(PlayerState p, PlayerState opp)
        {
            foreach (var b in Living(p))
            {
                if (b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null) continue;
                    if (pa.kind == "bar_on_bounce_heal_leader_ally" && OnceTurn(b, "bn_hl"))
                    {
                        p?.HealLeader(pa.v1 > 0 ? pa.v1 : 5, opp);
                        var wk = Weakest(Living(p).FindAll(a => a.currentDef < a.baseDef));
                        if (wk != null) wk.HealDefense(pa.v2 > 0 ? pa.v2 : 4);
                    }
                    else if (pa.kind == "bar_on_bounce_mana_lock" && OnceTurn(b, "bn_ml") && opp != null)
                        opp.lockedManaNext = Mathf.Min(3, opp.lockedManaNext + Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 1));
                    else if (pa.kind == "bar_on_bounce_leader_dmg" && OnceTurn(b, "bn_ld"))
                        opp?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 6);
                }
            }
        }

        public static void OnEvade(PlayerState defOwner, PlayerState attOwner, MonsterInstance evader, MonsterInstance attacker)
        {
            foreach (var b in Living(defOwner))
            {
                if (b.silencedTurns > 0) continue;
                foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                {
                    if (pa == null) continue;
                    if (pa.kind == "bar_on_evade_dmg_attacker" && attacker != null && attacker.IsAlive && OnceTurn(b, "ev_da"))
                        DealDmg(attOwner, defOwner, attacker, pa.v1 > 0 ? pa.v1 : 4, b);
                    else if (pa.kind == "bar_on_evade_buff_and_leader" && OnceTurn(b, "ev_bl"))
                    {
                        if (evader != null && !evader.IsBarrier) evader.ApplyPermBuff(pa.v1 > 0 ? pa.v1 : 3, 0);
                        attOwner?.TakeLeaderDamage(pa.v2 > 0 ? pa.v2 : 4);
                    }
                }
            }
        }

        public static void OnRelocate(PlayerState p, PlayerState opp, MonsterInstance moved)
        {
            if (moved == null || !moved.IsAlive || moved.IsBarrier) return;
            foreach (var b in Living(p))
                if (b.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                        if (pa != null && pa.kind == "bar_on_relocate_atk_buff" && OnceTurn(b, "rel_ab"))
                            moved.ApplyPermBuff(pa.v1 > 0 ? pa.v1 : 3, 0);
        }

        public static void OnCleanse(PlayerState p, PlayerState opp, MonsterInstance cleansed)
        {
            foreach (var b in Living(p))
                if (b.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                        if (pa != null && pa.kind == "bar_on_cleanse_dmg_strongest" && OnceTurn(b, "cln_ds"))
                        { var st = Strongest(Living(opp)); if (st != null) DealDmg(opp, p, st, pa.v1 > 0 ? pa.v1 : 4, b); }
        }

        public static void OnActualHeal(PlayerState p, int healed)
        {
            if (healed <= 0) return;
            foreach (var b in Living(p))
                if (b.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                        if (pa != null && pa.kind == "bar_on_heal_weakest_atk" && OnceTurn(b, "hl_wa"))
                        { var wk = Weakest(Living(p).FindAll(a => !a.IsBarrier)); if (wk != null) wk.ApplyPermBuff(pa.v1 > 0 ? pa.v1 : 2, 0); }
        }

        public static void OnHitLeader(PlayerState p)
        {
            if (p == null || V2CardMechanicsEngine.IsExtraDrawBanned(p)) return;
            foreach (var b in Living(p))
                if (b.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                        if (pa != null && pa.kind == "bar_on_hit_leader_draw" && OnceTurn(b, "hl_dr"))
                            p.DrawCardAndReturn();
        }

        public static void OnHpPaid(PlayerState p, PlayerState opp, int amt)
        {
            if (amt <= 0) return;
            foreach (var b in Living(p))
                if (b.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(b))
                        if (pa != null && pa.kind == "bar_on_hp_paid_dmg_strongest" && OnceTurn(b, "hp_ds"))
                        { var st = Strongest(Living(opp)); if (st != null) DealDmg(opp, p, st, pa.v1 > 0 ? pa.v1 : 4, b); }
        }

        public static int GetAtkMod(PlayerState owner, PlayerState opp, MonsterInstance u)
        {
            int mod = 0, sl = SlotOf(owner, u);
            if (u != null && !u.IsBarrier)
                foreach (var au in AdjAllies(owner, sl))
                    if (au.silencedTurns <= 0)
                        foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                            if (pa != null && pa.kind == "bar_adj_atk_aura") mod += pa.v1 > 0 ? pa.v1 : 4;
            var eu = OppUnit(opp, sl);
            if (eu != null && eu.silencedTurns <= 0)
                foreach (var pa in EvoMechanicsEngine.GetPassives(eu))
                    if (pa != null && pa.kind == "bar_opp_weaken_aura") mod -= pa.v1 > 0 ? pa.v1 : 4;
            return mod;
        }

        public static int GetDmgReduce(PlayerState owner, MonsterInstance u)
        {
            int red = 0, sl = SlotOf(owner, u);
            foreach (var au in AdjAllies(owner, sl))
                if (au.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                        if (pa != null && pa.kind == "bar_adj_dmg_reduce_aura") red += pa.v1 > 0 ? pa.v1 : 2;
            return red;
        }

        public static int GetEvasionBonus(PlayerState owner, MonsterInstance u)
        {
            if (u == null || u.IsBarrier) return 0;
            int ev = 0, sl = SlotOf(owner, u);
            foreach (var au in AdjAllies(owner, sl))
                if (au.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                        if (pa != null && pa.kind == "bar_adj_evasion_aura") ev += pa.pct > 0 ? pa.pct : 15;
            return ev;
        }

        public static int GetBypassPct(PlayerState owner, MonsterInstance u)
        {
            if (u == null || u.IsBarrier) return 0;
            int bp = 0, sl = SlotOf(owner, u);
            foreach (var au in AdjAllies(owner, sl))
                if (au.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                        if (pa != null && pa.kind == "bar_adj_bypass_aura") bp = Mathf.Max(bp, pa.pct > 0 ? pa.pct : 35);
            return bp;
        }

        public static bool HasAdjStatusImmune(PlayerState owner, MonsterInstance u)
        {
            int sl = SlotOf(owner, u);
            foreach (var au in AdjAllies(owner, sl))
                if (au.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                        if (pa != null && pa.kind == "bar_adj_status_immune_aura") return true;
            return false;
        }

        public static bool CheckUndyingSave(MonsterInstance u)
        {
            if (u == null || u.silencedTurns > 0 || !u.barUndyingReady) return false;
            u.barUndyingReady = false;
            return true;
        }

        public static int TryAdjGuard50(PlayerState owner, PlayerState opp, MonsterInstance victim, int amt)
        {
            if (amt < 2 || victim == null || victim.IsBarrier) return amt;
            int sl = SlotOf(owner, victim);
            foreach (var au in AdjAllies(owner, sl))
                if (au.silencedTurns <= 0)
                    foreach (var pa in EvoMechanicsEngine.GetPassives(au))
                        if (pa != null && pa.kind == "bar_adj_guard_50_1x" && OnceTurn(au, "adj_g50"))
                        {
                            int half = amt / 2;
                            au.currentDef = Mathf.Max(0, au.currentDef - half);
                            if (!au.IsAlive) CombatSystem.Instance?.HandleMonsterDeath(owner, opp, SlotOf(owner, au), au, null);
                            return amt - half;
                        }
            return amt;
        }
    }
}
