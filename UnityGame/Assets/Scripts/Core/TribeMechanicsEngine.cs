using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Dedicated Tribe-Path Regular Monster Mechanics Engine (tr_*) for Unity.
    /// 1-to-1 mirror of Arena_Lab_V2/engine/tribe_mechanics.py.
    /// </summary>
    public static partial class TribeMechanicsEngine
    {
        private static int CurrentTurn => GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

        private static bool IsBeast(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null && string.Equals(u.data.tribe, "Beasts", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsWarrior(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null && string.Equals(u.data.tribe, "Warriors", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsInsect(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null && string.Equals(u.data.tribe, "Insects", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsUndead(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null && string.Equals(u.data.tribe, "Undead", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsMage(MonsterInstance u)
        {
            return u != null && u.IsAlive && u.data != null && string.Equals(u.data.tribe, "Mages", StringComparison.OrdinalIgnoreCase);
        }

        private static List<MonsterInstance> LivingMages(PlayerState p, MonsterInstance exclude = null)
        {
            return Living(p).FindAll(m => m != exclude && IsMage(m));
        }

        public static bool HasFirstSpellDiscountAura(PlayerState p)
        {
            if (p == null) return false;
            foreach (var u in Living(p))
            {
                if (u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives != null && ops.passives.Exists(pa => pa != null && (pa.kind == "tr_ma_1375_dune_oracle_discount" || pa.kind == "tr_ma_1330_sky_archmage_discount")))
                    return true;
            }
            return false;
        }

        private static bool TutorFirstSpell(PlayerState p, PlayerState opp)
        {
            if (p == null || p.hand == null || p.deck == null || p.hand.Count >= p.maxHandSize) return false;
            for (int i = 0; i < p.deck.Count; i++)
            {
                var c = p.deck[i];
                if (c != null && c.cardType == CardType.Spell)
                {
                    p.deck.RemoveAt(i);
                    p.hand.Add(c);
                    MonsterMechanicsEngine.OnExtraDraw(p, opp);
                    return true;
                }
            }
            if (p.deck.Count > 0) { DrawExtraCard(p, opp); return true; }
            return false;
        }

        private static bool CopyEnemySpell(PlayerState p, PlayerState opp, string source, int maxTier, bool cheapest = false, int disc = 0)
        {
            if (p == null || opp == null || p.hand == null || p.hand.Count >= p.maxHandSize) return false;
            var pools = new List<List<CardData>>();
            if (source == "deck") { if (opp.deck != null) pools.Add(opp.deck); }
            else if (source == "grave") { if (opp.graveyard != null) pools.Add(opp.graveyard); }
            else { if (opp.graveyard != null) pools.Add(opp.graveyard); if (opp.deck != null) pools.Add(opp.deck); }
            foreach (var pool in pools)
            {
                CardData best = null;
                foreach (var c in pool)
                {
                    if (c == null || c.cardType != CardType.Spell || c.tier_num > maxTier) continue;
                    if (best == null) { best = c; continue; }
                    if (cheapest)
                    {
                        if (c.cost < best.cost || (c.cost == best.cost && c.id < best.id)) best = c;
                    }
                    else
                    {
                        if (c.cost > best.cost || (c.cost == best.cost && c.id > best.id)) best = c;
                    }
                }
                if (best != null)
                {
                    var copy = GameManager.Instance != null ? (GameManager.Instance.CloneCardById(best.id) ?? best) : best;
                    p.hand.Add(copy);
                    if (disc > 0 && copy.cost > 1)
                    {
                        int d = Mathf.Min(disc, copy.cost - 1);
                        int prev = p.exactCardManaDiscounts.TryGetValue(copy, out int pd) ? pd : 0;
                        p.exactCardManaDiscounts[copy] = Mathf.Max(prev, d);
                    }
                    return true;
                }
            }
            return false;
        }

        private static bool CanReclaimGraveSpell(PlayerState p, int maxTier = 3)
        {
            if (p == null || p.hand == null || p.graveyard == null || p.hand.Count >= p.maxHandSize) return false;
            foreach (var c in p.graveyard) if (c != null && c.cardType == CardType.Spell && c.tier_num <= maxTier) return true;
            return false;
        }

        private static bool ReclaimGraveSpell(PlayerState p, int maxTier = 3, bool cheapest = false)
        {
            if (p == null || p.hand == null || p.graveyard == null || p.hand.Count >= p.maxHandSize) return false;
            CardData best = null;
            foreach (var c in p.graveyard)
            {
                if (c == null || c.cardType != CardType.Spell || c.tier_num > maxTier) continue;
                if (best == null) { best = c; continue; }
                if (cheapest) { if (c.cost < best.cost || (c.cost == best.cost && c.id < best.id)) best = c; }
                else { if (c.cost > best.cost || (c.cost == best.cost && c.id > best.id)) best = c; }
            }
            if (best == null) return false;
            p.graveyard.Remove(best);
            p.hand.Add(best);
            return true;
        }

        private static List<MonsterInstance> LivingUndead(PlayerState p, MonsterInstance exclude = null)
        {
            return Living(p).FindAll(m => m != exclude && IsUndead(m));
        }

        private static bool IsOriginalNonBarrierMonster(CardData c)
        {
            return c != null && c.id < 9000 && c.cardType == CardType.Monster && c.atk > 0 && !string.Equals(c.role, "Barrier", StringComparison.OrdinalIgnoreCase);
        }

        private static int GraveMonstersCount(PlayerState p)
        {
            if (p == null || p.graveyard == null) return 0;
            int cnt = 0;
            foreach (var c in p.graveyard) if (IsOriginalNonBarrierMonster(c)) cnt++;
            return cnt;
        }

        private static int GraveUndeadCount(PlayerState p, int excludeCid = -1)
        {
            if (p == null || p.graveyard == null) return 0;
            int cnt = 0;
            bool skipped = false;
            foreach (var c in p.graveyard)
            {
                if (!IsOriginalNonBarrierMonster(c)) continue;
                if (c.id == excludeCid && !skipped) { skipped = true; continue; }
                if (string.Equals(c.tribe, "Undead", StringComparison.OrdinalIgnoreCase)) cnt++;
            }
            return cnt;
        }

        private static int BothGravesMonstersCount(PlayerState a, PlayerState b) => GraveMonstersCount(a) + GraveMonstersCount(b);

        private static int MillOpponent(PlayerState opp, int count = 1)
        {
            if (opp == null || opp.deck == null || opp.graveyard == null) return 0;
            int milled = 0;
            for (int i = 0; i < count && opp.deck.Count > 0; i++)
            {
                var c = opp.deck[0];
                opp.deck.RemoveAt(0);
                if (c != null) opp.graveyard.Add(c);
                milled++;
            }
            return milled;
        }

        private static bool EntombWeakestUndead(PlayerState p, int maxTier = 2)
        {
            if (p == null || p.deck == null || p.graveyard == null) return false;
            int bestIdx = -1;
            CardData best = null;
            for (int i = 0; i < p.deck.Count; i++)
            {
                var c = p.deck[i];
                if (!IsOriginalNonBarrierMonster(c) || !string.Equals(c.tribe, "Undead", StringComparison.OrdinalIgnoreCase) || c.tier_num > maxTier) continue;
                if (best == null || c.tier_num < best.tier_num
                    || (c.tier_num == best.tier_num && (c.atk + c.def) < (best.atk + best.def))
                    || (c.tier_num == best.tier_num && (c.atk + c.def) == (best.atk + best.def) && c.id < best.id))
                { best = c; bestIdx = i; }
            }
            if (bestIdx < 0) return false;
            p.deck.RemoveAt(bestIdx);
            p.graveyard.Add(best);
            return true;
        }

        private static bool CopyEnemyGraveMonster(PlayerState p, PlayerState opp, int maxTier = 2)
        {
            if (p == null || opp == null || p.hand == null || opp.graveyard == null || p.hand.Count >= p.maxHandSize) return false;
            CardData best = null;
            foreach (var c in opp.graveyard)
            {
                if (!IsOriginalNonBarrierMonster(c) || c.tier_num > maxTier) continue;
                if (best == null || c.tier_num > best.tier_num
                    || (c.tier_num == best.tier_num && (c.atk + c.def) > (best.atk + best.def))
                    || (c.tier_num == best.tier_num && (c.atk + c.def) == (best.atk + best.def) && c.id > best.id))
                    best = c;
            }
            if (best == null) return false;
            var copy = GameManager.Instance != null ? (GameManager.Instance.CloneCardById(best.id) ?? best) : best;
            p.hand.Add(copy);
            return true;
        }

        private static bool RecoverGraveUndead(PlayerState p, int excludeCid = -1, int maxTier = 2, int disc = 1)
        {
            if (p == null || p.graveyard == null || p.hand == null || p.hand.Count >= p.maxHandSize) return false;
            CardData best = null;
            foreach (var c in p.graveyard)
            {
                if (!IsOriginalNonBarrierMonster(c) || c.id == excludeCid || !string.Equals(c.tribe, "Undead", StringComparison.OrdinalIgnoreCase) || c.tier_num > maxTier) continue;
                if (best == null || c.tier_num > best.tier_num
                    || (c.tier_num == best.tier_num && (c.atk + c.def) > (best.atk + best.def))
                    || (c.tier_num == best.tier_num && (c.atk + c.def) == (best.atk + best.def) && c.id > best.id))
                    best = c;
            }
            if (best == null) return false;
            p.graveyard.Remove(best);
            p.hand.Add(best);
            if (disc > 0)
            {
                int prev = p.exactCardManaDiscounts.TryGetValue(best, out int pd) ? pd : 0;
                p.exactCardManaDiscounts[best] = Mathf.Max(prev, disc);
            }
            return true;
        }

        private static bool CanResurrectUndead(PlayerState p, int excludeCid = -1, int maxTier = 2)
        {
            if (p == null || p.slots == null || p.graveyard == null) return false;
            bool hasSlot = false;
            for (int sl = 0; sl < p.slots.Length; sl++) if (IsEmptyLane(p, sl)) { hasSlot = true; break; }
            if (!hasSlot) return false;
            foreach (var c in p.graveyard)
                if (IsOriginalNonBarrierMonster(c) && c.id != excludeCid && string.Equals(c.tribe, "Undead", StringComparison.OrdinalIgnoreCase) && c.tier_num <= maxTier)
                    return true;
            return false;
        }

        private static MonsterInstance ResurrectGraveUndead(PlayerState p, int excludeCid = -1, int maxTier = 2, int defPct = 60, int tempAtk = 0)
        {
            if (p == null || p.slots == null || p.graveyard == null) return null;
            int dst = -1;
            for (int sl = 0; sl < p.slots.Length; sl++) if (IsEmptyLane(p, sl)) { dst = sl; break; }
            if (dst < 0) return null;
            CardData best = null;
            foreach (var c in p.graveyard)
            {
                if (!IsOriginalNonBarrierMonster(c) || c.id == excludeCid || !string.Equals(c.tribe, "Undead", StringComparison.OrdinalIgnoreCase) || c.tier_num > maxTier) continue;
                if (best == null || c.tier_num > best.tier_num
                    || (c.tier_num == best.tier_num && (c.atk + c.def) > (best.atk + best.def))
                    || (c.tier_num == best.tier_num && (c.atk + c.def) == (best.atk + best.def) && c.id > best.id))
                    best = c;
            }
            if (best == null) return null;
            p.graveyard.Remove(best);
            int revDef = Mathf.Max(1, (best.def * defPct) / 100);
            var rev = new MonsterInstance(best, CurrentTurn) { baseAtk = best.atk, baseDef = revDef, currentDef = revDef };
            if (p.trUnOnceMatchIds.TryGetValue(best.id, out var usedSet))
                foreach (var tag in usedSet) rev.monOnceMatch.Add(tag);
            if (tempAtk > 0) rev.tempTurnAtk += tempAtk;
            p.slots[dst].PlaceMonster(rev);
            return rev;
        }

        private static void RecordOnceMatch(PlayerState p, MonsterInstance u, string tag)
        {
            if (p == null || u == null || u.data == null) return;
            if (!p.trUnOnceMatchIds.TryGetValue(u.data.id, out var set)) { set = new HashSet<string>(); p.trUnOnceMatchIds[u.data.id] = set; }
            set.Add(tag);
        }

        private static List<MonsterInstance> LivingInclCocoon(PlayerState p)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null) return res;
            for (int i = 0; i < p.slots.Length; i++)
            {
                var m = p.slots[i]?.currentMonster;
                if (m != null && m.IsAlive) res.Add(m);
            }
            return res;
        }

        private static List<MonsterInstance> ActiveInsects(PlayerState p, MonsterInstance exclude = null)
        {
            return Living(p).FindAll(m => m != exclude && IsInsect(m));
        }

        private static List<MonsterInstance> LivingInsectsInclCocoon(PlayerState p, MonsterInstance exclude = null)
        {
            return LivingInclCocoon(p).FindAll(m => m != exclude && IsInsect(m));
        }

        private static List<MonsterInstance> AdjActiveInsects(PlayerState p, int slot)
        {
            return AdjUnits(p, slot).FindAll(IsInsect);
        }

        private static int GraveInsectsCount(PlayerState p)
        {
            if (p == null || p.graveyard == null) return 0;
            int cnt = 0;
            foreach (var c in p.graveyard)
                if (c != null && c.cardType == CardType.Monster && c.atk > 0 && !string.Equals(c.role, "Barrier", StringComparison.OrdinalIgnoreCase) && string.Equals(c.tribe, "Insects", StringComparison.OrdinalIgnoreCase))
                    cnt++;
            return cnt;
        }

        private static bool RecoverGraveInsect(PlayerState p, int excludeCid = -1, int maxTier = 3, int disc = 1)
        {
            if (p == null || p.graveyard == null || p.hand == null || p.hand.Count >= p.maxHandSize) return false;
            CardData best = null;
            foreach (var c in p.graveyard)
            {
                if (c == null || c.id == excludeCid || c.cardType != CardType.Monster || c.atk <= 0 || string.Equals(c.role, "Barrier", StringComparison.OrdinalIgnoreCase)) continue;
                if (!string.Equals(c.tribe, "Insects", StringComparison.OrdinalIgnoreCase) || c.tier_num > maxTier) continue;
                if (best == null || c.tier_num > best.tier_num
                    || (c.tier_num == best.tier_num && (c.atk + c.def) > (best.atk + best.def))
                    || (c.tier_num == best.tier_num && (c.atk + c.def) == (best.atk + best.def) && c.id > best.id))
                    best = c;
            }
            if (best == null) return false;
            p.graveyard.Remove(best);
            p.hand.Add(best);
            if (disc > 0)
            {
                int prev = p.exactCardManaDiscounts.TryGetValue(best, out int pd) ? pd : 0;
                p.exactCardManaDiscounts[best] = Mathf.Max(prev, disc);
            }
            return true;
        }

        private static MonsterInstance SpawnInsectToken(PlayerState owner, PlayerState opp, string name, string elem, int atk, int deff, int preferredSlot = -1, bool onlyPreferred = false)
        {
            if (owner == null || owner.slots == null) return null;
            var slotsToTry = new List<int>();
            if (preferredSlot >= 0 && preferredSlot < owner.slots.Length) slotsToTry.Add(preferredSlot);
            if (!onlyPreferred)
                for (int sl = 0; sl < owner.slots.Length; sl++)
                    if (sl != preferredSlot) slotsToTry.Add(sl);
            foreach (int sl in slotsToTry)
            {
                if (IsEmptyLane(owner, sl))
                {
                    var cd = new CardData
                    {
                        id = 99900, name = name, cardType = CardType.Monster, card_type = "monster",
                        element = elem, tribe = "Insects", role = "Attacker",
                        tier_num = 1, cost = 1, atk = atk, def = deff
                    };
                    var tok = new MonsterInstance(cd, CurrentTurn) { isSummonedSpawn = true };
                    owner.slots[sl].PlaceMonster(tok);
                    OnSummon(owner, opp, tok);
                    return tok;
                }
            }
            return null;
        }

        private static bool OnceMatch(MonsterInstance u, string tag)
        {
            if (u == null || u.monOnceMatch.Contains(tag)) return false;
            u.monOnceMatch.Add(tag);
            return true;
        }

        private static void ApplyContagion(PlayerState owner, MonsterInstance t, int dur = 3)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || IsUnitStatusImmune(owner, t)) return;
            t.contagionTurns = Mathf.Max(t.contagionTurns, dur > 0 ? dur : 3);
        }

        private static bool IsWeakened(MonsterInstance u) => u != null && (u.weakenedTurns > 0 || u.weakenedAtkFlat > 0);

        private static List<MonsterInstance> LivingWarriors(PlayerState p, MonsterInstance exclude = null)
        {
            return Living(p).FindAll(m => m != exclude && IsWarrior(m));
        }

        private static List<MonsterInstance> AdjWarriors(PlayerState p, int slot)
        {
            return AdjUnits(p, slot).FindAll(IsWarrior);
        }

        private static bool IsFlank(int slot) => slot == 0 || slot == 5;
        private static bool IsCenter(int slot) => slot == 2 || slot == 3;

        private static bool OppLaneEmpty(PlayerState opp, int slot)
        {
            return opp != null && opp.slots != null && slot >= 0 && slot < opp.slots.Length && !opp.slots[slot].IsOccupied;
        }

        private static bool HasLockedSlot(PlayerState p)
        {
            if (p == null || p.laneLockedTurns == null) return false;
            for (int i = 0; i < p.laneLockedTurns.Length; i++) if (p.laneLockedTurns[i] > 0) return true;
            return false;
        }

        private static bool OtherWarriorAttacked(PlayerState p, MonsterInstance self)
        {
            if (p == null || p.trWarAttackersTurn == null) return false;
            foreach (var a in p.trWarAttackersTurn) if (a != self) return true;
            return false;
        }

        private static void Sync993Taunt(PlayerState p)
        {
            if (p == null) return;
            foreach (var u in Living(p))
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives != null && ops.passives.Exists(pa => pa != null && pa.kind == "tr_wa_993_shield_wall_anchor"))
                    u.tauntGranted = (u.silencedTurns <= 0) && AdjWarriors(p, SlotOf(p, u)).Count >= 1;
            }
        }

        private static List<MonsterInstance> Living(PlayerState p)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null) return res;
            for (int i = 0; i < p.slots.Length; i++)
            {
                var m = p.slots[i]?.currentMonster;
                if (m != null && m.IsAlive && m.cocoonTurns <= 0) res.Add(m);
            }
            return res;
        }

        private static List<MonsterInstance> LivingBeasts(PlayerState p, MonsterInstance exclude = null)
        {
            return Living(p).FindAll(m => m != exclude && IsBeast(m));
        }

        private static int SlotOf(PlayerState p, MonsterInstance u)
        {
            if (p == null || p.slots == null || u == null) return -1;
            for (int i = 0; i < p.slots.Length; i++)
                if (p.slots[i]?.currentMonster == u) return i;
            return -1;
        }

        private static List<MonsterInstance> AdjUnits(PlayerState p, int slot)
        {
            var res = new List<MonsterInstance>();
            if (p == null || p.slots == null || slot < 0) return res;
            foreach (int a in new[] { slot - 1, slot + 1 })
                if (a >= 0 && a < p.slots.Length)
                {
                    var m = p.slots[a]?.currentMonster;
                    if (m != null && m.IsAlive && m.cocoonTurns <= 0) res.Add(m);
                }
            return res;
        }

        private static List<MonsterInstance> AdjBeasts(PlayerState p, int slot)
        {
            return AdjUnits(p, slot).FindAll(IsBeast);
        }

        private static MonsterInstance OppUnit(PlayerState opp, int slot)
        {
            if (opp == null || opp.slots == null || slot < 0 || slot >= opp.slots.Length) return null;
            var m = opp.slots[slot]?.currentMonster;
            return (m != null && m.IsAlive && m.cocoonTurns <= 0) ? m : null;
        }

        private static MonsterInstance Strongest(List<MonsterInstance> list)
        {
            MonsterInstance best = null;
            foreach (var u in list)
            {
                if (best == null) { best = u; continue; }
                int ua = u.GetEffectiveAtk(null), ba = best.GetEffectiveAtk(null);
                if (ua > ba || (ua == ba && u.currentDef > best.currentDef)) best = u;
            }
            return best;
        }

        private static MonsterInstance Weakest(List<MonsterInstance> list)
        {
            MonsterInstance best = null;
            foreach (var u in list)
            {
                if (best == null) { best = u; continue; }
                if (u.currentDef < best.currentDef || (u.currentDef == best.currentDef && u.GetEffectiveAtk(null) < best.GetEffectiveAtk(null))) best = u;
            }
            return best;
        }

        private static List<MonsterInstance> SortStrongest(List<MonsterInstance> list)
        {
            var copy = new List<MonsterInstance>(list);
            copy.Sort((a, b) =>
            {
                int cmp = b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null));
                return cmp != 0 ? cmp : b.currentDef.CompareTo(a.currentDef);
            });
            return copy;
        }

        private static bool OnceTurn(MonsterInstance u, string tag)
        {
            int cur = CurrentTurn;
            if (u.monOnceTurns.TryGetValue(tag, out int t) && t == cur) return false;
            u.monOnceTurns[tag] = cur;
            return true;
        }

        private static bool IsWounded(MonsterInstance u) => u != null && u.IsAlive && u.currentDef < u.baseDef;

        private static bool IsUnitStatusImmune(PlayerState owner, MonsterInstance u)
        {
            if (u == null) return true;
            if (u.statusImmune || u.statusImmuneTurns > 0) return true;
            if (BarrierMechanicsEngine.HasAdjStatusImmune(owner, u)) return true;
            if (MonsterMechanicsEngine.HasAdjStatusImmune(owner, u)) return true;
            return false;
        }

        private static bool HasAnyDebuff(MonsterInstance u)
        {
            if (u == null) return false;
            return u.burnTurns > 0 || u.poisonDmg > 0 || u.bleedTurns > 0 || u.contagionTurns > 0
                || u.frozenTurns > 0 || u.disarmTurns > 0 || u.rootedTurns > 0 || u.blindTurns > 0
                || u.vulnerableTurns > 0 || u.antiHealTurns > 0 || u.weakenedTurns > 0
                || u.skillLockedTurns > 0 || u.silencedTurns > 0 || u.sleepTurns > 0;
        }

        private static bool HasActiveSkill(MonsterInstance u)
        {
            if (u == null || u.data == null) return false;
            var ops = V2CardMechanicsEngine.GetMonsterOps(u);
            return ops != null && ops.actives != null && ops.actives.Count > 0;
        }

        private static bool IsEmptyLane(PlayerState p, int sl)
        {
            return p != null && p.slots != null && sl >= 0 && sl < p.slots.Length && !p.slots[sl].IsOccupied && !p.IsSlotLocked(sl);
        }

        private static bool PushAdjLeftFirst(PlayerState tgtSide, PlayerState oppSide, MonsterInstance t)
        {
            if (t == null || !t.IsAlive || t.rootedTurns > 0) return false;
            int sl = SlotOf(tgtSide, t);
            if (sl < 0) return false;
            foreach (int dst in new[] { sl - 1, sl + 1 })
                if (IsEmptyLane(tgtSide, dst))
                {
                    tgtSide.slots[sl].ClearSlot();
                    tgtSide.slots[dst].PlaceMonster(t);
                    MonsterMechanicsEngine.OnRelocate(tgtSide, oppSide, t);
                    return true;
                }
            return false;
        }

        private static void ApplyTempDef(MonsterInstance u, int amt)
        {
            if (u == null || !u.IsAlive || amt <= 0) return;
            u.baseDef += amt;
            u.currentDef += amt;
            u.monTempDefExp += amt;
        }

        private static int RestoreDef(PlayerState owner, MonsterInstance t, int amt)
        {
            if (t == null || !t.IsAlive || amt <= 0 || t.antiHealTurns > 0) return 0;
            int pre = t.currentDef;
            t.currentDef = Mathf.Min(t.baseDef, t.currentDef + amt);
            int healed = t.currentDef - pre;
            if (healed > 0) MonsterMechanicsEngine.OnActualHeal(owner, healed, t);
            return healed;
        }

        private static void HealLeader(PlayerState p, int amt)
        {
            if (p == null || amt <= 0) return;
            int pre = p.currentHp;
            p.HealLeader(amt);
            int healed = p.currentHp - pre;
            if (healed > 0) MonsterMechanicsEngine.OnActualHeal(p, healed, null);
        }

        private static void DrawExtraCard(PlayerState p, PlayerState opp)
        {
            if (p == null) return;
            int pre = p.hand != null ? p.hand.Count : 0;
            p.DrawCard();
            if (p.hand != null && p.hand.Count > pre)
                MonsterMechanicsEngine.OnExtraDraw(p, opp);
        }

        private static void DamageUnit(PlayerState targetOwner, PlayerState srcOwner, MonsterInstance t, int dmg, MonsterInstance killer = null)
        {
            if (t == null || !t.IsAlive || dmg <= 0) return;
            t.TakeDamage(dmg);
            if (!t.IsAlive)
                CombatSystem.Instance?.HandleMonsterDeath(targetOwner, srcOwner, SlotOf(targetOwner, t), t, killer);
        }

        private static void ApplyBurn(PlayerState owner, MonsterInstance t, int dmg, int dur)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.burnDmg = Mathf.Max(t.burnDmg, dmg);
            t.burnTurns = Mathf.Max(t.burnTurns, dur);
        }

        private static void ApplyPoison(PlayerState owner, MonsterInstance t, int dmg)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.poisonDmg = Mathf.Max(t.poisonDmg, dmg);
        }

        private static void ApplyBleed(PlayerState owner, MonsterInstance t, int dur = 3)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || IsUnitStatusImmune(owner, t)) return;
            t.bleedDmg = 5;
            t.bleedTurns = Mathf.Max(t.bleedTurns, dur > 0 ? dur : 3);
        }

        private static void ApplyRoot(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.rootedTurns = Mathf.Max(t.rootedTurns, dur);
        }

        private static void ApplyBlind(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || t.IsBarrier || IsUnitStatusImmune(owner, t)) return;
            t.blindTurns = Mathf.Max(t.blindTurns, dur);
        }

        private static void ApplyWeaken(PlayerState owner, MonsterInstance t, int amt, int dur = 2)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.weakenedAtkFlat = Mathf.Max(t.weakenedAtkFlat, amt);
            t.weakenedTurns = Mathf.Max(t.weakenedTurns, dur);
        }

        private static void ApplyDisarm(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.disarmTurns = Mathf.Max(t.disarmTurns, dur);
        }

        private static void ApplySkillLock(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.skillLockedTurns = Mathf.Max(t.skillLockedTurns, dur);
        }

        private static void ApplyFreeze(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.frozenTurns = Mathf.Max(t.frozenTurns, dur);
        }

        private static void ApplyVulnerable(PlayerState owner, MonsterInstance t, int dur = 1)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.vulnerableTurns = Mathf.Max(t.vulnerableTurns, dur);
        }

        private static void ApplyAntiHeal(PlayerState owner, MonsterInstance t, int dur = 2)
        {
            if (t == null || !t.IsAlive || IsUnitStatusImmune(owner, t)) return;
            t.antiHealTurns = Mathf.Max(t.antiHealTurns, dur);
        }

        private static void StripOneBuff(MonsterInstance u)
        {
            if (u == null) return;
            if (u.stealthTurns > 0 || u.stealthGranted) { u.stealthTurns = 0; u.stealthGranted = false; return; }
            if (u.tempTurnAtk > 0) { u.tempTurnAtk = 0; return; }
            if (u.monTempDefExp > 0) { int d = u.monTempDefExp; u.monTempDefExp = 0; u.baseDef = Mathf.Max(1, u.baseDef - d); u.currentDef = Mathf.Min(u.currentDef, u.baseDef); return; }
            if (u.statusImmuneTurns > 0) { u.statusImmuneTurns = 0; return; }
            if (u.tauntGranted) { u.tauntGranted = false; return; }
            if (u.doubleStrike) { u.doubleStrike = false; return; }
            if (u.barUndyingReady) { u.barUndyingReady = false; return; }
        }

        private static void StripAllBuffs(MonsterInstance u)
        {
            if (u == null) return;
            u.stealthTurns = 0; u.stealthGranted = false;
            u.tempTurnAtk = 0;
            if (u.monTempDefExp > 0) { int d = u.monTempDefExp; u.monTempDefExp = 0; u.baseDef = Mathf.Max(1, u.baseDef - d); u.currentDef = Mathf.Min(u.currentDef, u.baseDef); }
            u.statusImmuneTurns = 0; u.tauntGranted = false; u.doubleStrike = false; u.barUndyingReady = false;
        }

        private static bool CleanseOne(PlayerState owner, PlayerState opp, MonsterInstance u)
        {
            if (u == null || !u.IsAlive) return false;
            bool ok = false;
            if (u.burnTurns > 0) { u.burnTurns = 0; u.burnDmg = 0; ok = true; }
            else if (u.poisonDmg > 0) { u.poisonDmg = 0; ok = true; }
            else if (u.bleedTurns > 0) { u.bleedTurns = 0; u.bleedDmg = 0; ok = true; }
            else if (u.contagionTurns > 0) { u.contagionTurns = 0; ok = true; }
            else if (u.frozenTurns > 0) { u.frozenTurns = 0; ok = true; }
            else if (u.disarmTurns > 0) { u.disarmTurns = 0; ok = true; }
            else if (u.rootedTurns > 0) { u.rootedTurns = 0; ok = true; }
            else if (u.blindTurns > 0) { u.blindTurns = 0; ok = true; }
            else if (u.vulnerableTurns > 0) { u.vulnerableTurns = 0; ok = true; }
            else if (u.antiHealTurns > 0) { u.antiHealTurns = 0; ok = true; }
            else if (u.weakenedTurns > 0) { u.weakenedTurns = 0; u.weakenedAtkFlat = 0; ok = true; }
            else if (u.skillLockedTurns > 0) { u.skillLockedTurns = 0; ok = true; }
            if (ok) MonsterMechanicsEngine.OnCleanse(owner, opp, u);
            return ok;
        }

        private static bool LockLeftmostEmptySlot(PlayerState opp, int dur = 1)
        {
            if (opp == null || opp.slots == null || opp.laneLockedTurns == null) return false;
            for (int i = 0; i < opp.slots.Length; i++)
                if (!opp.slots[i].IsOccupied && opp.laneLockedTurns[i] <= 0)
                {
                    opp.laneLockedTurns[i] = Mathf.Max(opp.laneLockedTurns[i], dur);
                    return true;
                }
            return false;
        }

        private static bool BounceEnemy(PlayerState srcOwner, PlayerState tgtOwner, MonsterInstance t)
        {
            if (t == null || !t.IsAlive || t.rootedTurns > 0) return false;
            int sl = SlotOf(tgtOwner, t);
            if (sl < 0) return false;
            tgtOwner.slots[sl].ClearSlot();
            if (t.data != null && !t.isSummonedSpawn && tgtOwner.hand != null && tgtOwner.hand.Count < tgtOwner.maxHandSize)
                tgtOwner.hand.Add(t.data);
            MonsterMechanicsEngine.OnEnemyBounce(srcOwner);
            return true;
        }

        private static MonsterInstance PickEnemy(PlayerState opp, int explicitSlot)
        {
            if (opp == null || opp.slots == null) return null;
            if (explicitSlot >= 0 && explicitSlot < opp.slots.Length)
            {
                var m = opp.slots[explicitSlot]?.currentMonster;
                if (m != null && m.IsAlive && m.cocoonTurns <= 0 && !m.IsAbilityImmune) return m;
            }
            return Strongest(Living(opp).FindAll(e => !e.IsAbilityImmune));
        }

        private static void SpawnWildCub(PlayerState owner, PlayerState opp)
        {
            if (owner == null || owner.slots == null) return;
            for (int sl = 0; sl < owner.slots.Length; sl++)
            {
                if (IsEmptyLane(owner, sl))
                {
                    var cd = new CardData
                    {
                        id = 99732, name = "Wild Cub", cardType = CardType.Monster, card_type = "monster",
                        element = "Nature", tribe = "Beasts", role = "Attacker",
                        tier_num = 1, cost = 1, atk = 5, def = 10
                    };
                    var tok = new MonsterInstance(cd, CurrentTurn) { isSummonedSpawn = true };
                    owner.slots[sl].PlaceMonster(tok);
                    OnSummon(owner, opp, tok);
                    return;
                }
            }
        }

        // =====================================================================
        // 1. ON SUMMON
        // =====================================================================
        public static void OnSummon(PlayerState player, PlayerState opponent, MonsterInstance u)
        {
            if (player == null || u == null || !u.IsAlive) return;
            DeOnSummon(player, opponent, u);
            CeOnSummon(player, opponent, u);
            GiOnSummon(player, opponent, u);
            HyOnSummon(player, opponent, u);
            AbOnSummon(player, opponent, u);
            if (u.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                        string k = pa.kind;
                        if (k == "tr_be_1032_cavern_stalker" || k == "tr_be_1049_silt_fin_ambush")
                        {
                            u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        }
                        else if (k == "tr_be_485_cinder_wing_roost" || k == "tr_be_669_leviathan_pack_citadel" || k == "tr_be_732_primeval_brood_mother")
                        {
                            u.tauntGranted = true;
                        }
                        else if (k == "tr_be_789_spark_dive_predator")
                        {
                            if (LivingBeasts(player, u).Count >= 1) u.canAttack = true;
                        }
                        else if (k == "tr_be_1228_dawn_pack_blessing")
                        {
                            if (LivingBeasts(player, u).Count >= 1)
                            {
                                HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                                if (!CleanseOne(player, opponent, u))
                                {
                                    var aff = LivingBeasts(player).FindAll(HasAnyDebuff);
                                    if (aff.Count > 0) CleanseOne(player, opponent, Strongest(aff));
                                }
                            }
                        }
                        else if (k == "tr_be_590_tide_scout_flock")
                        {
                            if (LivingBeasts(player, u).Count >= 1) DrawExtraCard(player, opponent);
                        }
                        else if (k == "tr_be_1212_sun_horn_stampede")
                        {
                            int cnt = LivingBeasts(player, u).Count >= 1 ? 2 : 1;
                            var cands = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                            for (int i = 0; i < Mathf.Min(cnt, cands.Count); i++)
                                ApplyBlind(opponent, cands[i], pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_be_491_magma_burrow_carapace" || k == "tr_be_1255_astral_behemoth_aegis")
                        {
                            u.spellImmuneGranted = true;
                        }
                        else if (k == "tr_be_1001_crag_stampede_gore" || k == "tr_be_547_apex_magma_predator")
                        {
                            if (LivingBeasts(player, u).Count >= 2) u.canAttack = true;
                        }
                        else if (k == "tr_be_966_permafrost_burrow_armor")
                        {
                            u.abilityImmuneTurns = Mathf.Max(u.abilityImmuneTurns, 99);
                        }
                        else if (k == "tr_be_1205_solar_flock_sovereign")
                        {
                            foreach (var b in LivingBeasts(player)) CleanseOne(player, opponent, b);
                            var cands = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++)
                                ApplyBlind(opponent, cands[i], pa.dur > 0 ? pa.dur : 1);
                        }
                        // === WARRIORS ON-SUMMON ===
                        else if (k == "tr_wa_494_flank_raider_ambush" || k == "tr_wa_1231_radiant_lancer_charge" || k == "tr_wa_1356_gale_lancer_wedge")
                        {
                            if (IsFlank(SlotOf(player, u))) u.canAttack = true;
                        }
                        else if (k == "tr_wa_478_ironbreaker_retort" || k == "tr_wa_1416_dune_bulwark_discipline" || k == "tr_wa_1350_sky_shield_matriarch" || k == "tr_wa_1164_oathbreaker_citadel" || k == "tr_wa_549_ember_parry_grandmaster")
                        {
                            u.tauntGranted = true;
                        }
                        else if (k == "tr_wa_989_iron_vanguard_lockdown")
                        {
                            LockLeftmostEmptySlot(opponent, pa.dur > 0 ? pa.dur : 1);
                            var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            if (st != null) ApplyWeaken(opponent, st, pa.v2 > 0 ? pa.v2 : 3, 2);
                        }
                        else if (k == "tr_wa_710_briar_vanguard_pin")
                        {
                            var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                            if (tgt != null) ApplyRoot(opponent, tgt, pa.dur > 0 ? pa.dur : 1);
                            foreach (var adj in AdjWarriors(player, SlotOf(player, u))) ApplyTempDef(adj, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (k == "tr_wa_979_siege_charger_impact")
                        {
                            var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                            if (tgt != null)
                            {
                                bool isBt = tgt.IsBarrier || tgt.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(tgt, "taunt");
                                DamageUnit(opponent, player, tgt, isBt ? (pa.v2 > 0 ? pa.v2 : 8) : (pa.v1 > 0 ? pa.v1 : 4), u);
                                if (isBt && tgt.IsAlive) StripOneBuff(tgt);
                            }
                        }
                        else if (k == "tr_wa_735_thorn_lancer_encirclement")
                        {
                            int cnt = LivingWarriors(player, u).Count >= 1 ? 2 : 1;
                            var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            for (int i = 0; i < Mathf.Min(cnt, cands.Count); i++)
                                ApplyRoot(opponent, cands[i], pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_wa_666_empress_tactical_tides")
                        {
                            u.spellImmuneGranted = true;
                        }
                        // === INSECTS ON-SUMMON ===
                        else if (k == "tr_in_783_spark_chitin_ambush" || k == "tr_in_497_ember_locust_ambush" || k == "tr_in_968_glacier_widow_ambush")
                        {
                            u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        }
                        else if (k == "tr_in_909_frost_dust_spores")
                        {
                            var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            if (st != null) ApplyWeaken(opponent, st, pa.v1 > 0 ? pa.v1 : 2);
                        }
                        else if (k == "tr_in_1000_trapdoor_web_split" || k == "tr_in_540_magma_comb_guard" || k == "tr_in_852_voltaic_trilobite_shell" || k == "tr_in_847_storm_hive_broodmother" || k == "tr_in_1239_sanctum_brood_shell")
                        {
                            u.tauntGranted = true;
                        }
                        else if (k == "tr_in_1187_sun_hive_purification")
                        {
                            var aff = ActiveInsects(player).FindAll(HasAnyDebuff);
                            if (aff.Count > 0) CleanseOne(player, opponent, Strongest(aff));
                            HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                        }
                        else if (k == "tr_in_853_volt_mantis_ambush")
                        {
                            if (LivingInsectsInclCocoon(player, u).Count >= 1 || GraveInsectsCount(player) >= 2)
                                u.canAttack = true;
                        }
                        else if (k == "tr_in_994_burrow_carapace_snare")
                        {
                            var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                            if (tgt != null) ApplyRoot(opponent, tgt, pa.dur > 0 ? pa.dur : 1);
                            LockLeftmostEmptySlot(opponent, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_in_1096_grave_brood_recovery")
                        {
                            if (GraveInsectsCount(player) >= 2)
                                RecoverGraveInsect(player, 1096, 3, pa.disc > 0 ? pa.disc : 1);
                        }
                        else if (k == "tr_in_1440_quicksand_web_snare")
                        {
                            var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            if (st != null)
                            {
                                ApplyRoot(opponent, st, pa.dur > 0 ? pa.dur : 1);
                                if (!st.IsBarrier) ApplyBlind(opponent, st, pa.dur > 0 ? pa.dur : 1);
                            }
                        }
                        else if (k == "tr_in_1059_monolith_hive_split")
                        {
                            u.abilityImmuneTurns = Mathf.Max(u.abilityImmuneTurns, 99);
                        }
                        else if (k == "tr_in_963_permafrost_colony_chill")
                        {
                            var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++)
                                ApplyWeaken(opponent, cands[i], pa.v1 > 0 ? pa.v1 : 3);
                            LockLeftmostEmptySlot(opponent, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_in_1355_sky_hive_citadel" || k == "tr_in_764_eternal_overmind_matriarch")
                        {
                            u.spellImmuneGranted = true;
                        }
                        // === UNDEAD ON-SUMMON ===
                        else if (k == "tr_un_601_drowned_tomb_mill")
                        {
                            MillOpponent(opponent, 1);
                        }
                        else if (k == "tr_un_1378_tomb_ambush_revenant")
                        {
                            if (GraveUndeadCount(player) >= 1) u.canAttack = true;
                        }
                        else if (k == "tr_un_1396_nightmare_grave_feed")
                        {
                            if (EntombWeakestUndead(player, 2)) u.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                        }
                        else if (k == "tr_un_535_cinder_steed_pyre" || k == "tr_un_1119_dark_reaper_vigil" || k == "tr_un_611_drowned_steed_vengeance" || k == "tr_un_1035_crypt_steed_rebirth" || k == "tr_un_1140_cursed_plate_bastion" || k == "tr_un_1329_spectral_queen_veil")
                        {
                            u.tauntGranted = true;
                        }
                        else if (k == "tr_un_1431_sand_banshee_wail")
                        {
                            u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        }
                        else if (k == "tr_un_703_venom_banshee_elegy")
                        {
                            if (player.trUnBoardDeathTurn == CurrentTurn || GraveUndeadCount(player) >= 2) u.canAttack = true;
                        }
                        else if (k == "tr_un_750_ossified_root_citadel")
                        {
                            u.tauntGranted = true; u.abilityImmuneTurns = Mathf.Max(u.abilityImmuneTurns, 99);
                        }
                        else if (k == "tr_un_1121_bone_dragon_entomb")
                        {
                            EntombWeakestUndead(player, 3);
                        }
                        else if (k == "tr_un_1346_headless_gale_rider")
                        {
                            if (GraveMonstersCount(opponent) >= 3 || player.trUnBoardDeathTurn == CurrentTurn) u.canAttack = true;
                        }
                        else if (k == "tr_un_537_pyre_bone_lord_aura")
                        {
                            u.spellImmuneGranted = true;
                        }
                        else if (k == "tr_un_1274_sky_bone_wyrm_haste")
                        {
                            u.canAttack = true;
                        }
                        else if (k == "tr_un_1066_ancient_vampire_sovereign")
                        {
                            u.spellImmuneGranted = true; u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        }
                        else if (k == "tr_un_1464_crimson_dune_overlord")
                        {
                            u.abilityImmuneTurns = Mathf.Max(u.abilityImmuneTurns, 99);
                        }
                        // === MAGES ON-SUMMON ===
                        else if (k == "tr_ma_571_astral_tide_ambush")
                        {
                            if ((player.hand != null && player.hand.Count >= 4) || player.spellsPlayedThisTurn >= 1) u.canAttack = true;
                        }
                        else if (k == "tr_ma_708_runesmith_ward_shell" || k == "tr_ma_1015_stone_druid_ward" || k == "tr_ma_515_solar_astral_bulwark" || k == "tr_ma_664_chrono_tide_bastion" || k == "tr_ma_1308_gale_lich_shroud")
                        {
                            u.tauntGranted = true;
                        }
                        else if (k == "tr_ma_1211_gem_prism_stealth" || k == "tr_ma_1039_stone_oracle_breaker" || k == "tr_ma_1148_shadow_queen_espionage")
                        {
                            u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        }
                        else if (k == "tr_ma_1116_lich_ward_bulwark" || k == "tr_ma_1195_astral_sanctum_ward" || k == "tr_ma_1153_eternal_rift_citadel")
                        {
                            u.tauntGranted = true; u.spellImmuneGranted = true;
                        }
                        else if (k == "tr_ma_706_chrono_vine_portal")
                        {
                            var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyRoot(opponent, cands[i], pa.dur > 0 ? pa.dur : 1);
                            var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                            if (st != null) ApplyPoison(opponent, st, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (k == "tr_ma_630_tidal_lich_siphon")
                        {
                            if ((opponent?.hand != null && opponent.hand.Count >= 3) || player.spellsPlayedThisTurn >= 1) u.canAttack = true;
                        }
                        else if (k == "tr_ma_1045_asteroid_ward_citadel" || k == "tr_ma_953_frozen_epoch_citadel")
                        {
                            u.tauntGranted = true; u.abilityImmuneTurns = Mathf.Max(u.abilityImmuneTurns, 99);
                        }
                        else if (k == "tr_ma_1048_archmage_stone_mastery" || k == "tr_ma_1330_sky_archmage_discount" || k == "tr_ma_661_tidal_archmage_sovereign")
                        {
                            u.spellImmuneGranted = true;
                        }
                    }
                }
            }

            // Observers on other Insect summon (#728 P1, incl. tokens & Split, 1/T)
            if (IsInsect(u))
            {
                foreach (var au in Living(player))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "tr_in_728_brood_nurse_carapace" && OnceTurn(au, "tr_728_nurse"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 4;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.tr728Buffed));
                            if (add > 0) { u.baseDef += add; u.currentDef += add; u.tr728Buffed += add; }
                        }
                    }
                }
            }

            // Warriors summon counter & 2nd-Warrior observers (#495, #1179, #633, #867)
            if (IsWarrior(u))
            {
                player.trWarSummonsTurn++;
                int wCnt = player.trWarSummonsTurn;
                if (u.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(u, "tr_wa_867_lightning_valkyrie_sovereign"))
                    if (wCnt >= 2 || IsFlank(SlotOf(player, u))) u.canAttack = true;
                if (wCnt == 2)
                {
                    foreach (var au in Living(player))
                    {
                        if (!au.IsAlive || au.silencedTurns > 0) continue;
                        var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                        if (aops?.passives == null) continue;
                        foreach (var pa in aops.passives)
                        {
                            if (pa == null) continue;
                            if (pa.kind == "tr_wa_495_spear_phalanx_guard" && OnceTurn(au, "tr_495_2nd"))
                            {
                                ApplyTempDef(u, pa.v1 > 0 ? pa.v1 : 3);
                                var st = Strongest(Living(opponent));
                                if (st != null) DamageUnit(opponent, player, st, pa.v2 > 0 ? pa.v2 : 3, au);
                            }
                            else if (pa.kind == "tr_wa_1179_paladin_rallying_standard" && OnceTurn(au, "tr_1179_2nd"))
                            {
                                HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                                if (!CleanseOne(player, opponent, u))
                                {
                                    var aff = LivingWarriors(player).FindAll(HasAnyDebuff);
                                    if (aff.Count > 0) CleanseOne(player, opponent, Strongest(aff));
                                }
                                foreach (var adj in AdjWarriors(player, SlotOf(player, au))) ApplyTempDef(adj, pa.v1 > 0 ? pa.v1 : 2);
                            }
                            else if (pa.kind == "tr_wa_633_tide_commander_cadence" && OnceTurn(au, "tr_633_2nd"))
                            {
                                au.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                                player.currentMana = Mathf.Min(10, player.currentMana + 1);
                            }
                        }
                    }
                }
                Sync993Taunt(player);
            }

            // Observers on other Beast summon (#992, #1281, #732)
            if (IsBeast(u))
            {
                foreach (var au in Living(player))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_be_992_boulder_pack_alpha" && OnceTurn(au, "tr_992_alpha"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                            if (add > 0) { au.baseAtk += add; au.baseDef += add; au.currentDef += add; au.monTotalBuff += add; }
                        }
                        else if (pa.kind == "tr_be_1281_stampede_tailwind" && OnceTurn(au, "tr_1281_wind"))
                        {
                            u.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                            ApplyTempDef(u, pa.v1 > 0 ? pa.v1 : 3);
                            if (LivingBeasts(player).Count >= 3 && CurrentTurn - au.tr1281LastDrawTurn >= 2)
                            {
                                au.tr1281LastDrawTurn = CurrentTurn;
                                DrawExtraCard(player, opponent);
                            }
                        }
                        else if (pa.kind == "tr_be_732_primeval_brood_mother" && OnceTurn(au, "tr_732_brood"))
                        {
                            RestoreDef(player, au, pa.v1 > 0 ? pa.v1 : 5);
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v2 > 0 ? pa.v2 : 3, Mathf.Max(0, cap - u.tr732Buffed));
                            if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.tr732Buffed += add; }
                        }
                    }
                }
            }
        }

        // =====================================================================
        // 2. TURN START & TURN END
        // =====================================================================
        public static void OnTurnStart(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            DeOnTurnStart(activePlayer, otherPlayer);
            CeOnTurnStart(activePlayer, otherPlayer);
            GiOnTurnStart(activePlayer, otherPlayer);
            HyOnTurnStart(activePlayer, otherPlayer);
            AbOnTurnStart(activePlayer, otherPlayer);
            activePlayer.trBeastSkillsTurn = 0;
            activePlayer.trWarSummonsTurn = 0;
            activePlayer.trWarAttackersTurn.Clear();
            activePlayer.trWarSkillsTurn = 0;
            foreach (var u in Living(activePlayer))
            {
                u.trTempPierce = false;
                if (!string.IsNullOrEmpty(u.trInCocoonKind) && u.cocoonTurns <= 0 && u.IsAlive)
                {
                    string ck = u.trInCocoonKind;
                    u.trInCocoonKind = "";
                    if (ck == "tr_in_909_rime_silk_cocoon")
                    {
                        RestoreDef(activePlayer, u, 6);
                        var cands = SortStrongest(Living(otherPlayer).FindAll(e => !IsUnitStatusImmune(otherPlayer, e)));
                        for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(otherPlayer, cands[i], 3);
                        SpawnInsectToken(activePlayer, otherPlayer, "Frost Mite", "Ice", 4, 8);
                    }
                    else if (ck == "tr_in_1105_obsidian_husk_cocoon")
                    {
                        RestoreDef(activePlayer, u, 8);
                        var top2 = SortStrongest(Living(otherPlayer));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                        {
                            DamageUnit(otherPlayer, activePlayer, top2[i], 5, u);
                            if (top2[i].IsAlive) ApplyVulnerable(otherPlayer, top2[i], 1);
                        }
                    }
                    else if (ck == "tr_in_656_dew_silk_cocoon")
                    {
                        RestoreDef(activePlayer, u, 10);
                        DrawExtraCard(activePlayer, otherPlayer);
                        foreach (var ins in ActiveInsects(activePlayer, u)) ApplyTempDef(ins, 3);
                    }
                    else if (ck == "tr_in_852_thunder_carapace_cocoon")
                    {
                        RestoreDef(activePlayer, u, 10);
                        var surv = new List<MonsterInstance>();
                        var top2 = SortStrongest(Living(otherPlayer));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                        {
                            DamageUnit(otherPlayer, activePlayer, top2[i], 6, u);
                            if (top2[i].IsAlive) surv.Add(top2[i]);
                        }
                        var st = Strongest(surv.FindAll(e => !IsUnitStatusImmune(otherPlayer, e)));
                        if (st != null) ApplyDisarm(otherPlayer, st, 1);
                    }
                    else if (ck == "tr_in_1312_sky_beetle_cocoon")
                    {
                        RestoreDef(activePlayer, u, 10);
                        u.tempTurnAtk += 4;
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) DamageUnit(otherPlayer, activePlayer, st, 8, u);
                        if (LivingInsectsInclCocoon(activePlayer).Count >= 3) u.doubleStrike = true;
                    }
                    else if (ck == "tr_in_1351_gale_wing_cocoon")
                    {
                        RestoreDef(activePlayer, u, 12);
                        u.doubleStrike = true;
                        foreach (var eu in Living(otherPlayer)) DamageUnit(otherPlayer, activePlayer, eu, 6, u);
                    }
                    else if (ck == "tr_in_1239_golden_queen_cocoon")
                    {
                        RestoreDef(activePlayer, u, 14);
                        for (int i = 0; i < 2; i++) SpawnInsectToken(activePlayer, otherPlayer, "Radiant Scarab", "Light", 6, 11);
                        foreach (var ins in ActiveInsects(activePlayer)) if (HasAnyDebuff(ins)) CleanseOne(activePlayer, otherPlayer, ins);
                    }
                    else if (ck == "tr_in_1465_fossil_husk_cocoon")
                    {
                        RestoreDef(activePlayer, u, 14);
                        u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2);
                        var top2 = SortStrongest(Living(otherPlayer).FindAll(e => !e.IsBarrier));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBleed(otherPlayer, top2[i], 3);
                    }
                }
            }
            Sync993Taunt(activePlayer);
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                    string k = pa.kind;
                    if (k == "tr_be_487_boiling_fin_aura" && OnceTurn(u, "tr_487_aura") && LivingBeasts(activePlayer).Count >= 2)
                    {
                        foreach (var adj in AdjBeasts(activePlayer, SlotOf(activePlayer, u)))
                            adj.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                    }
                    else if (k == "tr_be_697_reef_pack_growth" && OnceTurn(u, "tr_697_growth") && LivingBeasts(activePlayer).Count >= 3)
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.monTotalBuff));
                        if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.monTotalBuff += add; }
                        var wO = LivingBeasts(activePlayer, u).FindAll(IsWounded);
                        if (wO.Count > 0) RestoreDef(activePlayer, Weakest(wO), pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (k == "tr_be_1436_dune_falcon_spotter" && OnceTurn(u, "tr_1436_spot") && LivingBeasts(activePlayer).Count >= 2)
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(otherPlayer, e) && e.bleedTurns <= 0));
                        if (st != null) ApplyBleed(otherPlayer, st, pa.dur > 0 ? pa.dur : 2);
                        else
                        {
                            var st2 = Strongest(Living(otherPlayer));
                            if (st2 != null) DamageUnit(otherPlayer, activePlayer, st2, pa.v1 > 0 ? pa.v1 : 3, u);
                        }
                    }
                    else if (k == "tr_be_669_tidal_brood_shelter" && OnceTurn(u, "tr_669_shelt") && LivingBeasts(activePlayer).Count >= 2)
                    {
                        var w = LivingBeasts(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 4);
                        if (u.currentDef * 2 > u.baseDef) activePlayer.currentMana = Mathf.Min(10, activePlayer.currentMana + 1);
                    }
                    else if (k == "tr_be_1438_sovereign_pack_herald" && OnceTurn(u, "tr_1438_herald"))
                    {
                        foreach (var b in LivingBeasts(activePlayer, u)) b.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                        if (LivingBeasts(activePlayer).Count >= 3) DrawExtraCard(activePlayer, otherPlayer);
                    }
                    else if (k == "tr_be_1255_astral_behemoth_aegis" && OnceTurn(u, "tr_1255_aegis") && LivingBeasts(activePlayer).Count >= 3)
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => HasActiveSkill(e) && !IsUnitStatusImmune(otherPlayer, e)));
                        if (st != null) ApplySkillLock(otherPlayer, st, pa.dur > 0 ? pa.dur : 1);
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 5);
                    }
                    // === WARRIORS TURN-START ===
                    else if (k == "tr_wa_939_frost_cavalry_banner" && OnceTurn(u, "tr_939_ban") && LivingWarriors(activePlayer).Count >= 2)
                    {
                        var tgt = Strongest(LivingWarriors(activePlayer, u));
                        if (tgt != null)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - tgt.tr939Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.tr939Buffed += add; }
                        }
                    }
                    else if (k == "tr_wa_1451_dune_valkyrie_aegis" && OnceTurn(u, "tr_1451_aegis") && LivingWarriors(activePlayer).Count >= 2)
                    {
                        var w = LivingWarriors(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v2 > 0 ? pa.v2 : 4);
                        var oppU = OppUnit(otherPlayer, SlotOf(activePlayer, u));
                        var tgt = (oppU != null && !oppU.IsBarrier && !IsUnitStatusImmune(otherPlayer, oppU)) ? oppU : Strongest(Living(otherPlayer).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(otherPlayer, e)));
                        if (tgt != null) ApplyBlind(otherPlayer, tgt, pa.dur > 0 ? pa.dur : 1);
                    }
                    else if (k == "tr_wa_1128_iron_marshals_standard" && OnceTurn(u, "tr_1128_std"))
                    {
                        foreach (var w in LivingWarriors(activePlayer))
                        {
                            int sl = SlotOf(activePlayer, w);
                            if (IsFlank(sl)) w.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            else if (IsCenter(sl)) ApplyTempDef(w, pa.v1 > 0 ? pa.v1 : 4);
                        }
                    }
                    else if (k == "tr_wa_666_empress_tactical_tides" && OnceTurn(u, "tr_666_emp") && LivingWarriors(activePlayer).Count >= 2)
                    {
                        if (otherPlayer != null) otherPlayer.lockedManaNext = Mathf.Min(3, otherPlayer.lockedManaNext + 1);
                        DrawExtraCard(activePlayer, otherPlayer);
                    }
                    // === INSECTS TURN-START ===
                    else if (k == "tr_in_728_pollen_spore_mend" && OnceTurn(u, "tr_728_mend") && LivingInsectsInclCocoon(activePlayer).Count >= 2)
                    {
                        var w = ActiveInsects(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (k == "tr_in_1446_dune_swarm_pollen" && OnceTurn(u, "tr_1446_pol"))
                    {
                        var others = ActiveInsects(activePlayer, u);
                        if (LivingInsectsInclCocoon(activePlayer).Count >= 3)
                            foreach (var ins in others) ins.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                        else if (others.Count > 0)
                            Strongest(others).tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                    }
                    else if (k == "tr_in_1259_solar_colony_sustenance" && OnceTurn(u, "tr_1259_sus") && LivingInsectsInclCocoon(activePlayer).Count >= 3)
                    {
                        var aff = ActiveInsects(activePlayer).FindAll(HasAnyDebuff);
                        if (aff.Count > 0) CleanseOne(activePlayer, otherPlayer, Strongest(aff));
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (k == "tr_in_764_eternal_overmind_matriarch" && OnceTurn(u, "tr_764_mat"))
                    {
                        SpawnInsectToken(activePlayer, otherPlayer, "Apex Larva", "Nature", 7, 12);
                        if (LivingInsectsInclCocoon(activePlayer).Count >= 3)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int inc = pa.v1 > 0 ? pa.v1 : 2;
                            foreach (var ins in ActiveInsects(activePlayer))
                            {
                                int add = Mathf.Min(inc, Mathf.Max(0, cap - ins.tr764Buffed));
                                if (add > 0) { ins.baseAtk += add; ins.baseDef += add; ins.currentDef += add; ins.tr764Buffed += add; }
                            }
                        }
                    }
                    // === UNDEAD TURN-START ===
                    else if (k == "tr_un_556_ashen_queen_dirge" && OnceTurn(u, "tr_un_556_ts") && GraveUndeadCount(activePlayer) >= 2)
                    {
                        var top2 = SortStrongest(LivingUndead(activePlayer, u));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++) top2[i].tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) ApplyBurn(otherPlayer, st, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2);
                    }
                    else if (k == "tr_un_537_pyre_bone_lord_aura" && OnceTurn(u, "tr_un_537_ts"))
                    {
                        foreach (var ally in LivingUndead(activePlayer, u)) ally.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) ApplyBurn(otherPlayer, st, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2);
                    }
                    else if (k == "tr_un_1464_crimson_dune_overlord" && OnceTurn(u, "tr_un_1464_ts"))
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => !e.IsBarrier));
                        if (st != null) ApplyBleed(otherPlayer, st, pa.dur > 0 ? pa.dur : 3);
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                    }
                    // === MAGES TURN-START ===
                    else if (k == "tr_ma_1235_temple_mana_reserve" && OnceTurn(u, "tr_ma_1235_ts"))
                    {
                        if ((activePlayer.hand != null && activePlayer.hand.Count >= 5) || LivingMages(activePlayer, u).Count >= 2)
                            activePlayer.currentMana = Mathf.Min(10, activePlayer.currentMana + (pa.mana > 0 ? pa.mana : 1));
                    }
                    else if (k == "tr_ma_1045_asteroid_ward_citadel" && OnceTurn(u, "tr_ma_1045_ts"))
                    {
                        if ((activePlayer.hand != null && activePlayer.hand.Count >= 4) || LivingMages(activePlayer, u).Count >= 2)
                        {
                            RestoreDef(activePlayer, u, pa.v1 > 0 ? pa.v1 : 5);
                            HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                }
            }
        }

        public static void OnTurnEndPreBurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            DeOnTurnEndPreBurn(activePlayer, otherPlayer);
            CeOnTurnEndPreBurn(activePlayer, otherPlayer);
            GiOnTurnEndPreBurn(activePlayer, otherPlayer);
            HyOnTurnEndPreBurn(activePlayer, otherPlayer);
            AbOnTurnEndPreBurn(activePlayer, otherPlayer);
            activePlayer.trLastTurnManualSkills = activePlayer.monManualSkillsTurn;
            activePlayer.trMaLastTurnSpells = activePlayer.spellsPlayedThisTurn;
            foreach (var u in Living(activePlayer))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                    string k = pa.kind;
                    if (k == "tr_be_896_winter_den_warmth" && OnceTurn(u, "tr_896_warm") && LivingBeasts(activePlayer).Count >= 2)
                    {
                        var w = LivingBeasts(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (k == "tr_be_1436_blood_scent_rally" && OnceTurn(u, "tr_1436_rally"))
                    {
                        var distinct = Living(otherPlayer).FindAll(e => IsWounded(e) || e.bleedTurns > 0);
                        if (distinct.Count >= 2)
                        {
                            var top2 = SortStrongest(LivingBeasts(activePlayer, u));
                            int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                            for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                            {
                                var tgt = top2[i];
                                int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.tr1436Buffed));
                                if (add > 0) { tgt.baseAtk += add; tgt.tr1436Buffed += add; }
                            }
                        }
                    }
                    else if (k == "tr_be_1458_dune_shark_carapace" && OnceTurn(u, "tr_1458_regen") && LivingBeasts(activePlayer).Count >= 2)
                    {
                        RestoreDef(activePlayer, u, pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (k == "tr_be_1205_dazzling_talon_tax" && OnceTurn(u, "tr_1205_tax") && LivingBeasts(activePlayer).Count >= 3)
                    {
                        var st = Strongest(Living(otherPlayer));
                        if (st != null) StripOneBuff(st);
                        bool ge70 = activePlayer.currentHp * 100 >= Mathf.Max(1, activePlayer.maxHp) * 70;
                        otherPlayer?.TakeLeaderDamage(ge70 ? (pa.v2 > 0 ? pa.v2 : 5) : (pa.face > 0 ? pa.face : 3));
                    }
                    else if (k == "tr_be_1255_pack_crown_dominion" && OnceTurn(u, "tr_1255_crown") && LivingBeasts(activePlayer).Count >= 3)
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var tgt in LivingBeasts(activePlayer))
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - tgt.tr1255Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.tr1255Buffed += add; }
                        }
                    }
                    // === WARRIORS TURN-END ===
                    else if (k == "tr_wa_1209_valkyrie_field_command" && OnceTurn(u, "tr_1209_cmd") && activePlayer.trWarAttackersTurn.Count >= 2)
                    {
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 5);
                        var w = LivingWarriors(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 4);
                    }
                    else if (k == "tr_wa_735_overgrown_flank_trap" && OnceTurn(u, "tr_735_trap"))
                    {
                        var rooted = Living(otherPlayer).FindAll(e => e.rootedTurns > 0);
                        if (rooted.Count > 0)
                        {
                            foreach (var eu in rooted) if (eu.IsAlive) DamageUnit(otherPlayer, activePlayer, eu, pa.v1 > 0 ? pa.v1 : 4, u);
                            var w = LivingWarriors(activePlayer).FindAll(IsWounded);
                            if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v2 > 0 ? pa.v2 : 4);
                        }
                    }
                    else if (k == "tr_wa_666_high_command_counter_tide" && OnceTurn(u, "tr_666_tide") && activePlayer.trWarAttackersTurn.Count >= 2)
                    {
                        var bCands = Living(otherPlayer).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 4);
                        bool bounced = bCands.Count > 0 && BounceEnemy(activePlayer, otherPlayer, Weakest(bCands));
                        if (!bounced)
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) DamageUnit(otherPlayer, activePlayer, st, pa.v1 > 0 ? pa.v1 : 7, u);
                            otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                        }
                    }
                    // === INSECTS TURN-END ===
                    else if (k == "tr_in_1176_sun_shell_swarm_horn" && OnceTurn(u, "tr_1176_horn") && LivingInsectsInclCocoon(activePlayer).Count >= 3)
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.monTotalBuff));
                        if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.monTotalBuff += add; }
                        CleanseOne(activePlayer, otherPlayer, u);
                    }
                    else if (k == "tr_in_892_chilled_sting_resonance" && OnceTurn(u, "tr_892_res"))
                    {
                        var cands = SortStrongest(Living(otherPlayer).FindAll(e => e.poisonDmg > 0 || e.bleedTurns > 0 || IsWeakened(e)));
                        int maxT = pa.cap > 0 ? pa.cap : 3;
                        for (int i = 0; i < Mathf.Min(maxT, cands.Count); i++)
                            DamageUnit(otherPlayer, activePlayer, cands[i], pa.v1 > 0 ? pa.v1 : 2, u);
                    }
                    else if (k == "tr_in_1187_radiant_brood_mend" && OnceTurn(u, "tr_1187_mend") && LivingInsectsInclCocoon(activePlayer).Count >= 3)
                    {
                        var w = ActiveInsects(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (k == "tr_in_1446_blood_nectar_siphon" && OnceTurn(u, "tr_1446_siph") && Living(otherPlayer).Exists(e => e.bleedTurns > 0 || e.poisonDmg > 0))
                    {
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                        var w = ActiveInsects(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (k == "tr_in_1440_silken_brood_ambush" && OnceTurn(u, "tr_1440_amb") && Living(otherPlayer).Exists(e => e.rootedTurns > 0 || e.blindTurns > 0))
                    {
                        SpawnInsectToken(activePlayer, otherPlayer, "Dune Spiderling", "Sand", 5, 9);
                        otherPlayer?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (k == "tr_in_963_cryo_hive_attrition" && OnceTurn(u, "tr_963_att"))
                    {
                        var cands = SortStrongest(Living(otherPlayer).FindAll(e => IsWeakened(e) || e.frozenTurns > 0 || e.rootedTurns > 0));
                        bool hitAny = false;
                        for (int i = 0; i < Mathf.Min(2, cands.Count); i++)
                        {
                            int pre = cands[i].currentDef;
                            DamageUnit(otherPlayer, activePlayer, cands[i], pa.v1 > 0 ? pa.v1 : 4, u);
                            if (cands[i].currentDef < pre || !cands[i].IsAlive) hitAny = true;
                        }
                        if (hitAny) HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 4);
                    }
                    // === UNDEAD TURN-END ===
                    else if (k == "tr_un_878_frost_armor_ward" && OnceTurn(u, "tr_un_878_te"))
                    {
                        var w = LivingUndead(activePlayer).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(activePlayer, Weakest(w), pa.v1 > 0 ? pa.v1 : 4);
                    }
                    // === MAGES TURN-END ===
                    else if (k == "tr_ma_1139_grave_spell_distill" && OnceTurn(u, "tr_ma_1139_te"))
                    {
                        if (activePlayer.spellsPlayedThisTurn >= 2 || (activePlayer.hand != null && activePlayer.hand.Count >= 5))
                        {
                            var st = Strongest(Living(otherPlayer));
                            if (st != null) DamageUnit(otherPlayer, activePlayer, st, pa.v1 > 0 ? pa.v1 : 3, u);
                            HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                    else if (k == "tr_ma_1195_astral_sanctum_ward" && OnceTurn(u, "tr_ma_1195_te") && activePlayer.hand != null && activePlayer.hand.Count >= 4)
                    {
                        RestoreDef(activePlayer, u, pa.v1 > 0 ? pa.v1 : 4);
                        HealLeader(activePlayer, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (k == "tr_ma_953_frozen_epoch_citadel" && OnceTurn(u, "tr_ma_953_te"))
                    {
                        var st = Strongest(Living(otherPlayer).FindAll(e => !IsUnitStatusImmune(otherPlayer, e)));
                        if (st != null) ApplyWeaken(otherPlayer, st, pa.v2 > 0 ? pa.v2 : 3, pa.dur > 0 ? pa.dur : 2);
                        if (activePlayer.hand != null && activePlayer.hand.Count >= 5) RestoreDef(activePlayer, u, pa.v3 > 0 ? pa.v3 : 5);
                    }
                }
            }
        }

        // =====================================================================
        // 3. MANUAL SKILL & EXTRA DRAW
        // =====================================================================
        public static void OnManualSkillPre(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || caster == null) return;
            DeOnManualSkillPre(player, opponent, caster);
            CeOnManualSkillPre(player, opponent, caster);
            HyOnManualSkillPre(player, opponent, caster);
            AbOnManualSkillPre(player, opponent, caster);
            if (IsWarrior(caster))
            {
                player.trWarSkillsTurn++;
                int wSk = player.trWarSkillsTurn;
                foreach (var u in Living(player))
                {
                    if (!u.IsAlive || u.silencedTurns > 0) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                    if (ops?.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_wa_834_volt_discipline_reflex" && OnceTurn(u, "tr_834_ref"))
                            ApplyTempDef(u, pa.v1 > 0 ? pa.v1 : 3);
                        else if (pa.kind == "tr_wa_832_storm_axe_charge" && wSk == 1 && OnceTurn(u, "tr_832_chg"))
                        {
                            u.tempTurnAtk += pa.atk > 0 ? pa.atk : 4;
                            u.trTempPierce = true;
                        }
                    }
                }
            }
            if (IsInsect(caster))
            {
                foreach (var u in Living(player))
                {
                    if (!u.IsAlive || u.silencedTurns > 0) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                    if (ops?.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa != null && pa.kind == "tr_in_844_static_antenna_relay" && OnceTurn(u, "tr_844_rel"))
                        {
                            player.currentMana = Mathf.Min(10, player.currentMana + 1);
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 3, u);
                        }
                    }
                }
            }
            if (IsUndead(caster))
            {
                foreach (var u in Living(player))
                {
                    if (!u.IsAlive || u.silencedTurns > 0) continue;
                    var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                    if (ops?.passives == null) continue;
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_un_846_volt_reaper_conduit" && OnceTurn(u, "tr_un_846_cond"))
                        {
                            var w = LivingUndead(player).FindAll(IsWounded);
                            if (w.Count > 0) RestoreDef(player, Weakest(w), pa.v1 > 0 ? pa.v1 : 3);
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v2 > 0 ? pa.v2 : 3, u);
                        }
                        else if (pa.kind == "tr_un_830_storm_banshee_shriek" && OnceTurn(u, "tr_un_830_shr"))
                        {
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, u);
                            if (BothGravesMonstersCount(player, opponent) >= 5) u.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        }
                        else if (pa.kind == "tr_un_829_static_blood_tax" && OnceTurn(u, "tr_un_829_tax"))
                        {
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, u);
                            HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                }
            }
            if (!IsBeast(caster)) return;
            player.trBeastSkillsTurn++;
            int bCnt = player.trBeastSkillsTurn;
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_be_779_static_tail_jolt" && OnceTurn(u, "tr_779_jolt"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 3, u);
                    }
                    else if (pa.kind == "tr_be_850_burrow_charge_surge" && OnceTurn(u, "tr_850_surge"))
                    {
                        u.tempTurnAtk += pa.atk > 0 ? pa.atk : 4;
                    }
                    else if (pa.kind == "tr_be_866_storm_wyvern_pack_chain" && bCnt == 2 && OnceTurn(u, "tr_866_chain"))
                    {
                        u.doubleStrike = true;
                    }
                }
            }
        }

        public static void OnExtraDraw(PlayerState player, PlayerState opponent)
        {
            if (player == null) return;
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa != null && pa.kind == "tr_be_590_current_glide_recovery" && OnceTurn(u, "tr_590_rec"))
                    {
                        var tgt = Strongest(LivingBeasts(player, u));
                        if (tgt != null)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - tgt.tr590Buffed));
                            if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.tr590Buffed += add; }
                        }
                        RestoreDef(player, u, pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (pa != null && pa.kind == "tr_ma_1429_dune_shaman_draw_boon" && OnceTurn(u, "tr_ma_1429_drw"))
                    {
                        var stM = Strongest(LivingMages(player, u));
                        if (stM != null) { stM.tempTurnAtk += pa.atk > 0 ? pa.atk : 2; ApplyTempDef(stM, pa.v1 > 0 ? pa.v1 : 2); }
                        RestoreDef(player, u, pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (pa != null && pa.kind == "tr_ma_1063_monolith_mana_tap" && OnceTurn(u, "tr_ma_1063_drw"))
                    {
                        player.currentMana = Mathf.Min(10, player.currentMana + (pa.mana > 0 ? pa.mana : 1));
                        RestoreDef(player, u, pa.v1 > 0 ? pa.v1 : 3);
                    }
                    else if (pa != null && pa.kind == "tr_ma_664_chrono_tide_bastion" && OnceTurn(u, "tr_ma_664_drw"))
                    {
                        RestoreDef(player, u, pa.v1 > 0 ? pa.v1 : 5);
                        HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (pa != null && pa.kind == "tr_ma_1330_gale_archive_flow" && OnceTurn(u, "tr_ma_1330_drw"))
                    {
                        HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, u);
                    }
                }
            }
        }

        public static void OnSpellCast(PlayerState player, PlayerState opponent)
        {
            if (player == null) return;
            DeOnSpellCast(player, opponent);
            CeOnSpellCast(player, opponent);
            foreach (var u in Living(player))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_ma_")) continue;
                    string k = pa.kind;
                    if (k == "tr_ma_708_runesmith_ward_shell" && OnceTurn(u, "tr_ma_708_sp"))
                    {
                        RestoreDef(player, u, pa.v1 > 0 ? pa.v1 : 3);
                        var wkM = Weakest(LivingMages(player, u));
                        if (wkM != null) ApplyTempDef(wkM, pa.v2 > 0 ? pa.v2 : 2);
                    }
                    else if (k == "tr_ma_1375_sand_oracle_omen" && OnceTurn(u, "tr_ma_1375_sp"))
                    {
                        var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                        if (st != null) ApplyBleed(opponent, st, pa.dur > 0 ? pa.dur : 3);
                        var w = LivingMages(player).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(player, Weakest(w), pa.v1 > 0 ? pa.v1 : 2);
                    }
                    else if (k == "tr_ma_691_astral_canopy_ward" && OnceTurn(u, "tr_ma_691_sp"))
                    {
                        RestoreDef(player, u, pa.v1 > 0 ? pa.v1 : 4);
                        HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (k == "tr_ma_772_lich_spell_jolt" && OnceTurn(u, "tr_ma_772_sp"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 3, u);
                        u.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                    }
                    else if (k == "tr_ma_1139_blight_alchemist_brew" && OnceTurn(u, "tr_ma_1139_sp"))
                    {
                        var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                        if (st != null) { ApplyVulnerable(opponent, st, 1); ApplyAntiHeal(opponent, st, pa.dur > 0 ? pa.dur : 2); }
                    }
                    else if (k == "tr_ma_509_pyre_grimoire_seal" && OnceTurn(u, "tr_ma_509_sp"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) { ApplyBurn(opponent, st, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2); StripOneBuff(st); }
                    }
                    else if (k == "tr_ma_731_verdant_scribe_ink" && OnceTurn(u, "tr_ma_731_sp"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - u.monTotalBuff));
                        if (add > 0) { u.baseAtk += add; u.baseDef += add; u.currentDef += add; u.monTotalBuff += add; }
                        RestoreDef(player, u, pa.v2 > 0 ? pa.v2 : 3);
                    }
                    else if (k == "tr_ma_1235_oracle_spell_sanctify" && OnceTurn(u, "tr_ma_1235_sp"))
                    {
                        var aff = LivingMages(player).FindAll(HasAnyDebuff);
                        if (aff.Count > 0) CleanseOne(player, opponent, Weakest(aff));
                        HealLeader(player, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (k == "tr_ma_1246_radiant_scribe_surge" && OnceTurn(u, "tr_ma_1246_sp"))
                    {
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v1 > 0 ? pa.v1 : 4, u);
                        if (player.currentHp * 100 >= Mathf.Max(1, player.maxHp) * 70) opponent?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (k == "tr_ma_930_frost_shaman_chill" && OnceTurn(u, "tr_ma_930_sp"))
                    {
                        var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                        for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(opponent, cands[i], pa.v1 > 0 ? pa.v1 : 3, 2);
                    }
                    else if (k == "tr_ma_1020_granite_grimoire_might" && OnceTurn(u, "tr_ma_1020_sp"))
                    {
                        ApplyTempDef(u, pa.v1 > 0 ? pa.v1 : 4);
                        if (HasLockedSlot(opponent) || Living(opponent).Exists(e => e.rootedTurns > 0))
                        {
                            var st = Strongest(Living(opponent));
                            if (st != null) DamageUnit(opponent, player, st, pa.v2 > 0 ? pa.v2 : 4, u);
                        }
                    }
                    else if (k == "tr_ma_1063_stone_lich_archive" && OnceTurn(u, "tr_ma_1063_sp"))
                    {
                        var tgt = Strongest(LivingMages(player, u));
                        if (tgt != null)
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - tgt.trMa1063Buffed));
                            if (add > 0) { tgt.baseDef += add; tgt.currentDef += add; tgt.trMa1063Buffed += add; }
                        }
                        HealLeader(player, pa.hp > 0 ? pa.hp : 3);
                    }
                    else if (k == "tr_ma_818_chrono_volt_overclock" && OnceTurn(u, "tr_ma_818_sp"))
                    {
                        u.doubleStrike = true;
                        player.currentMana = Mathf.Min(10, player.currentMana + (pa.mana > 0 ? pa.mana : 1));
                    }
                    else if (k == "tr_ma_1048_archmage_stone_mastery" && OnceTurn(u, "tr_ma_1048_sp"))
                    {
                        var tgt = Strongest(LivingMages(player, u)) ?? u;
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - tgt.trMa1048Buffed));
                        if (add > 0) { tgt.baseAtk += add; tgt.baseDef += add; tgt.currentDef += add; tgt.trMa1048Buffed += add; }
                        var st = Strongest(Living(opponent));
                        if (st != null) DamageUnit(opponent, player, st, pa.v2 > 0 ? pa.v2 : 4, u);
                    }
                    else if (k == "tr_ma_1330_sky_archmage_discount" && OnceTurn(u, "tr_ma_1330_sp"))
                    {
                        foreach (var mg in LivingMages(player))
                        {
                            mg.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                            mg.monTempEv = Mathf.Max(mg.monTempEv, pa.ev > 0 ? pa.ev : 15);
                        }
                    }
                    else if (k == "tr_ma_661_tidal_archmage_sovereign" && OnceTurn(u, "tr_ma_661_sp"))
                    {
                        var top2 = SortStrongest(Living(opponent));
                        for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], pa.v1 > 0 ? pa.v1 : 5, u);
                        if (CurrentTurn - u.trMa661LastDrawTurn >= 2) { u.trMa661LastDrawTurn = CurrentTurn; DrawExtraCard(player, opponent); }
                    }
                }
            }
            if (opponent == null) return;
            foreach (var u in Living(opponent))
            {
                if (!u.IsAlive || u.silencedTurns > 0) continue;
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives == null) continue;
                foreach (var pa in ops.passives)
                {
                    if (pa == null) continue;
                    string k = pa.kind;
                    if (k == "tr_ma_1094_dark_oracle_spell_tax" && OnceTurn(u, "tr_ma_1094_tax"))
                    {
                        player.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        var st = Strongest(Living(player));
                        if (st != null) ApplyVulnerable(player, st, 1);
                    }
                    else if (k == "tr_ma_1223_radiant_lich_seal" && OnceTurn(u, "tr_ma_1223_sp"))
                    {
                        var aff = LivingMages(opponent).FindAll(HasAnyDebuff);
                        if (aff.Count > 0) CleanseOne(opponent, player, Strongest(aff));
                        var st = Strongest(Living(player).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(player, e)));
                        if (st != null) ApplyBlind(player, st, pa.dur > 0 ? pa.dur : 1);
                    }
                    else if (k == "tr_ma_515_counter_star_flare" && OnceTurn(u, "tr_ma_515_sp"))
                    {
                        var st = Strongest(Living(player));
                        if (st != null) { DamageUnit(player, opponent, st, pa.v1 > 0 ? pa.v1 : 5, u); if (st.IsAlive) ApplyBurn(player, st, pa.v2 > 0 ? pa.v2 : 4, pa.dur > 0 ? pa.dur : 2); }
                    }
                    else if (k == "tr_ma_1308_wind_spell_siphon" && OnceTurn(u, "tr_ma_1308_sp"))
                    {
                        RestoreDef(opponent, u, pa.v1 > 0 ? pa.v1 : 5);
                        if (CurrentTurn - u.trMa1308LastDrawTurn >= 2) { u.trMa1308LastDrawTurn = CurrentTurn; DrawExtraCard(opponent, player); }
                    }
                    else if (k == "tr_ma_1148_arcane_eclipse_tax" && OnceTurn(u, "tr_ma_1148_sp"))
                    {
                        player.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        HealLeader(opponent, pa.hp > 0 ? pa.hp : 4);
                        u.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                    }
                    else if (k == "tr_ma_1153_temporal_counter_tax" && OnceTurn(u, "tr_ma_1153_sp"))
                    {
                        player.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                        player.lockedManaNext = Mathf.Min(3, player.lockedManaNext + 1);
                        HealLeader(opponent, pa.hp > 0 ? pa.hp : 4);
                    }
                }
            }
        }

        // =====================================================================
        // 4. COMBAT HOOKS
        // =====================================================================
        public static int GetAttackBonusDamage(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender)
        {
            if (attacker == null || attacker.silencedTurns > 0 || defender == null) return 0;
            int bonus = DeAttackBonusDmg(atkSide, defSide, attacker, defender) + CeAttackBonusDmg(atkSide, defSide, attacker, defender) + GiAttackBonusDmg(atkSide, defSide, attacker, defender) + HyAttackBonusDmg(atkSide, defSide, attacker, defender) + AbAttackBonusDmg(atkSide, defSide, attacker, defender);
            attacker.trPreStealth = attacker.stealthGranted || attacker.stealthTurns > 0;
            int otherB = LivingBeasts(atkSide, attacker).Count;
            int allB = LivingBeasts(atkSide).Count;
            var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
            if (ops?.passives == null) return 0;
            attacker.trUnPreDebuffed = HasAnyDebuff(defender);
            attacker.trUnPreWoundedBleed = IsWounded(defender) || defender.bleedTurns > 0;
            attacker.trUnPrePoisRoot = defender.poisonDmg > 0 || defender.rootedTurns > 0;
            attacker.trMaPreBurning = defender.burnTurns > 0;
            attacker.trMaPreWkFrz = IsWeakened(defender) || defender.frozenTurns > 0;
            attacker.trMaPreRoot = defender.rootedTurns > 0;
            attacker.trMaPreHandGe4 = atkSide?.hand != null && atkSide.hand.Count >= 4;
            foreach (var pa in ops.passives)
            {
                if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                string k = pa.kind;
                if (k == "tr_be_676_venom_pack_ambush" && otherB >= 1 && OnceTurn(attacker, "tr_676_amb"))
                    bonus += pa.v1 > 0 ? pa.v1 : 2;
                else if (k == "tr_be_676_predators_siphon" && (defender.poisonDmg > 0 || defender.rootedTurns > 0) && OnceTurn(attacker, "tr_676_siph"))
                {
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                    RestoreDef(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 2);
                }
                else if (k == "tr_be_885_frost_coil_strike" && (defender.weakenedTurns > 0 || defender.GetEffectiveAtk(null) < (defender.data != null ? defender.data.atk : defender.baseAtk)) && OnceTurn(attacker, "tr_885_bonus"))
                    bonus += pa.v2 > 0 ? pa.v2 : 3;
                else if (k == "tr_be_1032_cavern_stalker" && attacker.trPreStealth && otherB >= 1 && OnceTurn(attacker, "tr_1032_stalk"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_be_685_canopy_pack_frenzy" && otherB >= 1 && OnceTurn(attacker, "tr_685_frenzy"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, otherB * (pa.v1 > 0 ? pa.v1 : 2));
                else if (k == "tr_be_789_spark_dive_predator" && OnceTurn(attacker, "tr_789_dive") && Weakest(Living(defSide)) == defender)
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_be_992_stone_claw_rend" && (defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt") || defender.IsBarrier || defender.flatDamageReduction > 0 || MonsterMechanicsEngine.GetCombatDmgReduce(defSide, defender, attacker) > 0) && OnceTurn(attacker, "tr_992_rend"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_be_1228_sun_fang_pursuit" && (atkSide.currentHp >= defSide.currentHp || allB >= 3) && OnceTurn(attacker, "tr_1228_purs"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_be_1131_night_pack_siphon" && otherB >= 1 && HasAnyDebuff(defender) && OnceTurn(attacker, "tr_1131_siph"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_be_1322_sky_wyvern_cleave" && allB >= 3 && OnceTurn(attacker, "tr_1322_bonus"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_be_648_high_tide_momentum" && otherB >= 1 && OnceTurn(attacker, "tr_648_mom"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, atkSide.hand != null ? atkSide.hand.Count : 0);
                else if (k == "tr_be_697_kelp_jaw_overwhelm" && attacker.currentDef > defender.currentDef && OnceTurn(attacker, "tr_697_over"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_be_1001_crag_stampede_gore" && (IsWounded(defender) || defender.IsBarrier) && OnceTurn(attacker, "tr_1001_gore"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_be_647_abyssal_tide_pack_rush" && OnceTurn(attacker, "tr_647_rush"))
                {
                    if (otherB >= 1) bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, otherB * (pa.v1 > 0 ? pa.v1 : 2));
                    if (atkSide.hand != null && atkSide.hand.Count >= 4) RestoreDef(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                }
                else if (k == "tr_be_547_king_of_the_hunt" && otherB >= 1 && OnceTurn(attacker, "tr_547_hunt"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 9, otherB * (pa.v1 > 0 ? pa.v1 : 3));
                // === WARRIORS ATTACK BONUS ===
                else if (k == "tr_wa_1336_wind_formation_shift" && (IsFlank(SlotOf(atkSide, attacker)) || OppLaneEmpty(defSide, SlotOf(atkSide, attacker))) && OnceTurn(attacker, "tr_1336_shf"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_wa_875_frost_lance_formation" && (IsCenter(SlotOf(atkSide, attacker)) || AdjWarriors(atkSide, SlotOf(atkSide, attacker)).Count >= 2) && OnceTurn(attacker, "tr_875_form"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_wa_931_duelist_cold_edge" && IsFlank(SlotOf(atkSide, attacker)) && OnceTurn(attacker, "tr_931_flk"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_wa_1225_sun_axe_duelist" && (atkSide.currentHp >= defSide.currentHp || defender.GetEffectiveAtk(null) > attacker.GetEffectiveAtk(null)) && OnceTurn(attacker, "tr_1225_duel"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_733_canopy_volley_archer" && OtherWarriorAttacked(atkSide, attacker) && OnceTurn(attacker, "tr_733_vol"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_989_iron_vanguard_lockdown" && defender.GetEffectiveAtk(null) >= 12 && OnceTurn(attacker, "tr_989_atk"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    StripOneBuff(defender);
                }
                else if (k == "tr_wa_1297_twin_gale_followup" && OtherWarriorAttacked(atkSide, attacker) && OnceTurn(attacker, "tr_1297_fup"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    attacker.monTempEv = Mathf.Max(attacker.monTempEv, pa.ev > 0 ? pa.ev : 20);
                }
                else if (k == "tr_wa_1373_sandshear_duelist" && (IsWounded(defender) || defender.bleedTurns > 0) && OnceTurn(attacker, "tr_1373_duel"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_633_high_tide_lance" && atkSide.hand != null && atkSide.hand.Count >= 4 && OnceTurn(attacker, "tr_633_ht"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_979_trampled_formation" && HasLockedSlot(defSide) && OnceTurn(attacker, "tr_979_trm"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_565_blazing_vanguard_marshal" && OtherWarriorAttacked(atkSide, attacker) && OnceTurn(attacker, "tr_565_mar"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_wa_1356_wind_breakthrough" && (OppLaneEmpty(defSide, SlotOf(atkSide, attacker)) || OtherWarriorAttacked(atkSide, attacker)) && OnceTurn(attacker, "tr_1356_brk"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                // === INSECTS ATTACK BONUS ===
                else if (k == "tr_in_520_brood_flame_sting" && LivingInsectsInclCocoon(atkSide).Count >= 3 && OnceTurn(attacker, "tr_520_sting"))
                    bonus += pa.v1 > 0 ? pa.v1 : 2;
                else if (k == "tr_in_783_hive_venom_finisher" && (defender.poisonDmg > 0 || defender.burnTurns > 0 || defender.bleedTurns > 0) && OnceTurn(attacker, "tr_783_fin"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_in_497_ember_locust_ambush" && attacker.trPreStealth && OnceTurn(attacker, "tr_497_amb"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_in_586_tide_swarm_scythe" && OnceTurn(attacker, "tr_586_scy"))
                {
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 5, GraveInsectsCount(atkSide));
                    if (LivingInsectsInclCocoon(atkSide).Count >= 3 && CurrentTurn - attacker.tr586LastDrawTurn >= 2)
                    {
                        attacker.tr586LastDrawTurn = CurrentTurn;
                        DrawExtraCard(atkSide, defSide);
                    }
                }
                else if (k == "tr_in_1406_sand_scorpion_sting" && (defender.bleedTurns > 0 || defender.poisonDmg > 0) && OnceTurn(attacker, "tr_1406_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_in_542_pyre_mandible_frenzy" && OnceTurn(attacker, "tr_542_frz"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, LivingInsectsInclCocoon(atkSide, attacker).Count * (pa.v1 > 0 ? pa.v1 : 2));
                else if (k == "tr_in_994_burrow_carapace_snare" && defender.rootedTurns > 0 && OnceTurn(attacker, "tr_994_snare"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                    StripOneBuff(defender);
                }
                else if (k == "tr_in_749_venom_hornet_exec" && (defender.poisonDmg > 0 || defender.rootedTurns > 0) && OnceTurn(attacker, "tr_749_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_in_968_glacier_widow_ambush" && attacker.trPreStealth && OnceTurn(attacker, "tr_968_amb"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_in_1411_sanguine_swarm_sting" && (IsWounded(defender) || defender.bleedTurns > 0) && OnceTurn(attacker, "tr_1411_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_in_1351_cyclone_dragonfly_swarm" && OnceTurn(attacker, "tr_1351_swm"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, LivingInsectsInclCocoon(atkSide, attacker).Count * (pa.v1 > 0 ? pa.v1 : 2));
                else if (k == "tr_in_1449_dune_centipede_ravager" && GraveInsectsCount(atkSide) >= 3 && OnceTurn(attacker, "tr_1449_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_in_1465_cambrian_apex_devourer" && OnceTurn(attacker, "tr_1465_bon"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 8, GraveInsectsCount(atkSide) * (pa.v1 > 0 ? pa.v1 : 2));
                // === UNDEAD ATTACK BONUS ===
                else if (k == "tr_un_901_frost_grave_chill" && GraveMonstersCount(defSide) >= 2 && OnceTurn(attacker, "tr_un_901_bon"))
                    bonus += pa.v2 > 0 ? pa.v2 : 2;
                else if (k == "tr_un_1114_phantom_soul_drain" && (GraveUndeadCount(atkSide) >= 1 || attacker.trUnPreDebuffed) && OnceTurn(attacker, "tr_un_1114_drn"))
                {
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 2);
                }
                else if (k == "tr_un_1378_tomb_ambush_revenant" && attacker.trUnPreWoundedBleed && OnceTurn(attacker, "tr_un_1378_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_un_1076_cursed_shroud_drain" && attacker.trUnPreDebuffed && OnceTurn(attacker, "tr_un_1076_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_un_1431_sand_banshee_wail" && attacker.trPreStealth && OnceTurn(attacker, "tr_un_1431_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_un_703_venom_banshee_elegy" && attacker.trUnPrePoisRoot && OnceTurn(attacker, "tr_un_703_bon"))
                {
                    bonus += pa.v2 > 0 ? pa.v2 : 4;
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 4);
                }
                else if (k == "tr_un_1016_tomb_iron_bulwark" && attacker.currentDef > defender.currentDef && OnceTurn(attacker, "tr_un_1016_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_un_1292_wind_soul_plunder" && GraveMonstersCount(defSide) >= 3 && OnceTurn(attacker, "tr_un_1292_plun"))
                {
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                }
                else if (k == "tr_un_1121_bone_dragon_entomb" && OnceTurn(attacker, "tr_un_1121_bon"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 6, GraveUndeadCount(atkSide) * (pa.v1 > 0 ? pa.v1 : 2));
                else if (k == "tr_un_1346_headless_gale_rider" && (OppLaneEmpty(defSide, SlotOf(atkSide, attacker)) || GraveMonstersCount(defSide) >= 4) && OnceTurn(attacker, "tr_un_1346_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_un_1274_sky_bone_wyrm_haste" && GraveMonstersCount(defSide) >= 4 && OnceTurn(attacker, "tr_un_1274_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_un_1066_ancient_vampire_sovereign" && attacker.trPreStealth && OnceTurn(attacker, "tr_un_1066_bon"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
                    StripOneBuff(defender);
                }
                // === MAGES ATTACK BONUS ===
                else if (k == "tr_ma_571_constellation_hand_edge" && OnceTurn(attacker, "tr_ma_571_bon"))
                    bonus += Mathf.Min(pa.cap > 0 ? pa.cap : 4, atkSide?.hand != null ? atkSide.hand.Count : 0);
                else if (k == "tr_ma_1211_gem_prism_stealth" && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1211_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_ma_1094_dark_oracle_spell_tax" && attacker.trMaPreHandGe4 && OnceTurn(attacker, "tr_ma_1094_atk"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_ma_1419_sand_alchemist_cleave" && attacker.trMaPreHandGe4 && OnceTurn(attacker, "tr_ma_1419_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 3;
                else if (k == "tr_ma_509_pyre_grimoire_seal" && attacker.trMaPreBurning && OnceTurn(attacker, "tr_ma_509_atk"))
                {
                    bonus += pa.v2 > 0 ? pa.v2 : 4;
                    defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "tr_ma_706_chrono_vine_portal" && attacker.trUnPrePoisRoot && OnceTurn(attacker, "tr_ma_706_atk"))
                {
                    bonus += pa.v2 > 0 ? pa.v2 : 4;
                    if (defSide != null) defSide.lockedManaNext = Mathf.Min(3, defSide.lockedManaNext + 1);
                }
                else if (k == "tr_ma_1039_stone_oracle_breaker" && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1039_bon"))
                    bonus += (defender.IsBarrier || defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt")) ? (pa.v2 > 0 ? pa.v2 : 7) : (pa.v1 > 0 ? pa.v1 : 5);
                else if (k == "tr_ma_1246_illuminated_hand_strike" && (attacker.trMaPreHandGe4 || (atkSide != null && atkSide.spellsPlayedThisTurn >= 1)) && OnceTurn(attacker, "tr_ma_1246_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 4;
                else if (k == "tr_ma_910_frost_grimoire_shatter" && attacker.trMaPreWkFrz && OnceTurn(attacker, "tr_ma_910_bon"))
                {
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                    var st = Strongest(Living(defSide).FindAll(e => e != defender && !IsUnitStatusImmune(defSide, e)));
                    if (st != null) ApplyWeaken(defSide, st, pa.v2 > 0 ? pa.v2 : 3, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "tr_ma_1048_conclave_earth_breaker" && (defender.IsBarrier || defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt") || attacker.trMaPreRoot) && OnceTurn(attacker, "tr_ma_1048_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 5;
                else if (k == "tr_ma_1148_shadow_queen_espionage" && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1148_bon"))
                    bonus += pa.v1 > 0 ? pa.v1 : 6;
            }
            return bonus;
        }

        public static void OnAttackAfter(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker, MonsterInstance defender, int dmg, int dealt, int defPreDef, bool defWasRooted = false)
        {
            if (attacker == null || defender == null) return;
            DeOnAttackAfter(atkSide, defSide, attacker, defender, dmg, dealt, defPreDef);
            CeOnAttackAfter(atkSide, defSide, attacker, defender, dmg, defPreDef);
            GiOnAttackAfter(atkSide, defSide, attacker, defender, dmg, defPreDef);
            HyOnAttackAfter(atkSide, defSide, attacker, defender);
            AbOnAttackAfter(atkSide, defSide, attacker, defender);
            int otherB = LivingBeasts(atkSide, attacker).Count;
            int allB = LivingBeasts(atkSide).Count;
            bool defWasWounded = defPreDef < defender.baseDef;
            if (attacker.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                        string k = pa.kind;
                        if (k == "tr_be_676_venom_pack_ambush" && defender.IsAlive && otherB >= 1 && OnceTurn(attacker, "tr_676_pois"))
                            ApplyPoison(defSide, defender, pa.v2 > 0 ? pa.v2 : 2);
                        else if (k == "tr_be_885_frost_coil_strike" && defender.IsAlive && allB >= 2 && OnceTurn(attacker, "tr_885_wk"))
                            ApplyWeaken(defSide, defender, pa.v1 > 0 ? pa.v1 : 2, pa.dur > 0 ? pa.dur : 2);
                        else if (k == "tr_be_850_thunder_tunnel_breach" && (defWasRooted || defender.disarmTurns > 0 || defender.skillLockedTurns > 0) && OnceTurn(attacker, "tr_850_breach"))
                        {
                            var wk = Weakest(Living(defSide).FindAll(e => e != defender));
                            if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v1 > 0 ? pa.v1 : 4, attacker);
                        }
                        else if (k == "tr_be_1049_crushing_jaw_finisher" && !defender.IsAlive && otherB >= 1 && OnceTurn(attacker, "tr_1049_fin"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 9;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - attacker.monTotalBuff));
                            if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                        else if (k == "tr_be_1131_night_pack_siphon")
                        {
                            if (dealt > 0) HealLeader(atkSide, Mathf.Max(1, (dealt * (pa.pct > 0 ? pa.pct : 30)) / 100));
                            if (defender.IsAlive && otherB >= 1 && HasAnyDebuff(defender) && OnceTurn(attacker, "tr_1131_ah"))
                                ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2);
                        }
                        else if (k == "tr_be_1212_sun_horn_stampede" && defender.blindTurns > 0 && OnceTurn(attacker, "tr_1212_atk"))
                        {
                            if (defender.IsAlive) StripOneBuff(defender);
                            var wkB = Weakest(LivingBeasts(atkSide, attacker));
                            if (wkB != null) ApplyTempDef(wkB, pa.v1 > 0 ? pa.v1 : 3);
                        }
                        else if (k == "tr_be_1322_sky_wyvern_cleave")
                        {
                            int clD = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clD, attacker);
                            if (defender.IsAlive && allB >= 3 && OnceTurn(attacker, "tr_1322_push"))
                                PushAdjLeftFirst(defSide, atkSide, defender);
                        }
                        else if (k == "tr_be_648_tidal_herd_trample" && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "tr_be_648_high_tide_momentum" && !defender.IsAlive && OnceTurn(attacker, "tr_648_mana"))
                            atkSide.currentMana = Mathf.Min(10, atkSide.currentMana + 1);
                        else if (k == "tr_be_697_kelp_jaw_overwhelm" && defender.IsAlive && OnceTurn(attacker, "tr_697_pois"))
                            ApplyPoison(defSide, defender, pa.v2 > 0 ? pa.v2 : 3);
                        else if (k == "tr_be_1001_crag_stampede_gore" && !defender.IsAlive && OnceTurn(attacker, "tr_1001_kill"))
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                        else if (k == "tr_be_547_apex_magma_predator" && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "tr_be_547_king_of_the_hunt")
                        {
                            if (defender.IsAlive && OnceTurn(attacker, "tr_547_burn"))
                                ApplyBurn(defSide, defender, 4, pa.dur > 0 ? pa.dur : 2);
                            if (!defender.IsAlive && OnceTurn(attacker, "tr_547_kill"))
                            {
                                defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 8);
                                foreach (var b in LivingBeasts(atkSide, attacker)) b.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            }
                        }
                        // === WARRIORS ON-ATTACK-AFTER ===
                        else if (k == "tr_wa_494_torch_kill_momentum" && !defender.IsAlive && OnceTurn(attacker, "tr_494_kill"))
                        {
                            var st = Strongest(Living(defSide));
                            if (st != null) ApplyBurn(defSide, st, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                        }
                        else if (k == "tr_wa_875_frost_lance_formation" && defender.IsAlive && (IsCenter(SlotOf(atkSide, attacker)) || AdjWarriors(atkSide, SlotOf(atkSide, attacker)).Count >= 2) && OnceTurn(attacker, "tr_875_wk"))
                            ApplyWeaken(defSide, defender, pa.v2 > 0 ? pa.v2 : 2, pa.dur > 0 ? pa.dur : 2);
                        else if (k == "tr_wa_931_duelist_cold_edge" && !defender.IsAlive && OnceTurn(attacker, "tr_931_kill"))
                        {
                            attacker.stealthGranted = true; attacker.stealthTurns = Mathf.Max(attacker.stealthTurns, 2);
                        }
                        else if (k == "tr_wa_1225_sun_axe_duelist" && !defender.IsAlive && OnceTurn(attacker, "tr_1225_kill"))
                            RestoreDef(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 4);
                        else if (k == "tr_wa_1434_sand_crippling_cut" && defender.IsAlive && OnceTurn(attacker, "tr_1434_cut"))
                        {
                            ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                            if (defWasWounded) ApplyBlind(defSide, defender, 1);
                        }
                        else if (k == "tr_wa_733_canopy_volley_archer" && defender.IsAlive && OnceTurn(attacker, "tr_733_pois"))
                            ApplyPoison(defSide, defender, pa.v2 > 0 ? pa.v2 : 3);
                        else if (k == "tr_wa_1297_twin_gale_followup")
                        {
                            int clD = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clD, attacker);
                        }
                        else if ((k == "tr_wa_1373_sandshear_duelist" || k == "tr_wa_1356_gale_lancer_wedge" || k == "tr_wa_867_lightning_valkyrie_sovereign") && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "tr_wa_633_high_tide_lance" && !defender.IsAlive && OnceTurn(attacker, "tr_633_draw"))
                            DrawExtraCard(atkSide, defSide);
                        else if (k == "tr_wa_710_briar_vanguard_pin" && (defWasRooted || defender.poisonDmg > 0) && OnceTurn(attacker, "tr_710_pin"))
                        {
                            if (defender.IsAlive) StripOneBuff(defender);
                            var w = LivingWarriors(atkSide).FindAll(IsWounded);
                            if (w.Count > 0) RestoreDef(atkSide, Weakest(w), pa.v2 > 0 ? pa.v2 : 4);
                        }
                        else if (k == "tr_wa_832_thunder_kill_cleave" && !defender.IsAlive && OnceTurn(attacker, "tr_832_kill"))
                        {
                            int dSl = SlotOf(defSide, defender);
                            foreach (var adj in AdjUnits(defSide, dSl))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, pa.v1 > 0 ? pa.v1 : 5, attacker);
                            var st = Strongest(Living(defSide).FindAll(e => !IsUnitStatusImmune(defSide, e)));
                            if (st != null) ApplyDisarm(defSide, st, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_wa_979_trampled_formation" && OnceTurn(attacker, "tr_979_lock"))
                            LockLeftmostEmptySlot(defSide, pa.dur > 0 ? pa.dur : 1);
                        else if (k == "tr_wa_565_blazing_vanguard_marshal")
                        {
                            if (defender.IsAlive && OtherWarriorAttacked(atkSide, attacker) && OnceTurn(attacker, "tr_565_burn"))
                                ApplyBurn(defSide, defender, 4, pa.dur > 0 ? pa.dur : 2);
                            if (!defender.IsAlive && OnceTurn(attacker, "tr_565_kill"))
                                foreach (var adj in AdjWarriors(atkSide, SlotOf(atkSide, attacker))) adj.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                        }
                        // === INSECTS ON-ATTACK-AFTER ===
                        else if (k == "tr_in_520_brood_flame_sting" && defender.IsAlive && LivingInsectsInclCocoon(atkSide).Count >= 3 && OnceTurn(attacker, "tr_520_burn"))
                            ApplyBurn(defSide, defender, 3, pa.dur > 0 ? pa.dur : 2);
                        else if (k == "tr_in_497_ember_locust_ambush" && attacker.trPreStealth)
                        {
                            if (defender.IsAlive && OnceTurn(attacker, "tr_497_burn"))
                                ApplyBurn(defSide, defender, 3, pa.dur > 0 ? pa.dur : 2);
                            else if (!defender.IsAlive && OnceTurn(attacker, "tr_497_kill"))
                                SpawnInsectToken(atkSide, defSide, "Ember Locust", "Fire", 5, 8);
                        }
                        else if (k == "tr_in_1406_sand_scorpion_sting" && defender.IsAlive && OnceTurn(attacker, "tr_1406_bld"))
                            ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        else if (k == "tr_in_542_centipede_swarm_march" || k == "tr_in_1449_dune_centipede_ravager")
                        {
                            int clDmg = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                            if (k == "tr_in_1449_dune_centipede_ravager" && defender.IsAlive && OnceTurn(attacker, "tr_1449_bld"))
                                ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (k == "tr_in_749_venom_hornet_exec" && !defender.IsAlive && OnceTurn(attacker, "tr_749_kill"))
                        {
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                            SpawnInsectToken(atkSide, defSide, "Venom Wasp", "Nature", 6, 9);
                        }
                        else if (k == "tr_in_968_glacier_widow_ambush" && attacker.trPreStealth)
                        {
                            if (defender.IsAlive && OnceTurn(attacker, "tr_968_frz"))
                                ApplyFreeze(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                            else if (!defender.IsAlive && OnceTurn(attacker, "tr_968_kill"))
                            {
                                var st = Strongest(Living(defSide).FindAll(e => !IsUnitStatusImmune(defSide, e)));
                                if (st != null) ApplyWeaken(defSide, st, pa.v2 > 0 ? pa.v2 : 3);
                            }
                        }
                        else if ((k == "tr_in_1411_dune_hornet_pierce" || k == "tr_in_1465_cambrian_apex_devourer") && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                            if (k == "tr_in_1465_cambrian_apex_devourer" && OnceTurn(attacker, "tr_1465_kill"))
                            {
                                RestoreDef(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 6);
                                defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                            }
                        }
                        else if (k == "tr_in_1411_sanguine_swarm_sting" && defender.IsAlive && OnceTurn(attacker, "tr_1411_bld"))
                            ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        else if (k == "tr_in_1351_cyclone_dragonfly_swarm" && !defender.IsAlive && OnceTurn(attacker, "tr_1351_kill"))
                            DrawExtraCard(atkSide, defSide);
                        // === UNDEAD ON-ATTACK-AFTER ===
                        else if (k == "tr_un_901_frost_grave_chill" && defender.IsAlive && OnceTurn(attacker, "tr_un_901_wk"))
                            ApplyWeaken(defSide, defender, pa.v1 > 0 ? pa.v1 : 2, pa.dur > 0 ? pa.dur : 2);
                        else if (k == "tr_un_1114_crypt_hunger_siphon" && !defender.IsAlive && OnceTurn(attacker, "tr_un_1114_kill"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - attacker.monTotalBuff));
                            if (add > 0) { attacker.baseAtk += add; attacker.monTotalBuff += add; }
                            RestoreDef(atkSide, attacker, pa.v2 > 0 ? pa.v2 : 3);
                        }
                        else if (k == "tr_un_1378_tomb_ambush_revenant" && defender.IsAlive && attacker.trUnPreWoundedBleed && OnceTurn(attacker, "tr_un_1378_bld"))
                            ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        else if (k == "tr_un_1396_sand_wraith_bleed" && OnceTurn(attacker, "tr_un_1396_bld"))
                        {
                            if (defender.IsAlive) ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                            if (GraveUndeadCount(atkSide) >= 2) defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 2);
                        }
                        else if (k == "tr_un_1076_cursed_shroud_drain" && OnceTurn(attacker, "tr_un_1076_ah"))
                        {
                            if (defender.IsAlive) ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2);
                            if (attacker.trUnPreDebuffed && dealt > 0)
                                HealLeader(atkSide, Mathf.Max(1, (dealt * (pa.pct > 0 ? pa.pct : 30)) / 100));
                        }
                        else if (k == "tr_un_1390_dune_tomb_mill" && OnceTurn(attacker, "tr_un_1390_mill"))
                        {
                            MillOpponent(defSide, 1);
                            if (defender.IsAlive && attacker.trUnPreWoundedBleed && !defender.IsBarrier)
                                ApplyBlind(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_un_1420_headless_knight_cleave")
                        {
                            int clDmg = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                            if (!defender.IsAlive && OnceTurn(attacker, "tr_un_1420_kill"))
                            {
                                ApplyTempDef(attacker, pa.v1 > 0 ? pa.v1 : 3);
                                var st = Strongest(Living(defSide).FindAll(e => !e.IsBarrier));
                                if (st != null) ApplyBleed(defSide, st, pa.dur > 0 ? pa.dur : 3);
                            }
                        }
                        else if (k == "tr_un_1431_sand_banshee_wail" && attacker.trPreStealth && (defWasWounded || !defender.IsAlive) && OnceTurn(attacker, "tr_un_1431_face"))
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        else if (k == "tr_un_703_venom_banshee_elegy" && defender.IsAlive && OnceTurn(attacker, "tr_un_703_pois"))
                            ApplyPoison(defSide, defender, pa.v1 > 0 ? pa.v1 : 3);
                        else if (k == "tr_un_743_crypt_ghoul_siphon" && OnceTurn(attacker, "tr_un_743_siph"))
                        {
                            bool prePw = defWasWounded || defender.poisonDmg > 0;
                            if (defender.IsAlive) { ApplyPoison(defSide, defender, pa.v1 > 0 ? pa.v1 : 3); ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2); }
                            if (prePw && dealt > 0) RestoreDef(atkSide, attacker, Mathf.Max(1, (dealt * (pa.pct > 0 ? pa.pct : 50)) / 100));
                        }
                        else if ((k == "tr_un_830_spectral_volt_pierce" || k == "tr_un_1346_headless_gale_rider" || k == "tr_un_1066_ancient_vampire_sovereign") && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                            if (k == "tr_un_830_spectral_volt_pierce" && OnceTurn(attacker, "tr_un_830_kill"))
                            {
                                atkSide.currentMana = Mathf.Min(10, atkSide.currentMana + 1);
                                var st = Strongest(Living(defSide).FindAll(e => !IsUnitStatusImmune(defSide, e)));
                                if (st != null) ApplyDisarm(defSide, st, pa.dur > 0 ? pa.dur : 1);
                            }
                        }
                        else if (k == "tr_un_829_volt_vampire_siphon" && OnceTurn(attacker, "tr_un_829_siph"))
                        {
                            if (dealt > 0) RestoreDef(atkSide, attacker, Mathf.Max(1, (dealt * (pa.pct > 0 ? pa.pct : 50)) / 100));
                            if (attacker.trUnPreDebuffed) atkSide.currentMana = Mathf.Min(10, atkSide.currentMana + 1);
                        }
                        else if (k == "tr_un_1121_ossuary_kill_harvest" && !defender.IsAlive && OnceTurn(attacker, "tr_un_1121_kill"))
                        {
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                            HealLeader(atkSide, pa.hp > 0 ? pa.hp : 5);
                        }
                        else if (k == "tr_un_1274_sky_bone_wyrm_haste" && OnceTurn(attacker, "tr_un_1274_mill"))
                            MillOpponent(defSide, 1);
                        else if (k == "tr_un_1274_gale_reaper_kill" && !defender.IsAlive && OnceTurn(attacker, "tr_un_1274_kill"))
                        {
                            attacker.stealthGranted = true; attacker.stealthTurns = Mathf.Max(attacker.stealthTurns, 2);
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 5);
                        }
                        else if (k == "tr_un_1066_crimson_monolith_feast" && OnceTurn(attacker, "tr_un_1066_feast"))
                        {
                            if (dealt > 0) RestoreDef(atkSide, attacker, Mathf.Max(1, (dealt * (pa.pct > 0 ? pa.pct : 50)) / 100));
                            if (!defender.IsAlive)
                            {
                                int cap = pa.cap > 0 ? pa.cap : 6;
                                int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - attacker.monTotalBuff));
                                if (add > 0) { attacker.baseAtk += add; attacker.baseDef += add; attacker.currentDef += add; attacker.monTotalBuff += add; }
                                HealLeader(atkSide, pa.hp > 0 ? pa.hp : 6);
                            }
                        }
                        // === MAGES ON-ATTACK-AFTER ===
                        else if (k == "tr_ma_571_constellation_hand_edge" && !defender.IsAlive && OnceTurn(attacker, "tr_ma_571_kill"))
                            DrawExtraCard(atkSide, defSide);
                        else if (k == "tr_ma_1211_gem_prism_stealth" && defender.IsAlive && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1211_bld"))
                            ApplyBlind(defSide, defender, pa.dur > 0 ? pa.dur : 1);
                        else if (k == "tr_ma_772_phylactery_spell_reclaim" && !defender.IsAlive && !attacker.monOnceMatch.Contains("tr_ma_772_rec"))
                        {
                            if (ReclaimGraveSpell(atkSide, 3, true)) attacker.monOnceMatch.Add("tr_ma_772_rec");
                        }
                        else if (k == "tr_ma_1094_dark_oracle_spell_tax" && defender.IsAlive && attacker.trMaPreHandGe4 && OnceTurn(attacker, "tr_ma_1094_ah"))
                            ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2);
                        else if (k == "tr_ma_1419_sand_alchemist_cleave")
                        {
                            int clDmg = Mathf.Max(1, (dmg * (pa.pct > 0 ? pa.pct : 40)) / 100);
                            foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                                if (adj.IsAlive) DamageUnit(defSide, atkSide, adj, clDmg, attacker);
                            if (defender.IsAlive && attacker.trMaPreHandGe4 && OnceTurn(attacker, "tr_ma_1419_bld"))
                                ApplyBleed(defSide, defender, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (k == "tr_ma_731_toxic_quill_strike")
                        {
                            if (defender.IsAlive && OnceTurn(attacker, "tr_ma_731_pois")) ApplyPoison(defSide, defender, pa.v1 > 0 ? pa.v1 : 3);
                            if (!defender.IsAlive && attacker.trMaPreHandGe4) { int ov = Mathf.Max(0, dmg - defPreDef); if (ov > 0) defSide?.TakeLeaderDamage(ov); }
                        }
                        else if (k == "tr_ma_1039_stone_oracle_breaker" && defender.IsAlive && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1039_str"))
                            StripOneBuff(defender);
                        else if (k == "tr_ma_630_tidal_lich_siphon" && OnceTurn(attacker, "tr_ma_630_atk"))
                        {
                            if (!CopyEnemySpell(atkSide, defSide, "deck", 4, false, 0) && defSide != null)
                                defSide.lockedManaNext = Mathf.Min(3, defSide.lockedManaNext + 1);
                            if (!defender.IsAlive && attacker.IsAlive) { attacker.stealthGranted = true; attacker.stealthTurns = Mathf.Max(attacker.stealthTurns, 2); }
                        }
                        else if ((k == "tr_ma_910_frost_grimoire_shatter" || k == "tr_ma_661_tidal_archmage_sovereign") && !defender.IsAlive)
                        {
                            int ov = Mathf.Max(0, dmg - defPreDef);
                            if (ov > 0) defSide?.TakeLeaderDamage(ov);
                        }
                        else if (k == "tr_ma_1048_conclave_earth_breaker" && defender.IsAlive && (defender.IsBarrier || defender.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(defender, "taunt") || attacker.trMaPreRoot) && OnceTurn(attacker, "tr_ma_1048_str"))
                            StripOneBuff(defender);
                        else if (k == "tr_ma_1148_shadow_queen_espionage" && defender.IsAlive && attacker.trPreStealth && OnceTurn(attacker, "tr_ma_1148_deb"))
                        {
                            ApplyVulnerable(defSide, defender, 1);
                            ApplyAntiHeal(defSide, defender, pa.dur > 0 ? pa.dur : 2);
                        }
                    }
                }
            }

            if (attacker.trTempPierce && !defender.IsAlive)
            {
                int ov = Mathf.Max(0, dmg - defPreDef);
                if (ov > 0) defSide?.TakeLeaderDamage(ov);
            }

            if (IsWarrior(attacker))
            {
                atkSide?.trWarAttackersTurn.Add(attacker);
                foreach (var adj in AdjWarriors(atkSide, SlotOf(atkSide, attacker)))
                {
                    if (adj.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                        if (pa != null && pa.kind == "tr_wa_1416_phalanx_sand_hardening" && OnceTurn(adj, "tr_1416_hard"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - adj.monTotalBuff));
                            if (add > 0) { adj.baseDef += add; adj.currentDef += add; adj.monTotalBuff += add; }
                            RestoreDef(atkSide, adj, pa.v1 > 0 ? pa.v1 : 2);
                        }
                }
                if (!defender.IsAlive)
                {
                    foreach (var au in Living(atkSide))
                    {
                        if (!au.IsAlive || au.silencedTurns > 0) continue;
                        var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                        if (aops?.passives == null) continue;
                        foreach (var pa in aops.passives)
                        {
                            if (pa == null) continue;
                            if (pa.kind == "tr_wa_1088_war_drum_mark" && OnceTurn(au, "tr_1088_drum"))
                            {
                                HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                                if (attacker.IsAlive) ApplyTempDef(attacker, pa.v1 > 0 ? pa.v1 : 2);
                            }
                            else if (pa.kind == "tr_wa_1128_spoils_of_phalanx" && OnceTurn(au, "tr_1128_spoil"))
                            {
                                DrawExtraCard(atkSide, defSide);
                                defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                            }
                        }
                    }
                }
            }

            if (IsBeast(attacker) && defWasWounded)
            {
                foreach (var au in Living(atkSide))
                {
                    if (au == attacker || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "tr_be_1438_dune_hunt_coordination" && OnceTurn(au, "tr_1438_coord"))
                        {
                            if (defender.IsAlive) DamageUnit(defSide, atkSide, defender, pa.v1 > 0 ? pa.v1 : 5, au);
                            else defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                        }
                    }
                }
            }
        }

        public static int GetCombatDmgReduce(PlayerState defSide, MonsterInstance defender)
        {
            if (defender == null) return 0;
            int red = DeGetCombatDmgReduce(defender) + CeGetCombatDmgReduce(defender) + GiGetCombatDmgReduce(defender) + HyGetCombatDmgReduce(defSide, defender) + AbGetCombatDmgReduce(defender);
            if (defender.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_be_807_storm_flock_vigil" && LivingBeasts(defSide, defender).Count >= 1)
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_be_1458_dune_shark_carapace" || pa.kind == "tr_be_966_permafrost_burrow_armor")
                            red += pa.dr > 0 ? pa.dr : 3;
                        else if (pa.kind == "tr_wa_993_shield_wall_anchor" && AdjWarriors(defSide, SlotOf(defSide, defender)).Count >= 1)
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_wa_1024_stone_phalanx_brace" || pa.kind == "tr_wa_1416_dune_bulwark_discipline")
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_wa_1164_oathbreaker_citadel" || pa.kind == "tr_wa_549_ember_parry_grandmaster")
                            red += pa.dr > 0 ? pa.dr : 3;
                        else if (pa.kind == "tr_in_1006_chitin_dust_canopy" || pa.kind == "tr_in_656_misty_wing_shell")
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_in_852_voltaic_trilobite_shell" || pa.kind == "tr_in_847_storm_hive_broodmother")
                            red += pa.dr > 0 ? pa.dr : 3;
                        else if (pa.kind == "tr_un_890_glacial_shroud_guard" || pa.kind == "tr_un_1016_tomb_iron_bulwark")
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_un_1140_cursed_plate_bastion")
                            red += pa.dr > 0 ? pa.dr : 3;
                        else if (pa.kind == "tr_ma_691_astral_canopy_ward" || pa.kind == "tr_ma_1020_granite_grimoire_might")
                            red += pa.dr > 0 ? pa.dr : 2;
                        else if (pa.kind == "tr_ma_515_solar_astral_bulwark" || pa.kind == "tr_ma_664_chrono_tide_bastion")
                            red += pa.dr > 0 ? pa.dr : 3;
                    }
                }
            }
            if (IsMage(defender))
            {
                foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                {
                    if (adj.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "tr_ma_1015_runic_flank_aegis"))
                    { red += 2; break; }
                }
            }
            if (IsUndead(defender))
            {
                foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                {
                    if (adj.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "tr_un_878_frost_armor_ward"))
                    { red += 2; break; }
                }
            }
            if (IsWarrior(defender))
            {
                foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                {
                    if (adj.silencedTurns > 0 || !IsCenter(SlotOf(defSide, adj))) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "tr_wa_495_spear_phalanx_guard"))
                    {
                        red += 2;
                        break;
                    }
                }
            }
            if (IsBeast(defender))
            {
                foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                {
                    if (adj.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "tr_be_894_glacier_nest_sanctuary"))
                    {
                        red += 2;
                        break;
                    }
                }
            }
            return red;
        }

        public static int GetCombatDmgCap(MonsterInstance defender)
        {
            if (defender == null || defender.silencedTurns > 0) return 0;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives != null)
                foreach (var pa in ops.passives)
                    if (pa != null && (pa.kind == "tr_be_669_leviathan_pack_citadel" || pa.kind == "tr_wa_1451_dune_valkyrie_aegis" || pa.kind == "tr_in_1059_monolith_hive_split" || pa.kind == "tr_un_750_ossified_root_citadel" || pa.kind == "tr_ma_953_frozen_epoch_citadel" || pa.kind == "tr_ma_1153_eternal_rift_citadel"))
                        return pa.v1 > 0 ? pa.v1 : 14;
            return 0;
        }

        public static int GetAoeDmgReduce(PlayerState defSide, MonsterInstance defender)
        {
            if (defender == null || defSide == null) return 0;
            int red = DeGetAoeDmgReduce(defSide, defender) + GiGetAoeDmgReduce(defSide, defender);
            if (IsBeast(defender))
            {
                foreach (var adj in AdjUnits(defSide, SlotOf(defSide, defender)))
                    if (adj.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(adj, "tr_be_1311_wind_burrow_rampart")) { red += 3; break; }
                foreach (var au in Living(defSide))
                    if (au != defender && au.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(au, "tr_be_732_primeval_brood_mother")) { red += 4; break; }
            }
            else if (IsInsect(defender))
            {
                foreach (var au in Living(defSide))
                    if (au != defender && au.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(au, "tr_in_1006_chitin_dust_canopy")) { red += 3; break; }
                foreach (var au in Living(defSide))
                    if (au != defender && au.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(au, "tr_in_1239_sanctum_brood_shell")) { red += 4; break; }
            }
            return red;
        }

        public static void OnCombatDefended(PlayerState defSide, MonsterInstance defender, PlayerState atkSide, MonsterInstance attacker, int actualDealt)
        {
            if (defender == null || !defender.IsAlive || actualDealt <= 0) return;
            DeOnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
            CeOnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
            GiOnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
            HyOnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
            AbOnCombatDefended(defSide, defender, atkSide, attacker, actualDealt);
            if (defender.silencedTurns > 0) return;
            int otherB = LivingBeasts(defSide, defender).Count;
            var ops = V2CardMechanicsEngine.GetMonsterOps(defender);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa == null || string.IsNullOrEmpty(pa.kind) || !pa.kind.StartsWith("tr_")) continue;
                string k = pa.kind;
                if (k == "tr_be_807_storm_flock_vigil" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_807_vigil"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 3, defender);
                    if (defSide != null && defSide.trLastTurnManualSkills > 0)
                    {
                        var stB = Strongest(LivingBeasts(defSide, defender));
                        if (stB != null) stB.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                    }
                }
                else if (k == "tr_be_485_cinder_wing_roost" && otherB >= 1 && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_485_roost"))
                {
                    if (attacker.burnTurns > 0) DamageUnit(atkSide, defSide, attacker, pa.v2 > 0 ? pa.v2 : 4, defender);
                    else ApplyBurn(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "tr_be_1311_wind_burrow_rampart" && OnceTurn(defender, "tr_1311_ramp"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyRoot(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                    int cap = pa.cap > 0 ? pa.cap : 6;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - defender.monTotalBuff));
                    if (add > 0) { defender.baseDef += add; defender.currentDef += add; defender.monTotalBuff += add; }
                }
                else if (k == "tr_be_966_frost_den_retaliation" && otherB >= 1 && OnceTurn(defender, "tr_966_ret"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyWeaken(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                    var wkB = Weakest(LivingBeasts(defSide, defender));
                    if (wkB != null) ApplyTempDef(wkB, pa.v2 > 0 ? pa.v2 : 4);
                }
                // === WARRIORS ON-COMBAT-DEFENDED ===
                else if (k == "tr_wa_993_shield_wall_anchor" && OnceTurn(defender, "tr_993_def"))
                {
                    var adjW = AdjWarriors(defSide, SlotOf(defSide, defender));
                    if (adjW.Count > 0) ApplyTempDef(Strongest(adjW), pa.v1 > 0 ? pa.v1 : 2);
                }
                else if (k == "tr_wa_478_ironbreaker_retort" && OnceTurn(defender, "tr_478_ret"))
                {
                    int cap = pa.cap > 0 ? pa.cap : 6;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - defender.monTotalBuff));
                    if (add > 0) { defender.baseAtk += add; defender.monTotalBuff += add; }
                    if (attacker != null && attacker.IsAlive) ApplyBurn(atkSide, attacker, 3, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "tr_wa_1350_tailwind_counter_formation" && OnceTurn(defender, "tr_1350_counter"))
                {
                    if (attacker != null && attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker);
                    var wkW = Weakest(LivingWarriors(defSide, defender)) ?? defender;
                    ApplyTempDef(wkW, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (k == "tr_wa_1164_dread_phalanx_tax" && OnceTurn(defender, "tr_1164_tax"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyVulnerable(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                    if (AdjWarriors(defSide, SlotOf(defSide, defender)).Count >= 1) HealLeader(defSide, pa.hp > 0 ? pa.hp : 4);
                }
                else if (k == "tr_wa_549_ember_parry_grandmaster" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_549_parry"))
                {
                    int refl = Mathf.Max(4, (actualDealt * (pa.pct > 0 ? pa.pct : 35)) / 100);
                    DamageUnit(atkSide, defSide, attacker, refl, defender);
                    int cap = pa.cap > 0 ? pa.cap : 8;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - defender.monTotalBuff));
                    if (add > 0) { defender.baseAtk += add; defender.monTotalBuff += add; }
                }
                // === INSECTS ON-COMBAT-DEFENDED ===
                else if (k == "tr_in_540_magma_comb_guard" && OnceTurn(defender, "tr_540_comb"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyBurn(atkSide, attacker, 3, pa.dur > 0 ? pa.dur : 2);
                    if (GraveInsectsCount(defSide) >= 2) RestoreDef(defSide, defender, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (k == "tr_in_852_static_brood_capacitor" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_852_cap"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, defender);
                    if (attacker.IsAlive && (LivingInsectsInclCocoon(defSide).Count >= 2 || GraveInsectsCount(defSide) >= 3))
                        ApplySkillLock(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "tr_in_1355_wind_spore_recursion" && OnceTurn(defender, "tr_1355_rec"))
                {
                    SpawnInsectToken(defSide, atkSide, "Gale Wasp", "Air", 6, 9);
                    if (attacker != null && attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker);
                }
                // === UNDEAD ON-COMBAT-DEFENDED ===
                else if (k == "tr_un_535_cinder_steed_pyre" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_un_535_pyre"))
                {
                    bool wasBurn = attacker.burnTurns > 0;
                    ApplyBurn(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                    if (wasBurn) atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "tr_un_890_glacial_shroud_guard" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_un_890_wk"))
                    ApplyWeaken(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                else if (k == "tr_un_1035_sepulcher_hoof_retort" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_un_1035_ret"))
                {
                    DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, defender);
                    if (attacker.IsAlive) ApplyRoot(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                }
                else if (k == "tr_un_1140_cursed_plate_bastion" && OnceTurn(defender, "tr_un_1140_bast"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyVulnerable(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                    atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "tr_un_1329_spectral_queen_veil" && OnceTurn(defender, "tr_un_1329_veil"))
                {
                    MillOpponent(atkSide, 1);
                    RestoreDef(defSide, defender, pa.v1 > 0 ? pa.v1 : 5);
                }
                // === MAGES ON-COMBAT-DEFENDED ===
                else if (k == "tr_ma_708_alchemist_vial_snare" && attacker != null && attacker.IsAlive && OnceTurn(defender, "tr_ma_708_def"))
                {
                    ApplyRoot(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                    ApplyPoison(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 2);
                }
                else if (k == "tr_ma_1015_stone_druid_ward" && OnceTurn(defender, "tr_ma_1015_def"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyRoot(atkSide, attacker, pa.dur > 0 ? pa.dur : 1);
                    int cap = pa.cap > 0 ? pa.cap : 6;
                    int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - defender.monTotalBuff));
                    if (add > 0) { defender.baseDef += add; defender.currentDef += add; defender.monTotalBuff += add; }
                }
                else if (k == "tr_ma_1116_lich_ward_bulwark" && OnceTurn(defender, "tr_ma_1116_def"))
                {
                    atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    HealLeader(defSide, pa.hp > 0 ? pa.hp : 3);
                    if (attacker != null && attacker.IsAlive) ApplyWeaken(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 2, pa.dur > 0 ? pa.dur : 2);
                }
                else if (k == "tr_ma_515_solar_astral_bulwark" && OnceTurn(defender, "tr_ma_515_def"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyBurn(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 4, pa.dur > 0 ? pa.dur : 2);
                    atkSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                }
                else if (k == "tr_ma_664_portal_ebb_retort" && OnceTurn(defender, "tr_ma_664_def"))
                {
                    if (attacker != null && attacker.IsAlive) ApplyWeaken(atkSide, attacker, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                    if (CurrentTurn - defender.trMa664LastDrawTurn >= 2) { defender.trMa664LastDrawTurn = CurrentTurn; DrawExtraCard(defSide, atkSide); }
                }
                else if (k == "tr_ma_1153_eternal_rift_citadel" && OnceTurn(defender, "tr_ma_1153_def"))
                {
                    if (attacker != null && attacker.IsAlive) { ApplyVulnerable(atkSide, attacker, 1); ApplyAntiHeal(atkSide, attacker, pa.dur > 0 ? pa.dur : 2); }
                    RestoreDef(defSide, defender, pa.v2 > 0 ? pa.v2 : 5);
                }
            }
        }

        public static int GetEvasionBonus(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null || !u.IsAlive) return 0;
            int bon = DeGetEvasionBonus(u) + CeGetEvasionBonus(u) + GiGetEvasionBonus(u) + HyGetEvasionBonus(u) + AbGetEvasionBonus(u);
            if (u.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if ((pa.kind == "tr_wa_1336_gale_flank_skirmisher" || pa.kind == "tr_wa_1434_dune_blade_flanking") && IsFlank(SlotOf(owner, u)))
                            bon += pa.ev > 0 ? pa.ev : 20;
                        else if (pa.kind == "tr_wa_834_spark_parry_stance" || pa.kind == "tr_wa_1350_sky_shield_matriarch")
                            bon += pa.ev > 0 ? pa.ev : 20;
                        else if (pa.kind == "tr_in_656_misty_wing_shell" || pa.kind == "tr_in_1351_cyclone_dragonfly_swarm" || pa.kind == "tr_in_1355_sky_hive_citadel" || pa.kind == "tr_un_1292_gale_phantom_evasion" || pa.kind == "tr_un_1329_spectral_queen_veil" || pa.kind == "tr_un_1274_sky_bone_wyrm_haste" || pa.kind == "tr_ma_1308_gale_lich_shroud")
                            bon += pa.ev > 0 ? pa.ev : 20;
                    }
                }
            }
            if (IsWarrior(u))
            {
                foreach (var adj in AdjUnits(owner, SlotOf(owner, u)))
                {
                    if (adj.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(adj);
                    if (aops?.passives != null && aops.passives.Exists(p => p != null && p.kind == "tr_wa_1290_zephyr_screen_ward"))
                    {
                        bon += 15;
                        break;
                    }
                }
            }
            return bon;
        }

        public static void OnEvade(PlayerState defSide, PlayerState atkSide, MonsterInstance evader, MonsterInstance attacker)
        {
            if (defSide == null || evader == null || !evader.IsAlive || evader.silencedTurns > 0) return;
            DeOnEvade(defSide, atkSide, evader, attacker);
            CeOnEvade(defSide, atkSide, evader, attacker);
            GiOnEvade(defSide, atkSide, evader, attacker);
            HyOnEvade(defSide, atkSide, evader, attacker);
            AbOnEvade(defSide, atkSide, evader, attacker);
            var ops = V2CardMechanicsEngine.GetMonsterOps(evader);
            if (ops?.passives == null) return;
            foreach (var pa in ops.passives)
            {
                if (pa == null) continue;
                if (pa.kind == "tr_wa_834_spark_parry_stance" && OnceTurn(evader, "tr_834_ev"))
                {
                    if (attacker != null && attacker.IsAlive) DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 5, evader);
                    var stW = Strongest(LivingWarriors(defSide, evader)) ?? evader;
                    stW.tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                }
                else if (pa.kind == "tr_wa_1350_tailwind_counter_formation" && OnceTurn(evader, "tr_1350_counter"))
                {
                    if (attacker != null && attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker);
                    var wkW = Weakest(LivingWarriors(defSide, evader)) ?? evader;
                    ApplyTempDef(wkW, pa.v1 > 0 ? pa.v1 : 3);
                }
                else if (pa.kind == "tr_in_1355_wind_spore_recursion" && OnceTurn(evader, "tr_1355_rec"))
                {
                    SpawnInsectToken(defSide, atkSide, "Gale Wasp", "Air", 6, 9);
                    if (attacker != null && attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker);
                }
                else if (pa.kind == "tr_un_1292_gale_phantom_evasion" && OnceTurn(evader, "tr_un_1292_ev"))
                {
                    if (attacker != null && attacker.IsAlive)
                    {
                        DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 4, evader);
                        if (attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker);
                    }
                }
                else if (pa.kind == "tr_un_1329_spectral_queen_veil" && OnceTurn(evader, "tr_un_1329_veil"))
                {
                    MillOpponent(atkSide, 1);
                    RestoreDef(defSide, evader, pa.v1 > 0 ? pa.v1 : 5);
                }
                else if (pa.kind == "tr_ma_1308_gale_lich_shroud" && OnceTurn(evader, "tr_ma_1308_ev"))
                {
                    if (attacker != null && attacker.IsAlive) { DamageUnit(atkSide, defSide, attacker, pa.v1 > 0 ? pa.v1 : 5, evader); if (attacker.IsAlive) PushAdjLeftFirst(atkSide, defSide, attacker); }
                }
            }
        }

        public static void OnHitLeader(PlayerState atkSide, PlayerState defSide, MonsterInstance attacker)
        {
            if (atkSide == null || attacker == null || !attacker.IsAlive) return;
            HyOnHitLeader(atkSide, defSide, attacker);
            AbOnHitLeader(atkSide, defSide, attacker);
            if (IsWarrior(attacker))
            {
                atkSide.trWarAttackersTurn.Add(attacker);
                foreach (var au in Living(atkSide))
                {
                    if (au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                        if (pa != null && pa.kind == "tr_wa_939_winter_charge_chill" && OnceTurn(au, "tr_939_hl"))
                        {
                            var st = Strongest(Living(defSide).FindAll(e => !IsUnitStatusImmune(defSide, e)));
                            if (st != null) ApplyWeaken(defSide, st, pa.v1 > 0 ? pa.v1 : 3, 2);
                            HealLeader(atkSide, pa.hp > 0 ? pa.hp : 4);
                        }
                }
            }
            if (attacker.silencedTurns <= 0)
            {
                var ops = V2CardMechanicsEngine.GetMonsterOps(attacker);
                if (ops?.passives != null)
                {
                    foreach (var pa in ops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_wa_1336_wind_formation_shift" && OnceTurn(attacker, "tr_1336_hl"))
                        {
                            var wk = Weakest(Living(defSide));
                            if (wk != null) DamageUnit(defSide, atkSide, wk, pa.v2 > 0 ? pa.v2 : 2, attacker);
                        }
                        else if (pa.kind == "tr_wa_1231_banner_breaker" && OnceTurn(attacker, "tr_1231_hl"))
                        {
                            defSide?.TakeLeaderDamage(pa.v1 > 0 ? pa.v1 : 4);
                            DrawExtraCard(atkSide, defSide);
                            atkSide.currentMana = Mathf.Min(10, atkSide.currentMana + 1);
                        }
                        else if (pa.kind == "tr_wa_1356_wind_breakthrough" && OnceTurn(attacker, "tr_1356_hl"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.atk > 0 ? pa.atk : 2;
                            foreach (var w in LivingWarriors(atkSide, attacker))
                            {
                                int add = Mathf.Min(inc, Mathf.Max(0, cap - w.tr1356Buffed));
                                if (add > 0) { w.baseAtk += add; w.tr1356Buffed += add; }
                            }
                        }
                        else if (pa.kind == "tr_un_1292_wind_soul_plunder" && GraveMonstersCount(defSide) >= 3 && OnceTurn(attacker, "tr_un_1292_plun"))
                        {
                            defSide?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                            HealLeader(atkSide, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                }
            }
        }

        // =====================================================================
        // 5. ON UNIT DEATH
        // =====================================================================
        public static void OnUnitDeath(PlayerState owner, PlayerState opp, MonsterInstance u, MonsterInstance killerUnit = null)
        {
            if (u == null || opp == null) return;
            DeOnUnitDeath(owner, opp, u, killerUnit);
            CeOnUnitDeath(owner, opp, u, killerUnit);
            GiOnUnitDeath(owner, opp, u, killerUnit);
            AbOnUnitDeath(owner, opp, u, killerUnit);
            if (owner != null) owner.trUnBoardDeathTurn = CurrentTurn;
            opp.trUnBoardDeathTurn = CurrentTurn;
            bool wasBurning = u.burnTurns > 0 || u.burnDmg > 0 || u.monWasBurningDeath;
            foreach (var au in Living(opp))
            {
                if (!au.IsAlive || au.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (aops?.passives == null) continue;
                foreach (var pa in aops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_be_487_blood_heat_frenzy" && wasBurning && OnceTurn(au, "tr_487_frenzy"))
                    {
                        var w = LivingBeasts(opp).FindAll(IsWounded);
                        if (w.Count > 0) RestoreDef(opp, Weakest(w), pa.v1 > 0 ? pa.v1 : 4);
                        owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                    }
                    else if (pa.kind == "tr_be_1138_carrion_pack_devourer" && LivingBeasts(opp, au).Count >= 1 && OnceTurn(au, "tr_1138_dev"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 9;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 3, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.baseDef += add; au.currentDef += add; au.monTotalBuff += add; }
                        HealLeader(opp, pa.hp > 0 ? pa.hp : 4);
                    }
                }
            }
            if (killerUnit != null && killerUnit.IsAlive && killerUnit.silencedTurns <= 0)
            {
                var kops = V2CardMechanicsEngine.GetMonsterOps(killerUnit);
                if (kops?.passives != null)
                {
                    foreach (var pa in kops.passives)
                    {
                        if (pa == null) continue;
                        if (pa.kind == "tr_wa_733_elven_kill_quiver" && OnceTurn(killerUnit, "tr_733_quiv"))
                        {
                            DrawExtraCard(opp, owner);
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - killerUnit.monTotalBuff));
                            if (add > 0) { killerUnit.baseAtk += add; killerUnit.monTotalBuff += add; }
                        }
                        else if (pa.kind == "tr_wa_867_chain_kill_commander" && OnceTurn(killerUnit, "tr_867_ck"))
                        {
                            killerUnit.stealthGranted = true; killerUnit.stealthTurns = Mathf.Max(killerUnit.stealthTurns, 2);
                            opp.currentMana = Mathf.Min(10, opp.currentMana + 1);
                            owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 6);
                        }
                    }
                }
            }
            Sync993Taunt(owner);

            // === INSECTS LAST BREATH (SELF SPLIT / PING, NON-TOKEN ONLY) ===
            if (u.silencedTurns <= 0 && !u.isSummonedSpawn)
            {
                int deadSl = (u.currentSlot != null && owner != null && owner.slots != null) ? System.Array.IndexOf(owner.slots, u.currentSlot) : SlotOf(owner, u);
                var uops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (uops?.passives != null)
                {
                    foreach (var pa in uops.passives)
                    {
                        if (pa == null) continue;
                        string k = pa.kind;
                        if (k == "tr_in_520_cinder_web_split")
                            SpawnInsectToken(owner, opp, "Ember Spiderling", "Fire", 5, 8, deadSl, true);
                        else if (k == "tr_in_783_hive_venom_finisher")
                        {
                            var st = Strongest(Living(opp));
                            if (st != null) DamageUnit(opp, owner, st, pa.v2 > 0 ? pa.v2 : 3, u);
                        }
                        else if (k == "tr_in_892_frost_wasp_colony")
                            SpawnInsectToken(owner, opp, "Frost Wasp", "Ice", 5, 8, deadSl, true);
                        else if (k == "tr_in_1000_trapdoor_web_split")
                        {
                            SpawnInsectToken(owner, opp, "Earth Weaverling", "Earth", 5, 10, deadSl, true);
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyRoot(opp, st, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_in_540_queens_last_swarm")
                            SpawnInsectToken(owner, opp, "Ember Hornet", "Fire", 6, 10, deadSl, true);
                        else if (k == "tr_in_1162_necro_ant_split")
                        {
                            SpawnInsectToken(owner, opp, "Dread Ant", "Dark", 6, 10, deadSl, true);
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyVulnerable(opp, st, pa.dur > 0 ? pa.dur : 1);
                        }
                        else if (k == "tr_in_1059_monolith_hive_split")
                        {
                            SpawnInsectToken(owner, opp, "Granite Beetle", "Earth", 7, 14, deadSl, true);
                            SpawnInsectToken(owner, opp, "Granite Beetle", "Earth", 7, 14);
                        }
                    }
                }
            }

            // === INSECTS ALLY DEATH OBSERVERS (owner active/non-cocooned Insects, 1/T) ===
            if (u.data != null && string.Equals(u.data.tribe, "Insects", StringComparison.OrdinalIgnoreCase))
            {
                foreach (var au in Living(owner))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa == null) continue;
                        string pk = pa.kind;
                        if (pk == "tr_in_975_carapace_hive_recycler" && OnceTurn(au, "tr_975_rec"))
                        {
                            var actI = ActiveInsects(owner);
                            if (actI.Count > 0) ApplyTempDef(Weakest(actI), pa.v1 > 0 ? pa.v1 : 3);
                            HealLeader(owner, pa.hp > 0 ? pa.hp : 3);
                            if (GraveInsectsCount(owner) >= 3 && actI.Count > 0) Strongest(actI).tempTurnAtk += pa.atk > 0 ? pa.atk : 2;
                        }
                        else if (pk == "tr_in_1105_crypt_mantis_molt" && OnceTurn(au, "tr_1105_molt"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                            if (add > 0) { au.baseDef += add; au.currentDef += add; au.monTotalBuff += add; }
                        }
                        else if (pk == "tr_in_656_tidal_molting_draw" && OnceTurn(au, "tr_656_draw"))
                        {
                            RestoreDef(owner, au, pa.v1 > 0 ? pa.v1 : 3);
                            if (owner.hand != null && owner.hand.Count < 5 && CurrentTurn - au.tr656LastDrawTurn >= 2)
                            {
                                au.tr656LastDrawTurn = CurrentTurn;
                                DrawExtraCard(owner, opp);
                            }
                        }
                        else if (pk == "tr_in_847_storm_hive_broodmother" && OnceTurn(au, "tr_847_brood"))
                        {
                            var st = Strongest(Living(opp));
                            if (st != null) DamageUnit(opp, owner, st, pa.v1 > 0 ? pa.v1 : 4, au);
                            RestoreDef(owner, au, pa.v1 > 0 ? pa.v1 : 4);
                        }
                        else if (pk == "tr_in_1239_immortal_swarm_rebirth" && OnceTurn(au, "tr_1239_reb"))
                        {
                            RestoreDef(owner, au, pa.v1 > 0 ? pa.v1 : 5);
                            var stI = Strongest(ActiveInsects(owner));
                            if (stI != null)
                            {
                                int cap = pa.cap > 0 ? pa.cap : 6;
                                int add = Mathf.Min(pa.v2 > 0 ? pa.v2 : 2, Mathf.Max(0, cap - stI.tr1239Buffed));
                                if (add > 0) { stI.baseAtk += add; stI.baseDef += add; stI.currentDef += add; stI.tr1239Buffed += add; }
                            }
                        }
                        else if (pk == "tr_in_764_endless_cycle_hive" && OnceTurn(au, "tr_764_cyc"))
                        {
                            HealLeader(owner, pa.hp > 0 ? pa.hp : 5);
                            opp?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                            var st = Strongest(Living(opp));
                            if (st != null) ApplyPoison(opp, st, pa.v1 > 0 ? pa.v1 : 3);
                        }
                    }
                }
            }

            // === #1406 P2: Dune-Swarm Scavenger (Enemy with Bleed or Poison dies, 1/T) ===
            if (u.bleedTurns > 0 || u.poisonDmg > 0)
            {
                foreach (var au in Living(opp))
                {
                    if (!au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "tr_in_1406_dune_swarm_scavenger" && OnceTurn(au, "tr_1406_scav"))
                        {
                            RestoreDef(opp, au, pa.v1 > 0 ? pa.v1 : 4);
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.atk > 0 ? pa.atk : 2, Mathf.Max(0, cap - au.monTotalBuff));
                            if (add > 0) { au.baseAtk += add; au.monTotalBuff += add; }
                        }
                    }
                }
            }

            // === UNDEAD TRUE SELF-REBIRTH (#1199, #1035) ===
            bool didRebirth = false;
            if (!u.isSummonedSpawn && u.data != null && (u.data.id == 1199 || u.data.id == 1035) && owner != null)
            {
                if (!owner.trUnRebirthUsedIds.Contains(u.data.id))
                {
                    owner.trUnRebirthUsedIds.Add(u.data.id);
                    int deadSl = (u.currentSlot != null && owner.slots != null) ? System.Array.IndexOf(owner.slots, u.currentSlot) : SlotOf(owner, u);
                    if (u.silencedTurns <= 0 && deadSl >= 0 && IsEmptyLane(owner, deadSl))
                    {
                        if (u.data.id == 1199 && V2CardMechanicsEngine.UnitHasPassiveKind(u, "tr_un_1199_penitent_phantom_rebirth"))
                        {
                            int revDef = Mathf.Max(1, (u.data.def * 50) / 100);
                            var rev = new MonsterInstance(u.data, CurrentTurn) { baseAtk = u.data.atk, baseDef = revDef, currentDef = revDef };
                            owner.slots[deadSl].PlaceMonster(rev);
                            owner.graveyard?.Remove(u.data);
                            var aff = LivingUndead(owner).FindAll(HasAnyDebuff);
                            if (aff.Count > 0) CleanseOne(owner, opp, Strongest(aff));
                            HealLeader(owner, 4);
                            didRebirth = true;
                        }
                        else if (u.data.id == 1035 && GraveUndeadCount(owner, 1035) >= 2)
                        {
                            int revDef = Mathf.Max(1, (u.data.def * 50) / 100);
                            var rev = new MonsterInstance(u.data, CurrentTurn) { baseAtk = u.data.atk, baseDef = revDef, currentDef = revDef, tauntGranted = true };
                            owner.slots[deadSl].PlaceMonster(rev);
                            owner.graveyard?.Remove(u.data);
                            LockLeftmostEmptySlot(opp, 1);
                            didRebirth = true;
                        }
                    }
                }
            }

            // === UNDEAD LAST BREATH (skipped if Rebirth occurred) ===
            if (!didRebirth && u.silencedTurns <= 0 && !u.isSummonedSpawn)
            {
                var uops = V2CardMechanicsEngine.GetMonsterOps(u);
                if (uops?.passives != null)
                {
                    foreach (var pa in uops.passives)
                    {
                        if (pa == null) continue;
                        string k = pa.kind;
                        if (k == "tr_un_601_drowned_tomb_mill")
                        {
                            if (GraveMonstersCount(opp) >= 2) opp.lockedManaNext = Mathf.Min(3, opp.lockedManaNext + 1);
                            else MillOpponent(opp, 1);
                        }
                        else if (k == "tr_un_901_frozen_last_breath")
                        {
                            var st = Strongest(Living(opp));
                            if (st != null)
                            {
                                ApplyWeaken(opp, st, pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                                DamageUnit(opp, owner, st, pa.v2 > 0 ? pa.v2 : 3, u);
                            }
                        }
                        else if (k == "tr_un_890_glacial_shroud_guard")
                        {
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyFreeze(opp, st, 1);
                        }
                        else if (k == "tr_un_1119_twin_curse_breath")
                        {
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) { ApplyVulnerable(opp, st, 1); ApplyAntiHeal(opp, st, pa.dur > 0 ? pa.dur : 2); }
                        }
                        else if (k == "tr_un_611_drowned_steed_vengeance")
                            MillOpponent(opp, 2);
                        else if (k == "tr_un_737_grave_root_armor")
                        {
                            var cands = SortStrongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyRoot(opp, cands[i], 1);
                            var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyContagion(opp, st, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (k == "tr_un_940_shattered_bone_chill")
                        {
                            foreach (var eu in Living(opp)) DamageUnit(opp, owner, eu, pa.v1 > 0 ? pa.v1 : 4, u);
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyWeaken(opp, st, pa.v2 > 0 ? pa.v2 : 2, pa.dur > 0 ? pa.dur : 2);
                        }
                        else if (k == "tr_un_1016_inherited_grave_plate")
                        {
                            var tgt = Strongest(LivingUndead(owner, u));
                            if (tgt != null)
                            {
                                int cap = pa.cap > 0 ? pa.cap : 8;
                                int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 4, Mathf.Max(0, cap - tgt.trUn1016Buffed));
                                if (add > 0) { tgt.baseDef += add; tgt.currentDef += add; tgt.trUn1016Buffed += add; }
                                tgt.tauntGranted = true; tgt.monTempTaunt = true;
                            }
                        }
                        else if (k == "tr_un_878_glacial_plate_breath")
                        {
                            var cands = SortStrongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(opp, cands[i], pa.v1 > 0 ? pa.v1 : 3, pa.dur > 0 ? pa.dur : 2);
                            foreach (var ally in LivingUndead(owner, u)) ApplyTempDef(ally, pa.v2 > 0 ? pa.v2 : 4);
                        }
                        else if (k == "tr_un_750_overgrown_ossuary_breath")
                        {
                            var cands = SortStrongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyRoot(opp, cands[i], pa.dur > 0 ? pa.dur : 1);
                            var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier));
                            if (st != null) ApplyPoison(opp, st, pa.v1 > 0 ? pa.v1 : 4);
                            RecoverGraveUndead(owner, 750, 3, pa.disc > 0 ? pa.disc : 1);
                        }
                    }
                }
            }

            // === UNDEAD ANY-BOARD-DEATH OBSERVER (#1119 P1 on both sides, excl. self) ===
            foreach (var sideP in new[] { owner, opp })
            {
                if (sideP == null) continue;
                foreach (var au in Living(sideP))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa != null && pa.kind == "tr_un_1119_dark_reaper_vigil" && OnceTurn(au, "tr_un_1119_vig"))
                        {
                            int cap = pa.cap > 0 ? pa.cap : 6;
                            int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                            if (add > 0) { au.baseDef += add; au.currentDef += add; au.monTotalBuff += add; }
                            HealLeader(sideP, pa.hp > 0 ? pa.hp : 2);
                        }
                    }
                }
            }

            // === UNDEAD ALLY DEATH OBSERVERS ===
            if (u.data != null && string.Equals(u.data.tribe, "Undead", StringComparison.OrdinalIgnoreCase) && owner != null)
            {
                foreach (var au in Living(owner))
                {
                    if (au == u || !au.IsAlive || au.silencedTurns > 0) continue;
                    var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                    if (aops?.passives == null) continue;
                    foreach (var pa in aops.passives)
                    {
                        if (pa == null) continue;
                        string pk = pa.kind;
                        if (pk == "tr_un_846_soul_spark_recall" && !au.monOnceMatch.Contains("tr_un_846_rec"))
                        {
                            if (RecoverGraveUndead(owner, 846, 2, pa.disc > 0 ? pa.disc : 1))
                            { au.monOnceMatch.Add("tr_un_846_rec"); RecordOnceMatch(owner, au, "tr_un_846_rec"); }
                        }
                        else if (pk == "tr_un_611_drowned_steed_vengeance" && OnceTurn(au, "tr_un_611_veng"))
                        {
                            RestoreDef(owner, au, pa.v1 > 0 ? pa.v1 : 5);
                            if (CurrentTurn - au.trUn611LastDrawTurn >= 2)
                            { au.trUn611LastDrawTurn = CurrentTurn; DrawExtraCard(owner, opp); }
                        }
                        else if (pk == "tr_un_815_voltaic_armor_legacy" && OnceTurn(au, "tr_un_815_leg"))
                        {
                            var stU = Strongest(LivingUndead(owner));
                            if (stU != null) stU.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                            var st = Strongest(Living(opp));
                            if (st != null) DamageUnit(opp, owner, st, pa.v1 > 0 ? pa.v1 : 4, au);
                        }
                        else if (pk == "tr_un_940_bone_frost_retribution" && OnceTurn(au, "tr_un_940_ret"))
                        {
                            var st = Strongest(Living(opp).FindAll(e => !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyWeaken(opp, st, pa.v1 > 0 ? pa.v1 : 3, 2);
                            LockLeftmostEmptySlot(opp, 1);
                        }
                        else if (pk == "tr_un_556_ashen_queen_dirge" && OnceTurn(au, "tr_un_556_dth"))
                        {
                            var st = Strongest(Living(opp));
                            if (st != null) DamageUnit(opp, owner, st, pa.v2 > 0 ? pa.v2 : 4, au);
                            HealLeader(owner, pa.hp > 0 ? pa.hp : 3);
                        }
                        else if (pk == "tr_un_1140_headless_death_toll" && OnceTurn(au, "tr_un_1140_toll"))
                        {
                            RestoreDef(owner, au, pa.v1 > 0 ? pa.v1 : 4);
                            var st = Strongest(Living(opp).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opp, e)));
                            if (st != null) ApplyContagion(opp, st, pa.dur > 0 ? pa.dur : 3);
                        }
                        else if (pk == "tr_un_537_cinder_death_harvest" && OnceTurn(au, "tr_un_537_dth"))
                        {
                            var st = Strongest(Living(opp));
                            if (st != null) DamageUnit(opp, owner, st, pa.v1 > 0 ? pa.v1 : 5, au);
                            opp?.TakeLeaderDamage(pa.face > 0 ? pa.face : 3);
                            HealLeader(owner, pa.hp > 0 ? pa.hp : 3);
                        }
                    }
                }
            }

            // === UNDEAD ENEMY BOARD DEATH OBSERVERS (#743 P2, #1464 P2) ===
            foreach (var au in Living(opp))
            {
                if (!au.IsAlive || au.silencedTurns > 0) continue;
                var aops = V2CardMechanicsEngine.GetMonsterOps(au);
                if (aops?.passives == null) continue;
                foreach (var pa in aops.passives)
                {
                    if (pa == null) continue;
                    if (pa.kind == "tr_un_743_venom_grave_feast" && (u.poisonDmg > 0 || u.antiHealTurns > 0) && OnceTurn(au, "tr_un_743_fst"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6;
                        int add = Mathf.Min(pa.v1 > 0 ? pa.v1 : 2, Mathf.Max(0, cap - au.monTotalBuff));
                        if (add > 0) { au.baseAtk += add; au.baseDef += add; au.currentDef += add; au.monTotalBuff += add; }
                        HealLeader(opp, pa.hp > 0 ? pa.hp : 4);
                    }
                    else if (pa.kind == "tr_un_1464_soul_eclipse_harvest" && OnceTurn(au, "tr_un_1464_harv"))
                    {
                        int cap = pa.cap > 0 ? pa.cap : 6, inc = pa.v1 > 0 ? pa.v1 : 2;
                        foreach (var ally in LivingUndead(opp))
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - ally.trUn1464Buffed));
                            if (add > 0) { ally.baseAtk += add; ally.baseDef += add; ally.currentDef += add; ally.trUn1464Buffed += add; }
                        }
                        owner?.TakeLeaderDamage(pa.face > 0 ? pa.face : 4);
                    }
                    else if (pa.kind == "tr_ma_1223_radiant_lich_seal" && OnceTurn(au, "tr_ma_1223_dth"))
                    {
                        HealLeader(opp, pa.hp > 0 ? pa.hp : 4);
                        au.tempTurnAtk += pa.atk > 0 ? pa.atk : 3;
                    }
                }
            }
        }

        // =====================================================================
        // 6. ACTIVE SKILLS (tr_*)
        // =====================================================================
        public static CombatSystem.AbilityTargetMode GetActiveTargetMode(string kind)
        {
            switch (kind)
            {
                case "tr_de_635_reckless_surge_bite":
                case "tr_de_814_static_dread_jolt":
                case "tr_de_1335_tempest_blood_rush":
                case "tr_de_1196_blinding_torment_ray":
                case "tr_de_1320_gale_talon_snatch":
                case "tr_ce_792_gate_verdict_surge":
                case "tr_be_1032_crag_fang_swoop":
                case "tr_be_492_ember_fang_lock":
                case "tr_be_685_thorn_wing_dive":
                case "tr_be_779_volt_coil_disarm":
                case "tr_be_1228_radiant_swoop":
                case "tr_be_1049_stone_shark_bite":
                case "tr_be_1122_venom_blood_pack_rite":
                case "tr_be_1458_quicksand_jaw_crunch":
                case "tr_be_647_tidal_burrow_undertow":
                case "tr_be_1138_shadow_burrow_rend":
                case "tr_wa_871_frost_blade_setup":
                case "tr_wa_875_glacial_shield_break":
                case "tr_wa_1075_dread_axe_harvest":
                case "tr_wa_1434_mirage_step_disarm":
                case "tr_wa_690_thorn_axe_snare":
                case "tr_wa_1373_scimitar_hamstring":
                case "tr_wa_633_riptide_formation_break":
                case "tr_wa_979_earth_lancer_breach":
                case "tr_wa_1209_spear_tactical_dawn":
                case "tr_wa_735_bramble_charge_disarm":
                case "tr_wa_1164_executioners_decree":
                case "tr_wa_1147_war_queens_decisive_strike":
                case "tr_wa_867_volt_flank_relocation":
                case "tr_wa_867_tempest_warlord_exec":
                case "tr_in_686_venom_burrow_sting":
                case "tr_in_1077_widows_grave_bite":
                case "tr_in_542_termite_ash_bite":
                case "tr_in_605_tide_wasp_disperse":
                case "tr_in_853_spark_scythe_arc":
                case "tr_in_749_toxic_hive_needle":
                case "tr_in_1162_blight_mandible_lock":
                case "tr_in_1312_gale_wing_dive":
                case "tr_in_1449_sandshear_colony_surge":
                case "tr_in_963_glacial_ant_lockdown":
                case "tr_un_846_reaper_surge_bolt":
                case "tr_un_1119_soul_tether_drain":
                case "tr_un_1390_cursed_sand_scourge":
                case "tr_un_737_blight_armor_snare":
                case "tr_un_940_ossuary_freeze_lock":
                case "tr_un_972_gravestone_reaper_cleave":
                case "tr_un_1016_monolith_sepulcher_slam":
                case "tr_un_1140_sepulcher_chain_drain":
                case "tr_un_1268_dawn_reaper_slash":
                case "tr_un_829_crimson_volt_lock":
                case "tr_un_1121_sepulcher_roar_exec":
                case "tr_un_1346_phantom_lance_sweep":
                case "tr_un_1274_bone_cyclone_mill":
                case "tr_un_1274_empty_crypt_verdict":
                case "tr_un_1464_sanguine_sand_rend":
                case "tr_ma_794_shaman_spell_spark":
                case "tr_ma_1303_oracle_wind_gale":
                case "tr_ma_772_voltaic_lich_lance":
                case "tr_ma_897_frost_vial_ambush":
                case "tr_ma_897_rune_shatter_burst":
                case "tr_ma_731_grimoire_thorn_burst":
                case "tr_ma_1246_grimoire_solar_judgment":
                case "tr_ma_930_glacial_mana_snare":
                case "tr_ma_1020_runic_quake_seal":
                case "tr_ma_1247_chrono_light_lance":
                case "tr_ma_818_rift_lightning_lance":
                case "tr_ma_1308_spectral_gale_push":
                case "tr_ma_1148_conclave_shadow_exec":
                case "tr_ma_661_arcane_tsunami_draw":
                    return CombatSystem.AbilityTargetMode.SingleEnemy;
                default:
                    return CombatSystem.AbilityTargetMode.None;
            }
        }

        public static bool CanUseActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op)
        {
            if (u == null || op == null || string.IsNullOrEmpty(op.kind)) return false;
            switch (op.kind)
            {
                case "tr_in_909_rime_silk_cocoon":
                case "tr_in_1105_obsidian_husk_cocoon":
                case "tr_in_656_dew_silk_cocoon":
                case "tr_in_852_thunder_carapace_cocoon":
                case "tr_in_1312_sky_beetle_cocoon":
                case "tr_in_1351_gale_wing_cocoon":
                case "tr_in_1239_golden_queen_cocoon":
                case "tr_in_1465_fossil_husk_cocoon":
                    return !u.monOnceMatch.Contains(op.kind);
                case "tr_un_583_abyssal_necromancy":
                    return !u.monOnceMatch.Contains(op.kind) && CanResurrectUndead(player, -1, 2);
                case "tr_un_815_spark_resurrection_rite":
                    return !u.monOnceMatch.Contains(op.kind) && CanResurrectUndead(player, 815, 2);
                case "tr_un_1268_radiant_soul_recall":
                    return !u.monOnceMatch.Contains(op.kind) && CanResurrectUndead(player, 1268, 3);
                case "tr_un_537_ashen_grand_resurrection":
                    return !u.monOnceMatch.Contains(op.kind) && CanResurrectUndead(player, 537, 4);
                case "tr_ma_1235_sanctum_spell_reclaim":
                    return !u.monOnceMatch.Contains(op.kind) && CanReclaimGraveSpell(player, 3);
                case "tr_ma_1063_lithic_spell_reclaim":
                    return !u.monOnceMatch.Contains(op.kind) && CanReclaimGraveSpell(player, 4);
                case "tr_ma_1330_celestial_spell_reclaim":
                    return !u.monOnceMatch.Contains(op.kind) && CanReclaimGraveSpell(player, 5);
                default:
                    return true;
            }
        }

        public static bool ExecuteActive(PlayerState player, PlayerState opponent, MonsterInstance u, V2CardMechanicsEngine.V2OpItem op, int explicitTargetSlot)
        {
            if (u == null || !u.IsAlive || op == null || string.IsNullOrEmpty(op.kind)) return false;
            if (DeExecuteActive(player, opponent, u, op, explicitTargetSlot)) return true;
            if (CeExecuteActive(player, opponent, u, op, explicitTargetSlot)) return true;
            if (GiExecuteActive(player, opponent, u, op, explicitTargetSlot)) return true;
            if (HyExecuteActive(player, opponent, u, op, explicitTargetSlot)) return true;
            if (AbExecuteActive(player, opponent, u, op, explicitTargetSlot)) return true;
            string k = op.kind;

            if (k == "tr_be_574_tidal_pack_guard")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 3);
                var adjB = AdjBeasts(player, SlotOf(player, u));
                if (adjB.Count > 0) ApplyTempDef(Strongest(adjB), op.v1 > 0 ? op.v1 : 3);
                return true;
            }
            if (k == "tr_be_1032_crag_fang_swoop")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int tSl = SlotOf(opponent, t);
                    var myOpp = (tSl >= 0 && player.slots != null && tSl < player.slots.Length) ? player.slots[tSl]?.currentMonster : null;
                    bool cond = t.IsBarrier || (myOpp != null && myOpp != u && IsBeast(myOpp));
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 6) : (op.v1 > 0 ? op.v1 : 4), u);
                }
                return true;
            }
            if (k == "tr_be_1294_gale_prowl_shift")
            {
                if (u.rootedTurns <= 0)
                {
                    var stE = Strongest(Living(opponent));
                    int dst = stE != null ? SlotOf(opponent, stE) : -1;
                    int cur = SlotOf(player, u);
                    if (dst >= 0 && cur >= 0 && IsEmptyLane(player, dst))
                    {
                        player.slots[cur].ClearSlot();
                        player.slots[dst].PlaceMonster(u);
                        MonsterMechanicsEngine.OnRelocate(player, opponent, u);
                    }
                }
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 3);
                u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 20);
                if (AdjBeasts(player, SlotOf(player, u)).Count > 0) ApplyTempDef(u, op.v2 > 0 ? op.v2 : 2);
                return true;
            }
            if (k == "tr_be_1332_echo_screech_scatter")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 3, u);
                    if (tgt.IsAlive && !PushAdjLeftFirst(opponent, player, tgt))
                        ApplyBlind(opponent, tgt, op.dur > 0 ? op.dur : 1);
                }
                if (LivingBeasts(player).Count >= 2)
                {
                    var wkB = Weakest(LivingBeasts(player, u));
                    if (wkB != null) ApplyTempDef(wkB, op.v2 > 0 ? op.v2 : 2);
                }
                return true;
            }
            if (k == "tr_be_492_scorch_spit_snare")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 3, u);
                    if (tgt.IsAlive)
                    {
                        ApplyBurn(opponent, tgt, op.v2 > 0 ? op.v2 : 2, op.dur > 0 ? op.dur : 2);
                        if (LivingBeasts(player).Count >= 2) StripOneBuff(tgt);
                    }
                }
                return true;
            }
            if (k == "tr_be_492_ember_fang_lock")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool wasB = t.burnTurns > 0;
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                    if (wasB && LivingBeasts(player, u).Count >= 1) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 3);
                }
                return true;
            }
            if (k == "tr_be_685_thorn_wing_dive")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                if (AdjBeasts(player, SlotOf(player, u)).Count > 0) RestoreDef(player, u, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_be_779_volt_coil_disarm")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                var stB = Strongest(LivingBeasts(player, u));
                if (stB != null) stB.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "tr_be_896_frost_howl_rally")
            {
                var stB = Strongest(LivingBeasts(player, u));
                if (stB != null) { stB.tempTurnAtk += op.atk > 0 ? op.atk : 3; ApplyTempDef(stB, op.v1 > 0 ? op.v1 : 3); }
                var stE = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (stE != null) ApplyWeaken(opponent, stE, op.v2 > 0 ? op.v2 : 2, op.dur > 0 ? op.dur : 2);
                return true;
            }
            if (k == "tr_be_992_quake_pounce")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 6, u);
                ApplyTempDef(u, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_be_1228_radiant_swoop")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                if (LivingBeasts(player).Count >= 2)
                {
                    var stB = Strongest(LivingBeasts(player, u));
                    if (stB != null) stB.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                }
                return true;
            }
            if (k == "tr_be_487_scalding_tide_surge")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 5, u);
                    if (eu.IsAlive) ApplyBurn(opponent, eu, 3, op.dur > 0 ? op.dur : 2);
                }
                var stB = Strongest(LivingBeasts(player, u));
                if (stB != null) ApplyTempDef(stB, op.v2 > 0 ? op.v2 : 3);
                return true;
            }
            if (k == "tr_be_850_arc_burrow_eruption")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    int tSl = SlotOf(opponent, tgt);
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 6, u);
                    if (tgt.IsAlive) ApplyRoot(opponent, tgt, op.dur > 0 ? op.dur : 1);
                    if (LivingBeasts(player).Count >= 3)
                        foreach (var adj in AdjUnits(opponent, tSl))
                            if (adj.IsAlive) DamageUnit(opponent, player, adj, op.v2 > 0 ? op.v2 : 4, u);
                }
                return true;
            }
            if (k == "tr_be_894_frost_gale_shelter")
            {
                var w = LivingBeasts(player).FindAll(IsWounded);
                var tgtB = w.Count > 0 ? Strongest(w) : u;
                RestoreDef(player, tgtB, op.v1 > 0 ? op.v1 : 5);
                tgtB.statusImmuneTurns = Mathf.Max(tgtB.statusImmuneTurns, 1);
                if (LivingBeasts(player).Count >= 2)
                {
                    var stE = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                    if (stE != null) ApplyDisarm(opponent, stE, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_be_1049_stone_shark_bite")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (IsWounded(t) && LivingBeasts(player, u).Count >= 1) ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 9);
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) StripOneBuff(t);
                }
                return true;
            }
            if (k == "tr_be_1122_abyssal_coil_bulwark")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                u.monTempDr = Mathf.Max(u.monTempDr, op.dr > 0 ? op.dr : 3);
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null) ApplyVulnerable(opponent, tgt, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_be_1122_venom_blood_pack_rite")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplyPoison(opponent, t, op.v2 > 0 ? op.v2 : 3);
                }
                if (LivingBeasts(player).Count >= 2)
                {
                    HealLeader(player, op.hp > 0 ? op.hp : 5);
                    RestoreDef(player, u, op.hp > 0 ? op.hp : 5);
                }
                return true;
            }
            if (k == "tr_be_491_molten_den_shield")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 6);
                foreach (var adj in AdjBeasts(player, SlotOf(player, u))) ApplyTempDef(adj, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_be_491_cinder_tunnel_eruption")
            {
                int d = LivingBeasts(player).Count >= 3 ? (op.v2 > 0 ? op.v2 : 7) : (op.v1 > 0 ? op.v1 : 5);
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, d, u);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBurn(opponent, top2[i], 3, op.dur > 0 ? op.dur : 2);
                return true;
            }
            if (k == "tr_be_822_thunder_hoof_jammer")
            {
                var surv = new List<MonsterInstance>();
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                    if (eu.IsAlive) surv.Add(eu);
                }
                var validS = surv.FindAll(e => !IsUnitStatusImmune(opponent, e));
                var skS = validS.FindAll(HasActiveSkill);
                if (skS.Count > 0) ApplySkillLock(opponent, Strongest(skS), op.dur > 0 ? op.dur : 1);
                else if (validS.Count > 0) ApplyDisarm(opponent, Strongest(validS), op.dur > 0 ? op.dur : 1);
                if (LivingBeasts(player).Count >= 2)
                {
                    var stB = Strongest(LivingBeasts(player, u));
                    if (stB != null) stB.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                }
                return true;
            }
            if (k == "tr_be_1436_sand_talon_aid")
            {
                var w = LivingBeasts(player).FindAll(IsWounded);
                var tgtB = w.Count > 0 ? Weakest(w) : u;
                RestoreDef(player, tgtB, op.v1 > 0 ? op.v1 : 6);
                tgtB.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                var stW = Strongest(Living(opponent).FindAll(e => IsWounded(e) && !IsUnitStatusImmune(opponent, e)));
                if (stW != null) ApplyRoot(opponent, stW, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_be_1458_sand_fin_intercept")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                var stE = Strongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                if (stE != null) ApplyBlind(opponent, stE, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_be_1458_quicksand_jaw_crunch")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (IsWounded(t) && LivingBeasts(player, u).Count >= 1) ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 8);
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) ApplyBleed(opponent, t, op.dur > 0 ? op.dur : 3);
                }
                return true;
            }
            if (k == "tr_be_647_tidal_burrow_undertow")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    bool bounced = false;
                    if (t.IsAlive && LivingBeasts(player).Count >= 3 && (t.data != null ? t.data.tier_num : 1) <= 4 && t.rootedTurns <= 0)
                        bounced = BounceEnemy(player, opponent, t);
                    if (!bounced)
                    {
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                        DrawExtraCard(player, opponent);
                    }
                }
                return true;
            }
            if (k == "tr_be_669_deep_current_safeguard")
            {
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 8);
                foreach (var b in LivingBeasts(player, u)) ApplyTempDef(b, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_be_866_volt_wing_rally")
            {
                u.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                var stB = Strongest(LivingBeasts(player, u));
                if (stB != null) stB.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 5, u);
                return true;
            }
            if (k == "tr_be_866_tempest_brood_overdrive")
            {
                int otherB = LivingBeasts(player, u).Count;
                int d = (op.v1 > 0 ? op.v1 : 8) + Mathf.Min(op.cap > 0 ? op.cap : 6, otherB * (op.v2 > 0 ? op.v2 : 2));
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, d, u);
                var stE = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (stE != null) ApplyDisarm(opponent, stE, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_be_966_glacial_tunnel_seal")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                LockLeftmostEmptySlot(opponent, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_be_966_subzero_pack_lock")
            {
                var surv = new List<MonsterInstance>();
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                    if (eu.IsAlive) surv.Add(eu);
                }
                var validS = surv.FindAll(e => !IsUnitStatusImmune(opponent, e));
                if (validS.Count > 0)
                {
                    var st = Strongest(validS);
                    if (LivingBeasts(player).Count >= 2) ApplyFreeze(opponent, st, op.dur > 0 ? op.dur : 1);
                    else ApplyWeaken(opponent, st, op.v2 > 0 ? op.v2 : 3, 2);
                }
                return true;
            }
            if (k == "tr_be_1138_shadow_burrow_rend")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 9, u);
                    if (t.IsAlive)
                    {
                        ApplyVulnerable(opponent, t, 1);
                        ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                    }
                    else opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                }
                return true;
            }
            if (k == "tr_be_732_overgrowth_pack_call")
            {
                int cnt = op.v1 > 0 ? op.v1 : 2;
                for (int i = 0; i < cnt; i++) SpawnWildCub(player, opponent);
                int heal = Mathf.Min(op.cap > 0 ? op.cap : 12, LivingBeasts(player).Count * (op.hp > 0 ? op.hp : 3));
                if (heal > 0) HealLeader(player, heal);
                return true;
            }
            if (k == "tr_be_1205_radiant_sky_dive")
            {
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                var cands = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyBlind(opponent, cands[i], op.dur > 0 ? op.dur : 1);
                foreach (var b in LivingBeasts(player, u)) b.statusImmuneTurns = Mathf.Max(b.statusImmuneTurns, 1);
                return true;
            }
            if (k == "tr_be_1438_sand_pack_invigoration")
            {
                var w = SortStrongest(LivingBeasts(player).FindAll(IsWounded));
                for (int i = 0; i < Mathf.Min(2, w.Count); i++) RestoreDef(player, w[i], op.v1 > 0 ? op.v1 : 7);
                foreach (var b in LivingBeasts(player)) b.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }
            if (k == "tr_be_1438_desert_behemoth_stampede")
            {
                var snaps = new List<(MonsterInstance eu, bool w)>();
                foreach (var eu in Living(opponent)) snaps.Add((eu, IsWounded(eu)));
                foreach (var (eu, w) in snaps)
                    if (eu.IsAlive) DamageUnit(opponent, player, eu, w ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 8), u);
                var top2 = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBleed(opponent, top2[i], op.dur > 0 ? op.dur : 3);
                return true;
            }
            if (k == "tr_be_1255_radiant_roar_order")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    StripAllBuffs(top2[i]);
                    ApplyBlind(opponent, top2[i], op.dur > 0 ? op.dur : 1);
                }
                var stB = Strongest(LivingBeasts(player, u));
                if (stB != null && !stB.barUndyingReady) stB.barUndyingReady = true;
                return true;
            }
            if (k == "tr_be_1255_sovereign_pack_cataclysm")
            {
                int bCnt = LivingBeasts(player).Count;
                int aoeD = (op.v1 > 0 ? op.v1 : 10) + Mathf.Min(op.cap > 0 ? op.cap : 8, bCnt * (op.v2 > 0 ? op.v2 : 2));
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, aoeD, u);
                foreach (var b in LivingBeasts(player)) CleanseOne(player, opponent, b);
                int fd = Mathf.Min(op.cap > 0 ? op.cap : 8, bCnt * (op.face > 0 ? op.face : 2));
                if (fd > 0) opponent?.TakeLeaderDamage(fd);
                return true;
            }
            // =================================================================
            // WARRIORS TRIBE-PATH ACTIVE SKILLS (tr_wa_*)
            // =================================================================
            if (k == "tr_wa_573_tide_breach_vanguard")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 4, u);
                if (IsCenter(SlotOf(player, u)) || player.trWarSummonsTurn >= 2)
                {
                    DrawExtraCard(player, opponent);
                    ApplyTempDef(u, op.v2 > 0 ? op.v2 : 2);
                }
                return true;
            }
            if (k == "tr_wa_871_frost_blade_setup")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = SlotOf(opponent, t) == SlotOf(player, u) && IsWounded(t);
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 6) : (op.v1 > 0 ? op.v1 : 4), u);
                    if (t.IsAlive)
                    {
                        if (cond) ApplyDisarm(opponent, t, 1);
                        else ApplyWeaken(opponent, t, 2, 2);
                    }
                }
                return true;
            }
            if (k == "tr_wa_1088_shadow_banner_call")
            {
                var stW = Strongest(LivingWarriors(player, u));
                if (stW != null)
                {
                    var tgt = OppUnit(opponent, SlotOf(player, stW)) ?? Strongest(Living(opponent));
                    if (tgt != null) ApplyVulnerable(opponent, tgt, op.dur > 0 ? op.dur : 1);
                    stW.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                }
                else
                {
                    var stE = Strongest(Living(opponent));
                    if (stE != null) ApplyVulnerable(opponent, stE, op.dur > 0 ? op.dur : 1);
                    u.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                }
                return true;
            }
            if (k == "tr_wa_729_bramble_pike_thrust")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 6, u);
                    if (tgt.IsAlive) ApplyRoot(opponent, tgt, op.dur > 0 ? op.dur : 1);
                }
                if (AdjWarriors(player, SlotOf(player, u)).Count > 0)
                {
                    RestoreDef(player, u, op.v2 > 0 ? op.v2 : 4);
                    u.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                }
                return true;
            }
            if (k == "tr_wa_875_glacial_shield_break")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = t.weakenedTurns > 0 || t.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(t, "taunt");
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 8) : (op.v1 > 0 ? op.v1 : 5), u);
                    if (t.IsAlive) StripOneBuff(t);
                }
                return true;
            }
            if (k == "tr_wa_1024_formation_swap_guard")
            {
                if (u.rootedTurns <= 0)
                {
                    var cands = LivingWarriors(player, u).FindAll(w => w.rootedTurns <= 0);
                    if (cands.Count > 0)
                    {
                        var wk = Weakest(cands);
                        int s1 = SlotOf(player, u), s2 = SlotOf(player, wk);
                        if (s1 >= 0 && s2 >= 0)
                        {
                            player.slots[s1].ClearSlot(); player.slots[s2].ClearSlot();
                            player.slots[s2].PlaceMonster(u); player.slots[s1].PlaceMonster(wk);
                            MonsterMechanicsEngine.OnRelocate(player, opponent, u);
                            MonsterMechanicsEngine.OnRelocate(player, opponent, wk);
                            ApplyTempDef(wk, op.v2 > 0 ? op.v2 : 3);
                            Sync993Taunt(player);
                        }
                    }
                }
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                return true;
            }
            if (k == "tr_wa_1075_blood_oath_vanguard")
            {
                var tgt = Strongest(LivingWarriors(player, u)) ?? u;
                tgt.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                if (IsFlank(SlotOf(player, tgt))) ApplyTempDef(tgt, op.v1 > 0 ? op.v1 : 2);
                return true;
            }
            if (k == "tr_wa_1075_dread_axe_harvest")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive) ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                    else
                    {
                        HealLeader(player, op.hp > 0 ? op.hp : 4);
                        var stW = Strongest(LivingWarriors(player, u));
                        if (stW != null)
                        {
                            int cap = op.cap > 0 ? op.cap : 6;
                            int add = Mathf.Min(op.atk > 0 ? op.atk : 2, Mathf.Max(0, cap - stW.tr1075Buffed));
                            if (add > 0) { stW.baseAtk += add; stW.tr1075Buffed += add; }
                        }
                    }
                }
                return true;
            }
            if (k == "tr_wa_1434_mirage_step_disarm")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u);
                    if (t.IsAlive)
                    {
                        ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                        int tSl = SlotOf(opponent, t);
                        var myOpp = (tSl >= 0 && player.slots != null && tSl < player.slots.Length) ? player.slots[tSl]?.currentMonster : null;
                        if (myOpp != null && myOpp != u && IsWarrior(myOpp)) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "tr_wa_690_iron_herb_dressing")
            {
                var ws = LivingWarriors(player);
                var need = ws.FindAll(w => IsWounded(w) || HasAnyDebuff(w));
                var tgt = need.Count > 0 ? Weakest(need) : Weakest(ws);
                if (tgt != null)
                {
                    RestoreDef(player, tgt, op.v1 > 0 ? op.v1 : 6);
                    ApplyTempDef(tgt, op.v2 > 0 ? op.v2 : 3);
                    CleanseOne(player, opponent, tgt);
                }
                return true;
            }
            if (k == "tr_wa_690_thorn_axe_snare")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                var stW = Strongest(LivingWarriors(player, u));
                if (stW != null) stW.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }
            if (k == "tr_wa_733_briar_arrow_snipe")
            {
                var wk = Weakest(Living(opponent));
                if (wk != null)
                    DamageUnit(opponent, player, wk, (wk.poisonDmg > 0 || wk.rootedTurns > 0) ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6), u);
                return true;
            }
            if (k == "tr_wa_834_arc_blade_challenge")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 5, u);
                    if (tgt.IsAlive) ApplyDisarm(opponent, tgt, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_wa_1290_gale_intercept_dash")
            {
                var stE = Strongest(Living(opponent));
                if (u.rootedTurns <= 0 && stE != null)
                {
                    int dst = SlotOf(opponent, stE), cur = SlotOf(player, u);
                    if (dst >= 0 && cur >= 0 && IsEmptyLane(player, dst))
                    {
                        player.slots[cur].ClearSlot(); player.slots[dst].PlaceMonster(u);
                        MonsterMechanicsEngine.OnRelocate(player, opponent, u);
                        Sync993Taunt(player);
                    }
                }
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 5);
                var finalOpp = OppUnit(opponent, SlotOf(player, u));
                if (finalOpp != null) PushAdjLeftFirst(opponent, player, finalOpp);
                return true;
            }
            if (k == "tr_wa_1362_whirlwind_pike_sweep")
            {
                bool anyPushed = false;
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                    if (eu.IsAlive && PushAdjLeftFirst(opponent, player, eu)) anyPushed = true;
                }
                if (!anyPushed)
                {
                    opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                    ApplyTempDef(u, op.v2 > 0 ? op.v2 : 4);
                }
                return true;
            }
            if (k == "tr_wa_1373_scimitar_hamstring")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive)
                    {
                        ApplyBleed(opponent, t, op.dur > 0 ? op.dur : 3);
                        if (IsFlank(SlotOf(player, u))) ApplyRoot(opponent, t, 1);
                    }
                }
                return true;
            }
            if (k == "tr_wa_1416_blinding_shield_bash")
            {
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    bool wasW = IsWounded(tgt);
                    DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 5, u);
                    if (tgt.IsAlive) ApplyBlind(opponent, tgt, op.dur > 0 ? op.dur : 1);
                    if (wasW) ApplyTempDef(u, op.v2 > 0 ? op.v2 : 4);
                }
                return true;
            }
            if (k == "tr_wa_633_riptide_formation_break")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    bool bounced = t.IsAlive && (t.data != null ? t.data.tier_num : 1) <= 3 && t.rootedTurns <= 0 && LivingWarriors(player).Count >= 2 && BounceEnemy(player, opponent, t);
                    if (!bounced)
                    {
                        ApplyTempDef(u, op.v2 > 0 ? op.v2 : 5);
                        DrawExtraCard(player, opponent);
                    }
                }
                return true;
            }
            if (k == "tr_wa_939_glacial_spur")
            {
                var tgtW = Strongest(LivingWarriors(player, u)) ?? u;
                ApplyTempDef(tgtW, op.v1 > 0 ? op.v1 : 4);
                tgtW.statusImmuneTurns = Mathf.Max(tgtW.statusImmuneTurns, 1);
                var tgtE = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgtE != null) ApplyDisarm(opponent, tgtE, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_wa_979_earth_lancer_breach")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool isBt = t.IsBarrier || t.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(t, "taunt");
                    DamageUnit(opponent, player, t, isBt ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                }
                ApplyTempDef(u, op.v3 > 0 ? op.v3 : 5);
                return true;
            }
            if (k == "tr_wa_1209_radiant_line_order")
            {
                var aff = SortStrongest(LivingWarriors(player).FindAll(HasAnyDebuff));
                for (int i = 0; i < Mathf.Min(2, aff.Count); i++) CleanseOne(player, opponent, aff[i]);
                foreach (var w in LivingWarriors(player)) w.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "tr_wa_1209_spear_tactical_dawn")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive) ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                if (IsCenter(SlotOf(player, u)))
                    foreach (var adj in AdjWarriors(player, SlotOf(player, u))) ApplyTempDef(adj, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_wa_565_pyre_line_rally")
            {
                u.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                foreach (var adj in AdjWarriors(player, SlotOf(player, u))) adj.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null) DamageUnit(opponent, player, tgt, op.v1 > 0 ? op.v1 : 4, u);
                return true;
            }
            if (k == "tr_wa_565_infernal_cavalry_breach")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    var eu = top2[i];
                    if (!eu.IsAlive) continue;
                    DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                    if (eu.IsAlive) ApplyBurn(opponent, eu, 4, op.dur > 0 ? op.dur : 2);
                }
                if (IsCenter(SlotOf(player, u))) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                return true;
            }
            if (k == "tr_wa_735_bramble_charge_disarm")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive)
                    {
                        ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                        ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                        if (IsFlank(SlotOf(player, u))) StripOneBuff(t);
                    }
                }
                return true;
            }
            if (k == "tr_wa_1164_dark_aegis_realign")
            {
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 7);
                foreach (var adj in AdjWarriors(player, SlotOf(player, u))) ApplyTempDef(adj, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_wa_1164_executioners_decree")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool hadV = t.vulnerableTurns > 0;
                    DamageUnit(opponent, player, t, hadV ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (t.IsAlive) ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                    if (hadV && opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                }
                return true;
            }
            if (k == "tr_wa_1451_sand_phalanx_command")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                foreach (var w in LivingWarriors(player, u)) ApplyTempDef(w, op.v1 > 0 ? op.v1 : 4);
                var tgt = OppUnit(opponent, SlotOf(player, u)) ?? Strongest(Living(opponent));
                if (tgt != null)
                {
                    DamageUnit(opponent, player, tgt, op.v2 > 0 ? op.v2 : 6, u);
                    if (tgt.IsAlive) ApplyBleed(opponent, tgt, op.dur > 0 ? op.dur : 3);
                }
                return true;
            }
            if (k == "tr_wa_549_twin_flame_sweep")
            {
                foreach (var eu in Living(opponent)) if (eu.IsAlive) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 9, u);
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBurn(opponent, top2[i], 4, op.dur > 0 ? op.dur : 2);
                RestoreDef(player, u, op.v2 > 0 ? op.v2 : 8);
                return true;
            }
            if (k == "tr_wa_1128_formation_counter_order")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyVulnerable(opponent, top2[i], op.dur > 0 ? op.dur : 1);
                var tgtW = Strongest(LivingWarriors(player, u)) ?? u;
                tgtW.doubleStrike = true;
                return true;
            }
            if (k == "tr_wa_1147_war_queens_decisive_strike")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (t.vulnerableTurns > 0 || IsWounded(t)) ? (op.v2 > 0 ? op.v2 : 14) : (op.v1 > 0 ? op.v1 : 10);
                    DamageUnit(opponent, player, t, d, u);
                    if (!t.IsAlive)
                    {
                        int cap = op.cap > 0 ? op.cap : 6, inc = op.v3 > 0 ? op.v3 : 3;
                        foreach (var w in LivingWarriors(player))
                        {
                            int add = Mathf.Min(inc, Mathf.Max(0, cap - w.tr1147Buffed));
                            if (add > 0) { w.baseAtk += add; w.baseDef += add; w.currentDef += add; w.tr1147Buffed += add; }
                        }
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 6);
                    }
                }
                return true;
            }
            if (k == "tr_wa_867_volt_flank_relocation")
            {
                if (u.rootedTurns <= 0)
                {
                    int cur = SlotOf(player, u);
                    int dst = -1;
                    if (IsEmptyLane(player, 0)) dst = 0;
                    else if (IsEmptyLane(player, 5)) dst = 5;
                    else
                    {
                        var wk = Weakest(Living(opponent));
                        if (wk != null && IsEmptyLane(player, SlotOf(opponent, wk))) dst = SlotOf(opponent, wk);
                    }
                    if (dst >= 0 && cur >= 0)
                    {
                        player.slots[cur].ClearSlot(); player.slots[dst].PlaceMonster(u);
                        MonsterMechanicsEngine.OnRelocate(player, opponent, u);
                        Sync993Taunt(player);
                    }
                }
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 9, u);
                    if (t.IsAlive) ApplySkillLock(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_wa_867_tempest_warlord_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int origSl = SlotOf(opponent, t);
                    bool cond = IsWounded(t) || t.disarmTurns > 0 || t.skillLockedTurns > 0;
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 18) : (op.v1 > 0 ? op.v1 : 14), u);
                    foreach (var adj in AdjUnits(opponent, origSl))
                        if (adj.IsAlive) DamageUnit(opponent, player, adj, op.v3 > 0 ? op.v3 : 6, u);
                }
                foreach (var w in LivingWarriors(player, u)) w.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                return true;
            }

            // =================================================================
            // INSECTS TRIBE-PATH ACTIVE SKILLS (tr_in_*)
            // =================================================================
            if (k == "tr_in_686_venom_burrow_sting")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 3, u);
                    if (t.IsAlive)
                    {
                        ApplyPoison(opponent, t, op.v2 > 0 ? op.v2 : 2);
                        if (LivingInsectsInclCocoon(player).Count >= 3) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                    }
                }
                return true;
            }
            if (k == "tr_in_909_rime_silk_cocoon" || k == "tr_in_1105_obsidian_husk_cocoon" || k == "tr_in_656_dew_silk_cocoon"
                || k == "tr_in_852_thunder_carapace_cocoon" || k == "tr_in_1312_sky_beetle_cocoon" || k == "tr_in_1351_gale_wing_cocoon"
                || k == "tr_in_1239_golden_queen_cocoon" || k == "tr_in_1465_fossil_husk_cocoon")
            {
                if (OnceMatch(u, k))
                {
                    u.cocoonTurns = 1;
                    u.trInCocoonKind = k;
                }
                return true;
            }
            if (k == "tr_in_728_larva_nurture_call")
            {
                SpawnInsectToken(player, opponent, "Brood Beetle", "Nature", 5, 9);
                var stI = Strongest(ActiveInsects(player, u));
                if (stI != null) stI.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "tr_in_892_rime_hive_surge")
            {
                var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(opponent, cands[i], op.v1 > 0 ? op.v1 : 2);
                var toks = ActiveInsects(player).FindAll(x => x.isSummonedSpawn);
                if (toks.Count > 0) foreach (var tk in toks) tk.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                else u.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "tr_in_1077_widows_grave_bite")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (op.v1 > 0 ? op.v1 : 5) + Mathf.Min(op.cap > 0 ? op.cap : 5, GraveInsectsCount(player));
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) ApplyPoison(opponent, t, op.v2 > 0 ? op.v2 : 3);
                }
                return true;
            }
            if (k == "tr_in_1187_gilded_mantis_guard")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                var oppU = OppUnit(opponent, SlotOf(player, u));
                var tgt = (oppU != null && !oppU.IsBarrier) ? oppU : Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (tgt != null) ApplyBlind(opponent, tgt, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_in_540_cinder_hive_mend")
            {
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 6);
                foreach (var adj in AdjActiveInsects(player, SlotOf(player, u))) ApplyTempDef(adj, op.v2 > 0 ? op.v2 : 3);
                return true;
            }
            if (k == "tr_in_542_termite_ash_bite")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (t.IsBarrier || t.burnTurns > 0) ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6);
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) ApplyBurn(opponent, t, 3, op.dur > 0 ? op.dur : 2);
                }
                return true;
            }
            if (k == "tr_in_605_tide_wasp_disperse")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    bool bounced = t.IsAlive && (t.data != null ? t.data.tier_num : 1) <= 3 && t.rootedTurns <= 0 && BounceEnemy(player, opponent, t);
                    if (!bounced)
                    {
                        if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                        SpawnInsectToken(player, opponent, "Tide Wasp", "Water", 5, 9);
                    }
                }
                return true;
            }
            if (k == "tr_in_853_spark_scythe_arc")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool hadDot = t.poisonDmg > 0 || t.burnTurns > 0 || t.bleedTurns > 0;
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                    if (hadDot)
                    {
                        var wk = Weakest(Living(opponent).FindAll(e => e != t));
                        if (wk != null) DamageUnit(opponent, player, wk, op.v2 > 0 ? op.v2 : 4, u);
                    }
                }
                return true;
            }
            if (k == "tr_in_1106_plague_moth_burst")
            {
                int d = (op.v1 > 0 ? op.v1 : 6) + Mathf.Min(op.cap > 0 ? op.cap : 4, GraveInsectsCount(player));
                var surv = new List<MonsterInstance>();
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                {
                    DamageUnit(opponent, player, top2[i], d, u);
                    if (top2[i].IsAlive) surv.Add(top2[i]);
                }
                var st = Strongest(surv.FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyContagion(opponent, st, op.dur > 0 ? op.dur : 3);
                return true;
            }
            if (k == "tr_in_1446_sand_moth_dust")
            {
                var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                if (st != null)
                {
                    ApplyBlind(opponent, st, op.dur > 0 ? op.dur : 1);
                    ApplyBleed(opponent, st, 3);
                }
                SpawnInsectToken(player, opponent, "Sand Mite", "Sand", 4, 8);
                return true;
            }
            if (k == "tr_in_749_toxic_hive_needle")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (t.poisonDmg > 0 || t.bleedTurns > 0) ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8);
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) ApplyPoison(opponent, t, op.v3 > 0 ? op.v3 : 3);
                }
                return true;
            }
            if (k == "tr_in_1096_cambrian_husk_consume")
            {
                int d = (op.v1 > 0 ? op.v1 : 7) + Mathf.Min(op.cap > 0 ? op.cap : 4, GraveInsectsCount(player));
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], d, u);
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "tr_in_1162_blight_mandible_lock")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive)
                    {
                        ApplyVulnerable(opponent, t, 1);
                        ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                    }
                }
                return true;
            }
            if (k == "tr_in_1162_contagion_swarm_wave")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                var top2 = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyContagion(opponent, top2[i], op.dur > 0 ? op.dur : 3);
                return true;
            }
            if (k == "tr_in_1312_gale_wing_dive")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    bool pushed = t.IsAlive && PushAdjLeftFirst(opponent, player, t);
                    if (!pushed && u.IsAlive)
                    {
                        u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 25);
                        u.tempTurnAtk += op.atk > 0 ? op.atk : 3;
                    }
                }
                return true;
            }
            if (k == "tr_in_1411_desert_wasp_volley")
            {
                var top3 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(3, top3.Count); i++)
                {
                    var eu = top3[i];
                    int d = (IsWounded(eu) || eu.bleedTurns > 0) ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6);
                    DamageUnit(opponent, player, eu, d, u);
                }
                return true;
            }
            if (k == "tr_in_847_spark_larva_hatch")
            {
                int cnt = op.v1 > 0 ? op.v1 : 2;
                for (int i = 0; i < cnt; i++) SpawnInsectToken(player, opponent, "Spark Larva", "Electric", 6, 10);
                var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyDisarm(opponent, st, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_in_1259_radiant_hive_rally")
            {
                foreach (var ins in ActiveInsects(player))
                {
                    ins.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                    ApplyTempDef(ins, op.v1 > 0 ? op.v1 : 3);
                }
                return true;
            }
            if (k == "tr_in_1259_dawn_termite_renewal")
            {
                RecoverGraveInsect(player, -1, 3, op.disc > 0 ? op.disc : 1);
                var w = ActiveInsects(player).FindAll(IsWounded);
                if (w.Count > 0) RestoreDef(player, Weakest(w), op.v1 > 0 ? op.v1 : 6);
                return true;
            }
            if (k == "tr_in_1449_sandshear_colony_surge")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (t.bleedTurns > 0 || t.poisonDmg > 0) ? (op.v2 > 0 ? op.v2 : 12) : (op.v1 > 0 ? op.v1 : 8);
                    DamageUnit(opponent, player, t, d, u);
                    if (!t.IsAlive)
                    {
                        SpawnInsectToken(player, opponent, "Sand Centipede", "Sand", 6, 10);
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                    }
                }
                return true;
            }
            if (k == "tr_in_963_glacial_ant_lockdown")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive)
                    {
                        if (LivingInsectsInclCocoon(player).Count >= 2 || GraveInsectsCount(player) >= 3)
                            ApplyFreeze(opponent, t, op.dur > 0 ? op.dur : 1);
                        else
                            ApplyWeaken(opponent, t, op.v2 > 0 ? op.v2 : 3);
                    }
                }
                return true;
            }
            if (k == "tr_in_963_blizzard_brood_eruption")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 8, u);
                var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(opponent, cands[i], op.v2 > 0 ? op.v2 : 3);
                SpawnInsectToken(player, opponent, "Frost Ant", "Ice", 6, 10);
                return true;
            }
            if (k == "tr_in_1239_aegis_of_the_hive")
            {
                foreach (var ins in ActiveInsects(player, u))
                {
                    ins.statusImmuneTurns = Mathf.Max(ins.statusImmuneTurns, 1);
                    ApplyTempDef(ins, op.v1 > 0 ? op.v1 : 4);
                }
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "tr_in_1355_tempest_hive_counter")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 9, u);
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v2 > 0 ? op.v2 : 6);
                if (LivingInsectsInclCocoon(player).Count >= 3 || GraveInsectsCount(player) >= 4)
                    DrawExtraCard(player, opponent);
                return true;
            }
            if (k == "tr_in_1465_cambrian_extinction_swarm")
            {
                int iCnt = LivingInsectsInclCocoon(player).Count;
                int aoeD = (op.v1 > 0 ? op.v1 : 10) + Mathf.Min(op.cap > 0 ? op.cap : 8, iCnt * (op.v2 > 0 ? op.v2 : 2));
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, aoeD, u);
                var top2 = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBleed(opponent, top2[i], op.dur > 0 ? op.dur : 3);
                int fd = Mathf.Min(4, GraveInsectsCount(player));
                if (fd > 0) opponent?.TakeLeaderDamage(fd);
                return true;
            }

            // =================================================================
            // UNDEAD TRIBE-PATH ACTIVE SKILLS (tr_un_*)
            // =================================================================
            if (k == "tr_un_684_soul_harvest_mend")
            {
                var w = LivingUndead(player).FindAll(IsWounded);
                if (w.Count > 0) RestoreDef(player, Weakest(w), op.v1 > 0 ? op.v1 : 4);
                HealLeader(player, op.hp > 0 ? op.hp : 3);
                if (BothGravesMonstersCount(player, opponent) >= 3)
                {
                    var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                    if (st != null) ApplyPoison(opponent, st, op.v2 > 0 ? op.v2 : 2);
                }
                return true;
            }
            if (k == "tr_un_820_voltaic_crypt_ward")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                ApplyTempDef(u, op.v1 > 0 ? op.v1 : 4);
                if (GraveUndeadCount(player) >= 2)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) DamageUnit(opponent, player, st, op.v2 > 0 ? op.v2 : 4, u);
                }
                return true;
            }
            if (k == "tr_un_535_ash_pyre_retort")
            {
                var top2 = SortStrongest(Living(opponent));
                int lim = Mathf.Min(2, top2.Count);
                bool hadBurn = false;
                for (int i = 0; i < lim; i++) if (top2[i].burnTurns > 0) hadBurn = true;
                for (int i = 0; i < lim; i++) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 5, u);
                if (hadBurn) { RestoreDef(player, u, op.v2 > 0 ? op.v2 : 5); HealLeader(player, op.hp > 0 ? op.hp : 3); }
                return true;
            }
            if (k == "tr_un_583_grave_echo_siphon")
            {
                if (!CopyEnemyGraveMonster(player, opponent, 2)) { MillOpponent(opponent, 1); DrawExtraCard(player, opponent); }
                return true;
            }
            if (k == "tr_un_583_abyssal_necromancy")
            {
                if (!u.monOnceMatch.Contains(k) && CanResurrectUndead(player, -1, 2) && ResurrectGraveUndead(player, -1, 2, op.pct > 0 ? op.pct : 60) != null)
                { u.monOnceMatch.Add(k); RecordOnceMatch(player, u, k); }
                return true;
            }
            if (k == "tr_un_846_reaper_surge_bolt")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive) ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                    else player.currentMana = Mathf.Min(10, player.currentMana + 1);
                }
                return true;
            }
            if (k == "tr_un_1119_soul_tether_drain")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, (t.vulnerableTurns > 0 || t.antiHealTurns > 0) ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6), u);
                RestoreDef(player, u, op.v3 > 0 ? op.v3 : 4);
                return true;
            }
            if (k == "tr_un_1390_cursed_sand_scourge")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 5, u); if (t.IsAlive) ApplyBleed(opponent, t, op.dur > 0 ? op.dur : 3); }
                if (GraveMonstersCount(opponent) >= 3) opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 4);
                return true;
            }
            if (k == "tr_un_737_blight_armor_snare")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 6, u);
                    if (t.IsAlive)
                    {
                        ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                        if (BothGravesMonstersCount(player, opponent) >= 4) { StripOneBuff(t); ApplyPoison(opponent, t, op.v2 > 0 ? op.v2 : 3); }
                    }
                }
                return true;
            }
            if (k == "tr_un_815_spark_resurrection_rite")
            {
                if (!u.monOnceMatch.Contains(k) && CanResurrectUndead(player, 815, 2) && ResurrectGraveUndead(player, 815, 2, op.pct > 0 ? op.pct : 60) != null)
                {
                    u.monOnceMatch.Add(k); RecordOnceMatch(player, u, k);
                    var st = Strongest(Living(opponent).FindAll(e => HasActiveSkill(e) && !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplySkillLock(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_un_940_ossuary_freeze_lock")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = GraveMonstersCount(opponent) >= 2 || IsWeakened(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive && cond) ApplyFreeze(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_un_972_gravestone_reaper_cleave")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool isBt = t.IsBarrier || t.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(t, "taunt");
                    int d = (op.v1 > 0 ? op.v1 : 6) + Mathf.Min(op.cap > 0 ? op.cap : 6, GraveUndeadCount(player) * (op.v2 > 0 ? op.v2 : 2));
                    DamageUnit(opponent, player, t, d, u);
                    if (isBt || !t.IsAlive) { RestoreDef(player, u, op.v3 > 0 ? op.v3 : 5); HealLeader(player, op.hp > 0 ? op.hp : 4); }
                }
                return true;
            }
            if (k == "tr_un_1016_monolith_sepulcher_slam")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u); if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1); }
                if (GraveUndeadCount(player) >= 3) ApplyTempDef(u, op.v2 > 0 ? op.v2 : 5);
                return true;
            }
            if (k == "tr_un_1035_earthen_entomb_mend")
            {
                if (EntombWeakestUndead(player, 2)) { RestoreDef(player, u, op.v1 > 0 ? op.v1 : 7); ApplyTempDef(u, op.v2 > 0 ? op.v2 : 3); }
                else RestoreDef(player, u, op.fallback > 0 ? op.fallback : 4);
                return true;
            }
            if (k == "tr_un_1292_phantom_gale_sweep")
            {
                bool killed = false;
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 6, u); if (!top2[i].IsAlive) killed = true; }
                MillOpponent(opponent, 1);
                if (killed && u.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); }
                return true;
            }
            if (k == "tr_un_628_sunken_queen_lament")
            {
                u.tauntGranted = true; u.monTempTaunt = true;
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 7);
                var cands = Living(opponent).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 3);
                cands.Sort((a, b) => { int c = a.currentDef.CompareTo(b.currentDef); if (c != 0) return c; c = a.GetEffectiveAtk(null).CompareTo(b.GetEffectiveAtk(null)); return c != 0 ? c : SlotOf(opponent, a).CompareTo(SlotOf(opponent, b)); });
                bool bounced = cands.Count > 0 && BounceEnemy(player, opponent, cands[0]);
                if (!bounced) { MillOpponent(opponent, 2); if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1); }
                return true;
            }
            if (k == "tr_un_830_banshee_tempest_arc")
            {
                var surv = new List<MonsterInstance>();
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 7, u); if (top2[i].IsAlive) surv.Add(top2[i]); }
                var st = Strongest(surv.FindAll(e => HasActiveSkill(e) && !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplySkillLock(opponent, st, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_un_1140_sepulcher_chain_drain")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, (t.vulnerableTurns > 0 || t.contagionTurns > 0) ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 7), u);
                HealLeader(player, op.hp > 0 ? op.hp : 4);
                return true;
            }
            if (k == "tr_un_1268_dawn_reaper_slash")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u);
                    if (t.IsAlive) StripOneBuff(t);
                    else { var aff = LivingUndead(player).FindAll(HasAnyDebuff); if (aff.Count > 0) CleanseOne(player, opponent, Strongest(aff)); HealLeader(player, op.hp > 0 ? op.hp : 4); }
                }
                return true;
            }
            if (k == "tr_un_1268_radiant_soul_recall")
            {
                if (!u.monOnceMatch.Contains(k) && CanResurrectUndead(player, 1268, 3) && ResurrectGraveUndead(player, 1268, 3, op.pct > 0 ? op.pct : 65) != null)
                {
                    u.monOnceMatch.Add(k); RecordOnceMatch(player, u, k);
                    var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                    if (st != null) ApplyBlind(opponent, st, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_un_829_crimson_volt_lock")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u); if (t.IsAlive) { ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2); ApplySkillLock(opponent, t, 1); } }
                return true;
            }
            if (k == "tr_un_829_storm_vampire_drain")
            {
                var top2 = SortStrongest(Living(opponent));
                int lim = Mathf.Min(2, top2.Count);
                var preDeb = new bool[lim];
                for (int i = 0; i < lim; i++) preDeb[i] = HasAnyDebuff(top2[i]);
                int drains = 0;
                for (int i = 0; i < lim; i++) { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 8, u); if (top2[i].IsAlive && preDeb[i]) drains++; }
                int amt = Mathf.Min(6, drains * (op.face > 0 ? op.face : 3));
                if (amt > 0) { opponent?.TakeLeaderDamage(amt); HealLeader(player, amt); }
                return true;
            }
            if (k == "tr_un_1121_sepulcher_roar_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, (HasAnyDebuff(t) || IsWounded(t)) ? (op.v2 > 0 ? op.v2 : 14) : (op.v1 > 0 ? op.v1 : 9), u);
                    if (t.IsAlive) ApplyVulnerable(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_un_1329_enemy_grave_echo")
            {
                if (!CopyEnemyGraveMonster(player, opponent, 4)) { MillOpponent(opponent, 2); DrawExtraCard(player, opponent); }
                return true;
            }
            if (k == "tr_un_1329_banshee_gale_banish")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                if (GraveMonstersCount(opponent) >= 4)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) PushAdjLeftFirst(opponent, player, st);
                    opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                }
                return true;
            }
            if (k == "tr_un_1346_phantom_lance_sweep")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 10, u);
                    if (t.IsAlive) PushAdjLeftFirst(opponent, player, t);
                    else { MillOpponent(opponent, 1); if (u.IsAlive) u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 25); }
                }
                return true;
            }
            if (k == "tr_un_537_infernal_ossuary_breath")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++)
                { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 8, u); if (top2[i].IsAlive) ApplyBurn(opponent, top2[i], 4, op.dur > 0 ? op.dur : 2); }
                return true;
            }
            if (k == "tr_un_537_ashen_grand_resurrection")
            {
                if (!u.monOnceMatch.Contains(k) && CanResurrectUndead(player, 537, 4) && ResurrectGraveUndead(player, 537, 4, op.pct > 0 ? op.pct : 70, op.atk > 0 ? op.atk : 3) != null)
                { u.monOnceMatch.Add(k); RecordOnceMatch(player, u, k); }
                return true;
            }
            if (k == "tr_un_861_grave_storm_overload")
            {
                int aoeD = (op.v1 > 0 ? op.v1 : 5) + Mathf.Min(op.cap > 0 ? op.cap : 6, GraveMonstersCount(opponent));
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, aoeD, u);
                var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyDisarm(opponent, st, op.dur > 0 ? op.dur : 1);
                if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                MillOpponent(opponent, 1);
                return true;
            }
            if (k == "tr_un_1274_bone_cyclone_mill")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 9, u); MillOpponent(opponent, 2); if (t.IsAlive) PushAdjLeftFirst(opponent, player, t); }
                return true;
            }
            if (k == "tr_un_1274_empty_crypt_verdict")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 12, u);
                int fd = Mathf.Min(op.cap > 0 ? op.cap : 8, GraveMonstersCount(opponent) * 2);
                if (fd > 0) opponent?.TakeLeaderDamage(fd);
                return true;
            }
            if (k == "tr_un_1464_sanguine_sand_rend")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, (IsWounded(t) || t.bleedTurns > 0) ? (op.v2 > 0 ? op.v2 : 15) : (op.v1 > 0 ? op.v1 : 11), u);
                    if (t.IsAlive) ApplyAntiHeal(opponent, t, op.dur > 0 ? op.dur : 2);
                }
                HealLeader(player, op.hp > 0 ? op.hp : 5);
                return true;
            }
            if (k == "tr_un_1464_eclipse_of_tombs")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 10, u);
                var top2 = SortStrongest(Living(opponent).FindAll(e => !e.IsBarrier));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) ApplyBleed(opponent, top2[i], op.dur > 0 ? op.dur : 3);
                int drn = Mathf.Min(op.cap > 0 ? op.cap : 6, BothGravesMonstersCount(player, opponent));
                if (drn > 0) { opponent?.TakeLeaderDamage(drn); HealLeader(player, drn); }
                return true;
            }

            // =================================================================
            // MAGES TRIBE-PATH ACTIVE SKILLS (tr_ma_*)
            // =================================================================
            if (k == "tr_ma_794_shaman_spell_spark")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool castSp = player.spellsPlayedThisTurn >= 1;
                    DamageUnit(opponent, player, t, castSp ? (op.v2 > 0 ? op.v2 : 7) : (op.v1 > 0 ? op.v1 : 4), u);
                    if (castSp && t.IsAlive) ApplyDisarm(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_ma_1211_prism_spell_polish")
            {
                TutorFirstSpell(player, opponent);
                HealLeader(player, op.hp > 0 ? op.hp : 3);
                return true;
            }
            if (k == "tr_ma_1303_oracle_wind_gale")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 4, u); if (t.IsAlive) PushAdjLeftFirst(opponent, player, t); }
                if (player.hand != null && player.hand.Count >= 4)
                {
                    opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 3);
                    u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 20);
                }
                return true;
            }
            if (k == "tr_ma_1393_astral_spell_pilfer")
            {
                if (!CopyEnemySpell(player, opponent, "deck", 3, true, 0))
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) { DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 4, u); if (st.IsAlive) ApplyBlind(opponent, st, op.dur > 0 ? op.dur : 1); }
                }
                return true;
            }
            if (k == "tr_ma_772_voltaic_lich_lance")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) DamageUnit(opponent, player, t, player.spellsPlayedThisTurn >= 1 ? (op.v2 > 0 ? op.v2 : 9) : (op.v1 > 0 ? op.v1 : 6), u);
                return true;
            }
            if (k == "tr_ma_897_frost_vial_ambush")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 4, u); if (t.IsAlive) ApplyWeaken(opponent, t, op.v2 > 0 ? op.v2 : 3, op.dur > 0 ? op.dur : 2); }
                if (u.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); }
                return true;
            }
            if (k == "tr_ma_897_rune_shatter_burst")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool cond = IsWeakened(t) || t.frozenTurns > 0;
                    DamageUnit(opponent, player, t, cond ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 6), u);
                    if (cond && t.IsAlive) ApplyFreeze(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_ma_1015_earthen_circle_lock")
            {
                RestoreDef(player, u, op.v1 > 0 ? op.v1 : 6);
                LockLeftmostEmptySlot(opponent, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_ma_1139_stolen_formula_copy")
            {
                if (!CopyEnemySpell(player, opponent, "grave", 3, false, 0))
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 6, u);
                    if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                }
                return true;
            }
            if (k == "tr_ma_1291_zephyr_spell_tutor")
            {
                TutorFirstSpell(player, opponent);
                var tgt = Strongest(LivingMages(player, u)) ?? u;
                tgt.tempTurnAtk += op.atk > 0 ? op.atk : 2;
                return true;
            }
            if (k == "tr_ma_1291_druid_gale_veil")
            {
                int ev = op.ev > 0 ? op.ev : 25, df = op.v1 > 0 ? op.v1 : 3;
                u.monTempEv = Mathf.Max(u.monTempEv, ev); ApplyTempDef(u, df);
                var wkM = Weakest(LivingMages(player, u));
                if (wkM != null) { wkM.monTempEv = Mathf.Max(wkM.monTempEv, ev); ApplyTempDef(wkM, df); }
                if (player.hand != null && player.hand.Count >= 4) { var st = Strongest(Living(opponent)); if (st != null) PushAdjLeftFirst(opponent, player, st); }
                return true;
            }
            if (k == "tr_ma_1429_sand_shaman_ritual")
            {
                DrawExtraCard(player, opponent);
                var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (st != null) ApplyBleed(opponent, st, op.dur > 0 ? op.dur : 3);
                if (player.spellsPlayedThisTurn >= 1) HealLeader(player, op.hp > 0 ? op.hp : 4);
                return true;
            }
            if (k == "tr_ma_731_grimoire_thorn_burst")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, (t.poisonDmg > 0 || t.rootedTurns > 0) ? (op.v2 > 0 ? op.v2 : 10) : (op.v1 > 0 ? op.v1 : 7), u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_ma_1195_starlight_ward_beam")
            {
                var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier && !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyBlind(opponent, st, op.dur > 0 ? op.dur : 1);
                var tgt = Strongest(LivingMages(player, u)) ?? u;
                tgt.spellImmuneTempTurns = Mathf.Max(tgt.spellImmuneTempTurns, 1);
                ApplyTempDef(tgt, op.v1 > 0 ? op.v1 : 4);
                return true;
            }
            if (k == "tr_ma_1235_sanctum_spell_reclaim")
            {
                if (!u.monOnceMatch.Contains(k) && ReclaimGraveSpell(player, 3, false))
                {
                    u.monOnceMatch.Add(k);
                    var w = LivingMages(player).FindAll(IsWounded);
                    if (w.Count > 0) RestoreDef(player, Weakest(w), op.v1 > 0 ? op.v1 : 5);
                }
                return true;
            }
            if (k == "tr_ma_1246_grimoire_solar_judgment")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null) { DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 8, u); if (t.IsAlive) StripOneBuff(t); else DrawExtraCard(player, opponent); }
                return true;
            }
            if (k == "tr_ma_1394_hourglass_portal_shift")
            {
                TutorFirstSpell(player, opponent);
                var st = Strongest(Living(opponent).FindAll(e => !e.IsBarrier));
                if (st != null) ApplyBleed(opponent, st, op.dur > 0 ? op.dur : 3);
                return true;
            }
            if (k == "tr_ma_1394_chrono_sand_warp")
            {
                var cands = Living(opponent).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 3);
                cands.Sort((a, b) => { int c = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1); if (c != 0) return c; c = (a.baseAtk + a.currentDef).CompareTo(b.baseAtk + b.currentDef); return c != 0 ? c : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0); });
                bool bounced = cands.Count > 0 && BounceEnemy(player, opponent, cands[0]);
                if (!bounced)
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) { DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 7, u); if (st.IsAlive) ApplySkillLock(opponent, st, op.dur > 0 ? op.dur : 1); }
                }
                return true;
            }
            if (k == "tr_ma_930_glacial_mana_snare")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool wasWk = IsWeakened(t);
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    if (t.IsAlive)
                    {
                        if (wasWk) ApplyFreeze(opponent, t, op.dur > 0 ? op.dur : 1);
                        else { ApplyWeaken(opponent, t, op.v2 > 0 ? op.v2 : 3, 2); if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1); }
                    }
                }
                return true;
            }
            if (k == "tr_ma_930_winter_spell_heist")
            {
                if (!CopyEnemySpell(player, opponent, "grave_then_deck", 4, false, op.disc > 0 ? op.disc : 1))
                    foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                return true;
            }
            if (k == "tr_ma_1020_runic_quake_seal")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    bool isBt = t.IsBarrier || t.tauntGranted || V2CardMechanicsEngine.UnitHasPassiveKind(t, "taunt");
                    DamageUnit(opponent, player, t, isBt ? (op.v2 > 0 ? op.v2 : 11) : (op.v1 > 0 ? op.v1 : 8), u);
                    if (t.IsAlive) ApplyRoot(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_ma_1020_grimoire_monolith_surge")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 7, u);
                LockLeftmostEmptySlot(opponent, op.dur > 0 ? op.dur : 1);
                if (player.spellsPlayedThisTurn >= 1) foreach (var mg in LivingMages(player)) ApplyTempDef(mg, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_ma_1045_astral_gravity_pin")
            {
                var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyRoot(opponent, cands[i], op.dur > 0 ? op.dur : 1);
                if (cands.Count > 0) ApplyWeaken(opponent, cands[0], op.v1 > 0 ? op.v1 : 3, 2);
                if (opponent != null && opponent.trMaLastTurnSpells >= 1) opponent.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                return true;
            }
            if (k == "tr_ma_1063_lithic_spell_reclaim")
            {
                if (!u.monOnceMatch.Contains(k) && ReclaimGraveSpell(player, 4, false))
                {
                    u.monOnceMatch.Add(k);
                    foreach (var mg in LivingMages(player)) ApplyTempDef(mg, op.v1 > 0 ? op.v1 : 3);
                }
                return true;
            }
            if (k == "tr_ma_1247_chrono_light_lance")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (op.v1 > 0 ? op.v1 : 8) + Mathf.Min(op.cap > 0 ? op.cap : 5, player.hand != null ? player.hand.Count : 0);
                    DamageUnit(opponent, player, t, d, u);
                    if (t.IsAlive) ApplyBlind(opponent, t, op.dur > 0 ? op.dur : 1);
                    else TutorFirstSpell(player, opponent);
                }
                return true;
            }
            if (k == "tr_ma_818_rift_lightning_lance")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, player.spellsPlayedThisTurn >= 1 ? (op.v2 > 0 ? op.v2 : 13) : (op.v1 > 0 ? op.v1 : 9), u);
                    if (t.IsAlive) ApplySkillLock(opponent, t, op.dur > 0 ? op.dur : 1);
                }
                return true;
            }
            if (k == "tr_ma_910_winter_tome_tutor")
            {
                TutorFirstSpell(player, opponent);
                var cands = SortStrongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                for (int i = 0; i < Mathf.Min(2, cands.Count); i++) ApplyWeaken(opponent, cands[i], op.v1 > 0 ? op.v1 : 3, op.dur > 0 ? op.dur : 2);
                return true;
            }
            if (k == "tr_ma_910_runic_glacier_burst")
            {
                var surv = new List<MonsterInstance>();
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 8, u); if (top2[i].IsAlive) surv.Add(top2[i]); }
                var st = Strongest(surv.FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyFreeze(opponent, st, op.dur > 0 ? op.dur : 1);
                return true;
            }
            if (k == "tr_ma_1048_archmage_tectonic_seal")
            {
                var top2 = SortStrongest(Living(opponent));
                for (int i = 0; i < Mathf.Min(2, top2.Count); i++) { DamageUnit(opponent, player, top2[i], op.v1 > 0 ? op.v1 : 8, u); if (top2[i].IsAlive) ApplyRoot(opponent, top2[i], op.dur > 0 ? op.dur : 1); }
                ApplyTempDef(u, op.v2 > 0 ? op.v2 : 5);
                return true;
            }
            if (k == "tr_ma_1308_spectral_gale_push")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, op.v1 > 0 ? op.v1 : 7, u);
                    bool pushed = t.IsAlive && PushAdjLeftFirst(opponent, player, t);
                    if (!pushed && u.IsAlive) { ApplyTempDef(u, op.v2 > 0 ? op.v2 : 5); u.monTempEv = Mathf.Max(u.monTempEv, op.ev > 0 ? op.ev : 20); }
                }
                return true;
            }
            if (k == "tr_ma_1308_lich_tempest_ward")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 7, u);
                foreach (var mg in LivingMages(player, u)) ApplyTempDef(mg, op.v2 > 0 ? op.v2 : 4);
                return true;
            }
            if (k == "tr_ma_953_temporal_blizzard_stop")
            {
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 6, u);
                var st = Strongest(Living(opponent).FindAll(e => !IsUnitStatusImmune(opponent, e)));
                if (st != null) ApplyFreeze(opponent, st, op.dur > 0 ? op.dur : 1);
                if (opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 1);
                return true;
            }
            if (k == "tr_ma_1148_royal_spell_theft")
            {
                if (!CopyEnemySpell(player, opponent, "grave_then_deck", 5, false, op.disc > 0 ? op.disc : 1))
                {
                    var st = Strongest(Living(opponent));
                    if (st != null) { DamageUnit(opponent, player, st, op.v1 > 0 ? op.v1 : 10, u); if (st.IsAlive) ApplyVulnerable(opponent, st, 1); }
                }
                return true;
            }
            if (k == "tr_ma_1148_conclave_shadow_exec")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    DamageUnit(opponent, player, t, HasAnyDebuff(t) ? (op.v2 > 0 ? op.v2 : 16) : (op.v1 > 0 ? op.v1 : 12), u);
                    if (!t.IsAlive)
                    {
                        if (u.IsAlive) { u.stealthGranted = true; u.stealthTurns = Mathf.Max(u.stealthTurns, 2); }
                        opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                    }
                }
                return true;
            }
            if (k == "tr_ma_1330_archmage_gale_tutor")
            {
                TutorFirstSpell(player, opponent);
                var st = Strongest(Living(opponent));
                if (st != null) PushAdjLeftFirst(opponent, player, st);
                return true;
            }
            if (k == "tr_ma_1330_celestial_spell_reclaim")
            {
                if (!u.monOnceMatch.Contains(k) && ReclaimGraveSpell(player, 5, false))
                {
                    u.monOnceMatch.Add(k);
                    player.currentMana = Mathf.Min(10, player.currentMana + (op.mana > 0 ? op.mana : 2));
                }
                return true;
            }
            if (k == "tr_ma_661_arcane_tsunami_draw")
            {
                var t = PickEnemy(opponent, explicitTargetSlot);
                if (t != null)
                {
                    int d = (op.v1 > 0 ? op.v1 : 9) + Mathf.Min(op.cap > 0 ? op.cap : 6, player.hand != null ? player.hand.Count : 0);
                    DamageUnit(opponent, player, t, d, u);
                    if (!t.IsAlive) player.currentMana = Mathf.Min(10, player.currentMana + (op.mana > 0 ? op.mana : 2));
                }
                return true;
            }
            if (k == "tr_ma_661_grand_archive_deluge")
            {
                var cands = Living(opponent).FindAll(e => !e.IsBarrier && e.rootedTurns <= 0 && (e.data != null ? e.data.tier_num : 1) <= 4);
                cands.Sort((a, b) => { int c = (a.data != null ? a.data.tier_num : 1).CompareTo(b.data != null ? b.data.tier_num : 1); if (c != 0) return c; c = (a.baseAtk + a.currentDef).CompareTo(b.baseAtk + b.currentDef); return c != 0 ? c : (a.data != null ? a.data.id : 0).CompareTo(b.data != null ? b.data.id : 0); });
                bool bounced = cands.Count > 0 && BounceEnemy(player, opponent, cands[0]);
                if (!bounced && opponent != null) opponent.lockedManaNext = Mathf.Min(3, opponent.lockedManaNext + 2);
                foreach (var eu in Living(opponent)) DamageUnit(opponent, player, eu, op.v1 > 0 ? op.v1 : 10, u);
                opponent?.TakeLeaderDamage(op.face > 0 ? op.face : 5);
                return true;
            }
            return false;
        }
    }
}
