using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Regular Monsters (Element-Path &amp; Tribe-Path) — Dedicated Unity C# Mechanics Engine.
    /// 100% 1-to-1 parity with Arena_Lab_V2/engine/mon_mechanics.py.
    /// Currently covers:
    ///   - Fire Element-Path (30 Cards: Stages 1-3, T1-T7) — all `mon_f_*` passive &amp; active ops.
    /// </summary>
    public static class MonsterMechanicsEngine
    {
        private static int CurrentTurn => GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

        private static List<MonsterInstance> Living(PlayerState p)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null) return res;
            foreach (var s in p.slots)
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsSpy && s.currentMonster.cocoonTurns <= 0)
                    res.Add(s.currentMonster);
            return res;
        }

        private static List<MonsterInstance> LivingInclCocoon(PlayerState p)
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

        private static List<MonsterInstance> SortStrongest(List<MonsterInstance> list)
        {
            var copy = new List<MonsterInstance>(list);
            copy.Sort((a, b) =>
            {
                int sa = a.GetEffectiveAtk(null) + a.currentDef;
                int sb = b.GetEffectiveAtk(null) + b.currentDef;
                if (sa != sb) return sb.CompareTo(sa);
                int ta = a.data != null ? a.data.tier_num : 0;
                int tb = b.data != null ? b.data.tier_num : 0;
                if (ta != tb) return tb.CompareTo(ta);
                int sla = a.currentSlot != null ? a.currentSlot.slotIndex : 99;
                int slb = b.currentSlot != null ? b.currentSlot.slotIndex : 99;
                return sla.CompareTo(slb);
            });
            return copy;
        }

        private static List<MonsterInstance> AdjUnits(PlayerState p, int slot)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null || slot < 0) return res;
            foreach (int s in new[] { slot - 1, slot + 1 })
                if (s >= 0 && s < p.slots.Length && p.slots[s] != null && p.slots[s].IsOccupied && p.slots[s].currentMonster != null && p.slots[s].currentMonster.IsAlive && !p.slots[s].currentMonster.IsSpy && p.slots[s].currentMonster.cocoonTurns <= 0)
                    res.Add(p.slots[s].currentMonster);
            return res;
        }

        private static MonsterInstance OppUnit(PlayerState opp, int slot)
        {
            if (opp == null || opp.slots == null || slot < 0 || slot >= opp.slots.Length) return null;
            var s = opp.slots[slot];
            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsSpy && s.currentMonster.cocoonTurns <= 0)
                return s.currentMonster;
            return null;
        }

        private static bool IsFire(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Fire", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsWater(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Water", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsNature(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Nature", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsEarth(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Earth", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsIce(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Ice", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsInsect(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.tribe, "Insects", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsImpaired(MonsterInstance u)
        {
            return u != null && (u.frozenTurns > 0 || u.disarmTurns > 0 || u.sleepTurns > 0 || u.skillLockedTurns > 0);
        }

        private static bool IsIceTriggerImpaired(MonsterInstance u)
        {
            return u != null && (u.frozenTurns > 0 || u.disarmTurns > 0 || u.sleepTurns > 0);
        }

        public static bool HasAdjStatusImmune(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null) return false;
            foreach (var adj in AdjUnits(owner, SlotOf(owner, u)))
            {
                if (adj.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (aops?.passives != null && aops.passives.Exists(p => p != null && (p.kind == "mon_w_650_brood_shell" || p.kind == "mon_i_948_sanctum_frost_aura")))
                    return true;
            }
            return false;
        }

        private static bool IsUnitStatusImmune(PlayerState owner, MonsterInstance u)
        {
            if (u == null) return true;
            return u.statusImmune || u.statusImmuneTurns > 0 || HasAdjStatusImmune(owner, u);
        }

        private static bool IsIceArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Ice", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsElectric(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Electric", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsElectricArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Electric", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsDark(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Dark", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsDarkArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Dark", StringComparison.OrdinalIgnoreCase);
        }

        private static int DarkCurseCount(MonsterInstance u)
        {
            if (u == null) return 0;
            return (u.vulnerableTurns > 0 ? 1 : 0)
                 + (u.antiHealTurns > 0 ? 1 : 0)
                 + (u.contagionTurns > 0 ? 1 : 0)
                 + (u.weakenedTurns > 0 ? 1 : 0)
                 + (u.silencedTurns > 0 ? 1 : 0);
        }

        private static bool HasDarkCurse(MonsterInstance u) => DarkCurseCount(u) > 0;

        private static void ApplyVulnerable(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.vulnerableTurns = Mathf.Max(t.vulnerableTurns, dur > 0 ? dur : 1);
        }

        private static bool IsSand(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Sand", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsSandArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Sand", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsWounded(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.currentDef < u.baseDef;
        }

        private static void ApplyBleed(PlayerState targetOwner, MonsterInstance t, int dur = 3)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || IsUnitStatusImmune(targetOwner, t)) return;
            t.bleedDmg = 5;
            t.bleedTurns = Mathf.Max(t.bleedTurns, dur > 0 ? dur : 3);
        }

        private static void ApplyAntiHeal(PlayerState targetOwner, MonsterInstance t, int dur = 2)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.antiHealTurns = Mathf.Max(t.antiHealTurns, dur > 0 ? dur : 2);
        }

        private static void DeckMill(PlayerState opp, int cnt = 1)
        {
            if (opp == null || opp.deck == null) return;
            for (int i = 0; i < Mathf.Max(1, cnt) && opp.deck.Count > 0; i++)
            {
                var top = opp.deck[opp.deck.Count - 1];
                opp.deck.RemoveAt(opp.deck.Count - 1);
                if (top != null) opp.graveyard?.Add(top);
            }
        }

        private static MonsterInstance LowestDefRatioAlly(PlayerState p)
        {
            MonsterInstance best = null;
            float bestRatio = 999f;
            int bestDef = int.MaxValue, bestSlot = 999;
            foreach (var u in Living(p))
            {
                float r = (float)u.currentDef / Mathf.Max(1, u.baseDef);
                int sl = SlotOf(p, u);
                if (best == null || r < bestRatio - 0.0001f || (Mathf.Abs(r - bestRatio) <= 0.0001f && (u.currentDef < bestDef || (u.currentDef == bestDef && sl < bestSlot))))
                {
                    best = u; bestRatio = r; bestDef = u.currentDef; bestSlot = sl;
                }
            }
            return best;
        }

        public static void OnHpPaid(PlayerState player, PlayerState opponent, int amt)
        {
            if (player == null || amt <= 0) return;
            foreach (var au in Living(player))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind ?? "";
                    if (k == "mon_d_1093_nightmare_blood_tithe" && OnceTurn(au, "1093_tithe"))
                    {
                        var others = Living(player).FindAll(x => x != au);
                        var dkO = others.FindAll(IsDark);
                        var tgt = dkO.Count > 0 ? Strongest(dkO) : Strongest(others);
                        if (tgt != null) tgt.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        var low = LowestDefRatioAlly(player);
                        if (low != null) RestoreDefWithHooks(player, low, pa.v1 > 0 ? pa.v1 : 2);
                    }
                    else if (k == "mon_d_1117_pain_fueled_might" && OnceTurn(au, "1117_pain"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                    }
                    else if (k == "mon_d_1099_obsidian_blood_vessel" && OnceTurn(au, "1099_vessel"))
                    {
                        var low = LowestDefRatioAlly(player);
                        if (low != null) RestoreDefWithHooks(player, low, pa.v1 > 0 ? pa.v1 : 4);
                        var others = Living(player).FindAll(x => x != au);
                        var dkO = others.FindAll(IsDark);
                        var tgt = dkO.Count > 0 ? Strongest(dkO) : Strongest(others);
                        if (tgt != null)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v2 > 0 ? pa.v2 : 2, Mathf.Max(0, cap - tgt.mon1099Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1099Buffed += add; }
                        }
                    }
                    else if (k == "mon_d_1159_throne_paid_blood" && OnceTurn(au, "1159_throne"))
                    {
                        opponent?.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                        int cap = pa.cap > 0 ? pa.cap : 9;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                    }
                }
            }
        }

        private static bool PayCommanderHp(PlayerState player, PlayerState opponent, int amt)
        {
            if (player == null || amt <= 0 || player.currentHp <= amt) return false;
            player.currentHp -= amt;
            BarrierMechanicsEngine.OnHpPaid(player, opponent, amt);
            OnHpPaid(player, opponent, amt);
            return true;
        }

        private static bool IsLight(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Light", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsLightArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Light", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsPureUnit(MonsterInstance u)
        {
            if (u == null) return false;
            return !(u.burnTurns > 0 || u.poisonDmg > 0 || u.bleedTurns > 0 || u.contagionTurns > 0
                  || u.frozenTurns > 0 || u.silencedTurns > 0 || u.rootedTurns > 0 || u.weakenedTurns > 0
                  || u.sleepTurns > 0 || u.antiHealTurns > 0 || u.blindTurns > 0 || u.berserkTurns > 0
                  || u.disarmTurns > 0 || u.skillLockedTurns > 0 || u.vulnerableTurns > 0);
        }

        private static bool AllAlliesPure(PlayerState p)
        {
            var liv = Living(p);
            return liv.Count > 0 && liv.TrueForAll(IsPureUnit);
        }

        private static bool HpGe70(PlayerState p)
        {
            return p != null && p.currentHp * 10 >= p.maxHp * 7;
        }

        private static void ApplyBlind(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.blindTurns = Mathf.Max(t.blindTurns, dur > 0 ? dur : 1);
        }

        public static void OnCleanse(PlayerState player, PlayerState opponent, MonsterInstance cleansed)
        {
            if (player == null) return;
            BarrierMechanicsEngine.OnCleanse(player, opponent, cleansed);
            foreach (var au in Living(player))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_l_1189_redeemed_gargoyle_grace" && OnceTurn(au, "1189_grace"))
                    {
                        var others = Living(player).FindAll(x => x != au);
                        var ltO = others.FindAll(IsLight);
                        var tgt = ltO.Count > 0 ? Strongest(ltO) : Strongest(others);
                        if (tgt != null) tgt.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (pa.kind == "mon_l_1208_sun_druid_purification" && OnceTurn(au, "1208_puri"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                        var wk = Weakest(Living(opponent));
                        if (wk != null) DamageUnit(opponent, player, wk, pa.v2 > 0 ? pa.v2 : 3, au);
                    }
                }
            }
        }

        private static bool CleanseOneWithHooks(PlayerState player, PlayerState opponent, MonsterInstance target)
        {
            if (target == null || !target.IsAlive) return false;
            if (CleanseOneNegative(target))
            {
                OnCleanse(player, opponent, target);
                return true;
            }
            return false;
        }

        private static bool IsAir(MonsterInstance u)
        {
            return u != null && u.data != null && string.Equals(u.data.element, "Air", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsAirArenaActive()
        {
            var gm = GameManager.Instance;
            return gm != null && gm.activeEnvironment != null && string.Equals(gm.activeEnvironment.element, "Air", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsEmptyLane(PlayerState p, int sl)
        {
            return p != null && p.slots != null && sl >= 0 && sl < p.slots.Length && p.slots[sl] != null && !p.slots[sl].IsOccupied && !p.IsSlotLocked(sl);
        }

        private static int EmptyLaneCount(PlayerState p)
        {
            if (p == null || p.slots == null) return 0;
            int c = 0;
            for (int sl = 0; sl < p.slots.Length; sl++) if (p.slots[sl] != null && !p.slots[sl].IsOccupied) c++;
            return c;
        }

        private static bool OppLaneEmpty(PlayerState opp, int sl)
        {
            return opp != null && opp.slots != null && sl >= 0 && sl < opp.slots.Length && opp.slots[sl] != null && !opp.slots[sl].IsOccupied;
        }

        public static void OnRelocate(PlayerState side, PlayerState opp, MonsterInstance moved)
        {
            if (side == null || moved == null || !moved.IsAlive) return;
            moved.monRelocatedTurn = CurrentTurn;
            side.monRelocatesTurn++;
            BarrierMechanicsEngine.OnRelocate(side, opp, moved);
            foreach (var au in Living(side))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind ?? "";
                    if (k == "mon_a_1319_open_lane_sting" && au == moved && OnceTurn(au, "1319_sting"))
                    {
                        au.tempTurnAtk += pa.atk > 0 ? pa.atk : 4;
                        opp?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (k == "mon_a_1302_runic_tailwind" && OnceTurn(au, "1302_tail"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                        var wk = Weakest(Living(opp));
                        if (wk != null) DamageUnit(opp, side, wk, pa.v2 > 0 ? pa.v2 : 2, au);
                    }
                    else if (k == "mon_a_1299_codex_wind_currents" && OnceTurn(au, "1299_codex"))
                    {
                        HealLeader(side, pa.hp > 0 ? pa.hp : 3);
                        if (moved.IsAlive)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - moved.mon1299Buffed));
                            if (add > 0) { moved.baseAtk += add; moved.mon1299Buffed += add; }
                            ApplyTempDef(moved, pa.v2 > 0 ? pa.v2 : 3);
                        }
                    }
                }
            }
            if (opp != null)
            {
                foreach (var eu in Living(opp))
                {
                    if (eu.silencedTurns > 0) continue;
                    var eops = V2CardMechanicsEngine.GetMonsterOps(eu);
                    if (eops?.passives == null) continue;
                    foreach (var pa in eops.passives)
                    {
                        if (pa != null && pa.kind == "mon_a_1369_slipstream_web_sting" && OnceTurn(eu, "1369_web") && moved.IsAlive)
                        {
                            DamageUnit(side, opp, moved, pa.v1 > 0 ? pa.v1 : 5, eu);
                            if (moved.IsAlive && !IsUnitStatusImmune(side, moved)) ApplyWeaken(moved, pa.v2 > 0 ? pa.v2 : 3);
                        }
                    }
                }
            }
        }

        private static bool RelocateUnitTo(PlayerState side, PlayerState opp, MonsterInstance u, int dst)
        {
            if (side == null || u == null || !u.IsAlive || u.rootedTurns > 0 || !IsEmptyLane(side, dst)) return false;
            int src = SlotOf(side, u);
            if (src < 0 || src == dst) return false;
            side.slots[src].ClearSlot();
            side.slots[dst].PlaceMonster(u);
            OnRelocate(side, opp, u);
            return true;
        }

        private static bool SwapTwoUnits(PlayerState side, PlayerState opp, MonsterInstance a, MonsterInstance b)
        {
            if (side == null || a == null || b == null || a == b || !a.IsAlive || !b.IsAlive || a.rootedTurns > 0 || b.rootedTurns > 0) return false;
            int sa = SlotOf(side, a), sb = SlotOf(side, b);
            if (sa < 0 || sb < 0) return false;
            side.slots[sa].ClearSlot(); side.slots[sb].ClearSlot();
            side.slots[sa].PlaceMonster(b); side.slots[sb].PlaceMonster(a);
            var first = sa < sb ? a : b;
            var second = sa < sb ? b : a;
            OnRelocate(side, opp, first);
            if (second.IsAlive) OnRelocate(side, opp, second);
            return true;
        }

        private static bool PushAdjLeftFirst(PlayerState targetSide, PlayerState otherSide, MonsterInstance t)
        {
            if (t == null || !t.IsAlive || t.rootedTurns > 0) return false;
            int sl = SlotOf(targetSide, t);
            foreach (int dst in new[] { sl - 1, sl + 1 })
                if (IsEmptyLane(targetSide, dst)) return RelocateUnitTo(targetSide, otherSide, t, dst);
            return false;
        }

        public static int GetEvasionBonus(PlayerState owner, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.IsBarrier) return 0;
            int bon = u.monTempEv;
            if (u.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives != null)
                    foreach (var pa in ops.passives)
                        if (pa != null && (pa.kind == "mon_a_1368_wind_empress_bulwark" || pa.kind == "mon_a_1353_immortal_mist_citadel"))
                            bon += pa.ev > 0 ? pa.ev : 25;
            }
            foreach (var adj in AdjUnits(owner, SlotOf(owner, u)))
            {
                if (adj.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "mon_a_1352_evasive_void_maze")) { bon += 10; break; }
            }
            bon += TribeMechanicsEngine.GetEvasionBonus(owner, u);
            return bon;
        }

        public static void OnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (defSide == null || evader == null || !evader.IsAlive) return;
            foreach (var au in Living(defSide))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind ?? "";
                    if (k == "mon_a_1338_whirlwind_mischief" && au == evader && OnceTurn(au, "1338_ev"))
                    {
                        au.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (k == "mon_a_1316_spectral_wind_gallop" && OnceTurn(au, "1316_ev"))
                    {
                        ApplyTempDef(evader, pa.v1 > 0 ? pa.v1 : 3);
                        atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else if (k == "mon_a_1352_evasive_void_maze" && OnceTurn(au, "1352_ev"))
                    {
                        RestoreDefWithHooks(defSide, au, pa.v1 > 0 ? pa.v1 : 4);
                        HealLeader(defSide, pa.hp > 0 ? pa.hp : 3);
                    }
                }
            }
            TribeMechanicsEngine.OnEvade(defSide, atkSide, evader, attacker);
        }

        public static void OnHitLeader(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker)
        {
            if (atkSide == null || attacker == null || !attacker.IsAlive || attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind ?? "";
                if (k == "mon_a_1301_wind_gate_dive" && OnceTurn(attacker, "1301_hl"))
                {
                    ApplyTempDef(attacker, pa.v1 > 0 ? pa.v1 : 3);
                    var wk = Weakest(Living(defSide));
                    if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v2 > 0 ? pa.v2 : 3, attacker);
                }
                else if (k == "mon_a_1288_raptor_high_dive" && OnceTurn(attacker, "1288_hl"))
                {
                    ApplyTempDef(attacker, pa.v2 > 0 ? pa.v2 : 2);
                }
                else if (k == "mon_a_1334_open_channel_breach" && OnceTurn(attacker, "1334_hl"))
                {
                    int cap = pa.cap > 0 ? pa.cap : 6;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - attacker.monTotalBuff));
                    if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "mon_a_1323_open_lane_momentum" && OnceTurn(attacker, "1323_hl"))
                {
                    int cap = pa.cap > 0 ? pa.cap : 9;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - attacker.monTotalBuff));
                    if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                    RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                }
            }
            TribeMechanicsEngine.OnHitLeader(atkSide, defSide, attacker);
        }

        private static bool HasActiveSkill(MonsterInstance u)
        {
            return u != null && u.actives != null && u.actives.Count > 0;
        }

        private static bool IsSilencedOrLocked(MonsterInstance u)
        {
            return u != null && (u.silencedTurns > 0 || u.skillLockedTurns > 0);
        }

        private static void ApplySilence(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.silencedTurns = Mathf.Max(t.silencedTurns, dur);
        }

        private static void ApplyRoot(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.rootedTurns = Mathf.Max(t.rootedTurns, dur);
        }

        public static bool Has774Discount(PlayerState p)
        {
            if (p == null) return false;
            foreach (var au in Living(p))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives != null && ops.passives.Exists(pa => pa != null && pa.kind == "mon_el_774_star_spark_discount"))
                    return true;
            }
            return false;
        }

        public static void OnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null) return;
            player.monManualSkillsTurn++;
            if (IsElectric(caster)) player.mon774DiscUsed = true;
            int cnt = player.monManualSkillsTurn;
            int curT = CurrentTurn;

            foreach (var au in Living(player))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind ?? "";
                    if (k == "mon_el_774_astral_conduit" && OnceTurn(au, "774_conduit"))
                    {
                        var wk = Weakest(Living(player).FindAll(x => x != au));
                        if (wk != null) ApplyTempDef(wk, pa.v1 > 0 ? pa.v1 : 3);
                        HealLeader(player, pa.hp > 0 ? pa.hp : 2);
                    }
                    else if (k == "mon_el_777_storm_pack_relay" && cnt >= 2 && OnceTurn(au, "777_relay"))
                    {
                        if (caster != null && caster.IsAlive) caster.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, au);
                    }
                    else if (k == "mon_el_813_cursed_static_drain" && cnt >= 2 && OnceTurn(au, "813_drain"))
                    {
                        var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                        var st = Strongest(valid);
                        if (st != null) ApplyWeaken(st, pa.v1 > 0 ? pa.v1 : 3);
                        opponent?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (k == "mon_el_855_overlord_voltage_surge")
                    {
                        if (au.mon855ProcT != curT) { au.mon855ProcT = curT; au.mon855ProcsTurn = 0; }
                        if (au.mon855ProcsTurn < (pa.cap > 0 ? pa.cap : 3))
                        {
                            au.mon855ProcsTurn++;
                            au.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 3, au);
                        }
                    }
                    else if (k == "mon_el_855_archdemon_dual_arc" && cnt >= 2)
                    {
                        au.doubleStrike = true;
                    }
                    else if (k == "mon_el_870_twin_blade_resonance")
                    {
                        if (au.mon870ProcT != curT) { au.mon870ProcT = curT; au.mon870ProcsTurn = 0; }
                        if (au.mon870ProcsTurn < (pa.cap > 0 ? pa.cap : 3))
                        {
                            au.mon870ProcsTurn++;
                            foreach (var ally in Living(player))
                                if (ally != au && IsElectric(ally)) ally.tempTurnAtk += pa.atk > 0 ? pa.atk : 1;
                            HealLeader(player, pa.hp > 0 ? pa.hp : 2);
                        }
                    }
                }
            }
            TribeMechanicsEngine.OnManualSkillPre(player, opponent, caster);
        }

        private static MonsterInstance SpawnIceToken(PlayerState p, string name, int atk, int def)
        {
            if (p == null || p.slots == null) return null;
            for (int sl = 0; sl < p.slots.Length; sl++)
            {
                if (p.slots[sl] != null && !p.slots[sl].IsOccupied && !p.IsSlotLocked(sl))
                {
                    var tokD = new CardData { id = 0, name = name, cardType = CardType.Monster, card_type = "monster", element = "Ice", tribe = "Insects", cost = 1, atk = atk, def = def };
                    var tok = new MonsterInstance(tokD, CurrentTurn) { isSummonedSpawn = true };
                    p.slots[sl].PlaceMonster(tok);
                    return tok;
                }
            }
            return null;
        }

        private static void OnFreezeShatter(PlayerState side)
        {
            if (side == null) return;
            foreach (var au in Living(side))
            {
                if (au.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa != null && pa.kind == "mon_i_948_shatterlight_blessing" && OnceTurn(au, "948_shatterlight"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0)
                        {
                            var others = Living(side).FindAll(x => x != au);
                            var iceO = others.FindAll(IsIce);
                            var tgt = iceO.Count > 0 ? Strongest(iceO) : Strongest(others);
                            if (tgt != null)
                            {
                                tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add;
                                au.monTotalBuff += add;
                            }
                        }
                    }
                }
            }
        }

        private static bool ShatterFreeze(PlayerState side, MonsterInstance tgt)
        {
            if (tgt != null && tgt.frozenTurns > 0)
            {
                tgt.frozenTurns = 0;
                tgt.monWasImpairedDeath = true;
                OnFreezeShatter(side);
                return true;
            }
            return false;
        }

        private static void ApplySleep(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.sleepTurns = Mathf.Max(t.sleepTurns, dur);
        }

        private static void ApplyDisarm(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.disarmTurns = Mathf.Max(t.disarmTurns, dur);
        }

        private static void ApplySkillLock(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.skillLockedTurns = Mathf.Max(t.skillLockedTurns, dur);
        }

        private static void ApplyFreeze(PlayerState targetOwner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(targetOwner, t)) return;
            t.frozenTurns = Mathf.Max(t.frozenTurns, dur);
        }

        private static bool IsWeakened(MonsterInstance u)
        {
            return u != null && (u.weakenedTurns > 0 || (u.data != null && u.baseAtk < u.data.atk));
        }

        private static bool HasFrozenLane(PlayerState p)
        {
            if (p == null || p.laneLockedTurns == null) return false;
            for (int i = 0; i < p.laneLockedTurns.Length; i++) if (p.laneLockedTurns[i] > 0) return true;
            return false;
        }

        private static int CountFrozenLanes(PlayerState p)
        {
            if (p == null || p.laneLockedTurns == null) return 0;
            int c = 0;
            for (int i = 0; i < p.laneLockedTurns.Length; i++) if (p.laneLockedTurns[i] > 0) c++;
            return c;
        }

        private static bool LockLeftmostEmptyLane(PlayerState opp, int dur = 1)
        {
            if (opp == null || opp.slots == null || opp.laneLockedTurns == null) return false;
            for (int sl = 0; sl < opp.slots.Length && sl < opp.laneLockedTurns.Length; sl++)
            {
                if (opp.slots[sl] != null && !opp.slots[sl].IsOccupied && opp.laneLockedTurns[sl] <= 0)
                {
                    opp.laneLockedTurns[sl] = Mathf.Max(opp.laneLockedTurns[sl], Mathf.Max(1, dur));
                    return true;
                }
            }
            return false;
        }

        private static bool HasDr(PlayerState side, MonsterInstance u)
        {
            if (u == null) return false;
            if (u.monTempDr > 0 || V2CardMechanicsEngine.UnitHasPassiveKind(u, "dmg_reduce")) return true;
            return GetCombatDmgReduce(side, u, null) > 0;
        }

        private static bool IsTaunt(MonsterInstance u)
        {
            if (u == null) return false;
            return u.tauntGranted || (u.silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(u, "taunt") || u.HasPassiveSubstr("Taunt") != null));
        }

        private static MonsterInstance SpawnNatureToken(PlayerState p, string name, int atk, int def, string tribe = "Beasts")
        {
            if (p == null || p.slots == null) return null;
            for (int sl = 0; sl < p.slots.Length; sl++)
            {
                if (p.slots[sl] != null && !p.slots[sl].IsOccupied && !p.IsSlotLocked(sl))
                {
                    var tokD = new CardData { id = 0, name = name, cardType = CardType.Monster, card_type = "monster", element = "Nature", tribe = string.IsNullOrEmpty(tribe) ? "Beasts" : tribe, cost = 1, atk = atk, def = def };
                    var tok = new MonsterInstance(tokD, CurrentTurn) { isSummonedSpawn = true };
                    p.slots[sl].PlaceMonster(tok);
                    return tok;
                }
            }
            return null;
        }

        private static int RestoreDefWithHooks(PlayerState p, MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0 || u.antiHealTurns > 0) return 0;
            int before = u.currentDef;
            u.currentDef = Mathf.Min(u.baseDef, u.currentDef + amt);
            int healed = u.currentDef - before;
            if (healed > 0) OnActualHeal(p, healed, u);
            return healed;
        }

        private static void ApplyPoison(MonsterInstance t, int dmg = 3)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || t.statusImmune || t.cocoonTurns > 0) return;
            t.poisonDmg = Mathf.Max(t.poisonDmg, Mathf.Max(1, dmg));
        }

        private static void ApplyContagion(MonsterInstance t, int dur = 3)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || t.statusImmune || t.cocoonTurns > 0) return;
            t.contagionTurns = Mathf.Max(t.contagionTurns, Mathf.Max(1, dur));
        }

        private static void DrawExtraCard(PlayerState p, PlayerState opp)
        {
            if (p == null) return;
            p.DrawCard();
            OnExtraDraw(p, opp);
        }

        private static void CleanseAllNegative(MonsterInstance u)
        {
            for (int i = 0; i < 16; i++)
                if (!CleanseOneNegative(u)) break;
        }

        private static bool BounceEnemy(PlayerState sourceOwner, PlayerState targetOwner, MonsterInstance tgt)
        {
            if (tgt == null || !tgt.IsAlive || tgt.IsBarrier || tgt.rootedTurns > 0 || tgt.cocoonTurns > 0) return false;
            var oldSlot = tgt.currentSlot;
            if (oldSlot != null) oldSlot.ClearSlot();
            if (!tgt.isSummonedSpawn && tgt.data != null && tgt.data.id > 0 && targetOwner != null && targetOwner.hand != null && targetOwner.hand.Count < targetOwner.maxHandSize)
                targetOwner.hand.Add(tgt.data);
            OnEnemyBounce(sourceOwner);
            return true;
        }

        private static void EscalateElementArena(PlayerState owner, string elem)
        {
            if (GameManager.Instance != null)
                GameManager.Instance.ApplySharedEnvironmentChange(owner, elem, elem + " Domain Herald", null);
        }

        private static bool OnceTurn(MonsterInstance u, string tag)
        {
            if (u == null) return false;
            int t = CurrentTurn;
            if (u.monOnceTurns.TryGetValue(tag, out int prev) && prev == t) return false;
            u.monOnceTurns[tag] = t;
            return true;
        }

        private static bool OnceMatch(MonsterInstance u, string tag)
        {
            if (u == null) return false;
            if (u.monOnceMatch.Contains(tag)) return false;
            u.monOnceMatch.Add(tag);
            return true;
        }

        private static void ApplyBurn(MonsterInstance target, int dmg, int dur)
        {
            if (target == null || !target.IsAlive || target.statusImmune || target.cocoonTurns > 0) return;
            target.burnDmg = Mathf.Max(target.burnDmg, Mathf.Max(1, dmg));
            target.burnTurns = Mathf.Max(target.burnTurns, Mathf.Max(1, dur));
        }

        private static bool ExtendBurnDirect(MonsterInstance target, int addTurns = 1, int cap = 4)
        {
            if (target == null || !target.IsAlive || target.burnTurns <= 0) return false;
            int before = target.burnTurns;
            target.burnTurns = Mathf.Min(cap, target.burnTurns + Mathf.Max(1, addTurns));
            return target.burnTurns > before;
        }

        private static void ApplyTempDef(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.monTempDefExp += amt;
        }

        private static void EscalateFireArena(PlayerState owner)
        {
            if (GameManager.Instance != null)
                GameManager.Instance.ApplySharedEnvironmentChange(owner, "Fire", "Fire Domain Herald", null);
        }

        private static bool StripOnePositiveBuff(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            if (u.tempTurnAtk > 0) { u.tempTurnAtk = 0; return true; }
            if (u.data != null && u.baseAtk > u.data.atk) { u.baseAtk = u.data.atk; return true; }
            if (u.monTempDefExp > 0)
            {
                int rm = u.monTempDefExp;
                u.monTempDefExp = 0;
                u.baseDef = Mathf.Max(1, u.baseDef - rm);
                u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                return true;
            }
            if (u.tauntGranted) { u.tauntGranted = false; return true; }
            if (u.evasionTurns > 0) { u.evasionTurns = 0; return true; }
            if (u.stealthTurns > 0) { u.stealthTurns = 0; return true; }
            if (u.halfDmgTurns > 0) { u.halfDmgTurns = 0; return true; }
            return false;
        }

        private static void StripAllPositiveBuffs(MonsterInstance u)
        {
            for (int i = 0; i < 12; i++)
                if (!StripOnePositiveBuff(u)) break;
        }

        private static bool CleanseOneNegative(MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            if (u.burnTurns > 0 || u.burnDmg > 0) { u.burnDmg = 0; u.burnTurns = 0; return true; }
            if (u.poisonDmg > 0) { u.poisonDmg = 0; return true; }
            if (u.bleedTurns > 0 || u.bleedDmg > 0) { u.bleedDmg = 0; u.bleedTurns = 0; return true; }
            if (u.contagionTurns > 0) { u.contagionTurns = 0; return true; }
            if (u.frozenTurns > 0) { u.frozenTurns = 0; return true; }
            if (u.sleepTurns > 0) { u.sleepTurns = 0; return true; }
            if (u.silencedTurns > 0) { u.silencedTurns = 0; return true; }
            if (u.disarmTurns > 0) { u.disarmTurns = 0; return true; }
            if (u.skillLockedTurns > 0) { u.skillLockedTurns = 0; return true; }
            if (u.rootedTurns > 0) { u.rootedTurns = 0; return true; }
            if (u.blindTurns > 0) { u.blindTurns = 0; return true; }
            if (u.vulnerableTurns > 0) { u.vulnerableTurns = 0; return true; }
            if (u.antiHealTurns > 0) { u.antiHealTurns = 0; return true; }
            if (u.weakenedTurns > 0) { u.weakenedTurns = 0; return true; }
            return false;
        }

        private static void RestoreDef(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0 || u.antiHealTurns > 0) return;
            u.currentDef = Mathf.Min(u.baseDef, u.currentDef + amt);
        }

        private static void HealLeader(PlayerState p, int amt)
        {
            if (p == null || amt <= 0) return;
            p.HealLeader(amt);
        }

        private static void DamageUnit(PlayerState targetOwner, PlayerState sourceOwner, MonsterInstance target, int dmg, MonsterInstance killer)
        {
            if (target == null || !target.IsAlive || dmg <= 0) return;
            target.TakeDamage(dmg);
            if (!target.IsAlive)
                CombatSystem.Instance?.HandleMonsterDeath(targetOwner, sourceOwner, SlotOf(targetOwner, target), target, killer);
        }

        private static void ApplyWeaken(MonsterInstance target, int amt)
        {
            if (target == null || !target.IsAlive || target.statusImmune) return;
            target.weakenedTurns = Mathf.Max(target.weakenedTurns, 1);
            target.weakenedAtkFlat = Mathf.Max(target.weakenedAtkFlat, Mathf.Max(1, amt));
        }

        // =====================================================================
        // 1. ON SUMMON
        // =====================================================================
        public static void OnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (u == null || !u.IsAlive || u.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            if (ops == null || ops.passives == null) return;
            int mySlot = SlotOf(player, u);

            foreach (var pa in ops.passives)
            {
                if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("mon_")) continue;
                string k = pa.kind;

                if (k == "mon_f_479_gate_blessing")
                {
                    var others = new List<MonsterInstance>();
                    var fireOthers = new List<MonsterInstance>();
                    foreach (var au in Living(player))
                    {
                        if (au == u || au.IsBarrier) continue;
                        others.Add(au);
                        if (IsFire(au)) fireOthers.Add(au);
                    }
                    var tgt = fireOthers.Count > 0 ? Strongest(fireOthers) : Strongest(others);
                    if (tgt != null)
                    {
                        int amt = fireOthers.Count > 0 ? (pa.v1 > 0 ? pa.v1 : 3) : (pa.v2 > 0 ? pa.v2 : 2);
                        int origAtk = tgt.data != null ? tgt.data.atk : tgt.baseAtk;
                        int add = Mathf.Max(0, Mathf.Min(amt, origAtk * 2 - tgt.baseAtk));
                        tgt.baseAtk += add;
                    }
                }
                else if (k == "mon_f_531_alch_detonate")
                {
                    var burning = Living(opponent).FindAll(e => e.burnTurns > 0);
                    if (burning.Count > 0)
                    {
                        var tgt = Strongest(burning);
                        if (tgt != null)
                        {
                            int tslot = SlotOf(opponent, tgt);
                            tgt.monWasBurningDeath = true;
                            tgt.burnDmg = 0;
                            tgt.burnTurns = 0;
                            var adj = AdjUnits(opponent, tslot);
                            DamageUnit(opponent, player, tgt, pa.v1 > 0 ? pa.v1 : 8, u);
                            foreach (var au in adj)
                                if (au.IsAlive) DamageUnit(opponent, player, au, pa.v2 > 0 ? pa.v2 : 3, u);
                        }
                    }
                    else
                    {
                        var wk = Weakest(Living(opponent));
                        if (wk != null) ApplyBurn(wk, pa.burn > 0 ? pa.burn : 5, pa.dur > 0 ? pa.dur : 2);
                    }
                }
                else if (k == "mon_f_531_smoke_veil")
                {
                    u.stealthTurns = Mathf.Max(u.stealthTurns, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_f_539_domain_herald" || k == "mon_f_484_high_oracle")
                {
                    EscalateFireArena(player);
                }
                else if (k == "mon_f_567_rift_step")
                {
                    var eu = OppUnit(opponent, mySlot);
                    if (eu != null) ApplyBurn(eu, pa.v1 > 0 ? pa.v1 : 5, pa.dur > 0 ? pa.dur : 2);
                    bool hasOtherFire = Living(player).Exists(au => au != u && IsFire(au));
                    if (hasOtherFire && player != null) player.currentMana += (pa.mana > 0 ? pa.mana : 1);
                }
                else if (k == "mon_f_534_hellfire_chains")
                {
                    var st = Strongest(Living(opponent));
                    if (st != null)
                    {
                        if (!st.statusImmune) st.rootedTurns = Mathf.Max(st.rootedTurns, 1);
                        ApplyBurn(st, pa.v1 > 0 ? pa.v1 : 6, pa.dur > 0 ? pa.dur : 2);
                    }
                }
                else if (k == "mon_f_541_spectral_rider")
                {
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    u.monStealthAmbushReady = true;
                }
                else if (k == "mon_f_506_cerberus_twin")
                {
                    u.doubleStrike = true;
                }
                else if (k == "mon_f_543_cavalry_bastion")
                {
                    u.barUndyingReady = true;
                }
                else if (k == "mon_w_584_trilobite_shell")
                {
                    var others = Living(player).FindAll(a => a != u);
                    var wOthers = others.FindAll(IsWater);
                    var tgt = wOthers.Count > 0 ? Weakest(wOthers) : Weakest(others);
                    if (tgt != null)
                    {
                        int add = wOthers.Count > 0 ? (pa.v1 > 0 ? pa.v1 : 4) : (pa.v2 > 0 ? pa.v2 : 3);
                        tgt.baseDef += add;
                        tgt.currentDef += add;
                    }
                    if (player != null && player.hand != null && player.hand.Count >= 5)
                        player.currentMana += (pa.mana > 0 ? pa.mana : 1);
                }
                else if (k == "mon_w_626_slippery_scales")
                {
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    u.monStealthAmbushReady = true;
                }
                else if (k == "mon_w_595_drowning_web")
                {
                    var st = Strongest(Living(opponent));
                    if (st != null && !st.statusImmune) st.rootedTurns = Mathf.Max(st.rootedTurns, 1);
                    if (opponent != null)
                    {
                        opponent.manaBurnTurns = Mathf.Max(opponent.manaBurnTurns, pa.dur > 0 ? pa.dur : 1);
                        opponent.manaBurnDmg = Mathf.Max(opponent.manaBurnDmg, pa.v1 > 0 ? pa.v1 : 3);
                    }
                }
                else if (k == "mon_w_596_kraken_grasp")
                {
                    var st = Strongest(Living(opponent));
                    if (st != null)
                    {
                        if (opponent != null && opponent.slots != null && mySlot >= 0 && mySlot < opponent.slots.Length && opponent.slots[mySlot] != null && !opponent.slots[mySlot].IsOccupied && !opponent.IsSlotLocked(mySlot) && st.rootedTurns <= 0)
                        {
                            var oldSlot = st.currentSlot;
                            if (oldSlot != null) oldSlot.ClearSlot();
                            opponent.slots[mySlot].PlaceMonster(st);
                        }
                        if (!st.statusImmune) st.disarmTurns = Mathf.Max(st.disarmTurns, pa.dur > 0 ? pa.dur : 1);
                    }
                }
                else if (k == "mon_w_603_domain_herald" || k == "mon_w_615_eclipse_herald")
                {
                    EscalateElementArena(player, "Water");
                }
                else if (k == "mon_w_650_cambrian_throne")
                {
                    u.barUndyingReady = true;
                }
                else if (k == "mon_n_693_sapling_trickster")
                {
                    SpawnNatureToken(player, "Nature Sprout", 4, 8);
                    var livingAll = Living(player);
                    if (livingAll.Count >= 3)
                    {
                        foreach (var au in livingAll)
                        {
                            if (au == u) continue;
                            int origD = au.data != null ? au.data.def : au.baseDef;
                            int add = Mathf.Max(0, Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, origD * 2 - au.baseDef));
                            au.baseDef += add; au.currentDef += add;
                        }
                    }
                }
                else if (k == "mon_n_688_blight_stalker")
                {
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    u.monStealthAmbushReady = true;
                }
                else if (k == "mon_n_730_root_fortress")
                {
                    SpawnNatureToken(player, "Nature Sprout", 4, 8);
                }
                else if (k == "mon_n_736_domain_herald" || k == "mon_n_759_blight_lich")
                {
                    EscalateElementArena(player, "Nature");
                }
                else if (k == "mon_n_767_overgrowth_queen")
                {
                    u.statusImmune = true;
                }
                else if (k == "mon_e_1010_anchor_pull")
                {
                    if (opponent != null && opponent.slots != null && mySlot >= 0 && mySlot < opponent.slots.Length && opponent.slots[mySlot] != null && !opponent.slots[mySlot].IsOccupied && !opponent.IsSlotLocked(mySlot))
                    {
                        var wk = Weakest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                        if (wk != null)
                        {
                            var oldSlot = wk.currentSlot;
                            if (oldSlot != null) oldSlot.ClearSlot();
                            opponent.slots[mySlot].PlaceMonster(wk);
                            DamageUnit(opponent, player, wk, pa.v1 > 0 ? pa.v1 : 4, u);
                        }
                    }
                }
                else if (k == "mon_e_1046_rune_anvil")
                {
                    foreach (var au in AdjUnits(player, mySlot))
                    {
                        int origD = au.data != null ? au.data.def : au.baseDef;
                        int add = Mathf.Max(0, Mathf.Min(pa.v1 > 0 ? pa.v1 : 4, origD * 2 - au.baseDef));
                        au.baseDef += add; au.currentDef += add;
                    }
                }
                else if (k == "mon_e_971_chasm_whisper")
                {
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    u.monStealthAmbushReady = true;
                }
                else if (k == "mon_e_1058_domain_herald" || k == "mon_e_1038_cyclops_gaze")
                {
                    EscalateElementArena(player, "Earth");
                }
                else if (k == "mon_e_1051_rift_step")
                {
                    u.hasHaste = true;
                    u.canAttack = true;
                }
                else if (k == "mon_e_1065_warqueen_bulwark")
                {
                    u.tauntGranted = true;
                    u.barUndyingReady = true;
                }
                else if (k == "mon_e_1050_world_burrower")
                {
                    u.spellImmuneGranted = true;
                }
                else if (k == "mon_i_887_hibernation_chill")
                {
                    var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                    var wk = Weakest(valid);
                    if (wk != null) ApplySleep(opponent, wk, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_i_917_frosthound_bulwark")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_i_923_frost_axe_lock")
                {
                    int dur = pa.dur > 0 ? pa.dur : 1;
                    var oppU = OppUnit(opponent, SlotOf(player, u));
                    if (oppU != null && !IsUnitStatusImmune(opponent, oppU))
                        ApplyFreeze(opponent, oppU, dur);
                    else
                    {
                        var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                        var st = Strongest(valid);
                        if (st != null) ApplyDisarm(opponent, st, dur);
                    }
                }
                else if (k == "mon_i_937_frost_carapace_ambush")
                {
                    u.stealthGranted = true;
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                    u.monStealthAmbushReady = true;
                }
                else if (k == "mon_i_938_ice_domain_herald")
                {
                    EscalateElementArena(player, "Ice");
                }
                else if (k == "mon_i_949_banshee_wail")
                {
                    var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                    valid.Sort((a, b) => { int c = a.GetEffectiveAtk(null).CompareTo(b.GetEffectiveAtk(null)); if (c != 0) return c; c = a.currentDef.CompareTo(b.currentDef); return c != 0 ? c : SlotOf(opponent, a).CompareTo(SlotOf(opponent, b)); });
                    for (int i = 0; i < Mathf.Min(2, valid.Count); i++)
                        ApplySleep(opponent, valid[i], pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_i_951_lich_permafrost_seal")
                {
                    if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + (pa.v1 > 0 ? pa.v1 : 2));
                    var valid = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    for (int i = 0; i < Mathf.Min(2, valid.Count); i++)
                        ApplyWeaken(valid[i], pa.v2 > 0 ? pa.v2 : 3);
                }
                else if (k == "mon_el_799_storm_raider_rush")
                {
                    u.canAttack = true;
                }
                else if (k == "mon_el_811_phantom_short_circuit")
                {
                    var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                    var st = Strongest(valid);
                    if (st != null)
                    {
                        ApplySilence(opponent, st, pa.dur > 0 ? pa.dur : 1);
                        if (HasActiveSkill(st)) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, u);
                    }
                }
                else if (k == "mon_el_800_oracle_static_veil")
                {
                    u.stealthGranted = true;
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "mon_el_805_hive_spark_disruption")
                {
                    var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                    var withSk = valid.FindAll(HasActiveSkill);
                    var st = withSk.Count > 0 ? Strongest(withSk) : Strongest(valid);
                    if (st != null) ApplySkillLock(opponent, st, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_el_859_electric_domain_herald")
                {
                    EscalateElementArena(player, "Electric");
                }
                else if (k == "mon_el_837_thunder_cavalry_bulwark")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_el_868_leviathan_static_citadel")
                {
                    u.spellImmuneGranted = true;
                }
                else if (k == "mon_d_1084_hex_imp_mischief")
                {
                    var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyAntiHeal(opponent, st, pa.dur > 0 ? pa.dur : 2);
                    DeckMill(opponent, pa.v1 > 0 ? pa.v1 : 1);
                }
                else if (k == "mon_d_1083_moon_shaman_totem")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_d_1108_shadow_dancer_cloak")
                {
                    u.stealthGranted = true;
                    u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "mon_d_1145_dark_domain_herald")
                {
                    EscalateElementArena(player, "Dark");
                }
                else if (k == "mon_d_1149_nightmare_terror")
                {
                    var valid = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    for (int i = 0; i < Mathf.Min(2, valid.Count); i++) ApplyWeaken(valid[i], pa.v1 > 0 ? pa.v1 : 3);
                    DeckMill(opponent, pa.v2 > 0 ? pa.v2 : 2);
                }
                else if (k == "mon_d_1133_abyssal_shell_agony")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_d_1161_immortal_horned_bulwark")
                {
                    u.barUndyingReady = true;
                }
                else if (k == "mon_l_1202_sun_wolf_purity_howl")
                {
                    var aff = SortStrongest(Living(player).FindAll(a => !IsPureUnit(a)));
                    if (aff.Count > 0 && CleanseOneWithHooks(player, opponent, aff[0])) { }
                    else HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                }
                else if (k == "mon_l_1222_dazzling_halo")
                {
                    var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyBlind(opponent, st, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_l_1232_radiant_chimera_glare")
                {
                    var top2 = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBlind(opponent, top2[i], pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_l_1233_luminous_tentacle_veil")
                {
                    u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "mon_l_1254_light_domain_herald")
                {
                    EscalateElementArena(player, "Light");
                }
                else if (k == "mon_l_1265_sanctified_queen_bulwark")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_a_1301_wind_gate_dive")
                {
                    u.canAttack = true;
                }
                else if (k == "mon_a_1319_wind_scorpion_glide")
                {
                    u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "mon_a_1280_ogre_gust_exhale" || k == "mon_a_1368_wind_empress_bulwark")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_a_1324_air_domain_herald")
                {
                    EscalateElementArena(player, "Air");
                }
                else if (k == "mon_a_1271_immortal_cyclone_hound")
                {
                    u.tauntGranted = true; u.barUndyingReady = true;
                }
                // === SAND ELEMENT-PATH ON-SUMMON ===
                else if (k == "mon_s_1376_ogre_quicksand")
                {
                    var oppU = OppUnit(opponent, SlotOf(player, u));
                    var tgt = (oppU != null && !IsUnitStatusImmune(opponent, oppU)) ? oppU : Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (tgt == null) tgt = oppU ?? Strongest(Living(opponent));
                    if (tgt != null)
                    {
                        ApplyRoot(opponent, tgt, pa.dur > 0 ? pa.dur : 1);
                        if (tgt.IsAlive) DamageUnit(opponent, player, tgt, pa.v1 > 0 ? pa.v1 : 2, u);
                    }
                }
                else if (k == "mon_s_1405_sandstone_bulwark" || k == "mon_s_1463_dune_empress_citadel")
                {
                    u.tauntGranted = true;
                }
                else if (k == "mon_s_1433_cunning_dust_trick")
                {
                    var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyBlind(opponent, st, pa.dur > 0 ? pa.dur : 1);
                    foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, pa.v1 > 0 ? pa.v1 : 2, u);
                }
                else if (k == "mon_s_1392_sand_domain_herald")
                {
                    EscalateElementArena(player, "Sand");
                }
                else if (k == "mon_s_1466_dune_bat_ambush" || k == "mon_s_1468_hidden_dune_burrow")
                {
                    u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                }
                else if (k == "mon_s_1439_desert_titan_citadel")
                {
                    u.spellImmuneGranted = true;
                }
            }
            TribeMechanicsEngine.OnSummon(player, opponent, u);
        }

        // =====================================================================
        // 2. TURN START & TURN END (PRE-BURN)
        // =====================================================================
        public static void OnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            activePlayer.monManualSkillsTurn = 0;
            activePlayer.mon774DiscUsed = false;
            activePlayer.monRelocatesTurn = 0;
            foreach (var u in LivingInclCocoon(activePlayer))
            {
                if (u.monTempDefExp > 0)
                {
                    int rm = u.monTempDefExp;
                    u.monTempDefExp = 0;
                    u.baseDef = Mathf.Max(1, u.baseDef - rm);
                    u.currentDef = Mathf.Min(u.currentDef, u.baseDef);
                }
                if (u.monTempTaunt)
                {
                    u.monTempTaunt = false;
                    u.tauntGranted = false;
                }
                if (u.monCocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.monCocoonPending = false;
                    RestoreDef(u, 10);
                    int sl = SlotOf(activePlayer, u);
                    foreach (int s in new[] { sl - 1, sl, sl + 1 })
                    {
                        var eu = OppUnit(otherPlayer, s);
                        if (eu != null) ApplyBurn(eu, 5, 2);
                    }
                }
                if (u.mon637CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon637CocoonPending = false;
                    RestoreDef(u, 12);
                    DrawExtraCard(activePlayer, otherPlayer);
                    if (otherPlayer != null) otherPlayer.lockedManaNext = Mathf.Min(3, otherPlayer.lockedManaNext + 1);
                }
                if (u.mon613FirstDr > 0) u.mon613FirstDr = 0;
                if (u.mon694ReflectPct > 0) u.mon694ReflectPct = 0;
                if (u.monTempDr > 0) u.monTempDr = 0;
                if (u.monTempCap > 0) u.monTempCap = 0;
                if (u.mon990CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon990CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 8);
                    u.tempTurnAtk += 4;
                }
                if (u.mon937CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon937CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 8);
                    var wk = Weakest(Living(otherPlayer));
                    if (wk != null)
                    {
                        DamageUnit(otherPlayer, activePlayer, wk, 7, u);
                        if (wk.IsAlive) ApplyDisarm(otherPlayer, wk, 1);
                    }
                }
                if (u.mon798CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon798CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 8);
                    var wks = Living(otherPlayer);
                    wks.Sort((a, b) => { int c = a.GetEffectiveAtk(null).CompareTo(b.GetEffectiveAtk(null)); if (c != 0) return c; c = a.currentDef.CompareTo(b.currentDef); return c != 0 ? c : SlotOf(otherPlayer, a).CompareTo(SlotOf(otherPlayer, b)); });
                    for (int i = 0; i < Mathf.Min(2, wks.Count); i++)
                        if (wks[i].IsAlive) DamageUnit(otherPlayer, activePlayer, wks[i], 6, u);
                }
                if (u.mon1130CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon1130CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 10);
                    var top2 = SortStrongest(Living(otherPlayer));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        if (!top2[i].IsAlive) continue;
                        DamageUnit(otherPlayer, activePlayer, top2[i], 5, u);
                        if (top2[i].IsAlive) ApplyVulnerable(otherPlayer, top2[i], 1);
                    }
                }
                if (u.mon1224CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon1224CocoonPending = false;
                    foreach (var au in Living(activePlayer)) CleanseOneWithHooks(activePlayer, otherPlayer, au);
                    RestoreDefWithHooks(activePlayer, u, 10);
                    var st = Strongest(Living(otherPlayer));
                    if (st != null) DamageUnit(otherPlayer, activePlayer, st, 8, u);
                }
                if (u.mon1369CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon1369CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 10);
                    if (u.rootedTurns <= 0 && activePlayer.slots != null)
                    {
                        for (int dst = 0; dst < activePlayer.slots.Length; dst++)
                            if (IsEmptyLane(activePlayer, dst) && OppLaneEmpty(otherPlayer, dst)) { RelocateUnitTo(activePlayer, otherPlayer, u, dst); break; }
                    }
                    var wk = Weakest(Living(otherPlayer));
                    if (wk != null) DamageUnit(otherPlayer, activePlayer, wk, 8, u);
                }
                if (u.mon1409CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon1409CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 10);
                    var top2 = SortStrongest(Living(otherPlayer));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        var eu = top2[i];
                        if (!eu.IsAlive) continue;
                        int dEm = IsWounded(eu) ? 13 : 9;
                        DamageUnit(otherPlayer, activePlayer, eu, dEm, u);
                        if (eu.IsAlive) ApplyBleed(otherPlayer, eu, 3);
                    }
                }
                if (u.monTempEv > 0) u.monTempEv = 0;
                if (u.mon726CocoonPending && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    u.mon726CocoonPending = false;
                    RestoreDefWithHooks(activePlayer, u, 12);
                    foreach (var au in Living(activePlayer))
                        if (au != u) { au.tempTurnAtk += 3; ApplyTempDef(au, 3); }
                }
            }
            if (GameManager.Instance != null && GameManager.Instance.activeEnvironment != null && string.Equals(GameManager.Instance.activeEnvironment.element, "Water", StringComparison.OrdinalIgnoreCase))
            {
                bool oppHas615 = Living(otherPlayer).Exists(e => e.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(e, "mon_w_615_eclipse_herald"));
                if (oppHas615 && activePlayer.currentMana > 0)
                    activePlayer.currentMana = Mathf.Max(0, activePlayer.currentMana - 1);
            }

            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_f_521_wraith_seal" && OnceTurn(u, "521_seal"))
                    {
                        var burning = Living(otherPlayer).FindAll(e => e.burnTurns > 0);
                        if (burning.Count > 0)
                        {
                            var tgt = Strongest(burning);
                            if (tgt != null && !tgt.statusImmune) tgt.skillLockedTurns = Mathf.Max(tgt.skillLockedTurns, 1);
                        }
                        else
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) ApplyBurn(st, pa.v1 > 0 ? pa.v1 : 5, pa.dur > 0 ? pa.dur : 2);
                        }
                    }
                    else if (pa.kind == "mon_f_564_siege_aura" && OnceTurn(u, "564_siege"))
                    {
                        var ens = Living(otherPlayer);
                        ens.Sort((a, b) => SlotOf(otherPlayer, a).CompareTo(SlotOf(otherPlayer, b)));
                        if (ens.Count > 0)
                        {
                            ApplyBurn(ens[0], pa.v1 > 0 ? pa.v1 : 6, pa.dur > 0 ? pa.dur : 2);
                            if (ens.Count > 1) ApplyBurn(ens[ens.Count - 1], pa.v1 > 0 ? pa.v1 : 6, pa.dur > 0 ? pa.dur : 2);
                        }
                    }
                    else if (pa.kind == "mon_w_629_tide_nectar" && OnceTurn(u, "629_nectar"))
                    {
                        var aff = Living(activePlayer).FindAll(a => a.burnTurns > 0 || a.poisonDmg > 0 || a.bleedTurns > 0 || a.contagionTurns > 0 || a.frozenTurns > 0 || a.sleepTurns > 0 || a.silencedTurns > 0 || a.disarmTurns > 0 || a.skillLockedTurns > 0 || a.rootedTurns > 0 || a.blindTurns > 0 || a.vulnerableTurns > 0 || a.antiHealTurns > 0 || a.weakenedTurns > 0);
                        var wk = Weakest(aff);
                        if (wk != null && CleanseOneNegative(wk)) RestoreDef(wk, pa.v1 > 0 ? pa.v1 : 4);
                    }
                    else if (pa.kind == "mon_w_650_cambrian_throne" && OnceTurn(u, "650_throne"))
                    {
                        DrawExtraCard(activePlayer, otherPlayer);
                        if (activePlayer.hand != null && activePlayer.hand.Count >= 5) RestoreDef(u, pa.v1 > 0 ? pa.v1 : 6);
                    }
                    else if (pa.kind == "mon_n_713_blighted_eclipse" && OnceTurn(u, "713_eclipse"))
                    {
                        var pois = SortStrongest(Living(otherPlayer).FindAll(e => e.poisonDmg > 0));
                        int cap = pa.cap > 0 ? pa.cap : 3;
                        for (int i = 0; i < Mathf.Min(cap, pois.Count); i++) ApplyWeaken(pois[i], pa.v1 > 0 ? pa.v1 : 2);
                    }
                    else if (pa.kind == "mon_n_759_blight_lich" && GameManager.Instance != null && GameManager.Instance.activeEnvironment != null && string.Equals(GameManager.Instance.activeEnvironment.element, "Nature", StringComparison.OrdinalIgnoreCase) && OnceTurn(u, "759_regen"))
                    {
                        RestoreDefWithHooks(activePlayer, u, pa.v1 > 0 ? pa.v1 : 5);
                    }
                    else if (pa.kind == "mon_n_739_bramble_overlord" && OnceTurn(u, "739_overlord"))
                    {
                        var preAff = SortStrongest(Living(otherPlayer).FindAll(e => e.rootedTurns > 0 || e.poisonDmg > 0));
                        int cap = pa.cap > 0 ? pa.cap : 3;
                        for (int i = 0; i < Mathf.Min(cap, preAff.Count); i++)
                            if (preAff[i].IsAlive) DamageUnit(otherPlayer, activePlayer, preAff[i], pa.v1 > 0 ? pa.v1 : 3, u);
                        var nonR = Living(otherPlayer).FindAll(e => e.rootedTurns <= 0);
                        var stNr = Strongest(nonR);
                        if (stNr != null && !stNr.statusImmune) stNr.rootedTurns = Mathf.Max(stNr.rootedTurns, pa.dur > 0 ? pa.dur : 1);
                    }
                    else if (pa.kind == "mon_e_998_tectonic_wail" && OnceTurn(u, "998_wail"))
                    {
                        if (HasFrozenLane(otherPlayer))
                        {
                            u.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            var top = SortStrongest(Living(otherPlayer));
                            int cap = pa.cap > 0 ? pa.cap : 3;
                            for (int i = 0; i < Mathf.Min(cap, top.Count); i++)
                                if (top[i].IsAlive) DamageUnit(otherPlayer, activePlayer, top[i], pa.v1 > 0 ? pa.v1 : 3, u);
                        }
                    }
                    else if (pa.kind == "mon_e_1058_monolith_aura" && GameManager.Instance != null && GameManager.Instance.activeEnvironment != null && string.Equals(GameManager.Instance.activeEnvironment.element, "Earth", StringComparison.OrdinalIgnoreCase))
                    {
                        bool already = Living(activePlayer).Exists(a => a != u && a.silencedTurns <= 0 && a.monOnceTurns.TryGetValue("1058_aura", out int t) && t == CurrentTurn);
                        if (!already && OnceTurn(u, "1058_aura"))
                        {
                            foreach (var au in Living(activePlayer))
                            {
                                if (au != u && IsEarth(au))
                                {
                                    int need = Mathf.Max(0, (pa.v1 > 0 ? pa.v1 : 3) - au.mon1058TempDef);
                                    if (need > 0) { ApplyTempDef(au, need); au.mon1058TempDef += need; }
                                }
                            }
                            var wk = Weakest(Living(activePlayer).FindAll(a => a.currentDef < a.baseDef && a.antiHealTurns <= 0));
                            if (wk != null) RestoreDefWithHooks(activePlayer, wk, pa.v2 > 0 ? pa.v2 : 4);
                        }
                    }
                    else if (pa.kind == "mon_e_1038_cyclops_gaze" && GameManager.Instance != null && GameManager.Instance.activeEnvironment != null && string.Equals(GameManager.Instance.activeEnvironment.element, "Earth", StringComparison.OrdinalIgnoreCase))
                    {
                        bool already = Living(activePlayer).Exists(a => a != u && a.silencedTurns <= 0 && a.monOnceTurns.TryGetValue("1038_gaze", out int t) && t == CurrentTurn);
                        if (!already && OnceTurn(u, "1038_gaze"))
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) ApplyWeaken(st, pa.v1 > 0 ? pa.v1 : 3);
                        }
                    }
                    else if (pa.kind == "mon_i_911_frost_queen_curse" && OnceTurn(u, "911_curse"))
                    {
                        var valid = Living(otherPlayer).FindAll(e => !IsUnitStatusImmune(otherPlayer, e));
                        var st = Strongest(valid);
                        if (st != null)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int red = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - st.mon911AtkDrained));
                            if (red > 0)
                            {
                                int beforeA = st.baseAtk;
                                st.baseAtk = Mathf.Max(1, st.baseAtk - red);
                                st.mon911AtkDrained += Mathf.Max(0, beforeA - st.baseAtk);
                            }
                            int origAtk = st.data != null ? st.data.atk : st.baseAtk;
                            if (st.GetEffectiveAtk(null) < origAtk && !st.mon911Locked)
                            {
                                st.mon911Locked = true;
                                ApplySkillLock(otherPlayer, st, pa.dur > 0 ? pa.dur : 1);
                            }
                        }
                    }
                    else if (pa.kind == "mon_i_967_world_frost_resonance" && IsIceArenaActive() && OnceTurn(u, "967_res"))
                    {
                        var others = Living(activePlayer).FindAll(a => a != u);
                        var iceO = SortStrongest(others.FindAll(IsIce));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < iceO.Count && picks.Count < 2; i++) picks.Add(iceO[i]);
                        if (picks.Count < 2)
                        {
                            foreach (var o in SortStrongest(others))
                                if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        }
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon967Buffed));
                            if (add > 0)
                            {
                                tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add;
                                tgt.mon967Buffed += add;
                            }
                        }
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (pa.kind == "mon_el_796_deep_core_capacitor" && OnceTurn(u, "796_cap"))
                    {
                        var qual = SortStrongest(Living(otherPlayer).FindAll(IsSilencedOrLocked));
                        bool hitAny = false;
                        for (int i = 0; i < Mathf.Min(pa.cap > 0 ? pa.cap : 3, qual.Count); i++)
                        {
                            if (qual[i].IsAlive) { DamageUnit(otherPlayer, activePlayer, qual[i], pa.v1 > 0 ? pa.v1 : 4, u); hitAny = true; }
                        }
                        if (hitAny && u.IsAlive) ApplyTempDef(u, pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (pa.kind == "mon_el_860_storm_titan_authority" && IsElectricArenaActive() && OnceTurn(u, "860_auth"))
                    {
                        var others = Living(activePlayer).FindAll(a => a != u);
                        var elO = SortStrongest(others.FindAll(IsElectric));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < elO.Count && picks.Count < 2; i++) picks.Add(elO[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(others)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon860Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon860Buffed += add; }
                        }
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else if (pa.kind == "mon_d_1113_hive_blood_nectar" && Living(activePlayer).FindAll(IsDark).Count >= 2 && OnceTurn(u, "1113_nectar"))
                    {
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 5);
                        var elig = Living(otherPlayer).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(otherPlayer, e) && e.contagionTurns <= 0);
                        var st = Strongest(elig);
                        if (st != null) ApplyContagion(st, pa.dur > 0 ? pa.dur : 3);
                        else { var stA = Strongest(Living(otherPlayer)); if (stA != null) DamageUnit(otherPlayer, activePlayer, stA, pa.v1 > 0 ? pa.v1 : 4, u); }
                    }
                    else if (pa.kind == "mon_d_1167_dark_domain_chimera" && IsDarkArenaActive() && OnceTurn(u, "1167_chimera"))
                    {
                        var cursed = SortStrongest(Living(otherPlayer).FindAll(HasDarkCurse));
                        bool hitAny = false;
                        for (int i = 0; i < Mathf.Min(pa.cap > 0 ? pa.cap : 3, cursed.Count); i++)
                        {
                            if (!cursed[i].IsAlive) continue;
                            cursed[i].monWasDarkCursedDeath = true;
                            DamageUnit(otherPlayer, activePlayer, cursed[i], pa.v1 > 0 ? pa.v1 : 3, u);
                            if (cursed[i].IsAlive) cursed[i].monWasDarkCursedDeath = false;
                            hitAny = true;
                        }
                        DeckMill(otherPlayer, 1);
                        if (hitAny) HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (pa.kind == "mon_l_1263_sun_fin_sovereign" && HpGe70(activePlayer) && IsPureUnit(u) && OnceTurn(u, "1263_fin"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.mon1263Buffed));
                        if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.mon1263Buffed += add; }
                    }
                    else if (pa.kind == "mon_l_1258_sun_burrower_radiance" && HpGe70(activePlayer) && OnceTurn(u, "1258_rad"))
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => !IsUnitStatusImmune(otherPlayer, e))) ?? Strongest(Living(otherPlayer));
                        if (st != null)
                        {
                            ApplyBlind(otherPlayer, st, pa.dur > 0 ? pa.dur : 1);
                            DamageUnit(otherPlayer, activePlayer, st, pa.v1 > 0 ? pa.v1 : 4, u);
                        }
                    }
                    else if (pa.kind == "mon_l_1266_prism_sanctum_resonance" && IsLightArenaActive() && OnceTurn(u, "1266_res"))
                    {
                        var others = Living(activePlayer).FindAll(a => a != u);
                        var ltO = SortStrongest(others.FindAll(IsLight));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < ltO.Count && picks.Count < 2; i++) picks.Add(ltO[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(others)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon1266Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1266Buffed += add; }
                        }
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 5);
                    }
                    else if (pa.kind == "mon_a_1333_sky_current_throne" && IsAirArenaActive() && OnceTurn(u, "1333_throne"))
                    {
                        var others = Living(activePlayer).FindAll(a => a != u);
                        var airO = SortStrongest(others.FindAll(IsAir));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < airO.Count && picks.Count < 2; i++) picks.Add(airO[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(others)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon1333Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1333Buffed += add; }
                            tgt.monTempEv = Mathf.Max(tgt.monTempEv, pa.ev > 0 ? pa.ev : 15);
                        }
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (pa.kind == "mon_s_1453_sand_bone_hunger" && IsSandArenaActive() && OnceTurn(u, "1453_hunger"))
                    {
                        var cands = SortStrongest(Living(otherPlayer).FindAll(e => IsWounded(e) || e.bleedTurns > 0));
                        int lim = Mathf.Min(pa.cap > 0 ? pa.cap : 3, cands.Count);
                        bool hitAny = false;
                        for (int i = 0; i < lim; i++)
                        {
                            var eu = cands[i];
                            if (!eu.IsAlive) continue;
                            int preD = eu.currentDef;
                            DamageUnit(otherPlayer, activePlayer, eu, pa.v1 > 0 ? pa.v1 : 4, u);
                            if (eu.currentDef < preD || !eu.IsAlive) hitAny = true;
                        }
                        if (hitAny && u.IsAlive)
                        {
                            int capA = pa.atk > 0 ? pa.atk : 6;
                            int add = Mathf.Min(pa.v2 > 0 ? pa.v2 : 2, Mathf.Max(0, capA - u.monTotalBuff));
                            if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                        }
                    }
                }
            }
            TribeMechanicsEngine.OnTurnStart(activePlayer, otherPlayer);
        }

        public static void OnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                if (u.monStealthAmbushReady && CurrentTurn > u.summonedTurn)
                {
                    u.monStealthAmbushReady = false;
                    u.stealthTurns = 0;
                }
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_f_472_ignited_volley" && OnceTurn(u, "472_volley"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 8;
                        if (u.monTotalBuff < cap && Living(otherPlayer).Exists(e => e.burnTurns > 0))
                        {
                            var adj = AdjUnits(activePlayer, SlotOf(activePlayer, u)).FindAll(a => !a.IsBarrier);
                            if (adj.Count > 0)
                            {
                                adj.Sort((a, b) =>
                                {
                                    int c = b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null));
                                    return c != 0 ? c : SlotOf(activePlayer, a).CompareTo(SlotOf(activePlayer, b));
                                });
                                int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - u.monTotalBuff);
                                if (add > 0)
                                {
                                    adj[0].baseAtk += add;
                                    u.monTotalBuff += add;
                                }
                            }
                        }
                    }
                    else if (pa.kind == "mon_f_471_astral_breath" && OnceTurn(u, "471_astral"))
                    {
                        int bCnt = Living(otherPlayer).FindAll(e => e.burnTurns > 0).Count;
                        if (bCnt >= 2)
                        {
                            var wk = Weakest(Living(activePlayer).FindAll(a => a != u));
                            if (wk != null) ApplyTempDef(wk, pa.v1 > 0 ? pa.v1 : 4);
                            HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                        }
                    }
                    else if (pa.kind == "mon_f_562_constellation_decree" && OnceTurn(u, "562_decree"))
                    {
                        var burning = SortStrongest(Living(otherPlayer).FindAll(e => e.burnTurns > 0));
                        if (burning.Count >= 2)
                        {
                            if (otherPlayer != null && otherPlayer.slots != null && otherPlayer.laneLockedTurns != null)
                            {
                                for (int sl = 0; sl < otherPlayer.slots.Length && sl < otherPlayer.laneLockedTurns.Length; sl++)
                                {
                                    if (otherPlayer.slots[sl] != null && !otherPlayer.slots[sl].IsOccupied && otherPlayer.laneLockedTurns[sl] <= 0)
                                    {
                                        otherPlayer.laneLockedTurns[sl] = Mathf.Max(otherPlayer.laneLockedTurns[sl], 1);
                                        break;
                                    }
                                }
                            }
                            int cap = pa.cap > 0 ? pa.cap : 3;
                            for (int i = 0; i < Mathf.Min(cap, burning.Count); i++)
                                if (burning[i].IsAlive) DamageUnit(otherPlayer, activePlayer, burning[i], pa.v1 > 0 ? pa.v1 : 4, u);
                        }
                    }
                    else if (pa.kind == "mon_w_613_lunar_mist" && OnceTurn(u, "613_mist"))
                    {
                        if (activePlayer.currentMana >= 1)
                        {
                            RestoreDef(u, pa.v1 > 0 ? pa.v1 : 3);
                            u.mon613FirstDr = pa.dr > 0 ? pa.dr : 2;
                        }
                    }
                    else if (pa.kind == "mon_w_618_storm_ascent" && OnceTurn(u, "618_ascent"))
                    {
                        if (activePlayer.manaSpentThisTurn >= (pa.mana > 0 ? pa.mana : 4))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 8;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - u.monTotalBuff);
                            if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                        }
                    }
                    else if (pa.kind == "mon_n_682_revital_pollen" && OnceTurn(u, "682_pollen"))
                    {
                        var wk = Weakest(Living(activePlayer).FindAll(a => a != u && a.currentDef < a.baseDef && a.antiHealTurns <= 0));
                        if (wk != null && RestoreDefWithHooks(activePlayer, wk, pa.v1 > 0 ? pa.v1 : 3) > 0)
                            wk.tempTurnAtk += pa.v2 > 0 ? pa.v2 : 2;
                    }
                    else if (pa.kind == "mon_n_730_bark_regen" && OnceTurn(u, "730_bark"))
                    {
                        int otherCnt = Living(activePlayer).FindAll(a => a != u).Count;
                        int amt = Mathf.Min(pa.cap > 0 ? pa.cap : 9, otherCnt * (pa.v1 > 0 ? pa.v1 : 3));
                        if (amt > 0) RestoreDefWithHooks(activePlayer, u, amt);
                    }
                    else if (pa.kind == "mon_n_746_verdant_growth" && OnceTurn(u, "746_growth"))
                    {
                        if (Living(activePlayer).Count >= 4)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 8;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - u.monTotalBuff);
                            if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.monTotalBuff += add; }
                        }
                    }
                    else if (pa.kind == "mon_n_726_colony_swarm" && OnceTurn(u, "726_swarm"))
                    {
                        if (Living(activePlayer).Exists(a => a != u && IsNature(a)))
                            SpawnNatureToken(activePlayer, "Nature Sprout", 4, 8);
                    }
                    else if (pa.kind == "mon_n_767_overgrowth_snare" && OnceTurn(u, "767_snare"))
                    {
                        if (Living(activePlayer).Count >= 4)
                        {
                            var top2 = SortStrongest(Living(otherPlayer));
                            for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                                if (!top2[i].statusImmune) top2[i].rootedTurns = Mathf.Max(top2[i].rootedTurns, pa.dur > 0 ? pa.dur : 1);
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                    }
                    else if (pa.kind == "mon_e_1019_runesmith_temper" && OnceTurn(u, "1019_temper"))
                    {
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, (pa.cap > 0 ? pa.cap : 9) - u.monTotalBuff);
                        if (add > 0)
                        {
                            var others = Living(activePlayer).FindAll(a => a != u);
                            var eOthers = others.FindAll(IsEarth);
                            var tgt = eOthers.Count > 0 ? Weakest(eOthers) : Weakest(others);
                            if (tgt != null)
                            {
                                tgt.baseDef += add; tgt.currentDef += add; u.monTotalBuff += add;
                                if (tgt.currentDef >= 22) tgt.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                            }
                        }
                    }
                    else if (pa.kind == "mon_e_1033_tremor_echo" && OnceTurn(u, "1033_echo"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        var adj = AdjUnits(activePlayer, SlotOf(activePlayer, u));
                        adj.Sort((a, b) => SlotOf(activePlayer, a).CompareTo(SlotOf(activePlayer, b)));
                        foreach (var au in adj)
                        {
                            if (!au.monSurvivedOppTurn) continue;
                            RestoreDefWithHooks(activePlayer, au, pa.v1 > 0 ? pa.v1 : 4);
                            int add = Mathf.Min(pa.atk > 0 ? pa.atk : 2, cap - u.monTotalBuff);
                            if (add > 0) { au.baseAtk += add; u.monTotalBuff += add; }
                        }
                    }
                    else if (pa.kind == "mon_e_1040_bastion_surge" && OnceTurn(u, "1040_surge"))
                    {
                        int cnt = Living(activePlayer).FindAll(a => a != u && IsEarth(a) && a.currentDef >= 22).Count;
                        if (cnt >= 2)
                        {
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, (pa.cap > 0 ? pa.cap : 9) - u.monTotalBuff);
                            if (add > 0)
                            {
                                var st = Strongest(Living(activePlayer).FindAll(a => IsEarth(a) && !a.IsBarrier));
                                if (st != null) { st.baseAtk += add; u.monTotalBuff += add; }
                            }
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                    }
                    else if (pa.kind == "mon_e_1050_world_burrower" && OnceTurn(u, "1050_titan"))
                    {
                        RestoreDefWithHooks(activePlayer, u, pa.self_def > 0 ? pa.self_def : 6);
                        if (u.currentDef >= 35)
                        {
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) DamageUnit(otherPlayer, activePlayer, st, pa.v1 > 0 ? pa.v1 : 4, u);
                        }
                    }
                }
            }
            foreach (var u in LivingInclCocoon(activePlayer)) { u.monSurvivedOppTurn = false; u.mon1058TempDef = 0; }

            // === ICE ELEMENT-PATH TURN-END ===
            foreach (var u in Living(activePlayer))
            {
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_i_884_borealis_ward" && Living(otherPlayer).Exists(IsIceTriggerImpaired) && OnceTurn(u, "884_ward"))
                    {
                        var wk = Weakest(Living(activePlayer).FindAll(a => a != u));
                        if (wk != null) ApplyTempDef(wk, pa.v1 > 0 ? pa.v1 : 4);
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (pa.kind == "mon_i_949_cold_hearted_harvest")
                    {
                        int cnt = Living(otherPlayer).FindAll(e => IsImpaired(e) || IsWeakened(e)).Count;
                        if (cnt >= 2 && OnceTurn(u, "949_harvest"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 8;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.monTotalBuff));
                            if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                    }
                    else if (pa.kind == "mon_i_951_phylactery_of_winter")
                    {
                        int cap = pa.cap > 0 ? pa.cap : 3;
                        int cnt = Mathf.Min(cap, Living(otherPlayer).FindAll(IsImpaired).Count);
                        if (cnt > 0 && OnceTurn(u, "951_phyl"))
                        {
                            otherPlayer?.TakeLeaderDamage(cnt * (pa.v1 > 0 ? pa.v1 : 3));
                            RestoreDefWithHooks(activePlayer, u, cnt * (pa.v2 > 0 ? pa.v2 : 2));
                        }
                    }
                    else if (pa.kind == "mon_el_782_static_troll_hide" && activePlayer.monManualSkillsTurn >= 1 && OnceTurn(u, "782_hide"))
                    {
                        RestoreDefWithHooks(activePlayer, u, pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (pa.kind == "mon_el_839_phalanx_surge_vanguard" && activePlayer.monManualSkillsTurn >= 2 && OnceTurn(u, "839_phalanx"))
                    {
                        var others = Living(activePlayer).FindAll(a => a != u);
                        var elO = SortStrongest(others.FindAll(IsElectric));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < elO.Count && picks.Count < 2; i++) picks.Add(elO[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(others)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon839Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon839Buffed += add; }
                        }
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (pa.kind == "mon_d_1083_moon_shaman_totem" && Living(otherPlayer).Exists(HasDarkCurse) && OnceTurn(u, "1083_totem"))
                    {
                        RestoreDefWithHooks(activePlayer, u, pa.v1 > 0 ? pa.v1 : 3);
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 2);
                    }
                    else if (pa.kind == "mon_d_1127_ocular_curse_siphon")
                    {
                        int cnt = Mathf.Min(pa.cap > 0 ? pa.cap : 3, Living(otherPlayer).FindAll(HasDarkCurse).Count);
                        if (cnt > 0 && OnceTurn(u, "1127_siphon"))
                        {
                            otherPlayer?.TakeLeaderDamage(cnt * (pa.v1 > 0 ? pa.v1 : 2));
                            HealLeader(activePlayer, cnt * (pa.hp > 0 ? pa.hp : 1));
                        }
                    }
                    else if (pa.kind == "mon_d_1149_shadow_hex_echo" && Living(otherPlayer).FindAll(HasDarkCurse).Count >= 2 && OnceTurn(u, "1149_echo"))
                    {
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        DeckMill(otherPlayer, pa.v1 > 0 ? pa.v1 : 1);
                    }
                    else if (pa.kind == "mon_d_1137_blight_horn_rally" && Living(otherPlayer).Exists(e => DarkCurseCount(e) >= 2) && OnceTurn(u, "1137_rally"))
                    {
                        var allA = Living(activePlayer);
                        var dkA = SortStrongest(allA.FindAll(IsDark));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < dkA.Count && picks.Count < 2; i++) picks.Add(dkA[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(allA)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon1137Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1137Buffed += add; }
                        }
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else if (pa.kind == "mon_l_1202_luminous_pack_stride" && AllAlliesPure(activePlayer) && OnceTurn(u, "1202_stride"))
                    {
                        var wk = Weakest(Living(activePlayer).FindAll(a => a != u));
                        if (wk != null) ApplyTempDef(wk, pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (pa.kind == "mon_l_1204_constellation_ascendance" && IsPureUnit(u) && HpGe70(activePlayer) && OnceTurn(u, "1204_asc"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.monTotalBuff));
                        if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (pa.kind == "mon_l_1213_pearl_shell_sanctuary" && AllAlliesPure(activePlayer) && OnceTurn(u, "1213_pearl"))
                    {
                        RestoreDefWithHooks(activePlayer, u, pa.v1 > 0 ? pa.v1 : 4);
                        var wk = Weakest(Living(activePlayer).FindAll(a => a != u));
                        if (wk != null) ApplyTempDef(wk, pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (pa.kind == "mon_l_1232_dazzled_prey" && OnceTurn(u, "1232_prey"))
                    {
                        var bl = SortStrongest(Living(otherPlayer).FindAll(e => e.blindTurns > 0));
                        bool hitAny = false;
                        for (int i = 0; i < Mathf.Min(pa.cap > 0 ? pa.cap : 3, bl.Count); i++)
                            if (bl[i].IsAlive) { DamageUnit(otherPlayer, activePlayer, bl[i], pa.v1 > 0 ? pa.v1 : 3, u); hitAny = true; }
                        if (hitAny) HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 2);
                    }
                    else if (pa.kind == "mon_a_1324_tentacle_cyclone" && IsAirArenaActive() && OnceTurn(u, "1324_cyc"))
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => e.rootedTurns <= 0));
                        if (st != null)
                        {
                            bool moved = PushAdjLeftFirst(otherPlayer, activePlayer, st);
                            if (st.IsAlive) DamageUnit(otherPlayer, activePlayer, st, moved ? (pa.v1 > 0 ? pa.v1 : 3) : (pa.v2 > 0 ? pa.v2 : 5), u);
                        }
                    }
                    else if (pa.kind == "mon_a_1313_open_lane_warden" && activePlayer.monRelocatesTurn >= 2 && OnceTurn(u, "1313_ward"))
                    {
                        var allA = Living(activePlayer);
                        var airA = SortStrongest(allA.FindAll(IsAir));
                        var picks = new List<MonsterInstance>();
                        for (int i = 0; i < airA.Count && picks.Count < 2; i++) picks.Add(airA[i]);
                        if (picks.Count < 2) foreach (var o in SortStrongest(allA)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in picks)
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon1313Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1313Buffed += add; }
                        }
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else if (pa.kind == "mon_a_1296_echo_open_voids" && OnceTurn(u, "1296_voids"))
                    {
                        int emptyC = Mathf.Min(pa.cap > 0 ? pa.cap : 4, EmptyLaneCount(otherPlayer));
                        if (emptyC > 0) otherPlayer?.TakeLeaderDamage(emptyC * (pa.v1 > 0 ? pa.v1 : 3));
                        if (OppLaneEmpty(otherPlayer, SlotOf(activePlayer, u)))
                        {
                            int capA = pa.atk > 0 ? pa.atk : 6;
                            int add = Mathf.Min(pa.v2 > 0 ? pa.v2 : 2, Mathf.Max(0, capA - u.monTotalBuff));
                            if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                        }
                    }
                    // === SAND ELEMENT-PATH TURN-END ===
                    else if (pa.kind == "mon_s_1433_wound_cackle" && OnceTurn(u, "1433_cackle"))
                    {
                        if (Living(otherPlayer).FindAll(IsWounded).Count >= 2)
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (pa.kind == "mon_s_1392_star_desiccation" && IsSandArenaActive() && OnceTurn(u, "1392_desic"))
                    {
                        var cands = SortStrongest(Living(otherPlayer).FindAll(IsWounded));
                        bool hitAny = false;
                        for (int i = 0; i < Mathf.Min(2, cands.Count); i++)
                        {
                            var eu = cands[i];
                            if (!eu.IsAlive) continue;
                            int preD = eu.currentDef;
                            DamageUnit(otherPlayer, activePlayer, eu, pa.v1 > 0 ? pa.v1 : 3, u);
                            if (eu.currentDef < preD || !eu.IsAlive) hitAny = true;
                        }
                        if (hitAny) otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (pa.kind == "mon_s_1427_swarm_wound_feast" && OnceTurn(u, "1427_feast"))
                    {
                        if (Living(otherPlayer).FindAll(IsWounded).Count >= 2)
                        {
                            var others = Living(activePlayer).FindAll(a => a != u);
                            var sO = SortStrongest(others.FindAll(IsSand));
                            var picks = new List<MonsterInstance>();
                            for (int i = 0; i < sO.Count && picks.Count < 2; i++) picks.Add(sO[i]);
                            if (picks.Count < 2) foreach (var o in SortStrongest(others)) if (!picks.Contains(o) && picks.Count < 2) picks.Add(o);
                            int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                            foreach (var tgt in picks)
                            {
                                int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.mon1427Buffed));
                                if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.mon1427Buffed += add; }
                            }
                            HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                    else if (pa.kind == "mon_s_1439_eternal_sand_swallow" && OnceTurn(u, "1439_swallow"))
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => !IsUnitStatusImmune(otherPlayer, e)));
                        if (st != null) ApplyRoot(otherPlayer, st, pa.dur > 0 ? pa.dur : 1);
                        var snaps = SortStrongest(Living(otherPlayer).FindAll(e => IsWounded(e) || e.bleedTurns > 0 || e.blindTurns > 0 || e.rootedTurns > 0));
                        int lim = Mathf.Min(pa.cap > 0 ? pa.cap : 4, snaps.Count);
                        for (int i = 0; i < lim; i++)
                            if (snaps[i].IsAlive) DamageUnit(otherPlayer, activePlayer, snaps[i], pa.v1 > 0 ? pa.v1 : 5, u);
                        if (lim > 0) otherPlayer?.TakeLeaderDamage(lim * (pa.face > 0 ? pa.face : 3));
                    }
                }
            }
            TribeMechanicsEngine.OnTurnEndPreBurn(activePlayer, otherPlayer);
        }

        // =====================================================================
        // 3. BURN TICK HOOKS (#484 Oracle +2 non-stacking, #548 Phantom Ember)
        // =====================================================================
        public static int GetBurnTickBonus(PlayerState burnerSide)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.activeEnvironment == null) return 0;
            if (!string.Equals(gm.activeEnvironment.element, "Fire", StringComparison.OrdinalIgnoreCase)) return 0;
            foreach (var u in Living(burnerSide))
            {
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                    if (pa != null && pa.kind == "mon_f_484_high_oracle") return pa.v1 > 0 ? pa.v1 : 2;
            }
            return 0;
        }

        public static int GetPoisonTickBonus(PlayerState poisonerSide)
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.activeEnvironment == null) return 0;
            if (!string.Equals(gm.activeEnvironment.element, "Nature", StringComparison.OrdinalIgnoreCase)) return 0;
            foreach (var u in Living(poisonerSide))
            {
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                    if (pa != null && pa.kind == "mon_n_759_blight_lich") return pa.v2 > 0 ? pa.v2 : 2;
            }
            return 0;
        }

        public static void OnActualHeal(PlayerState player, int healed, MonsterInstance healedUnit)
        {
            if (player == null || healed <= 0) return;
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_n_716_pack_frenzy" && OnceTurn(u, "716_heal"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 8;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - u.monTotalBuff);
                        if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                    }
                    else if (pa.kind == "mon_n_753_verdant_prism" && healedUnit != null && healedUnit != u && OnceTurn(u, "753_prism"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 8;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - u.monTotalBuff);
                        if (add > 0)
                        {
                            var wk = Weakest(Living(player).FindAll(a => a != u));
                            if (wk != null) { wk.baseAtk += add; wk.baseDef += add; wk.currentDef += add; u.monTotalBuff += add; }
                        }
                        HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                    }
                }
            }
        }

        public static void OnBurnTick(PlayerState burnerSide)
        {
            foreach (var u in Living(burnerSide))
            {
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa != null && pa.kind == "mon_f_548_phantom_ember" && OnceTurn(u, "548_ember"))
                    {
                        var woundedFire = Living(burnerSide).FindAll(a => IsFire(a) && a.currentDef < a.baseDef && a.antiHealTurns <= 0);
                        MonsterInstance tgt = null;
                        if (woundedFire.Count > 0)
                        {
                            woundedFire.Sort((a, b) => (a.currentDef - a.baseDef).CompareTo(b.currentDef - b.baseDef));
                            tgt = woundedFire[0];
                        }
                        else if (u.currentDef < u.baseDef && u.antiHealTurns <= 0) tgt = u;
                        if (tgt != null) RestoreDef(tgt, pa.v1 > 0 ? pa.v1 : 3);
                    }
                }
            }
        }

        // =====================================================================
        // 4. COMBAT ATTACK / DR / CAP / RETALIATE / OVERKILL
        // =====================================================================
        public static int GetAttackBonusDamage(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || attacker.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops == null || ops.passives == null) return 0;
            int bonus = 0;
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                if (pa.kind == "mon_f_498_magma_core" && OnceTurn(attacker, "498_core"))
                {
                    int bCnt = Living(defSide).FindAll(e => e.burnTurns > 0).Count;
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 8, bCnt * (pa.v1 > 0 ? pa.v1 : 2));
                }
                else if (pa.kind == "mon_f_541_spectral_rider" && attacker.monStealthAmbushReady && attacker.stealthTurns > 0)
                {
                    if (OnceMatch(attacker, "541_ambush"))
                    {
                        attacker.monStealthAmbushReady = false;
                        bonus += pa.v1 > 0 ? pa.v1 : 6;
                        attacker.mon541PendingBurn = pa.burn > 0 ? pa.burn : 6;
                    }
                }
                else if (pa.kind == "mon_f_568_pit_overkill" && defender != null && defender.burnTurns > 0)
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                }
                else if (pa.kind == "mon_w_625_hand_predator" && OnceTurn(attacker, "625_hand"))
                {
                    int hA = atkSide != null && atkSide.hand != null ? atkSide.hand.Count : 0;
                    int hD = defSide != null && defSide.hand != null ? defSide.hand.Count : 0;
                    if (hA > hD) bonus += pa.v1 > 0 ? pa.v1 : 3;
                }
                else if (pa.kind == "mon_w_660_open_charger")
                {
                    int sl = SlotOf(atkSide, attacker);
                    if (defSide != null && defSide.slots != null && sl >= 0 && sl < defSide.slots.Length && (defSide.slots[sl] == null || !defSide.slots[sl].IsOccupied))
                        bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_n_672_feral_contagion" && defender != null && (defender.poisonDmg > 0 || defender.contagionTurns > 0) && OnceTurn(attacker, "672_bite"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                }
                else if (pa.kind == "mon_n_716_pack_frenzy" && attacker.currentDef >= attacker.baseDef)
                {
                    bonus += pa.v2 > 0 ? pa.v2 : 3;
                }
                else if (pa.kind == "mon_n_720_venom_talon" && defender != null && (defender.poisonDmg > 0 || defender.rootedTurns > 0) && OnceTurn(attacker, "720_talon"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_n_688_blight_stalker" && attacker.monStealthAmbushReady && attacker.stealthTurns > 0 && defender != null && (defender.poisonDmg > 0 || defender.contagionTurns > 0) && OnceMatch(attacker, "688_ambush"))
                {
                    attacker.monStealthAmbushReady = false;
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                }
                else if (pa.kind == "mon_n_762_plague_fangs" && defender != null && defender.poisonDmg > 0 && OnceTurn(attacker, "762_fang"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_e_973_faultline_hound" && defender != null && (IsWeakened(defender) || HasFrozenLane(defSide)) && OnceTurn(attacker, "973_hound"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_e_976_fault_breaker" && defender != null && attacker.currentDef > defender.currentDef && OnceTurn(attacker, "976_def"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_e_971_chasm_whisper" && attacker.monStealthAmbushReady && attacker.stealthTurns > 0 && OnceMatch(attacker, "971_ambush"))
                {
                    attacker.monStealthAmbushReady = false;
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                    if (defender != null) ApplyWeaken(defender, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (pa.kind == "mon_e_1052_monolith_empress" && attacker.currentDef >= 20)
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                }
                else if (pa.kind == "mon_e_1051_rift_step" && defender != null && (HasFrozenLane(defSide) || IsWeakened(defender)) && OnceTurn(attacker, "1051_step"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_i_872_shatter_spear" && defender != null && (defender.frozenTurns > 0 || defender.disarmTurns > 0) && OnceTurn(attacker, "872_spear"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_i_874_frostbite_skewer" && defender != null && IsWeakened(defender) && OnceTurn(attacker, "874_bonus"))
                {
                    bonus += pa.v2 > 0 ? pa.v2 : 3;
                }
                else if (pa.kind == "mon_i_888_cryo_stinger" && defender != null && defender.GetEffectiveAtk(null) < (defender.data != null ? defender.data.atk : defender.baseAtk) && OnceTurn(attacker, "888_bonus"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 2;
                }
                else if (pa.kind == "mon_i_937_frost_carapace_ambush" && defender != null && attacker.IsStealthed && attacker.monStealthAmbushReady)
                {
                    if ((IsImpaired(defender) || IsWeakened(defender)) && OnceMatch(attacker, "937_ambush"))
                        bonus += pa.v1 > 0 ? pa.v1 : 6;
                    attacker.monStealthAmbushReady = false;
                }
                else if (pa.kind == "mon_i_952_avalanche_charge" && defender != null && (IsIceTriggerImpaired(defender) || defender.GetEffectiveAtk(null) < (defender.data != null ? defender.data.atk : defender.baseAtk)) && OnceTurn(attacker, "952_avalanche"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                    StripOnePositiveBuff(defender);
                }
                else if (pa.kind == "mon_i_959_permafrost_apex" && defender != null && IsImpaired(defender) && OnceTurn(attacker, "959_apex"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                    RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (pa.kind == "mon_el_782_thunder_club_surge" && defender != null && atkSide != null && atkSide.monManualSkillsTurn >= 1 && OnceTurn(attacker, "782_surge"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_el_799_storm_raider_rush" && defender != null && IsSilencedOrLocked(defender) && OnceTurn(attacker, "799_rush"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                }
                else if (pa.kind == "mon_el_781_thunder_hoof_momentum" && defender != null && attacker.skillsUsedThisTurn >= 1 && OnceTurn(attacker, "781_hoof"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    ApplyTempDef(attacker, pa.v2 > 0 ? pa.v2 : 3);
                }
                else if (pa.kind == "mon_d_1107_curse_feeder_fang" && defender != null && HasDarkCurse(defender) && OnceTurn(attacker, "1107_fang"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                }
                else if (pa.kind == "mon_d_1074_fallen_lance_leech" && defender != null && HasDarkCurse(defender) && OnceTurn(attacker, "1074_lance"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (pa.kind == "mon_d_1145_void_star_momentum" && defender != null && IsDarkArenaActive() && HasDarkCurse(defender) && OnceTurn(attacker, "1145_void"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_d_1144_serpent_hex_amplifier" && defender != null)
                {
                    int cCnt = Mathf.Min(pa.cap > 0 ? pa.cap : 3, DarkCurseCount(defender));
                    if (cCnt > 0 && OnceTurn(attacker, "1144_hex"))
                        bonus += cCnt * (pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (pa.kind == "mon_l_1171_sun_stinger_purity" && defender != null && OnceTurn(attacker, "1171_stinger"))
                {
                    if (IsPureUnit(attacker)) bonus += pa.v1 > 0 ? pa.v1 : 3;
                    if (HpGe70(atkSide)) defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 2);
                }
                else if (pa.kind == "mon_l_1203_radiant_gate_strike" && defender != null && (defender.blindTurns > 0 || defender.GetEffectiveAtk(null) > attacker.GetEffectiveAtk(null)) && OnceTurn(attacker, "1203_gate"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_l_1178_prism_mimic_strike" && defender != null && OnceTurn(attacker, "1178_mimic"))
                {
                    bool stp = StripOnePositiveBuff(defender);
                    if (stp || HpGe70(atkSide)) { bonus += pa.v1 > 0 ? pa.v1 : 3; RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 3); }
                }
                else if (pa.kind == "mon_l_1233_purity_reaver" && defender != null && IsPureUnit(attacker) && atkSide != null && defSide != null && atkSide.currentHp > defSide.currentHp && OnceTurn(attacker, "1233_reaver"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_l_1224_radiant_stinger_judgment" && defender != null && IsPureUnit(attacker) && (defender.blindTurns > 0 || defender.GetEffectiveAtk(null) >= 14) && OnceTurn(attacker, "1224_judge"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                }
                else if (pa.kind == "mon_a_1293_astral_wind_gap" && defender != null && OppLaneEmpty(defSide, SlotOf(atkSide, attacker)) && OnceTurn(attacker, "1293_gap"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                    var wk = Weakest(Living(defSide));
                    if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v2 > 0 ? pa.v2 : 2, attacker);
                }
                else if (pa.kind == "mon_a_1288_raptor_high_dive" && defender != null && (OppLaneEmpty(defSide, SlotOf(atkSide, attacker)) || EmptyLaneCount(atkSide) >= 2) && OnceTurn(attacker, "1288_dive"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_a_1273_manticore_gale_pounce" && defender != null && (attacker.monRelocatedTurn == CurrentTurn || OppLaneEmpty(defSide, SlotOf(atkSide, attacker))) && OnceTurn(attacker, "1273_pounce"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_a_1314_disarray_predator" && defender != null && (attacker.monRelocatedTurn == CurrentTurn || OppLaneEmpty(defSide, SlotOf(atkSide, attacker))) && OnceTurn(attacker, "1314_pred"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    if (defender.IsBarrier)
                    {
                        int bp = Mathf.Max(1, ((attacker.GetEffectiveAtk(null) + bonus) * (pa.pct > 0 ? pa.pct : 35)) / 100);
                        defSide?.TakeLeaderDamage(bp);
                    }
                }
                else if (pa.kind == "mon_a_1354_open_channel_pounce" && defender != null && (attacker.monRelocatedTurn == CurrentTurn || OppLaneEmpty(defSide, SlotOf(atkSide, attacker))) && OnceTurn(attacker, "1354_pounce"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                }
                // === SAND ELEMENT-PATH ATTACK BONUS ===
                else if (pa.kind == "mon_s_1408_bleeding_scorpion_fang" && defender != null && defender.bleedTurns > 0 && OnceTurn(attacker, "1408_fang"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                }
                else if (pa.kind == "mon_s_1391_desert_wound_hunter" && defender != null && IsWounded(defender) && OnceTurn(attacker, "1391_hunt"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                }
                else if (pa.kind == "mon_s_1461_dune_viper_stalker" && defender != null && (IsWounded(defender) || defender.bleedTurns > 0) && OnceTurn(attacker, "1461_viper"))
                {
                    bonus += (IsWounded(defender) && defender.bleedTurns > 0) ? (pa.v2 > 0 ? pa.v2 : 7) : (pa.v1 > 0 ? pa.v1 : 4);
                }
                else if (pa.kind == "mon_s_1466_sand_blood_drinker" && defender != null && defender.bleedTurns > 0 && OnceTurn(attacker, "1466_drink"))
                {
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 4);
                    RestoreDefWithHooks(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 4);
                }
                else if (pa.kind == "mon_s_1387_scouring_storm_authority" && defender != null && (IsSandArenaActive() || defender.bleedTurns > 0 || defender.blindTurns > 0) && OnceTurn(attacker, "1387_auth"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                    StripOnePositiveBuff(defender);
                }
                else if (pa.kind == "mon_s_1388_desert_piercer_lance" && defender != null && IsWounded(defender) && OnceTurn(attacker, "1388_lance"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                }
                else if (pa.kind == "mon_s_1437_sanguine_waste_hunger" && defender != null && (IsWounded(defender) || defender.bleedTurns > 0) && OnceTurn(attacker, "1437_hunger"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                    RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (pa.kind == "mon_s_1409_trilobite_piercing_horn" && defender != null && (IsWounded(defender) || defender.rootedTurns > 0) && OnceTurn(attacker, "1409_horn"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                }
            }
            bonus += TribeMechanicsEngine.GetAttackBonusDamage(atkSide, defSide, attacker, defender);
            if (defender != null)
            {
                defender.monPreVuln = defender.vulnerableTurns > 0;
                defender.monWasDarkCursedDeath = HasDarkCurse(defender);
            }
            return bonus;
        }

        public static void OnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender, int dmg, int dealt, int defPreDef, bool defWasBurning, bool defWasPoisoned = false, bool defWasRooted = false, bool defWasImpaired = false, bool defWasWeakened = false)
        {
            if (attacker == null) return;
            if (attacker.mon541PendingBurn > 0)
            {
                int bAmt = attacker.mon541PendingBurn;
                attacker.mon541PendingBurn = 0;
                if (defender != null && defender.IsAlive) ApplyBurn(defender, bAmt, 2);
            }
            if (attacker.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops == null || ops.passives == null) return;

            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                string k = pa.kind;
                if (k == "mon_f_477_cinder_leech")
                {
                    if (defender != null && defender.IsAlive) ApplyBurn(defender, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2);
                    if (defWasBurning && OnceTurn(attacker, "477_leech"))
                    {
                        RestoreDef(attacker, pa.v2 > 0 ? pa.v2 : 3);
                        HealLeader(atkSide, pa.hp > 0 ? pa.hp : 2);
                    }
                }
                else if (k == "mon_f_559_timber_cleave" && defender != null)
                {
                    int splash = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 50)) / 100);
                    var adj = AdjUnits(defSide, SlotOf(defSide, defender));
                    foreach (var au in adj)
                        if (au.IsAlive) DamageUnit(defSide, atkSide, au, splash, attacker);
                    if (defWasBurning && OnceTurn(attacker, "559_spread"))
                        foreach (var au in adj)
                            if (au.IsAlive && au.burnTurns <= 0) ApplyBurn(au, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "mon_f_522_chimera_pressure" && defender != null && defender.IsAlive && OnceTurn(attacker, "522_pressure"))
                {
                    ApplyBurn(defender, pa.v1 > 0 ? pa.v1 : 6, pa.dur > 0 ? pa.dur : 2);
                    ApplyWeaken(defender, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (k == "mon_f_506_cerberus_twin" && defender != null && defender.IsAlive)
                {
                    ApplyBurn(defender, pa.v1 > 0 ? pa.v1 : 6, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "mon_f_568_pit_overkill" && defender != null && !defender.IsAlive)
                {
                    int overflow = Mathf.Max(0, dmg - defPreDef);
                    if (overflow > 0) defSide?.TakeLeaderDamage(overflow);
                }
                else if (k == "mon_f_529_scorch_hunter" && defender != null && !defender.IsAlive && defWasBurning && OnceTurn(attacker, "529_hunter"))
                {
                    defSide?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 6);
                }
                else if (k == "mon_f_506_unquenchable_maw" && defender != null && !defender.IsAlive && OnceTurn(attacker, "506_maw"))
                {
                    RestoreDef(attacker, pa.v1 > 0 ? pa.v1 : 8);
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 8);
                }
                else if (k == "mon_w_593_undertow_push" && defender != null && defender.IsAlive && OnceTurn(attacker, "593_push"))
                {
                    bool moved = false;
                    if (defender.rootedTurns <= 0 && defSide != null && defSide.slots != null)
                    {
                        int sl = SlotOf(defSide, defender);
                        foreach (int nsl in new[] { sl - 1, sl + 1 })
                        {
                            if (nsl >= 0 && nsl < defSide.slots.Length && defSide.slots[nsl] != null && !defSide.slots[nsl].IsOccupied && !defSide.IsSlotLocked(nsl))
                            {
                                var oldSlot = defender.currentSlot;
                                if (oldSlot != null) oldSlot.ClearSlot();
                                defSide.slots[nsl].PlaceMonster(defender);
                                moved = true;
                                break;
                            }
                        }
                    }
                    if (moved) ApplyWeaken(defender, pa.v1 > 0 ? pa.v1 : 2);
                    else DamageUnit(defSide, atkSide, defender, pa.v2 > 0 ? pa.v2 : 3, attacker);
                }
                else if (k == "mon_w_625_undertow_siphon" && dealt > 0 && OnceTurn(attacker, "625_siphon"))
                {
                    RestoreDef(attacker, pa.v1 > 0 ? pa.v1 : 2);
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 2);
                }
                else if (k == "mon_w_626_viper_fang" && defender != null && defender.IsAlive && !defender.statusImmune)
                {
                    defender.poisonDmg = Mathf.Max(defender.poisonDmg, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (k == "mon_w_594_tide_spellblade" && attacker.mon594SpellTurn == CurrentTurn && OnceTurn(attacker, "594_face"))
                {
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                }
                else if (k == "mon_w_589_crimson_siphon" && defender != null && !defender.IsAlive && OnceTurn(attacker, "589_siphon"))
                {
                    RestoreDef(attacker, pa.v1 > 0 ? pa.v1 : 6);
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 6);
                    DrawExtraCard(atkSide, defSide);
                }
                else if (k == "mon_n_672_feral_contagion" && defender != null && defender.IsAlive)
                {
                    ApplyContagion(defender, pa.dur > 0 ? pa.dur : 3);
                }
                else if (k == "mon_n_675_grave_spore" && defender != null)
                {
                    if (defender.IsAlive) ApplyPoison(defender, pa.v1 > 0 ? pa.v1 : 3);
                    else if (defWasPoisoned && OnceTurn(attacker, "675_kill"))
                    {
                        RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                        defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                }
                else if (k == "mon_n_715_bramble_chain" && defender != null)
                {
                    int splash = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                    foreach (var au in AdjUnits(defSide, SlotOf(defSide, defender)))
                        if (au.IsAlive) DamageUnit(defSide, atkSide, au, splash, attacker);
                    if (defWasRooted && OnceTurn(attacker, "715_root"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, cap - attacker.monTotalBuff);
                        if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                        RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                    }
                }
                else if (k == "mon_n_746_emerald_venom" && defender != null)
                {
                    if (defender.IsAlive) ApplyPoison(defender, pa.v1 > 0 ? pa.v1 : 3);
                    if (defWasPoisoned && OnceTurn(attacker, "746_splash"))
                        foreach (var au in AdjUnits(defSide, SlotOf(defSide, defender)))
                            if (au.IsAlive) DamageUnit(defSide, atkSide, au, pa.splash > 0 ? pa.splash : 5, attacker);
                }
                else if (k == "mon_n_748_trample_entangled" && defender != null && OnceTurn(attacker, "748_trample"))
                {
                    if (defender.IsAlive) ApplyWeaken(defender, pa.v1 > 0 ? pa.v1 : 3);
                    if (defWasRooted) RestoreDefWithHooks(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 5);
                }
                else if (k == "mon_n_762_plague_fangs" && defender != null && defender.IsAlive)
                {
                    ApplyPoison(defender, 3);
                    ApplyContagion(defender, pa.dur > 0 ? pa.dur : 3);
                }
                else if (k == "mon_e_973_faultline_hound" && defender != null && !defender.IsAlive && OnceTurn(attacker, "973_kill"))
                {
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "mon_e_974_stone_parry" && defender != null && defender.IsAlive && OnceTurn(attacker, "974_parry"))
                {
                    ApplyWeaken(defender, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if ((k == "mon_e_1014_tomb_cleave" || k == "mon_e_1052_monolith_empress") && defender != null)
                {
                    int splash = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                    foreach (var au in AdjUnits(defSide, SlotOf(defSide, defender)))
                        if (au.IsAlive) DamageUnit(defSide, atkSide, au, splash, attacker);
                }
                else if (k == "mon_e_976_fault_breaker" && defender != null && (defender.IsBarrier || IsTaunt(defender)) && OnceTurn(attacker, "976_face"))
                {
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                }
                else if (k == "mon_e_1011_gravity_gaze" && defender != null && IsWeakened(defender) && OnceTurn(attacker, "1011_gaze"))
                {
                    if (defender.IsAlive) StripOnePositiveBuff(defender);
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, (pa.cap > 0 ? pa.cap : 6) - attacker.monTotalBuff);
                    if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                }
                else if (k == "mon_e_971_shatter_kill" && defender != null && !defender.IsAlive && OnceTurn(attacker, "971_kill"))
                {
                    LockLeftmostEmptyLane(defSide, pa.dur > 0 ? pa.dur : 1);
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                }
                else if (k == "mon_i_874_frostbite_skewer" && defender != null && defender.IsAlive && !IsUnitStatusImmune(defSide, defender) && OnceTurn(attacker, "874_wk"))
                {
                    ApplyWeaken(defender, pa.v1 > 0 ? pa.v1 : 2);
                }
                else if (k == "mon_i_888_cryo_stinger" && defender != null && defender.IsAlive && !IsUnitStatusImmune(defSide, defender) && defWasWeakened && OnceTurn(attacker, "888_lock"))
                {
                    ApplySkillLock(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "mon_i_913_frostfire_ravager" && defender != null && !defender.IsAlive && (defWasImpaired || defWasWeakened) && OnceTurn(attacker, "913_kill"))
                {
                    int cap = pa.cap > 0 ? pa.cap : 9;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - attacker.monTotalBuff));
                    if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                }
                else if (k == "mon_i_920_chilled_soul_harvest" && defender != null && !defender.IsAlive && (defWasImpaired || defWasWeakened) && OnceTurn(attacker, "920_kill"))
                {
                    DrawExtraCard(atkSide, defSide);
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                }
                else if (k == "mon_i_952_siege_pierce" && defender != null && !defender.IsAlive)
                {
                    int overflow = Mathf.Max(0, dmg - defPreDef);
                    if (overflow > 0) defSide?.TakeLeaderDamage(overflow);
                }
                else if (k == "mon_i_959_permafrost_apex" && defender != null && defender.IsAlive && !defWasImpaired && !IsUnitStatusImmune(defSide, defender) && OnceTurn(attacker, "959_apex"))
                {
                    ApplyWeaken(defender, pa.v3 > 0 ? pa.v3 : 3);
                }
                else if (k == "mon_el_808_runic_arc_bolt" && defender != null && OnceTurn(attacker, "808_arc"))
                {
                    var others = Living(defSide).FindAll(e => e != defender);
                    var wk = Weakest(others);
                    if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v1 > 0 ? pa.v1 : 3, attacker);
                    else defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 2);
                }
                else if (k == "mon_el_797_cyclops_storm_beam" && defender != null && !defender.IsAlive && OnceTurn(attacker, "797_beam"))
                {
                    var rem = Living(defSide);
                    if (rem.Count > 0)
                    {
                        var wk = Weakest(rem);
                        if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v1 > 0 ? pa.v1 : 5, attacker);
                        defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else defSide?.TakeLeaderDamage(pa.empty_dmg > 0 ? pa.empty_dmg : 6);
                }
                else if (k == "mon_el_800_circuit_overload" && defender != null && !defender.IsAlive && atkSide != null && atkSide.monManualSkillsTurn >= 1 && OnceTurn(attacker, "800_over"))
                {
                    atkSide.currentMana += pa.mana > 0 ? pa.mana : 1;
                    DrawExtraCard(atkSide, defSide);
                }
                else if (k == "mon_el_796_multi_arm_static_lock" && defender != null && OnceTurn(attacker, "796_lock"))
                {
                    if (defender.IsAlive) ApplySkillLock(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                    int dsl = SlotOf(defSide, defender);
                    foreach (int asl in new[] { dsl - 1, dsl + 1 })
                    {
                        var ae = OppUnit(defSide, asl);
                        if (ae != null) { DamageUnit(defSide, atkSide, ae, pa.splash > 0 ? pa.splash : 4, attacker); break; }
                    }
                }
            }
            if (attacker.mon816PierceTurn == CurrentTurn && defender != null && !defender.IsAlive)
            {
                int ov = Mathf.Max(0, dmg - defPreDef);
                if (ov > 0) defSide?.TakeLeaderDamage(ov);
            }
            if (attacker.silencedTurns <= 0)
            {
                bool preDc = defender != null && defender.monWasDarkCursedDeath;
                bool preV = defender != null && defender.monPreVuln;
                var dops = V2CardMechanicsEngine.GetMonsterOps(attacker);
                if (dops?.passives != null)
                {
                    foreach (var pa in dops.passives)
                    {
                        if (pa == null) continue;
                        string k = pa.kind ?? "";
                        if (k == "mon_d_1089_baleful_gaze" && defender != null && OnceTurn(attacker, "1089_gaze"))
                        {
                            if (preV) defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                            else if (defender.IsAlive) ApplyVulnerable(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "mon_d_1091_venom_shadow_stinger" && defender != null && defender.IsAlive && !defender.IsBarrier && OnceTurn(attacker, "1091_sting"))
                        {
                            if (!IsUnitStatusImmune(defSide, defender)) ApplyContagion(defender, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (k == "mon_d_1108_marked_for_execution" && defender != null && !defender.IsAlive && preDc && OnceTurn(attacker, "1108_mark"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 9;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - attacker.monTotalBuff));
                            if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                        else if (k == "mon_d_1150_shadow_raptor_swoop" && defender != null && defender.IsAlive && OnceTurn(attacker, "1150_swoop"))
                        {
                            StripOnePositiveBuff(defender);
                            ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2);
                        }
                        else if (k == "mon_d_1129_blood_blade_siphon" && defender != null && !defender.IsAlive && preDc && OnceTurn(attacker, "1129_siphon"))
                        {
                            HealLeader(atkSide, pa.hp > 0 ? pa.hp : 6);
                            int cap = pa.cap > 0 ? pa.cap : 8;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - attacker.monTotalBuff));
                            if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                        }
                        else if (k == "mon_d_1169_dread_lancer_pierce" && defender != null && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "mon_l_1256_dawn_edge_discipline" && defender != null && !defender.IsAlive && IsPureUnit(attacker) && OnceTurn(attacker, "1256_disc"))
                        {
                            HealLeader(atkSide, pa.hp > 0 ? pa.hp : 5);
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                        else if (k == "mon_l_1262_archon_righteous_pierce" && defender != null && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "mon_a_1300_cyclone_shield_bash" && defender != null && defender.IsAlive && OnceTurn(attacker, "1300_bash"))
                        {
                            if (PushAdjLeftFirst(defSide, atkSide, defender))
                            {
                                if (defender.IsAlive) ApplyDisarm(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                            }
                            else if (defender.IsAlive) DamageUnit(defSide, atkSide, defender, pa.v1 > 0 ? pa.v1 : 4, attacker);
                        }
                        else if (k == "mon_a_1354_locust_swarm_pierce" && defender != null && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        // === SAND ELEMENT-PATH ON-ATTACK-AFTER ===
                        else if (k == "mon_s_1408_bleeding_scorpion_fang" && defender != null && defender.IsAlive && OnceTurn(attacker, "1408_fang"))
                        {
                            ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (k == "mon_s_1391_desert_wound_hunter" && defender != null && !defender.IsAlive && defPreDef < defender.baseDef && OnceTurn(attacker, "1391_kill"))
                        {
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                        }
                        else if (k == "mon_s_1414_dune_fortress_fall" && defender != null && OnceTurn(attacker, "1414_fall"))
                        {
                            if (defender.IsAlive)
                            {
                                StripOnePositiveBuff(defender);
                                ApplyRoot(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                            }
                            if (defPreDef < defender.baseDef)
                            {
                                var wk = Weakest(Living(defSide).FindAll(e => e != defender));
                                if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v1 > 0 ? pa.v1 : 4, attacker);
                            }
                        }
                        else if (k == "mon_s_1421_bleeding_sand_ink" && defender != null && !defender.IsAlive && (defPreDef < defender.baseDef || defender.monWasWoundedBleedDeath) && OnceTurn(attacker, "1421_ink"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - attacker.monTotalBuff));
                            if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                            DrawExtraCard(atkSide, defSide);
                        }
                        else if ((k == "mon_s_1388_desert_piercer_lance" || k == "mon_s_1409_trilobite_piercing_horn") && defender != null && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                    }
                }
            }
            TribeMechanicsEngine.OnAttackAfter(atkSide, defSide, attacker, defender, dmg, dealt, defPreDef, defWasRooted);
            if (defender != null && defender.IsAlive) { defender.monWasDarkCursedDeath = false; defender.monPreVuln = false; }
        }

        public static int GetCombatDmgReduce(PlayerState defSide, MonsterInstance defender, MonsterInstance attacker)
        {
            if (defender == null) return 0;
            int red = 0;
            if (defender.silencedTurns <= 0 && attacker != null && attacker.burnTurns > 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (ops != null && ops.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa != null && pa.kind == "mon_f_486_superheated_plate" && OnceTurn(defender, "486_dr"))
                        {
                            red += pa.v2 > 0 ? pa.v2 : 5;
                            break;
                        }
                    }
                }
            }
            if (defender.mon613FirstDr > 0)
            {
                red += defender.mon613FirstDr;
                defender.mon613FirstDr = 0;
            }
            if (defender.monTempDr > 0) red += defender.monTempDr;
            if (defender.silencedTurns <= 0 && defSide != null && defSide.hand != null && defSide.hand.Count >= 4)
            {
                var dops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (dops != null && dops.passives != null)
                {
                    foreach (var pa in dops.passives)
                        if (pa != null && pa.kind == "mon_w_637_silt_plating" && OnceTurn(defender, "637_dr")) { red += pa.dr > 0 ? pa.dr : 4; break; }
                }
            }
            if (defender.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(defender, "mon_w_658_fortress_soul"))
                red += 3;
            bool has543 = false, has650 = false, has1040 = false;
            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
            {
                if (adj.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (aops == null || aops.passives == null) continue;
                if (!has543 && aops.passives.Exists(p => p != null && p.kind == "mon_f_543_cavalry_bastion")) { red += 3; has543 = true; }
                if (!has650 && aops.passives.Exists(p => p != null && p.kind == "mon_w_650_brood_shell")) { red += 3; has650 = true; }
                if (!has1040 && aops.passives.Exists(p => p != null && (p.kind == "mon_e_1040_stone_hide" || p.kind == "mon_d_1137_dark_hide_vanguard" || p.kind == "mon_l_1254_citadel_of_radiance"))) { red += 2; has1040 = true; }
            }
            if (defender.silencedTurns <= 0)
            {
                var dops2 = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (dops2?.passives != null)
                {
                    foreach (var pa in dops2.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "mon_l_1213_pearl_shell_sanctuary" || pa.kind == "mon_s_1428_dune_queen_mirage" || pa.kind == "mon_s_1439_desert_titan_citadel")
                            red += pa.dr > 0 ? pa.dr : 3;
                    }
                }
            }
            red += TribeMechanicsEngine.GetCombatDmgReduce(defSide, defender);
            return red;
        }

        public static int GetCombatDmgCap(MonsterInstance defender)
        {
            if (defender == null) return 0;
            int cap = defender.monTempCap;
            if (defender.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (ops != null && ops.passives != null)
                {
                    foreach (var pa in ops.passives)
                        if (pa != null && (pa.kind == "mon_f_504_prism_cap" || pa.kind == "mon_e_1038_granite_cap" || pa.kind == "mon_el_868_leviathan_static_citadel" || pa.kind == "mon_l_1269_redeemed_overlord_citadel" || pa.kind == "mon_a_1353_immortal_mist_citadel" || pa.kind == "mon_s_1463_dune_empress_citadel"))
                        {
                            int v = pa.v1 > 0 ? pa.v1 : 14;
                            cap = cap <= 0 ? v : Mathf.Min(cap, v);
                        }
                }
            }
            int trCap = TribeMechanicsEngine.GetCombatDmgCap(defender);
            if (trCap > 0) cap = cap <= 0 ? trCap : Mathf.Min(cap, trCap);
            return cap;
        }

        public static void OnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender != null && defender.IsAlive && actualDealt > 0) defender.monSurvivedOppTurn = true;
            if (attacker == null || !attacker.IsAlive) return;
            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
            {
                if (adj.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                if (aops != null && aops.passives != null && aops.passives.Exists(p => p != null && p.kind == "mon_f_543_cavalry_bastion"))
                {
                    if (OnceTurn(defender, "543_adj_burn")) ApplyBurn(attacker, 5, 2);
                    break;
                }
            }
            if (defender == null || defender.silencedTurns > 0) return;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops == null || ops.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                if (pa.kind == "mon_f_474_wing_gust" && defender.IsAlive && OnceTurn(defender, "474_gust"))
                {
                    bool wasB = attacker.burnTurns > 0;
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, defender);
                    if (wasB && attacker.IsAlive) ApplyWeaken(attacker, pa.v2 > 0 ? pa.v2 : 3);
                }
                else if (pa.kind == "mon_f_486_superheated_plate" && OnceTurn(defender, "486_ret"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 5, defender);
                }
                else if (pa.kind == "mon_f_504_mirror_refract" && actualDealt > 0)
                {
                    int refl = Mathf.Max(1, Mathf.RoundToInt(actualDealt * (pa.pct > 0 ? pa.pct : 35) / 100f));
                    DamageUnit(atkSide, defSide, attacker, refl, defender);
                    if (attacker.IsAlive && attacker.burnTurns > 0 && OnceTurn(defender, "504_ext"))
                        ExtendBurnDirect(attacker, 1, pa.cap > 0 ? pa.cap : 4);
                }
                else if (pa.kind == "mon_w_624_suffocating_undertow" && defender.IsAlive && OnceTurn(defender, "624_under"))
                {
                    ApplyWeaken(attacker, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (pa.kind == "mon_w_629_coral_reflect" && actualDealt > 0)
                {
                    int refl = Mathf.Max(1, Mathf.RoundToInt(actualDealt * (pa.pct > 0 ? pa.pct : 25) / 100f));
                    DamageUnit(atkSide, defSide, attacker, refl, defender);
                }
                else if (pa.kind == "mon_w_637_silt_plating" && actualDealt > 0 && defSide != null && defSide.hand != null && defSide.hand.Count >= 4 && OnceTurn(defender, "637_pois"))
                {
                    if (!attacker.statusImmune) attacker.poisonDmg = Mathf.Max(attacker.poisonDmg, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (pa.kind == "mon_n_718_ooze_split" && defender.IsAlive && !defender.monOnceMatch.Contains("718_split"))
                {
                    if (defSide != null && defSide.slots != null)
                    {
                        bool hasEmpty = false;
                        for (int sl = 0; sl < defSide.slots.Length; sl++)
                            if (defSide.slots[sl] != null && !defSide.slots[sl].IsOccupied && !defSide.IsSlotLocked(sl)) { hasEmpty = true; break; }
                        if (hasEmpty && OnceMatch(defender, "718_split"))
                        {
                            SpawnNatureToken(defSide, "Toxic Ooze", 4, 9, "Abyssals");
                            ApplyPoison(attacker, pa.v1 > 0 ? pa.v1 : 3);
                        }
                    }
                }
                else if (pa.kind == "mon_n_705_overgrown_grasp" && OnceTurn(defender, "705_grasp"))
                {
                    if (!attacker.statusImmune) attacker.rootedTurns = Mathf.Max(attacker.rootedTurns, pa.dur > 0 ? pa.dur : 1);
                }
                else if (pa.kind == "mon_n_770_naga_scales" && defender.IsAlive && OnceTurn(defender, "770_naga"))
                {
                    ApplyPoison(attacker, pa.v1 > 0 ? pa.v1 : 3);
                    RestoreDefWithHooks(defSide, defender, pa.v2 > 0 ? pa.v2 : 3);
                }
                else if (pa.kind == "mon_e_974_granite_guard" && defender.IsAlive && OnceTurn(defender, "974_guard"))
                {
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, (pa.cap > 0 ? pa.cap : 6) - defender.monTotalBuff);
                    if (add > 0) { defender.baseDef += add; defender.currentDef += add; defender.monTotalBuff += add; }
                }
                else if (pa.kind == "mon_e_985_granite_sting" && defender.IsAlive && OnceTurn(defender, "985_sting"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 3, defender);
                    var wkAdj = Weakest(AdjUnits(defSide, SlotOf(defSide, defender)));
                    if (wkAdj != null) ApplyTempDef(wkAdj, pa.v2 > 0 ? pa.v2 : 3);
                }
                else if (pa.kind == "mon_e_1013_steadfast_spear" && defender.IsAlive && OnceTurn(defender, "1013_spear"))
                {
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, (pa.cap > 0 ? pa.cap : 9) - defender.monTotalBuff);
                    if (add > 0) { defender.baseAtk += add; defender.monTotalBuff += add; }
                    defender.monTempDr = Mathf.Max(defender.monTempDr, pa.dr > 0 ? pa.dr : 2);
                }
                else if (pa.kind == "mon_e_1012_iron_centipede" && defender.IsAlive && OnceTurn(defender, "1012_centi"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, defender);
                    if (attacker.IsAlive && !attacker.IsBarrier && !attacker.statusImmune)
                        attacker.baseAtk = Mathf.Max(1, attacker.baseAtk - (pa.v2 > 0 ? pa.v2 : 2));
                }
                else if (pa.kind == "mon_e_1029_cliff_roost" && defender.IsAlive && OnceTurn(defender, "1029_roost"))
                {
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, (pa.cap > 0 ? pa.cap : 6) - defender.monTotalBuff);
                    if (add > 0)
                    {
                        var st = Strongest(Living(defSide).FindAll(a => IsEarth(a) && !a.IsBarrier));
                        if (st != null) { st.baseAtk += add; st.baseDef += add; st.currentDef += add; defender.monTotalBuff += add; }
                    }
                }
                else if (pa.kind == "mon_e_1065_counter_quake" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "1065_quake"))
                {
                    int refl = Mathf.Max(1, Mathf.RoundToInt(actualDealt * (pa.pct > 0 ? pa.pct : 35) / 100f));
                    DamageUnit(atkSide, defSide, attacker, refl, defender);
                    var wkO = Weakest(Living(defSide).FindAll(a => a != defender));
                    if (wkO != null) ApplyTempDef(wkO, pa.v1 > 0 ? pa.v1 : 4);
                }
            }
            if (defender.mon694ReflectPct > 0 && actualDealt > 0 && attacker.IsAlive)
            {
                int refl = Mathf.Max(1, Mathf.RoundToInt(actualDealt * defender.mon694ReflectPct / 100f));
                DamageUnit(atkSide, defSide, attacker, refl, defender);
            }
            if (defender != null && defender.silencedTurns <= 0)
            {
                var iops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (iops?.passives != null)
                {
                    foreach (var pa in iops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "mon_i_917_frosthound_bulwark" && defender.IsAlive && attacker != null && attacker.IsAlive && OnceTurn(defender, "917_bulwark"))
                        {
                            if (!IsUnitStatusImmune(atkSide, attacker)) ApplyWeaken(attacker, pa.v1 > 0 ? pa.v1 : 3);
                            DamageUnit(atkSide, defSide, attacker, pa.v2 > 0 ? pa.v2 : 3, defender);
                        }
                        else if (pa.kind == "mon_i_906_mind_frost_lullaby" && defender.IsAlive && OnceTurn(defender, "906_lullaby"))
                        {
                            if (attacker != null && attacker.IsAlive) ApplySleep(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                            RestoreDefWithHooks(defSide, defender, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (pa.kind == "mon_i_911_mirror_frost_reflect" && actualDealt > 0 && attacker != null && attacker.IsAlive)
                        {
                            int reflI = Mathf.Max(1, (actualDealt * (pa.pct > 0 ? pa.pct : 30)) / 100);
                            DamageUnit(atkSide, defSide, attacker, reflI, defender);
                        }
                        else if (pa.kind == "mon_i_961_numbing_fang" && OnceTurn(defender, "961_fang"))
                        {
                            if (attacker != null && attacker.IsAlive) ApplyDisarm(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                            if (defender.IsAlive) RestoreDefWithHooks(defSide, defender, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (pa.kind == "mon_el_776_rift_capacitor" && defender.IsAlive && OnceTurn(defender, "776_cap"))
                        {
                            var others = Living(defSide).FindAll(a => a != defender);
                            var elO = others.FindAll(IsElectric);
                            var ally = elO.Count > 0 ? Strongest(elO) : Strongest(others);
                            if (ally != null) ally.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                            var wk = Weakest(Living(atkSide));
                            if (wk != null) DamageUnit(atkSide, defSide, wk, pa.v1 > 0 ? pa.v1 : 3, defender);
                        }
                        else if (pa.kind == "mon_el_859_ocular_arc_ward" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "859_ward"))
                        {
                            if (attacker != null && attacker.IsAlive)
                            {
                                int reflE = Mathf.Max(1, (actualDealt * (pa.pct > 0 ? pa.pct : 30)) / 100);
                                DamageUnit(atkSide, defSide, attacker, reflE, defender);
                            }
                            int faceE = IsElectricArenaActive() ? (pa.face_f > 0 ? pa.face_f : 5) : (pa.face > 0 ? pa.face : 3);
                            atkSide?.TakeLeaderDamage(faceE);
                        }
                        else if (pa.kind == "mon_el_837_thunder_cavalry_bulwark" && defender.IsAlive && OnceTurn(defender, "837_bulwark"))
                        {
                            RestoreDefWithHooks(defSide, defender, pa.v1 > 0 ? pa.v1 : 4);
                            var others = Living(defSide).FindAll(a => a != defender);
                            var elO = others.FindAll(IsElectric);
                            var ally = elO.Count > 0 ? Strongest(elO) : Strongest(others);
                            if (ally != null) ally.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            if (IsElectricArenaActive() && attacker != null && attacker.IsAlive)
                                DamageUnit(atkSide, defSide, attacker, pa.v2 > 0 ? pa.v2 : 5, defender);
                        }
                        else if (pa.kind == "mon_d_1085_wail_of_frailty" && defender.IsAlive && attacker != null && attacker.IsAlive && OnceTurn(defender, "1085_wail"))
                        {
                            ApplyVulnerable(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (pa.kind == "mon_d_1133_abyssal_shell_agony" && defender.IsAlive && OnceTurn(defender, "1133_agony"))
                        {
                            if (attacker != null && attacker.IsAlive)
                            {
                                ApplyVulnerable(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                                ApplyAntiHeal(atkSide, attacker, 2);
                            }
                            HealLeader(defSide, pa.hp > 0 ? pa.hp : 4);
                        }
                        else if (pa.kind == "mon_d_1161_immortal_horned_bulwark" && defender.IsAlive && actualDealt > 0 && attacker != null && attacker.IsAlive && OnceTurn(defender, "1161_refl"))
                        {
                            int reflD = Mathf.Max(1, (actualDealt * (pa.pct > 0 ? pa.pct : 30)) / 100);
                            DamageUnit(atkSide, defSide, attacker, reflD, defender);
                        }
                        else if (pa.kind == "mon_l_1226_mirage_scale_glare" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "1226_glare"))
                        {
                            if (attacker != null && attacker.IsAlive) ApplyBlind(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                            HealLeader(defSide, pa.hp > 0 ? pa.hp : 3);
                        }
                        else if (pa.kind == "mon_l_1254_citadel_of_radiance" && defender.IsAlive && actualDealt > 0 && attacker != null && attacker.IsAlive && IsLightArenaActive() && OnceTurn(defender, "1254_refl"))
                        {
                            int reflL = Mathf.Max(1, (actualDealt * (pa.pct > 0 ? pa.pct : 30)) / 100);
                            DamageUnit(atkSide, defSide, attacker, reflL, defender);
                        }
                        else if (pa.kind == "mon_l_1265_sanctified_queen_bulwark" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "1265_bulwark"))
                        {
                            CleanseOneWithHooks(defSide, atkSide, defender);
                            HealLeader(defSide, pa.hp > 0 ? pa.hp : 4);
                        }
                        else if (pa.kind == "mon_l_1269_redeemed_overlord_citadel" && defender.IsAlive && actualDealt > 0 && attacker != null && attacker.IsAlive && OnceTurn(defender, "1269_refl"))
                        {
                            int reflOv = Mathf.Max(1, (actualDealt * (pa.pct > 0 ? pa.pct : 30)) / 100);
                            DamageUnit(atkSide, defSide, attacker, reflOv, defender);
                        }
                        else if (pa.kind == "mon_a_1280_ogre_gust_exhale" && defender.IsAlive && actualDealt > 0 && attacker != null && attacker.IsAlive && OnceTurn(defender, "1280_gust"))
                        {
                            if (!PushAdjLeftFirst(atkSide, defSide, attacker) && attacker.IsAlive)
                                DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, defender);
                        }
                        // === SAND ELEMENT-PATH ON-COMBAT-DEFENDED (actualDealt > 0 strictly!) ===
                        else if (pa.kind == "mon_s_1405_sandstone_bulwark" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "1405_bulwark"))
                        {
                            if (attacker != null && attacker.IsAlive) ApplyRoot(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                            RestoreDefWithHooks(defSide, defender, pa.v1 > 0 ? pa.v1 : 2);
                        }
                        else if (pa.kind == "mon_s_1428_dune_queen_mirage" && defender.IsAlive && actualDealt > 0 && attacker != null && attacker.IsAlive && OnceTurn(defender, "1428_mirage"))
                        {
                            DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 3, defender);
                            if (attacker.IsAlive) ApplyBleed(atkSide, attacker, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (pa.kind == "mon_s_1463_reflective_sand_glare" && defender.IsAlive && actualDealt > 0 && OnceTurn(defender, "1463_glare"))
                        {
                            if (attacker != null && attacker.IsAlive && !attacker.IsBarrier)
                            {
                                ApplyBlind(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                                ApplyBleed(atkSide, attacker, 3);
                            }
                            HealLeader(defSide, pa.hp > 0 ? pa.hp : 4);
                        }
                    }
                }
            }
            TribeMechanicsEngine.OnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
        }

        // =====================================================================
        // 5. LAST BREATH / DEATH / REBIRTH
        // =====================================================================
        public static void OnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit = null)
        {
            if (u == null) return;
            bool wasBurning = u.burnTurns > 0 || u.burnDmg > 0 || u.monWasBurningDeath;

            if (u.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops != null && ops.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "mon_f_479_lb_ember")
                        {
                            if (Living(opp).Exists(e => e.burnTurns > 0))
                                HealLeader(owner, pa.hp > 0 ? pa.hp : 6);
                            var st = Strongest(Living(opp));
                            if (st != null) ApplyBurn(st, pa.v1 > 0 ? pa.v1 : 5, pa.dur > 0 ? pa.dur : 2);
                        }
                        else if (pa.kind == "mon_f_541_armor_rupture")
                        {
                            var eu = OppUnit(opp, SlotOf(owner, u));
                            if (eu != null)
                            {
                                bool euB = eu.burnTurns > 0;
                                DamageUnit(opp, owner, eu, pa.v1 > 0 ? pa.v1 : 7, u);
                                if (euB) opp?.TakeLeaderDamage(pa.v2 > 0 ? pa.v2 : 5);
                            }
                        }
                        else if (pa.kind == "mon_f_474_phoenix_rebirth" && !u.monRebirthUsed && OnceMatch(u, "474_rebirth"))
                        {
                            int sl = SlotOf(owner, u);
                            if (owner != null && owner.slots != null && sl >= 0 && sl < owner.slots.Length && !owner.slots[sl].IsOccupied && u.data != null)
                            {
                                int pct = pa.pct > 0 ? pa.pct : 50;
                                var rev = new MonsterInstance(u.data, CurrentTurn)
                                {
                                    baseAtk = Mathf.Max(1, (u.data.atk * pct + 50) / 100),
                                    baseDef = Mathf.Max(1, (u.data.def * pct + 50) / 100),
                                    monRebirthUsed = true
                                };
                                rev.currentDef = rev.baseDef;
                                rev.monOnceMatch.Add("474_rebirth");
                                owner.slots[sl].PlaceMonster(rev);
                            }
                        }
                        else if (pa.kind == "mon_w_619_albatross_return")
                        {
                            DrawExtraCard(owner, opp);
                            if (owner != null && owner.hand != null && owner.hand.Count >= 5)
                            {
                                var wk = Weakest(Living(owner).FindAll(a => a.currentDef < a.baseDef && a.antiHealTurns <= 0));
                                if (wk != null) RestoreDef(wk, pa.v1 > 0 ? pa.v1 : 3);
                            }
                        }
                        else if (pa.kind == "mon_w_658_fortress_soul" && owner != null && !owner.mon658SoulDone)
                        {
                            owner.mon658SoulDone = true;
                            if (owner.hand != null && owner.hand.Count < owner.maxHandSize && u.data != null)
                                owner.hand.Add(u.data);
                        }
                        else if (pa.kind == "mon_n_704_sprout_legacy")
                        {
                            var wNat = Living(owner).FindAll(a => IsNature(a) && a.currentDef < a.baseDef && a.antiHealTurns <= 0);
                            var wAny = Living(owner).FindAll(a => a.currentDef < a.baseDef && a.antiHealTurns <= 0);
                            var pool = wNat.Count > 0 ? wNat : wAny;
                            if (pool.Count > 0)
                            {
                                pool.Sort((a, b) => (a.currentDef - a.baseDef).CompareTo(b.currentDef - b.baseDef));
                                RestoreDefWithHooks(owner, pool[0], pa.v1 > 0 ? pa.v1 : 4);
                            }
                            var st = Strongest(Living(opp));
                            if (st != null && !st.statusImmune) st.rootedTurns = Mathf.Max(st.rootedTurns, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (pa.kind == "mon_n_734_spore_brood")
                        {
                            for (int i = 0; i < (pa.v1 > 0 ? pa.v1 : 2); i++) SpawnNatureToken(owner, "Nature Sprout", 4, 8);
                            var st = Strongest(Living(opp));
                            if (st != null) ApplyContagion(st, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (pa.kind == "mon_n_739_grave_bloom")
                        {
                            if (owner != null && !owner.mon739GraveDone && owner.graveyard != null)
                            {
                                owner.mon739GraveDone = true;
                                CardData best = null;
                                foreach (var gd in owner.graveyard)
                                {
                                    if (gd != null && gd.id != 739 && !gd.is_barrier && string.Equals(gd.element, "Nature", StringComparison.OrdinalIgnoreCase) && string.Equals(gd.card_type, "monster", StringComparison.OrdinalIgnoreCase))
                                        if (best == null || gd.tier_num > best.tier_num || (gd.tier_num == best.tier_num && (gd.atk + gd.def) > (best.atk + best.def)))
                                            best = gd;
                                }
                                if (best != null && owner.hand != null && owner.hand.Count < owner.maxHandSize)
                                {
                                    owner.graveyard.Remove(best);
                                    owner.hand.Add(best);
                                }
                            }
                            var st = Strongest(Living(opp));
                            if (st != null) ApplyPoison(st, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (pa.kind == "mon_e_977_ossuary_rebirth" && !u.monRebirthUsed && OnceMatch(u, "977_rebirth"))
                        {
                            int sl = SlotOf(owner, u);
                            if (owner != null && owner.slots != null && sl >= 0 && sl < owner.slots.Length && !owner.slots[sl].IsOccupied && u.data != null)
                            {
                                int pct = pa.pct > 0 ? pa.pct : 50;
                                var rev = new MonsterInstance(u.data, CurrentTurn)
                                {
                                    baseAtk = Mathf.Max(1, (u.data.atk * pct + 50) / 100),
                                    baseDef = Mathf.Max(1, (u.data.def * pct + 50) / 100),
                                    monRebirthUsed = true
                                };
                                rev.currentDef = rev.baseDef;
                                rev.monOnceMatch.Add("977_rebirth");
                                owner.slots[sl].PlaceMonster(rev);
                            }
                            LockLeftmostEmptyLane(opp, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (pa.kind == "mon_el_773_voltaic_revenant_rebirth" && !u.monRebirthUsed)
                        {
                            int sl = SlotOf(owner, u);
                            if (owner != null && owner.slots != null && sl >= 0 && sl < owner.slots.Length && !owner.slots[sl].IsOccupied && !owner.IsSlotLocked(sl) && u.data != null && OnceMatch(u, "773_rebirth"))
                            {
                                var rev = new MonsterInstance(u.data, CurrentTurn) { baseAtk = 5, baseDef = 20, monRebirthUsed = true };
                                rev.currentDef = 20;
                                rev.monOnceMatch.Add("773_rebirth");
                                owner.slots[sl].PlaceMonster(rev);
                                var valid = SortStrongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                                for (int i = 0; i < Mathf.Min(2, valid.Count); i++)
                                    ApplySkillLock(opp, valid[i], pa.dur > 0 ? pa.dur : 1);
                            }
                        }
                        else if (pa.kind == "mon_s_1453_dune_dragon_rebirth" && !u.monRebirthUsed)
                        {
                            int sl = SlotOf(owner, u);
                            if (owner != null && owner.slots != null && sl >= 0 && sl < owner.slots.Length && !owner.slots[sl].IsOccupied && !owner.IsSlotLocked(sl) && u.data != null && OnceMatch(u, "1453_rebirth"))
                            {
                                var rev = new MonsterInstance(u.data, CurrentTurn) { baseAtk = 9, baseDef = 14, monRebirthUsed = true };
                                rev.currentDef = 14;
                                rev.monOnceMatch.Add("1453_rebirth");
                                owner.slots[sl].PlaceMonster(rev);
                                foreach (var eu in Living(opp)) if (eu.IsAlive) DamageUnit(opp, owner, eu, pa.v1 > 0 ? pa.v1 : 5, rev);
                            }
                        }
                    }
                }
            }

            if (owner != null)
            {
                foreach (var au in Living(owner))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    if (V2CardMechanicsEngine.UnitHasPassiveKind(au, "mon_w_614_drowned_lantern") && OnceTurn(au, "614_lantern"))
                    {
                        DrawExtraCard(owner, opp);
                        var wk = Weakest(Living(owner));
                        if (wk != null) ApplyTempDef(wk, 4);
                    }
                    if (V2CardMechanicsEngine.UnitHasPassiveKind(au, "mon_n_726_colony_sustenance") && OnceTurn(au, "726_sust"))
                    {
                        var wounded = Living(owner).FindAll(x => x.currentDef < x.baseDef && x.antiHealTurns <= 0);
                        if (wounded.Count > 0)
                        {
                            wounded.Sort((a, b) => (a.currentDef - a.baseDef).CompareTo(b.currentDef - b.baseDef));
                            RestoreDefWithHooks(owner, wounded[0], 4);
                        }
                        HealLeader(owner, 4);
                    }
                    if (V2CardMechanicsEngine.UnitHasPassiveKind(au, "mon_n_767_overgrowth_queen") && OnceTurn(au, "767_queen"))
                    {
                        SpawnNatureToken(owner, "Nature Sprout", 4, 8);
                        int add = Mathf.Min(2, 8 - au.monTotalBuff);
                        if (add > 0)
                        {
                            var stOther = Strongest(Living(owner).FindAll(x => x != au));
                            if (stOther != null) { stOther.baseAtk += add; stOther.baseDef += add; stOther.currentDef += add; au.monTotalBuff += add; }
                        }
                    }
                }
            }

            if (wasBurning && opp != null)
            {
                foreach (var au in Living(opp))
                {
                    if (!au.IsAlive || au.silencedTurns > 0) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (ops == null || ops.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "mon_f_534_exec_furnace" && OnceTurn(au, "534_furnace"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 9;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, cap - au.monTotalBuff);
                            if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                        }
                        else if (pa.kind == "mon_f_564_warlord_reckoning" && OnceTurn(au, "564_reckon"))
                        {
                            foreach (var eu in Living(owner)) ApplyWeaken(eu, pa.v1 > 0 ? pa.v1 : 3);
                            opp.DrawCard();
                        }
                    }
                }
            }
            bool wasImpDead = u != null && (IsImpaired(u) || u.monWasImpairedDeath);
            if (wasImpDead && opp != null)
                OnFreezeShatter(opp);
            if (killerUnit != null && killerUnit.IsAlive && killerUnit.silencedTurns <= 0 && u != null && (wasImpDead || IsWeakened(u)))
            {
                var kops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
                if (kops?.passives != null)
                {
                    foreach (var pa in kops.passives)
                    {
                        if (pa != null && pa.kind == "mon_i_950_absolute_zero_executioner" && OnceTurn(killerUnit, "950_exec"))
                        {
                            owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 8);
                            DrawExtraCard(opp, owner);
                        }
                    }
                }
            }
            bool wasDcDead = u != null && (HasDarkCurse(u) || u.monWasDarkCursedDeath);
            if (wasDcDead && opp != null)
            {
                foreach (var au in Living(opp))
                {
                    if (au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "mon_d_1132_carrion_curse_feast" && OnceTurn(au, "1132_feast"))
                        {
                            var others = Living(opp).FindAll(x => x != au);
                            var dkO = others.FindAll(IsDark);
                            var tgt = dkO.Count > 0 ? Strongest(dkO) : Strongest(others);
                            if (tgt != null) tgt.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            DrawExtraCard(opp, owner);
                        }
                    }
                }
                if (killerUnit != null && killerUnit.IsAlive && killerUnit.silencedTurns <= 0)
                {
                    var kops2 = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
                    if (kops2?.passives != null)
                    {
                        foreach (var pa in kops2.passives)
                        {
                            if (pa != null && pa.kind == "mon_d_1110_fallen_monolith_pact" && OnceTurn(killerUnit, "1110_pact"))
                            {
                                HealLeader(opp, pa.hp > 0 ? pa.hp : 8);
                                owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 8);
                            }
                        }
                    }
                }
            }

            // === SAND ELEMENT-PATH ON-UNIT-DEATH (PRE-LETHAL SNAPSHOT STRICTLY!) ===
            if (u.monWasWoundedBleedDeath && opp != null)
            {
                foreach (var au in Living(opp))
                {
                    if (au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "mon_s_1435_desert_bone_harvest" && OnceTurn(au, "1435_harvest"))
                        {
                            HealLeader(opp, pa.hp > 0 ? pa.hp : 4);
                            var others = Living(opp).FindAll(x => x != au);
                            var sO = others.FindAll(IsSand);
                            var tgt = sO.Count > 0 ? Strongest(sO) : Strongest(others);
                            if (tgt != null) tgt.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            DrawExtraCard(opp, owner);
                        }
                    }
                }
                if (killerUnit != null && killerUnit.IsAlive && killerUnit.silencedTurns <= 0)
                {
                    var kops3 = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
                    if (kops3?.passives != null)
                    {
                        foreach (var pa in kops3.passives)
                        {
                            if (pa != null && pa.kind == "mon_s_1468_devour_wounded_prey" && OnceTurn(killerUnit, "1468_devour"))
                            {
                                int cap = pa.cap > 0 ? pa.cap : 9;
                                int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - killerUnit.monTotalBuff));
                                if (add > 0) { killerUnit.baseAtk += add; killerUnit.monTotalBuff += add; }
                                owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                            }
                        }
                    }
                }
            }
            TribeMechanicsEngine.OnUnitDeath(owner, opp, u, killerUnit);
        }

        // =====================================================================
        // 6. ACTIVE SKILLS (`mon_*`)
        // =====================================================================
        public static CombatSystem.AbilityTargetMode GetActiveTargetMode(string kind)
        {
            switch (kind)
            {
                case "mon_f_489_scorchfang":
                case "mon_f_472_spark_arrow":
                case "mon_f_514_ashen_shroud":
                case "mon_f_508_hellfire_exec":
                case "mon_f_475_predator_blaze":
                case "mon_f_534_chain_cleave":
                case "mon_w_616_mana_siphon":
                case "mon_w_608_riptide_cleaver":
                case "mon_w_624_banish_recall":
                case "mon_w_589_mist_fang":
                case "mon_w_629_nullify_essence":
                case "mon_w_650_bulwark_slam":
                case "mon_n_674_wither_claw":
                case "mon_n_720_mark_of_rot":
                case "mon_n_688_plague_cleave":
                case "mon_n_752_twin_fang":
                case "mon_n_762_pandemic_exec":
                case "mon_e_986_crag_slam":
                case "mon_e_990_armor_crack":
                case "mon_e_1011_gravitic_crush":
                case "mon_e_971_rift_exec":
                case "mon_e_1051_portal_shatter":
                case "mon_i_907_frost_tip_volley":
                case "mon_i_913_glacial_shatter":
                case "mon_i_918_glacial_sonic_dive":
                case "mon_i_908_valkyrie_shatter_execute":
                case "mon_i_952_fortress_shatter":
                case "mon_i_950_sovereign_shatter_fang":
                case "mon_el_798_volt_mandible_snap":
                case "mon_el_805_neuro_volt_sting":
                case "mon_el_863_sovereign_volt_exec":
                case "mon_d_1082_blight_root_ambush":
                case "mon_d_1089_blood_eye_beam":
                case "mon_d_1074_searing_eclipse_thrust":
                case "mon_d_1144_blood_coil_siphon":
                case "mon_d_1169_curse_reaper_coup":
                case "mon_d_1110_judgement_fallen_sanctum":
                case "mon_l_1188_prism_core_smite":
                case "mon_l_1250_radiant_phalanx_charge":
                case "mon_l_1233_star_ink_judgment":
                case "mon_l_1263_tide_of_light_breach":
                case "mon_l_1224_gilded_hive_needle":
                case "mon_l_1262_sovereign_radiant_verdict":
                case "mon_a_1334_jetstream_surge":
                case "mon_a_1273_wind_tail_leap":
                case "mon_a_1331_spirit_gale_banish":
                case "mon_s_1408_jagged_dune_sting":
                case "mon_s_1432_verdict_perishing_sands":
                case "mon_s_1433_imp_quicksand_trap":
                case "mon_s_1421_searing_dune_hex":
                case "mon_s_1441_pinning_spear_strike":
                case "mon_s_1447_night_bleed_claw":
                case "mon_s_1447_crimson_mirage_exec":
                case "mon_s_1468_pinning_burrow_ambush":
                case "mon_s_1468_desert_devour_jaws":
                    return CombatSystem.AbilityTargetMode.SingleEnemy;
                default:
                    return CombatSystem.AbilityTargetMode.None;
            }
        }

        public static bool CanUseActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op)
        {
            if (u == null || op == null) return false;
            if (!string.IsNullOrEmpty(op.kind) && op.kind.StartsWith("tr_")) return TribeMechanicsEngine.CanUseActive(player, opponent, u, op);
            if (op.kind == "mon_f_539_ember_cocoon") return !u.monOnceMatch.Contains("539_cocoon");
            if (op.kind == "mon_w_637_seabed_cocoon") return !u.monOnceMatch.Contains("637_cocoon");
            if (op.kind == "mon_n_726_colony_cocoon") return !u.monOnceMatch.Contains("726_cocoon");
            if (op.kind == "mon_e_990_stone_cocoon") return !u.monOnceMatch.Contains("990_cocoon");
            if (op.kind == "mon_i_937_cryo_chitin_cocoon") return !u.monOnceMatch.Contains("937_cocoon");
            if (op.kind == "mon_el_798_static_chitin_cocoon") return !u.monOnceMatch.Contains("798_cocoon");
            if (op.kind == "mon_d_1130_shadow_carapace_cocoon") return !u.monOnceMatch.Contains("1130_cocoon");
            if (op.kind == "mon_l_1224_chrysalis_of_dawn") return !u.monOnceMatch.Contains("1224_cocoon");
            if (op.kind == "mon_a_1369_sky_silk_cocoon") return !u.monOnceMatch.Contains("1369_cocoon");
            if (op.kind == "mon_s_1409_gilded_sand_cocoon") return !u.monOnceMatch.Contains("1409_cocoon");
            if (op.kind == "mon_f_564_ashen_link") return Living(opponent).Count >= 2;
            if (op.kind == "mon_f_564_formation_breaker") return Living(opponent).Exists(e => e.burnTurns > 0);
            if (op.kind == "mon_w_612_ebb_recall") return Living(player).Exists(a => a != u && !a.IsBarrier);
            return true;
        }

        public static void OnExtraDraw(PlayerState player, PlayerState opponent)
        {
            if (player == null) return;
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_w_575_cave_echo" && OnceTurn(u, "575_echo"))
                    {
                        HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                        var wounded = Living(player).FindAll(a => a.currentDef < a.baseDef && a.antiHealTurns <= 0);
                        if (wounded.Count > 0)
                        {
                            wounded.Sort((a, b) => (a.currentDef - a.baseDef).CompareTo(b.currentDef - b.baseDef));
                            RestoreDef(wounded[0], pa.v1 > 0 ? pa.v1 : 2);
                        }
                    }
                    else if (pa.kind == "mon_w_649_bone_tide" && OnceTurn(u, "649_bone"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 9;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, cap - u.monTotalBuff);
                        if (add > 0)
                        {
                            var others = Living(player).FindAll(a => a != u && !a.IsBarrier);
                            var wOthers = others.FindAll(IsWater);
                            var tgt = wOthers.Count > 0 ? Strongest(wOthers) : Strongest(others);
                            if (tgt != null)
                            {
                                tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add;
                                u.monTotalBuff += add;
                            }
                        }
                        opponent?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                    }
                }
            }
            TribeMechanicsEngine.OnExtraDraw(player, opponent);
        }

        public static void OnSpellCast(PlayerState player, PlayerState opponent)
        {
            if (player == null) return;
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "mon_w_594_tide_spellblade" && OnceTurn(u, "594_spell"))
                    {
                        u.tempTurnAtk += pa.v1 > 0 ? pa.v1 : 3;
                        u.mon594SpellTurn = CurrentTurn;
                    }
                    else if (pa.kind == "mon_w_631_scribes_flow" && OnceTurn(u, "631_flow"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) ApplyWeaken(st, pa.v1 > 0 ? pa.v1 : 2);
                    }
                    else if (pa.kind == "mon_w_591_high_tide" && OnceTurn(u, "591_tide"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        if (player.hand != null && player.hand.Count < cap) DrawExtraCard(player, opponent);
                        else u.tempTurnAtk += pa.v1 > 0 ? pa.v1 : 3;
                    }
                }
            }
            TribeMechanicsEngine.OnSpellCast(player, opponent);
        }

        public static void OnEnemyBounce(PlayerState sourceOwner)
        {
            if (sourceOwner == null) return;
            foreach (var u in Living(sourceOwner))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops == null || ops.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa != null && pa.kind == "mon_w_604_tidal_spear" && OnceTurn(u, "604_spear"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 9;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, cap - u.monTotalBuff);
                        if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                    }
                }
            }
        }

        private static MonsterInstance PickEnemy(PlayerState opponent, int explicitSlot)
        {
            if (opponent != null && opponent.slots != null && explicitSlot >= 0 && explicitSlot < opponent.slots.Length)
            {
                var m = opponent.slots[explicitSlot]?.currentMonster;
                if (m != null && m.IsAlive && !m.IsSpy && m.cocoonTurns <= 0 && !m.IsAbilityImmune) return m;
            }
            return Strongest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
        }

        public static bool ExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            if (u == null || op == null || string.IsNullOrEmpty(op.kind)) return false;
            if (!CanUseActive(player, opponent, u, op)) return false;
            string k = op.kind;
            int mySlot = SlotOf(player, u);

            if (k == "mon_f_473_carapace_sting")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var eu = OppUnit(opponent, mySlot);
                if (eu != null) ApplyBurn(eu, op.v2 > 0 ? op.v2 : 4, op.dur > 0 ? op.dur : 2);
                return true;
            }
            if (k == "mon_f_489_scorchfang")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, t.burnTurns > 0 ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 6), u);
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 6);
                return true;
            }
            if (k == "mon_f_510_cinder_ward")
            {
                u.tauntGranted = true;
                u.monTempTaunt = true;
                var burning = SortStrongest(Living(opponent).FindAll(e => e.burnTurns > 0));
                int cap = op.cap > 0 ? op.cap : 3;
                for (int i = 0; i < Mathf.Min(cap, burning.Count); i++)
                    DamageUnit(opponent, player, burning[i], op.v1 > 0 ? op.v1 : 3, u);
                return true;
            }
            if (k == "mon_f_472_spark_arrow")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) ApplyBurn(t, op.v1 > 0 ? op.v1 : 5, op.dur > 0 ? op.dur : 2);
                var ally = Weakest(Living(player));
                if (ally != null) ApplyTempDef(ally, op.v2 > 0 ? op.v2 : 5);
                return true;
            }
            if (k == "mon_f_514_ashen_shroud")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int dur = op.dur > 0 ? op.dur : 2;
                    ApplyBurn(t, op.v1 > 0 ? op.v1 : 6, dur);
                    if (!t.statusImmune) t.antiHealTurns = Mathf.Max(t.antiHealTurns, dur);
                }
                return true;
            }
            if (k == "mon_f_529_cinder_gore")
            {
                var t = Weakest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
                if (t != null)
                {
                    int dmg = (t.burnTurns > 0 || t.currentDef < t.baseDef) ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8);
                    DamageUnit(opponent, player, t, dmg, u);
                }
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 8);
                return true;
            }
            if (k == "mon_f_548_ash_siphon")
            {
                if (Living(opponent).Exists(e => e.burnTurns > 0))
                {
                    player?.DrawCard();
                    var best = Strongest(Living(player).FindAll(a => !a.IsBarrier));
                    if (best != null) best.tempTurnAtk += op.v1 > 0 ? op.v1 : 3;
                }
                else
                {
                    var wk = Weakest(Living(opponent));
                    if (wk != null) ApplyBurn(wk, op.burn > 0 ? op.burn : 4, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_f_471_flare_extend")
            {
                var burning = Living(opponent).FindAll(e => e.burnTurns > 0);
                if (burning.Count > 0)
                    foreach (var e in burning) ExtendBurnDirect(e, op.v1 > 0 ? op.v1 : 1, op.cap > 0 ? op.cap : 4);
                else
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) ApplyBurn(st, op.burn > 0 ? op.burn : 6, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_f_498_slag_volley")
            {
                var burning = Living(opponent).FindAll(e => e.burnTurns > 0);
                burning.Sort((a, b) => SlotOf(opponent, a).CompareTo(SlotOf(opponent, b)));
                if (burning.Count > 0)
                {
                    int total = op.v1 > 0 ? op.v1 : 9;
                    int n = burning.Count;
                    int baseD = total / n;
                    int rem = total % n;
                    for (int i = 0; i < n; i++)
                    {
                        int d = baseD + (i < rem ? 1 : 0);
                        if (d > 0 && burning[i].IsAlive) DamageUnit(opponent, player, burning[i], d, u);
                    }
                }
                else
                {
                    var t = PickEnemy(opponent, explicitTargetSlot);
                    if (t != null)
                    {
                        DamageUnit(opponent, player, t, op.v2 > 0 ? op.v2 : 7, u);
                        if (t.IsAlive) ApplyBurn(t, op.burn > 0 ? op.burn : 5, op.dur > 0 ? op.dur : 2);
                    }
                }
                return true;
            }
            if (k == "mon_f_508_hellfire_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (t.burnTurns > 0 && t.currentDef <= (op.exec_below > 0 ? op.exec_below : 12))
                    {
                        t.monWasBurningDeath = true;
                        t.barUndyingReady = false;
                        t.undyingTurns = 0;
                        t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 10, u);
                }
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 10);
                return true;
            }
            if (k == "mon_f_539_ember_cocoon")
            {
                if (OnceMatch(u, "539_cocoon"))
                {
                    u.cocoonTurns = 1;
                    u.monCocoonPending = true;
                }
                return true;
            }
            if (k == "mon_f_567_rift_purge")
            {
                bool cleansed = false;
                foreach (var au in Living(player))
                    if (CleanseOneNegative(au)) { cleansed = true; break; }
                if (cleansed)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) ApplyBurn(st, op.v1 > 0 ? op.v1 : 6, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_f_475_stampede")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null)
                {
                    bool wasB = eu.burnTurns > 0;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                    if (wasB) opponent?.TakeLeaderDamage(op.v2 > 0 ? op.v2 : 5);
                }
                else opponent?.TakeLeaderDamage(op.empty_dmg > 0 ? op.empty_dmg : 8);
                return true;
            }
            if (k == "mon_f_475_predator_blaze")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null && !t.statusImmune) t.vulnerableTurns = Mathf.Max(t.vulnerableTurns, op.dur > 0 ? op.dur : 1);
                u.tempTurnAtk += op.v1 > 0 ? op.v1 : 4;
                return true;
            }
            if (k == "mon_f_522_tri_inferno")
            {
                var targets = SortStrongest(Living(opponent));
                int cap = op.cap > 0 ? op.cap : 3;
                for (int i = 0; i < Mathf.Min(cap, targets.Count); i++)
                {
                    var tgt = targets[i];
                    if (!tgt.IsAlive) continue;
                    bool wasB = tgt.burnTurns > 0;
                    int dmg = (op.v1 > 0 ? op.v1 : 5) + (wasB ? (op.v2 > 0 ? op.v2 : 3) : 0);
                    if (wasB) StripOnePositiveBuff(tgt);
                    DamageUnit(opponent, player, tgt, dmg, u);
                }
                return true;
            }
            if (k == "mon_f_534_chain_cleave")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int tslot = SlotOf(opponent, t);
                    var adj = AdjUnits(opponent, tslot);
                    int mainD = (t.rootedTurns > 0 || t.burnTurns > 0) ? (op.v2 > 0 ? op.v2 : 14) : (op.v1 > 0 ? op.v1 : 10);
                    DamageUnit(opponent, player, t, mainD, u);
                    foreach (var au in adj)
                        if (au.IsAlive) DamageUnit(opponent, player, au, op.splash > 0 ? op.splash : 5, u);
                }
                return true;
            }
            if (k == "mon_f_541_headless_reckoning")
            {
                var burning = Living(opponent).FindAll(e => e.burnTurns > 0 && !e.IsAbilityImmune);
                if (burning.Count > 0)
                {
                    var tgt = Strongest(burning);
                    if (tgt != null)
                    {
                        DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 9, u);
                        if (!tgt.IsAlive)
                        {
                            HealLeader(player, op.hp > 0 ? op.hp : 6);
                            CleanseOneNegative(u);
                        }
                    }
                }
                else
                {
                    var wk = Weakest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
                    if (wk != null) DamageUnit(opponent, player, wk, op.v2 > 0 ? op.v2 : 7, u);
                }
                return true;
            }
            if (k == "mon_f_504_refracted_ignite")
            {
                var ens = SortStrongest(Living(opponent));
                if (ens.Exists(e => e.burnTurns > 0))
                {
                    var nonB = ens.FindAll(e => e.burnTurns <= 0);
                    for (int i = 0; i < Mathf.Min(2, nonB.Count); i++)
                        ApplyBurn(nonB[i], op.v1 > 0 ? op.v1 : 6, op.dur > 0 ? op.dur : 2);
                }
                else
                {
                    for (int i = 0; i < Mathf.Min(2, ens.Count); i++)
                        ApplyBurn(ens[i], op.v2 > 0 ? op.v2 : 5, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_f_562_eclipse_lock")
            {
                var burning = Living(opponent).FindAll(e => e.burnTurns > 0);
                if (burning.Count > 0)
                {
                    var tgt = Strongest(burning);
                    if (tgt != null && !tgt.statusImmune) tgt.silencedTurns = Mathf.Max(tgt.silencedTurns, 1);
                    if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + (op.@lock > 0 ? op.@lock : 1));
                }
                else
                {
                    var st = Strongest(Living(opponent));
                    if (st != null)
                    {
                        ApplyBurn(st, op.v1 > 0 ? op.v1 : 6, op.dur > 0 ? op.dur : 2);
                        if (!st.statusImmune) st.skillLockedTurns = Mathf.Max(st.skillLockedTurns, 1);
                    }
                }
                return true;
            }
            if (k == "mon_f_484_twin_comets")
            {
                var ens = Living(opponent);
                var wasBurningList = new List<bool>(ens.Count);
                foreach (var e in ens) wasBurningList.Add(e.burnTurns > 0);
                int faceTotal = 0;
                int faceCap = op.cap > 0 ? op.cap : 12;
                int facePer = op.face > 0 ? op.face : 3;
                for (int i = 0; i < ens.Count; i++)
                {
                    var e = ens[i];
                    if (!e.IsAlive) continue;
                    DamageUnit(opponent, player, e, op.v1 > 0 ? op.v1 : 7, u);
                    if (wasBurningList[i]) faceTotal = Mathf.Min(faceCap, faceTotal + facePer);
                    else if (e.IsAlive) ApplyBurn(e, op.burn > 0 ? op.burn : 6, op.dur > 0 ? op.dur : 2);
                }
                if (faceTotal > 0) opponent?.TakeLeaderDamage(faceTotal);
                return true;
            }
            if (k == "mon_f_564_ashen_link")
            {
                var top2 = SortStrongest(Living(opponent));
                if (top2.Count >= 2)
                {
                    var a = top2[0]; var b = top2[1];
                    if (!a.statusImmune && !b.statusImmune)
                    {
                        a.sharedPainTurns = Mathf.Max(a.sharedPainTurns, 1);
                        a.fateLinkSlot = SlotOf(opponent, b);
                        b.sharedPainTurns = Mathf.Max(b.sharedPainTurns, 1);
                        b.fateLinkSlot = SlotOf(opponent, a);
                    }
                    ApplyBurn(a, op.v1 > 0 ? op.v1 : 6, op.dur > 0 ? op.dur : 2);
                    ApplyBurn(b, op.v1 > 0 ? op.v1 : 6, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_f_564_formation_breaker")
            {
                var tgt = Strongest(Living(opponent).FindAll(e => e.burnTurns > 0));
                if (tgt != null)
                {
                    if (tgt.rootedTurns <= 0 && opponent != null && opponent.slots != null)
                    {
                        int sl = SlotOf(opponent, tgt);
                        foreach (int nsl in new[] { sl - 1, sl + 1 })
                        {
                            if (nsl >= 0 && nsl < opponent.slots.Length && opponent.slots[nsl] != null && !opponent.slots[nsl].IsOccupied && !opponent.IsSlotLocked(nsl))
                            {
                                var oldSlot = tgt.currentSlot;
                                if (oldSlot != null) oldSlot.ClearSlot();
                                opponent.slots[nsl].PlaceMonster(tgt);
                                break;
                            }
                        }
                    }
                    StripAllPositiveBuffs(tgt);
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 8, u);
                }
                return true;
            }
            if (k == "mon_f_506_cataclysm_ignite")
            {
                var burning = Living(opponent).FindAll(e => e.burnTurns > 0);
                int faceTotal = 0;
                int faceCap = op.cap > 0 ? op.cap : 16;
                int facePer = op.face > 0 ? op.face : 4;
                foreach (var e in burning)
                {
                    e.monWasBurningDeath = true;
                    e.burnDmg = 0;
                    e.burnTurns = 0;
                }
                foreach (var e in burning)
                {
                    if (!e.IsAlive) continue;
                    DamageUnit(opponent, player, e, op.v1 > 0 ? op.v1 : 14, u);
                    faceTotal = Mathf.Min(faceCap, faceTotal + facePer);
                }
                if (faceTotal > 0) opponent?.TakeLeaderDamage(faceTotal);
                return true;
            }
            if (k == "mon_f_506_inferno_howl")
            {
                foreach (var au in Living(player))
                    if (IsFire(au) && !au.IsBarrier) au.tempTurnAtk += op.v1 > 0 ? op.v1 : 5;
                foreach (var eu in Living(opponent))
                    ApplyBurn(eu, op.burn > 0 ? op.burn : 6, op.dur > 0 ? op.dur : 2);
                return true;
            }
            if (k == "mon_f_543_molten_lance")
            {
                u.tauntGranted = true;
                u.monTempTaunt = true;
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    bool wasB = st.burnTurns > 0;
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 12, u);
                    if (wasB && st.IsAlive && !st.statusImmune) st.disarmTurns = Mathf.Max(st.disarmTurns, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_f_543_cavalry_rally")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 12);
                RestoreDef(u, op.self_def > 0 ? op.self_def : 10);
                var others = Living(player).FindAll(a => a != u && !a.IsBarrier);
                others.Sort((a, b) =>
                {
                    int c = b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null));
                    return c != 0 ? c : SlotOf(player, a).CompareTo(SlotOf(player, b));
                });
                for (int i = 0; i < Mathf.Min(2, others.Count); i++)
                {
                    others[i].tempTurnAtk += op.atk > 0 ? op.atk : 4;
                    ApplyTempDef(others[i], op.deff > 0 ? op.deff : 6);
                }
                return true;
            }

            // === WATER ACTIVE SKILLS (`mon_w_*`) ===
            if (k == "mon_w_575_hydro_sonar")
            {
                var ally = Weakest(Living(player));
                if (ally != null) ApplyTempDef(ally, op.v1 > 0 ? op.v1 : 3);
                if (player != null && player.currentMana >= 1) HealLeader(player, op.hp > 0 ? op.hp : 4);
                return true;
            }
            if (k == "mon_w_604_riptide_knockback")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null)
                {
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                    if (eu.IsAlive && eu.currentDef <= (op.cap > 0 ? op.cap : 12) && !eu.IsBarrier && eu.rootedTurns <= 0)
                        BounceEnemy(player, opponent, eu);
                }
                return true;
            }
            if (k == "mon_w_616_mana_siphon")
            {
                bool hadLock = opponent != null && opponent.lockedManaNext > 0;
                var t = PickEnemy(opponent, explicitTargetSlot);
                int dmg = hadLock ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 7);
                if (t != null) DamageUnit(opponent, player, t, dmg, u);
                else opponent?.TakeLeaderDamage(dmg);
                if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + (op.@lock > 0 ? op.@lock : 1));
                return true;
            }
            if (k == "mon_w_631_formation_swap")
            {
                var elig = Living(opponent).FindAll(e => e.rootedTurns <= 0);
                if (elig.Count >= 2)
                {
                    var st = Strongest(elig);
                    var wk = Weakest(elig.FindAll(e => e != st));
                    if (st != null && wk != null && opponent != null && opponent.slots != null)
                    {
                        int s1 = SlotOf(opponent, st), s2 = SlotOf(opponent, wk);
                        if (s1 >= 0 && s2 >= 0)
                        {
                            opponent.slots[s1].ClearSlot(); opponent.slots[s2].ClearSlot();
                            opponent.slots[s1].PlaceMonster(wk); opponent.slots[s2].PlaceMonster(st);
                        }
                        if (!st.statusImmune) st.skillLockedTurns = Mathf.Max(st.skillLockedTurns, op.dur > 0 ? op.dur : 1);
                    }
                }
                else
                {
                    var st = Strongest(Living(opponent));
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 6, u);
                        if (st.IsAlive && !st.statusImmune) st.skillLockedTurns = Mathf.Max(st.skillLockedTurns, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "mon_w_596_whirlpool")
            {
                int dmg = (player != null && player.hand != null && player.hand.Count >= 5) ? (op.v2 > 0 ? op.v2 : 7) : (op.v1 > 0 ? op.v1 : 5);
                int wkV = op.weaken > 0 ? op.weaken : 3;
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var eu = OppUnit(opponent, sl);
                    if (eu != null)
                    {
                        DamageUnit(opponent, player, eu, dmg, u);
                        if (eu.IsAlive) ApplyWeaken(eu, wkV);
                    }
                }
                return true;
            }
            if (k == "mon_w_603_purifying_surge")
            {
                int cl = 0;
                if (CleanseOneNegative(u)) cl++;
                var others = Living(player).FindAll(a => a != u);
                others.Sort((a, b) => a.currentDef.CompareTo(b.currentDef));
                foreach (var au in others) if (CleanseOneNegative(au)) { cl++; break; }
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 12, (op.v1 > 0 ? op.v1 : 6) + cl * (op.v2 > 0 ? op.v2 : 3));
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, dmg, u);
                return true;
            }
            if (k == "mon_w_608_riptide_cleaver")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = (opponent != null && opponent.hand != null && opponent.hand.Count < 4) || (t.currentDef > u.currentDef);
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 13) : (op.v1 > 0 ? op.v1 : 9), u);
                }
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 9);
                return true;
            }
            if (k == "mon_w_612_colossus_surge")
            {
                if (player != null && player.hand != null && player.hand.Count >= 4) u.doubleStrike = true;
                else u.tempTurnAtk += op.v1 > 0 ? op.v1 : 4;
                return true;
            }
            if (k == "mon_w_612_ebb_recall")
            {
                var others = Living(player).FindAll(a => a != u && !a.IsBarrier);
                var tgt = Weakest(others);
                if (tgt != null)
                {
                    var oldSlot = tgt.currentSlot;
                    if (oldSlot != null) oldSlot.ClearSlot();
                    if (player != null && player.hand != null && player.hand.Count < player.maxHandSize && tgt.data != null)
                        player.hand.Add(tgt.data);
                }
                HealLeader(player, op.hp > 0 ? op.hp : 6);
                return true;
            }
            if (k == "mon_w_618_monsoon_dive")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null)
                {
                    var adj = AdjUnits(opponent, SlotOf(opponent, eu));
                    StripOnePositiveBuff(eu);
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                    foreach (var au in adj) if (au.IsAlive) DamageUnit(opponent, player, au, op.splash > 0 ? op.splash : 4, u);
                }
                return true;
            }
            if (k == "mon_w_624_banish_recall")
            {
                int costCap = op.cap > 0 ? op.cap : 4;
                var cands = Living(opponent).FindAll(e => !e.IsBarrier && e.data != null && e.data.cost <= costCap && !e.IsAbilityImmune);
                var t = cands.Count > 0 ? Strongest(cands) : PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive && !t.IsBarrier && t.data != null && t.data.cost <= costCap && t.rootedTurns <= 0)
                        BounceEnemy(player, opponent, t);
                }
                return true;
            }
            if (k == "mon_w_589_mist_fang")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool bon = t.poisonDmg > 0 || t.currentDef < t.baseDef;
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 9, u);
                    if (t.IsAlive && !t.statusImmune) t.antiHealTurns = Mathf.Max(t.antiHealTurns, op.dur > 0 ? op.dur : 2);
                    if (bon) HealLeader(player, op.hp > 0 ? op.hp : 5);
                }
                return true;
            }
            if (k == "mon_w_589_bat_ambush")
            {
                u.stealthTurns = Mathf.Max(u.stealthTurns, op.dur > 0 ? op.dur : 2);
                u.monStealthAmbushReady = true;
                var wk = Living(opponent);
                wk.Sort((a, b) => a.currentDef.CompareTo(b.currentDef));
                for (int i = 0; i < Mathf.Min(2, wk.Count); i++)
                    DamageUnit(opponent, player, wk[i], op.v1 > 0 ? op.v1 : 6, u);
                return true;
            }
            if (k == "mon_w_591_deluge_knowledge")
            {
                int h = player != null && player.hand != null ? player.hand.Count : 0;
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 17, (op.v1 > 0 ? op.v1 : 5) + (op.v2 > 0 ? op.v2 : 2) * h);
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, dmg, u);
                return true;
            }
            if (k == "mon_w_629_nullify_essence")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (!t.statusImmune) t.silencedTurns = Mathf.Max(t.silencedTurns, op.dur > 0 ? op.dur : 1);
                    StripOnePositiveBuff(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                }
                return true;
            }
            if (k == "mon_w_637_seabed_cocoon")
            {
                if (OnceMatch(u, "637_cocoon")) { u.cocoonTurns = 1; u.mon637CocoonPending = true; }
                return true;
            }
            if (k == "mon_w_658_tide_wall")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 10);
                RestoreDef(u, op.self_def > 0 ? op.self_def : 8);
                if (player != null && player.hand != null && player.hand.Count >= 5)
                    foreach (var au in Living(player)) if (au != u) ApplyTempDef(au, op.v1 > 0 ? op.v1 : 4);
                return true;
            }
            if (k == "mon_w_660_wave_lance")
            {
                int hP = player != null && player.hand != null ? player.hand.Count : 0;
                int hO = opponent != null && opponent.hand != null ? opponent.hand.Count : 0;
                bool cond = (opponent != null && opponent.lockedManaNext > 0) || (hO < hP);
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, cond ? (op.v2 > 0 ? op.v2 : 15) : (op.v1 > 0 ? op.v1 : 10), u);
                return true;
            }
            if (k == "mon_w_660_twin_rally")
            {
                foreach (var au in Living(player))
                    if (IsWater(au) && !au.IsBarrier) { au.tempTurnAtk += op.v1 > 0 ? op.v1 : 4; CleanseOneNegative(au); }
                return true;
            }
            if (k == "mon_w_615_eclipse_ebb")
            {
                int costCap = op.cap > 0 ? op.cap : 5;
                var elig = Living(opponent).FindAll(e => !e.IsBarrier && e.data != null && e.data.cost <= costCap && e.rootedTurns <= 0);
                if (elig.Count > 0) BounceEnemy(player, opponent, Weakest(elig));
                if (opponent != null)
                {
                    opponent.manaBurnTurns = Mathf.Max(opponent.manaBurnTurns, 1);
                    opponent.manaBurnDmg = Mathf.Max(opponent.manaBurnDmg, op.v2 > 0 ? op.v2 : 4);
                }
                foreach (var eu in Living(opponent))
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                return true;
            }
            if (k == "mon_w_655_leviathan_crush")
            {
                u.tauntGranted = true;
                u.monTempTaunt = true;
                int mainD = Mathf.Min(op.cap > 0 ? op.cap : 20, (u.currentDef * (op.pct > 0 ? op.pct : 35)) / 100);
                int splashD = mainD / 2;
                var ens = SortStrongest(Living(opponent));
                if (ens.Count > 0)
                {
                    var mainT = ens[0];
                    var others = new List<MonsterInstance>();
                    for (int i = 1; i < Mathf.Min(4, ens.Count); i++) others.Add(ens[i]);
                    if (mainD > 0) DamageUnit(opponent, player, mainT, mainD, u);
                    foreach (var ot in others) if (ot.IsAlive && splashD > 0) DamageUnit(opponent, player, ot, splashD, u);
                }
                return true;
            }
            if (k == "mon_w_650_bulwark_slam")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 22, (u.currentDef * (op.pct > 0 ? op.pct : 50)) / 100);
                if (t != null && dmg > 0)
                {
                    DamageUnit(opponent, player, t, dmg, u);
                    if (!t.IsAlive && player != null) player.currentMana += (op.mana > 0 ? op.mana : 2);
                }
                return true;
            }
            if (k == "mon_w_650_brood_deluge")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 14);
                foreach (var au in Living(player)) { CleanseAllNegative(au); ApplyTempDef(au, op.v1 > 0 ? op.v1 : 5); }
                return true;
            }
            if (k == "mon_w_651_prism_shatter")
            {
                int h = player != null && player.hand != null ? player.hand.Count : 0;
                int hO = opponent != null && opponent.hand != null ? opponent.hand.Count : 0;
                bool hadAdv = h > hO;
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 26, (op.v1 > 0 ? op.v1 : 12) + (op.v2 > 0 ? op.v2 : 2) * h);
                int face = Mathf.Min(op.face > 0 ? op.face : 14, 2 * h);
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    DamageUnit(opponent, player, st, dmg, u);
                    if (hadAdv && st.IsAlive && st.currentDef <= (op.exec_below > 0 ? op.exec_below : 10))
                    {
                        st.barUndyingReady = false;
                        st.undyingTurns = 0;
                        st.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, st), st, u);
                    }
                }
                if (face > 0) opponent?.TakeLeaderDamage(face);
                return true;
            }

            // === NATURE ACTIVE SKILLS (`mon_n_*`) ===
            if (k == "mon_n_674_wither_claw")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, (t.rootedTurns > 0 || t.poisonDmg > 0) ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 6);
                return true;
            }
            if (k == "mon_n_696_silk_snare")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var eu = OppUnit(opponent, mySlot);
                if (eu != null && !eu.statusImmune) eu.rootedTurns = Mathf.Max(eu.rootedTurns, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "mon_n_713_vine_bind")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    if (!st.statusImmune) { st.rootedTurns = Mathf.Max(st.rootedTurns, 1); st.antiHealTurns = Mathf.Max(st.antiHealTurns, op.dur > 0 ? op.dur : 2); }
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 5, u);
                }
                return true;
            }
            if (k == "mon_n_720_mark_of_rot")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive && !t.statusImmune) t.vulnerableTurns = Mathf.Max(t.vulnerableTurns, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_n_688_plague_cleave")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool wasP = t.poisonDmg > 0;
                    var adj = AdjUnits(opponent, SlotOf(opponent, t));
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    foreach (var au in adj)
                    {
                        if (!au.IsAlive) continue;
                        DamageUnit(opponent, player, au, op.splash > 0 ? op.splash : 4, u);
                        if (wasP && au.IsAlive) ApplyContagion(au, op.dur > 0 ? op.dur : 3);
                    }
                }
                return true;
            }
            if (k == "mon_n_705_bramble_quake")
            {
                var top2 = SortStrongest(Living(opponent));
                int cnt = Mathf.Min(2, top2.Count);
                var wasR = new bool[cnt];
                for (int i = 0; i < cnt; i++) wasR[i] = top2[i].rootedTurns > 0;
                for (int i = 0; i < cnt; i++)
                {
                    var tgt = top2[i];
                    if (!tgt.IsAlive) continue;
                    if (!tgt.statusImmune) tgt.rootedTurns = Mathf.Max(tgt.rootedTurns, op.dur > 0 ? op.dur : 1);
                    if (wasR[i]) { StripOnePositiveBuff(tgt); DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 7, u); }
                }
                return true;
            }
            if (k == "mon_n_719_algal_bloom")
            {
                int cap = op.cap > 0 ? op.cap : 6;
                foreach (var au in Living(player))
                {
                    if (IsNature(au) && au.currentDef < au.baseDef && au.antiHealTurns <= 0)
                    {
                        int h = RestoreDefWithHooks(player, au, op.v1 > 0 ? op.v1 : 4);
                        if (h > 0 && au.currentDef >= au.baseDef)
                        {
                            int add = Mathf.Min(op.v2 > 0 ? op.v2 : 2, cap - au.mon719BloomUsed);
                            if (add > 0) { au.baseAtk += add; au.baseDef += add; au.currentDef += add; au.mon719BloomUsed += add; }
                        }
                    }
                }
                return true;
            }
            if (k == "mon_n_730_canopy_bulwark")
            {
                u.tauntGranted = true;
                u.monTempTaunt = true;
                int amt = op.v1 > 0 ? op.v1 : 4;
                foreach (var au in Living(player)) if (au.isSummonedSpawn) ApplyTempDef(au, amt);
                var wk = Weakest(Living(player).FindAll(a => a != u && !a.isSummonedSpawn));
                if (wk != null) ApplyTempDef(wk, amt);
                return true;
            }
            if (k == "mon_n_770_marsh_vitality")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 7);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 5);
                var wk = Weakest(AdjUnits(player, mySlot).FindAll(a => a.currentDef < a.baseDef && a.antiHealTurns <= 0));
                if (wk != null) RestoreDefWithHooks(player, wk, op.v1 > 0 ? op.v1 : 5);
                return true;
            }
            if (k == "mon_n_694_thorn_riposte")
            {
                u.tauntGranted = true;
                u.monTempTaunt = true;
                u.mon694ReflectPct = op.pct > 0 ? op.pct : 35;
                var eu = OppUnit(opponent, mySlot);
                if (eu != null) DamageUnit(opponent, player, eu, (eu.rootedTurns > 0 || eu.poisonDmg > 0) ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                return true;
            }
            if (k == "mon_n_726_colony_cocoon")
            {
                if (OnceMatch(u, "726_cocoon")) { u.cocoonTurns = 1; u.mon726CocoonPending = true; }
                return true;
            }
            if (k == "mon_n_736_bramble_eruption")
            {
                var ens = Living(opponent);
                var bon = new bool[ens.Count];
                for (int i = 0; i < ens.Count; i++) bon[i] = ens[i].rootedTurns > 0 || ens[i].poisonDmg > 0;
                for (int i = 0; i < ens.Count; i++)
                    if (ens[i].IsAlive) DamageUnit(opponent, player, ens[i], (op.v1 > 0 ? op.v1 : 6) + (bon[i] ? (op.v2 > 0 ? op.v2 : 4) : 0), u);
                return true;
            }
            if (k == "mon_n_748_jungle_devour")
            {
                var cands = Living(opponent).FindAll(e => !e.IsBarrier && !e.IsAbilityImmune && ((e.data != null && e.data.cost <= 3 && e.currentDef <= 14) || (e.poisonDmg > 0 && e.currentDef <= 16)));
                if (cands.Count > 0)
                {
                    var tgt = Strongest(cands);
                    if (tgt != null)
                    {
                        tgt.barUndyingReady = false; tgt.undyingTurns = 0; tgt.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, tgt), tgt, u);
                        int addA = Mathf.Min(op.atk > 0 ? op.atk : 3, (op.cap > 0 ? op.cap : 6) - u.monTotalBuff);
                        if (addA > 0) { u.baseAtk += addA; u.baseDef += addA * 2; u.currentDef += addA * 2; u.monTotalBuff += addA; }
                    }
                }
                else
                {
                    var wk = Weakest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
                    if (wk != null) DamageUnit(opponent, player, wk, op.v1 > 0 ? op.v1 : 9, u);
                }
                return true;
            }
            if (k == "mon_n_752_twin_fang")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    if (t.IsAlive) { ApplyPoison(t, 3); ApplyContagion(t, op.dur > 0 ? op.dur : 3); }
                }
                return true;
            }
            if (k == "mon_n_752_spore_burst")
            {
                foreach (var eu in Living(opponent))
                {
                    if (!eu.IsAlive) continue;
                    bool hp = eu.poisonDmg > 0, hc = eu.contagionTurns > 0;
                    if (hp || hc) DamageUnit(opponent, player, eu, (hp && hc) ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 5), u);
                }
                return true;
            }
            if (k == "mon_n_734_spore_treason")
            {
                var aff = Living(opponent).FindAll(e => e.poisonDmg > 0 || e.contagionTurns > 0);
                if (aff.Count > 0)
                {
                    var st = Strongest(aff);
                    if (st != null) opponent?.TakeLeaderDamage(Mathf.Min(op.cap > 0 ? op.cap : 18, Mathf.Max(1, st.GetEffectiveAtk(null))));
                }
                else
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) { DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 9, u); if (st.IsAlive) ApplyPoison(st, 3); }
                }
                return true;
            }
            if (k == "mon_n_753_canopy_mirror")
            {
                foreach (var au in Living(player)) if (au.currentDef < au.baseDef) RestoreDefWithHooks(player, au, op.v1 > 0 ? op.v1 : 5);
                var allies = Living(player);
                if (allies.Count >= 4)
                {
                    var top = SortStrongest(allies);
                    for (int i = 0; i < Mathf.Min(2, top.Count); i++) top[i].statusImmuneTurns = Mathf.Max(top[i].statusImmuneTurns, 1);
                }
                return true;
            }
            if (k == "mon_n_739_venom_siphon")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    ApplyWeaken(st, op.v2 > 0 ? op.v2 : 3);
                    if (!st.statusImmune) st.antiHealTurns = Mathf.Max(st.antiHealTurns, op.dur > 0 ? op.dur : 2);
                    int add = Mathf.Min(op.v2 > 0 ? op.v2 : 3, (op.cap > 0 ? op.cap : 9) - u.monTotalBuff);
                    if (add > 0) { u.baseAtk += add; u.monTotalBuff += add; }
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 8, u);
                }
                return true;
            }
            if (k == "mon_n_762_pandemic_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool doExec = (t.poisonDmg > 0 && t.contagionTurns > 0) || (t.poisonDmg > 0 && t.currentDef <= (op.exec_below > 0 ? op.exec_below : 14));
                    if (doExec)
                    {
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 8);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 12, u);
                }
                return true;
            }
            if (k == "mon_n_762_pandemic_surge")
            {
                var ens = Living(opponent);
                var preP = ens.FindAll(e => e.poisonDmg > 0);
                var nonP = SortStrongest(ens.FindAll(e => e.poisonDmg <= 0));
                int cap = op.cap > 0 ? op.cap : 3;
                for (int i = 0; i < Mathf.Min(cap, nonP.Count); i++) ApplyPoison(nonP[i], 3);
                foreach (var tgt in preP) if (tgt.IsAlive) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 8, u);
                return true;
            }
            if (k == "mon_n_744_world_tree")
            {
                int aCnt = Living(player).Count;
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 26, (op.v1 > 0 ? op.v1 : 10) + (op.v2 > 0 ? op.v2 : 3) * aCnt);
                int face = Mathf.Min(op.face > 0 ? op.face : 14, 2 * aCnt);
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, dmg, u);
                if (face > 0) opponent?.TakeLeaderDamage(face);
                foreach (var au in Living(player)) if (au.currentDef < au.baseDef) RestoreDefWithHooks(player, au, op.self_def > 0 ? op.self_def : 5);
                SpawnNatureToken(player, "Nature Sprout", 4, 8);
                return true;
            }
            if (k == "mon_n_767_swarm_assault")
            {
                int aCnt = Living(player).Count;
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 14, (op.v1 > 0 ? op.v1 : 4) + (op.v2 > 0 ? op.v2 : 2) * aCnt);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    DamageUnit(opponent, player, top2[i], dmg, u);
                    if (i == 0 && top2[i].IsAlive && !top2[i].statusImmune) top2[i].silencedTurns = Mathf.Max(top2[i].silencedTurns, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_n_767_great_awakening")
            {
                SpawnNatureToken(player, "Nature Sprout", 4, 8);
                SpawnNatureToken(player, "Nature Sprout", 4, 8);
                foreach (var au in Living(player))
                {
                    au.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                    ApplyTempDef(au, op.deff > 0 ? op.deff : 4);
                    RestoreDefWithHooks(player, au, op.v1 > 0 ? op.v1 : 6);
                }
                return true;
            }

            // === EARTH ACTIVE SKILLS (`mon_e_*`) ===
            if (k == "mon_e_986_crag_slam")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 11, (u.currentDef * (op.pct > 0 ? op.pct : 50)) / 100);
                if (t != null && dmg > 0) DamageUnit(opponent, player, t, dmg, u);
                else if (dmg > 0) opponent?.TakeLeaderDamage(dmg);
                return true;
            }
            if (k == "mon_e_996_stone_lock")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 4, u);
                bool locked = LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                if (!locked && eu != null && eu.IsAlive) ApplyWeaken(eu, op.v2 > 0 ? op.v2 : 3);
                return true;
            }
            if (k == "mon_e_997_gargoyle_impact")
            {
                var eu = OppUnit(opponent, mySlot);
                int oppDef = eu != null ? eu.currentDef : -1;
                ApplyTempDef(u, op.self_def > 0 ? op.self_def : 3);
                if (eu != null) DamageUnit(opponent, player, eu, u.currentDef > oppDef ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                return true;
            }
            if (k == "mon_e_990_armor_crack")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool bon = t.IsBarrier || IsTaunt(t) || HasDr(opponent, t);
                    DamageUnit(opponent, player, t, bon ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                }
                else opponent?.TakeLeaderDamage(op.v1 > 0 ? op.v1 : 8);
                return true;
            }
            if (k == "mon_e_990_stone_cocoon")
            {
                if (OnceMatch(u, "990_cocoon")) { u.cocoonTurns = 1; u.mon990CocoonPending = true; }
                return true;
            }
            if (k == "mon_e_1010_tectonic_pin")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null)
                {
                    if (!eu.statusImmune) eu.disarmTurns = Mathf.Max(eu.disarmTurns, op.dur > 0 ? op.dur : 1);
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 5, u);
                }
                else { var st = Strongest(Living(opponent)); if (st != null) ApplyWeaken(st, op.v2 > 0 ? op.v2 : 3); }
                return true;
            }
            if (k == "mon_e_1014_sarcophagus_slam")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null) StripOnePositiveBuff(eu);
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var tgt = OppUnit(opponent, sl);
                    if (tgt != null) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 6, u);
                }
                return true;
            }
            if (k == "mon_e_1023_shell_cracker")
            {
                var wk = Weakest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
                if (wk != null)
                {
                    bool bon = HasFrozenLane(opponent) || wk.currentDef < wk.baseDef;
                    DamageUnit(opponent, player, wk, bon ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (!wk.IsAlive) ApplyTempDef(u, op.self_def > 0 ? op.self_def : 4);
                }
                return true;
            }
            if (k == "mon_e_998_seismic_dirge")
            {
                bool locked = LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                int dmg = locked ? (op.v1 > 0 ? op.v1 : 6) : (op.v2 > 0 ? op.v2 : 8);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], dmg, u);
                return true;
            }
            if (k == "mon_e_1011_gravitic_crush")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 14, (u.currentDef * (op.pct > 0 ? op.pct : 45)) / 100);
                if (t != null)
                {
                    if (dmg > 0) DamageUnit(opponent, player, t, dmg, u);
                    if (t.IsAlive) ApplyWeaken(t, op.v1 > 0 ? op.v1 : 3);
                }
                return true;
            }
            if (k == "mon_e_1029_crag_dive")
            {
                var eu = OppUnit(opponent, mySlot);
                if (eu != null)
                {
                    if (!eu.statusImmune) eu.disarmTurns = Mathf.Max(eu.disarmTurns, op.dur > 0 ? op.dur : 1);
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                }
                else ApplyTempDef(u, op.self_def > 0 ? op.self_def : 6);
                return true;
            }
            if (k == "mon_e_1033_obsidian_temper")
            {
                var others = Living(player).FindAll(a => a != u && !a.IsBarrier);
                var eOthers = others.FindAll(IsEarth);
                var tgt = eOthers.Count > 0 ? Strongest(eOthers) : Strongest(others);
                if (tgt != null)
                {
                    ApplyTempDef(tgt, op.v1 > 0 ? op.v1 : 4);
                    tgt.tempTurnAtk += Mathf.Min(op.cap > 0 ? op.cap : 6, (tgt.currentDef * (op.pct > 0 ? op.pct : 20)) / 100);
                }
                return true;
            }
            if (k == "mon_e_1046_anvil_rally")
            {
                int drV = op.dr > 0 ? op.dr : 3;
                u.monTempDr = Mathf.Max(u.monTempDr, drV);
                var stAdj = Strongest(AdjUnits(player, mySlot));
                if (stAdj != null) stAdj.monTempDr = Mathf.Max(stAdj.monTempDr, drV);
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 5, u);
                return true;
            }
            if (k == "mon_e_971_rift_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (IsWeakened(t) && t.currentDef <= (op.exec_below > 0 ? op.exec_below : 14))
                    {
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 10, u);
                }
                return true;
            }
            if (k == "mon_e_1052_monolith_wave")
            {
                var top3 = SortStrongest(Living(opponent));
                int cap = op.cap > 0 ? op.cap : 3;
                for (int i = 0; i < Mathf.Min(cap, top3.Count); i++)
                {
                    if (i == 0) StripOnePositiveBuff(top3[i]);
                    DamageUnit(opponent, player, top3[i], op.v1 > 0 ? op.v1 : 7, u);
                }
                return true;
            }
            if (k == "mon_e_1052_stone_lance")
            {
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 18, (u.currentDef * (op.pct > 0 ? op.pct : 55)) / 100);
                var st = Strongest(Living(opponent));
                if (st != null && dmg > 0) DamageUnit(opponent, player, st, dmg, u);
                ApplyTempDef(u, op.self_def > 0 ? op.self_def : 5);
                return true;
            }
            if (k == "mon_e_1053_basalt_fortress")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                u.monTempCap = op.cap > 0 ? op.cap : 12;
                RestoreDefWithHooks(player, u, op.self_def > 0 ? op.self_def : 6);
                return true;
            }
            if (k == "mon_e_1053_tremor_slam")
            {
                int mainD = Mathf.Min(op.cap > 0 ? op.cap : 18, (u.currentDef * (op.pct > 0 ? op.pct : 40)) / 100);
                var ens = SortStrongest(Living(opponent));
                if (ens.Count > 0)
                {
                    if (mainD > 0) DamageUnit(opponent, player, ens[0], mainD, u);
                    for (int i = 1; i < ens.Count; i++)
                        if (ens[i].IsAlive) DamageUnit(opponent, player, ens[i], op.v1 > 0 ? op.v1 : 5, u);
                }
                return true;
            }
            if (k == "mon_e_977_ribcage_tremor")
            {
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 14, (u.currentDef * (op.pct > 0 ? op.pct : 30)) / 100);
                if (dmg > 0)
                    foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                    {
                        var tgt = OppUnit(opponent, sl);
                        if (tgt != null) DamageUnit(opponent, player, tgt, dmg, u);
                    }
                return true;
            }
            if (k == "mon_e_1051_portal_shatter")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool bon = t.IsBarrier || IsTaunt(t) || HasDr(opponent, t) || t.currentDef >= 25;
                    if (bon) { StripAllPositiveBuffs(t); DamageUnit(opponent, player, t, op.v2 > 0 ? op.v2 : 15, u); }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                }
                return true;
            }
            if (k == "mon_e_1051_chronostone")
            {
                var wk = Weakest(Living(opponent).FindAll(e => !e.IsAbilityImmune));
                bool killed = false;
                if (wk != null) { DamageUnit(opponent, player, wk, op.v1 > 0 ? op.v1 : 8, u); killed = !wk.IsAlive; }
                opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                if (killed && u.IsAlive) { RestoreDefWithHooks(player, u, op.self_def > 0 ? op.self_def : 6); u.stealthTurns = Mathf.Max(u.stealthTurns, 1); }
                return true;
            }
            if (k == "mon_e_1038_boulder_cataclysm")
            {
                LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                var top3 = SortStrongest(Living(opponent));
                int cap = op.cap > 0 ? op.cap : 3;
                for (int i = 0; i < Mathf.Min(cap, top3.Count); i++)
                {
                    DamageUnit(opponent, player, top3[i], op.v1 > 0 ? op.v1 : 7, u);
                    if (i == 0 && top3[i].IsAlive && !top3[i].statusImmune) top3[i].skillLockedTurns = Mathf.Max(top3[i].skillLockedTurns, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_e_1065_iron_phalanx")
            {
                foreach (var au in Living(player))
                {
                    if (au != u && IsEarth(au))
                    {
                        ApplyTempDef(au, op.deff > 0 ? op.deff : 5);
                        if (!au.IsBarrier) au.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                    }
                }
                RestoreDefWithHooks(player, u, op.self_def > 0 ? op.self_def : 8);
                return true;
            }
            if (k == "mon_e_1065_monolith_breaker")
            {
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 16, (u.currentDef * (op.pct > 0 ? op.pct : 35)) / 100);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (dmg > 0) DamageUnit(opponent, player, top2[i], dmg, u);
                    if (top2[i].IsAlive) ApplyWeaken(top2[i], op.v1 > 0 ? op.v1 : 3);
                }
                return true;
            }
            if (k == "mon_e_1030_plate_collapse")
            {
                LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                int lCnt = CountFrozenLanes(opponent);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 16, (op.v1 > 0 ? op.v1 : 8) + (op.v2 > 0 ? op.v2 : 3) * lCnt);
                int face = Mathf.Min(op.face > 0 ? op.face : 12, 4 * lCnt);
                var ens = SortStrongest(Living(opponent));
                for (int i = 0; i < ens.Count; i++)
                {
                    DamageUnit(opponent, player, ens[i], dmg, u);
                    if (i == 0 && ens[i].IsAlive && !ens[i].statusImmune) ens[i].disarmTurns = Mathf.Max(ens[i].disarmTurns, op.dur > 0 ? op.dur : 1);
                }
                if (face > 0) opponent?.TakeLeaderDamage(face);
                return true;
            }
            if (k == "mon_e_1050_seismic_devour")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    int dmg = Mathf.Min(op.cap > 0 ? op.cap : 22, (u.currentDef * (op.pct > 0 ? op.pct : 45)) / 100);
                    if (dmg > 0) DamageUnit(opponent, player, st, dmg, u);
                    if (st.IsAlive && st.currentDef <= (op.exec_below > 0 ? op.exec_below : 10))
                    {
                        st.barUndyingReady = false; st.undyingTurns = 0; st.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, st), st, u);
                    }
                }
                return true;
            }
            if (k == "mon_e_1050_great_upheaval")
            {
                RestoreDefWithHooks(player, u, op.self_def > 0 ? op.self_def : 10);
                HealLeader(player, op.hp > 0 ? op.hp : 10);
                int dmg = Mathf.Min(op.cap > 0 ? op.cap : 15, (u.currentDef * (op.pct > 0 ? op.pct : 30)) / 100);
                foreach (var tgt in Living(opponent))
                {
                    if (!tgt.IsAlive) continue;
                    if (dmg > 0) DamageUnit(opponent, player, tgt, dmg, u);
                    if (tgt.IsAlive) ApplyWeaken(tgt, op.v1 > 0 ? op.v1 : 3);
                }
                return true;
            }
            // ==================== ICE ELEMENT-PATH ACTIVES (20) ====================
            if (k == "mon_i_899_gelid_carapace")
            {
                int v1 = op.v1 > 0 ? op.v1 : 4;
                ApplyTempDef(u, v1);
                var oppU = OppUnit(opponent, mySlot);
                if (oppU != null) ApplyDisarm(opponent, oppU, op.dur > 0 ? op.dur : 1);
                else RestoreDefWithHooks(player, u, v1);
                return true;
            }
            if (k == "mon_i_907_frost_tip_volley")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = IsIceTriggerImpaired(t) ? (op.v2 > 0 ? op.v2 : 7) : (op.v1 > 0 ? op.v1 : 4);
                    DamageUnit(opponent, player, t, d, u);
                }
                var others = Living(player).FindAll(a => a != u);
                var iceO = others.FindAll(IsIce);
                var ally = iceO.Count > 0 ? Strongest(iceO) : Strongest(others);
                if (ally != null) ally.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "mon_i_884_glacial_starlight")
            {
                bool cleansed = false;
                foreach (var au in SortStrongest(Living(player)))
                {
                    if (CleanseOneNegative(au)) { cleansed = true; break; }
                }
                if (!cleansed) DrawExtraCard(player, opponent);
                var stA = Strongest(Living(player));
                if (stA != null) stA.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }
            if (k == "mon_i_913_glacial_shatter")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int tslot = SlotOf(opponent, t);
                    if (t.frozenTurns > 0)
                    {
                        ShatterFreeze(player, t);
                        DamageUnit(opponent, player, t, op.v2 > 0 ? op.v2 : 13, u);
                        foreach (int asl in new[] { tslot - 1, tslot + 1 })
                        {
                            var ae = OppUnit(opponent, asl);
                            if (ae != null) DamageUnit(opponent, player, ae, op.splash > 0 ? op.splash : 3, u);
                        }
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                }
                return true;
            }
            if (k == "mon_i_916_rime_mantis_cleave")
            {
                int bD = op.v1 > 0 ? op.v1 : 6, bonD = op.v2 > 0 ? op.v2 : 3;
                var snaps = new List<Tuple<MonsterInstance, bool>>();
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var eu = OppUnit(opponent, sl);
                    if (eu != null) snaps.Add(Tuple.Create(eu, IsIceTriggerImpaired(eu)));
                }
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2) tup.Item1.monWasImpairedDeath = true;
                    DamageUnit(opponent, player, tup.Item1, bD + (tup.Item2 ? bonD : 0), u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasImpairedDeath = false;
                }
                return true;
            }
            if (k == "mon_i_906_psychic_frost_echo")
            {
                var qual = SortStrongest(Living(opponent).FindAll(e => e.sleepTurns > 0 || e.skillLockedTurns > 0 || e.disarmTurns > 0));
                if (qual.Count > 0)
                {
                    for (int i = 0; i < Mathf.Min(3, qual.Count); i++)
                    {
                        if (!qual[i].IsAlive) continue;
                        qual[i].monWasImpairedDeath = true;
                        DamageUnit(opponent, player, qual[i], op.v1 > 0 ? op.v1 : 5, u);
                        if (qual[i].IsAlive) qual[i].monWasImpairedDeath = false;
                    }
                }
                else
                {
                    var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                    var st = Strongest(valid);
                    if (st != null) ApplySkillLock(opponent, st, op.dur > 0 ? op.dur : 1);
                    ApplyTempDef(u, op.v2 > 0 ? op.v2 : 5);
                }
                return true;
            }
            if (k == "mon_i_918_glacial_sonic_dive")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = IsWeakened(t) || IsImpaired(t);
                    if (IsImpaired(t)) t.monWasImpairedDeath = true;
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (t.IsAlive) t.monWasImpairedDeath = false;
                    if (cond) RestoreDefWithHooks(player, u, op.v3 > 0 ? op.v3 : 4);
                }
                return true;
            }
            if (k == "mon_i_920_rime_reap")
            {
                var wks = Living(opponent);
                wks.Sort((a, b) => { int c = a.GetEffectiveAtk(null).CompareTo(b.GetEffectiveAtk(null)); if (c != 0) return c; c = a.currentDef.CompareTo(b.currentDef); return c != 0 ? c : SlotOf(opponent, a).CompareTo(SlotOf(opponent, b)); });
                var snaps = new List<Tuple<MonsterInstance, bool>>();
                for (int i = 0; i < Mathf.Min(2, wks.Count); i++) snaps.Add(Tuple.Create(wks[i], wks[i].frozenTurns > 0));
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2) ShatterFreeze(player, tup.Item1);
                    DamageUnit(opponent, player, tup.Item1, (op.v1 > 0 ? op.v1 : 7) + (tup.Item2 ? (op.v2 > 0 ? op.v2 : 5) : 0), u);
                }
                return true;
            }
            if (k == "mon_i_922_cryo_shell_bash")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    bool wasWk = IsWeakened(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive)
                    {
                        if (wasWk) ApplyFreeze(opponent, t, op.dur > 0 ? op.dur : 1);
                        else ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "mon_i_937_cryo_chitin_cocoon")
            {
                if (OnceMatch(u, "937_cocoon")) { u.cocoonTurns = 1; u.mon937CocoonPending = true; }
                return true;
            }
            if (k == "mon_i_938_glacial_decree")
            {
                var top2 = SortStrongest(Living(opponent));
                bool iceOn = IsIceArenaActive();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (!IsUnitStatusImmune(opponent, top2[i])) ApplyWeaken(top2[i], op.v1 > 0 ? op.v1 : 3);
                    if (iceOn && top2[i].IsAlive) DamageUnit(opponent, player, top2[i], op.v3 > 0 ? op.v3 : 4, u);
                }
                if (iceOn) RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 6);
                return true;
            }
            if (k == "mon_i_948_starfrost_mend")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 7);
                var allA = Living(player);
                var iceA = SortStrongest(allA.FindAll(IsIce));
                var picks = new List<MonsterInstance>();
                for (int i = 0; i < iceA.Count && picks.Count < 2; i++) picks.Add(iceA[i]);
                if (picks.Count < 2)
                {
                    foreach (var a in SortStrongest(allA))
                        if (!picks.Contains(a) && picks.Count < 2) picks.Add(a);
                }
                foreach (var a in picks) a.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }
            if (k == "mon_i_873_abyssal_rime_breath")
            {
                var top3 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(3, top3.Count); i++)
                {
                    DamageUnit(opponent, player, top3[i], op.v1 > 0 ? op.v1 : 7, u);
                    if (top3[i].IsAlive && !IsUnitStatusImmune(opponent, top3[i])) ApplyWeaken(top3[i], op.v2 > 0 ? op.v2 : 2);
                }
                return true;
            }
            if (k == "mon_i_873_leviathan_shatter")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    if (st.frozenTurns > 0)
                    {
                        ShatterFreeze(player, st);
                        var others = Living(opponent).FindAll(e => e != st);
                        DamageUnit(opponent, player, st, op.v2 > 0 ? op.v2 : 16, u);
                        foreach (var eu in others)
                            if (eu.IsAlive) DamageUnit(opponent, player, eu, op.splash > 0 ? op.splash : 5, u);
                    }
                    else DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 10, u);
                }
                return true;
            }
            if (k == "mon_i_908_valkyrie_shatter_execute")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool preF = t.frozenTurns > 0;
                    bool preO = t.disarmTurns > 0 || t.sleepTurns > 0 || t.skillLockedTurns > 0;
                    if ((preF && t.currentDef <= (op.th_f > 0 ? op.th_f : 16)) || (preO && t.currentDef <= (op.th_i > 0 ? op.th_i : 13)))
                    {
                        if (preF) ShatterFreeze(player, t); else t.monWasImpairedDeath = true;
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                }
                return true;
            }
            if (k == "mon_i_949_banshee_shatter_scream")
            {
                var snaps = new List<Tuple<MonsterInstance, bool, bool>>();
                foreach (var eu in Living(opponent)) snaps.Add(Tuple.Create(eu, eu.frozenTurns > 0, eu.sleepTurns > 0));
                int bD = op.v1 > 0 ? op.v1 : 6, bonD = op.v2 > 0 ? op.v2 : 4;
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2) ShatterFreeze(player, tup.Item1);
                    else if (tup.Item3) tup.Item1.monWasImpairedDeath = true;
                    DamageUnit(opponent, player, tup.Item1, bD + ((tup.Item2 || tup.Item3) ? bonD : 0), u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasImpairedDeath = false;
                }
                return true;
            }
            if (k == "mon_i_961_permafrost_coil")
            {
                var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                var st = Strongest(valid);
                if (st != null)
                {
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 6, u);
                    if (st.IsAlive) ApplyFreeze(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                LockLeftmostEmptyLane(opponent, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "mon_i_952_fortress_shatter")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (t.frozenTurns > 0)
                    {
                        ShatterFreeze(player, t);
                        DamageUnit(opponent, player, t, op.v2 > 0 ? op.v2 : 17, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                    }
                    else
                    {
                        DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                        if (t.IsAlive) ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "mon_i_967_awaken_glacier")
            {
                var gm = GameManager.Instance;
                if (IsIceArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    DrawExtraCard(player, opponent);
                    foreach (var au in Living(player))
                        if (IsIce(au)) RestoreDefWithHooks(player, au, op.v1 > 0 ? op.v1 : 6);
                }
                else EscalateElementArena(player, "Ice");
                return true;
            }
            if (k == "mon_i_967_titans_frost_wave")
            {
                foreach (var eu in Living(opponent))
                {
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                    if (eu.IsAlive && !IsUnitStatusImmune(opponent, eu)) ApplyWeaken(eu, op.v2 > 0 ? op.v2 : 3);
                }
                if (IsIceArenaActive())
                {
                    var stA = Strongest(Living(player).FindAll(a => a != u));
                    if (stA != null) stA.tempTurnAtk += op.atk > 0 ? op.atk : 5;
                }
                return true;
            }
            if (k == "mon_i_945_cryo_brood_awakening")
            {
                SpawnIceToken(player, "Cryo-Larva", 7, 10);
                SpawnIceToken(player, "Cryo-Larva", 7, 10);
                int cnt = Mathf.Min(5, Living(player).Count);
                if (cnt > 0)
                {
                    int per = op.v1 > 0 ? op.v1 : 2;
                    HealLeader(player, cnt * per);
                    var stE = Strongest(Living(opponent));
                    if (stE != null) DamageUnit(opponent, player, stE, cnt * per, u);
                }
                if (Living(opponent).Exists(IsImpaired))
                {
                    foreach (var au in Living(player))
                        if (IsIce(au) || IsInsect(au)) au.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                }
                return true;
            }
            if (k == "mon_i_959_deep_freeze_gale")
            {
                var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                var st = Strongest(valid) ?? Strongest(Living(opponent));
                if (st != null)
                {
                    int tslot = SlotOf(opponent, st);
                    ApplyFreeze(opponent, st, op.dur > 0 ? op.dur : 1);
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 7, u);
                    foreach (int asl in new[] { tslot - 1, tslot + 1 })
                    {
                        var ae = OppUnit(opponent, asl);
                        if (ae != null) DamageUnit(opponent, player, ae, op.splash > 0 ? op.splash : 4, u);
                    }
                }
                return true;
            }
            if (k == "mon_i_959_cataclysmic_shatter_breath")
            {
                var snaps = new List<Tuple<MonsterInstance, bool, bool>>();
                foreach (var eu in Living(opponent))
                    snaps.Add(Tuple.Create(eu, eu.frozenTurns > 0, eu.disarmTurns > 0 || eu.sleepTurns > 0 || eu.skillLockedTurns > 0));
                int bD = op.v1 > 0 ? op.v1 : 9, bF = op.v2 > 0 ? op.v2 : 7, bO = op.v3 > 0 ? op.v3 : 4;
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    int d = bD;
                    if (tup.Item2) { ShatterFreeze(player, tup.Item1); d = bD + bF; }
                    else if (tup.Item3) { tup.Item1.monWasImpairedDeath = true; d = bD + bO; }
                    DamageUnit(opponent, player, tup.Item1, d, u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasImpairedDeath = false;
                }
                return true;
            }
            if (k == "mon_i_946_crimson_frost_eclipse")
            {
                var snaps = new List<Tuple<MonsterInstance, bool, bool>>();
                foreach (var eu in Living(opponent))
                    snaps.Add(Tuple.Create(eu, eu.frozenTurns > 0, IsImpaired(eu)));
                int bD = op.v1 > 0 ? op.v1 : 10, bonD = op.v2 > 0 ? op.v2 : 4;
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2) ShatterFreeze(player, tup.Item1);
                    else if (tup.Item3) tup.Item1.monWasImpairedDeath = true;
                    DamageUnit(opponent, player, tup.Item1, bD + (tup.Item3 ? bonD : 0), u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasImpairedDeath = false;
                }
                var surv = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                int dAmt = op.drain > 0 ? op.drain : 2, dCap = op.cap > 0 ? op.cap : 4;
                for (int i = 0; i < Mathf.Min(2, surv.Count); i++)
                {
                    var eu = surv[i];
                    int red = Mathf.Min(dAmt, Mathf.Max(0, dCap - eu.mon946AtkDrained));
                    if (red > 0)
                    {
                        int bef = eu.baseAtk;
                        eu.baseAtk = Mathf.Max(1, eu.baseAtk - red);
                        eu.mon946AtkDrained += Mathf.Max(0, bef - eu.baseAtk);
                    }
                    if (!eu.mon946Locked)
                    {
                        eu.mon946Locked = true;
                        ApplySkillLock(opponent, eu, op.dur > 0 ? op.dur : 1);
                    }
                }
                HealLeader(player, op.hp > 0 ? op.hp : 8);
                RestoreDefWithHooks(player, u, op.hp > 0 ? op.hp : 8);
                return true;
            }
            if (k == "mon_i_950_chimera_rime_sting")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 12, u);
                    if (st.IsAlive && !IsUnitStatusImmune(opponent, st))
                    {
                        ApplyDisarm(opponent, st, op.dur > 0 ? op.dur : 1);
                        ApplyWeaken(st, op.v2 > 0 ? op.v2 : 4);
                    }
                }
                return true;
            }
            if (k == "mon_i_950_sovereign_shatter_fang")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool preF = t.frozenTurns > 0;
                    bool preO = t.disarmTurns > 0 || t.sleepTurns > 0 || t.skillLockedTurns > 0;
                    if (preF && t.currentDef <= (op.th_f > 0 ? op.th_f : 24))
                    {
                        ShatterFreeze(player, t);
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face_f > 0 ? op.face_f : 10);
                    }
                    else if (preO && t.currentDef <= (op.th_i > 0 ? op.th_i : 18))
                    {
                        t.monWasImpairedDeath = true;
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face_i > 0 ? op.face_i : 6);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 16, u);
                }
                return true;
            }
            // ==================== ELECTRIC ELEMENT-PATH ACTIVES (22) ====================
            if (k == "mon_el_780_eclipse_static_seal")
            {
                var allE = Living(opponent);
                var withSk = allE.FindAll(HasActiveSkill);
                var t = withSk.Count > 0 ? Strongest(withSk) : Strongest(allE);
                if (t != null)
                {
                    bool hadSk = HasActiveSkill(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 3, u);
                    if (t.IsAlive) ApplySkillLock(opponent, t, op.dur > 0 ? op.dur : 1);
                    if (hadSk) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 3);
                }
                return true;
            }
            if (k == "mon_el_793_hellspark_pounce")
            {
                var wk = Weakest(Living(opponent));
                bool is2 = player != null && player.monManualSkillsTurn >= 2;
                if (wk != null) DamageUnit(opponent, player, wk, is2 ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 4), u);
                if (is2) u.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }
            if (k == "mon_el_776_phase_arc_guard")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                u.tauntGranted = true; u.monTempTaunt = true;
                return true;
            }
            if (k == "mon_el_781_centaur_fork_charge")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    int tslot = SlotOf(opponent, t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    bool chained = false;
                    foreach (int asl in new[] { tslot - 1, tslot + 1 })
                    {
                        var ae = OppUnit(opponent, asl);
                        if (ae != null) { DamageUnit(opponent, player, ae, op.splash > 0 ? op.splash : 4, u); chained = true; break; }
                    }
                    if (!chained) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 3);
                }
                return true;
            }
            if (k == "mon_el_790_naga_bio_shock")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplySilence(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "mon_el_795_astral_storm_aegis")
            {
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 5);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], op.v2 > 0 ? op.v2 : 4, u);
                if (player != null && player.monManualSkillsTurn >= 2) { u.tauntGranted = true; u.monTempTaunt = true; }
                return true;
            }
            if (k == "mon_el_798_volt_mandible_snap")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = IsSilencedOrLocked(t) || (player != null && player.monManualSkillsTurn >= 2);
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                }
                return true;
            }
            if (k == "mon_el_798_static_chitin_cocoon")
            {
                if (OnceMatch(u, "798_cocoon")) { u.cocoonTurns = 1; u.mon798CocoonPending = true; }
                return true;
            }
            if (k == "mon_el_800_rite_split_bolt")
            {
                var allE = Living(opponent);
                if (allE.Count == 1) DamageUnit(opponent, player, allE[0], op.v3 > 0 ? op.v3 : 10, u);
                else if (allE.Count >= 2)
                {
                    var wk = Weakest(allE); var st = Strongest(allE);
                    if (wk != null) DamageUnit(opponent, player, wk, op.v1 > 0 ? op.v1 : 7, u);
                    if (st != null && st != wk && st.IsAlive) DamageUnit(opponent, player, st, op.v2 > 0 ? op.v2 : 5, u);
                }
                return true;
            }
            if (k == "mon_el_805_neuro_volt_sting")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool wasLk = t.skillLockedTurns > 0;
                    DamageUnit(opponent, player, t, wasLk ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 5), u);
                    if (t.IsAlive) ApplySilence(opponent, t, op.dur > 0 ? op.dur : 1);
                    if (wasLk) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                }
                return true;
            }
            if (k == "mon_el_813_thunder_wing_disrupt")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (i == 0) StripOnePositiveBuff(top2[i]);
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 6, u);
                }
                return true;
            }
            if (k == "mon_el_821_static_silk_snare")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    int tslot = SlotOf(opponent, t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                    if (player != null && player.monManualSkillsTurn >= 2)
                    {
                        foreach (int asl in new[] { tslot - 1, tslot + 1 })
                        {
                            var ae = OppUnit(opponent, asl);
                            if (ae != null) DamageUnit(opponent, player, ae, op.splash > 0 ? op.splash : 4, u);
                        }
                    }
                }
                return true;
            }
            if (k == "mon_el_848_sanctum_overcharge")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 7);
                foreach (var au in SortStrongest(Living(player))) if (CleanseOneNegative(au)) break;
                var others = Living(player).FindAll(a => a != u);
                var elO = others.FindAll(IsElectric);
                var ally = elO.Count > 0 ? Strongest(elO) : Strongest(others);
                if (ally != null) ally.tempTurnAtk += op.atk > 0 ? op.atk : 4;
                return true;
            }
            if (k == "mon_el_848_monolith_conduit_pulse")
            {
                foreach (var eu in Living(opponent))
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                if (IsElectricArenaActive() && player != null)
                {
                    player.currentMana += op.mana > 0 ? op.mana : 1;
                    DrawExtraCard(player, opponent);
                }
                return true;
            }
            if (k == "mon_el_859_astral_eye_beam")
            {
                var valid = Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e));
                var t = Strongest(valid) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    if (t.IsAlive) ApplySilence(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                if (IsElectricArenaActive()) RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 6);
                return true;
            }
            if (k == "mon_el_863_sovereign_volt_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool is2 = player != null && player.monManualSkillsTurn >= 2;
                    bool execC = (IsSilencedOrLocked(t) && t.currentDef <= (op.th_f > 0 ? op.th_f : 15)) || (is2 && t.currentDef <= (op.th_i > 0 ? op.th_i : 13));
                    if (execC)
                    {
                        t.monOnceMatch.Add("773_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                }
                return true;
            }
            if (k == "mon_el_870_spark_step_tempo")
            {
                var wk = Weakest(Living(opponent));
                if (wk != null) DamageUnit(opponent, player, wk, op.v1 > 0 ? op.v1 : 6, u);
                ApplyTempDef(u, op.v2 > 0 ? op.v2 : 4);
                if (player != null && player.monManualSkillsTurn >= 2) player.currentMana += op.mana > 0 ? op.mana : 1;
                return true;
            }
            if (k == "mon_el_870_tempest_blade_chain")
            {
                int skCnt = Mathf.Min(op.cap > 0 ? op.cap : 3, Mathf.Max(1, player != null ? player.monManualSkillsTurn : 1));
                int aoeD = (op.v1 > 0 ? op.v1 : 5) + skCnt * (op.v2 > 0 ? op.v2 : 2);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                var stA = Strongest(Living(player).FindAll(a => a != u));
                if (stA != null) stA.tempTurnAtk += op.atk > 0 ? op.atk : 4;
                return true;
            }
            if (k == "mon_el_773_tomb_capacitor_discharge")
            {
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                int d = (player != null && player.monManualSkillsTurn >= 2) ? (op.v3 > 0 ? op.v3 : 9) : (op.v2 > 0 ? op.v2 : 6);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], d, u);
                return true;
            }
            if (k == "mon_el_860_awaken_storm_sky")
            {
                var gm = GameManager.Instance;
                if (IsElectricArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    DrawExtraCard(player, opponent);
                    if (player != null) player.currentMana += op.mana > 0 ? op.mana : 1;
                }
                else EscalateElementArena(player, "Electric");
                return true;
            }
            if (k == "mon_el_860_primordial_chain_cataclysm")
            {
                var seen = new HashSet<MonsterInstance>();
                foreach (int hopD in new[] { op.v1 > 0 ? op.v1 : 9, op.v2 > 0 ? op.v2 : 7, op.v3 > 0 ? op.v3 : 5 })
                {
                    var rem = Living(opponent).FindAll(e => !seen.Contains(e));
                    var tgt = Strongest(rem);
                    if (tgt == null) break;
                    seen.Add(tgt);
                    DamageUnit(opponent, player, tgt, hopD, u);
                }
                if (player != null && player.monManualSkillsTurn >= 2) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 8);
                return true;
            }
            if (k == "mon_el_816_abyssal_volt_maelstrom")
            {
                int skCnt = Mathf.Min(op.cap > 0 ? op.cap : 3, Mathf.Max(1, player != null ? player.monManualSkillsTurn : 1));
                int aoeD = (op.v1 > 0 ? op.v1 : 10) + skCnt * (op.v2 > 0 ? op.v2 : 3);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                var surv = Living(opponent);
                foreach (var eu in surv) StripOnePositiveBuff(eu);
                var stV = Strongest(surv.FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (stV != null) ApplySilence(opponent, stV, op.dur > 0 ? op.dur : 1);
                u.tempTurnAtk += op.atk > 0 ? op.atk : 5;
                u.mon816PierceTurn = CurrentTurn;
                return true;
            }
            if (k == "mon_el_868_abyssal_arc_detention")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                    if (eu.IsAlive && !IsUnitStatusImmune(opponent, eu) && !eu.mon868Locked)
                    {
                        int preLk = eu.skillLockedTurns;
                        ApplySkillLock(opponent, eu, op.dur > 0 ? op.dur : 1);
                        if (eu.skillLockedTurns > preLk) eu.mon868Locked = true;
                    }
                }
                RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 8);
                return true;
            }
            if (k == "mon_el_868_sovereign_storm_singularity")
            {
                int skCnt = Mathf.Min(op.cap > 0 ? op.cap : 3, Mathf.Max(1, player != null ? player.monManualSkillsTurn : 1));
                int aoeD = skCnt * (op.v1 > 0 ? op.v1 : 6);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                opponent?.TakeLeaderDamage(skCnt * (op.face > 0 ? op.face : 4));
                HealLeader(player, op.hp > 0 ? op.hp : 8);
                return true;
            }
            // ==================== DARK ELEMENT-PATH ACTIVES (22) ====================
            if (k == "mon_d_1082_blight_root_ambush")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 2);
                if (t != null)
                {
                    int d = paid ? (HasDarkCurse(t) ? (op.v3 > 0 ? op.v3 : 11) : (op.v2 > 0 ? op.v2 : 9)) : (op.v1 > 0 ? op.v1 : 5);
                    DamageUnit(opponent, player, t, d, u);
                }
                return true;
            }
            if (k == "mon_d_1090_eclipse_ward_siphon")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e))) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    bool hadDc = HasDarkCurse(t);
                    if (!IsUnitStatusImmune(opponent, t)) ApplyWeaken(t, op.v2 > 0 ? op.v2 : 2);
                    if (hadDc) HealLeader(player, op.hp > 0 ? op.hp : 4);
                }
                return true;
            }
            if (k == "mon_d_1089_blood_eye_beam")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 3);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, paid ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                    if (t.IsAlive) ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "mon_d_1091_abyssal_pincer_curse")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    bool had2 = DarkCurseCount(t) >= 2;
                    DamageUnit(opponent, player, t, had2 ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6), u);
                    if (t.IsAlive && !IsUnitStatusImmune(opponent, t)) ApplyWeaken(t, op.v3 > 0 ? op.v3 : 3);
                    if (had2) DeckMill(opponent, 2);
                }
                return true;
            }
            if (k == "mon_d_1117_blood_quake_sweep")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 3);
                int d = paid ? (op.v2 > 0 ? op.v2 : 6) : (op.v1 > 0 ? op.v1 : 4);
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var eu = OppUnit(opponent, sl);
                    if (eu != null) DamageUnit(opponent, player, eu, d, u);
                }
                return true;
            }
            if (k == "mon_d_1074_searing_eclipse_thrust")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool had2 = DarkCurseCount(t) >= 2;
                    DamageUnit(opponent, player, t, had2 ? (op.v2 > 0 ? op.v2 : 13) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (had2) HealLeader(player, op.hp > 0 ? op.hp : 5);
                }
                return true;
            }
            if (k == "mon_d_1092_blood_ink_seal")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 3);
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    DamageUnit(opponent, player, st, paid ? (op.v2 > 0 ? op.v2 : 6) : (op.v1 > 0 ? op.v1 : 4), u);
                    if (st.IsAlive)
                    {
                        ApplyVulnerable(opponent, st, op.dur > 0 ? op.dur : 1);
                        if (paid) ApplySilence(opponent, st, op.dur > 0 ? op.dur : 1);
                    }
                }
                if (paid) DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "mon_d_1132_talon_of_wither")
            {
                var top2 = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    ApplyAntiHeal(opponent, top2[i], op.dur > 0 ? op.dur : 2);
                    ApplyWeaken(top2[i], op.v1 > 0 ? op.v1 : 3);
                }
                HealLeader(player, op.hp > 0 ? op.hp : 4);
                return true;
            }
            if (k == "mon_d_1145_eclipse_flare")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 6, u);
                if (IsDarkArenaActive())
                {
                    var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyVulnerable(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_d_1149_dread_spread_pulse")
            {
                var cursed = Living(opponent).FindAll(HasDarkCurse);
                if (cursed.Count > 0)
                {
                    foreach (var eu in cursed)
                    {
                        if (!eu.IsAlive) continue;
                        eu.monWasDarkCursedDeath = true;
                        DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 5, u);
                        if (eu.IsAlive) eu.monWasDarkCursedDeath = false;
                    }
                }
                else
                {
                    var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier)) ?? Strongest(Living(opponent));
                    if (st != null)
                    {
                        DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 5, u);
                        if (st.IsAlive && !st.IsBarrier && !IsUnitStatusImmune(opponent, st)) ApplyContagion(st, op.dur > 0 ? op.dur : 3);
                    }
                }
                return true;
            }
            if (k == "mon_d_1150_carrion_dive_hex")
            {
                var wk = Weakest(Living(opponent));
                if (wk != null)
                {
                    DamageUnit(opponent, player, wk, op.v1 > 0 ? op.v1 : 7, u);
                    if (wk.IsAlive) ApplyVulnerable(opponent, wk, op.dur > 0 ? op.dur : 1);
                    else
                    {
                        HealLeader(player, op.hp > 0 ? op.hp : 6);
                        var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                        if (st != null) ApplyVulnerable(opponent, st, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "mon_d_1129_crimson_curse_flurry")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 4);
                int d = paid ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6);
                var top2 = SortStrongest(Living(opponent));
                var hit = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    hit.Add(top2[i]);
                    if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], d, u);
                }
                if (paid)
                {
                    var surv = Strongest(hit.FindAll(e => e.IsAlive && !IsUnitStatusImmune(opponent, e)));
                    if (surv != null) ApplyVulnerable(opponent, surv, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_d_1130_abyssal_shell_taunt")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (t != null && !IsUnitStatusImmune(opponent, t)) ApplyWeaken(t, op.v2 > 0 ? op.v2 : 3);
                return true;
            }
            if (k == "mon_d_1130_shadow_carapace_cocoon")
            {
                if (OnceMatch(u, "1130_cocoon")) { u.cocoonTurns = 1; u.mon1130CocoonPending = true; }
                return true;
            }
            if (k == "mon_d_1144_venom_shadow_coil")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (!top2[i].IsAlive) continue;
                    DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 6, u);
                    if (top2[i].IsAlive && !IsUnitStatusImmune(opponent, top2[i]))
                    {
                        if (!top2[i].IsBarrier) ApplyContagion(top2[i], op.dur > 0 ? op.dur : 3);
                        ApplyWeaken(top2[i], op.v2 > 0 ? op.v2 : 3);
                    }
                }
                return true;
            }
            if (k == "mon_d_1144_blood_coil_siphon")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 4);
                if (t != null)
                {
                    bool had2 = DarkCurseCount(t) >= 2;
                    DamageUnit(opponent, player, t, paid ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (paid && had2) HealLeader(player, op.hp > 0 ? op.hp : 8);
                }
                return true;
            }
            if (k == "mon_d_1169_curse_reaper_coup")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int dc = DarkCurseCount(t);
                    if ((dc >= 2 && t.currentDef <= (op.th_f > 0 ? op.th_f : 18)) || (dc == 1 && t.currentDef <= (op.th_i > 0 ? op.th_i : 14)))
                    {
                        t.monWasDarkCursedDeath = true;
                        t.monOnceMatch.Add("773_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                }
                return true;
            }
            if (k == "mon_d_1161_blood_labyrinth_trample")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 4);
                int d = paid ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, d, u);
                if (paid)
                {
                    var surv = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    for (int i = 0; i < Mathf.Min(2, surv.Count); i++) ApplyVulnerable(opponent, surv[i], op.dur > 0 ? op.dur : 1);
                }
                RestoreDefWithHooks(player, u, d);
                return true;
            }
            if (k == "mon_d_1167_awaken_abyssal_sky")
            {
                var gm = GameManager.Instance;
                if (IsDarkArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    DrawExtraCard(player, opponent);
                    var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyVulnerable(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                else EscalateElementArena(player, "Dark");
                return true;
            }
            if (k == "mon_d_1167_chimera_curse_cataclysm")
            {
                int cap = op.cap > 0 ? op.cap : 3, bD = op.v1 > 0 ? op.v1 : 7, perC = op.v2 > 0 ? op.v2 : 3;
                var snaps = new List<Tuple<MonsterInstance, int>>();
                foreach (var eu in Living(opponent)) snaps.Add(Tuple.Create(eu, Mathf.Min(cap, DarkCurseCount(eu))));
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2 > 0) tup.Item1.monWasDarkCursedDeath = true;
                    DamageUnit(opponent, player, tup.Item1, bD + tup.Item2 * perC, u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasDarkCursedDeath = false;
                }
                foreach (var eu in Living(opponent)) StripOnePositiveBuff(eu);
                return true;
            }
            if (k == "mon_d_1110_blood_star_sacrifice")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 5);
                if (paid)
                {
                    u.tempTurnAtk += op.v2 > 0 ? op.v2 : 6;
                    u.doubleStrike = true;
                    DrawExtraCard(player, opponent);
                }
                else u.tempTurnAtk += op.v1 > 0 ? op.v1 : 4;
                return true;
            }
            if (k == "mon_d_1110_judgement_fallen_sanctum")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (DarkCurseCount(t) >= 2 && t.currentDef <= (op.th_f > 0 ? op.th_f : 24))
                    {
                        t.monWasDarkCursedDeath = true;
                        t.monOnceMatch.Add("773_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 10);
                    }
                    else
                    {
                        if (HasDarkCurse(t)) t.monWasDarkCursedDeath = true;
                        DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 16, u);
                        if (t.IsAlive) t.monWasDarkCursedDeath = false;
                    }
                }
                return true;
            }
            if (k == "mon_d_1159_decree_total_wither")
            {
                var top3 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(3, top3.Count); i++)
                {
                    if (!top3[i].IsAlive) continue;
                    DamageUnit(opponent, player, top3[i], op.v1 > 0 ? op.v1 : 8, u);
                    if (top3[i].IsAlive)
                    {
                        ApplyVulnerable(opponent, top3[i], op.dur > 0 ? op.dur : 1);
                        ApplyAntiHeal(opponent, top3[i], 2);
                    }
                }
                DeckMill(opponent, op.v2 > 0 ? op.v2 : 3);
                return true;
            }
            if (k == "mon_d_1159_sovereign_blood_eclipse")
            {
                bool paid = PayCommanderHp(player, opponent, op.hp_cost > 0 ? op.hp_cost : 5);
                var snaps = new List<Tuple<MonsterInstance, bool>>();
                int cCnt = 0;
                foreach (var eu in Living(opponent)) { bool c = HasDarkCurse(eu); snaps.Add(Tuple.Create(eu, c)); if (c) cCnt++; }
                int bD = paid ? (op.v1 > 0 ? op.v1 : 14) : (op.v3 > 0 ? op.v3 : 10);
                int bonD = paid ? (op.v2 > 0 ? op.v2 : 4) : 3;
                foreach (var tup in snaps)
                {
                    if (!tup.Item1.IsAlive) continue;
                    if (tup.Item2) tup.Item1.monWasDarkCursedDeath = true;
                    DamageUnit(opponent, player, tup.Item1, bD + (tup.Item2 ? bonD : 0), u);
                    if (tup.Item1.IsAlive) tup.Item1.monWasDarkCursedDeath = false;
                }
                int capped = Mathf.Min(op.cap > 0 ? op.cap : 3, cCnt);
                if (paid && capped > 0)
                {
                    int drain = capped * (op.face > 0 ? op.face : 3);
                    opponent?.TakeLeaderDamage(drain);
                    HealLeader(player, drain);
                }
                return true;
            }
            // ==================== LIGHT ELEMENT-PATH ACTIVES (26) ====================
            if (k == "mon_l_1186_dawn_blade_flash")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (t != null) ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                if (IsPureUnit(u)) HealLeader(player, op.hp > 0 ? op.hp : 3);
                return true;
            }
            if (k == "mon_l_1188_prism_core_smite")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = HpGe70(player) || (player != null && opponent != null && player.currentHp > opponent.currentHp);
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                }
                return true;
            }
            if (k == "mon_l_1220_aegis_dawn_titan")
            {
                var aff = SortStrongest(Living(player).FindAll(a => !IsPureUnit(a)));
                for (int i = 0; i < Mathf.Min(2, aff.Count); i++) CleanseOneWithHooks(player, opponent, aff[i]);
                var others = Living(player).FindAll(a => a != u);
                var ltO = others.FindAll(IsLight);
                var ally = ltO.Count > 0 ? Strongest(ltO) : Strongest(others);
                if (ally != null) ApplyTempDef(ally, op.v1 > 0 ? op.v1 : 4);
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "mon_l_1222_solar_flash_rebuke")
            {
                var st = Strongest(Living(opponent));
                if (st != null)
                {
                    bool wasBl = st.blindTurns > 0;
                    StripOnePositiveBuff(st);
                    DamageUnit(opponent, player, st, wasBl ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                }
                return true;
            }
            if (k == "mon_l_1250_spear_purification")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null) DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                CleanseOneWithHooks(player, opponent, u);
                return true;
            }
            if (k == "mon_l_1250_radiant_phalanx_charge")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                bool pureB = AllAlliesPure(player);
                if (t != null) DamageUnit(opponent, player, t, pureB ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 7), u);
                var stA = Strongest(Living(player).FindAll(a => a != u));
                if (stA != null) stA.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "mon_l_1175_radiant_spirit_cleanse")
            {
                CleanseOneWithHooks(player, opponent, u);
                foreach (var adj in AdjUnits(player, mySlot)) CleanseOneWithHooks(player, opponent, adj);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                HealLeader(player, op.hp > 0 ? op.hp : 4);
                return true;
            }
            if (k == "mon_l_1229_seraph_wing_blessing")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 7);
                var others = Living(player).FindAll(a => a != u);
                var ltO = others.FindAll(IsLight);
                var ally = ltO.Count > 0 ? Strongest(ltO) : Strongest(others);
                if (ally != null)
                {
                    ally.statusImmuneTurns = Mathf.Max(ally.statusImmuneTurns, op.dur > 0 ? op.dur : 1);
                    ally.tempTurnAtk += op.atk > 0 ? op.atk : 4;
                }
                if (HpGe70(player)) DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "mon_l_1232_prismatic_roar")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (!top2[i].IsAlive) continue;
                    bool wasBl = top2[i].blindTurns > 0;
                    StripOnePositiveBuff(top2[i]);
                    DamageUnit(opponent, player, top2[i], wasBl ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                }
                return true;
            }
            if (k == "mon_l_1233_star_ink_judgment")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = t.blindTurns > 0 || t.GetEffectiveAtk(null) >= 14;
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (cond) HealLeader(player, op.hp > 0 ? op.hp : 4);
                }
                return true;
            }
            if (k == "mon_l_1256_blinding_cross_slash")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                CleanseOneWithHooks(player, opponent, u);
                return true;
            }
            if (k == "mon_l_1194_solar_verdict_order")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    if (!top2[i].IsAlive) continue;
                    StripOnePositiveBuff(top2[i]);
                    DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 7, u);
                    if (top2[i].IsAlive) ApplyBlind(opponent, top2[i], op.dur > 0 ? op.dur : 1);
                }
                if (AllAlliesPure(player)) { HealLeader(player, op.hp > 0 ? op.hp : 6); DrawExtraCard(player, opponent); }
                return true;
            }
            if (k == "mon_l_1248_dawn_drinker_guard")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "mon_l_1248_purifying_crimson_ray")
            {
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, HpGe70(player) ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                var aff = SortStrongest(Living(player).FindAll(a => !IsPureUnit(a)));
                if (aff.Count > 0) CleanseOneWithHooks(player, opponent, aff[0]);
                return true;
            }
            if (k == "mon_l_1254_bastion_dawn_pulse")
            {
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                foreach (var adj in AdjUnits(player, mySlot)) RestoreDefWithHooks(player, adj, op.v1 > 0 ? op.v1 : 6);
                if (IsLightArenaActive())
                    foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v2 > 0 ? op.v2 : 6, u);
                return true;
            }
            if (k == "mon_l_1263_tide_of_light_breach")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = HpGe70(player) || IsLightArenaActive();
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 13) : (op.v1 > 0 ? op.v1 : 9), u);
                    if (cond) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                }
                return true;
            }
            if (k == "mon_l_1224_gilded_hive_needle")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool pureB = AllAlliesPure(player);
                    StripOnePositiveBuff(t);
                    DamageUnit(opponent, player, t, pureB ? (op.v2 > 0 ? op.v2 : 14) : (op.v1 > 0 ? op.v1 : 10), u);
                }
                return true;
            }
            if (k == "mon_l_1224_chrysalis_of_dawn")
            {
                if (OnceMatch(u, "1224_cocoon")) { u.cocoonTurns = 1; u.mon1224CocoonPending = true; }
                return true;
            }
            if (k == "mon_l_1258_bramble_light_eruption")
            {
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                foreach (var eu in Living(opponent)) StripOnePositiveBuff(eu);
                if (AllAlliesPure(player)) HealLeader(player, op.hp > 0 ? op.hp : 6);
                return true;
            }
            if (k == "mon_l_1265_aegis_of_absolution")
            {
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 8);
                var stA = Strongest(Living(player).FindAll(a => a != u));
                if (stA != null) stA.statusImmuneTurns = Mathf.Max(stA.statusImmuneTurns, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "mon_l_1262_sovereign_radiant_verdict")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (AllAlliesPure(player) && HpGe70(player) && t.currentDef <= (op.th_f > 0 ? op.th_f : 20))
                    {
                        t.monOnceMatch.Add("773_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 8);
                    }
                    else
                    {
                        bool wasPure = IsPureUnit(u);
                        DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 13, u);
                        if (wasPure) HealLeader(player, op.hp > 0 ? op.hp : 5);
                    }
                }
                return true;
            }
            if (k == "mon_l_1266_awaken_dawn_mirror")
            {
                var gm = GameManager.Instance;
                if (IsLightArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    DrawExtraCard(player, opponent);
                    foreach (var au in Living(player)) CleanseOneWithHooks(player, opponent, au);
                }
                else EscalateElementArena(player, "Light");
                return true;
            }
            if (k == "mon_l_1266_refracted_judgment_wave")
            {
                bool cond = IsLightArenaActive() || AllAlliesPure(player);
                int d = cond ? (op.v2 > 0 ? op.v2 : 13) : (op.v1 > 0 ? op.v1 : 8);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, d, u);
                if (cond)
                {
                    var top2 = SortStrongest(Living(player));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++) top2[i].tempTurnAtk += op.atk > 0 ? op.atk : 4;
                }
                return true;
            }
            if (k == "mon_l_1218_solar_sovereign_cataclysm")
            {
                foreach (var au in Living(player)) CleanseOneWithHooks(player, opponent, au);
                int pureCnt = Mathf.Min(op.cap > 0 ? op.cap : 5, Living(player).FindAll(IsPureUnit).Count);
                int aoeD = (op.v1 > 0 ? op.v1 : 10) + pureCnt * (op.v2 > 0 ? op.v2 : 2);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                if (HpGe70(player) && u.IsAlive) { u.tempTurnAtk += op.atk > 0 ? op.atk : 5; u.doubleStrike = true; }
                return true;
            }
            if (k == "mon_l_1269_sanctuary_dawn_throne")
            {
                var cand = Living(player).FindAll(a => a != u && !a.IsBarrier && !a.barUndyingReady);
                var tgt = Strongest(cand);
                if (tgt != null) tgt.barUndyingReady = true;
                else RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 10);
                HealLeader(player, op.hp > 0 ? op.hp : 10);
                u.tauntGranted = true; u.monTempTaunt = true;
                return true;
            }
            if (k == "mon_l_1269_final_light_absolution")
            {
                bool cond = HpGe70(player) || AllAlliesPure(player);
                foreach (var eu in Living(opponent))
                {
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 12, u);
                    if (eu.IsAlive) ApplyBlind(opponent, eu, op.dur > 0 ? op.dur : 1);
                }
                if (cond)
                {
                    opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 10);
                    RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 10);
                }
                return true;
            }
            // ==================== AIR ELEMENT-PATH ACTIVES (21) ====================
            if (k == "mon_a_1337_astral_shift_current")
            {
                if (u.rootedTurns <= 0 && player != null && player.slots != null)
                {
                    var oppSt = Strongest(Living(opponent).FindAll(e => SlotOf(opponent, e) != mySlot && IsEmptyLane(player, SlotOf(opponent, e))));
                    if (oppSt != null) RelocateUnitTo(player, opponent, u, SlotOf(opponent, oppSt));
                    else
                    {
                        for (int dst = 0; dst < player.slots.Length; dst++)
                            if (IsEmptyLane(player, dst)) { RelocateUnitTo(player, opponent, u, dst); break; }
                    }
                }
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                u.tauntGranted = true; u.monTempTaunt = true;
                return true;
            }
            if (k == "mon_a_1272_serpent_wind_coil")
            {
                bool moved = false;
                if (u.rootedTurns <= 0)
                    foreach (int dst in new[] { mySlot - 1, mySlot + 1 })
                        if (IsEmptyLane(player, dst)) { moved = RelocateUnitTo(player, opponent, u, dst); break; }
                if (moved) ApplyTempDef(u, op.v1 > 0 ? op.v1 : 5);
                else RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 5);
                return true;
            }
            if (k == "mon_a_1295_scattering_shroud_gale")
            {
                var t = OppUnit(opponent, mySlot) ?? Strongest(Living(opponent));
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) PushAdjLeftFirst(opponent, player, t);
                }
                if (OppLaneEmpty(opponent, mySlot)) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                return true;
            }
            if (k == "mon_a_1302_runic_wind_swap")
            {
                var partner = Strongest(Living(player).FindAll(a => a != u && a.rootedTurns <= 0));
                if (partner != null && u.rootedTurns <= 0 && SwapTwoUnits(player, opponent, u, partner))
                {
                    u.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                    partner.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                }
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 5, u);
                return true;
            }
            if (k == "mon_a_1334_jetstream_surge")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                bool oppE = OppLaneEmpty(opponent, mySlot);
                if (t != null) DamageUnit(opponent, player, t, oppE ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 7), u);
                if (u.IsAlive && u.rootedTurns <= 0 && player != null && player.slots != null)
                    for (int dst = 0; dst < player.slots.Length; dst++)
                        if (IsEmptyLane(player, dst) && OppLaneEmpty(opponent, dst)) { RelocateUnitTo(player, opponent, u, dst); break; }
                return true;
            }
            if (k == "mon_a_1273_wind_tail_leap")
            {
                bool moved = false;
                if (u.rootedTurns <= 0 && player != null && player.slots != null)
                {
                    var wk = Weakest(Living(opponent));
                    int wsl = wk != null ? SlotOf(opponent, wk) : -1;
                    if (wsl >= 0 && IsEmptyLane(player, wsl)) moved = RelocateUnitTo(player, opponent, u, wsl);
                    else
                        for (int dst = 0; dst < player.slots.Length; dst++)
                            if (IsEmptyLane(player, dst)) { moved = RelocateUnitTo(player, opponent, u, dst); break; }
                }
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, moved ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 8), u);
                return true;
            }
            if (k == "mon_a_1309_tempest_bough_swap")
            {
                var cand = SortStrongest(Living(player).FindAll(a => a.rootedTurns <= 0));
                if (cand.Count >= 2 && SwapTwoUnits(player, opponent, cand[0], cand[1]))
                {
                    for (int i = 0; i < 2; i++)
                        if (cand[i].IsAlive) { cand[i].tempTurnAtk += op.atk > 0 ? op.atk : 3; ApplyTempDef(cand[i], op.v1 > 0 ? op.v1 : 4); }
                }
                else { var st = Strongest(Living(player)); if (st != null) ApplyTempDef(st, op.v2 > 0 ? op.v2 : 5); }
                return true;
            }
            if (k == "mon_a_1309_evasive_leaf_gust")
            {
                HealLeader(player, op.hp > 0 ? op.hp : 6);
                var others = Living(player).FindAll(a => a != u);
                var airO = others.FindAll(IsAir);
                var ally = airO.Count > 0 ? Strongest(airO) : Strongest(others);
                if (ally != null) ally.monTempEv = Mathf.Max(ally.monTempEv, op.ev > 0 ? op.ev : 20);
                if (player != null && player.monRelocatesTurn >= 1) DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "mon_a_1316_phantom_dash")
            {
                var ally = Strongest(Living(player).FindAll(a => a != u && a.rootedTurns <= 0));
                if (ally != null && player != null && player.slots != null)
                {
                    bool moved = false;
                    for (int dst = 0; dst < player.slots.Length; dst++)
                        if (IsEmptyLane(player, dst) && OppLaneEmpty(opponent, dst)) { moved = RelocateUnitTo(player, opponent, ally, dst); break; }
                    if (!moved)
                        for (int dst = 0; dst < player.slots.Length; dst++)
                            if (IsEmptyLane(player, dst)) { RelocateUnitTo(player, opponent, ally, dst); break; }
                    if (ally.IsAlive) ally.tempTurnAtk += op.atk > 0 ? op.atk : 4;
                }
                return true;
            }
            if (k == "mon_a_1323_sweeping_axe_vortex")
            {
                var oppC = OppUnit(opponent, mySlot);
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var eu = OppUnit(opponent, sl);
                    if (eu != null) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                }
                if (oppC != null && oppC.IsAlive) PushAdjLeftFirst(opponent, player, oppC);
                return true;
            }
            if (k == "mon_a_1324_abyssal_current_snatch")
            {
                var cand = SortStrongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                if (cand.Count >= 2)
                {
                    SwapTwoUnits(opponent, player, cand[0], cand[1]);
                    StripOnePositiveBuff(cand[0]);
                    for (int i = 0; i < 2; i++) if (cand[i].IsAlive) DamageUnit(opponent, player, cand[i], op.v1 > 0 ? op.v1 : 5, u);
                }
                else if (cand.Count == 1)
                {
                    StripOnePositiveBuff(cand[0]);
                    DamageUnit(opponent, player, cand[0], op.v1 > 0 ? op.v1 : 5, u);
                }
                return true;
            }
            if (k == "mon_a_1313_realign_formation")
            {
                var cand = SortStrongest(Living(player).FindAll(a => a != u && a.rootedTurns <= 0));
                for (int i = 0; i < Mathf.Min(2, cand.Count) && player != null && player.slots != null; i++)
                {
                    for (int dst = 0; dst < player.slots.Length; dst++)
                        if (IsEmptyLane(player, dst)) { if (RelocateUnitTo(player, opponent, cand[i], dst)) RestoreDefWithHooks(player, cand[i], op.v1 > 0 ? op.v1 : 5); break; }
                }
                DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "mon_a_1314_tri_fusion_vortex")
            {
                var top2 = SortStrongest(Living(opponent));
                var hit = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { hit.Add(top2[i]); if (top2[i].IsAlive) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 8, u); }
                var surv = Strongest(hit.FindAll(e => e.IsAlive && e.rootedTurns <= 0));
                if (surv != null) PushAdjLeftFirst(opponent, player, surv);
                if (IsAirArenaActive()) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                return true;
            }
            if (k == "mon_a_1331_spirit_gale_banish")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    int tier = t.data != null ? t.data.tier_num : 1;
                    if (t.IsAlive && t.rootedTurns <= 0 && tier <= (op.cap > 0 ? op.cap : 4)) BounceEnemy(player, opponent, t);
                    else opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                }
                return true;
            }
            if (k == "mon_a_1368_throne_protective_breeze")
            {
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                var stA = Strongest(Living(player).FindAll(a => a != u));
                if (stA != null)
                {
                    stA.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                    if (!IsTaunt(stA)) { stA.stealthGranted = true; stA.stealthTurns = Mathf.Max(stA.stealthTurns, 1); }
                }
                return true;
            }
            if (k == "mon_a_1368_empress_sweeping_tempest")
            {
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                var st = Strongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                if (st != null) PushAdjLeftFirst(opponent, player, st);
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "mon_a_1354_mantis_storm_cleave")
            {
                bool wasE = OppLaneEmpty(opponent, mySlot);
                foreach (int sl in new[] { mySlot - 1, mySlot, mySlot + 1 })
                {
                    var eu = OppUnit(opponent, sl);
                    if (eu != null) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                }
                if (wasE) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                return true;
            }
            if (k == "mon_a_1369_scattering_cyclone_web")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    bool moved = PushAdjLeftFirst(opponent, player, eu);
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, moved ? (op.v1 > 0 ? op.v1 : 7) : (op.v2 > 0 ? op.v2 : 10), u);
                }
                return true;
            }
            if (k == "mon_a_1369_sky_silk_cocoon")
            {
                if (OnceMatch(u, "1369_cocoon")) { u.cocoonTurns = 1; u.mon1369CocoonPending = true; }
                return true;
            }
            if (k == "mon_a_1271_infernal_gale_howl")
            {
                u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 25);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 8);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v2 > 0 ? op.v2 : 8, u);
                var st = Strongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                if (st != null) PushAdjLeftFirst(opponent, player, st);
                return true;
            }
            if (k == "mon_a_1365_chronal_portal_scramble")
            {
                if (opponent != null && opponent.slots != null)
                {
                    bool allOcc = true;
                    for (int sl = 0; sl < opponent.slots.Length; sl++) if (opponent.slots[sl] == null || !opponent.slots[sl].IsOccupied) { allOcc = false; break; }
                    if (allOcc)
                    {
                        var cand = SortStrongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                        if (cand.Count >= 2) SwapTwoUnits(opponent, player, cand[0], cand[1]);
                    }
                    else
                    {
                        var movedList = new List<MonsterInstance>();
                        for (int sl = 1; sl < opponent.slots.Length; sl++)
                        {
                            var eu = opponent.slots[sl]?.currentMonster;
                            if (eu != null && eu.IsAlive && eu.rootedTurns <= 0 && IsEmptyLane(opponent, sl - 1))
                            {
                                opponent.slots[sl].ClearSlot();
                                opponent.slots[sl - 1].PlaceMonster(eu);
                                movedList.Add(eu);
                            }
                        }
                        foreach (var eu in movedList) if (eu.IsAlive) OnRelocate(opponent, player, eu);
                    }
                }
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                var st = Strongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                if (st != null && (st.data != null ? st.data.tier_num : 1) <= (op.cap > 0 ? op.cap : 5)) BounceEnemy(player, opponent, st);
                else opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 7);
                return true;
            }
            if (k == "mon_a_1296_awaken_storm_sky")
            {
                var gm = GameManager.Instance;
                if (IsAirArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    DrawExtraCard(player, opponent);
                    foreach (var au in Living(player)) if (IsAir(au)) au.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                }
                else EscalateElementArena(player, "Air");
                return true;
            }
            if (k == "mon_a_1296_sovereign_void_cyclone")
            {
                int emptyE = Mathf.Min(op.cap > 0 ? op.cap : 4, EmptyLaneCount(opponent));
                int aoeD = (op.v1 > 0 ? op.v1 : 12) + emptyE * (op.v2 > 0 ? op.v2 : 2);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                var surv = SortStrongest(Living(opponent).FindAll(e => e.rootedTurns <= 0));
                for (int i = 0; i < Mathf.Min(2, surv.Count); i++) PushAdjLeftFirst(opponent, player, surv[i]);
                if (u.IsAlive) u.doubleStrike = true;
                return true;
            }
            if (k == "mon_a_1353_crimson_wind_wing")
            {
                if (u.rootedTurns <= 0)
                {
                    var st = Strongest(Living(opponent).FindAll(e => IsEmptyLane(player, SlotOf(opponent, e))));
                    if (st != null) RelocateUnitTo(player, opponent, u, SlotOf(opponent, st));
                }
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 10);
                HealLeader(player, op.hp > 0 ? op.hp : 8);
                return true;
            }
            if (k == "mon_a_1353_night_lord_tornado")
            {
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 11, u);
                int openA = Mathf.Min(op.cap > 0 ? op.cap : 4, Living(player).FindAll(a => OppLaneEmpty(opponent, SlotOf(player, a))).Count);
                if (openA > 0) opponent?.TakeLeaderDamage(openA * (op.face > 0 ? op.face : 3));
                HealLeader(player, op.hp > 0 ? op.hp : 8);
                return true;
            }
            // =================================================================
            // SAND ELEMENT-PATH ACTIVE SKILLS (mon_s_*)
            // =================================================================
            if (k == "mon_s_1383_dune_eye_mirage")
            {
                var others = Living(player).FindAll(a => a != u);
                var sO = others.FindAll(IsSand);
                var tgtA = sO.Count > 0 ? Strongest(sO) : Strongest(others);
                if (tgtA != null) tgtA.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                var st = Strongest(Living(opponent));
                if (st != null) DamageUnit(opponent, player, st, IsWounded(st) ? (op.v2 > 0 ? op.v2 : 5) : (op.v1 > 0 ? op.v1 : 3), u);
                return true;
            }
            if (k == "mon_s_1386_parasitic_sand_shell")
            {
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var oppU = OppUnit(opponent, SlotOf(player, u));
                var tgt = (oppU != null && !oppU.IsBarrier) ? oppU : Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (tgt != null)
                {
                    bool wasW = IsWounded(tgt);
                    ApplyBleed(opponent, tgt, op.dur > 0 ? op.dur : 3);
                    if (wasW) RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 3);
                }
                return true;
            }
            if (k == "mon_s_1408_jagged_dune_sting")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, (IsWounded(t) || t.bleedTurns > 0) ? (op.v2 > 0 ? op.v2 : 7) : (op.v1 > 0 ? op.v1 : 4), u);
                return true;
            }
            if (k == "mon_s_1398_adaptive_sand_ward")
            {
                var low = LowestDefRatioAlly(player);
                if (low != null)
                {
                    RestoreDefWithHooks(player, low, op.v1 > 0 ? op.v1 : 5);
                    ApplyTempDef(low, op.v2 > 0 ? op.v2 : 3);
                }
                var enemies = Living(opponent);
                if (enemies.Exists(e => e.bleedTurns > 0 || e.blindTurns > 0)) HealLeader(player, op.hp > 0 ? op.hp : 4);
                if (enemies.FindAll(IsWounded).Count >= 2) DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "mon_s_1418_blinding_dust_wing")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 4, u);
                    if (eu.IsAlive && !eu.IsBarrier) ApplyBlind(opponent, eu, op.dur > 0 ? op.dur : 1);
                }
                ApplyTempDef(u, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "mon_s_1432_open_wound_scythe")
            {
                var wk = Weakest(Living(opponent));
                if (wk != null) DamageUnit(opponent, player, wk, IsWounded(wk) ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                return true;
            }
            if (k == "mon_s_1432_verdict_perishing_sands")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if ((t.bleedTurns > 0 || t.blindTurns > 0) && t.currentDef <= (op.th_f > 0 ? op.th_f : 10))
                    {
                        t.monWasWoundedBleedDeath = (t.currentDef < t.baseDef || t.bleedTurns > 0);
                        t.monOnceMatch.Add("773_rebirth"); t.monOnceMatch.Add("1453_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                }
                return true;
            }
            if (k == "mon_s_1433_imp_quicksand_trap")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, (t.bleedTurns > 0 || t.blindTurns > 0) ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_s_1392_sandstorm_breath")
            {
                var top2 = SortStrongest(Living(opponent));
                var surv = new List<MonsterInstance>();
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 5, u);
                    if (eu.IsAlive)
                    {
                        surv.Add(eu);
                        if (!eu.IsBarrier) ApplyBlind(opponent, eu, op.dur > 0 ? op.dur : 1);
                    }
                }
                if (IsSandArenaActive() && surv.Count > 0)
                {
                    var st = Strongest(surv.FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyRoot(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_s_1412_sand_axe_tremor")
            {
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                var oppU = OppUnit(opponent, SlotOf(player, u));
                var tgt = oppU ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v2 > 0 ? op.v2 : 5, u);
                    if (tgt.IsAlive) ApplyBleed(opponent, tgt, op.dur > 0 ? op.dur : 3);
                }
                return true;
            }
            if (k == "mon_s_1421_searing_dune_hex")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, (t.bleedTurns > 0 || t.blindTurns > 0) ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                    if (t.IsAlive) ApplyBleed(opponent, t, op.dur > 0 ? op.dur : 3);
                }
                return true;
            }
            if (k == "mon_s_1466_sand_cave_shriek")
            {
                var top3 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(3, top3.Count); i++)
                {
                    var eu = top3[i];
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, IsWounded(eu) ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                }
                return true;
            }
            if (k == "mon_s_1387_sandglass_vortex")
            {
                var snaps = new List<(MonsterInstance eu, bool flg)>();
                foreach (var eu in Living(opponent)) snaps.Add((eu, eu.bleedTurns > 0 || eu.blindTurns > 0));
                foreach (var (eu, flg) in snaps)
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, flg ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 7), u);
                return true;
            }
            if (k == "mon_s_1435_dune_drain_rite")
            {
                var w = Living(opponent).FindAll(IsWounded);
                if (w.Count > 0)
                {
                    foreach (var eu in w) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 5, u);
                }
                else
                {
                    var top2 = SortStrongest(Living(opponent));
                    for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                    {
                        var eu = top2[i];
                        if (!eu.IsAlive) continue;
                        DamageUnit(opponent, player, eu, op.v2 > 0 ? op.v2 : 6, u);
                        if (eu.IsAlive) ApplyBleed(opponent, eu, op.dur > 0 ? op.dur : 3);
                    }
                }
                return true;
            }
            if (k == "mon_s_1441_hardened_sand_stand")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 6);
                var oppU = OppUnit(opponent, SlotOf(player, u));
                var tgt = (oppU != null && !oppU.IsBarrier) ? oppU : Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (tgt != null) ApplyBlind(opponent, tgt, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "mon_s_1441_pinning_spear_strike")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool wasW = IsWounded(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                    if (wasW)
                    {
                        RestoreDefWithHooks(player, u, op.v2 > 0 ? op.v2 : 6);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                    }
                }
                return true;
            }
            if (k == "mon_s_1447_night_bleed_claw")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    if (t.IsAlive) ApplyBleed(opponent, t, op.dur > 0 ? op.dur : 3);
                }
                if (u.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); }
                return true;
            }
            if (k == "mon_s_1447_crimson_mirage_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    if (IsWounded(t) && (t.bleedTurns > 0 || t.blindTurns > 0) && t.currentDef <= (op.th_f > 0 ? op.th_f : 16))
                    {
                        t.monWasWoundedBleedDeath = true;
                        t.monOnceMatch.Add("773_rebirth"); t.monOnceMatch.Add("1453_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 11, u);
                }
                return true;
            }
            if (k == "mon_s_1463_awaken_desert_throne")
            {
                var gm = GameManager.Instance;
                if (IsSandArenaActive() && gm.activeEnvironment.level >= 3)
                {
                    RestoreDefWithHooks(player, u, op.v1 > 0 ? op.v1 : 8);
                    foreach (var eu in Living(opponent)) if (IsWounded(eu) && eu.IsAlive) DamageUnit(opponent, player, eu, op.v2 > 0 ? op.v2 : 6, u);
                }
                else EscalateElementArena(player, "Sand");
                return true;
            }
            if (k == "mon_s_1468_pinning_burrow_ambush")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 9, u);
                    if (t.IsAlive)
                    {
                        ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                        ApplyBleed(opponent, t, 3);
                    }
                }
                return true;
            }
            if (k == "mon_s_1468_desert_devour_jaws")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = (IsWounded(t) && t.currentDef <= (op.th_f > 0 ? op.th_f : 20)) || ((t.bleedTurns > 0 || t.rootedTurns > 0) && t.currentDef <= (op.th_i > 0 ? op.th_i : 18));
                    if (cond)
                    {
                        t.monWasWoundedBleedDeath = (t.currentDef < t.baseDef || t.bleedTurns > 0);
                        t.monOnceMatch.Add("773_rebirth"); t.monOnceMatch.Add("1453_rebirth");
                        t.barUndyingReady = false; t.undyingTurns = 0; t.currentDef = 0;
                        CombatSystem.Instance?.HandleMonsterDeath(opponent, player, SlotOf(opponent, t), t, u);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                    }
                    else DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 12, u);
                }
                return true;
            }
            if (k == "mon_s_1409_gilded_sand_cocoon")
            {
                if (OnceMatch(u, "1409_cocoon")) { u.cocoonTurns = 1; u.mon1409CocoonPending = true; }
                return true;
            }
            if (k == "mon_s_1453_bone_shard_sandstorm")
            {
                var snaps = new List<(MonsterInstance eu, bool flg)>();
                foreach (var eu in Living(opponent)) snaps.Add((eu, IsWounded(eu) || eu.bleedTurns > 0));
                foreach (var (eu, flg) in snaps)
                {
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, flg ? (op.v2 > 0 ? op.v2 : 14) : (op.v1 > 0 ? op.v1 : 10), u);
                    if (eu.IsAlive && !eu.IsBarrier) ApplyBlind(opponent, eu, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "mon_s_1395_dune_warlord_harvest_cry")
            {
                foreach (var eu in Living(opponent))
                {
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                    if (eu.IsAlive) ApplyBleed(opponent, eu, op.dur > 0 ? op.dur : 3);
                }
                int wCnt = Mathf.Min(op.cap > 0 ? op.cap : 4, Living(opponent).FindAll(IsWounded).Count);
                if (wCnt > 0)
                {
                    int atkAdd = wCnt * (op.atk > 0 ? op.atk : 2);
                    foreach (var au in Living(player)) if (IsSand(au)) au.tempTurnAtk += atkAdd;
                    HealLeader(player, wCnt * (op.hp > 0 ? op.hp : 3));
                }
                DrawExtraCard(player, opponent);
                return true;
            }
            return false;
        }
    }
}
