using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;
using MonsterCardGame.UI;
using MonsterCardGame.Utils;

namespace MonsterCardGame.Core
{
    public class CombatSystem : MonoBehaviour
    {
        public static CombatSystem Instance { get; private set; }

        private void Awake()
        {
            if (Instance == null) Instance = this;
            else Destroy(gameObject);
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        #region Passives & Active Skills Engine (Synced 100% with Simulator)

        /// <summary>
        /// Single source of truth for UI/VFX evasion visibility (SlotView wind VFX + Inspector badge).
        /// Mirrors EVERY evasion source rolled in ExecuteSingleAttack (passives, bonus/temp evasion,
        /// evasionTurns, Evade 1 charges, Evo/Barrier/Monster/Tribe auras, Leader, Covenant, Air/Sand Env)
        /// without mutating any combat state.
        /// </summary>
        public static int GetEffectiveDisplayEvasionPct(
            PlayerState owner,
            int slotIdx,
            MonsterInstance u,
            EnvironmentCardData activeEnv,
            out bool hasGuaranteedEvadeCharge)
        {
            hasGuaranteedEvadeCharge = false;
            if (u == null || !u.IsAlive) return 0;

            if (u.trHyEvadeCharges > 0 || u.trAbEvadeCharges > 0)
                hasGuaranteedEvadeCharge = true;

            int pct = Mathf.Max(u.bonusEvasionPct, u.evasionTurns > 0 ? 50 : 0);

            if (owner != null)
            {
                pct += EvoMechanicsEngine.PeekExtraEvasion(owner, u);
                pct += BarrierMechanicsEngine.GetEvasionBonus(owner, u);
                pct += MonsterMechanicsEngine.GetEvasionBonus(owner, u);

                float spiritEv = CommanderSpiritEffects.GetCombatEvasionChance(owner, slotIdx, u);
                if (spiritEv > 0f) pct += Mathf.RoundToInt(spiritEv * 100f);

                float covEv = V2CardMechanicsEngine.GetCovenantEvasionChance(owner);
                if (covEv > 0f) pct += Mathf.RoundToInt(covEv * 100f);
            }

            bool notSilenced = u.silencedTurns <= 0;
            if (notSilenced)
            {
                if (V2CardMechanicsEngine.UnitHasPassiveKind(u, "evasion") ||
                    V2CardMechanicsEngine.UnitHasPassiveKind(u, "taunt_evasion") ||
                    u.HasPassiveSubstr("Evasion") != null)
                {
                    pct = Mathf.Max(pct, 25);
                }
                if (u.HasPassiveSubstr("Skyborne Agility") != null &&
                    (slotIdx == 0 || slotIdx == 1 || slotIdx == 4 || slotIdx == 5))
                    pct = Mathf.Max(pct, 25);
                if (u.HasPassiveSubstr("Mystic Intuition") != null || u.HasPassiveSubstr("Mystic Reflex") != null)
                    pct = Mathf.Max(pct, 25);
                if (u.HasPassiveSubstr("Phase Shift") != null)
                    pct = Mathf.Max(pct, 30);
                if (u.HasPassiveSubstr("Ethereal Body") != null)
                    pct = Mathf.Max(pct, 35);
            }

            if (activeEnv != null && u.data != null && !u.IsBarrier)
            {
                int lvlIdx = Mathf.Clamp(activeEnv.level - 1, 0, 2);
                if (IsEnvElement(activeEnv, "Air") && EnvironmentCardData.AreSameElement(u.data.element, "Air"))
                    pct += new[] { 6, 12, 18 }[lvlIdx];
                else if (IsEnvElement(activeEnv, "Sand") && EnvironmentCardData.AreSameElement(u.data.element, "Sand"))
                    pct += new[] { 5, 10, 15 }[lvlIdx];
            }

            return Mathf.Clamp(pct, 0, 65);
        }

        private static bool IsEnvElement(EnvironmentCardData env, string elem)
        {
            return env != null && (EnvironmentCardData.AreSameElement(env.buffedElement, elem) || EnvironmentCardData.AreSameElement(env.element, elem));
        }

        private static MonsterData CreateTokenData(int id, string element, string tribe, string role, int tier, int cost, int atk, int def, string passiveLine, string desc)
        {
            return new MonsterData
            {
                id = id,
                name = id.ToString(),
                element = element,
                tribe = tribe,
                role = role,
                tier_num = tier,
                cost = cost,
                atk = atk,
                def = def,
                passives = string.IsNullOrEmpty(passiveLine) ? new List<string>() : new List<string> { passiveLine },
                description = desc
            };
        }

        private static int GetLeaderDmgDealt(PlayerState victim, int dmg)
        {
            if (victim == null || dmg <= 0) return 0;
            int preHp = victim.currentHp;
            victim.TakeLeaderDamage(dmg);
            return Mathf.Max(0, preHp - victim.currentHp);
        }

        public void ApplyOnSummonPassives(PlayerState player, PlayerState opponent, int slot, MonsterInstance m)
        {
            if (m == null || opponent == null) return;

            var oppSlot = (slot >= 0 && slot < 6) ? opponent.slots[slot] : null;
            var oppM = (oppSlot != null && oppSlot.IsOccupied) ? oppSlot.currentMonster : null;
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;

            if (oppM != null && oppM.HasPassiveSubstr("Light of Truth") != null &&
                m.HasPassiveSubstr("Immunity to Light") == null && m.HasPassiveSubstr("Immunity to Electric") == null)
            {
                m.silencedTurns = Mathf.Max(m.silencedTurns, 2);
                return;
            }

            foreach (var p in m.passives)
            {
                if (p.Contains("Light of Truth") && oppM != null &&
                    oppM.HasPassiveSubstr("Immunity to Light") == null && oppM.HasPassiveSubstr("Immunity to Electric") == null)
                {
                    oppM.silencedTurns = Mathf.Max(oppM.silencedTurns, 3);
                }
                else if (p.Contains("Glacier Bulk"))
                {
                    m.AddBonusDef(7);
                }
                else if (p.Contains("Electromagnetic Shield"))
                {
                    m.bubbleShield = true;
                    m.AddBonusDef(4);
                }
                else if (p.Contains("Tidal Mending"))
                {
                    player.HealLeader(3, opponent);
                }
                else if (p.Contains("Battery Pulse"))
                {
                    player.currentMana += 1;
                }
                else if (p.Contains("Bedrock Anchor"))
                {
                    player.shield += 5;
                }
                else if (p.Contains("Dusk Drain"))
                {
                    int dealtDd = GetLeaderDmgDealt(opponent, 3);
                    if (dealtDd > 0) player.HealLeader(dealtDd, opponent);
                }
                else if (p.Contains("Spark Hex") && oppM != null && oppM.IsAlive)
                {
                    DealSpellOrSkillDamage(slot, oppM, 4, m, opponent, player, false, true);
                }
                else if (p.Contains("Updraft Guard"))
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                        {
                            m.AddBonusDef(4);
                            break;
                        }
                    }
                }
                else if (p.Contains("Gale Step"))
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                            player.slots[adj].currentMonster.bonusAtk += 2;
                    }
                }
                else if (p.Contains("Leaf Blessing"))
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                            player.slots[adj].currentMonster.HealDefense(3);
                    }
                }
                else if (p.Contains("Radiant Banner"))
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                        {
                            player.slots[adj].currentMonster.bonusAtk += 1;
                            player.slots[adj].currentMonster.AddBonusDef(2);
                        }
                    }
                }
                else if (p.Contains("Celestial Grace"))
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                        {
                            var al = player.slots[adj].currentMonster;
                            al.AddBonusDef(4);
                            if (al.burnDmg > 0) al.burnDmg = 0;
                            else if (al.poisonDmg > 0) al.poisonDmg = 0;
                            else if (al.weakenedTurns > 0) al.weakenedTurns = 0;
                            else if (al.frozenTurns > 0) al.frozenTurns = 0;
                            else if (al.silencedTurns > 0) al.silencedTurns = 0;
                        }
                    }
                }
                else if (p.Contains("Granite Armor") && (slot == 2 || slot == 3))
                {
                    m.AddBonusDef(m.baseDef);
                }
                else if (p.Contains("Ice Structure") && (slot == 2 || slot == 3))
                {
                    m.AddBonusDef(5);
                }
                else if (p.Contains("Pure Radiance") && (slot == 2 || slot == 3))
                {
                    m.bonusAtk += 3;
                    m.AddBonusDef(3);
                }
                else if (p.Contains("Flank Strike") && (slot == 0 || slot == 1 || slot == 4 || slot == 5))
                {
                    m.bonusAtk += 5;
                }
                else if (p.Contains("Swift Speed") && (slot == 0 || slot == 1 || slot == 4 || slot == 5))
                {
                    m.bonusAtk += 5;
                }
                else if (p.Contains("Quick Charge"))
                {
                    m.bonusAtk += 4;
                    m.canAttack = true;
                }
                else if (p.Contains("Valkyrie Charge"))
                {
                    m.bonusAtk += 4;
                }
                else if (p.Contains("Fire Blaze"))
                {
                    int boosted = 0;
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied)
                        {
                            player.slots[adj].currentMonster.bonusAtk += 3;
                            boosted++;
                        }
                    }
                    if (boosted == 0) m.bonusAtk += 3;
                }
                else if (p.Contains("High Tide"))
                {
                    foreach (var s in player.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster.data.element == "Water")
                            s.currentMonster.AddBonusDef(4);
                    }
                }
                else if (p.Contains("Ocean Protection"))
                {
                    MonsterInstance target = null;
                    int minDef = int.MaxValue;
                    for (int i = 0; i < 6; i++)
                    {
                        if (i != slot && player.slots[i] != null && player.slots[i].IsOccupied && player.slots[i].currentMonster.currentDef < minDef)
                        {
                            minDef = player.slots[i].currentMonster.currentDef;
                            target = player.slots[i].currentMonster;
                        }
                    }
                    if (target != null) target.AddBonusDef(15);
                    else m.AddBonusDef(10);
                }
                else if (p.Contains("War Fusion"))
                {
                    int adjAllies = 0;
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied && player.slots[adj].currentMonster.IsAlive)
                            adjAllies++;
                    }
                    m.bonusAtk += adjAllies * 3;
                }
                else if (p.Contains("Chitin Swarm"))
                {
                    int otherInsects = 0;
                    for (int i = 0; i < 6; i++)
                    {
                        if (i != slot && player.slots[i] != null && player.slots[i].IsOccupied &&
                            player.slots[i].currentMonster.IsAlive && player.slots[i].currentMonster.data.tribe == "Insects")
                        {
                            otherInsects++;
                        }
                    }
                    if (otherInsects > 0) m.AddBonusDef(otherInsects * 3);
                }
                else if (p.Contains("Sylvan Bloom"))
                {
                    int spawnSlot = -1;
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if ((adj == 0 || adj == 1 || adj == 4 || adj == 5) && player.slots[adj] != null && !player.slots[adj].IsOccupied)
                        {
                            spawnSlot = adj;
                            break;
                        }
                    }
                    if (spawnSlot == -1)
                    {
                        foreach (int ws in new[] { 0, 1, 4, 5 })
                        {
                            if (player.slots[ws] != null && !player.slots[ws].IsOccupied)
                            {
                                spawnSlot = ws;
                                break;
                            }
                        }
                    }
                    if (spawnSlot != -1)
                    {
                        int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                        var sapling = CreateTokenData(9997, "Nature", "Beasts", "Defender", 1, 1, 4, 12, "", "Summoned Sapling Sprout.");
                        var tok = new MonsterInstance(sapling, turn);
                        tok.canAttack = false;
                        player.slots[spawnSlot].PlaceMonster(tok);
                        bool isHuman = GameManager.Instance != null && player == GameManager.Instance.humanPlayer;
                        SpawnSlotStatusVfx(isHuman, spawnSlot, "🌱 SAPLING!", MonsterArtLoader.GetElementColor("Nature"));
                    }
                }
                else if (p.Contains("Nourishing Roots"))
                {
                    player.power += 1;
                }
                else if (p.Contains("Black Nightmare"))
                {
                    if (opponent.hand.Count > 0)
                    {
                        int lastIdx = opponent.hand.Count - 1;
                        var sac = opponent.hand[lastIdx];
                        opponent.hand.RemoveAt(lastIdx);
                        if (sac != null && sac.id < 9000) opponent.graveyard.Add(sac);
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(12);
                    }
                }
                else if (p.Contains("Tidal Bounce") && oppM != null && (oppM.baseAtk + oppM.bonusAtk) < 10)
                {
                    if (!oppM.HasEarthSteadfastness(activeEnv) && oppM.HasPassiveSubstr("Nimble Agility") == null && oppM.HasPassiveSubstr("Immunity to Air") == null)
                    {
                        if (oppM.data != null && oppM.data.id < 9000)
                            opponent.AddCardToHandWithBurnLimit(oppM.data);
                        oppSlot.ClearSlot();
                    }
                }
            }
        }

        public void TriggerStartOfTurnPassives(PlayerState player, PlayerState opponent)
        {
            player.freeSkillManaZero = false;
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
            int lvlIdx = activeEnv != null ? Mathf.Clamp(activeEnv.level - 1, 0, 2) : 0;
            int currentTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

            V2CardMechanicsEngine.ApplyCovenantPreTurnCleanse(player);

            // Pure-Positive Environment Start-of-Turn Rule:
            // ONLY Nature Arena grants +3/+6/+10 permanent DEF growth at start of owner's turn to alive Nature monsters ONLY!
            bool natureArenaActive = IsEnvElement(activeEnv, "Nature");
            int natureGrowth = natureArenaActive ? new[] { 4, 8, 12 }[lvlIdx] : 0;

            for (int slot = 0; slot < 6; slot++)
            {
                var pSlot = player.slots[slot];
                if (pSlot == null || !pSlot.IsOccupied) continue;
                var m = pSlot.currentMonster;

                if (natureArenaActive && m.IsAlive && m.data != null &&
                    EnvironmentCardData.AreSameElement(m.data.element, "Nature"))
                {
                    m.AddBonusDef(natureGrowth);
                    int covCap = V2CardMechanicsEngine.GetUnitCovenantDefCap(m);
                    if (covCap > 0)
                    {
                        m.baseDef = Mathf.Min(m.baseDef, covCap);
                        m.currentDef = Mathf.Min(m.currentDef, covCap);
                    }
                }

                if (m.statusImmune)
                {
                    m.burnDmg = 0;
                    m.burnTurns = 0;
                    m.poisonDmg = 0;
                    m.bleedDmg = 0;
                    m.bleedTurns = 0;
                    m.contagionTurns = 0;
                    m.frozenTurns = 0;
                    m.silencedTurns = 0;
                    m.weakenedTurns = 0;
                    m.rootedTurns = 0;
                    m.shiftingCurseDmg = 0;
                }

                if (m.burnDmg > 0)
                {
                    if (m.HasPassiveSubstr("Moisture Shield") != null || m.HasPassiveSubstr("Immunity to Fire") != null ||
                        m.HasPassiveSubstr("Water Resilience") != null || V2CardMechanicsEngine.IsUnitImmuneToBurnFreeze(player, m))
                    {
                        m.burnDmg = 0;
                        m.burnTurns = 0;
                    }
                    else
                    {
                        var burnerOpp = GameManager.Instance != null ? (player == GameManager.Instance.humanPlayer ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer) : null;
                        int burnDmg = 6 + V2CardMechanicsEngine.GetOpponentLeaderBurnBonus(player) + MonsterMechanicsEngine.GetBurnTickBonus(burnerOpp);
                        m.currentDef -= burnDmg;
                        V2CardMechanicsEngine.OnEnemyDotTickCovenantHooks(player, m, burnDmg);
                        if (burnDmg > 0) MonsterMechanicsEngine.OnBurnTick(burnerOpp);
                        if (m.burnTurns > 0)
                        {
                            m.burnTurns--;
                            if (m.burnTurns <= 0) m.burnDmg = 0;
                        }
                    }
                }

                if (m.poisonDmg > 0)
                {
                    if (m.HasPassiveSubstr("Immunity to Poison") != null || V2CardMechanicsEngine.IsUnitImmuneToPoisonBleed(player, m))
                        m.poisonDmg = 0;
                    else
                    {
                        var poisOpp = GameManager.Instance != null ? (player == GameManager.Instance.humanPlayer ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer) : null;
                        int poisonTick = 3 + V2CardMechanicsEngine.GetOpponentLeaderPoisonBonus(player) + MonsterMechanicsEngine.GetPoisonTickBonus(poisOpp);
                        m.currentDef -= poisonTick;
                        V2CardMechanicsEngine.OnEnemyTookPoisonOrBleedDamage(player);
                        V2CardMechanicsEngine.OnEnemyDotTickCovenantHooks(player, m, poisonTick);
                    }
                }
                if (m.bleedDmg > 0 && V2CardMechanicsEngine.IsUnitImmuneToPoisonBleed(player, m))
                {
                    m.bleedDmg = 0;
                    m.bleedTurns = 0;
                }

                if (m.contagionTurns > 0 && !m.IsBarrier)
                {
                    m.currentDef -= 2;
                    V2CardMechanicsEngine.OnEnemyDotTickCovenantHooks(player, m, 2);
                    if (m.IsAlive && player.slots != null)
                    {
                        int infCnt = 0;
                        for (int ci = 0; ci < player.slots.Length; ci++)
                            if (player.slots[ci]?.currentMonster != null && player.slots[ci].currentMonster.contagionTurns > 0) infCnt++;
                        if (infCnt < 6)
                        {
                            int myIdx = System.Array.FindIndex(player.slots, s => s != null && s.currentMonster == m);
                            if (myIdx >= 0)
                            {
                                int[] adjArr = new int[] { myIdx - 1, myIdx + 1 };
                                foreach (int adj in adjArr)
                                {
                                    if (adj >= 0 && adj < player.slots.Length && player.slots[adj]?.currentMonster != null)
                                    {
                                        var am = player.slots[adj].currentMonster;
                                        if (am.IsAlive && !am.IsBarrier && am.contagionTurns <= 0)
                                        {
                                            am.contagionTurns = 4;
                                            break;
                                        }
                                    }
                                }
                            }
                        }
                        m.contagionTurns--;
                    }
                }

                if (m.frozenTurns > 0 && V2CardMechanicsEngine.IsUnitImmuneToBurnFreeze(player, m))
                {
                    m.frozenTurns = 0;
                }
                if (m.bleedTurns > 0)
                {
                    m.bleedTurns--;
                    if (m.bleedTurns <= 0) m.bleedDmg = 0;
                }

                if (m.shiftingCurseDmg > 0)
                {
                    m.currentDef -= m.shiftingCurseDmg;
                }

                // Spy Infiltrator planted on board deals start-of-turn sabotage damage & diversified effect to adjacent allies
                if (m.spyParasiteDmg > 0 && player.slots != null)
                {
                    string sfx = string.IsNullOrEmpty(m.spyParasiteEffect)
                        ? (m.spyParasitePoison ? "poison" : "none")
                        : m.spyParasiteEffect.ToLowerInvariant();
                    MonsterInstance freezePick = null;
                    int freezeBestAtk = -1;

                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj < 0 || adj >= player.slots.Length) continue;
                        var adjSlot = player.slots[adj];
                        if (adjSlot == null || !adjSlot.IsOccupied || adjSlot.currentMonster == null || !adjSlot.currentMonster.IsAlive) continue;
                        var adjM = adjSlot.currentMonster;
                        if (adjM.spyParasiteDmg > 0) continue;

                        adjM.currentDef -= m.spyParasiteDmg;

                        if (adjM.IsAlive && !adjM.statusImmune)
                        {
                            if (sfx == "poison" && adjM.HasPassiveSubstr("Immunity to Poison") == null)
                            {
                                adjM.poisonDmg += Mathf.Max(2, (m.spyParasiteDmg / 2) + 1);
                            }
                            else if (sfx == "burn" && adjM.HasPassiveSubstr("Immunity to Fire") == null && adjM.HasPassiveSubstr("Immunity to Burn") == null)
                            {
                                adjM.burnDmg += Mathf.Max(2, m.spyParasiteDmg / 2);
                            }
                            else if (sfx == "bleed" && !adjM.IsBarrier)
                            {
                                adjM.bleedDmg = 5;
                                adjM.bleedTurns = Mathf.Max(adjM.bleedTurns, 3);
                            }
                            else if (sfx == "weaken")
                            {
                                adjM.bonusAtk = Mathf.Max(-adjM.baseAtk + 1, adjM.bonusAtk - 2);
                            }
                            else if (sfx == "freeze" && adjM.frozenTurns <= 0 && adjM.HasPassiveSubstr("Immunity to Ice") == null)
                            {
                                int effA = Mathf.Max(0, adjM.baseAtk + adjM.bonusAtk);
                                if (effA > freezeBestAtk)
                                {
                                    freezeBestAtk = effA;
                                    freezePick = adjM;
                                }
                            }
                        }

                        if (!adjM.IsAlive && !TrySalvationSave(player, adj, adjM))
                        {
                            HandleMonsterDeath(player, opponent, adj, adjM, m);
                        }
                    }

                    if (sfx == "freeze" && freezePick != null && freezePick.IsAlive)
                    {
                        freezePick.frozenTurns = Mathf.Max(freezePick.frozenTurns, 1);
                    }
                }

                if (!m.IsAlive)
                {
                    if (!TrySalvationSave(player, slot, m))
                    {
                        HandleMonsterDeath(player, opponent, slot, m, null);
                    }
                    continue;
                }

                // V4.3 Reform #12 (Turn vs Full Round Rule):
                // Enemy debuffs (Frozen, Silenced, Rooted, Weakened, Disarmed, SkillLock) MUST remain active
                // throughout the affected owner's ENTIRE turn and only tick down at EndTurn (ApplyTurnEndV2Rules)!
                if (m.frozenTurns > 0)
                {
                    if (m.HasPassiveSubstr("Immunity to Ice") != null)
                        m.frozenTurns = 0;
                    else
                        m.canAttack = false;
                }

                if (m.silencedTurns > 0 && m.HasPassiveSubstr("Immunity to Electric") != null)
                {
                    m.silencedTurns = 0;
                }

                var oppSlot = opponent.slots[slot];
                var oppM = (oppSlot != null && oppSlot.IsOccupied) ? oppSlot.currentMonster : null;

                if (m.silencedTurns <= 0)
                {
                    bool dotsBanned = V2CardMechanicsEngine.IsSelfDotsBanned(player);
                    foreach (var p in m.passives)
                    {
                        if (!dotsBanned && p.Contains("Self-Ignition") && oppM != null && oppM.HasPassiveSubstr("Immunity to Fire") == null)
                        {
                            oppM.burnDmg = Mathf.Max(oppM.burnDmg, 3);
                            oppM.currentDef -= 3;
                        }
                        else if (!dotsBanned && p.Contains("Blazing Fire") && oppM != null && oppM.HasPassiveSubstr("Immunity to Fire") == null)
                        {
                            oppM.burnDmg = Mathf.Max(oppM.burnDmg, 8);
                            oppM.currentDef -= 8;
                        }
                        else if (p.Contains("Light Chill") && oppM != null && oppM.HasPassiveSubstr("Immunity to Ice") == null)
                        {
                            oppM.currentDef -= 1;
                        }
                        else if (!dotsBanned && p.Contains("Slow Poison") && oppM != null && oppM.HasPassiveSubstr("Immunity to Poison") == null)
                        {
                            oppM.poisonDmg = Mathf.Max(oppM.poisonDmg, 6);
                            oppM.currentDef -= 6;
                        }
                        else if (p.Contains("Spectral Presence") && oppM != null && oppM.HasPassiveSubstr("Sacred Light Ward") == null)
                        {
                            oppM.weakenedTurns = Mathf.Max(oppM.weakenedTurns, 1);
                        }
                        else if (p.Contains("Chitin Plating"))
                        {
                            m.HealDefense(3);
                        }
                        else if (p.Contains("Vital Regeneration"))
                        {
                            m.HealDefense(4);
                        }
                        else if (p.Contains("Water Resilience"))
                        {
                            m.burnDmg = 0;
                            m.HealDefense(5);
                        }
                        else if (p.Contains("Soothing Current"))
                        {
                            player.HealLeader(5, opponent);
                            m.HealDefense(2);
                        }
                        else if (p.Contains("Holy Aura"))
                        {
                            player.HealLeader(4, opponent);
                            player.shield += 2;
                        }
                        else if (p.Contains("Dawn Buckler"))
                        {
                            player.HealLeader(2, opponent);
                        }
                        else if (p.Contains("Gushing Waterfall"))
                        {
                            foreach (var s in player.slots)
                            {
                                if (s != null && s.IsOccupied)
                                {
                                    s.currentMonster.burnDmg = 0;
                                    s.currentMonster.poisonDmg = 0;
                                    s.currentMonster.frozenTurns = 0;
                                    s.currentMonster.weakenedTurns = 0;
                                }
                            }
                        }
                        else if (p.Contains("Supercharge"))
                        {
                            player.currentMana += 1;
                        }
                        else if (p.Contains("Booster Engine"))
                        {
                            m.bonusAtk += 3;
                        }
                        else if (p.Contains("Molten Anvil"))
                        {
                            foreach (var s in player.slots)
                            {
                                if (s != null && s.IsOccupied && s.currentMonster.IsAlive && s.currentMonster.data.tribe == "Abyssals")
                                    s.currentMonster.HealDefense(3);
                            }
                        }
                        else if (p.Contains("Tidal Vortex Aura"))
                        {
                            foreach (int adj in new[] { slot - 1, slot + 1 })
                            {
                                if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied && player.slots[adj].currentMonster.IsAlive)
                                    player.slots[adj].currentMonster.HealDefense(4);
                            }
                        }
                        else if (p.Contains("Verdant Canopy"))
                        {
                            foreach (int adj in new[] { slot - 1, slot + 1 })
                            {
                                if (adj >= 0 && adj < 6 && player.slots[adj] != null && player.slots[adj].IsOccupied && player.slots[adj].currentMonster.IsAlive)
                                    player.slots[adj].currentMonster.HealDefense(3);
                            }
                        }
                        else if (p.Contains("Tailwind Gust"))
                        {
                            foreach (int ws in new[] { 0, 1, 4, 5 })
                            {
                                if (player.slots[ws] != null && player.slots[ws].IsOccupied)
                                    player.slots[ws].currentMonster.doubleStrike = true;
                            }
                        }
                    }
                }

                if (oppM != null && !oppM.IsAlive)
                {
                    HandleMonsterDeath(opponent, player, slot, oppM, m);
                }
            }

            CommanderSpiritEffects.OnStartOfTurn(player, opponent);
        }

        public bool TrySalvationSave(PlayerState owner, int slot, MonsterInstance m)
        {
            if (m == null) return false;
            if (!m.salvationUsed && m.HasPassiveSubstr("Shield of Salvation") != null)
            {
                m.salvationUsed = true;
                m.currentDef = 10;
                return true;
            }
            foreach (int adj in new[] { slot - 1, slot + 1 })
            {
                if (adj >= 0 && adj < 6 && owner.slots[adj] != null && owner.slots[adj].IsOccupied)
                {
                    var ally = owner.slots[adj].currentMonster;
                    if (!ally.salvationUsed && ally.HasPassiveSubstr("Shield of Salvation") != null && ally.currentDef > 12)
                    {
                        ally.salvationUsed = true;
                        ally.currentDef -= 10;
                        m.currentDef = 10;
                        return true;
                    }
                }
            }
            return false;
        }

        public bool HandleMonsterDeath(PlayerState owner, PlayerState killerOwner, int slot, MonsterInstance deadM, MonsterInstance killerM)
        {
            if (deadM == null) return false;
            if (deadM.fullRebirth1x && !deadM.isSummonedSpawn && deadM.data != null)
            {
                deadM.fullRebirth1x = false;
                deadM.baseAtk = deadM.data.atk;
                deadM.bonusAtk = 0;
                deadM.baseDef = Mathf.Max(1, deadM.data.def);
                deadM.currentDef = deadM.baseDef;
                deadM.CleanseAllDebuffs();
                return false;
            }
            if (TrySalvationSave(owner, slot, deadM)) return false;
            if (deadM.deathLegacyBuff > 0 && owner != null && owner.slots != null)
            {
                int dlV = deadM.deathLegacyBuff;
                deadM.deathLegacyBuff = 0;
                MonsterInstance topAl = null;
                foreach (var s in owner.slots)
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != deadM && s.currentMonster.IsAlive)
                    {
                        int ca = s.currentMonster.data != null ? s.currentMonster.data.cost : 0;
                        int cb = topAl != null && topAl.data != null ? topAl.data.cost : -1;
                        if (topAl == null || ca > cb || (ca == cb && (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) > (topAl.baseAtk + topAl.bonusAtk + topAl.currentDef)))
                            topAl = s.currentMonster;
                    }
                if (topAl != null) topAl.ApplyPermBuff(topAl.IsBarrier ? 0 : dlV, dlV);
            }
            // Removed mechanic (Vengeful Curse): disabled per locked Charter Law #26
            deadM.vengefulCurseDmg = 0;
            var curActive = GameManager.Instance != null ? GameManager.Instance.ActivePlayer : null;
            if (curActive != null && curActive.deathManaTurnRem > 0)
            {
                curActive.deathManaTurnRem--;
                curActive.currentMana++;
            }

            BattleUIManager.Instance?.PlayMonsterDeathEffect(owner, slot, deadM);
            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardDeath(deadM.data != null && deadM.data.is_barrier);

            if (slot >= 0 && slot < 6 && owner.slots[slot] != null && owner.slots[slot].currentMonster == deadM)
            {
                // V4.2 HS-20A: Fire self_died_hs BEFORE ClearSlot so deadM.currentSlot is preserved for lane-lock!
                if (deadM.hiddenStanceMode == 1 && (deadM.hiddenStanceId == 20 || deadM.hiddenStanceId == 103 || deadM.hiddenStanceId == 105 || deadM.hiddenStanceId == 130) && killerOwner != null && killerOwner != owner)
                {
                    V2CardMechanicsEngine.TryTriggerHiddenStances(owner, killerOwner, "self_died_hs", deadUnit: deadM);
                }
                owner.slots[slot].ClearSlot();
                if (deadM.freezeLockSlot && owner.laneLockedTurns != null && slot < owner.laneLockedTurns.Length)
                {
                    owner.laneLockedTurns[slot] = Mathf.Max(owner.laneLockedTurns[slot], 1);
                }
            }
            V2CardMechanicsEngine.OnMonsterDiedWorldCovenant(owner, deadM);
            // V4.2 Mythic Evolution Passive: kill_chain_explode
            if (killerM != null && killerM.IsAlive && killerM.silencedTurns <= 0 && killerM.killChainDmg > 0 && killerOwner != null && killerOwner != owner)
            {
                int kcDmg = killerM.killChainDmg;
                owner.TakeLeaderDamage(kcDmg);
                if (owner.slots != null)
                {
                    foreach (int adj in new[] { slot - 1, slot + 1 })
                    {
                        if (adj >= 0 && adj < 6 && owner.slots[adj] != null && owner.slots[adj].IsOccupied &&
                            owner.slots[adj].currentMonster != null && owner.slots[adj].currentMonster.IsAlive)
                        {
                            var adjM = owner.slots[adj].currentMonster;
                            adjM.TakeDamage(kcDmg);
                            if (!adjM.IsAlive) HandleMonsterDeath(owner, killerOwner, adj, adjM, killerM);
                        }
                    }
                }
            }
            // V4.2 Hidden Stance death hooks: HS-06A/10A (ally_died), HS-10B (enemy_died)
            if (GameManager.Instance != null && owner != null)
            {
                var oppDeath = (owner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                bool isOwnersTurn = (owner == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                    (owner == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                if (!isOwnersTurn && oppDeath != null)
                {
                    owner.hsAllyDiedOppTurn = true;
                    V2CardMechanicsEngine.TryTriggerHiddenStances(owner, oppDeath, "ally_died", deadUnit: deadM, attackerUnit: killerM);
                }
                else if (isOwnersTurn && oppDeath != null)
                {
                    V2CardMechanicsEngine.TryTriggerHiddenStances(oppDeath, owner, "enemy_died", deadUnit: deadM);
                }
            }
            if (deadM.data != null && deadM.data.id < 9000 && !deadM.isSummonedSpawn)
            {
                // Law #43: temporarily Mind-Controlled unit returns to its original owner's graveyard on death
                var graveOwner = deadM.tempMindControlReturnOwner != null ? deadM.tempMindControlReturnOwner : owner;
                bool returnToHand = deadM.silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(deadM, "death_return_to_hand");
                if (returnToHand && graveOwner.hand.Count < graveOwner.maxHandSize)
                {
                    graveOwner.hand.Add(deadM.data);
                }
                else
                {
                    graveOwner.graveyard.Add(deadM.data);
                    graveOwner.RecordMonsterDeath(deadM.data.id, GameManager.Instance != null ? GameManager.Instance.currentTurn : 1);
                }
            }

            // Removed mechanic (Shifting Curse): disabled per locked Charter Law #26
            deadM.shiftingCurseDmg = 0;

            // V4.3 Fate Link: allied death kills linked opposing monster
            if (deadM.fateLinkSlot >= 0)
            {
                int flIdx = deadM.fateLinkSlot;
                deadM.fateLinkSlot = -1;
                var oppPlayer = killerOwner;
                if (oppPlayer == null && GameManager.Instance != null)
                    oppPlayer = (owner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                if (oppPlayer != null && oppPlayer.slots != null && flIdx >= 0 && flIdx < oppPlayer.slots.Length)
                {
                    var lSlot = oppPlayer.slots[flIdx];
                    if (lSlot != null && lSlot.IsOccupied && lSlot.currentMonster != null && lSlot.currentMonster.IsAlive)
                    {
                        var lMon = lSlot.currentMonster;
                        lMon.fateLinkSlot = -1;
                        lMon.currentDef = 0;
                        HandleMonsterDeath(oppPlayer, owner, flIdx, lMon, deadM);
                    }
                }
            }

            if (deadM.silencedTurns <= 0)
            {
                V2CardMechanicsEngine.ApplyV2LastBreath(owner, killerOwner, deadM, slot);
                foreach (var p in deadM.passives)
                {
                    if (p.Contains("Shadow Chitin"))
                    {
                        if (slot >= 0 && slot < 6 && killerOwner.slots[slot] != null && killerOwner.slots[slot].IsOccupied)
                        {
                            var oppS = killerOwner.slots[slot].currentMonster;
                            oppS.TakeDamage(3);
                            if (!oppS.IsAlive) HandleMonsterDeath(killerOwner, owner, slot, oppS, deadM);
                        }
                        else
                        {
                            killerOwner.TakeLeaderDamage(3);
                        }
                    }
                    else if (p.Contains("Thermal Explosion"))
                    {
                        if (slot >= 0 && slot < 6 && killerOwner.slots[slot] != null && killerOwner.slots[slot].IsOccupied)
                        {
                            var t = killerOwner.slots[slot].currentMonster;
                            t.TakeDamage(10);
                            if (!t.IsAlive) HandleMonsterDeath(killerOwner, owner, slot, t, deadM);
                        }
                        else
                        {
                            killerOwner.TakeLeaderDamage(10);
                        }
                    }
                    else if (p.Contains("Cinder Vengeance"))
                    {
                        foreach (var es in GetAliveSlots(killerOwner))
                        {
                            if (es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                            {
                                es.currentMonster.TakeDamage(6);
                                if (!es.currentMonster.IsAlive) HandleMonsterDeath(killerOwner, owner, es.slotIndex, es.currentMonster, deadM);
                            }
                        }
                    }
                    else if (p.Contains("Resurrection Ashes"))
                    {
                        owner.HealLeader(20, killerOwner);
                    }
                    else if (p.Contains("Inner Quake"))
                    {
                        killerOwner.TakeLeaderDamage(10);
                    }
                    else if (p.Contains("Curse of Doom") && killerM != null && killerM.IsAlive)
                    {
                        if (killerM.HasPassiveSubstr("Immunity to Dark") == null && killerM.HasPassiveSubstr("Sacred Light Ward") == null)
                        {
                            killerM.currentDef = 0;
                            for (int ks = 0; ks < 6; ks++)
                            {
                                if (killerOwner.slots[ks] != null && killerOwner.slots[ks].currentMonster == killerM)
                                {
                                    HandleMonsterDeath(killerOwner, owner, ks, killerM, deadM);
                                    break;
                                }
                            }
                        }
                    }
                    else if (p.Contains("Spirit Possession") && slot >= 0 && slot < 6 && killerOwner.slots[slot] != null && killerOwner.slots[slot].IsOccupied)
                    {
                        var t = killerOwner.slots[slot].currentMonster;
                        t.frozenTurns = Mathf.Max(t.frozenTurns, 2);
                        t.silencedTurns = Mathf.Max(t.silencedTurns, 2);
                        t.canAttack = false;
                    }
                    else if (p.Contains("Soul Phylactery") && !deadM.soulPhylacteryUsed && slot >= 0 && slot < 6 &&
                             owner.slots[slot] != null && !owner.slots[slot].IsOccupied)
                    {
                        int pickIdx = -1;
                        for (int gi = owner.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var g = owner.graveyard[gi];
                            if (g != null && g.cardType == CardType.Monster && (g.tribe == "Undead" || g.element == "Dark"))
                            {
                                pickIdx = gi;
                                break;
                            }
                        }
                        if (pickIdx >= 0)
                        {
                            var pick = owner.graveyard[pickIdx];
                            owner.graveyard.RemoveAt(pickIdx);
                            int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                            var rev = new MonsterInstance(pick, turn)
                            {
                                soulPhylacteryUsed = true,
                                canAttack = false
                            };
                            owner.slots[slot].PlaceMonster(rev);
                            bool ownerIsHuman = GameManager.Instance != null && owner == GameManager.Instance.humanPlayer;
                            SpawnSlotStatusVfx(ownerIsHuman, slot, "👻 PHYLACTERY!", new Color(0.75f, 0.50f, 0.95f));
                        }
                    }
                }
            }

            // Global Death Passives (Dread of the Dead, Nightmare Harvest, Dark Environment)
            foreach (var ks in GetAliveSlots(killerOwner))
            {
                if (ks.currentMonster.HasPassiveSubstr("Dread of the Dead") != null)
                {
                    ks.currentMonster.bonusAtk += 3;
                    ks.currentMonster.AddBonusDef(5);
                }
            }

            foreach (var pair in new[] { (owner, killerOwner), (killerOwner, owner) })
            {
                var poss = pair.Item1;
                var enemy = pair.Item2;
                foreach (var s in GetAliveSlots(poss))
                {
                    if (s.currentMonster.HasPassiveSubstr("Nightmare Harvest") != null)
                        enemy.TakeLeaderDamage(4);
                }
            }

            CommanderSpiritEffects.OnMonsterDied(owner, killerOwner, deadM, killerM);
            // V2.8 Evolving death & kill triggers (#1474 ally_deaths, #1488 enemy_deaths, #1479 self_kills)
            if (killerM != null && killerM.IsAlive && killerOwner != null && killerOwner != owner && killerM.isEvolving)
            {
                V2CardMechanicsEngine.AdvanceEvolution(killerOwner, owner, killerM, "self_kills", 1);
            }
            if (deadM.spyParasiteDmg <= 0)
            {
                V2CardMechanicsEngine.AdvanceBoardEvolution(owner, killerOwner, "ally_deaths", 1, exclude: deadM);
                if (killerOwner != null && killerOwner != owner)
                    V2CardMechanicsEngine.AdvanceBoardEvolution(killerOwner, owner, "enemy_deaths", 1);
                EvoMechanicsEngine.OnUnitDeath(owner, killerOwner, deadM, killerM);
            BarrierMechanicsEngine.OnUnitDeath(owner, killerOwner ?? (GameManager.Instance != null ? (owner == GameManager.Instance.humanPlayer ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer) : null), deadM, killerOwner);
            MonsterMechanicsEngine.OnUnitDeath(owner, killerOwner ?? (GameManager.Instance != null ? (owner == GameManager.Instance.humanPlayer ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer) : null), deadM, killerM);
            }
            return true;
        }

        public enum AbilityReadyState
        {
            Ready,
            NoAbility,
            NotYourTurn,
            Silenced,
            Frozen,
            AlreadyUsed,
            NotEnoughMana,
            NotEnoughPower,
            NoValidTarget
        }

        public enum AbilityTargetMode
        {
            None,
            SingleEnemy,
            SingleAlly,
            TwoEnemies,
            TwoAllies,
            EmptySlot,
            AllyToEmptySlot
        }

        private static readonly Dictionary<string, string> ElemImmunityMap = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "Ice", "Immunity to Ice" },
            { "Fire", "Immunity to Fire" },
            { "Nature", "Immunity to Poison" },
            { "Dark", "Immunity to Dark" },
            { "Earth", "Immunity to Earth" },
            { "Air", "Immunity to Air" },
            { "Water", "Immunity to Water" },
            { "Light", "Immunity to Light" },
            { "Electric", "Immunity to Electric" }
        };

        private static readonly Dictionary<string, string> ElemResistMap = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "Air", "Wind Resistance" },
            { "Ice", "Freeze Resistance" },
            { "Electric", "Electric Resistance" },
            { "Earth", "Earth Resistance" },
            { "Dark", "Dark Resistance" },
            { "Fire", "Pyroclast Ward" },
            { "Water", "Tidebreaker Ward" },
            { "Nature", "Blight Ward" },
            { "Light", "Sunlit Ward" },
            { "Arcane", "Spellbinder Ward" },
            { "Sand", "Sand Resistance" },
            { "Desert", "Desert Resistance" }
        };

        public AbilityTargetMode GetSkillTargetMode(string act, PlayerState owner = null, PlayerState opponent = null)
        {
            if (string.IsNullOrEmpty(act)) return AbilityTargetMode.None;

            // V2 Structured Active Skill targeting by formatted label
            if (act.Contains("Fortify Ally") || act.Contains("Overclock Spark") ||
                act.Contains("Windfury Blessing") || act.Contains("Tactical Recall (Ally)") ||
                act.Contains("Buff Ally"))
            {
                return AbilityTargetMode.SingleAlly;
            }
            if (act.Contains("Precision Strike") || act.Contains("Sweeping Cleave") ||
                act.Contains("Banish Recall") || act.Contains("Puppeteer Strings") ||
                act.Contains("Abyssal Devour") || act.Contains("Chain Pull Hook") ||
                act.Contains("Shifting Curse") || act.Contains("Dmg Single") ||
                act.Contains("Cleave Enemy") || act.Contains("Recall Enemy"))
            {
                return AbilityTargetMode.SingleEnemy;
            }

            // 1. Single-Ally Targeted Skills (14)
            if (act.Contains("Purging Flame") ||
                act.Contains("Healing Stream") ||
                act.Contains("Safety Bubble") ||
                act.Contains("Snow Wall") ||
                act.Contains("Energy Surge") ||
                act.Contains("Hastening Breeze") ||
                act.Contains("Stone Fortification") ||
                act.Contains("Blessing of Light") ||
                act.Contains("Tempest Tailwind") ||
                act.Contains("Sanctified Aegis") ||
                act.Contains("Pack Alpha Roar") ||
                act.Contains("Dust Mirage") ||
                act.Contains("Mirage Shift") ||
                act.Contains("Arcane Infusion"))
            {
                return AbilityTargetMode.SingleAlly;
            }

            // 2. Single-Enemy Targeted Skills (35 + conditional Destructive Ion Cannon)
            if (act.Contains("Volcanic Eruption") ||
                act.Contains("Fireball") ||
                act.Contains("Ember Blast") ||
                act.Contains("Lava Torrent") ||
                act.Contains("Cinder Nova") ||
                act.Contains("Water Vortex") ||
                act.Contains("Abyssal Geyser") ||
                act.Contains("Frost Shatter") ||
                act.Contains("Ice Spear") ||
                act.Contains("Cryo Lance") ||
                act.Contains("Sudden Shock") ||
                act.Contains("Static Jolt") ||
                act.Contains("Sweeping Cyclone") ||
                act.Contains("Cutting Gale") ||
                act.Contains("Great Earth Fissure") ||
                act.Contains("Earthquake Strike") ||
                act.Contains("Tectonic Slam") ||
                act.Contains("Strangling Roots") ||
                act.Contains("Venom Thorn Volley") ||
                act.Contains("Blighted Fang") ||
                act.Contains("Dawn Ray") ||
                act.Contains("Searing Judgment") ||
                act.Contains("Shadow Strike") ||
                act.Contains("Blood Eclipse Drain") ||
                act.Contains("Soul Lock") ||
                act.Contains("Guided Missile") ||
                act.Contains("Touch of the Beyond") ||
                act.Contains("Spectral Terror") ||
                act.Contains("Arcane Arrow") ||
                act.Contains("Astral Bolt") ||
                act.Contains("Elemental Shift") ||
                act.Contains("Quicksand Snare") ||
                act.Contains("Dune Blast") ||
                act.Contains("Quicksand Sinkhole") ||
                act.Contains("Pharaoh's Doom Curse"))
            {
                return AbilityTargetMode.SingleEnemy;
            }

            if (act.Contains("Destructive Ion Cannon"))
            {
                if (opponent != null && GetAliveSlots(opponent).Count > 0)
                    return AbilityTargetMode.SingleEnemy;
                return AbilityTargetMode.None;
            }

            return AbilityTargetMode.None;
        }

        public bool SkillTargetsCanHitStealth(string act)
        {
            if (string.IsNullOrEmpty(act)) return false;
            return act.Contains("Dawn Ray") ||
                   act.Contains("Destructive Ion Cannon") ||
                   act.Contains("Touch of the Beyond") ||
                   act.Contains("Volcanic Eruption") ||
                   act.Contains("Great Earth Fissure") ||
                   act.Contains("Frost Shatter") ||
                   act.Contains("Sweeping Cyclone") ||
                   act.Contains("Water Vortex") ||
                   act.Contains("Strangling Roots") ||
                   act.Contains("Soul Lock") ||
                   act.Contains("Spectral Terror") ||
                   act.Contains("Elemental Shift") ||
                   act.Contains("Arcane Arrow") ||
                   act.Contains("Guided Missile") ||
                   act.Contains("Abyssal Geyser") ||
                   act.Contains("Astral Bolt") ||
                   act.Contains("Searing Judgment");
        }

        public List<BoardSlot> GetTargetableEnemySlots(PlayerState opponent, string act)
        {
            var result = new List<BoardSlot>();
            if (opponent == null || opponent.slots == null) return result;
            bool bypassStealth = SkillTargetsCanHitStealth(act);
            foreach (var s in opponent.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                {
                    if (!bypassStealth && s.currentMonster.IsStealthed)
                        continue;
                    if (s.currentMonster.IsAbilityImmune)
                        continue;
                    result.Add(s);
                }
            }
            return result;
        }

        public static string GetShortSkillName(string act)
        {
            if (string.IsNullOrEmpty(act)) return "Special Ability";
            if (act.StartsWith("[Hidden Stance A]", StringComparison.OrdinalIgnoreCase)) return "Stance A";
            if (act.StartsWith("[Hidden Stance B]", StringComparison.OrdinalIgnoreCase)) return "Stance B";
            int colon = act.IndexOf(':');
            if (colon > 0) return act.Substring(0, colon).Trim();
            int paren = act.IndexOf('(');
            if (paren > 0) return act.Substring(0, paren).Trim();
            return act.Trim();
        }

        private float CalcArmorPen(MonsterInstance srcM, EnvironmentCardData activeEnv)
        {
            float pen = 0f;
            if (srcM != null)
            {
                if (srcM.HasPassiveSubstr("Phase Shift") != null || srcM.HasPassiveSubstr("Targeting System") != null)
                    pen = Mathf.Max(pen, 1f);
                if (srcM.HasPassiveSubstr("Aerial Pierce") != null)
                    pen = Mathf.Max(pen, 0.40f);
            }
            return Mathf.Min(1f, pen);
        }

        public int ApplyIncomingDefenseMods(MonsterInstance targetM, PlayerState opponent, MonsterInstance srcM, int dmg,
            bool isCombat, bool isSpell, bool isSingleSpell, bool ignoreImmunity)
        {
            if (dmg <= 0 || targetM == null) return 0;
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
            PlayerState attackerOwner = (GameManager.Instance != null && opponent != null)
                ? ((opponent == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer)
                : null;
            int covSpellVuln = isSpell ? V2CardMechanicsEngine.GetCovenantSpellVulnPct(attackerOwner) : 0;
            if (covSpellVuln > 0)
            {
                ignoreImmunity = true;
                dmg += Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(dmg, covSpellVuln));
            }
            if (targetM.IsBarrier || V2CardMechanicsEngine.IsMonsterTaunt(targetM))
            {
                int btVuln = V2CardMechanicsEngine.GetCovenantBarrierTauntVulnPct(attackerOwner);
                if (btVuln > 0) dmg += Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(dmg, btVuln));
            }
            bool covIgnoreRed = V2CardMechanicsEngine.DoesCovenantIgnoreDmgReduce(attackerOwner);
            float pen = (ignoreImmunity || covIgnoreRed) ? 1f : CalcArmorPen(srcM, activeEnv);
            string targetElem = targetM.data != null ? targetM.data.element : "";

            if (!ignoreImmunity)
            {
                if (srcM != null && srcM.data != null)
                {
                    string srcElem = srcM.data.element ?? "";
                    bool hasTargetingSys = srcM.HasPassiveSubstr("Targeting System") != null;
                    if (!hasTargetingSys)
                    {
                        if (ElemImmunityMap.TryGetValue(srcElem, out string immKey) && targetM.HasPassiveSubstr(immKey) != null)
                            return 0;
                        if (targetM.HasPassiveSubstr("Sacred Light Ward") != null && (srcM.data.tribe == "Undead" || srcElem == "Dark"))
                            return 0;
                    }
                    if (ElemResistMap.TryGetValue(srcElem, out string resKey) && targetM.HasPassiveSubstr(resKey) != null)
                        dmg = Mathf.Max(1, Mathf.RoundToInt(dmg * (1f - 0.35f * (1f - pen * 0.5f))));
                    if (srcElem == "Fire" && targetM.HasPassiveSubstr("Moisture Shield") != null)
                        dmg = Mathf.Max(1, Mathf.RoundToInt(dmg * 0.75f));
                }

                if (isSpell && targetM.HasPassiveSubstr("Spellbinder Ward") != null)
                    dmg = Mathf.Max(1, Mathf.RoundToInt(dmg * 0.65f));

                if (isSingleSpell && opponent != null && opponent.slots != null)
                {
                    foreach (var s in opponent.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster.IsAlive && s.currentMonster.HasPassiveSubstr("Thicket Cover") != null)
                        {
                            dmg = Mathf.Max(1, dmg - Mathf.RoundToInt(dmg * 0.25f));
                            break;
                        }
                    }
                }
            }

            // Law #35 Arrival Ward (30%): newly summoned non-Barrier, non-Haste monsters in Summoning Sickness
            // take 30% reduced incoming combat damage until their owner's next turn (spells & active skills bypass it!)
            if (isCombat && !covIgnoreRed && targetM.HasArrivalWard && dmg > 0)
            {
                dmg = Mathf.Max(1, dmg - V2CardMechanicsEngine.StrictRoundPct(dmg, 30));
            }

            // Pure-Positive Environment Damage Reduction:
            // Water Arena: -2 / -4 / -7 incoming non-DoT damage reduction for Water monsters ONLY (min 1; applies to combat, spells, and active skills!)
            if (!covIgnoreRed && activeEnv != null && IsEnvElement(activeEnv, "Water") &&
                EnvironmentCardData.AreSameElement(targetElem, "Water") && dmg > 0)
            {
                int wIdx = Mathf.Clamp(activeEnv.level - 1, 0, 2);
                int wRed = new[] { 4, 8, 12 }[wIdx];
                dmg = Mathf.Max(1, dmg - wRed);
            }

            if (!ignoreImmunity && pen < 1f)
            {
                float mult = 1f - pen;
                int flatRed = 0;
                if (targetM.HasPassiveSubstr("Rock Hardness") != null) flatRed += 5;
                if (targetM.HasPassiveSubstr("Granite Armor") != null) flatRed += 6;
                if (targetM.HasPassiveSubstr("Molten Anvil") != null) flatRed += 3;
                flatRed += CommanderSpiritEffects.GetCombatIncomingReduction(opponent, targetM);
                flatRed += V2CardMechanicsEngine.GetLeaderIncomingReduction(opponent, targetM);
                flatRed += V2CardMechanicsEngine.GetCovenantIncomingReduction(opponent);
                if (isCombat)
                {
                    if (targetM.HasPassiveSubstr("Cinder Shield") != null) flatRed += 3;
                    if (targetM.HasPassiveSubstr("Protective Flame") != null) flatRed += 4;
                    if (targetM.HasPassiveSubstr("Steel Armor") != null) flatRed += 7;
                }
                else
                {
                    if (targetM.HasPassiveSubstr("Barkskin Guard") != null) flatRed += 3;
                    if (targetM.HasPassiveSubstr("Spellward Coat") != null) flatRed += 4;
                    if (targetM.HasPassiveSubstr("Mana Shield") != null) flatRed += 4;
                }
                if (flatRed > 0)
                    dmg = Mathf.Max(1, dmg - Mathf.RoundToInt(flatRed * mult));
            }
            dmg = V2CardMechanicsEngine.ApplyLeaderIncomingDefenseMods(opponent, targetM, dmg, isCombat, isSpell, covIgnoreRed);

            return Mathf.Max(0, dmg);
        }

        private bool _inSharedPainSplit = false;
        private void TriggerSharedPainSingleTarget(PlayerState victimOwner, PlayerState sourceOwner, MonsterInstance victim, int dealt, MonsterInstance sourceM)
        {
            // Law #39: Single-target damage splits 50/50 between linked units (refund half to victim, deal half to partner; no recursion)
            if (_inSharedPainSplit || victimOwner == null || victim == null || dealt < 2 || victim.sharedPainTurns <= 0) return;
            if (victimOwner.slots == null) return;
            foreach (var s in victimOwner.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != victim &&
                    s.currentMonster.sharedPainTurns > 0 && s.currentMonster.IsAlive)
                {
                    var partner = s.currentMonster;
                    int shareDmg = dealt / 2;
                    if (victim.IsAlive) victim.currentDef = Mathf.Min(victim.baseDef, victim.currentDef + shareDmg);
                    _inSharedPainSplit = true;
                    try
                    {
                        partner.TakeDamage(shareDmg);
                        if (!partner.IsAlive) HandleMonsterDeath(victimOwner, sourceOwner, s.slotIndex, partner, sourceM);
                    }
                    finally { _inSharedPainSplit = false; }
                    break;
                }
            }
        }

        public void DealSpellOrSkillDamage(int targetSlot, MonsterInstance targetM, int dmg, MonsterInstance sourceM, PlayerState opponent, PlayerState player, bool ignoreImmunity = false, bool showVfx = false, bool isSpell = false, bool isSingleSpell = false, bool isAoe = false)
        {
            if (targetM == null || !targetM.IsAlive) return;

            if (targetM.vulnerableTurns > 0 && dmg > 0)
            {
                dmg += Mathf.Max(1, dmg / 2);
            }

            bool targetIsHuman = GameManager.Instance != null && (opponent == GameManager.Instance.humanPlayer);

            if (targetM.bubbleShield && !ignoreImmunity)
            {
                targetM.bubbleShield = false;
                MonsterCardGame.Audio.SoundManager.Instance?.PlayCardImmune();
                if (showVfx) SpawnSlotStatusVfx(targetIsHuman, targetSlot, "🫧 BLOCKED!", new Color(0.45f, 0.90f, 1f));
                return;
            }

            int appliedDmg = ApplyIncomingDefenseMods(targetM, opponent, sourceM, dmg, isCombat: false, isSpell: isSpell, isSingleSpell: isSingleSpell, ignoreImmunity: ignoreImmunity);
            if (appliedDmg <= 0)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayCardImmune();
                if (showVfx) SpawnSlotStatusVfx(targetIsHuman, targetSlot, "🛡️ IMMUNE!", new Color(0.75f, 0.85f, 1f));
                return;
            }

            targetM.currentDef -= appliedDmg;
            if (!isSpell && appliedDmg > 0 && sourceM != null && sourceM.IsAlive)
                V2CardMechanicsEngine.OnAllyTookActiveSkillDamage(opponent, player, sourceM);
            if (!isAoe && appliedDmg > 0)
                TriggerSharedPainSingleTarget(opponent, player, targetM, appliedDmg, sourceM);

            if (showVfx && appliedDmg > 0 && BattleUIManager.Instance != null)
            {
                var sv = BattleUIManager.Instance.GetSlotView(targetSlot, targetIsHuman);
                if (sv != null)
                {
                    BattleUIManager.Instance.TriggerHitShake(sv.transform, new Color(1f, 0.4f, 0.25f));
                    BattleUIManager.Instance.SpawnDamageNumber(sv.transform.position, appliedDmg, false);
                }
                if (MonsterCardGame.Audio.SoundManager.Instance != null)
                    MonsterCardGame.Audio.SoundManager.Instance.PlaySkillHit();
            }

            if (!targetM.IsAlive)
            {
                HandleMonsterDeath(opponent, player, targetSlot, targetM, sourceM);
            }
            else if (appliedDmg > 0)
            {
                V2CardMechanicsEngine.TryTriggerHydraSplit(opponent, player, targetM);
            }
        }

        public static AbilityTargetMode GetV2OpTargetMode(V2CardMechanicsEngine.V2OpItem op)
        {
            if (op == null || string.IsNullOrEmpty(op.kind)) return AbilityTargetMode.None;
            if (op.kind.StartsWith("evo_")) return EvoMechanicsEngine.GetEvoActiveTargetMode(op.kind);
            if (op.kind.StartsWith("mon_")) return MonsterMechanicsEngine.GetActiveTargetMode(op.kind);
            if (op.kind.StartsWith("tr_")) return TribeMechanicsEngine.GetActiveTargetMode(op.kind);
            switch (op.kind)
            {
                case "buff_ally":
                case "double_skill_1t":
                case "grant_double_strike":
                case "recall_ally":
                case "sac_ally_draw2":
                case "sac_ally_aether":
                case "ally_atk_to_def":
                case "swap_ally_lanes":
                case "grant_ability_ward":
                case "trigger_ally_lb":
                case "heal_to_damage":
                case "copy_ally_to_hand":
                    return AbilityTargetMode.SingleAlly;
                case "reposition_ally":
                    return AbilityTargetMode.AllyToEmptySlot;
                case "relocate_self":
                    return AbilityTargetMode.EmptySlot;
                case "push_swap_enemies":
                    return AbilityTargetMode.TwoEnemies;
                case "dmg_single":
                case "cleave_enemy":
                case "recall_enemy":
                case "mind_control_temp":
                case "devour_3":
                case "pull_hook":
                case "shifting_curse":
                case "flip_enemy_stats":
                case "mirror_enemy_exact":
                case "betray_commander":
                case "execute_wounded":
                case "def_crush_strike":
                case "siphon_stat_strike":
                case "pierce_column_shot":
                case "strip_passives_1t":
                case "curse_vulnerable":
                case "steal_buffs_enemy":
                case "swap_atk_with_enemy":
                case "poison_spread":
                case "freeze_lane_lock":
                case "mirror_aether_strike":
                case "polymorph_weak_1t":
                case "copy_enemy_to_hand":
                case "molt_venom_strike":
                case "wounded_hunter_leap":
                case "steal_atk_to_def":
                case "contagion_shot":
                case "vuln_shot":
                case "mana_spent_lance":
                    return AbilityTargetMode.SingleEnemy;
                default:
                    return AbilityTargetMode.None;
            }
        }

        public AbilityTargetMode GetResolvedSkillTargetMode(MonsterInstance m, int skillIndex, PlayerState owner, PlayerState opponent)
        {
            if (m == null || skillIndex < 0 || m.actives == null || skillIndex >= m.actives.Count)
                return AbilityTargetMode.None;
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                return GetV2OpTargetMode(v2op);
            return GetSkillTargetMode(m.actives[skillIndex], owner, opponent);
        }

        public static bool IsTokenMonster(MonsterInstance m)
        {
            if (m == null || m.data == null) return false;
            return m.isSummonedSpawn || m.data.id <= 0 || m.data.id >= 9000 || (!string.IsNullOrEmpty(m.data.name) && m.data.name.Contains("Token"));
        }

        public static bool HasEmptyBoardSlot(PlayerState p)
        {
            if (p == null || p.slots == null) return false;
            for (int s = 0; s < 6 && s < p.slots.Length; s++)
            {
                if (p.slots[s] == null || !p.slots[s].IsOccupied) return true;
            }
            return false;
        }

        public static bool HasMovableOtherAlly(PlayerState p, int casterSlot)
        {
            if (p == null || p.slots == null) return false;
            for (int s = 0; s < p.slots.Length; s++)
            {
                if (s == casterSlot || p.slots[s] == null || !p.slots[s].IsOccupied) continue;
                var u = p.slots[s].currentMonster;
                if (u != null && u.IsAlive && !u.IsLocked) return true;
            }
            return false;
        }

        public static int FindActiveSkillIndex(MonsterInstance m, string actText)
        {
            if (m == null || m.actives == null || m.actives.Count == 0) return 0;
            if (!string.IsNullOrEmpty(actText))
            {
                int idx = m.actives.IndexOf(actText);
                if (idx >= 0) return idx;
            }
            return 0;
        }

        public bool RequiresOtherAllyTarget(MonsterInstance m, int skillIndex, string act = "")
        {
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
            {
                switch (v2op.kind)
                {
                    case "sac_ally_draw2":
                    case "sac_ally_aether":
                    case "reposition_ally":
                    case "ally_atk_to_def":
                    case "recall_ally":
                    case "swap_ally_lanes":
                    case "guard_link_ally":
                        return true;
                }
            }
            if (string.IsNullOrEmpty(act) && m != null && m.actives != null && skillIndex >= 0 && skillIndex < m.actives.Count)
                act = m.actives[skillIndex];
            if (string.IsNullOrEmpty(act)) return false;
            string low = act.ToLower();
            return low.Contains("sacrifice") || low.Contains("tactical reposition") || low.Contains("shield conversion");
        }

        public bool IsSacrificeAllySkill(MonsterInstance m, int skillIndex, string act = "")
        {
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                return v2op.kind == "sac_ally_draw2" || v2op.kind == "sac_ally_aether";
            if (string.IsNullOrEmpty(act) && m != null && m.actives != null && skillIndex >= 0 && skillIndex < m.actives.Count)
                act = m.actives[skillIndex];
            if (string.IsNullOrEmpty(act)) return false;
            string low = act.ToLower();
            return low.Contains("knowledge sacrifice") || low.Contains("aether sacrifice") || low.Contains("sacrifice");
        }

        public bool IsValidAllySkillTarget(MonsterInstance caster, int casterSlot, int skillIndex, string act, MonsterInstance candidate, int candidateSlot, out string rejectReason)
        {
            rejectReason = string.Empty;
            if (candidate == null || !candidate.IsAlive)
            {
                rejectReason = "Target allied slot has no living monster.";
                return false;
            }
            if (RequiresOtherAllyTarget(caster, skillIndex, act) && candidateSlot == casterSlot)
            {
                rejectReason = "Cannot select the caster itself — choose ANOTHER allied monster!";
                return false;
            }
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(caster, skillIndex);
            if (v2op != null)
            {
                if ((v2op.kind == "reposition_ally" || v2op.kind == "swap_ally_lanes") && candidate.IsLocked)
                {
                    rejectReason = $"[{candidate.data?.name}] is Locked/Rooted and cannot be moved!";
                    return false;
                }
                if (v2op.kind == "ally_atk_to_def" && (candidate.IsBarrier || candidate.IsAtkLocked || (candidate.baseAtk + candidate.bonusAtk) <= 0))
                {
                    rejectReason = $"[{candidate.data?.name}] cannot convert ATK into DEF!";
                    return false;
                }
                if ((v2op.kind == "grant_double_strike" || v2op.kind == "double_skill_1t") && candidate.IsBarrier)
                {
                    rejectReason = $"[{candidate.data?.name}] is a Barrier and cannot receive combat skill/strike buffs!";
                    return false;
                }
            }
            return true;
        }

        public bool IsValidAllySkillTarget(MonsterInstance caster, int casterSlot, int skillIndex, string act, MonsterInstance candidate, int candidateSlot)
        {
            return IsValidAllySkillTarget(caster, casterSlot, skillIndex, act, candidate, candidateSlot, out _);
        }

        public static bool V2OpRequiresEnemyMonster(V2CardMechanicsEngine.V2OpItem op)
        {
            if (op == null || string.IsNullOrEmpty(op.kind)) return false;
            if (op.kind.StartsWith("evo_"))
                return EvoMechanicsEngine.GetEvoActiveTargetMode(op.kind) == AbilityTargetMode.SingleEnemy;
            if (op.kind.StartsWith("mon_"))
                return MonsterMechanicsEngine.GetActiveTargetMode(op.kind) == AbilityTargetMode.SingleEnemy;
            if (op.kind.StartsWith("tr_"))
                return TribeMechanicsEngine.GetActiveTargetMode(op.kind) == AbilityTargetMode.SingleEnemy;
            switch (op.kind)
            {
                case "cleave_enemy":
                case "aoe_enemy":
                case "recall_enemy":
                case "mind_control_temp":
                case "devour_3":
                case "pull_hook":
                case "shifting_curse":
                case "detonate_dots":
                case "flip_enemy_stats":
                case "mirror_enemy_exact":
                case "betray_commander":
                case "execute_wounded":
                case "def_crush_strike":
                case "siphon_stat_strike":
                case "strip_passives_1t":
                case "curse_vulnerable":
                case "steal_buffs_enemy":
                case "swap_atk_with_enemy":
                case "poison_spread":
                case "freeze_lane_lock":
                case "polymorph_weak_1t":
                case "push_swap_enemies":
                case "silence_all_enemies_1t":
                    return true;
                default:
                    return false;
            }
        }

        public int GetActiveSkillCost(PlayerState player, PlayerState opponent, int slotIndex, string act, int skillIndex = -1)
        {
            if (string.IsNullOrEmpty(act)) return 0;
            var mySlot = (player != null && slotIndex >= 0 && slotIndex < 6) ? player.slots[slotIndex] : null;
            var myM = (mySlot != null && mySlot.IsOccupied) ? mySlot.currentMonster : null;

            // V2 Exact Structured Cost (from v2_ops_json or "[X Mana]" prefix)
            int baseSkillCost = -1;
            if (myM != null)
            {
                int resolvedIdx = skillIndex;
                if (resolvedIdx < 0 && myM.actives != null) resolvedIdx = myM.actives.IndexOf(act);
                var v2op = V2CardMechanicsEngine.GetV2ActiveOp(myM, resolvedIdx);
                if (v2op != null)
                {
                    if (v2op.kind == "arm_stance_a" || v2op.kind == "arm_stance_b")
                    {
                        return (!myM.hiddenStanceArmedOnce && v2op.cost == 0) ? 0 : Mathf.Max(1, v2op.cost);
                    }
                    baseSkillCost = Mathf.Max(0, v2op.cost);
                }
            }
            if (baseSkillCost < 0)
            {
                if (act.StartsWith("[0 Mana]")) baseSkillCost = 0;
                else if (act.StartsWith("[1 Mana]")) baseSkillCost = 1;
                else if (act.StartsWith("[2 Mana]")) baseSkillCost = 2;
                else if (act.StartsWith("[3 Mana]")) baseSkillCost = 3;
                else if (act.StartsWith("[4 Mana]")) baseSkillCost = 4;
                else
                {
                    bool hasPowerConditionOnly = GetParsedPermanentPowerCost(act) > 0 && !act.ToLowerInvariant().Contains("mana");
                    baseSkillCost = hasPowerConditionOnly ? 0 :
                        ((act.Contains("(Cost 3 Mana)") || act.Contains("(Cost 3 Power)")) ? 3 :
                        ((act.Contains("(Cost 2 Mana)") || act.Contains("(Cost 2 Power)")) ? 2 : 1));
                }
            }
            if (player != null && player.freeSkillManaZero) return 0;
            if (baseSkillCost <= 0) return 0;
            if (player != null && player.nextSkillDisc1t > 0 && baseSkillCost > 1)
                baseSkillCost = Mathf.Max(1, baseSkillCost - player.nextSkillDisc1t);
            if (myM != null && myM.data != null && string.Equals(myM.data.element, "Electric", StringComparison.OrdinalIgnoreCase) && player != null && !player.mon774DiscUsed && baseSkillCost > 1 && MonsterMechanicsEngine.Has774Discount(player))
                baseSkillCost = Mathf.Max(1, baseSkillCost - 1);
            if (myM != null && myM.nextSkillCost1 && baseSkillCost > 1)
                baseSkillCost = 1;
            if (myM != null && myM.trDeNextSkillDisc > 0 && baseSkillCost > 1)
                baseSkillCost = Mathf.Max(1, baseSkillCost - myM.trDeNextSkillDisc);

            var oppSlot = (opponent != null && slotIndex >= 0 && slotIndex < 6) ? opponent.slots[slotIndex] : null;
            var oppM = (oppSlot != null && oppSlot.IsOccupied) ? oppSlot.currentMonster : null;

            int extraCost = (oppM != null && oppM.HasPassiveSubstr("Frost Aura") != null) ? 1 : 0;
            int covDisc = 0;
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(player))
            {
                var cov = V2CardMechanicsEngine.GetCovenantOps(player.activeCovenant);
                if (cov != null)
                {
                    if (cov.cov_single_skill_free_double_trigger && player.leaderAllSkillsTurn == 0)
                        return 0;
                    if (cov.cov_all_skills_cost_1_and_12_face > 0)
                        return Mathf.Min(1, Mathf.Max(0, baseSkillCost));
                    covDisc = cov.rew_skill_disc;
                    extraCost += cov.self_skill_tax;
                }
            }
            // Pure-Positive Environment Rule: Electric Arena discounts Electric Monster summon cost in hand ONLY (not active skills, ZERO foreign tax!)
            int discount = ((player != null && player.freeSkillBonus > 0) ? 1 : 0)
                + (player != null ? player.turnSkillCostDiscount : 0)
                + CommanderSpiritEffects.GetSkillManaDiscount(player, myM)
                + covDisc
                + ((myM != null && myM.HasPassiveSubstr("Runic Conduit") != null) ? 1 : 0);
            if (player != null)
            {
                discount += player.evoNextSkillDisc;
                if (myM != null && myM.data != null && !string.IsNullOrEmpty(myM.data.tribe) &&
                    player.evoNextTribeSkillDisc.TryGetValue(myM.data.tribe, out int trDisc))
                    discount += trDisc;
                if (myM != null && EvoMechanicsEngine.IsMage(myM))
                    discount += player.evoFirstMageDisc;
            }
            return Mathf.Max(0, baseSkillCost + extraCost - discount);
        }

        private static int GetParsedPermanentPowerCost(string act)
        {
            if (string.IsNullOrEmpty(act)) return 0;
            if (act.Contains("(Requires 3 Power)") || act.Contains("(Cost 3 Permanent Power)") || act.Contains("(Spend 3 Power)") || act.Contains("(Drain 3 Power)")) return 3;
            if (act.Contains("(Requires 2 Power)") || act.Contains("(Cost 2 Permanent Power)") || act.Contains("(Spend 2 Power)") || act.Contains("(Drain 2 Power)")) return 2;
            if (act.Contains("(Requires 1 Power)") || act.Contains("(Cost 1 Permanent Power)") || act.Contains("(Spend 1 Power)") || act.Contains("(Drain 1 Power)")) return 1;
            return 0;
        }

        public int GetActiveSkillPowerCost(MonsterInstance m, string act)
        {
            // Active skills spend Mana (GetActiveSkillCost), NEVER the monster's summon tier (m.data.powerCost,
            // which equals m.data.cost on all 800 regular monsters in cards_10000.json!).
            // Only charge permanent Aether/Power if explicitly written in the active skill text (e.g. "[2 Power]").
            return GetParsedPermanentPowerCost(act);
        }

        public bool SkillRequiresEnemyMonster(string act)
        {
            if (string.IsNullOrEmpty(act)) return false;
            return !(act.Contains("Restore") || act.Contains("Heal") || act.Contains("Nectar") ||
                     act.Contains("Sun Judgment") || act.Contains("Shield") || act.Contains("Fortification") ||
                     act.Contains("Blessing") || act.Contains("Resurrection") || act.Contains("Wrath of Nature") ||
                     act.Contains("Hive Swarm Call") || act.Contains("Summoning") || act.Contains("Reboot") ||
                     act.Contains("Wall") || act.Contains("Bubble") || act.Contains("Purging Flame") ||
                     act.Contains("Energy Surge") || act.Contains("Hastening Breeze") || act.Contains("Tempest Tailwind") ||
                     act.Contains("Sanctified Aegis") || act.Contains("Pack Alpha Roar") || act.Contains("Arcane Infusion") ||
                     act.Contains("Arcane Time Warp") || act.Contains("Total Eclipse") || act.Contains("Destructive Ion Cannon") ||
                     act.Contains("Grand Mana Blast") || act.Contains("Grand Thunderstorm") ||
                     act.Contains("Hell of Annihilation"));
        }

        public AbilityReadyState GetAbilityState(PlayerState owner, PlayerState opponent, int slotIndex, out int totalCost, out string reason)
        {
            totalCost = 0;
            reason = string.Empty;

            if (owner == null || slotIndex < 0 || slotIndex >= owner.slots.Length)
            {
                reason = "Invalid board slot.";
                return AbilityReadyState.NoAbility;
            }

            if (GameManager.Instance != null && GameManager.Instance.isDuoMode && DuoModeManager.Instance != null &&
                !DuoModeManager.Instance.CanCurrentSeatActivateSlot(owner, slotIndex))
            {
                reason = "🤝 This monster belongs to your Partner — only they can activate its skills!";
                return AbilityReadyState.NoAbility;
            }

            var slot = owner.slots[slotIndex];
            var m = (slot != null && slot.IsOccupied) ? slot.currentMonster : null;
            if (m == null || !m.IsAlive || !m.HasActiveSkill)
            {
                reason = "This monster has no active ability.";
                return AbilityReadyState.NoAbility;
            }

            // If any of the monster's active skills is Ready, report Ready with that skill's cost
            for (int i = 0; i < m.ActiveSkillCount; i++)
            {
                var st = GetAbilityState(owner, opponent, slotIndex, i, out int c, out string r);
                if (st == AbilityReadyState.Ready)
                {
                    totalCost = c;
                    reason = r;
                    return AbilityReadyState.Ready;
                }
            }

            return GetAbilityState(owner, opponent, slotIndex, 0, out totalCost, out reason);
        }

        public AbilityReadyState GetAbilityState(PlayerState owner, PlayerState opponent, int slotIndex, int skillIndex, out int totalCost, out string reason)
        {
            totalCost = 0;
            reason = string.Empty;

            if (owner == null || slotIndex < 0 || slotIndex >= owner.slots.Length)
            {
                reason = "Invalid board slot.";
                return AbilityReadyState.NoAbility;
            }

            if (GameManager.Instance != null && GameManager.Instance.isDuoMode && DuoModeManager.Instance != null &&
                !DuoModeManager.Instance.CanCurrentSeatActivateSlot(owner, slotIndex))
            {
                reason = "🤝 This monster belongs to your Partner — only they can activate its skills!";
                return AbilityReadyState.NoAbility;
            }

            var slot = owner.slots[slotIndex];
            var m = (slot != null && slot.IsOccupied) ? slot.currentMonster : null;
            if (m == null || !m.IsAlive || !m.HasActiveSkillAt(skillIndex))
            {
                reason = "This monster has no active ability in that slot.";
                return AbilityReadyState.NoAbility;
            }

            string act = m.actives[skillIndex];
            string shortName = GetShortSkillName(act);
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            int manaCost = GetActiveSkillCost(owner, opponent, slotIndex, act, skillIndex);
            int pwrCost = GetActiveSkillPowerCost(m, act);
            totalCost = pwrCost > 0 ? pwrCost : manaCost;

            if (m.silencedTurns > 0)
            {
                reason = $"🔒 [{m.data.name}] is Silenced for {m.silencedTurns} turn(s)!";
                return AbilityReadyState.Silenced;
            }

            if (m.skillLockedTurns > 0)
            {
                reason = $"🔒 [{m.data.name}] Skills are Locked for {m.skillLockedTurns} turn(s)!";
                return AbilityReadyState.Silenced;
            }

            if (m.berserkTurns > 0)
            {
                reason = $"🔥 [{m.data.name}] is Berserk ({m.berserkTurns}T) — Active Skills Locked!";
                return AbilityReadyState.Silenced;
            }

            if (m.sleepTurns > 0)
            {
                reason = $"💤 [{m.data.name}] is Asleep for {m.sleepTurns} turn(s)!";
                return AbilityReadyState.Frozen;
            }

            if (m.frozenTurns > 0)
            {
                reason = $"❄️ [{m.data.name}] is Frozen for {m.frozenTurns} turn(s)!";
                return AbilityReadyState.Frozen;
            }

            // V4.4 Smart No-Waste Guard: block pure 0-effect skills (already at full HP / +100% max cap)
            if (v2op != null)
            {
                if (v2op.kind == "heal_leader" && owner != null && (owner.currentHp >= owner.maxHp || owner.leaderAntiHealTurns > 0) && v2op.v2 <= 0)
                {
                    reason = "🔒 القائد عند أقصى حياة (أو ممنوع من العلاج) — لا فائدة من تفعيل المهارة!";
                    return AbilityReadyState.NoValidTarget;
                }
                if ((v2op.kind == "heal_self" || v2op.kind == "self_heal") && (m.currentDef >= m.baseDef || m.antiHealTurns > 0) && !v2op.cleanse)
                {
                    reason = "🔒 الدفاع مكتمل بالفعل (أو ممنوع من العلاج) — لا فائدة من تفعيل المهارة!";
                    return AbilityReadyState.NoValidTarget;
                }
                if (v2op.kind == "buff_self" || v2op.kind == "self_buff")
                {
                    bool wantA = v2op.atk > 0;
                    bool wantD = v2op.deff > 0;
                    bool aFull = !wantA || m.IsBarrier || m.IsAtkLocked || m.IsAtkPermCapped;
                    bool dFull = !wantD || m.IsDefPermCapped;
                    if ((wantA || wantD) && aFull && dFull && v2op.ev <= 0 && !v2op.cleanse)
                    {
                        reason = "🔒 الوحش وصل للحد الأقصى (+100%) — المهارة مقفولة!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                if (v2op.kind == "buff_ally" && v2op.ev <= 0 && !v2op.cleanse && owner != null && owner.slots != null)
                {
                    bool wantA = v2op.atk > 0;
                    bool wantD = v2op.deff > 0;
                    if (wantA || wantD)
                    {
                        bool anyCanGrow = false;
                        foreach (var s in owner.slots)
                        {
                            if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                            var am = s.currentMonster;
                            if ((wantA && !am.IsBarrier && !am.IsAtkLocked && !am.IsAtkPermCapped) ||
                                (wantD && !am.IsDefPermCapped))
                            {
                                anyCanGrow = true;
                                break;
                            }
                        }
                        if (!anyCanGrow)
                        {
                            reason = "🔒 كل وحوشك وصلت للحد الأقصى (+100%) — لا يوجد هدف قابل للزيادة!";
                            return AbilityReadyState.NoValidTarget;
                        }
                    }
                }
                if (v2op.kind == "aoe_ally" && v2op.ev <= 0 && !v2op.cleanse && owner != null && owner.slots != null)
                {
                    bool wantA = v2op.atk > 0;
                    bool wantD = v2op.deff > 0;
                    if (wantA || wantD)
                    {
                        bool anyCanGrow = false;
                        foreach (var s in owner.slots)
                        {
                            if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                            var am = s.currentMonster;
                            if ((wantA && !am.IsBarrier && !am.IsAtkLocked && !am.IsAtkPermCapped) || (wantD && !am.IsDefPermCapped))
                            { anyCanGrow = true; break; }
                        }
                        if (!anyCanGrow)
                        {
                            reason = "🔒 كل وحوشك وصلت للحد الأقصى (+100%) — لا فائدة من الدعم الجماعي!";
                            return AbilityReadyState.NoValidTarget;
                        }
                    }
                }
                if (v2op.kind == "cleanse_ally" && owner != null && owner.slots != null)
                {
                    bool anyDebuffed = false;
                    foreach (var s in owner.slots)
                    {
                        if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                        var am = s.currentMonster;
                        if (am.burnTurns > 0 || am.poisonDmg > 0 || am.bleedTurns > 0 || am.contagionTurns > 0 ||
                            am.frozenTurns > 0 || am.silencedTurns > 0 || am.rootedTurns > 0 || am.weakenedTurns > 0 ||
                            am.sleepTurns > 0 || am.antiHealTurns > 0 || am.blindTurns > 0 || am.disarmTurns > 0 || am.skillLockedTurns > 0)
                        { anyDebuffed = true; break; }
                    }
                    if (!anyDebuffed)
                    {
                        reason = "🔒 لا يوجد أي وحش حليف عليه لعنة أو تعطيل للتطهير!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                if ((v2op.kind == "pure_draw" || v2op.kind == "draw_cards") && owner != null && owner.hand.Count >= owner.maxHandSize)
                {
                    reason = "🔒 يدك ممتلئة بالفعل — لا يمكن سحب أوراق إضافية!";
                    return AbilityReadyState.NoValidTarget;
                }
                if (v2op.kind == "perm_mana" && owner != null && owner.power >= V2CardMechanicsEngine.GetPlayerManaCap(owner))
                {
                    reason = "🚫 Aether is already at Covenant cap!";
                    return AbilityReadyState.NoValidTarget;
                }
                if (v2op.kind == "grant_double_strike" && owner != null && owner.slots != null)
                {
                    bool anyNeedsDs = false;
                    foreach (var s in owner.slots)
                    {
                        if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                        var am = s.currentMonster;
                        if (!am.IsBarrier && !am.doubleStrike) { anyNeedsDs = true; break; }
                    }
                    if (!anyNeedsDs)
                    {
                        reason = "🔒 لا يوجد وحش حليف يحتاج ضربة مزدوجة!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
            }

            if (v2op != null && (v2op.kind == "arm_stance_a" || v2op.kind == "arm_stance_b"))
            {
                if (m.skillsUsedThisTurn >= 1)
                {
                    reason = $"🔒 [{m.DisplayName}] already locked its Hidden Stance this turn. You can choose again next turn.";
                    return AbilityReadyState.AlreadyUsed;
                }
            }

            if (m.IsActiveSkillUsed(skillIndex, owner))
            {
                reason = $"✓ [{m.data.name}] already used [{shortName}] this turn.";
                return AbilityReadyState.AlreadyUsed;
            }

            var gm = GameManager.Instance;
            if (gm != null)
            {
                bool isOwnersTurn = (owner == gm.humanPlayer && gm.isPlayerTurn) || (owner == gm.aiPlayer && !gm.isPlayerTurn);
                if (!isOwnersTurn || gm.currentPhase != GamePhase.ActionPhase)
                {
                    reason = $"⏳ [{shortName}] (Cost: {totalCost}) — Ready on owner's Action Phase.";
                    return AbilityReadyState.NotYourTurn;
                }
            }

            bool reqEnemy = v2op != null ? V2OpRequiresEnemyMonster(v2op) : SkillRequiresEnemyMonster(act);
            if (reqEnemy && GetAliveSlots(opponent).Count == 0)
            {
                reason = $"🎯 [{shortName}] requires at least 1 enemy monster on the battlefield!";
                return AbilityReadyState.NoValidTarget;
            }

            if (V2CardMechanicsEngine.IsAllActiveSkillsBanned(owner))
            {
                reason = $"🚫 Covenant [{owner.activeCovenant.name}] blocks activating any more Active Skills this turn!";
                return AbilityReadyState.NoValidTarget;
            }
            if (V2CardMechanicsEngine.IsSkillAbove1ManaBanned(owner) && manaCost > 1)
            {
                reason = $"🚫 Covenant [{owner.activeCovenant.name}] forbids activating skills costing more than 1 Mana!";
                return AbilityReadyState.NoValidTarget;
            }
            int curTurnSk = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            if (V2CardMechanicsEngine.HasSelfSummonSkillDelay(owner) && m.summonedTurn == curTurnSk)
            {
                reason = $"⏳ Covenant [{owner.activeCovenant.name}] delays Active Skills on the turn summoned!";
                return AbilityReadyState.NoValidTarget;
            }

            bool hasEmptySlot = V2CardMechanicsEngine.CanAddMonsterToBoard(owner);
            var targetModeCheck = GetResolvedSkillTargetMode(m, skillIndex, owner, opponent);
            if (targetModeCheck == AbilityTargetMode.SingleEnemy && GetAliveSlots(opponent).Count > 0 && GetTargetableEnemySlots(opponent, act).Count == 0)
            {
                reason = $"🌫️ [{shortName}] cannot target enemies protected by Night Stealth!";
                return AbilityReadyState.NoValidTarget;
            }

            if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
            {
                string vk = v2op.kind;
                if (vk == "relocate_self")
                {
                    if (m.IsLocked)
                    {
                        reason = $"🔒 [{shortName}] is Locked/Rooted — cannot relocate to another slot!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    if (!hasEmptySlot)
                    {
                        reason = $"🚫 Board is full — [{shortName}] needs an empty slot to relocate!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "reposition_ally")
                {
                    if (!hasEmptySlot)
                    {
                        reason = $"🚫 Board is full — [{shortName}] needs an empty slot to reposition an ally!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    if (!HasMovableOtherAlly(owner, slotIndex))
                    {
                        reason = $"⚠️ [{shortName}] requires another unlocked allied monster to reposition!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "sac_ally_draw2")
                {
                    if (GetAliveSlots(owner).Count <= 1)
                    {
                        reason = $"⚠️ [{shortName}] requires at least 1 other allied monster to sacrifice!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    if (V2CardMechanicsEngine.IsExtraDrawBanned(owner) || owner.denyDrawSacTurns > 0)
                    {
                        reason = $"🚫 Extra card draws are currently blocked for [{shortName}]!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    if (owner.hand.Count >= owner.maxHandSize)
                    {
                        reason = $"✋ Hand is full ({owner.hand.Count}/{owner.maxHandSize}) — cannot draw cards from [{shortName}]!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "sac_ally_aether")
                {
                    if (GetAliveSlots(owner).Count <= 1)
                    {
                        reason = $"⚠️ [{shortName}] requires at least 1 other allied monster to sacrifice!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    if (owner.power >= V2CardMechanicsEngine.GetPlayerManaCap(owner))
                    {
                        reason = $"🚫 Aether is already at Covenant cap!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "def_to_atk")
                {
                    int req = v2op.v1 > 0 ? v2op.v1 : 4;
                    if (m.IsBarrier || m.IsAtkLocked || m.currentDef <= req + 1 || m.bonusAtk >= MonsterInstance.MaxPermBonusAtk)
                    {
                        reason = $"⚠️ [{shortName}] cannot convert more DEF into ATK right now!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "absorb_ally_atk")
                {
                    bool hasPosAlly = false;
                    foreach (var al in GetAliveSlots(owner))
                    {
                        if (al.slotIndex != slotIndex && !al.currentMonster.IsBarrier && (al.currentMonster.baseAtk + al.currentMonster.bonusAtk) > 0)
                        {
                            hasPosAlly = true;
                            break;
                        }
                    }
                    if (m.IsBarrier || m.IsAtkLocked || !hasPosAlly)
                    {
                        reason = $"⚠️ [{shortName}] requires another attacking ally with positive ATK!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "ally_atk_to_def")
                {
                    bool hasConvAlly = false;
                    foreach (var al in GetAliveSlots(owner))
                    {
                        if (IsValidAllySkillTarget(m, slotIndex, skillIndex, act, al.currentMonster, al.slotIndex))
                        {
                            hasConvAlly = true;
                            break;
                        }
                    }
                    if (!hasConvAlly)
                    {
                        reason = $"⚠️ [{shortName}] requires another non-Barrier ally with positive ATK!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "flip_enemy_stats")
                {
                    bool hasFlipEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (!em.IsBarrier && !em.IsAtkLocked && !V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune"))
                        {
                            hasFlipEnemy = true;
                            break;
                        }
                    }
                    if (!hasFlipEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs a valid targetable enemy combat monster!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "mirror_enemy_exact")
                {
                    bool hasMirrorEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        if (!es.currentMonster.IsBarrier) { hasMirrorEnemy = true; break; }
                    }
                    if (!hasMirrorEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs a non-Barrier enemy monster to mirror!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "betray_commander")
                {
                    bool hasBetrayEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (!em.IsBarrier && !V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune") && (em.baseAtk + em.bonusAtk) > 0)
                        {
                            hasBetrayEnemy = true;
                            break;
                        }
                    }
                    if (!hasBetrayEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs a targetable attacking enemy monster!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "mind_control_temp")
                {
                    int mcCap = v2op.cap > 0 ? v2op.cap : 99;
                    bool hasMcEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (em != null && (mcCap >= 99 || em.data == null || em.data.cost <= mcCap)) { hasMcEnemy = true; break; }
                    }
                    if (!hasEmptySlot || !hasMcEnemy)
                    {
                        reason = !hasEmptySlot
                            ? $"🚫 Board is full — [{shortName}] needs an empty slot!"
                            : $"🎯 [{shortName}] needs an eligible enemy monster (Cost <= {mcCap})!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "devour_3")
                {
                    int devCap = v2op.max_cost > 0 ? v2op.max_cost : 3;
                    bool hasDevourEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (em != null && em.data != null && em.data.cost <= devCap) { hasDevourEnemy = true; break; }
                    }
                    if (!hasDevourEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs an enemy monster with Cost <= {devCap}!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "recall_ally" && GetAliveSlots(owner).Count <= 1)
                {
                    reason = $"⚠️ [{shortName}] requires at least 1 other allied monster to recall!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "cleave_enemy" || vk == "aoe_enemy" || vk == "pull_hook" || vk == "recall_enemy")
                {
                    int cnt = vk == "aoe_enemy" ? GetAliveSlots(opponent).Count : GetTargetableEnemySlots(opponent, act).Count;
                    if (cnt == 0)
                    {
                        reason = $"🎯 [{shortName}] needs an enemy monster on the board!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "dmg_face_aether" && owner.power <= 0)
                {
                    reason = $"⚡ [{shortName}] requires at least 1 permanent Aether!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "discard_hand_2aether" && owner.power >= V2CardMechanicsEngine.GetPlayerManaCap(owner))
                {
                    reason = $"🚫 Aether is already at Covenant cap!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "swap_atk_with_enemy")
                {
                    bool hasSwapEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (!em.IsBarrier && !em.IsAtkLocked) { hasSwapEnemy = true; break; }
                    }
                    if (m.IsBarrier || m.IsAtkLocked || !hasSwapEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs an eligible enemy combat monster to swap ATK with!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "polymorph_weak_1t")
                {
                    int pmCap = v2op.cap > 0 ? v2op.cap : 6;
                    bool hasPmEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        var em = es.currentMonster;
                        if (em != null && !em.IsBarrier && (em.data == null || em.data.cost <= pmCap)) { hasPmEnemy = true; break; }
                    }
                    if (!hasPmEnemy)
                    {
                        reason = $"🎯 [{shortName}] needs a non-Barrier enemy monster with Cost <= {pmCap}!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "swap_ally_lanes")
                {
                    if (m.IsLocked || !HasMovableOtherAlly(owner, slotIndex))
                    {
                        reason = $"⚠️ [{shortName}] needs another unlocked allied monster to swap lanes with!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "guard_link_ally" && GetAliveSlots(owner).Count <= 1)
                {
                    reason = $"⚠️ [{shortName}] needs another allied monster to guard!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "push_swap_enemies" && GetAliveSlots(opponent).Count < 2)
                {
                    reason = $"🎯 [{shortName}] requires at least 2 enemy monsters on the battlefield!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "corpse_explosion" && (owner.graveyard == null || owner.graveyard.Count == 0))
                {
                    reason = $"⚠️ [{shortName}] requires at least 1 card in your Graveyard!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "recycle_hand_draw" && (owner.hand == null || owner.hand.Count == 0))
                {
                    reason = $"⚠️ [{shortName}] requires at least 1 card in hand to recycle!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "blood_pact_strike" && owner.currentHp <= Mathf.Max(4, v2op.v1))
                {
                    reason = $"🩸 [{shortName}] requires more Commander HP to pay the Blood Pact!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "tax_enemy_hand" && (opponent.hand == null || opponent.hand.Count == 0) && v2op.v2 <= 0)
                {
                    reason = $"🎯 [{shortName}] requires cards in the opponent's hand!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "grave_empower_self" && (owner.graveyard == null || owner.graveyard.Count < 2))
                {
                    reason = $"⚠️ [{shortName}] requires at least 2 cards in your Graveyard!";
                    return AbilityReadyState.NoValidTarget;
                }
                else if (vk == "copy_ally_to_hand")
                {
                    if (owner.hand != null && owner.hand.Count >= owner.maxHandSize)
                    {
                        reason = $"✋ Hand is full ({owner.hand.Count}/{owner.maxHandSize}) — cannot copy ally!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    bool hasCopyAlly = false;
                    foreach (var al in GetAliveSlots(owner))
                    {
                        if (al != null && al.currentMonster != null && al.currentMonster.spyParasiteDmg <= 0 && al.currentMonster.data != null && al.currentMonster.data.id > 0)
                        { hasCopyAlly = true; break; }
                    }
                    if (!hasCopyAlly)
                    {
                        reason = $"🎯 [{shortName}] requires an allied monster on the battlefield to copy!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
                else if (vk == "copy_enemy_to_hand")
                {
                    if (owner.hand != null && owner.hand.Count >= owner.maxHandSize)
                    {
                        reason = $"✋ Hand is full ({owner.hand.Count}/{owner.maxHandSize}) — cannot copy enemy!";
                        return AbilityReadyState.NoValidTarget;
                    }
                    bool hasCopyEnemy = false;
                    foreach (var es in GetTargetableEnemySlots(opponent, act))
                    {
                        if (es != null && es.currentMonster != null && es.currentMonster.spyParasiteDmg <= 0 && es.currentMonster.data != null && es.currentMonster.data.id > 0)
                        { hasCopyEnemy = true; break; }
                    }
                    if (!hasCopyEnemy)
                    {
                        reason = $"🎯 [{shortName}] requires a targetable enemy monster on the battlefield to copy!";
                        return AbilityReadyState.NoValidTarget;
                    }
                }
            }

            // 1. Sacrifice Preconditions: requires at least 1 other alive ALLY on the battlefield (never enemy-targeted devour_3 or HP-cost blood_pact_strike!)
            bool isSacrificeSkill = (v2op != null)
                ? (v2op.sac || v2op.kind.StartsWith("sac_") || v2op.kind == "absorb_ally_atk" || v2op.kind == "ally_atk_to_def")
                : (act.ToLower().Contains("sacrifice") || act.ToLower().Contains("absorb ally"));
            if (isSacrificeSkill && GetAliveSlots(owner).Count <= 1)
            {
                reason = $"⚠️ [{shortName}] requires at least 1 other allied monster on the battlefield to sacrifice!";
                return AbilityReadyState.NoValidTarget;
            }

            // 2. Summon / Spawn / Revive Preconditions: requires at least 1 empty slot within board limit
            bool isSpawnSkill = (v2op != null)
                ? (v2op.kind == "spawn_token" || v2op.kind == "warrior_call" || v2op.kind == "revive_board" || v2op.spawn != null)
                : (act.Contains("Wrath of Nature") || act.Contains("Graveyard Summoning") || act.Contains("Hive Swarm Call") || act.ToLower().Contains("spawn") || act.ToLower().Contains("summon"));
            bool isReviveSkill = (v2op != null)
                ? (v2op.kind == "revive_board")
                : act.ToLower().Contains("revive");
            if (isReviveSkill && V2CardMechanicsEngine.IsSelfReviveBanned(owner))
            {
                reason = $"🚫 Covenant [{owner.activeCovenant.name}] forbids reviving monsters from your Graveyard!";
                return AbilityReadyState.NoValidTarget;
            }
            if (isSpawnSkill && !hasEmptySlot)
            {
                reason = $"⚠️ Board is full (or capped by Covenant)! Need an open battlefield slot for [{shortName}].";
                return AbilityReadyState.NoValidTarget;
            }

            if (v2op == null && act.Contains("Tactical Relocate"))
            {
                if (m.IsLocked)
                {
                    reason = $"🔒 [{shortName}] is Locked/Rooted — cannot relocate to another slot!";
                    return AbilityReadyState.NoValidTarget;
                }
                if (!hasEmptySlot)
                {
                    reason = $"🚫 Board is full — [{shortName}] needs an empty slot to relocate!";
                    return AbilityReadyState.NoValidTarget;
                }
            }

            // 3. Graveyard Preconditions: requires at least 1 card in graveyard
            bool isGraveSkill = (v2op != null && (v2op.kind == "revive_board" || v2op.kind == "grave_to_hand"))
                                || act.ToLower().Contains("graveyard to hand") || act.ToLower().Contains("revive");
            if (isGraveSkill && owner.graveyard.Count == 0)
            {
                reason = $"⚠️ Graveyard is empty! No fallen cards to retrieve or revive with [{shortName}].";
                return AbilityReadyState.NoValidTarget;
            }

            // 4. Hand Discard Preconditions: requires at least 1 card in hand
            bool isDiscardSkill = (v2op != null && v2op.kind.StartsWith("discard_hand")) || act.ToLower().Contains("discard a card from hand");
            if (isDiscardSkill && owner.hand.Count == 0)
            {
                reason = $"⚠️ Hand is empty! No card to discard for [{shortName}].";
                return AbilityReadyState.NoValidTarget;
            }

            // 5. Leader Healing Preconditions: cannot heal if already at max HP (unless skill also grants DEF/allies buff or evolves)
            bool isHealLeaderSkill = (v2op != null)
                ? (v2op.kind == "heal_leader" && v2op.v2 <= 0 && !(m.isEvolving && m.evoStage < 3))
                : act.ToLower().Contains("heal commander");
            if (isHealLeaderSkill && owner.currentHp >= owner.maxHp)
            {
                reason = $"❤️ Commander is already at maximum health ({owner.maxHp} HP)!";
                return AbilityReadyState.NoValidTarget;
            }

            if (owner.currentMana < manaCost)
            {
                reason = $"❌ Not enough Mana for [{shortName}]! Need {manaCost}💧 Mana, have {owner.currentMana}💧.";
                return AbilityReadyState.NotEnoughMana;
            }

            if (pwrCost > 0 && owner.power < pwrCost)
            {
                reason = $"❌ Not enough Power for [{shortName}]! Need {pwrCost}⚡ Power, have {owner.power}⚡.";
                return AbilityReadyState.NotEnoughPower;
            }

            reason = pwrCost > 0
                ? $"⚡ [{shortName}] Ready (Requires {pwrCost}⚡ Power" + (manaCost > 0 ? $" + {manaCost}💧 Mana" : "") + ")!"
                : $"💧 [{shortName}] Ready ({manaCost}💧 Mana)!";
            return AbilityReadyState.Ready;
        }

        public bool ActivateMonsterAbility(PlayerState player, PlayerState opponent, int slotIndex, out string message)
        {
            var slot = (player != null && slotIndex >= 0 && slotIndex < player.slots.Length) ? player.slots[slotIndex] : null;
            var m = (slot != null && slot.IsOccupied) ? slot.currentMonster : null;
            int chosenSkillIndex = 0;
            if (m != null)
            {
                for (int i = 0; i < m.ActiveSkillCount; i++)
                {
                    if (GetAbilityState(player, opponent, slotIndex, i, out _, out _) == AbilityReadyState.Ready)
                    {
                        chosenSkillIndex = i;
                        break;
                    }
                }
            }
            return ActivateMonsterAbility(player, opponent, slotIndex, chosenSkillIndex, -1, out message);
        }

        public bool ActivateMonsterAbility(PlayerState player, PlayerState opponent, int slotIndex, int skillIndex, int targetSlotIndex, out string message, int secondaryTargetSlotIndex = -1)
        {
            var state = GetAbilityState(player, opponent, slotIndex, skillIndex, out int totalCost, out string reason);
            if (state != AbilityReadyState.Ready)
            {
                message = reason;
                return false;
            }

            var m = player.slots[slotIndex].currentMonster;
            string act = m.actives[skillIndex];
            string shortName = GetShortSkillName(act);
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);

            var targetMode = GetResolvedSkillTargetMode(m, skillIndex, player, opponent);
            if (targetSlotIndex >= 0)
            {
                if (targetMode == AbilityTargetMode.SingleEnemy)
                {
                    bool dmgSingleEmptyFallback = (v2op != null && v2op.kind == "dmg_single" && GetAliveSlots(opponent).Count == 0);
                    if (dmgSingleEmptyFallback)
                    {
                        // Python parity: dmg_single strikes Enemy Commander directly when enemy board is empty!
                        targetSlotIndex = -1;
                    }
                    else
                    {
                    if (targetSlotIndex >= opponent.slots.Length || opponent.slots[targetSlotIndex] == null || !opponent.slots[targetSlotIndex].IsOccupied)
                    {
                        message = $"🎯 Select an occupied ENEMY monster slot to target with [{shortName}]!";
                        return false;
                    }
                    var tMon = opponent.slots[targetSlotIndex].currentMonster;
                    if (tMon == null || !tMon.IsAlive)
                    {
                        message = $"🎯 Selected ENEMY monster slot has no living monster for [{shortName}]!";
                        return false;
                    }
                    if (!SkillTargetsCanHitStealth(act) && tMon.IsStealthed)
                    {
                        message = $"🌫️ [{tMon.data?.name}] has Night Stealth and cannot be targeted directly by [{shortName}]!";
                        return false;
                    }
                    if (tMon.IsAbilityImmune)
                    {
                        message = $"🛡️ [{tMon.data?.name}] has Ability Immunity and cannot be targeted by enemy abilities!";
                        return false;
                    }
                    if (v2op != null && !IsValidExplicitEnemySkillTarget(player, v2op, tMon, shortName, out string enemyRej))
                    {
                        message = enemyRej;
                        return false;
                    }
                    }
                }
                else if (targetMode == AbilityTargetMode.SingleAlly)
                {
                    if (targetSlotIndex >= player.slots.Length || player.slots[targetSlotIndex] == null || !player.slots[targetSlotIndex].IsOccupied)
                    {
                        message = $"✨ Select an occupied ALLIED monster slot to target with [{shortName}]!";
                        return false;
                    }
                    if (!IsValidAllySkillTarget(m, slotIndex, skillIndex, act, player.slots[targetSlotIndex].currentMonster, targetSlotIndex, out string rejectMsg))
                    {
                        message = $"⚠️ [{shortName}]: {rejectMsg}";
                        return false;
                    }
                }
            }

            int actCost = GetActiveSkillCost(player, opponent, slotIndex, act, skillIndex);
            int actPowerCost = GetActiveSkillPowerCost(m, act);
            if (player.currentMana < actCost || player.power < actPowerCost)
            {
                message = reason;
                return false;
            }

            player.currentMana -= actCost;
            player.RecordManaSpent(actCost);
            if (actPowerCost > 0) player.power -= actPowerCost;
            player.usedSkillThisTurn = true;
            m.MarkActiveSkillUsed(skillIndex, player);

            int bonusEff = player.freeSkillBonus;
            player.freeSkillBonus = 0;
            player.freeSkillManaZero = false;
            player.nextSkillDisc1t = 0;
            player.evoNextSkillDisc = 0;
            if (m != null && m.data != null && !string.IsNullOrEmpty(m.data.tribe))
                player.evoNextTribeSkillDisc.Remove(m.data.tribe);
            if (m != null && EvoMechanicsEngine.IsMage(m))
                player.evoFirstMageDisc = 0;
            if (m != null) { m.nextSkillCost1 = false; m.trDeNextSkillDisc = 0; }
            if (player.skillManaRefundRem > 0)
            {
                player.skillManaRefundRem--;
                player.currentMana++;
            }

            if (m.HasPassiveSubstr("Mana Recovery") != null)
            {
                player.currentMana += 1;
            }

            int capCores = 0;
            foreach (var s in player.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster.IsAlive && s.currentMonster.HasPassiveSubstr("Capacitor Core") != null)
                    capCores++;
            }
            if (capCores > 0)
            {
                player.currentMana += Mathf.Min(2, capCores);
            }

            foreach (var s in player.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster.HasPassiveSubstr("Arcane Echo") != null)
                {
                    s.currentMonster.bonusAtk += 3;
                }
            }

            var actV2Check = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            bool isStanceArm = actV2Check != null && (actV2Check.kind == "arm_stance_a" || actV2Check.kind == "arm_stance_b");
            bool isEnemy = (GameManager.Instance != null && player == GameManager.Instance.aiPlayer);
            if (isStanceArm)
            {
                ResolveSingleActive(act, slotIndex, m, player, opponent, bonusEff, showVfx: true, explicitTargetSlot: targetSlotIndex, skillIndex: skillIndex, explicitSecondarySlot: secondaryTargetSlotIndex);
                string colorB = skillIndex == 0 ? "🔵" : "🔴";
                message = isEnemy
                    ? $"❓ Enemy Monster [{m.DisplayName}] armed a Secret Stance!"
                    : $"{colorB} [{m.DisplayName}] armed Hidden {(skillIndex == 0 ? "Stance A" : "Stance B")}!";
                return true;
            }

            var tetherSnap = BattleUIManager.Instance != null
                ? BattleUIManager.Instance.CaptureBoardDiffSnapshot()
                : default;

            int repeats = (m.HasPassiveSubstr("Spell Multiplier") != null && UnityEngine.Random.value < 0.50f) ? 2 : 1;
            for (int r = 0; r < repeats; r++)
            {
                ResolveSingleActive(act, slotIndex, m, player, opponent, bonusEff, showVfx: true, explicitTargetSlot: targetSlotIndex, skillIndex: skillIndex, explicitSecondarySlot: secondaryTargetSlotIndex);
            }

            // Fire slim 0.26s pure-energy tether(s) in Skill 1 Blue or Skill 2 Red toward every affected Monster / Commander!
            if (BattleUIManager.Instance != null)
            {
                Color tetherCol = skillIndex == 0 ? SlotView.Skill1BlueColor : SlotView.Skill2RedColor;
                bool explicitIsHuman = (targetMode == AbilityTargetMode.SingleAlly || targetMode == AbilityTargetMode.TwoAllies || targetMode == AbilityTargetMode.AllyToEmptySlot || targetMode == AbilityTargetMode.EmptySlot) ? !isEnemy : isEnemy;
                BattleUIManager.Instance.FireSkillTethersFromDiff(slotIndex, !isEnemy, tetherSnap, tetherCol, targetSlotIndex, explicitIsHuman);
            }

            // V2.6 Trigger allied board on-ability synergy ping passives (same Element / same Tribe)
            V2CardMechanicsEngine.TriggerV2OnAbilityUsedPassives(player, opponent, m);
            V2CardMechanicsEngine.OnActiveSkillUsedWorldCovenant(player, opponent);

            string colorBadge = skillIndex == 0 ? "🔵" : "🔴";
            string sidePrefix = isEnemy ? "💀 Enemy " : "";
            message = $"{colorBadge} {sidePrefix}Monster #{m.data.name} activated [{shortName}]!";
            return true;
        }

        public int ChooseSmartSkillTargetSlot(string act, int casterSlot, MonsterInstance m, PlayerState player, PlayerState opp, int bonus)
        {
            return ChooseSmartSkillTargetSlot(act, casterSlot, FindActiveSkillIndex(m, act), m, player, opp, bonus);
        }

        public int ChooseSmartSkillTargetSlot(string act, int casterSlot, int skillIndex, MonsterInstance m, PlayerState player, PlayerState opp, int bonus)
        {
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, skillIndex);
            var mode = v2op != null ? GetV2OpTargetMode(v2op) : GetSkillTargetMode(act, player, opp);
            if (mode == AbilityTargetMode.SingleAlly)
            {
                var allies = GetAliveSlots(player);
                if (allies.Count == 0) return casterSlot;

                if (v2op != null && (v2op.kind == "sac_ally_draw2" || v2op.kind == "sac_ally_aether"))
                {
                    BoardSlot weakest = null;
                    int minScore = int.MaxValue;
                    foreach (var a in allies)
                    {
                        if (a == null || a.slotIndex == casterSlot || a.currentMonster == null) continue;
                        var am = a.currentMonster;
                        int tokenBias = IsTokenMonster(am) ? 0 : 10000;
                        int score = tokenBias + (am.baseAtk + am.bonusAtk) + am.currentDef + (am.data != null ? am.data.cost * 3 : 0);
                        if (score < minScore) { minScore = score; weakest = a; }
                    }
                    return weakest != null ? weakest.slotIndex : -1;
                }
                if (v2op != null && v2op.kind == "reposition_ally")
                {
                    BoardSlot bestMov = null;
                    int bestSc = int.MinValue;
                    foreach (var a in allies)
                    {
                        if (a == null || a.slotIndex == casterSlot || a.currentMonster == null || a.currentMonster.IsLocked) continue;
                        bool alreadyFacing = opp.slots != null && a.slotIndex < opp.slots.Length && opp.slots[a.slotIndex] != null && opp.slots[a.slotIndex].IsOccupied;
                        int sc = (alreadyFacing ? 0 : 100) + a.currentMonster.currentDef + a.currentMonster.baseAtk;
                        if (sc > bestSc) { bestSc = sc; bestMov = a; }
                    }
                    return bestMov != null ? bestMov.slotIndex : -1;
                }
                if (v2op != null && v2op.kind == "ally_atk_to_def")
                {
                    BoardSlot bestAtk = null;
                    int maxAtk = 0;
                    foreach (var a in allies)
                    {
                        if (a == null || a.slotIndex == casterSlot || a.currentMonster == null) continue;
                        var am = a.currentMonster;
                        if (am.IsBarrier || am.IsAllAttack) continue;
                        int atk = am.baseAtk + am.bonusAtk;
                        if (atk > maxAtk) { maxAtk = atk; bestAtk = a; }
                    }
                    return bestAtk != null ? bestAtk.slotIndex : -1;
                }
                if (act.Contains("Purging Flame") || act.Contains("Arcane Infusion"))
                {
                    BoardSlot bestDeb = null;
                    int bestVal = int.MinValue;
                    foreach (var a in allies)
                    {
                        var am = a.currentMonster;
                        if (am.burnDmg > 0 || am.poisonDmg > 0 || am.frozenTurns > 0 || am.weakenedTurns > 0 || am.silencedTurns > 0)
                        {
                            int val = am.baseAtk + am.bonusAtk + am.currentDef;
                            if (val > bestVal) { bestVal = val; bestDeb = a; }
                        }
                    }
                    if (bestDeb != null) return bestDeb.slotIndex;
                    var off = GetBestAllyForOffensiveBuff(m, allies);
                    return off?.currentSlot != null ? off.currentSlot.slotIndex : casterSlot;
                }
                if (act.Contains("Safety Bubble") || act.Contains("Sanctified Aegis"))
                {
                    BoardSlot best = null;
                    int bestSc = int.MinValue;
                    bool anyUnbubbled = allies.Exists(a => !a.currentMonster.bubbleShield);
                    foreach (var a in allies)
                    {
                        if (anyUnbubbled && a.currentMonster.bubbleShield) continue;
                        int sc = a.currentMonster.baseAtk + a.currentMonster.bonusAtk + a.currentMonster.data.cost * 3;
                        if (sc > bestSc) { bestSc = sc; best = a; }
                    }
                    return best != null ? best.slotIndex : allies[0].slotIndex;
                }
                if (act.Contains("Hastening Breeze") || act.Contains("Tempest Tailwind"))
                {
                    BoardSlot bestSleep = null;
                    int bestAtk = int.MinValue;
                    foreach (var a in allies)
                    {
                        if (!a.currentMonster.canAttack && a.currentMonster.frozenTurns <= 0)
                        {
                            int atk = a.currentMonster.baseAtk + a.currentMonster.bonusAtk;
                            if (atk > bestAtk) { bestAtk = atk; bestSleep = a; }
                        }
                    }
                    if (bestSleep != null) return bestSleep.slotIndex;
                    var off = GetBestAllyForOffensiveBuff(m, allies);
                    return off?.currentSlot != null ? off.currentSlot.slotIndex : casterSlot;
                }
                if (act.Contains("Energy Surge") || act.Contains("Blessing of Light") || act.Contains("Pack Alpha Roar"))
                {
                    var off = GetBestAllyForOffensiveBuff(m, allies);
                    return off?.currentSlot != null ? off.currentSlot.slotIndex : casterSlot;
                }
                var def = GetBestAllyForDefensiveBuff(m, allies);
                return def?.currentSlot != null ? def.currentSlot.slotIndex : casterSlot;
            }

            if (mode == AbilityTargetMode.SingleEnemy)
            {
                var targetable = GetTargetableEnemySlots(opp, act);
                if (targetable.Count == 0) return -1;
                var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
                int bestSlot = targetable[0].slotIndex;
                float bestScore = float.MinValue;

                foreach (var es in targetable)
                {
                    var em = es.currentMonster;
                    int esAtk = em.baseAtk + em.bonusAtk;
                    float threat = esAtk * 1.6f + em.data.cost * 3.0f + (em.HasActiveSkill ? 8.0f : 0f) + (em.passives != null ? em.passives.Count * 2.5f : 0f);
                    float sc = threat;
                    if (es.slotIndex == casterSlot) sc += 4.0f;

                    if (act.Contains("Volcanic Eruption"))
                    {
                        if (em.currentDef < 30 + bonus) sc += 45.0f + em.currentDef * 1.2f;
                        else if (em.currentDef <= 18 + bonus) sc += 35.0f;
                    }
                    else if (act.Contains("Frost Shatter"))
                    {
                        if (em.frozenTurns > 0) sc += 60.0f + em.currentDef * 1.5f;
                        else if (em.currentDef <= 18 + bonus) sc += 30.0f;
                    }
                    else if (act.Contains("Great Earth Fissure"))
                    {
                        sc += 50.0f + em.currentDef * 1.5f + ((es.slotIndex == 2 || es.slotIndex == 3) ? 8.0f : 0f);
                    }
                    else if (act.Contains("Destructive Ion Cannon"))
                    {
                        int cdmg = 50 + bonus;
                        int overflow = Mathf.Max(0, cdmg - em.currentDef);
                        sc += overflow * 1.4f + (overflow >= opp.currentHp ? 120.0f : 0f);
                    }
                    else if (act.Contains("Ember Blast") || act.Contains("Earthquake Strike") || act.Contains("Tectonic Slam"))
                    {
                        int mainD = (act.Contains("Ember Blast") ? 8 : (act.Contains("Tectonic Slam") ? 11 : 15)) + bonus;
                        int adjD = act.Contains("Ember Blast") ? 8 : 5;
                        if (em.currentDef <= mainD && !em.bubbleShield) sc += 28.0f;
                        foreach (int adj in new[] { es.slotIndex - 1, es.slotIndex + 1 })
                        {
                            if (adj >= 0 && adj < 6 && opp.slots[adj] != null && opp.slots[adj].IsOccupied && opp.slots[adj].currentMonster.IsAlive)
                                sc += 12.0f + (opp.slots[adj].currentMonster.currentDef <= adjD ? 18.0f : 0f);
                        }
                    }
                    else if (act.Contains("Sweeping Cyclone"))
                    {
                        if (!em.HasEarthSteadfastness(activeEnv)) sc += 25.0f + em.data.cost * 5.0f + em.bonusAtk * 2.0f;
                        else if (em.currentDef <= 14 + bonus) sc += 22.0f;
                    }
                    else if (act.Contains("Abyssal Geyser"))
                    {
                        sc += (em.bubbleShield ? 16.0f : 0f) + Mathf.Max(0, em.bonusAtk) * 2.0f + (em.currentDef <= 13 + bonus ? 26.0f : 0f);
                    }
                    else if (act.Contains("Soul Lock") || act.Contains("Static Jolt"))
                    {
                        if (em.silencedTurns == 0) sc += em.ActiveSkillCount * 18.0f + (em.passives != null ? em.passives.Count * 10.0f : 0f);
                        else sc -= 25.0f;
                    }
                    else if (act.Contains("Ice Spear") || act.Contains("Cryo Lance") || act.Contains("Strangling Roots") || act.Contains("Spectral Terror") || act.Contains("Water Vortex"))
                    {
                        if (em.frozenTurns == 0 && em.canAttack) sc += 20.0f + esAtk * 0.8f;
                    }
                    else if (act.Contains("Elemental Shift") || act.Contains("Blighted Fang"))
                    {
                        if (em.weakenedTurns == 0) sc += 18.0f + esAtk * 0.8f;
                    }
                    else
                    {
                        int dmg = 15 + bonus;
                        if (em.currentDef <= dmg && !em.bubbleShield) sc += 32.0f;
                    }

                    if (sc > bestScore)
                    {
                        bestScore = sc;
                        bestSlot = es.slotIndex;
                    }
                }
                return bestSlot;
            }

            return -1;
        }

        public void ExecuteActiveSkills(PlayerState player, PlayerState opponent)
        {
            if (player.currentMana <= 0 && player.power <= 0) return;

            for (int slot = 0; slot < 6; slot++)
            {
                TryExecuteSlotActiveSkill(player, opponent, slot);
                if (player.currentMana <= 0 && player.power <= 0) break;
            }
        }

        /// <summary>
        /// Steps through the AI/player's monster active skills one by one, refreshing UI and playing clear visual cast banners so the player sees every enemy skill activation.
        /// </summary>
        public System.Collections.IEnumerator ExecuteActiveSkillsAnimated(PlayerState player, PlayerState opponent)
        {
            if (player == null || (player.currentMana <= 0 && player.power <= 0)) yield break;

            for (int slot = 0; slot < 6; slot++)
            {
                if (!player.IsAlive || !opponent.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                    yield break;

                var pSlot = player.slots[slot];
                if (pSlot == null || !pSlot.IsOccupied) continue;
                var m = pSlot.currentMonster;
                if (m == null || !m.IsAlive || m.silencedTurns > 0 || m.frozenTurns > 0 || !m.HasActiveSkill)
                    continue;

                int skillCount = m.ActiveSkillCount;
                for (int sIdx = 0; sIdx < skillCount; sIdx++)
                {
                    if (!player.IsAlive || !opponent.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                        yield break;

                    if (pSlot.currentMonster == null || !m.IsAlive) break;
                    if (m.IsActiveSkillUsed(sIdx, player)) continue;

                    string actText = m.actives[sIdx];
                    int targetSlot = ChooseSmartSkillTargetSlot(actText, slot, sIdx, m, player, opponent, player.freeSkillBonus);
                    if (ActivateMonsterAbility(player, opponent, slot, sIdx, targetSlot, out string msg))
                    {
                        if (MonsterCardGame.Audio.SoundManager.Instance != null)
                        {
                            MonsterCardGame.Audio.SoundManager.Instance.PlayMonsterSkill(m.data);
                        }
                        if (BattleUIManager.Instance != null)
                        {
                            BattleUIManager.Instance.NotifyAIMonsterSkillActivated(player, slot, m, sIdx, actText, msg);
                            BattleUIManager.Instance.UpdateUI();
                        }
                        if (!player.IsAlive || !opponent.IsAlive)
                        {
                            GameManager.Instance?.CheckGameOver();
                            yield break;
                        }
                        yield return new WaitForSeconds(0.95f);
                    }

                    if (player.currentMana <= 0 && player.power <= 0) break;
                }

                if (player.currentMana <= 0 && player.power <= 0) break;
            }
        }

        private bool TryExecuteSlotActiveSkill(PlayerState player, PlayerState opponent, int slot)
        {
            var pSlot = player.slots[slot];
            if (pSlot == null || !pSlot.IsOccupied) return false;
            var m = pSlot.currentMonster;
            if (!m.IsAlive || m.silencedTurns > 0 || m.frozenTurns > 0 || !m.HasActiveSkill)
                return false;

            bool anyActivated = false;
            for (int sIdx = 0; sIdx < m.ActiveSkillCount; sIdx++)
            {
                if (m.IsActiveSkillUsed(sIdx, player)) continue;
                string actText = m.actives[sIdx];
                int targetSlot = ChooseSmartSkillTargetSlot(actText, slot, sIdx, m, player, opponent, player.freeSkillBonus);
                if (ActivateMonsterAbility(player, opponent, slot, sIdx, targetSlot, out string msg))
                {
                    anyActivated = true;
                    if (MonsterCardGame.Audio.SoundManager.Instance != null)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance.PlayMonsterSkill(m.data);
                    }
                    if (BattleUIManager.Instance != null)
                    {
                        BattleUIManager.Instance.NotifyAIMonsterSkillActivated(player, slot, m, sIdx, actText, msg);
                    }
                }
            }
            return anyActivated;
        }

        private List<BoardSlot> GetAliveSlots(PlayerState p)
        {
            var list = new List<BoardSlot>();
            if (p == null || p.slots == null) return list;
            foreach (var s in p.slots)
            {
                if (s != null && s.IsOccupied) list.Add(s);
            }
            return list;
        }

        private static bool IsValidExplicitEnemySkillTarget(PlayerState player, V2CardMechanicsEngine.V2OpItem v2op, MonsterInstance tMon, string shortName, out string rejectReason)
        {
            rejectReason = string.Empty;
            if (v2op == null || tMon == null) return true;
            switch (v2op.kind)
            {
                case "devour_3":
                {
                    int maxCost = v2op.max_cost > 0 ? v2op.max_cost : 3;
                    if (tMon.data == null || tMon.data.cost > maxCost)
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] exceeds Cost <= {maxCost} limit!";
                        return false;
                    }
                    return true;
                }
                case "mind_control_temp":
                {
                    if (!V2CardMechanicsEngine.CanAddMonsterToBoard(player))
                    {
                        rejectReason = $"🚫 [{shortName}]: Allied battlefield is full or capped!";
                        return false;
                    }
                    int cap = v2op.cap > 0 ? v2op.cap : 99;
                    if (cap < 99 && tMon.data != null && tMon.data.cost > cap)
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] exceeds Cost <= {cap} limit!";
                        return false;
                    }
                    return true;
                }
                case "flip_enemy_stats":
                    if (tMon.IsBarrier || tMon.IsAtkLocked || V2CardMechanicsEngine.UnitHasPassiveKind(tMon, "spell_immune"))
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] cannot have stats flipped!";
                        return false;
                    }
                    return true;
                case "swap_atk_with_enemy":
                    if (tMon.IsBarrier || tMon.IsAtkLocked)
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] cannot have ATK swapped!";
                        return false;
                    }
                    return true;
                case "polymorph_weak_1t":
                {
                    int pmCap = v2op.cap > 0 ? v2op.cap : 6;
                    if (tMon.IsBarrier || (tMon.data != null && tMon.data.cost > pmCap))
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] cannot be polymorphed (requires non-Barrier Cost <= {pmCap})!";
                        return false;
                    }
                    return true;
                }
                case "mirror_enemy_exact":
                    if (tMon.IsBarrier)
                    {
                        rejectReason = $"⚠️ [{shortName}]: Cannot mirror a Barrier [{tMon.data?.name}]!";
                        return false;
                    }
                    return true;
                case "betray_commander":
                    if (tMon.IsBarrier || V2CardMechanicsEngine.UnitHasPassiveKind(tMon, "spell_immune") || (tMon.baseAtk + tMon.bonusAtk) <= 0)
                    {
                        rejectReason = $"⚠️ [{shortName}]: [{tMon.data?.name}] is invalid for betrayal!";
                        return false;
                    }
                    return true;
                default:
                    return true;
            }
        }

        private BoardSlot GetEnemyTarget(int preferredSlot, List<BoardSlot> enemies, PlayerState opponent, bool preferMaxAtk = false, int explicitTargetSlot = -1)
        {
            if (explicitTargetSlot >= 0)
            {
                if (opponent != null && explicitTargetSlot < opponent.slots.Length &&
                    opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied &&
                    opponent.slots[explicitTargetSlot].currentMonster != null && opponent.slots[explicitTargetSlot].currentMonster.IsAlive &&
                    !opponent.slots[explicitTargetSlot].currentMonster.IsAbilityImmune)
                {
                    return opponent.slots[explicitTargetSlot];
                }
                return null;
            }
            if (enemies == null || enemies.Count == 0) return null;
            var filtered = new List<BoardSlot>();
            foreach (var e in enemies)
            {
                if (e != null && e.IsOccupied && e.currentMonster != null && e.currentMonster.IsAlive &&
                    !e.currentMonster.IsAbilityImmune && !e.currentMonster.IsStealthed)
                {
                    filtered.Add(e);
                }
            }
            if (filtered.Count == 0) return null;
            if (preferredSlot >= 0 && preferredSlot < 6 && opponent.slots[preferredSlot] != null && opponent.slots[preferredSlot].IsOccupied &&
                filtered.Contains(opponent.slots[preferredSlot]))
            {
                return opponent.slots[preferredSlot];
            }

            if (preferMaxAtk)
            {
                BoardSlot best = filtered[0];
                int bestAtk = -1;
                foreach (var e in filtered)
                {
                    int atk = e.currentMonster.baseAtk + e.currentMonster.bonusAtk;
                    if (atk > bestAtk)
                    {
                        bestAtk = atk;
                        best = e;
                    }
                }
                return best;
            }

            return filtered[0];
        }

        private MonsterInstance GetAllyTarget(MonsterInstance self, List<BoardSlot> allies, PlayerState player, bool offensive, int explicitTargetSlot = -1)
        {
            if (explicitTargetSlot >= 0)
            {
                if (player != null && explicitTargetSlot < player.slots.Length &&
                    player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied &&
                    player.slots[explicitTargetSlot].currentMonster != null && player.slots[explicitTargetSlot].currentMonster.IsAlive)
                {
                    return player.slots[explicitTargetSlot].currentMonster;
                }
                return null;
            }
            return offensive ? GetBestAllyForOffensiveBuff(self, allies) : GetBestAllyForDefensiveBuff(self, allies);
        }

        private MonsterInstance GetBestAllyForOffensiveBuff(MonsterInstance self, List<BoardSlot> allies)
        {
            MonsterInstance best = self;
            int bestScore = -1;
            foreach (var al in allies)
            {
                var am = al.currentMonster;
                int score = (am.baseAtk + am.bonusAtk) + (am.canAttack ? 15 : 0);
                if (score > bestScore)
                {
                    bestScore = score;
                    best = am;
                }
            }
            return best;
        }

        private MonsterInstance GetBestAllyForDefensiveBuff(MonsterInstance self, List<BoardSlot> allies)
        {
            MonsterInstance best = self;
            int bestMissingOrLowest = int.MinValue;
            foreach (var al in allies)
            {
                var am = al.currentMonster;
                int missing = Mathf.Max(0, am.baseDef - am.currentDef);
                int score = missing * 2 + (50 - Mathf.Min(50, am.currentDef));
                if (score > bestMissingOrLowest)
                {
                    bestMissingOrLowest = score;
                    best = am;
                }
            }
            return best;
        }

        public void SpawnSlotStatusVfx(bool targetIsHuman, int slotIdx, string label, Color color)
        {
            if (BattleUIManager.Instance == null) return;
            var sv = BattleUIManager.Instance.GetSlotView(slotIdx, targetIsHuman);
            if (sv == null) return;
            if (!string.IsNullOrEmpty(label) &&
                (label.IndexOf("EVAD", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                 label.IndexOf("DODGE", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                 label.IndexOf("PHASED", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                 label.IndexOf("ETHEREAL", System.StringComparison.OrdinalIgnoreCase) >= 0))
            {
                sv.PlayDodgeVanishFeedback();
                return; // Sidestep + vanish animation speaks for itself — zero floating text clutter!
            }
            var canvas = BattleUIManager.Instance.GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                BattleUIManager.Instance.StartCoroutine(BattleAnimations.AnimateFloatingStatus(canvas.transform, sv.transform.position, label, color));
            }
        }

        private void SpawnLeaderStatusVfx(bool targetIsHuman, string label, Color color, bool isHeal = false, int healAmt = 0)
        {
            if (BattleUIManager.Instance == null) return;
            var leaderTr = BattleUIManager.Instance.GetLeaderTransform(targetIsHuman);
            if (leaderTr == null) return;
            var canvas = BattleUIManager.Instance.GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                if (isHeal && healAmt > 0)
                {
                    BattleUIManager.Instance.StartCoroutine(BattleAnimations.AnimateFloatingHeal(canvas.transform, leaderTr.position, healAmt));
                }
                else
                {
                    BattleUIManager.Instance.StartCoroutine(BattleAnimations.AnimateFloatingStatus(canvas.transform, leaderTr.position, label, color));
                }
            }
        }

        private int SpawnTokensOnFlanks(PlayerState owner, CardData tokenProto, bool canAttackImmediately)
        {
            int spawned = 0;
            int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            bool isHuman = GameManager.Instance != null && (owner == GameManager.Instance.humanPlayer);
            var gm = GameManager.Instance;
            var opponent = (gm != null && owner != null) ? (owner == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            int maxBoard = V2CardMechanicsEngine.GetMaxBoardSlots(owner);

            foreach (int ws in new[] { 0, 1, 4, 5 })
            {
                if (V2CardMechanicsEngine.CountAliveBoardMonsters(owner) >= maxBoard) break;
                if (owner.slots[ws] != null && !owner.slots[ws].IsOccupied && spawned < 2)
                {
                    var token = new MonsterInstance(tokenProto, turn);
                    token.canAttack = canAttackImmediately;
                    owner.slots[ws].PlaceMonster(token);
                    V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(owner, opponent, ws, token);
                    spawned++;
                    SpawnSlotStatusVfx(isHuman, ws, "✨ SUMMONED!", MonsterArtLoader.GetElementColor(tokenProto.element));
                }
            }
            return spawned;
        }

        private void ApplyV2SkillStatusFx(MonsterInstance target, string fx, int val, int dur, bool targetIsHuman, int slotIdx, bool showVfx, PlayerState caster = null)
        {
            if (target == null || !target.IsAlive || string.IsNullOrEmpty(fx)) return;
            bool blockDots = V2CardMechanicsEngine.IsSelfDotsBanned(caster);
            switch (fx)
            {
                case "burn":
                    var tgtOwB = GameManager.Instance != null ? (targetIsHuman ? GameManager.Instance.humanPlayer : GameManager.Instance.aiPlayer) : null;
                    if (blockDots || V2CardMechanicsEngine.IsUnitImmuneToBurnFreeze(tgtOwB, target)) break;
                    target.burnDmg = 6;
                    target.burnTurns = Mathf.Max(target.burnTurns, dur > 0 ? dur : 2);
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "🔥 BURN 6", new Color(1f, 0.45f, 0.15f));
                    break;
                case "poison":
                    if (blockDots) break;
                    target.poisonDmg = 3;
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "☠️ POISON 3", new Color(0.45f, 0.92f, 0.30f));
                    break;
                case "bleed":
                    if (blockDots || target.IsBarrier) break;
                    target.bleedDmg = 5;
                    target.bleedTurns = Mathf.Max(target.bleedTurns, dur > 0 ? dur : 3);
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "🩸 BLEED 5", new Color(0.95f, 0.22f, 0.28f));
                    break;
                case "contagion":
                    if (blockDots || target.IsBarrier || target.contagionTurns > 0) break;
                    target.contagionTurns = 4;
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "🦠 CONTAGION 2", new Color(0.55f, 0.85f, 0.20f));
                    break;
                case "freeze":
                    var tgtOwF = GameManager.Instance != null ? (targetIsHuman ? GameManager.Instance.humanPlayer : GameManager.Instance.aiPlayer) : null;
                    if (V2CardMechanicsEngine.IsUnitImmuneToBurnFreeze(tgtOwF, target)) break;
                    target.frozenTurns = Mathf.Max(target.frozenTurns, Mathf.Max(1, dur));
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "❄️ FROZEN!", new Color(0.55f, 0.88f, 1f));
                    break;
                case "silence":
                    var tgtOwS = GameManager.Instance != null ? (targetIsHuman ? GameManager.Instance.humanPlayer : GameManager.Instance.aiPlayer) : null;
                    if (V2CardMechanicsEngine.IsUnitBarrierSilenceImmune(tgtOwS, target)) break;
                    target.silencedTurns = Mathf.Max(target.silencedTurns, Mathf.Max(1, dur));
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "🔇 SILENCED!", new Color(0.75f, 0.65f, 0.95f));
                    break;
                case "root":
                    target.rootedTurns = Mathf.Max(target.rootedTurns, Mathf.Max(1, dur));
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, "🌿 ROOTED!", new Color(0.35f, 0.85f, 0.45f));
                    break;
                case "weaken":
                    target.weakenedAtkFlat += Mathf.Max(2, val);
                    if (showVfx) SpawnSlotStatusVfx(targetIsHuman, slotIdx, $"⬇️ -{Mathf.Max(2, val)} ATK", new Color(0.88f, 0.65f, 0.35f));
                    break;
            }
        }

        /// <summary>
        /// Executes ALL 25 Arena_Lab_V2 structured monster active skills 1-to-1 with `battle_engine.py::_use_active_skill()`.
        /// Returns true if the monster has a V2 structured active skill so it NEVER falls back to legacy +5/+15!
        /// </summary>
        private bool TryResolveV2ActiveSkill(
            V2CardMechanicsEngine.V2OpItem op,
            int slot,
            MonsterInstance m,
            PlayerState player,
            PlayerState opponent,
            int bonusEff,
            bool showVfx,
            int explicitTargetSlot,
            int explicitSecondarySlot = -1)
        {
            if (op == null || string.IsNullOrEmpty(op.kind)) return false;
            if (op.kind.StartsWith("evo_"))
                return EvoMechanicsEngine.ExecuteEvoActive(player, opponent, slot, m, op, explicitTargetSlot);
            if (op.kind.StartsWith("mon_"))
                return MonsterMechanicsEngine.ExecuteActive(player, opponent, m, op, explicitTargetSlot);
            if (op.kind.StartsWith("tr_"))
                return TribeMechanicsEngine.ExecuteActive(player, opponent, m, op, explicitTargetSlot);

            var enemies = GetAliveSlots(opponent);
            var allies = GetAliveSlots(player);
            bool playerIsHuman = GameManager.Instance != null && (player == GameManager.Instance.humanPlayer);
            bool oppIsHuman = !playerIsHuman;
            int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

            int covSkillBonus = 0;
            if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(player))
            {
                var cov = V2CardMechanicsEngine.GetCovenantOps(player.activeCovenant);
                if (cov != null) covSkillBonus = cov.rew_skill_power;
            }
            // Pure-Positive Environment Rule: ZERO active skill power bonuses or foreign penalties from Environments!
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
            int leaderSkillBonus = V2CardMechanicsEngine.GetLeaderSkillPowerBonus(player, m);
            int bonus = bonusEff + covSkillBonus + leaderSkillBonus;
            int v1 = op.v1;
            int v2 = op.v2;
            int ampBh = V2CardMechanicsEngine.GetLeaderSkillBuffHealAmp(player, m);
            if (ampBh > 0 && (op.kind == "heal_leader" || op.kind == "buff_ally" || op.kind == "aoe_ally" ||
                op.kind == "buff_center" || op.kind == "heal_ally" || op.kind == "heal_self" || op.kind == "heal_all_allies"))
            {
                if (v1 > 0) v1 += ampBh;
                if (v2 > 0) v2 += ampBh;
            }
            v1 = V2CardMechanicsEngine.ApplyCovenantSkillPowerScale(player, v1);
            v2 = V2CardMechanicsEngine.ApplyCovenantSkillPowerScale(player, v2);
            int ccExtra = V2CardMechanicsEngine.GetLeaderSkillCcBonusRounds(player, m);
            if (ccExtra > 0 && (op.fx == "freeze" || op.fx == "silence" || op.fx == "root" || op.fx == "blind" || op.fx == "sleep" || op.fx == "anti_heal" || op.fx == "burn" || op.fx == "bleed" || op.fx == "contagion" || op.root || op.silence))
            {
                op = op.ShallowClone();
                op.dur = Mathf.Max(1, op.dur) + ccExtra;
            }

            switch (op.kind)
            {
                case "dmg_single":
                {
                    int dmg = Mathf.Max(1, v1 + bonus);
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        int preDef = tm.currentDef;
                        DealSpellOrSkillDamage(ts.slotIndex, tm, dmg, m, opponent, player, true, showVfx);
                        int dealt = Mathf.Max(0, preDef - (tm.IsAlive ? tm.currentDef : 0));
                        if (op.exec_below > 0 && tm.IsAlive && tm.currentDef <= op.exec_below)
                        {
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "💀 EXECUTED!", new Color(1f, 0.25f, 0.25f));
                            tm.currentDef = 0;
                            HandleMonsterDeath(opponent, player, ts.slotIndex, tm, m);
                        }
                        if (op.leech > 0 && dealt > 0)
                        {
                            int lh = V2CardMechanicsEngine.StrictRoundPct(dealt, op.leech);
                            if (lh > 0)
                            {
                                player.HealLeader(lh, opponent);
                                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{lh} HP", Color.green, true, lh);
                            }
                        }
                        if (!string.IsNullOrEmpty(op.fx) && tm.IsAlive)
                            ApplyV2SkillStatusFx(tm, op.fx, v2, op.dur, oppIsHuman, ts.slotIndex, showVfx, player);
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(dmg);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmg} HP", new Color(1f, 0.35f, 0.25f));
                    }
                    if (op.heal_hp > 0)
                    {
                        player.HealLeader(op.heal_hp, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{op.heal_hp} HP", Color.green, true, op.heal_hp);
                    }
                    if (op.self_def > 0)
                    {
                        m.ApplyPermBuff(0, op.self_def);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"+{op.self_def} DEF", Color.cyan);
                    }
                    return true;
                }

                case "aoe_enemy":
                {
                    int dmg = Mathf.Max(1, v1 + bonus);
                    foreach (var es in new List<BoardSlot>(enemies))
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive) continue;
                        var em = es.currentMonster;
                        int preDef = em.currentDef;
                        DealSpellOrSkillDamage(es.slotIndex, em, dmg, m, opponent, player, true, showVfx, isAoe: true);
                        int dealt = Mathf.Max(0, preDef - (em.IsAlive ? em.currentDef : 0));
                        if (op.leech > 0 && dealt > 0)
                        {
                            player.HealLeader(dealt, opponent);
                        }
                        if (!string.IsNullOrEmpty(op.fx) && em.IsAlive)
                            ApplyV2SkillStatusFx(em, op.fx, v2, op.dur, oppIsHuman, es.slotIndex, showVfx, player);
                        if (op.weaken > 0 && em.IsAlive)
                            em.weakenedAtkFlat += op.weaken;
                    }
                    if (op.cleanse)
                    {
                        m.burnDmg = 0; m.poisonDmg = 0; m.bleedDmg = 0; m.frozenTurns = 0; m.silencedTurns = 0; m.weakenedTurns = 0;
                    }
                    return true;
                }

                case "cleave_enemy":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null)
                    {
                        int dmg = Mathf.Max(1, v1 + bonus);
                        for (int sl = ts.slotIndex - 1; sl <= ts.slotIndex + 1; sl++)
                        {
                            if (sl < 0 || sl >= 6 || opponent.slots[sl] == null || !opponent.slots[sl].IsOccupied) continue;
                            var em = opponent.slots[sl].currentMonster;
                            if (em == null || !em.IsAlive) continue;
                            int hd = (sl == ts.slotIndex) ? dmg : Mathf.Max(1, dmg / 2);
                            DealSpellOrSkillDamage(sl, em, hd, m, opponent, player, true, showVfx, isAoe: true);
                            if (!string.IsNullOrEmpty(op.fx) && em.IsAlive)
                                ApplyV2SkillStatusFx(em, op.fx, v2, op.dur, oppIsHuman, sl, showVfx, player);
                        }
                    }
                    if (op.heal_hp > 0)
                    {
                        player.HealLeader(op.heal_hp, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{op.heal_hp} HP", Color.green, true, op.heal_hp);
                    }
                    if (op.self_def > 0)
                    {
                        m.ApplyPermBuff(0, op.self_def);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"+{op.self_def} DEF", Color.cyan);
                    }
                    return true;
                }

                case "buff_ally":
                {
                    MonsterInstance targetAlly = null;
                    int tSlot = slot;
                    if (explicitTargetSlot >= 0)
                    {
                        if (explicitTargetSlot < 6 && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        {
                            targetAlly = player.slots[explicitTargetSlot].currentMonster;
                            tSlot = explicitTargetSlot;
                        }
                    }
                    else
                    {
                        targetAlly = m;
                    }
                    if (targetAlly == null || !targetAlly.IsAlive) return true;
                    int addAtk = op.atk;
                    int addDef = op.deff + (op.deff > 0 ? bonus : 0);
                    if (addAtk > 0 || addDef > 0) targetAlly.ApplyPermBuff(addAtk, addDef);
                    if (op.cleanse)
                    {
                        targetAlly.burnDmg = 0; targetAlly.poisonDmg = 0; targetAlly.bleedDmg = 0;
                        targetAlly.frozenTurns = 0; targetAlly.silencedTurns = 0; targetAlly.weakenedTurns = 0;
                    }
                    if (op.haste && !targetAlly.IsBarrier) { targetAlly.canAttack = true; targetAlly.hasHaste = true; }
                    if (op.self_dmg > 0) player.TakeLeaderDamage(op.self_dmg);
                    if (showVfx)
                    {
                        string lbl = (addAtk > 0 && addDef > 0) ? $"+{addAtk} ATK / +{addDef} DEF"
                            : (addAtk > 0 ? $"+{addAtk} ATK" : (addDef > 0 ? $"+{addDef} DEF" : "✨ BUFFED!"));
                        if (op.haste) lbl += " ⚡BLITZ";
                        if (op.cleanse) lbl += " ✨CLEANSE";
                        SpawnSlotStatusVfx(playerIsHuman, tSlot, lbl, new Color(0.45f, 1f, 0.65f));
                    }
                    return true;
                }

                case "aoe_ally":
                {
                    int addAtk = op.atk;
                    int addDef = op.deff + (op.deff > 0 ? bonus : 0);
                    foreach (var aslot in allies)
                    {
                        var au = aslot.currentMonster;
                        if (au == null || !au.IsAlive) continue;
                        if (addAtk > 0 || addDef > 0) au.ApplyPermBuff(addAtk, addDef);
                        if (op.cleanse)
                        {
                            au.burnDmg = 0; au.poisonDmg = 0; au.bleedDmg = 0;
                            au.frozenTurns = 0; au.silencedTurns = 0; au.weakenedTurns = 0;
                        }
                        if (op.haste && !au.IsBarrier) { au.canAttack = true; au.hasHaste = true; }
                        if (showVfx)
                        {
                            string lbl = (addAtk > 0 && addDef > 0) ? $"+{addAtk}/+{addDef}"
                                : (addAtk > 0 ? $"+{addAtk} ATK" : (addDef > 0 ? $"+{addDef} DEF" : "✨ CLEANSE"));
                            SpawnSlotStatusVfx(playerIsHuman, aslot.slotIndex, lbl, new Color(0.45f, 1f, 0.72f));
                        }
                    }
                    if (op.hp > 0)
                    {
                        int hAmt = op.hp + bonus;
                        player.HealLeader(hAmt, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{hAmt} HP", Color.green, true, hAmt);
                    }
                    return true;
                }

                case "heal_leader":
                {
                    int hAmt = Mathf.Max(1, v1 + bonus);
                    player.HealLeader(hAmt, opponent);
                    if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{hAmt} HP", Color.green, true, hAmt);
                    if (v2 > 0)
                    {
                        m.ApplyPermBuff(0, v2);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"+{v2} DEF", Color.cyan);
                    }
                    if (op.cleanse)
                    {
                        m.burnDmg = 0; m.poisonDmg = 0; m.bleedDmg = 0; m.frozenTurns = 0; m.silencedTurns = 0;
                    }
                    return true;
                }

                case "dmg_leader":
                {
                    int dmg = Mathf.Max(1, v1 + bonus);
                    opponent.TakeLeaderDamage(dmg);
                    if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmg} HP 🔥", new Color(1f, 0.35f, 0.20f));
                    if (op.heal > 0)
                    {
                        player.HealLeader(op.heal, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{op.heal} HP", Color.green, true, op.heal);
                    }
                    if (op.double_burn)
                    {
                        foreach (var es in enemies)
                            if (es.currentMonster.burnDmg > 0)
                                es.currentMonster.burnDmg = Mathf.Min(30, es.currentMonster.burnDmg * 2);
                    }
                    return true;
                }

                case "spawn_token":
                {
                    int cnt = Mathf.Max(1, op.count > 0 ? op.count : 1);
                    int tAtk = Mathf.Max(2, v1);
                    int tDef = Mathf.Max(2, v2 > 0 ? v2 : v1);
                    for (int ti = 0; ti < cnt; ti++)
                    {
                        var tok = V2CardMechanicsEngine.SpawnRealCatalogMonster(player, opponent, op.spawn_id, haste: op.haste,
                            fallbackAtk: tAtk, fallbackDef: tDef, fallbackName: "Summoned Spawn",
                            fallbackTribe: m.data != null ? m.data.tribe : "Insects");
                        if (tok == null) break;
                        if (showVfx && tok.currentSlot != null)
                            SpawnSlotStatusVfx(playerIsHuman, tok.currentSlot.slotIndex, $"✨ {tok.data.name}!", Color.yellow);
                    }
                    return true;
                }

                case "gain_temp_mana":
                {
                    int gain = Mathf.Max(1, v1);
                    player.currentMana += gain;
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"+{gain} 💧 MANA", new Color(0.35f, 0.80f, 1f));
                    if (v2 > 0)
                    {
                        player.HealLeader(v2, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{v2} HP", Color.green, true, v2);
                    }
                    return true;
                }

                case "drain_enemy_mana":
                {
                    int drain = Mathf.Max(1, v1);
                    opponent.currentMana = Mathf.Max(0, opponent.currentMana - drain);
                    if (v2 > 0)
                    {
                        int d = v2 + bonus;
                        opponent.TakeLeaderDamage(d);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{drain} MANA / -{d} HP", new Color(0.75f, 0.35f, 1f));
                    }
                    else if (showVfx)
                    {
                        SpawnLeaderStatusVfx(oppIsHuman, $"-{drain} 💧 MANA", new Color(0.75f, 0.35f, 1f));
                    }
                    return true;
                }

                case "detonate_dots":
                {
                    // Option A Locked Detonate DoTs: Burn=12, Bleed=10, Poison=9, Contagion=6 (consumes detonated DoTs)
                    foreach (var es in new List<BoardSlot>(enemies))
                    {
                        var em = es.currentMonster;
                        if (em == null || !em.IsAlive) continue;
                        int dotSum =
                            (em.burnDmg > 0 ? 12 : 0) +
                            (em.bleedDmg > 0 ? 10 : 0) +
                            (em.poisonDmg > 0 ? 9 : 0) +
                            (em.contagionTurns > 0 ? 6 : 0);
                        if (dotSum > 0 || v1 > 0)
                        {
                            if (dotSum > 0)
                            {
                                em.burnDmg = 0; em.burnTurns = 0;
                                em.bleedDmg = 0; em.bleedTurns = 0;
                                em.poisonDmg = 0;
                                em.contagionTurns = 0;
                            }
                            int burst = dotSum + Mathf.Max(0, v1 + bonus);
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, $"💥 DETONATE -{burst}", new Color(1f, 0.40f, 0.15f));
                            DealSpellOrSkillDamage(es.slotIndex, em, burst, m, opponent, player, true, showVfx);
                        }
                    }
                    return true;
                }

                case "recall_enemy":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null)
                    {
                        var em = ts.currentMonster;
                        if (v1 > 0) DealSpellOrSkillDamage(ts.slotIndex, em, v1 + bonus, m, opponent, player, true, showVfx);
                        if (em.IsAlive && !em.IsLocked && (op.cap <= 0 || em.data.cost <= op.cap))
                        {
                            if (opponent.hand.Count < opponent.maxHandSize) opponent.hand.Add(em.data);
                            ts.ClearSlot();
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "↩️ RECALLED!", new Color(0.70f, 0.90f, 1f));
                        }
                    }
                    return true;
                }

                case "recall_ally":
                {
                    int tSlot = explicitTargetSlot >= 0 ? explicitTargetSlot : slot;
                    var aSlot = (tSlot >= 0 && tSlot < 6) ? player.slots[tSlot] : null;
                    if (aSlot != null && aSlot.IsOccupied && aSlot.currentMonster != null)
                    {
                        var au = aSlot.currentMonster;
                        if (player.hand.Count < player.maxHandSize) player.hand.Add(au.data);
                        aSlot.ClearSlot();
                        if (v1 > 0) player.HealLeader(v1, opponent);
                        if (op.mana > 0) player.currentMana += op.mana;
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, tSlot, "↩️ RETURNED TO HAND", Color.cyan);
                    }
                    return true;
                }

                case "double_skill_1t":
                {
                    int tSlot = explicitTargetSlot >= 0 ? explicitTargetSlot : slot;
                    var aSl = (tSlot >= 0 && tSlot < 6) ? player.slots[tSlot] : null;
                    var au = (aSl != null && aSl.IsOccupied) ? aSl.currentMonster : null;
                    if (au != null && !au.IsBarrier) au.doubleSkillOneTurn = true;
                    if (au != null && !au.IsBarrier && v1 > 0) player.freeSkillBonus += v1;
                    if (au != null && !au.IsBarrier && showVfx) SpawnSlotStatusVfx(playerIsHuman, tSlot, "⚡ 2x SKILL THIS TURN!", Color.yellow);
                    return true;
                }

                case "grant_double_strike":
                {
                    int tSlot = explicitTargetSlot >= 0 ? explicitTargetSlot : slot;
                    var aSl = (tSlot >= 0 && tSlot < 6) ? player.slots[tSlot] : null;
                    var au = (aSl != null && aSl.IsOccupied) ? aSl.currentMonster : null;
                    if (au != null && !au.IsBarrier)
                    {
                        au.doubleStrike = true;
                        if (v1 > 0) au.ApplyPermBuff(v1, 0);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, tSlot, $"⚔️ DOUBLE STRIKE (+{v1})", Color.yellow);
                    }
                    return true;
                }

                case "revive_board":
                {
                    if (V2CardMechanicsEngine.IsSelfReviveBanned(player)) return true;
                    BoardSlot emptySl = V2CardMechanicsEngine.FindEmptySlotRespectingCap(player);
                    if (emptySl != null && player.graveyard != null)
                    {
                        CardData bestDead = null;
                        for (int gi = player.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var g = player.graveyard[gi];
                            if (g != null && g.cardType == CardType.Monster && (op.cap <= 0 || g.cost <= op.cap))
                            {
                                if (bestDead == null || g.cost > bestDead.cost) bestDead = g;
                            }
                        }
                        if (bestDead != null)
                        {
                            player.graveyard.Remove(bestDead);
                            var rev = new MonsterInstance(bestDead, turn);
                            if (v1 > 0) rev.ApplyPermBuff(v1, 0);
                            emptySl.PlaceMonster(rev);
                            V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(player, opponent, emptySl.slotIndex, rev);
                            int revDisc = V2CardMechanicsEngine.GetCovenantReviveDiscount(player);
                            if (revDisc > 0) player.currentMana += revDisc;
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, emptySl.slotIndex, "💀 REVIVED!", new Color(0.80f, 0.45f, 1f));
                        }
                    }
                    return true;
                }

                case "grave_to_hand":
                {
                    if (player.graveyard != null && player.hand.Count < player.maxHandSize)
                    {
                        CardData bestDead = null;
                        for (int gi = player.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var g = player.graveyard[gi];
                            if (g != null && g.id > 0 && g.id < 9000 &&
                                (g.cardType == CardType.Monster || g.cardType == CardType.Spell) &&
                                (op.cap <= 0 || g.cost <= op.cap))
                            {
                                if (bestDead == null || g.cost > bestDead.cost) bestDead = g;
                            }
                        }
                        if (bestDead != null)
                        {
                            player.graveyard.Remove(bestDead);
                            player.hand.Add(bestDead);
                            player.discountedCardIds[bestDead.id] = 1;
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🪦 RECOVERED {bestDead.name}", new Color(0.80f, 0.55f, 1f));
                        }
                    }
                    return true;
                }

                case "copy_enemy_hand":
                {
                    if (opponent.hand != null && opponent.hand.Count > 0 && player.hand.Count < player.maxHandSize && GameManager.Instance != null)
                    {
                        var pick = opponent.hand[UnityEngine.Random.Range(0, opponent.hand.Count)];
                        var clone = GameManager.Instance.CloneCardById(pick.id);
                        if (clone != null)
                        {
                            player.hand.Add(clone);
                            player.discountedCardIds[clone.id] = 1;
                        }
                    }
                    if (v1 > 0) m.ApplyPermBuff(0, v1);
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, "🪞 COPIED ENEMY CARD!", Color.magenta);
                    return true;
                }

                case "discount_hand_spells":
                {
                    foreach (var hc in player.hand)
                    {
                        if (hc != null && hc.cardType == CardType.Spell)
                        {
                            int cur = player.discountedCardIds.TryGetValue(hc.id, out int cv) ? cv : 0;
                            player.discountedCardIds[hc.id] = Mathf.Min(4, cur + 1);
                        }
                    }
                    if (v2 > 0) player.HealLeader(v2, opponent);
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, "🔮 SPELLS -1 MANA!", new Color(0.65f, 0.75f, 1f));
                    return true;
                }

                case "buff_center":
                {
                    foreach (int cs in new[] { 2, 3 })
                    {
                        if (player.slots[cs] != null && player.slots[cs].IsOccupied && player.slots[cs].currentMonster != null)
                        {
                            player.slots[cs].currentMonster.ApplyPermBuff(0, v1);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, cs, $"+{v1} DEF", Color.cyan);
                        }
                    }
                    if (v2 > 0)
                    {
                        int hAmt = v2 + bonus;
                        player.HealLeader(hAmt, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{hAmt} HP", Color.green, true, hAmt);
                    }
                    return true;
                }

                case "warrior_call":
                {
                    CardData found = null;
                    if (player.deck != null)
                    {
                        for (int di = 0; di < player.deck.Count; di++)
                        {
                            var dc = player.deck[di];
                            if (dc != null && dc.cardType == CardType.Monster && (op.cap <= 0 || dc.cost <= op.cap))
                            {
                                found = dc;
                                player.deck.RemoveAt(di);
                                break;
                            }
                        }
                    }
                    if (found != null)
                    {
                        bool placed = false;
                        if (op.to_board)
                        {
                            for (int s = 0; s < 6; s++)
                            {
                                if (player.slots[s] != null && !player.slots[s].IsOccupied)
                                {
                                    var unit = new MonsterInstance(found, turn);
                                    if (op.buff > 0) unit.ApplyPermBuff(op.buff, op.buff);
                                    player.slots[s].PlaceMonster(unit);
                                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, s, $"📯 CALLED {found.name}", Color.yellow);
                                    placed = true;
                                    break;
                                }
                            }
                        }
                        if (!placed && player.hand.Count < player.maxHandSize)
                        {
                            player.hand.Add(found);
                            if (op.disc > 0) player.discountedCardIds[found.id] = op.disc;
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"📯 DREW {found.name}", Color.yellow);
                        }
                    }
                    return true;
                }

                case "devour_3":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive && (op.max_cost <= 0 || ts.currentMonster.data.cost <= op.max_cost))
                    {
                        var victim = ts.currentMonster;
                        int pct = op.pct > 0 ? op.pct : 50;
                        int gAtk = victim.IsBarrier ? 0 : V2CardMechanicsEngine.StrictRoundPct(victim.baseAtk + victim.bonusAtk, pct);
                        int gDef = V2CardMechanicsEngine.StrictRoundPct(victim.currentDef, pct);
                        victim.currentDef = 0;
                        HandleMonsterDeath(opponent, player, ts.slotIndex, victim, m);
                        m.ApplyPermBuff(gAtk, gDef);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🩸 DEVOUR +{gAtk}/+{gDef}", new Color(0.95f, 0.25f, 0.45f));
                    }
                    return true;
                }

                case "mind_control_temp":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    BoardSlot emptyAlly = null;
                    for (int s = 0; s < 6; s++) if (player.slots[s] != null && !player.slots[s].IsOccupied) { emptyAlly = player.slots[s]; break; }
                    if (ts != null && ts.currentMonster != null && emptyAlly != null && (op.cap <= 0 || ts.currentMonster.data.cost <= op.cap))
                    {
                        var stolen = ts.currentMonster;
                        ts.ClearSlot();
                        emptyAlly.PlaceMonster(stolen);
                        if (!stolen.IsBarrier)
                        {
                            stolen.canAttack = true;
                            if (v1 > 0) stolen.ApplyPermBuff(v1, 0);
                        }
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, emptyAlly.slotIndex, "🎭 MIND CONTROLLED!", Color.magenta);
                    }
                    return true;
                }

                case "pull_hook":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var targetM = ts.currentMonster;
                        int dmg = Mathf.Max(1, v1 + bonus);
                        DealSpellOrSkillDamage(ts.slotIndex, targetM, dmg, m, opponent, player, true, showVfx);
                        if (targetM.IsAlive && !targetM.IsLocked && ts.slotIndex != slot && opponent.slots[slot] != null && !opponent.slots[slot].IsOccupied)
                        {
                            ts.ClearSlot();
                            opponent.slots[slot].PlaceMonster(targetM);
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, slot, "⛓️ PULLED!", Color.yellow);
                        }
                    }
                    return true;
                }

                case "shifting_curse":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        int cDmg = Mathf.Max(3, v1 + bonus);
                        ts.currentMonster.burnDmg += cDmg;
                        ts.currentMonster.weakenedAtkFlat += Mathf.Max(2, cDmg / 2);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, $"☠️ CURSED -{cDmg}/T", new Color(0.75f, 0.25f, 0.85f));
                    }
                    return true;
                }

                case "absorb_ally_atk":
                {
                    if (!m.IsBarrier && !m.IsAllAttack)
                    {
                        int capA = op.cap > 0 ? op.cap : 14;
                        int sumAtk = 0;
                        foreach (var al in allies)
                        {
                            if (al == null || al.currentMonster == null || al.currentMonster == m || al.currentMonster.IsBarrier) continue;
                            sumAtk += Mathf.Max(0, al.currentMonster.GetEffectiveAtk(activeEnv, player));
                        }
                        int gain = Mathf.Min(capA, sumAtk);
                        if (gain > 0)
                        {
                            m.ApplyPermBuff(gain, 0);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"⚔️ +{gain} ATK (1T)", new Color(1f, 0.78f, 0.22f));
                        }
                    }
                    return true;
                }

                case "def_to_atk":
                {
                    if (!m.IsBarrier && !m.IsAllAttack)
                    {
                        int req = v1 > 0 ? v1 : 4;
                        int availD = Mathf.Max(0, m.currentDef - 2);
                        int roomA = Mathf.Max(0, MonsterInstance.MaxPermBonusAtk - m.bonusAtk);
                        int conv = Mathf.Min(req, Mathf.Min(availD, roomA));
                        if (conv > 0)
                        {
                            m.ApplyPermBuff(conv, 0);
                            m.currentDef = Mathf.Max(1, m.currentDef - conv);
                            m.baseDef = Mathf.Max(m.currentDef, m.baseDef - conv);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"⚔️ +{conv} ATK / -{conv} DEF", new Color(1f, 0.55f, 0.20f));
                        }
                    }
                    return true;
                }

                case "flip_enemy_stats":
                {
                    BoardSlot pick = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    {
                        var em = opponent.slots[explicitTargetSlot].currentMonster;
                        if (em != null && em.IsAlive && !em.IsBarrier && !em.IsAllAttack && !V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune"))
                            pick = opponent.slots[explicitTargetSlot];
                    }
                    if (pick == null && explicitTargetSlot < 0)
                    {
                        int bestScore = -1;
                        foreach (var es in enemies)
                        {
                            var em = es.currentMonster;
                            if (em == null || !em.IsAlive || em.IsBarrier || em.IsAllAttack || V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune")) continue;
                            int curA = Mathf.Max(0, em.baseAtk + em.bonusAtk);
                            int sc = Mathf.Abs(curA - em.currentDef) + curA;
                            if (sc > bestScore) { bestScore = sc; pick = es; }
                        }
                    }
                    if (pick != null && pick.currentMonster != null)
                    {
                        var tm = pick.currentMonster;
                        int oldA = Mathf.Max(0, tm.baseAtk + tm.bonusAtk);
                        int oldD = Mathf.Max(1, tm.currentDef);
                        tm.baseAtk = oldD;
                        tm.bonusAtk = 0;
                        tm.currentDef = Mathf.Max(1, oldA);
                        tm.baseDef = Mathf.Max(tm.baseDef, tm.currentDef);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, pick.slotIndex, $"🔄 FLIPPED {tm.baseAtk}/{tm.currentDef}", new Color(0.85f, 0.45f, 1f));
                    }
                    return true;
                }

                case "sac_ally_draw2":
                {
                    BoardSlot victimSlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        victimSlot = player.slots[explicitTargetSlot];
                    if (victimSlot == null && explicitTargetSlot < 0)
                    {
                        int minPower = int.MaxValue;
                        foreach (var al in allies)
                        {
                            if (al == null || al.slotIndex == slot || al.currentMonster == null) continue;
                            int tokenBias = IsTokenMonster(al.currentMonster) ? 0 : 10000;
                            int pw = tokenBias + (al.currentMonster.baseAtk + al.currentMonster.bonusAtk) + al.currentMonster.currentDef;
                            if (pw < minPower) { minPower = pw; victimSlot = al; }
                        }
                    }
                    if (victimSlot != null && victimSlot.currentMonster != null)
                    {
                        var victim = victimSlot.currentMonster;
                        victim.currentDef = 0;
                        HandleMonsterDeath(player, player, victimSlot.slotIndex, victim, m);
                        int drawCnt = v1 > 0 ? v1 : 2;
                        int drawn = 0;
                        if (!V2CardMechanicsEngine.IsExtraDrawBanned(player) && player.denyDrawSacTurns <= 0)
                        {
                            for (int di = 0; di < drawCnt; di++)
                            {
                                if (player.hand.Count < player.maxHandSize)
                                {
                                    player.DrawCard();
                                    drawn++;
                                }
                            }
                        }
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"💀 SACRIFICE +{drawn} CARDS", new Color(0.65f, 0.85f, 1f));
                    }
                    return true;
                }

                case "sac_ally_aether":
                {
                    BoardSlot victimSlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        victimSlot = player.slots[explicitTargetSlot];
                    if (victimSlot == null && explicitTargetSlot < 0)
                    {
                        int minPower = int.MaxValue;
                        foreach (var al in allies)
                        {
                            if (al == null || al.slotIndex == slot || al.currentMonster == null) continue;
                            int tokenBias = IsTokenMonster(al.currentMonster) ? 0 : 10000;
                            int pw = tokenBias + (al.currentMonster.baseAtk + al.currentMonster.bonusAtk) + al.currentMonster.currentDef;
                            if (pw < minPower) { minPower = pw; victimSlot = al; }
                        }
                    }
                    if (victimSlot != null && victimSlot.currentMonster != null)
                    {
                        var victim = victimSlot.currentMonster;
                        victim.currentDef = 0;
                        HandleMonsterDeath(player, player, victimSlot.slotIndex, victim, m);
                        int cap = V2CardMechanicsEngine.GetPlayerManaCap(player);
                        int gainAe = v1 > 0 ? v1 : 1;
                        if (player.power < cap) player.power = Mathf.Min(cap, player.power + gainAe);
                        player.currentMana += 1;
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"⚡ +{gainAe} AETHER & +1 MANA", new Color(0.45f, 0.90f, 1f));
                    }
                    return true;
                }

                case "mirror_enemy_exact":
                {
                    BoardSlot srcSlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    {
                        var em = opponent.slots[explicitTargetSlot].currentMonster;
                        if (em != null && em.IsAlive && !em.IsBarrier) srcSlot = opponent.slots[explicitTargetSlot];
                    }
                    if (srcSlot == null && explicitTargetSlot < 0)
                    {
                        int bestPw = -1;
                        foreach (var es in enemies)
                        {
                            var em = es.currentMonster;
                            if (em == null || !em.IsAlive || em.IsBarrier) continue;
                            int pw = (em.baseAtk + em.bonusAtk) + em.currentDef;
                            if (pw > bestPw) { bestPw = pw; srcSlot = es; }
                        }
                    }
                    if (srcSlot != null && srcSlot.currentMonster != null)
                    {
                        var src = srcSlot.currentMonster;
                        m.data = src.data;
                        m.baseAtk = src.baseAtk;
                        m.bonusAtk = src.bonusAtk;
                        m.baseDef = src.baseDef;
                        m.currentDef = Mathf.Max(1, src.currentDef);
                        m.permBonusDef = src.permBonusDef;
                        m.tempTurnAtk = 0;
                        m.leaderDefApplied = 0;
                        m.passives = src.passives != null ? new List<string>(src.passives) : new List<string>();
                        m.actives = src.actives != null ? new List<string>(src.actives) : new List<string>();
                        m.doubleStrike = src.doubleStrike;
                        m.canAttack = !m.IsBarrier && (m.canAttack || src.HasPassiveSubstr("Haste") != null);
                        if (V2CardMechanicsEngine.DoesUnitMatchOwnerLeader(m, player))
                        {
                            var lops = V2CardMechanicsEngine.GetLeaderOps(player.activeLeader);
                            if (lops != null && lops.aura_def > 0)
                            {
                                m.baseDef += lops.aura_def;
                                m.currentDef += lops.aura_def;
                                m.leaderDefApplied = lops.aura_def;
                            }
                        }
                        // Lock copied skills for rest of this turn to prevent infinite copy loops
                        m.activeUsedThisTurn = new List<bool>();
                        m.activeUseCountsThisTurn = new List<int>();
                        for (int ai = 0; ai < m.actives.Count; ai++)
                        {
                            m.activeUsedThisTurn.Add(true);
                            m.activeUseCountsThisTurn.Add(2);
                        }
                        m.hasUsedActiveThisTurn = m.actives.Count > 0;
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🪞 MIRRORED {src.data.name}", new Color(0.85f, 0.55f, 1f));
                    }
                    return true;
                }

                case "discard_hand_mana":
                {
                    if (player.hand != null && player.hand.Count > 0)
                    {
                        int cheapIdx = 0;
                        for (int hi = 1; hi < player.hand.Count; hi++)
                            if (player.hand[hi] != null && player.hand[cheapIdx] != null && player.hand[hi].cost < player.hand[cheapIdx].cost)
                                cheapIdx = hi;
                        var disc = player.hand[cheapIdx];
                        player.hand.RemoveAt(cheapIdx);
                        if (disc != null) player.graveyard.Add(disc);
                        int gainM = v1 > 0 ? v1 : 3;
                        player.currentMana += gainM;
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"💧 DISCARD -> +{gainM} MANA", new Color(0.35f, 0.80f, 1f));
                    }
                    return true;
                }

                case "discard_hand_2aether":
                {
                    if (player.hand != null && player.hand.Count > 0)
                    {
                        int cheapIdx = 0;
                        for (int hi = 1; hi < player.hand.Count; hi++)
                            if (player.hand[hi] != null && player.hand[cheapIdx] != null && player.hand[hi].cost < player.hand[cheapIdx].cost)
                                cheapIdx = hi;
                        var disc = player.hand[cheapIdx];
                        player.hand.RemoveAt(cheapIdx);
                        if (disc != null) player.graveyard.Add(disc);
                        int cap = V2CardMechanicsEngine.GetPlayerManaCap(player);
                        int gainAe = v1 > 0 ? v1 : 2;
                        int gainM = v2 > 0 ? v2 : 1;
                        if (player.power < cap) player.power = Mathf.Min(cap, player.power + gainAe);
                        player.currentMana += gainM;
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"⚡ DISCARD -> +{gainAe} AETHER", new Color(0.55f, 0.92f, 1f));
                    }
                    return true;
                }

                case "dmg_face_aether":
                {
                    int dmgAe = Mathf.Max(1, player.power) + bonus;
                    GetLeaderDmgDealt(opponent, dmgAe);
                    if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"⚡ -{dmgAe} AETHER BLAST", new Color(0.45f, 0.85f, 1f), false, dmgAe);
                    return true;
                }

                case "relocate_self":
                {
                    if (!m.IsLocked && player.slots != null)
                    {
                        int dst = -1;
                        if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot &&
                            player.slots[explicitTargetSlot] != null && !player.slots[explicitTargetSlot].IsOccupied)
                        {
                            dst = explicitTargetSlot;
                        }
                        if (dst < 0)
                        {
                            int openLane = -1;
                            int blockLane = -1;
                            int bestBlkAtk = -1;
                            int anyEmpty = -1;
                            for (int s = 0; s < 6; s++)
                            {
                                if (player.slots[s] == null || player.slots[s].IsOccupied) continue;
                                if (anyEmpty < 0) anyEmpty = s;
                                bool oppEmpty = (opponent.slots[s] == null || !opponent.slots[s].IsOccupied);
                                if (oppEmpty && openLane < 0) openLane = s;
                                if (!oppEmpty && opponent.slots[s].currentMonster != null && !opponent.slots[s].currentMonster.IsBarrier)
                                {
                                    int ea = opponent.slots[s].currentMonster.GetEffectiveAtk(activeEnv, opponent);
                                    if (ea > bestBlkAtk) { bestBlkAtk = ea; blockLane = s; }
                                }
                            }
                            int myAtk = m.GetEffectiveAtk(activeEnv, player);
                            dst = (myAtk >= m.currentDef && openLane >= 0) ? openLane : (blockLane >= 0 ? blockLane : anyEmpty);
                        }
                        if (dst >= 0 && dst != slot)
                        {
                            player.slots[slot].ClearSlot();
                            player.slots[dst].PlaceMonster(m);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, dst, "💨 RELOCATED!", new Color(0.55f, 0.95f, 1f));
                        }
                    }
                    return true;
                }

                case "reposition_ally":
                {
                    if (player.slots != null)
                    {
                        BoardSlot allySlot = null;
                        if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot &&
                            player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied &&
                            player.slots[explicitTargetSlot].currentMonster != null && !player.slots[explicitTargetSlot].currentMonster.IsLocked)
                        {
                            allySlot = player.slots[explicitTargetSlot];
                        }
                        if (allySlot == null && explicitTargetSlot < 0)
                        {
                            int bestScore = int.MinValue;
                            foreach (var al in allies)
                            {
                                if (al == null || al.slotIndex == slot || al.currentMonster == null || al.currentMonster.IsLocked) continue;
                                bool alreadyFacing = opponent.slots[al.slotIndex] != null && opponent.slots[al.slotIndex].IsOccupied;
                                int sc = (alreadyFacing ? 0 : 100) + al.currentMonster.currentDef + al.currentMonster.baseAtk;
                                if (sc > bestScore) { bestScore = sc; allySlot = al; }
                            }
                        }
                        if (allySlot != null && allySlot.currentMonster != null)
                        {
                            int dst = -1;
                            if (explicitSecondarySlot >= 0 && explicitSecondarySlot < 6 && explicitSecondarySlot != allySlot.slotIndex &&
                                player.slots[explicitSecondarySlot] != null && !player.slots[explicitSecondarySlot].IsOccupied)
                            {
                                dst = explicitSecondarySlot;
                            }
                            if (dst < 0)
                            {
                                int oppLane = -1;
                                int bestEnemyScore = -1;
                                int anyEmpty = -1;
                                for (int s = 0; s < 6; s++)
                                {
                                    if (player.slots[s] == null || player.slots[s].IsOccupied) continue;
                                    if (anyEmpty < 0) anyEmpty = s;
                                    if (opponent.slots[s] != null && opponent.slots[s].IsOccupied && opponent.slots[s].currentMonster != null)
                                    {
                                        int es = opponent.slots[s].currentMonster.GetEffectiveAtk(activeEnv, opponent) * 2 + opponent.slots[s].currentMonster.currentDef;
                                        if (es > bestEnemyScore) { bestEnemyScore = es; oppLane = s; }
                                    }
                                }
                                dst = oppLane >= 0 ? oppLane : anyEmpty;
                            }
                            if (dst >= 0 && dst != allySlot.slotIndex)
                            {
                                var moved = allySlot.currentMonster;
                                allySlot.ClearSlot();
                                player.slots[dst].PlaceMonster(moved);
                                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, dst, "🧭 REPOSITIONED!", new Color(0.55f, 0.95f, 0.75f));
                            }
                        }
                    }
                    return true;
                }

                case "ally_atk_to_def":
                {
                    BoardSlot allySlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot &&
                        player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                    {
                        var am = player.slots[explicitTargetSlot].currentMonster;
                        if (am != null && am.IsAlive && !am.IsBarrier && !am.IsAtkLocked && (am.baseAtk + am.bonusAtk) > 0)
                            allySlot = player.slots[explicitTargetSlot];
                    }
                    if (allySlot == null && explicitTargetSlot < 0)
                    {
                        int bestAtk = 0;
                        foreach (var al in allies)
                        {
                            if (al == null || al.slotIndex == slot || al.currentMonster == null) continue;
                            var am = al.currentMonster;
                            if (am.IsBarrier || am.IsAtkLocked) continue;
                            int aVal = am.baseAtk + am.bonusAtk;
                            if (aVal > bestAtk) { bestAtk = aVal; allySlot = al; }
                        }
                    }
                    if (allySlot != null && allySlot.currentMonster != null)
                    {
                        var ally = allySlot.currentMonster;
                        int gainD = Mathf.Max(1, ally.baseAtk + ally.bonusAtk);
                        ally.AddBonusDef(gainD);
                        ally.baseAtk = 0;
                        ally.bonusAtk = 0;
                        ally.tempTurnAtk = 0;
                        if (ally.HasPassiveSubstr("Taunt") == null)
                            ally.passives.Add("Taunt: Must be attacked first");
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, $"🏰 +{gainD} DEF & TAUNT", new Color(0.45f, 0.85f, 1f));
                    }
                    return true;
                }

                case "betray_commander":
                {
                    BoardSlot pick = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    {
                        var em = opponent.slots[explicitTargetSlot].currentMonster;
                        if (em != null && em.IsAlive && !em.IsBarrier && !V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune") && em.GetEffectiveAtk(activeEnv, opponent) > 0)
                            pick = opponent.slots[explicitTargetSlot];
                    }
                    if (pick == null && explicitTargetSlot < 0)
                    {
                        int bestAtk = 0;
                        foreach (var es in enemies)
                        {
                            var em = es.currentMonster;
                            if (em == null || !em.IsAlive || em.IsBarrier || V2CardMechanicsEngine.UnitHasPassiveKind(em, "spell_immune")) continue;
                            int ea = em.GetEffectiveAtk(activeEnv, opponent);
                            if (ea > bestAtk) { bestAtk = ea; pick = es; }
                        }
                    }
                    if (pick != null && pick.currentMonster != null)
                    {
                        int betrayDmg = Mathf.Max(0, pick.currentMonster.GetEffectiveAtk(activeEnv, opponent));
                        if (betrayDmg > 0)
                        {
                            GetLeaderDmgDealt(opponent, betrayDmg);
                            if (showVfx)
                            {
                                SpawnSlotStatusVfx(oppIsHuman, pick.slotIndex, "🗡️ BETRAYED!", new Color(1f, 0.25f, 0.35f));
                                SpawnLeaderStatusVfx(oppIsHuman, $"🗡️ TREASON -{betrayDmg}", new Color(1f, 0.25f, 0.35f), false, betrayDmg);
                            }
                        }
                    }
                    return true;
                }

                // ==============================================================
                // V2.6 — 30 NEW STRATEGIC ACTIVE ABILITIES (1-to-1 with Python)
                // ==============================================================
                case "execute_wounded":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        int thresh = Mathf.Max(4, v1 + bonus);
                        if (tm.currentDef < tm.baseDef && tm.currentDef <= thresh)
                        {
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "💀 EXECUTED!", new Color(1f, 0.20f, 0.25f));
                            tm.currentDef = 0;
                            HandleMonsterDeath(opponent, player, ts.slotIndex, tm, m);
                        }
                        else
                        {
                            int rawD = Mathf.Max(4, (v2 > 0 ? v2 : v1) + bonus);
                            int finalD = tm.currentDef < tm.baseDef ? rawD : Mathf.Max(2, rawD / 2);
                            DealSpellOrSkillDamage(ts.slotIndex, tm, finalD, m, opponent, player, true, showVfx);
                        }
                    }
                    return true;
                }

                case "def_crush_strike":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        int pct = Mathf.Max(25, op.pct > 0 ? op.pct : 50);
                        int dmgDc = Mathf.Max(3, V2CardMechanicsEngine.StrictRoundPct(m.currentDef, pct) + bonus);
                        DealSpellOrSkillDamage(ts.slotIndex, ts.currentMonster, dmgDc, m, opponent, player, true, showVfx);
                    }
                    return true;
                }

                case "siphon_stat_strike":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        int stA = Mathf.Max(1, v1);
                        int stD = Mathf.Max(1, v2 + bonus);
                        int gA = 0;
                        if (!tm.IsBarrier && !tm.IsAtkLocked && (tm.baseAtk + tm.bonusAtk) > 0)
                        {
                            int curA = Mathf.Max(0, tm.baseAtk + tm.bonusAtk);
                            gA = Mathf.Min(stA, curA);
                            tm.baseAtk = Mathf.Max(0, tm.baseAtk - gA);
                        }
                        int preDef = tm.currentDef;
                        DealSpellOrSkillDamage(ts.slotIndex, tm, stD, m, opponent, player, true, showVfx);
                        int dealtS = Mathf.Max(0, preDef - (tm.IsAlive ? tm.currentDef : 0));
                        m.ApplyPermBuff(gA, Mathf.Max(1, Mathf.Min(stD, dealtS > 0 ? dealtS : stD)));
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🩸 SIPHON +{gA}/+{stD}", new Color(0.85f, 0.35f, 0.95f));
                    }
                    return true;
                }

                case "pierce_column_shot":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    int dmgPc = Mathf.Max(2, v1 + bonus);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        DealSpellOrSkillDamage(ts.slotIndex, ts.currentMonster, dmgPc, m, opponent, player, true, showVfx);
                        int faceD = Mathf.Max(1, dmgPc / 2);
                        opponent.TakeLeaderDamage(faceD);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{faceD} HP", new Color(1f, 0.45f, 0.25f));
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(dmgPc);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmgPc} HP", new Color(1f, 0.35f, 0.25f));
                    }
                    return true;
                }

                case "strip_passives_1t":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        int durS = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                        ApplyV2SkillStatusFx(tm, "silence", 0, durS, oppIsHuman, ts.slotIndex, showVfx, player);
                        tm.tauntGranted = false;
                        tm.covTauntApplied = false;
                        if (tm.bonusAtk > 0) tm.bonusAtk = 0;
                        tm.tempTurnAtk = 0;
                        if (v1 > 0) DealSpellOrSkillDamage(ts.slotIndex, tm, v1 + bonus, m, opponent, player, true, showVfx);
                    }
                    return true;
                }

                case "curse_vulnerable":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        tm.vulnerableTurns = Mathf.Max(tm.vulnerableTurns, 1);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "🎯 +50% VULNERABLE!", new Color(1f, 0.35f, 0.55f));
                        if (v1 > 0) DealSpellOrSkillDamage(ts.slotIndex, tm, v1 + bonus, m, opponent, player, true, showVfx);
                    }
                    return true;
                }

                case "steal_buffs_enemy":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        int stolenA = Mathf.Max(0, tm.bonusAtk + tm.tempTurnAtk);
                        int stolenD = Mathf.Max(0, tm.permBonusDef);
                        if (tm.bonusAtk > 0) tm.bonusAtk = 0;
                        tm.tempTurnAtk = 0;
                        if (tm.permBonusDef > 0)
                        {
                            tm.baseDef = Mathf.Max(1, tm.baseDef - tm.permBonusDef);
                            tm.currentDef = Mathf.Min(tm.currentDef, tm.baseDef);
                            tm.permBonusDef = 0;
                        }
                        int minB = Mathf.Max(2, v1);
                        m.ApplyPermBuff(Mathf.Max(minB, stolenA), Mathf.Max(minB, stolenD));
                        if (showVfx)
                        {
                            SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "💨 BUFFS STOLEN!", new Color(0.85f, 0.55f, 1f));
                            SpawnSlotStatusVfx(playerIsHuman, slot, $"✨ +{Mathf.Max(minB, stolenA)}/+{Mathf.Max(minB, stolenD)}", new Color(0.55f, 0.95f, 1f));
                        }
                    }
                    return true;
                }

                case "swap_atk_with_enemy":
                {
                    if (!m.IsBarrier && !m.IsAtkLocked)
                    {
                        BoardSlot ts = null;
                        if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                        {
                            var em = opponent.slots[explicitTargetSlot].currentMonster;
                            if (em != null && em.IsAlive && !em.IsBarrier && !em.IsAtkLocked && !em.IsAbilityImmune)
                                ts = opponent.slots[explicitTargetSlot];
                        }
                        if (ts == null && explicitTargetSlot < 0)
                        {
                            int bestA = -1;
                            foreach (var es in enemies)
                            {
                                var em = es.currentMonster;
                                if (em == null || !em.IsAlive || em.IsBarrier || em.IsAtkLocked || em.IsAbilityImmune || em.IsStealthed) continue;
                                int ea = em.baseAtk + em.bonusAtk;
                                if (ea > bestA) { bestA = ea; ts = es; }
                            }
                        }
                        if (ts != null && ts.currentMonster != null)
                        {
                            var tm = ts.currentMonster;
                            int ua = m.baseAtk + m.bonusAtk;
                            int ta = tm.baseAtk + tm.bonusAtk;
                            m.baseAtk = ta; m.bonusAtk = 0;
                            tm.baseAtk = ua; tm.bonusAtk = 0;
                            if (showVfx)
                            {
                                SpawnSlotStatusVfx(playerIsHuman, slot, $"⇄ ATK {ta}", Color.cyan);
                                SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, $"⇄ ATK {ua}", new Color(1f, 0.55f, 0.35f));
                            }
                        }
                    }
                    return true;
                }

                case "poison_spread":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        string dotKind = !string.IsNullOrEmpty(op.fx) ? op.fx : "poison";
                        ApplyV2SkillStatusFx(tm, dotKind, Mathf.Max(1, v1), 1, oppIsHuman, ts.slotIndex, showVfx, player);
                        int bV = tm.burnDmg, pV = tm.poisonDmg, blV = tm.bleedDmg;
                        foreach (int adjS in new[] { ts.slotIndex - 1, ts.slotIndex + 1 })
                        {
                            if (adjS >= 0 && adjS < 6 && opponent.slots[adjS] != null && opponent.slots[adjS].IsOccupied)
                            {
                                var adjU = opponent.slots[adjS].currentMonster;
                                if (adjU == null || !adjU.IsAlive || adjU.spyParasiteDmg > 0) continue;
                                if (bV > 0) ApplyV2SkillStatusFx(adjU, "burn", bV, 1, oppIsHuman, adjS, showVfx, player);
                                if (pV > 0) ApplyV2SkillStatusFx(adjU, "poison", pV, 1, oppIsHuman, adjS, showVfx, player);
                                if (blV > 0) ApplyV2SkillStatusFx(adjU, "bleed", blV, 1, oppIsHuman, adjS, showVfx, player);
                            }
                        }
                    }
                    return true;
                }

                case "freeze_lane_lock":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        var tm = ts.currentMonster;
                        ApplyV2SkillStatusFx(tm, "freeze", 0, 1, oppIsHuman, ts.slotIndex, showVfx, player);
                        tm.freezeLockSlot = true;
                        if (v1 > 0) DealSpellOrSkillDamage(ts.slotIndex, tm, v1 + bonus, m, opponent, player, true, showVfx);
                    }
                    return true;
                }

                case "mirror_aether_strike":
                {
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    int dmgMa = Mathf.Max(2, opponent.power + v1 + bonus);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                    {
                        DealSpellOrSkillDamage(ts.slotIndex, ts.currentMonster, dmgMa, m, opponent, player, true, showVfx);
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(dmgMa);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmgMa} HP", new Color(1f, 0.35f, 0.25f));
                    }
                    return true;
                }

                case "polymorph_weak_1t":
                {
                    int pmCap = op.cap > 0 ? op.cap : 6;
                    BoardSlot ts = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    {
                        var em = opponent.slots[explicitTargetSlot].currentMonster;
                        if (em != null && em.IsAlive && !em.IsBarrier && !em.IsAbilityImmune && (em.data == null || em.data.cost <= pmCap))
                            ts = opponent.slots[explicitTargetSlot];
                    }
                    if (ts == null && explicitTargetSlot < 0)
                    {
                        int bestScore = -1;
                        foreach (var es in enemies)
                        {
                            var em = es.currentMonster;
                            if (em == null || !em.IsAlive || em.IsBarrier || em.IsAbilityImmune || em.IsStealthed) continue;
                            if (em.data != null && em.data.cost > pmCap) continue;
                            int sc = (em.baseAtk + em.bonusAtk) + em.currentDef;
                            if (sc > bestScore) { bestScore = sc; ts = es; }
                        }
                    }
                    if (ts != null && ts.currentMonster != null)
                    {
                        var tm = ts.currentMonster;
                        tm.baseAtk = Mathf.Min(tm.baseAtk, 3); tm.bonusAtk = 0; tm.tempTurnAtk = 0;
                        tm.baseDef = Mathf.Min(tm.baseDef, 3); tm.currentDef = Mathf.Min(tm.currentDef, 3); tm.permBonusDef = 0;
                        tm.silencedTurns = Mathf.Max(tm.silencedTurns, 1);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, ts.slotIndex, "🐸 POLYMORPH 3/3!", new Color(0.75f, 0.55f, 1f));
                    }
                    return true;
                }

                case "swap_ally_lanes":
                {
                    if (!m.IsLocked)
                    {
                        BoardSlot allySlot = null;
                        if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot &&
                            player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        {
                            var cand = player.slots[explicitTargetSlot].currentMonster;
                            if (cand != null && cand.IsAlive && !cand.IsLocked) allySlot = player.slots[explicitTargetSlot];
                        }
                        if (allySlot == null && explicitTargetSlot < 0)
                        {
                            foreach (var al in allies)
                            {
                                if (al.slotIndex != slot && al.currentMonster != null && al.currentMonster.IsAlive && !al.currentMonster.IsLocked)
                                { allySlot = al; break; }
                            }
                        }
                        if (allySlot != null && allySlot.currentMonster != null)
                        {
                            var ally = allySlot.currentMonster;
                            int s1 = slot, s2 = allySlot.slotIndex;
                            player.slots[s1].ClearSlot();
                            player.slots[s2].ClearSlot();
                            player.slots[s1].PlaceMonster(ally);
                            player.slots[s2].PlaceMonster(m);
                            if (v1 > 0)
                            {
                                m.ApplyPermBuff(0, v1);
                                ally.ApplyPermBuff(0, v1);
                            }
                            if (showVfx)
                            {
                                SpawnSlotStatusVfx(playerIsHuman, s1, "⇄ SWAPPED!", Color.cyan);
                                SpawnSlotStatusVfx(playerIsHuman, s2, "⇄ SWAPPED!", Color.cyan);
                            }
                        }
                    }
                    return true;
                }

                case "grant_ability_ward":
                {
                    BoardSlot allySlot = (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        ? player.slots[explicitTargetSlot]
                        : player.slots[slot];
                    if (allySlot != null && allySlot.currentMonster != null && allySlot.currentMonster.IsAlive)
                    {
                        var ally = allySlot.currentMonster;
                        ally.abilityImmuneTurns = Mathf.Max(ally.abilityImmuneTurns, 2);
                        if (v1 > 0)
                        {
                            ally.HealDefense(v1 + bonus);
                            ally.ApplyPermBuff(0, Mathf.Max(1, v1 / 2));
                        }
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, "🛡️ ABILITY WARD!", new Color(0.55f, 0.90f, 1f));
                    }
                    return true;
                }

                case "trigger_ally_lb":
                {
                    BoardSlot allySlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        allySlot = player.slots[explicitTargetSlot];
                    if (allySlot == null)
                    {
                        foreach (var al in allies)
                            if (al.currentMonster != null && V2CardMechanicsEngine.UnitHasLastBreath(al.currentMonster)) { allySlot = al; break; }
                    }
                    if (allySlot == null) allySlot = player.slots[slot];
                    if (allySlot != null && allySlot.currentMonster != null && allySlot.currentMonster.IsAlive)
                    {
                        var ally = allySlot.currentMonster;
                        if (V2CardMechanicsEngine.UnitHasLastBreath(ally) && ally.silencedTurns <= 0)
                        {
                            V2CardMechanicsEngine.TriggerLastBreathDirect(player, opponent, allySlot.slotIndex, ally);
                            if (v1 > 0) ally.HealDefense(v1);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, "⚡ LAST BREATH ECHO!", new Color(0.95f, 0.70f, 0.25f));
                        }
                        else
                        {
                            ally.ApplyPermBuff(Mathf.Max(2, v1), Mathf.Max(2, v1));
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, $"+{Mathf.Max(2, v1)}/+{Mathf.Max(2, v1)}", Color.green);
                        }
                    }
                    return true;
                }

                case "heal_to_damage":
                {
                    BoardSlot allySlot = (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        ? player.slots[explicitTargetSlot]
                        : player.slots[slot];
                    int valH = Mathf.Max(4, v1 + bonus);
                    if (allySlot != null && allySlot.currentMonster != null && allySlot.currentMonster.IsAlive)
                    {
                        allySlot.currentMonster.HealDefense(valH);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, $"+{valH} DEF", Color.green);
                        var oppSlot = (opponent.slots != null && allySlot.slotIndex < opponent.slots.Length) ? opponent.slots[allySlot.slotIndex] : null;
                        if (oppSlot != null && oppSlot.IsOccupied && oppSlot.currentMonster != null && oppSlot.currentMonster.IsAlive && !oppSlot.currentMonster.IsAbilityImmune)
                        {
                            DealSpellOrSkillDamage(oppSlot.slotIndex, oppSlot.currentMonster, valH, m, opponent, player, true, showVfx);
                        }
                        else
                        {
                            int faceD = Mathf.Max(2, valH / 2);
                            opponent.TakeLeaderDamage(faceD);
                            if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{faceD} HP", new Color(1f, 0.45f, 0.25f));
                        }
                    }
                    return true;
                }

                case "guard_link_ally":
                {
                    BoardSlot allySlot = null;
                    if (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && explicitTargetSlot != slot &&
                        player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                        allySlot = player.slots[explicitTargetSlot];
                    if (allySlot == null && explicitTargetSlot < 0)
                    {
                        int lowestDef = int.MaxValue;
                        foreach (var al in allies)
                        {
                            if (al.slotIndex != slot && al.currentMonster != null && al.currentMonster.IsAlive && al.currentMonster.spyParasiteDmg <= 0)
                            {
                                if (al.currentMonster.currentDef < lowestDef) { lowestDef = al.currentMonster.currentDef; allySlot = al; }
                            }
                        }
                    }
                    if (allySlot != null && allySlot.currentMonster != null)
                    {
                        m.guardLinkSlot = allySlot.slotIndex;
                        if (v1 > 0) m.ApplyPermBuff(0, v1 + bonus);
                        if (showVfx)
                        {
                            SpawnSlotStatusVfx(playerIsHuman, slot, "🛡️ GUARDING!", Color.cyan);
                            SpawnSlotStatusVfx(playerIsHuman, allySlot.slotIndex, "🛡️ GUARDED!", Color.cyan);
                        }
                    }
                    return true;
                }

                case "elem_surge_buff":
                {
                    foreach (var al in allies)
                    {
                        var au = al.currentMonster;
                        if (au != null && au.IsAlive && au.data != null && m.data != null &&
                            EnvironmentCardData.AreSameElement(au.data.element, m.data.element))
                        {
                            au.ApplyPermBuff(v1, v2 + bonus);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, al.slotIndex, $"+{v1}/+{v2 + bonus}", Color.cyan);
                        }
                    }
                    return true;
                }

                case "tribe_rally_buff":
                {
                    foreach (var al in allies)
                    {
                        var au = al.currentMonster;
                        if (au != null && au.IsAlive && au.data != null && m.data != null &&
                            (V2CardMechanicsEngine.UnitHasPassiveKind(au, "chameleon") ||
                             string.Equals(au.data.tribe, m.data.tribe, StringComparison.OrdinalIgnoreCase)))
                        {
                            au.ApplyPermBuff(v1, v2 + bonus);
                            au.burnDmg = 0; au.poisonDmg = 0; au.bleedDmg = 0;
                            au.frozenTurns = 0; au.silencedTurns = 0; au.rootedTurns = 0;
                            au.weakenedTurns = 0; au.weakenedAtkFlat = 0;
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, al.slotIndex, $"✨ RALLY +{v1}/+{v2 + bonus}", Color.green);
                        }
                    }
                    return true;
                }

                case "push_swap_enemies":
                {
                    var validE = new List<BoardSlot>();
                    foreach (var es in enemies)
                        if (es.currentMonster != null && es.currentMonster.IsAlive && es.currentMonster.spyParasiteDmg <= 0) validE.Add(es);
                    if (validE.Count >= 2)
                    {
                        BoardSlot s1 = null, s2 = null;
                        if (explicitTargetSlot >= 0 && explicitSecondarySlot >= 0 && explicitTargetSlot != explicitSecondarySlot && opponent.slots != null)
                        {
                            var c1 = explicitTargetSlot < opponent.slots.Length ? opponent.slots[explicitTargetSlot] : null;
                            var c2 = explicitSecondarySlot < opponent.slots.Length ? opponent.slots[explicitSecondarySlot] : null;
                            if (c1 != null && c1.IsOccupied && c1.currentMonster != null && c1.currentMonster.IsAlive &&
                                c2 != null && c2.IsOccupied && c2.currentMonster != null && c2.currentMonster.IsAlive)
                            {
                                s1 = c1; s2 = c2;
                            }
                        }
                        if (s1 == null || s2 == null)
                        {
                            s1 = validE[0];
                            s2 = validE[validE.Count - 1];
                        }
                        var e1 = s1.currentMonster;
                        var e2 = s2.currentMonster;
                        s1.ClearSlot();
                        s2.ClearSlot();
                        s1.PlaceMonster(e2);
                        s2.PlaceMonster(e1);
                        int wk = Mathf.Max(1, v1);
                        e1.weakenedAtkFlat += wk;
                        e2.weakenedAtkFlat += wk;
                        if (showVfx)
                        {
                            SpawnSlotStatusVfx(oppIsHuman, s1.slotIndex, $"⇄ DISPLACED -{wk} ATK", new Color(1f, 0.55f, 0.35f));
                            SpawnSlotStatusVfx(oppIsHuman, s2.slotIndex, $"⇄ DISPLACED -{wk} ATK", new Color(1f, 0.55f, 0.35f));
                        }
                    }
                    return true;
                }

                case "tax_enemy_hand":
                {
                    int nTax = Mathf.Max(1, v1);
                    if (opponent.hand != null && opponent.hand.Count > 0)
                    {
                        for (int ti = 0; ti < nTax; ti++)
                        {
                            var hc = opponent.hand[UnityEngine.Random.Range(0, opponent.hand.Count)];
                            if (hc != null)
                            {
                                int curTax = opponent.exactCardManaTaxes.TryGetValue(hc, out int et) ? et : 0;
                                opponent.exactCardManaTaxes[hc] = Mathf.Min(4, curTax + 1);
                            }
                        }
                    }
                    if (v2 > 0)
                    {
                        opponent.TakeLeaderDamage(v2 + bonus);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"💸 TAX -{v2 + bonus} HP", new Color(1f, 0.45f, 0.25f));
                    }
                    return true;
                }

                case "corpse_explosion":
                {
                    int consumed = 0;
                    while (consumed < 2 && player.graveyard != null && player.graveyard.Count > 0)
                    {
                        player.graveyard.RemoveAt(player.graveyard.Count - 1);
                        consumed++;
                    }
                    if (consumed > 0)
                    {
                        int dmgCe = Mathf.Max(3, ((v1 + bonus) * consumed) / 2);
                        if (enemies.Count > 0)
                        {
                            foreach (var es in new List<BoardSlot>(enemies))
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmgCe, m, opponent, player, true, showVfx);
                        }
                        else
                        {
                            opponent.TakeLeaderDamage(dmgCe);
                            if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmgCe} HP", new Color(1f, 0.35f, 0.25f));
                        }
                    }
                    return true;
                }

                case "split_damage_enemies":
                {
                    int bolts = Mathf.Max(2, op.cnt > 0 ? op.cnt : 3);
                    int boltD = Mathf.Max(2, v1 + (bonus >= 3 ? 1 : 0));
                    for (int bi = 0; bi < bolts; bi++)
                    {
                        if (!opponent.IsAlive) break;
                        var curE = new List<BoardSlot>();
                        foreach (var es in GetAliveSlots(opponent))
                            if (es.currentMonster != null && es.currentMonster.IsAlive && es.currentMonster.spyParasiteDmg <= 0) curE.Add(es);
                        if (curE.Count > 0)
                        {
                            var pickE = curE[UnityEngine.Random.Range(0, curE.Count)];
                            DealSpellOrSkillDamage(pickE.slotIndex, pickE.currentMonster, boltD, m, opponent, player, true, showVfx);
                        }
                        else
                        {
                            opponent.TakeLeaderDamage(boltD);
                            if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{boltD} HP", new Color(1f, 0.45f, 0.25f));
                        }
                    }
                    return true;
                }

                case "blood_pact_strike":
                {
                    int hpCost = Mathf.Max(4, v1);
                    if (player.currentHp > hpCost)
                    {
                        player.TakeLeaderDamage(hpCost);
                        if (player.IsAlive)
                        {
                            int boost = Mathf.Max(3, v2 + bonus);
                            m.ApplyPermBuff(boost, 0);
                            var ts = GetEnemyTarget(slot, enemies, opponent, false, -1);
                            if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                                DealSpellOrSkillDamage(ts.slotIndex, ts.currentMonster, Mathf.Max(4, v2 + bonus), m, opponent, player, true, showVfx);
                            else
                            {
                                opponent.TakeLeaderDamage(Mathf.Max(4, v2 + bonus));
                                if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{Mathf.Max(4, v2 + bonus)} HP", new Color(1f, 0.25f, 0.25f));
                            }
                        }
                    }
                    return true;
                }

                case "recycle_hand_draw":
                {
                    if (player.hand != null && player.hand.Count > 0)
                    {
                        int rIdx = UnityEngine.Random.Range(0, player.hand.Count);
                        var hc = player.hand[rIdx];
                        player.hand.RemoveAt(rIdx);
                        if (hc != null) player.deck.Insert(0, hc);
                        int dCnt = Mathf.Max(1, v1);
                        if (!V2CardMechanicsEngine.IsExtraDrawBanned(player))
                        {
                            for (int di = 0; di < dCnt; di++) player.DrawCard();
                        }
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🔄 DRAW {dCnt}", Color.cyan);
                    }
                    return true;
                }

                case "echo_spell_ready":
                {
                    player.nextSpellRepeats = Mathf.Max(player.nextSpellRepeats, 1);
                    if (v1 > 0)
                    {
                        player.HealLeader(v1 + bonus, opponent);
                        if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"+{v1 + bonus} HP", Color.green, true, v1 + bonus);
                    }
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, "🔮 SPELL ECHO READY!", new Color(0.65f, 0.45f, 1f));
                    return true;
                }

                case "fortress_heal_self":
                {
                    int missing = Mathf.Max(0, m.baseDef - m.currentDef);
                    int healAmt = Mathf.Max(v1 + bonus, missing / 2);
                    m.ApplyPermBuff(0, Mathf.Max(2, v1));
                    m.HealDefense(healAmt);
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🏰 FORTRESS +{healAmt} DEF", Color.green);
                    return true;
                }

                case "swarm_bite_strike":
                {
                    int dmgSb = Mathf.Max(3, Mathf.Max(1, v1) * allies.Count + bonus);
                    var ts = GetEnemyTarget(slot, enemies, opponent, false, -1);
                    if (ts != null && ts.currentMonster != null && ts.currentMonster.IsAlive)
                        DealSpellOrSkillDamage(ts.slotIndex, ts.currentMonster, dmgSb, m, opponent, player, true, showVfx);
                    else
                    {
                        opponent.TakeLeaderDamage(dmgSb);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmgSb} HP", new Color(1f, 0.35f, 0.25f));
                    }
                    return true;
                }

                case "grave_empower_self":
                {
                    int stacks = player.graveyard != null ? (player.graveyard.Count / 2) : 0;
                    int gainG = Mathf.Min(14, Mathf.Max(2, v1 * stacks));
                    m.ApplyPermBuff(gainG, 0);
                    m.AddBonusDef(gainG);
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"💀 EMPOWER +{gainG}/+{gainG}", new Color(0.75f, 0.45f, 1f));
                    return true;
                }

                case "silence_all_enemies_1t":
                {
                    foreach (var es in new List<BoardSlot>(enemies))
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.spyParasiteDmg > 0) continue;
                        var em = es.currentMonster;
                        ApplyV2SkillStatusFx(em, "silence", 0, 1, oppIsHuman, es.slotIndex, showVfx, player);
                        if (v1 > 0) DealSpellOrSkillDamage(es.slotIndex, em, v1 + bonus, m, opponent, player, true, showVfx);
                    }
                    return true;
                }

                case "copy_ally_to_hand":
                {
                    BoardSlot pickA = null;
                    if (explicitTargetSlot >= 0 && player.slots != null && explicitTargetSlot < player.slots.Length)
                    {
                        var cs = player.slots[explicitTargetSlot];
                        if (cs != null && cs.IsOccupied && cs.currentMonster != null && cs.currentMonster.IsAlive &&
                            cs.currentMonster.spyParasiteDmg <= 0 && cs.currentMonster.data != null && cs.currentMonster.data.id > 0)
                            pickA = cs;
                    }
                    if (pickA == null)
                    {
                        int bestScore = int.MinValue;
                        foreach (var al in allies)
                        {
                            if (al == null || al.currentMonster == null || al.currentMonster.spyParasiteDmg > 0 || al.currentMonster.data == null || al.currentMonster.data.id <= 0) continue;
                            int sc = al.currentMonster.data.cost * 10 + al.currentMonster.baseAtk + al.currentMonster.currentDef;
                            if (sc > bestScore) { bestScore = sc; pickA = al; }
                        }
                    }
                    if (pickA != null && GameManager.Instance != null)
                    {
                        var clone = GameManager.Instance.CloneCardById(pickA.currentMonster.data.id);
                        if (clone != null)
                        {
                            player.AddCardToHandWithBurnLimit(clone);
                            if (op.disc > 0) player.exactCardManaDiscounts[clone] = op.disc;
                            V2CardMechanicsEngine.NotifyCopyAcquired(player);
                            if (v1 > 0) m.ApplyPermBuff(v1, 0);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🪞 COPIED {clone.name}!", new Color(0.65f, 0.85f, 1f));
                        }
                    }
                    return true;
                }

                case "copy_enemy_to_hand":
                {
                    var pickE = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (pickE != null && pickE.currentMonster != null && pickE.currentMonster.data != null && pickE.currentMonster.data.id > 0 && GameManager.Instance != null)
                    {
                        var clone = GameManager.Instance.CloneCardById(pickE.currentMonster.data.id);
                        if (clone != null)
                        {
                            player.AddCardToHandWithBurnLimit(clone);
                            if (op.disc > 0) player.exactCardManaDiscounts[clone] = op.disc;
                            V2CardMechanicsEngine.NotifyCopyAcquired(player);
                            if (v1 > 0) m.ApplyPermBuff(v1, 0);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🪞 COPIED {clone.name}!", new Color(0.85f, 0.55f, 1f));
                        }
                    }
                    return true;
                }

                // --- V4.2 Hidden Dual-Stance Fast Arming (A / B) ---
                case "arm_stance_a":
                case "arm_stance_b":
                {
                    int newMode = (op.kind == "arm_stance_a") ? 1 : 2;
                    m.hasHiddenStance = true;
                    m.hiddenStanceMode = newMode;
                    if (op.stance_id > 0) m.hiddenStanceId = op.stance_id;
                    if (op.v1 > 0) m.hiddenStanceV1 = op.v1;
                    if (op.v2 > 0) m.hiddenStanceV2 = op.v2;
                    m.hiddenStanceArmedOnce = true;
                    if (showVfx)
                    {
                        string vfxTxt = playerIsHuman ? (newMode == 1 ? "🔒 STANCE A ARMED" : "🔒 STANCE B ARMED") : "❓ SECRET ARMED";
                        SpawnSlotStatusVfx(playerIsHuman, slot, vfxTxt, new Color(0.96f, 0.72f, 0.22f));
                    }
                    return true;
                }

                // --- V4.2 8 Brand-New Mythic Evolution Active Abilities (100% Parity with Python battle_engine.py!) ---
                case "molt_venom_strike":
                {
                    m.burnDmg = 0; m.poisonDmg = 0; m.bleedDmg = 0;
                    m.frozenTurns = 0; m.silencedTurns = 0; m.rootedTurns = 0;
                    m.weakenedTurns = 0; m.weakenedAtkFlat = 0;
                    m.HealDefense(Mathf.Max(4, v1));
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null)
                    {
                        var tm = tgt.currentMonster;
                        int dotsTot = tm.poisonDmg + tm.burnDmg + tm.bleedDmg;
                        int dmg = Mathf.Max(4, v2 + bonus + dotsTot * 3);
                        DealSpellOrSkillDamage(tgt.slotIndex, tm, dmg, m, opponent, player, true, showVfx);
                        if (tm.IsAlive && !tm.statusImmune && !V2CardMechanicsEngine.IsSelfDotsBanned(player) && tm.HasPassiveSubstr("Immunity to Poison") == null)
                            tm.poisonDmg += 2;
                    }
                    else if (opponent != null)
                    {
                        opponent.TakeLeaderDamage(Mathf.Max(4, v2 + bonus));
                    }
                    return true;
                }

                case "mana_burst_freeze":
                {
                    int extra = Mathf.Min(3, Mathf.Max(0, player.currentMana));
                    if (extra > 0)
                    {
                        player.currentMana -= extra;
                        player.RecordManaSpent(extra);
                    }
                    int hitsN = Mathf.Max(1, extra);
                    var candsF = new List<BoardSlot>();
                    foreach (var es in enemies)
                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                            es.currentMonster.spyParasiteDmg <= 0 && !es.currentMonster.IsAbilityImmune)
                            candsF.Add(es);
                    for (int hi = 0; hi < hitsN; hi++)
                    {
                        if (candsF.Count == 0) break;
                        var pickF = candsF[UnityEngine.Random.Range(0, candsF.Count)];
                        var tm = pickF.currentMonster;
                        if (tm != null && tm.IsAlive)
                        {
                            DealSpellOrSkillDamage(pickF.slotIndex, tm, Mathf.Max(3, v1 + bonus), m, opponent, player, true, showVfx);
                            if (tm.IsAlive)
                                ApplyV2SkillStatusFx(tm, "freeze", 0, 1, oppIsHuman, pickF.slotIndex, showVfx, player);
                            else
                                candsF.Remove(pickF);
                        }
                    }
                    if (enemies.Count == 0 && opponent != null && opponent.IsAlive)
                        opponent.TakeLeaderDamage(Mathf.Max(4, v1 * hitsN));
                    return true;
                }

                case "wounded_hunter_leap":
                {
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null)
                    {
                        var tm = tgt.currentMonster;
                        bool wounded = tm.currentDef < tm.baseDef;
                        int dmg = Mathf.Max(4, (v1 + bonus) * (wounded ? 2 : 1));
                        DealSpellOrSkillDamage(tgt.slotIndex, tm, dmg, m, opponent, player, true, showVfx);
                        if (!tm.IsAlive)
                        {
                            m.HealDefense(Mathf.Max(4, v2));
                            if (opponent != null && opponent.IsAlive)
                                opponent.TakeLeaderDamage(Mathf.Max(4, v2));
                        }
                    }
                    else if (opponent != null)
                    {
                        opponent.TakeLeaderDamage(Mathf.Max(4, v1 + bonus));
                    }
                    return true;
                }

                case "solar_arena_burst":
                {
                    int dmg = Mathf.Max(4, v1 + bonus);
                    foreach (var es in new List<BoardSlot>(enemies))
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive ||
                            es.currentMonster.spyParasiteDmg > 0 || es.currentMonster.IsAbilityImmune) continue;
                        DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmg, m, opponent, player, true, showVfx);
                    }
                    if (GameManager.Instance != null && m.data != null && !string.IsNullOrEmpty(m.data.element))
                    {
                        GameManager.Instance.ApplySharedEnvironmentChange(player, m.data.element, $"{m.data.element} Arena", null);
                    }
                    return true;
                }

                case "steal_atk_to_def":
                {
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null)
                    {
                        var tm = tgt.currentMonster;
                        int steal = Mathf.Max(2, v1);
                        if (!tm.statusImmune) tm.weakenedAtkFlat += steal;
                        m.ApplyPermBuff(0, steal * 2);
                        DealSpellOrSkillDamage(tgt.slotIndex, tm, steal + bonus, m, opponent, player, true, showVfx);
                        if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"🛡️ +{steal * 2} DEF!", new Color(0.45f, 0.90f, 1f));
                    }
                    return true;
                }

                case "phantom_boss_clone":
                {
                    BoardSlot strongestE = null;
                    int bestSc = int.MinValue;
                    var envNow = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
                    foreach (var es in enemies)
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive ||
                            es.currentMonster.spyParasiteDmg > 0 || es.currentMonster.IsStealthed) continue;
                        int sc = es.currentMonster.GetEffectiveAtk(envNow, opponent) + es.currentMonster.currentDef;
                        if (sc > bestSc) { bestSc = sc; strongestE = es; }
                    }
                    var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(player);
                    if (strongestE != null && strongestE.currentMonster != null && emp != null)
                    {
                        var src = strongestE.currentMonster;
                        int pctC = Mathf.Max(40, v1 > 0 ? v1 : 55);
                        int paC = Mathf.Max(2, V2CardMechanicsEngine.StrictRoundPct(Mathf.Max(2, src.GetEffectiveAtk(envNow, opponent)), pctC));
                        int pdC = Mathf.Max(4, V2CardMechanicsEngine.StrictRoundPct(Mathf.Max(4, src.baseDef), pctC));
                        int cloneId = src.data != null ? src.data.id : 0;
                        var cloned = V2CardMechanicsEngine.SpawnRealCatalogMonster(player, opponent, cloneId, haste: true,
                            fallbackAtk: paC, fallbackDef: pdC,
                            fallbackName: $"Phantom {src.DisplayName}", fallbackTribe: src.data?.tribe ?? "Undead",
                            overrideStats: true, forcedSlot: emp);
                        if (cloned != null && showVfx)
                            SpawnSlotStatusVfx(playerIsHuman, emp.slotIndex, $"👻 PHANTOM ({paC}/{pdC})!", new Color(0.76f, 0.52f, 1f));
                    }
                    return true;
                }

                case "suicide_phoenix_revive":
                {
                    int revCap = op.cap > 0 ? op.cap : 6;
                    CardData bestDead = null;
                    int bestIdx = -1;
                    if (player.graveyard != null && !V2CardMechanicsEngine.IsSelfReviveBanned(player))
                    {
                        for (int gi = player.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var gc = player.graveyard[gi];
                            if (gc != null && gc.cardType == CardType.Monster && gc.id > 0 && gc.id < 9000 && gc.cost <= revCap)
                            {
                                if (bestDead == null || gc.cost > bestDead.cost) { bestDead = gc; bestIdx = gi; }
                            }
                        }
                    }
                    var emp = V2CardMechanicsEngine.FindEmptySlotRespectingCap(player);
                    if (bestDead != null && bestIdx >= 0 && emp != null)
                    {
                        player.graveyard.RemoveAt(bestIdx);
                        var revInst = V2CardMechanicsEngine.SpawnRealCatalogMonster(player, opponent, bestDead.id, haste: true,
                            fallbackAtk: bestDead.atk, fallbackDef: bestDead.def,
                            fallbackName: bestDead.name, fallbackTribe: bestDead.tribe ?? "",
                            overrideStats: false, forcedSlot: emp);
                        if (revInst != null)
                        {
                            revInst.ApplyPermBuff(Mathf.Max(2, v1), 0);
                            if (showVfx) SpawnSlotStatusVfx(playerIsHuman, emp.slotIndex, $"🔥 PHOENIX REVIVE +{Mathf.Max(2, v1)} ATK!", new Color(1f, 0.55f, 0.20f));
                        }
                        if (v2 > 0 && opponent != null && opponent.IsAlive)
                            opponent.TakeLeaderDamage(v2);
                    }
                    return true;
                }

                case "contagion_shot":
                {
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null && tgt.currentMonster.IsAlive && !tgt.currentMonster.IsBarrier)
                        ApplyV2SkillStatusFx(tgt.currentMonster, "contagion", 2, 4, oppIsHuman, tgt.slotIndex, showVfx, player);
                    return true;
                }

                case "vuln_shot":
                {
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null && tgt.currentMonster.IsAlive)
                    {
                        int vd = Mathf.Max(0, v1 + bonus);
                        if (vd > 0) DealSpellOrSkillDamage(tgt.slotIndex, tgt.currentMonster, vd, m, opponent, player, true, showVfx);
                        if (tgt.currentMonster.IsAlive && !tgt.currentMonster.statusImmune)
                        {
                            tgt.currentMonster.vulnerableTurns = Mathf.Max(tgt.currentMonster.vulnerableTurns, op.dur > 0 ? op.dur : 2);
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, tgt.slotIndex, "💥 +50% VULN", new Color(1f, 0.55f, 0.25f));
                        }
                    }
                    return true;
                }

                case "mana_spent_lance":
                {
                    int dmg = Mathf.Max(4, v1 + bonus + Mathf.Min(24, player.manaSpentThisTurn * 2));
                    var tgt = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                    if (tgt != null && tgt.currentMonster != null)
                        DealSpellOrSkillDamage(tgt.slotIndex, tgt.currentMonster, dmg, m, opponent, player, true, showVfx);
                    else if (opponent != null)
                        opponent.TakeLeaderDamage(dmg);
                    return true;
                }
            }
            return false;
        }

        private void ResolveSingleActive(string act, int slot, MonsterInstance m, PlayerState player, PlayerState opponent, int bonusEff, bool showVfx = true, int explicitTargetSlot = -1, int skillIndex = -1, int explicitSecondarySlot = -1)
        {
            // PRIORITY 1: Execute exact Arena_Lab_V2 structured active skill (all 25+ V2 mechanics!)
            int resolvedIdx = skillIndex;
            if (resolvedIdx < 0 && m != null && m.actives != null) resolvedIdx = m.actives.IndexOf(act);
            var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, resolvedIdx);
            // V4.2 Hidden Stance Interception on Enemy Active Skill (HS-02B Absorb / HS-07B Deflect / HS-08A Silence!)
            if (v2op == null || (v2op.kind != "arm_stance_a" && v2op.kind != "arm_stance_b"))
            {
                MonsterInstance tgtEnemyM = (explicitTargetSlot >= 0 && opponent != null && opponent.slots != null &&
                    explicitTargetSlot < opponent.slots.Length && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    ? opponent.slots[explicitTargetSlot].currentMonster : null;
                if (V2CardMechanicsEngine.TryTriggerHiddenStances(opponent, player, "active_skill", casterUnit: m, targetUnit: tgtEnemyM))
                    return;
                if (m == null || !m.IsAlive)
                    return;
            }
            // V4.5 Leader #44 SF: Leader Spirit deals damage ONCE when opponent activates a monster skill
            if (opponent != null && V2CardMechanicsEngine.IsLeaderActiveForPlayer(opponent))
            {
                var olops = V2CardMechanicsEngine.GetLeaderOps(opponent.activeLeader);
                if (olops != null && olops.sf_passive != null && olops.sf_passive.kind == "sf_on_opp_skill_ping_leader" && opponent.slots != null)
                {
                    foreach (var osl in opponent.slots)
                    {
                        if (osl != null && osl.IsOccupied && osl.currentMonster != null && osl.currentMonster.IsAlive &&
                            V2CardMechanicsEngine.DoesUnitMatchOwnerSubFaction(osl.currentMonster, opponent))
                        {
                            player?.TakeLeaderDamage(olops.sf_passive.v1 > 0 ? olops.sf_passive.v1 : 4);
                            break;
                        }
                    }
                    if (m == null || !m.IsAlive) return;
                }
            }
            int preOppHp = opponent != null ? opponent.currentHp : 0;
            if (v2op != null) MonsterMechanicsEngine.OnManualSkillPre(player, opponent, m);
            if (v2op != null && TryResolveV2ActiveSkill(v2op, slot, m, player, opponent, bonusEff, showVfx, explicitTargetSlot, explicitSecondarySlot))
            {
                V2CardMechanicsEngine.OnMonsterActiveSkillUsed(player, opponent, m, resolvedIdx);
                if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(player))
                {
                    var covDbl = V2CardMechanicsEngine.GetCovenantOps(player.activeCovenant);
                    if (covDbl != null && covDbl.cov_single_skill_free_double_trigger && m != null && m.IsAlive && opponent != null && opponent.IsAlive)
                        TryResolveV2ActiveSkill(v2op, slot, m, player, opponent, bonusEff, showVfx, explicitTargetSlot);
                }
                // V2.8 Evolving triggers on Active Skill execution
                string sk = v2op.kind ?? "";
                V2CardMechanicsEngine.AdvanceBoardEvolution(player, opponent, "ally_abilities_used", 1);
                if (opponent != null)
                    V2CardMechanicsEngine.AdvanceBoardEvolution(opponent, player, "opp_abilities_used", 1);
                if (sk == "copy_ally_to_hand" || sk == "copy_enemy_to_hand" || sk == "copy_enemy_hand" || sk == "mirror_enemy_exact")
                    V2CardMechanicsEngine.AdvanceBoardEvolution(player, opponent, "copy_effects_used", 1);
                if (sk == "sac_ally_aether" || sk == "sac_ally_draw2")
                    V2CardMechanicsEngine.AdvanceBoardEvolution(player, opponent, "self_sac_ally_used", 1);
                if (m != null && m.IsAlive && m.isEvolving)
                {
                    if (sk == "buff_ally" || sk == "aoe_ally" || sk == "double_skill_1t" || sk == "grant_ability_ward" || sk == "elem_surge_buff")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_buff_skill_used", 1);
                    if (sk == "heal_leader" || sk == "heal_to_damage")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_heal_skill_used", 1);
                    if (sk == "drain_enemy_mana" || sk == "tax_enemy_hand")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_mana_lock_used", 1);
                    if (sk == "relocate_self")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_relocate_used", 1);
                    if ((sk == "dmg_single" && v2op.fx == "burn") || sk == "curse_vulnerable" || sk == "detonate_dots")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_burn_skill_used", 1);
                    if (sk == "corpse_explosion" || sk == "grave_empower_self" || sk == "revive_board")
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_corpse_skill_used", 1);
                    if (opponent != null && opponent.currentHp < preOppHp)
                        V2CardMechanicsEngine.AdvanceEvolution(player, opponent, m, "self_hits_commander", 1);
                }
                if (sk == "reposition_ally" || sk == "swap_ally_lanes")
                    V2CardMechanicsEngine.AdvanceBoardEvolution(player, opponent, "self_relocate_used", 1);
                EvoMechanicsEngine.OnSkillActivated(player, opponent, m, v2op, isManual: true);
                BarrierMechanicsEngine.OnManualSkill(player, opponent, m);
                if (player != null && player.evoEchoTribePrimed && EvoMechanicsEngine.IsMage(m) && sk != "evo_prime_tribe_skill_echo" && m != null && m.IsAlive && opponent != null && opponent.IsAlive)
                {
                    player.evoEchoTribePrimed = false;
                    TryResolveV2ActiveSkill(v2op, slot, m, player, opponent, bonusEff, showVfx, explicitTargetSlot);
                }
                return;
            }

            var enemies = GetAliveSlots(opponent);
            var allies = GetAliveSlots(player);
            bool playerIsHuman = GameManager.Instance != null && (player == GameManager.Instance.humanPlayer);
            bool oppIsHuman = !playerIsHuman;
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;

            // --- FIRE ---
            if (act.Contains("Hell of Annihilation"))
            {
                int dmg = 18 + bonusEff;
                if (enemies.Count > 0)
                {
                    foreach (var es in enemies)
                        DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmg, m, opponent, player, true, showVfx);
                }
                else
                {
                    opponent.TakeLeaderDamage(dmg);
                    if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{dmg} 🔥", new Color(1f, 0.45f, 0.15f));
                }
            }
            else if (act.Contains("Volcanic Eruption"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.currentDef < 30 + bonusEff)
                    {
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🌋 OBLITERATED!", new Color(1f, 0.35f, 0.15f));
                        targetSlot.currentMonster.currentDef = 0;
                        HandleMonsterDeath(opponent, player, targetSlot.slotIndex, targetSlot.currentMonster, m);
                    }
                    else
                    {
                        DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 18 + bonusEff, m, opponent, player, true, showVfx);
                    }
                }
            }
            else if (act.Contains("Fireball"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 16 + bonusEff, m, opponent, player, false, showVfx);
            }
            else if (act.Contains("Ember Blast"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    int idx = targetSlot.slotIndex;
                    DealSpellOrSkillDamage(idx, targetSlot.currentMonster, 8 + bonusEff, m, opponent, player, false, showVfx);
                    foreach (int adj in new[] { idx - 1, idx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && opponent.slots[adj] != null && opponent.slots[adj].IsOccupied)
                            DealSpellOrSkillDamage(adj, opponent.slots[adj].currentMonster, 8, m, opponent, player, false, showVfx);
                    }
                }
            }
            else if (act.Contains("Lava Torrent"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 15 + bonusEff, m, opponent, player, false, showVfx);
            }
            else if (act.Contains("Cinder Nova"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    var em = targetSlot.currentMonster;
                    DealSpellOrSkillDamage(targetSlot.slotIndex, em, 12 + bonusEff, m, opponent, player, false, showVfx);
                    if (em.IsAlive && em.HasPassiveSubstr("Immunity to Fire") == null &&
                        em.HasPassiveSubstr("Moisture Shield") == null && em.HasPassiveSubstr("Water Resilience") == null)
                    {
                        em.burnDmg = Mathf.Max(em.burnDmg, 4);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🔥 BURN 4/T!", new Color(1f, 0.45f, 0.15f));
                    }
                }
            }
            else if (act.Contains("Purging Flame"))
            {
                MonsterInstance ally;
                if (explicitTargetSlot >= 0 && explicitTargetSlot < player.slots.Length && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                {
                    ally = player.slots[explicitTargetSlot].currentMonster;
                }
                else
                {
                    ally = m;
                    foreach (var al in allies)
                    {
                        if (al.currentMonster.burnDmg > 0 || al.currentMonster.poisonDmg > 0 || al.currentMonster.frozenTurns > 0 || al.currentMonster.weakenedTurns > 0)
                        {
                            ally = al.currentMonster;
                            break;
                        }
                    }
                }
                ally.burnDmg = 0;
                ally.poisonDmg = 0;
                ally.frozenTurns = 0;
                ally.weakenedTurns = 0;
                ally.silencedTurns = 0;
                ally.bonusAtk += 6 + bonusEff;
                ally.AddBonusDef(6);
                int aSlot = ally.currentSlot != null ? ally.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🔥 CLEANSED +{6 + bonusEff}/+6", new Color(1f, 0.65f, 0.25f));
            }
            // --- WATER ---
            else if (act.Contains("Sweeping Tsunami"))
            {
                foreach (var es in enemies)
                {
                    es.currentMonster.bonusAtk = 0;
                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Abyssal Submersion"))
            {
                int frozenCount = 0;
                foreach (int vIdx in new[] { 2, 3 })
                {
                    if (opponent.slots[vIdx] != null && opponent.slots[vIdx].IsOccupied)
                    {
                        var em = opponent.slots[vIdx].currentMonster;
                        if (em.HasPassiveSubstr("Immunity to Water") == null)
                        {
                            em.frozenTurns = Mathf.Max(em.frozenTurns, 1);
                            em.canAttack = false;
                            frozenCount++;
                            if (showVfx) SpawnSlotStatusVfx(oppIsHuman, vIdx, "❄️ FROZEN!", new Color(0.45f, 0.85f, 1f));
                        }
                    }
                }
                if (frozenCount == 0)
                {
                    foreach (var es in enemies)
                    {
                        es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, 1);
                        es.currentMonster.canAttack = false;
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, "❄️ FROZEN!", new Color(0.45f, 0.85f, 1f));
                        if (++frozenCount >= 2) break;
                    }
                }
            }
            else if (act.Contains("Water Vortex"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    var em = targetSlot.currentMonster;
                    em.canAttack = false;
                    int idx = targetSlot.slotIndex;
                    if (!em.HasEarthSteadfastness(activeEnv))
                    {
                        foreach (int adj in new[] { idx - 1, idx + 1 })
                        {
                            if (adj >= 0 && adj < 6 && opponent.slots[adj] != null && !opponent.slots[adj].IsOccupied)
                            {
                                targetSlot.ClearSlot();
                                opponent.slots[adj].PlaceMonster(em);
                                idx = adj;
                                break;
                            }
                        }
                    }
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, idx, "🌊 VORTEX!", new Color(0.3f, 0.75f, 1f));
                    DealSpellOrSkillDamage(idx, em, 14 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Abyssal Geyser"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    var em = targetSlot.currentMonster;
                    em.bubbleShield = false;
                    em.bonusAtk = Mathf.Min(0, em.bonusAtk);
                    em.tempTurnAtk = Mathf.Min(0, em.tempTurnAtk);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🌊 STRIPPED!", new Color(0.35f, 0.85f, 1f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, em, 13 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Healing Stream"))
            {
                var target = GetAllyTarget(m, allies, player, false, explicitTargetSlot);
                target.HealDefense(20 + bonusEff);
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"+{20 + bonusEff} DEF 💚", new Color(0.35f, 1f, 0.55f));
            }
            else if (act.Contains("Safety Bubble"))
            {
                MonsterInstance target;
                if (explicitTargetSlot >= 0 && explicitTargetSlot < player.slots.Length && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                {
                    target = player.slots[explicitTargetSlot].currentMonster;
                }
                else
                {
                    target = m;
                    foreach (var al in allies)
                    {
                        if (!al.currentMonster.bubbleShield)
                        {
                            target = al.currentMonster;
                            break;
                        }
                    }
                }
                target.bubbleShield = true;
                target.AddBonusDef(10);
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, "🫧 BUBBLE SHIELD!", new Color(0.45f, 0.90f, 1f));
            }
            // --- ICE ---
            else if (act.Contains("Ice Age"))
            {
                foreach (var es in enemies)
                {
                    if (es.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                    {
                        es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, 1);
                        es.currentMonster.canAttack = false;
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, "❄️ FROZEN!", new Color(0.55f, 0.92f, 1f));
                    }
                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 10 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Frost Shatter"))
            {
                BoardSlot chosenSlot = (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                    ? opponent.slots[explicitTargetSlot]
                    : null;

                if (chosenSlot == null)
                {
                    foreach (var es in enemies)
                    {
                        if (es.currentMonster.frozenTurns > 0)
                        {
                            chosenSlot = es;
                            break;
                        }
                    }
                }
                if (chosenSlot == null)
                {
                    chosenSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                }

                if (chosenSlot != null)
                {
                    if (chosenSlot.currentMonster.frozenTurns > 0)
                    {
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, chosenSlot.slotIndex, "💥 SHATTERED!", new Color(0.55f, 0.95f, 1f));
                        chosenSlot.currentMonster.currentDef = 0;
                        HandleMonsterDeath(opponent, player, chosenSlot.slotIndex, chosenSlot.currentMonster, m);
                    }
                    else
                    {
                        if (chosenSlot.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                        {
                            chosenSlot.currentMonster.frozenTurns = Mathf.Max(chosenSlot.currentMonster.frozenTurns, 1);
                            chosenSlot.currentMonster.canAttack = false;
                        }
                        DealSpellOrSkillDamage(chosenSlot.slotIndex, chosenSlot.currentMonster, 18 + bonusEff, m, opponent, player, true, showVfx);
                    }
                }
            }
            else if (act.Contains("Ice Spear"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                    {
                        targetSlot.currentMonster.frozenTurns = Mathf.Max(targetSlot.currentMonster.frozenTurns, 1);
                        targetSlot.currentMonster.canAttack = false;
                    }
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Cryo Lance"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                    {
                        targetSlot.currentMonster.frozenTurns = Mathf.Max(targetSlot.currentMonster.frozenTurns, 1);
                        targetSlot.currentMonster.canAttack = false;
                    }
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 12 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Snow Wall"))
            {
                var target = GetAllyTarget(m, allies, player, false, explicitTargetSlot);
                target.AddBonusDef(24 + bonusEff);
                target.bonusAtk += 3;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"❄️ +3 ATK / +{24 + bonusEff} DEF", new Color(0.6f, 0.92f, 1f));
            }
            // --- ELECTRIC ---
            else if (act.Contains("Grand Thunderstorm"))
            {
                int perBolt = 8 + bonusEff / 2;
                for (int b = 0; b < 4; b++)
                {
                    var aliveEnemies = GetAliveSlots(opponent);
                    if (aliveEnemies.Count > 0)
                    {
                        var pick = aliveEnemies[UnityEngine.Random.Range(0, aliveEnemies.Count)];
                        DealSpellOrSkillDamage(pick.slotIndex, pick.currentMonster, perBolt, m, opponent, player, true, showVfx);
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(perBolt);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{perBolt} ⚡", new Color(1f, 0.9f, 0.25f));
                    }
                }
            }
            else if (act.Contains("Total Neural Paralysis"))
            {
                foreach (var es in enemies)
                {
                    if (es.currentMonster.HasPassiveSubstr("Immunity to Electric") == null)
                    {
                        es.currentMonster.silencedTurns = Mathf.Max(es.currentMonster.silencedTurns, 2);
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, "🔒 SILENCED!", new Color(1f, 0.88f, 0.25f));
                    }
                }
            }
            else if (act.Contains("Sudden Shock"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, false, showVfx);
            }
            else if (act.Contains("Static Jolt"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.HasPassiveSubstr("Immunity to Electric") == null)
                        targetSlot.currentMonster.silencedTurns = Mathf.Max(targetSlot.currentMonster.silencedTurns, 1);
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 9 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Energy Surge"))
            {
                var target = GetAllyTarget(m, allies, player, true, explicitTargetSlot);
                target.bonusAtk += 8 + bonusEff;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"⚡ +{8 + bonusEff} ATK!", new Color(1f, 0.92f, 0.25f));
            }
            // --- AIR ---
            else if (act.Contains("Sweeping Cyclone"))
            {
                if (enemies.Count > 0)
                {
                    BoardSlot best = (explicitTargetSlot >= 0 && explicitTargetSlot < 6 && opponent.slots[explicitTargetSlot] != null && opponent.slots[explicitTargetSlot].IsOccupied)
                        ? opponent.slots[explicitTargetSlot]
                        : null;
                    if (best == null)
                    {
                        best = enemies[0];
                        foreach (var es in enemies)
                        {
                            if (es.currentMonster.data.cost > best.currentMonster.data.cost) best = es;
                        }
                    }
                    var bm = best.currentMonster;
                    if (!bm.HasEarthSteadfastness(activeEnv) && bm.HasPassiveSubstr("Nimble Agility") == null && bm.HasPassiveSubstr("Immunity to Air") == null)
                    {
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, best.slotIndex, "🌪️ BOUNCED!", new Color(0.5f, 0.95f, 0.8f));
                        if (bm.data != null && bm.data.id < 9000) opponent.AddCardToHandWithBurnLimit(bm.data);
                        best.ClearSlot();
                    }
                    else
                    {
                        DealSpellOrSkillDamage(best.slotIndex, bm, 14 + bonusEff, m, opponent, player, true, showVfx);
                    }
                }
            }
            else if (act.Contains("Winds of Annihilation"))
            {
                foreach (var es in enemies)
                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 15 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Cutting Gale"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 12 + bonusEff, m, opponent, player, false, showVfx);
                    var remaining = GetAliveSlots(opponent);
                    if (remaining.Count >= 2)
                    {
                        var s1 = remaining[0];
                        var s2 = remaining[remaining.Count - 1];
                        if (!s1.currentMonster.HasEarthSteadfastness(activeEnv) && !s2.currentMonster.HasEarthSteadfastness(activeEnv))
                        {
                            var m1 = s1.currentMonster;
                            var m2 = s2.currentMonster;
                            s1.ClearSlot();
                            s2.ClearSlot();
                            s1.PlaceMonster(m2);
                            s2.PlaceMonster(m1);
                        }
                    }
                }
            }
            else if (act.Contains("Hastening Breeze"))
            {
                MonsterInstance target;
                if (explicitTargetSlot >= 0 && explicitTargetSlot < player.slots.Length && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                {
                    target = player.slots[explicitTargetSlot].currentMonster;
                }
                else
                {
                    target = !m.canAttack ? m : GetBestAllyForOffensiveBuff(m, allies);
                    foreach (var al in allies)
                    {
                        if (!al.currentMonster.canAttack && al.currentMonster != m &&
                            (al.currentMonster.baseAtk + al.currentMonster.bonusAtk) > (m.baseAtk + m.bonusAtk))
                        {
                            target = al.currentMonster;
                        }
                    }
                }
                target.canAttack = true;
                target.bonusAtk += 5 + bonusEff;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🌪️ READY! +{5 + bonusEff} ATK", new Color(0.45f, 1f, 0.78f));
            }
            else if (act.Contains("Tempest Tailwind"))
            {
                MonsterInstance target = null;
                if (explicitTargetSlot >= 0 && explicitTargetSlot < player.slots.Length && player.slots[explicitTargetSlot] != null && player.slots[explicitTargetSlot].IsOccupied)
                {
                    target = player.slots[explicitTargetSlot].currentMonster;
                }
                else
                {
                    foreach (var al in allies)
                    {
                        if (!al.currentMonster.canAttack) { target = al.currentMonster; break; }
                    }
                    if (target == null) target = GetBestAllyForOffensiveBuff(m, allies);
                }
                target.canAttack = true;
                target.AddBonusDef(6 + bonusEff / 2);
                if (target.HasPassiveSubstr("Mist Veil") == null)
                    target.passives.Add("Mist Veil: 15% Evasion");
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, "🌪️ TAILWIND VEIL!", new Color(0.45f, 1f, 0.85f));
            }
            // --- EARTH ---
            else if (act.Contains("Great Earth Fissure"))
            {
                BoardSlot targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (explicitTargetSlot < 0 && (targetSlot == null || (targetSlot.slotIndex != 2 && targetSlot.slotIndex != 3)))
                {
                    foreach (int vIdx in new[] { 2, 3 })
                    {
                        if (opponent.slots[vIdx] != null && opponent.slots[vIdx].IsOccupied)
                        {
                            targetSlot = opponent.slots[vIdx];
                            break;
                        }
                    }
                }
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.currentDef <= 32 + bonusEff)
                    {
                        if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🪨 CRUSHED!", new Color(0.85f, 0.65f, 0.35f));
                        targetSlot.currentMonster.currentDef = 0;
                        HandleMonsterDeath(opponent, player, targetSlot.slotIndex, targetSlot.currentMonster, m);
                    }
                    else
                    {
                        DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 25 + bonusEff, m, opponent, player, true, showVfx);
                    }
                }
            }
            else if (act.Contains("Immortal Mountain Shield"))
            {
                player.teamImmuneTurns = Mathf.Max(player.teamImmuneTurns, 1);
                foreach (var al in allies)
                {
                    al.currentMonster.AddBonusDef(6 + bonusEff / 2);
                    al.currentMonster.bonusAtk += 4;
                }
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "🛡️ MOUNTAIN AEGIS!", new Color(0.95f, 0.85f, 0.35f));
            }
            else if (act.Contains("Iron Dome Shield"))
            {
                player.teamImmuneTurns = Mathf.Max(player.teamImmuneTurns, 1);
                foreach (var al in allies)
                {
                    al.currentMonster.AddBonusDef(8 + bonusEff / 2);
                    al.currentMonster.bonusAtk += 4;
                }
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "🛡️ IRON DOME!", new Color(0.85f, 0.85f, 0.95f));
            }
            else if (act.Contains("Earthquake Strike"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    int idx = targetSlot.slotIndex;
                    DealSpellOrSkillDamage(idx, targetSlot.currentMonster, 15 + bonusEff, m, opponent, player, false, showVfx);
                    foreach (int adj in new[] { idx - 1, idx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && opponent.slots[adj] != null && opponent.slots[adj].IsOccupied)
                            DealSpellOrSkillDamage(adj, opponent.slots[adj].currentMonster, 5, m, opponent, player, false, showVfx);
                    }
                }
            }
            else if (act.Contains("Tectonic Slam"))
            {
                player.shield += 5;
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    int idx = targetSlot.slotIndex;
                    DealSpellOrSkillDamage(idx, targetSlot.currentMonster, 11 + bonusEff, m, opponent, player, false, showVfx);
                    foreach (int adj in new[] { idx - 1, idx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && opponent.slots[adj] != null && opponent.slots[adj].IsOccupied)
                            DealSpellOrSkillDamage(adj, opponent.slots[adj].currentMonster, 5, m, opponent, player, false, showVfx);
                    }
                }
            }
            else if (act.Contains("Stone Fortification"))
            {
                var target = GetAllyTarget(m, allies, player, false, explicitTargetSlot);
                target.AddBonusDef(15 + bonusEff);
                if (target.HasPassiveSubstr("Earth Steadfastness") == null)
                {
                    target.passives.Add("Earth Steadfastness: Immune to displacement and bounce");
                }
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🪨 +{15 + bonusEff} DEF ANCHORED", new Color(0.85f, 0.65f, 0.38f));
            }
            // --- NATURE ---
            else if (act.Contains("Wrath of Nature"))
            {
                var treant = CreateTokenData(9998, "Nature", "Giants", "Defender", 2, 2, 6, 30,
                    "Poison Thorns: Deals 3 damage and applies 2/T Venom to attackers",
                    "Summoned Treant Guardian (30 DEF, Poison Thorns).");
                SpawnTokensOnFlanks(player, treant, false);
            }
            else if (act.Contains("Hive Swarm Call"))
            {
                var beetle = CreateTokenData(9996, "Nature", "Insects", "Attacker", 2, 2, 6, 12,
                    "Briar Dart: Applies 2/turn Poison on combat strike",
                    "Summoned Venom Beetle (6 ATK, 12 DEF, Briar Dart).");
                SpawnTokensOnFlanks(player, beetle, true);
            }
            else if (act.Contains("Organic Blight Poison"))
            {
                foreach (var es in enemies)
                {
                    if (es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                        es.currentMonster.poisonDmg = Mathf.Max(es.currentMonster.poisonDmg, 6);
                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 7 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Strangling Roots"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.frozenTurns = Mathf.Max(targetSlot.currentMonster.frozenTurns, 2);
                    targetSlot.currentMonster.canAttack = false;
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🌿 PARALYZED 2T!", new Color(0.35f, 0.90f, 0.40f));
                }
            }
            else if (act.Contains("Venom Thorn Volley"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    if (targetSlot.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                        targetSlot.currentMonster.poisonDmg = Mathf.Max(targetSlot.currentMonster.poisonDmg, 6);
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Blighted Fang"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.weakenedTurns = Mathf.Max(targetSlot.currentMonster.weakenedTurns, 2);
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 12 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            else if (act.Contains("Nectar of Life"))
            {
                int healAmt = 28 + bonusEff;
                player.HealLeader(healAmt, opponent);
                player.shield += 10;
                m.HealDefense(10);
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "", Color.green, true, healAmt);
            }
            // --- LIGHT ---
            else if (act.Contains("Grand Light Resurrection"))
            {
                CardData bestFallen = null;
                if (!V2CardMechanicsEngine.IsSelfReviveBanned(player))
                {
                    foreach (var g in player.graveyard)
                    {
                        if (g != null && g.cardType == CardType.Monster && g.id < 9000)
                        {
                            if (bestFallen == null || g.cost > bestFallen.cost) bestFallen = g;
                        }
                    }
                }
                var empSl = V2CardMechanicsEngine.FindEmptySlotRespectingCap(player);
                int emptySlot = empSl != null ? empSl.slotIndex : -1;
                if (bestFallen != null && emptySlot != -1)
                {
                    player.graveyard.Remove(bestFallen);
                    int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                    var revived = new MonsterInstance(bestFallen, turn);
                    revived.canAttack = false;
                    player.slots[emptySlot].PlaceMonster(revived);
                    V2CardMechanicsEngine.ApplyV2OnMonsterSummoned(player, opponent, emptySlot, revived);
                    int revDisc = V2CardMechanicsEngine.GetCovenantReviveDiscount(player);
                    if (revDisc > 0) player.currentMana += revDisc;
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, emptySlot, "✨ REVIVED!", new Color(1f, 0.95f, 0.55f));
                }
                else
                {
                    int fHeal = 24 + bonusEff;
                    player.HealLeader(fHeal, opponent);
                    if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "", Color.green, true, fHeal);
                }
            }
            else if (act.Contains("Absolute Sun Judgment"))
            {
                int healAmt = 45 + bonusEff;
                player.HealLeader(healAmt, opponent);
                foreach (var al in allies) al.currentMonster.AddBonusDef(8);
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "", Color.green, true, healAmt);
            }
            else if (act.Contains("Dawn Ray"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Searing Judgment"))
            {
                player.HealLeader(8, opponent);
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Blessing of Light"))
            {
                var target = GetAllyTarget(m, allies, player, true, explicitTargetSlot);
                int boost = Mathf.Max(8, target.baseAtk) + bonusEff;
                target.bonusAtk += boost;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"✨ +{boost} ATK!", new Color(1f, 0.95f, 0.50f));
            }
            else if (act.Contains("Sanctified Aegis"))
            {
                var target = GetAllyTarget(m, allies, player, false, explicitTargetSlot);
                target.AddBonusDef(10 + bonusEff);
                target.bubbleShield = true;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🫧 +{10 + bonusEff} DEF AEGIS!", new Color(1f, 0.95f, 0.65f));
            }
            else if (act.Contains("Pack Alpha Roar"))
            {
                var target = GetAllyTarget(m, allies, player, true, explicitTargetSlot);
                int boost = 6 + bonusEff / 2;
                target.bonusAtk += boost;
                target.AddBonusDef(6);
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🐺 +{boost} / +6!", new Color(0.95f, 0.80f, 0.35f));
            }
            else if (act.Contains("Arcane Infusion"))
            {
                var target = GetAllyTarget(m, allies, player, true, explicitTargetSlot);
                target.burnDmg = 0;
                target.poisonDmg = 0;
                target.frozenTurns = 0;
                target.weakenedTurns = 0;
                target.silencedTurns = 0;
                target.bonusAtk += 8 + bonusEff;
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, $"🔮 INFUSED +{8 + bonusEff}!", new Color(0.88f, 0.55f, 1f));
            }
            else if (act.Contains("Dwarven Forge Blessing"))
            {
                player.shield += 12 + bonusEff;
                foreach (var al in allies) al.currentMonster.AddBonusDef(6);
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, $"⚒️ +{12 + bonusEff} SHIELD!", new Color(0.90f, 0.72f, 0.40f));
            }
            // --- DARK ---
            else if (act.Contains("Total Eclipse"))
            {
                opponent.denyDrawSacTurns = Mathf.Max(opponent.denyDrawSacTurns, 1);
                if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, "🌑 TOTAL ECLIPSE!", new Color(0.75f, 0.35f, 0.95f));
            }
            else if (act.Contains("Soul Reap"))
            {
                var sorted = new List<BoardSlot>(enemies);
                sorted.Sort((a, b) => a.currentMonster.currentDef.CompareTo(b.currentMonster.currentDef));
                int count = Mathf.Min(2, sorted.Count);
                for (int i = 0; i < count; i++)
                {
                    var es = sorted[i];
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, "💀 REAPED!", new Color(0.75f, 0.30f, 0.95f));
                    es.currentMonster.currentDef = 0;
                    HandleMonsterDeath(opponent, player, es.slotIndex, es.currentMonster, m);
                }
            }
            else if (act.Contains("Shadow Strike"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    player.HealLeader(5, opponent);
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, false, showVfx);
                    if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "", Color.green, true, 5);
                }
            }
            else if (act.Contains("Blood Eclipse Drain"))
            {
                player.HealLeader(7, opponent);
                m.HealDefense(3);
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, false, showVfx);
                if (showVfx) SpawnLeaderStatusVfx(playerIsHuman, "", Color.green, true, 7);
            }
            else if (act.Contains("Soul Lock"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null && targetSlot.currentMonster.HasPassiveSubstr("Immunity to Electric") == null)
                {
                    targetSlot.currentMonster.silencedTurns = Mathf.Max(targetSlot.currentMonster.silencedTurns, 2);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🔒 SOUL LOCKED!", new Color(0.75f, 0.35f, 0.95f));
                }
            }
            // --- MECHA ---
            else if (act.Contains("Destructive Ion Cannon"))
            {
                int cannonDmg = 50 + bonusEff;
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                {
                    int rem = Mathf.Max(0, cannonDmg - targetSlot.currentMonster.currentDef);
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, cannonDmg, m, opponent, player, true, showVfx);
                    if (rem > 0)
                    {
                        opponent.TakeLeaderDamage(rem);
                        if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{rem} HP!", new Color(1f, 0.3f, 0.3f));
                    }
                }
                else
                {
                    opponent.TakeLeaderDamage(cannonDmg);
                    if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, $"-{cannonDmg} HP!", new Color(1f, 0.3f, 0.3f));
                }
            }
            else if (act.Contains("Guided Missile"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 15 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("System Reboot"))
            {
                m.burnDmg = 0;
                m.poisonDmg = 0;
                m.frozenTurns = 0;
                m.silencedTurns = 0;
                m.weakenedTurns = 0;
                m.HealDefense(18 + bonusEff);
                m.bonusAtk += 5;
                m.bubbleShield = true;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"⚙️ REBOOT +5/+{18 + bonusEff}", new Color(0.75f, 0.85f, 0.95f));
            }
            // --- UNDEAD / DARK ---
            else if (act.Contains("Graveyard Summoning"))
            {
                var ghost = CreateTokenData(9999, "Dark", "Undead", "Attacker", 2, 2, 12, 14,
                    "Ethereal Body: 35% chance to evade normal monster strikes",
                    "Summoned Spectral Undead (12 ATK, 14 DEF, Ethereal Body).");
                SpawnTokensOnFlanks(player, ghost, true);
            }
            else if (act.Contains("Soul Drain"))
            {
                foreach (var es in enemies)
                {
                    var em = es.currentMonster;
                    em.baseAtk = Mathf.Max(1, em.baseAtk / 2);
                    em.currentDef = Mathf.Max(1, em.currentDef / 2);
                    em.weakenedTurns = Mathf.Max(em.weakenedTurns, 1);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, es.slotIndex, "👻 STATS HALVED!", new Color(0.75f, 0.50f, 0.95f));
                }
            }
            else if (act.Contains("Touch of the Beyond"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, false, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Spectral Terror"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.frozenTurns = Mathf.Max(targetSlot.currentMonster.frozenTurns, 1);
                    targetSlot.currentMonster.canAttack = false;
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "👻 TERRIFIED!", new Color(0.75f, 0.50f, 0.95f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 8 + bonusEff, m, opponent, player, false, showVfx);
                }
            }
            // --- ARCANE ---
            else if (act.Contains("Grand Mana Blast"))
            {
                foreach (var es in enemies)
                    DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
                opponent.TakeLeaderDamage(10);
                if (showVfx) SpawnLeaderStatusVfx(oppIsHuman, "-10 HP!", new Color(0.95f, 0.45f, 0.95f));
            }
            else if (act.Contains("Arcane Time Warp"))
            {
                foreach (var al in allies)
                {
                    al.currentMonster.canAttack = true;
                    al.currentMonster.bonusAtk += 5 + bonusEff;
                    if (showVfx) SpawnSlotStatusVfx(playerIsHuman, al.slotIndex, $"🔮 TIME WARP! +{5 + bonusEff}", new Color(0.95f, 0.50f, 0.95f));
                }
            }
            else if (act.Contains("Arcane Arrow"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 15 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Astral Bolt"))
            {
                player.shield += 8;
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Elemental Shift"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.weakenedTurns = Mathf.Max(targetSlot.currentMonster.weakenedTurns, 2);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🔮 WEAKENED 2T!", new Color(0.95f, 0.50f, 0.95f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Quicksand Snare"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.silencedTurns = Mathf.Max(targetSlot.currentMonster.silencedTurns, 1);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🏜️ SLOWED!", new Color(0.92f, 0.70f, 0.15f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 8 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Dust Mirage"))
            {
                var target = GetAllyTarget(m, allies, player, false, explicitTargetSlot);
                int aSlot = target.currentSlot != null ? target.currentSlot.slotIndex : slot;
                target.AddBonusDef(10 + bonusEff);
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, aSlot, "🏜️ MIRAGE +30% EVADE", new Color(0.92f, 0.70f, 0.15f));
            }
            else if (act.Contains("Dune Blast"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 10 + bonusEff, m, opponent, player, true, showVfx);
            }
            else if (act.Contains("Desert Sandstorm") || act.Contains("Sand Sandstorm"))
            {
                foreach (var eSlot in enemies)
                {
                    if (eSlot != null && eSlot.IsOccupied && eSlot.currentMonster != null && eSlot.currentMonster.IsAlive)
                        DealSpellOrSkillDamage(eSlot.slotIndex, eSlot.currentMonster, 12 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Quicksand Sinkhole"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.frozenTurns = Mathf.Max(targetSlot.currentMonster.frozenTurns, 1);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🏜️ TRAPPED!", new Color(0.92f, 0.70f, 0.15f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 14 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else if (act.Contains("Mirage Shift"))
            {
                m.AddBonusDef(20 + bonusEff);
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, "🏜️ SHIFT +20 DEF", new Color(0.92f, 0.70f, 0.15f));
            }
            else if (act.Contains("Cataclysmic Sandstorm"))
            {
                foreach (var eSlot in enemies)
                {
                    if (eSlot != null && eSlot.IsOccupied && eSlot.currentMonster != null && eSlot.currentMonster.IsAlive)
                    {
                        eSlot.currentMonster.bonusAtk = Mathf.Max(0, eSlot.currentMonster.bonusAtk - 5);
                        DealSpellOrSkillDamage(eSlot.slotIndex, eSlot.currentMonster, 16 + bonusEff, m, opponent, player, true, showVfx);
                    }
                }
            }
            else if (act.Contains("Pharaoh's Doom Curse"))
            {
                var targetSlot = GetEnemyTarget(slot, enemies, opponent, true, explicitTargetSlot);
                if (targetSlot != null)
                {
                    targetSlot.currentMonster.silencedTurns = Mathf.Max(targetSlot.currentMonster.silencedTurns, 3);
                    if (showVfx) SpawnSlotStatusVfx(oppIsHuman, targetSlot.slotIndex, "🏜️ PHARAOH'S CURSE!", new Color(0.92f, 0.70f, 0.15f));
                    DealSpellOrSkillDamage(targetSlot.slotIndex, targetSlot.currentMonster, 22 + bonusEff, m, opponent, player, true, showVfx);
                }
            }
            else
            {
                m.AddBonusDef(15 + bonusEff);
                m.bonusAtk += 5;
                if (showVfx) SpawnSlotStatusVfx(playerIsHuman, slot, $"+5 ATK / +{15 + bonusEff} DEF", Color.cyan);
            }
        }

        public int ComputeAttackPower(int slot, MonsterInstance m, MonsterInstance oppM, EnvironmentCardData activeEnv, PlayerState opponent, PlayerState owner = null)
        {
            if (owner == null) CommanderSpiritEffects.TryResolveOwner(m, out owner, out _, out _);
            int atk = m.GetEffectiveAtk(activeEnv, owner);
            int lvlIdx = activeEnv != null ? Mathf.Clamp(activeEnv.level - 1, 0, 2) : 0;

            if ((slot == 0 || slot == 1 || slot == 4 || slot == 5) && opponent != null && opponent.slots != null)
            {
                for (int eIdx = 0; eIdx < 6; eIdx++)
                {
                    var es = opponent.slots[eIdx];
                    if (es != null && es.IsOccupied && es.currentMonster.IsAlive && es.currentMonster.HasPassiveSubstr("Polar Winds") != null)
                        atk = Mathf.Max(0, atk - 4);
                }
            }

            atk = Mathf.Max(0, atk - CommanderSpiritEffects.GetEnemyDreadAtkPenalty(opponent, m));

            bool hasGlacialCmd = false;
            if (owner != null && owner.slots != null)
            {
                foreach (var aslot in owner.slots)
                {
                    if (aslot != null && aslot.IsOccupied && aslot.currentMonster.IsAlive && aslot.currentMonster.HasPassiveSubstr("Glacial Command") != null)
                    {
                        hasGlacialCmd = true;
                        break;
                    }
                }
            }

            if (oppM != null && oppM.IsAlive)
            {
                if (oppM.HasPassiveSubstr("Chilling Gaze") != null) atk = Mathf.Max(0, atk - 1);
                if (oppM.HasPassiveSubstr("Light Chill") != null) atk = Mathf.Max(0, atk - 3);
                if (oppM.HasPassiveSubstr("Aura of Dread") != null && m.HasPassiveSubstr("Immunity to Dark") == null && m.HasPassiveSubstr("Sacred Light Ward") == null)
                    atk = Mathf.Max(0, atk - 4);
                if (oppM.HasPassiveSubstr("Water Submersion") != null && m.HasPassiveSubstr("Immunity to Water") == null)
                    atk = Mathf.Max(0, atk - 4);
                if (oppM.HasPassiveSubstr("Fierce Gale") != null) atk = Mathf.RoundToInt(atk * 0.75f);
                if (oppM.HasPassiveSubstr("Majestic Brightness") != null && UnityEngine.Random.value < 0.30f) atk = Mathf.RoundToInt(atk * 0.55f);

                if (m.HasPassiveSubstr("Vanguard Duelist") != null) atk += 5;
                if (m.HasPassiveSubstr("Ice Blade") != null && oppM.frozenTurns > 0) atk += 5;
                if (m.HasPassiveSubstr("Frostbite Claw") != null && (oppM.frozenTurns > 0 || oppM.weakenedTurns > 0)) atk += 3;
                if (hasGlacialCmd && m.data.element == "Ice" && oppM.frozenTurns > 0) atk += 4;
                if (m.HasPassiveSubstr("Boulder Bash") != null && (oppM.data.role == "Defender" || oppM.data.role == "Pure Shield")) atk += 3;
                if (m.HasPassiveSubstr("Sunlit Fang") != null && (oppM.data.element == "Dark" || oppM.data.tribe == "Undead")) atk += 3;
                if (m.HasPassiveSubstr("Valkyrie Charge") != null && oppM.data.cost > m.data.cost) atk += 3;
            }

            // V4.4 Berserk: +45% ATK bonus while Berserk is active
            if (m.berserkTurns > 0 && atk > 0)
            {
                atk += Mathf.Max(1, (atk * m.berserkAtkPct) / 100);
            }

            return Mathf.Max(0, atk);
        }

        #endregion

        public bool ResolveCombatTargetForLane(int slotIdx, PlayerState attacker, PlayerState defender, EnvironmentCardData activeEnv, out int targetSlotIdx, out bool isDirectToLeader, out int atkPower)
        {
            targetSlotIdx = slotIdx;
            isDirectToLeader = false;
            atkPower = 0;
            if (attacker == null || defender == null || attacker.slots == null || defender.slots == null) return false;
            if (slotIdx < 0 || slotIdx >= attacker.slots.Length) return false;

            var slot = attacker.slots[slotIdx];
            if (slot == null || !slot.IsOccupied || slot.currentMonster == null || !slot.currentMonster.IsAlive) return false;
            var attackerMonster = slot.currentMonster;
            if (!attackerMonster.canAttack || attackerMonster.frozenTurns > 0 || attackerMonster.sleepTurns > 0 || attackerMonster.disarmTurns > 0 || attackerMonster.cocoonTurns > 0) return false;

            // V4.4 Blind: redirects normal attack to a random valid enemy monster slot
            if (attackerMonster.blindTurns > 0 && defender != null && defender.slots != null)
            {
                var blindCands = new List<int>();
                for (int bi = 0; bi < defender.slots.Length; bi++)
                {
                    var bs = defender.slots[bi];
                    if (bs != null && bs.IsOccupied && bs.currentMonster != null && bs.currentMonster.IsAlive && !bs.currentMonster.IsStealthed)
                        blindCands.Add(bi);
                }
                if (blindCands.Count > 0)
                    targetSlotIdx = blindCands[UnityEngine.Random.Range(0, blindCands.Count)];
            }

            // Taunt Interception: if opposing lane isn't a Taunt unit and defender has Taunt elsewhere, redirect to nearest Taunt (unless disabled by Covenant!)
            bool hiveBypassTaunt = V2CardMechanicsEngine.HasBoard4PlusIgnoreTaunt(attacker);
            int tauntIdx = (V2CardMechanicsEngine.IsEnemyTauntEvasionDisabled(attacker) || hiveBypassTaunt) ? -1 : V2CardMechanicsEngine.FindBestTauntSlot(defender, slotIdx);
            var laneDefSlot = slotIdx < defender.slots.Length ? defender.slots[slotIdx] : null;
            bool laneHasTaunt = laneDefSlot != null && laneDefSlot.IsOccupied && V2CardMechanicsEngine.IsMonsterTaunt(laneDefSlot.currentMonster);
            if (!laneHasTaunt && tauntIdx >= 0)
            {
                targetSlotIdx = tauntIdx;
            }

            var resolvedDefSlot = (targetSlotIdx >= 0 && targetSlotIdx < defender.slots.Length) ? defender.slots[targetSlotIdx] : null;
            var oppM = (resolvedDefSlot != null && resolvedDefSlot.IsOccupied && resolvedDefSlot.currentMonster != null && resolvedDefSlot.currentMonster.IsAlive)
                ? resolvedDefSlot.currentMonster : null;
            if (hiveBypassTaunt && oppM != null && (oppM.IsBarrier || V2CardMechanicsEngine.IsMonsterTaunt(oppM)))
                oppM = null;
            isDirectToLeader = (oppM == null);

            if (isDirectToLeader && V2CardMechanicsEngine.IsFaceAttackBanned(attacker))
                return false;

            atkPower = ComputeAttackPower(slotIdx, attackerMonster, oppM, activeEnv, defender, attacker);
            return atkPower > 0;
        }

        public bool HasAnyLegalAttacker(PlayerState attacker, PlayerState defender, EnvironmentCardData activeEnv)
        {
            if (attacker == null || attacker.slots == null) return false;
            if (V2CardMechanicsEngine.IsNormalAttackBanned(attacker)) return false;

            for (int i = 0; i < attacker.slots.Length; i++)
            {
                if (ResolveCombatTargetForLane(i, attacker, defender, activeEnv, out _, out _, out _))
                    return true;
            }
            return false;
        }

        public void ExecuteCombatPhase(PlayerState attacker, PlayerState defender, EnvironmentCardData activeEnv)
        {
            StartCoroutine(ExecuteCombatPhaseAnimated(attacker, defender, activeEnv, null));
        }

        public IEnumerator ExecuteCombatPhaseAnimated(PlayerState attacker, PlayerState defender, EnvironmentCardData activeEnv, Action onComplete)
        {
            if (V2CardMechanicsEngine.IsNormalAttackBanned(attacker))
            {
                BattleUIManager.Instance?.LogCombatMessage($"🚫 Covenant [{attacker.activeCovenant.name}] forbids normal attacks this turn!");
                yield return new WaitForSeconds(0.15f);
                onComplete?.Invoke();
                yield break;
            }

            bool isAttackerPlayer = (attacker == GameManager.Instance.humanPlayer);
            bool singleOnly = V2CardMechanicsEngine.IsSingleAttackerTurn(attacker);
            int[] attackSlots = { 0, 1, 2, 3, 4, 5 };

            if (singleOnly)
            {
                int bestSlot = -1;
                int bestAtk = -1;
                foreach (int sIdx in attackSlots)
                {
                    if (ResolveCombatTargetForLane(sIdx, attacker, defender, activeEnv, out _, out _, out int pwr) && pwr > bestAtk)
                    {
                        bestAtk = pwr;
                        bestSlot = sIdx;
                    }
                }
                attackSlots = bestSlot >= 0 ? new[] { bestSlot } : Array.Empty<int>();
            }

            foreach (int slotIdx in attackSlots)
            {
                // Instant match termination if either commander is dead
                if (!attacker.IsAlive || !defender.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                {
                    break;
                }

                if (!ResolveCombatTargetForLane(slotIdx, attacker, defender, activeEnv, out int targetSlotIdx, out _, out int initialPower))
                    continue;

                var slot = attacker.slots[slotIdx];
                var attackerMonster = slot.currentMonster;
                int selfHpCost = V2CardMechanicsEngine.GetSelfHpOnAttack(attacker);
                if (selfHpCost > 0)
                {
                    attacker.TakeLeaderDamage(selfHpCost);
                    BattleUIManager.Instance?.LogCombatMessage($"🩸 Covenant [{attacker.activeCovenant.name}] drained -{selfHpCost} HP on attack by [{attackerMonster.data.name}]!");
                    if (!attacker.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                        break;
                }

                bool mythicDouble = attackerMonster.silencedTurns <= 0 &&
                    ((attackerMonster.fullDefDoubleAtk > 0 && attackerMonster.currentDef >= attackerMonster.baseDef) ||
                     (attackerMonster.lowHandDouble && attacker.hand != null && attacker.hand.Count <= 3));
                int strikes = (attackerMonster.doubleStrike || mythicDouble) ? 2 : 1;
                attackerMonster.doubleStrike = false;
                attackerMonster.canAttack = false;
                attackerMonster.attackedThisTurn = true;

                for (int st = 0; st < strikes; st++)
                {
                    if (!attacker.IsAlive || !defender.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                    {
                        break;
                    }
                    if (!attackerMonster.IsAlive) break;

                    // Bleed triggers on attack (fixed 5 dmg, attacking monsters only, no Commander splash)
                    if (attackerMonster.bleedDmg > 0 && !attackerMonster.IsBarrier &&
                        !V2CardMechanicsEngine.IsUnitImmuneToPoisonBleed(attacker, attackerMonster))
                    {
                        attackerMonster.TakeDamage(5);
                        V2CardMechanicsEngine.OnEnemyTookPoisonOrBleedDamage(attacker);
                        V2CardMechanicsEngine.OnEnemyDotTickCovenantHooks(attacker, attackerMonster, 5);
                        if (!attackerMonster.IsAlive)
                        {
                            HandleMonsterDeath(attacker, defender, slotIdx, attackerMonster, null);
                            break;
                        }
                    }

                    // V2.6 Multi-Target Combat Strikes: Total Sweep (all board + commander), All-Attack (all board), Dual Assault (lane + commander)
                    bool banFace = V2CardMechanicsEngine.IsFaceAttackBanned(attacker);
                    var attackerSlotView = BattleUIManager.Instance != null ? BattleUIManager.Instance.GetSlotView(slotIdx, isAttackerPlayer) : null;
                    var defenderLeaderTransform = BattleUIManager.Instance != null ? BattleUIManager.Instance.GetLeaderTransform(!isAttackerPlayer) : null;

                    if (attackerMonster.IsAllBoardAndCommander || attackerMonster.IsAllAttack)
                    {
                        int sweepAtk = ComputeAttackPower(slotIdx, attackerMonster, null, activeEnv, defender, attacker);
                        if (sweepAtk <= 0) continue;
                        var enemyTargets = GetAliveSlots(defender);
                        bool hitFaceAfter = attackerMonster.IsAllBoardAndCommander || enemyTargets.Count == 0;

                        // Compute visual lunge target: center of enemy frontline (or enemy commander if board empty)
                        Vector3 sweepTargetPos = defenderLeaderTransform != null ? defenderLeaderTransform.position : Vector3.zero;
                        if (enemyTargets.Count > 0 && BattleUIManager.Instance != null)
                        {
                            Vector3 sumPos = Vector3.zero;
                            int validViews = 0;
                            foreach (var es in enemyTargets)
                            {
                                var v = BattleUIManager.Instance.GetSlotView(es.slotIndex, !isAttackerPlayer);
                                if (v != null)
                                {
                                    sumPos += v.transform.position;
                                    validViews++;
                                }
                            }
                            if (validViews > 0) sweepTargetPos = sumPos / validViews;
                        }

                        System.Action executeSweepImpact = () =>
                        {
                            if (enemyTargets.Count > 0)
                            {
                                foreach (var es in enemyTargets)
                                {
                                    if (!attacker.IsAlive || !defender.IsAlive || !attackerMonster.IsAlive) break;
                                    if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive) continue;
                                    var esView = BattleUIManager.Instance != null ? BattleUIManager.Instance.GetSlotView(es.slotIndex, !isAttackerPlayer) : null;
                                    int targetAtk = ComputeAttackPower(slotIdx, attackerMonster, es.currentMonster, activeEnv, defender, attacker);
                                    ApplyDamageImpact(attacker, attackerMonster, targetAtk, slotIdx, defender, es.slotIndex, es, esView, defenderLeaderTransform, false);
                                }
                            }
                            if (hitFaceAfter && !banFace && attacker.IsAlive && defender.IsAlive && attackerMonster.IsAlive)
                            {
                                ApplyDamageImpact(attacker, attackerMonster, sweepAtk, slotIdx, defender, slotIdx, null, null, defenderLeaderTransform, true);
                            }
                        };

                        if (attackerSlotView != null)
                        {
                            attackerSlotView.SetStandbyPaused(true);
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardAttack(sweepAtk);
                            yield return BattleAnimations.AnimateCardAttack(attackerSlotView.transform, sweepTargetPos, executeSweepImpact);
                            attackerSlotView.SetStandbyPaused(false);
                        }
                        else
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardAttack(sweepAtk);
                            executeSweepImpact();
                        }
                    }
                    else
                    {
                        // Re-resolve target per strike in case first strike cleared a blocker/Taunt
                        PlayerState strikeDefOwner = defender;
                        bool strikeDefIsPlayer = !isAttackerPlayer;
                        int strikeTargetIdx = slotIdx;
                        BoardSlot defenderSlot = null;
                        MonsterInstance oppM = null;
                        bool isDirectToLeader = false;

                        if (attackerMonster.blindTurns > 0)
                        {
                            // Law #33 (Chaotic Blind): may hit ANY random enemy monster, other allied monster, enemy Commander, or own Commander!
                            var blindPool = new List<(int kind, int idx)>();
                            if (defender != null && defender.slots != null)
                                for (int bi = 0; bi < defender.slots.Length; bi++)
                                    if (defender.slots[bi] != null && defender.slots[bi].IsOccupied && defender.slots[bi].currentMonster != null &&
                                        defender.slots[bi].currentMonster.IsAlive && !defender.slots[bi].currentMonster.IsStealthed)
                                        blindPool.Add((0, bi));
                            if (attacker != null && attacker.slots != null)
                                for (int bi = 0; bi < attacker.slots.Length; bi++)
                                    if (bi != slotIdx && attacker.slots[bi] != null && attacker.slots[bi].IsOccupied &&
                                        attacker.slots[bi].currentMonster != null && attacker.slots[bi].currentMonster.IsAlive)
                                        blindPool.Add((1, bi));
                            if (!banFace) blindPool.Add((2, -1));
                            blindPool.Add((3, -1));
                            var pickB = blindPool[UnityEngine.Random.Range(0, blindPool.Count)];
                            if (pickB.kind == 0)
                            {
                                strikeTargetIdx = pickB.idx;
                                defenderSlot = defender.slots[strikeTargetIdx];
                                oppM = defenderSlot.currentMonster;
                            }
                            else if (pickB.kind == 1)
                            {
                                strikeDefOwner = attacker;
                                strikeDefIsPlayer = isAttackerPlayer;
                                strikeTargetIdx = pickB.idx;
                                defenderSlot = attacker.slots[strikeTargetIdx];
                                oppM = defenderSlot.currentMonster;
                            }
                            else if (pickB.kind == 2)
                            {
                                isDirectToLeader = true;
                            }
                            else
                            {
                                strikeDefOwner = attacker;
                                strikeDefIsPlayer = isAttackerPlayer;
                                isDirectToLeader = true;
                            }
                        }
                        else
                        {
                            bool hiveBypassTaunt = V2CardMechanicsEngine.HasBoard4PlusIgnoreTaunt(attacker);
                            int tauntIdx = (V2CardMechanicsEngine.IsEnemyTauntEvasionDisabled(attacker) || hiveBypassTaunt) ? -1 : V2CardMechanicsEngine.FindBestTauntSlot(defender, slotIdx);
                            var laneDefSlot = defender.slots[slotIdx];
                            bool laneHasTaunt = laneDefSlot != null && laneDefSlot.IsOccupied && V2CardMechanicsEngine.IsMonsterTaunt(laneDefSlot.currentMonster);
                            if (!laneHasTaunt && tauntIdx >= 0) strikeTargetIdx = tauntIdx;

                            defenderSlot = defender.slots[strikeTargetIdx];
                            oppM = (defenderSlot != null && defenderSlot.IsOccupied && defenderSlot.currentMonster.IsAlive && !defenderSlot.currentMonster.IsStealthed) ? defenderSlot.currentMonster : null;
                            if (hiveBypassTaunt && oppM != null && (oppM.IsBarrier || V2CardMechanicsEngine.IsMonsterTaunt(oppM)))
                                oppM = null;
                            isDirectToLeader = (oppM == null);
                            if (isDirectToLeader && banFace) break;
                        }

                        int atkPower = ComputeAttackPower(slotIdx, attackerMonster, oppM, activeEnv, strikeDefOwner, attacker);
                        if (atkPower <= 0) continue;

                        var defenderSlotView = BattleUIManager.Instance != null ? BattleUIManager.Instance.GetSlotView(strikeTargetIdx, strikeDefIsPlayer) : null;
                        Transform strikeLeaderT = (strikeDefOwner == attacker && BattleUIManager.Instance != null)
                            ? BattleUIManager.Instance.GetLeaderTransform(isAttackerPlayer)
                            : defenderLeaderTransform;
                        Vector3 targetPos = (!isDirectToLeader && defenderSlotView != null)
                            ? defenderSlotView.transform.position
                            : (strikeLeaderT != null ? strikeLeaderT.position : Vector3.zero);

                        System.Action executeStrikeImpact = () =>
                        {
                            ApplyDamageImpact(attacker, attackerMonster, atkPower, slotIdx, strikeDefOwner, strikeTargetIdx, defenderSlot, defenderSlotView, strikeLeaderT, isDirectToLeader);

                            // V2.6 Dual Assault (strike_lane_and_commander): deal opposing monster + Enemy Commander damage simultaneously in ONE single strike!
                            if (!isDirectToLeader && attackerMonster.IsStrikeLaneAndCommander && !banFace &&
                                attacker.IsAlive && defender.IsAlive && attackerMonster.IsAlive)
                            {
                                int facePower = ComputeAttackPower(slotIdx, attackerMonster, null, activeEnv, defender, attacker);
                                if (facePower > 0)
                                {
                                    ApplyDamageImpact(attacker, attackerMonster, facePower, slotIdx, defender, slotIdx, null, null, defenderLeaderTransform, true);
                                }
                            }
                        };

                        if (attackerSlotView != null)
                        {
                            attackerSlotView.SetStandbyPaused(true);
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardAttack(atkPower);
                            yield return BattleAnimations.AnimateCardAttack(attackerSlotView.transform, targetPos, executeStrikeImpact);
                            attackerSlotView.SetStandbyPaused(false);
                        }
                        else
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardAttack(atkPower);
                            executeStrikeImpact();
                        }
                    }

                    // Check instantly if the blow killed the leader
                    if (!attacker.IsAlive || !defender.IsAlive)
                    {
                        GameManager.Instance?.CheckGameOver();
                        break;
                    }

                    yield return new WaitForSeconds(0.28f);
                }

                // V2.8 Evolving: survived combat attack (#1472 self_attacks_survive)
                if (attacker.IsAlive && defender.IsAlive && attackerMonster.IsAlive && attackerMonster.isEvolving)
                {
                    V2CardMechanicsEngine.AdvanceEvolution(attacker, defender, attackerMonster, "self_attacks_survive", 1);
                }

                if (!attacker.IsAlive || !defender.IsAlive || (GameManager.Instance != null && GameManager.Instance.currentPhase == GamePhase.GameOver))
                {
                    break;
                }
            }

            yield return new WaitForSeconds(0.20f);
            onComplete?.Invoke();
        }

        private void ApplyDamageImpact(PlayerState attacker, MonsterInstance attackerMonster, int atkPower, int slotIdx, PlayerState defender, int defSlotIdx, BoardSlot defenderSlot, SlotView defenderSlotView, Transform defenderLeaderTransform, bool isDirectToLeader)
        {
            if (defender.teamImmuneTurns > 0) return;

            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
            int lvlIdx = activeEnv != null ? Mathf.Clamp(activeEnv.level - 1, 0, 2) : 0;

            MonsterInstance defenderTargetM = (!isDirectToLeader && defenderSlot != null && defenderSlot.IsOccupied) ? defenderSlot.currentMonster : null;
            atkPower = CommanderSpiritEffects.ModifyOutgoingCombatAttack(attacker, attackerMonster, defenderTargetM, atkPower);

            bool cyclonePierce = false;
            if (attackerMonster.HasPassiveSubstr("Cyclone Dive") != null && !attackerMonster.cycloneDiveUsed)
            {
                attackerMonster.cycloneDiveUsed = true;
                cyclonePierce = true;
                atkPower += 6;
            }

            if (!isDirectToLeader && defenderSlot != null && defenderSlot.IsOccupied && defenderSlot.currentMonster.IsAlive)
            {
                var enemyMonster = defenderSlot.currentMonster;
                // V4.2 Hidden Stance Interception on Combat Unit Attack (smart Spy guard: 1-ATK undercover spy never wastes planter's Hidden Stance!)
                if (!attackerMonster.IsSpy && V2CardMechanicsEngine.TryTriggerHiddenStances(defender, attacker, "attack_unit", attackerUnit: attackerMonster, defenderUnit: enemyMonster, amount: atkPower))
                {
                    BattleUIManager.Instance?.UpdateUI();
                    return;
                }
                if (!attackerMonster.IsAlive || !enemyMonster.IsAlive)
                {
                    BattleUIManager.Instance?.UpdateUI();
                    return;
                }
                if (enemyMonster.vulnerableTurns > 0 && atkPower > 0)
                {
                    atkPower += Mathf.Max(1, atkPower / 2);
                }
                bool defIsHuman = GameManager.Instance != null && defender == GameManager.Instance.humanPlayer;

                if (enemyMonster.bubbleShield && !cyclonePierce)
                {
                    enemyMonster.bubbleShield = false;
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardImmune();
                    SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "🫧 BLOCKED!", new Color(0.45f, 0.90f, 1f));
                    return;
                }

                // Check Evasion & Air Env Evasion & Ethereal Body (NEVER allowed on Barriers, or if Covenant disables enemy Taunt & Evasion!)
                if (!enemyMonster.IsBarrier && attackerMonster.HasPassiveSubstr("Targeting System") == null && !cyclonePierce && !V2CardMechanicsEngine.IsEnemyTauntEvasionDisabled(attacker))
                {
                    if (enemyMonster.HasPassiveSubstr("Mist Veil") != null && UnityEngine.Random.value < 0.15f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Nimble Agility") != null && UnityEngine.Random.value < 0.15f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Light Evasion") != null && UnityEngine.Random.value < 0.20f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Skyborne Agility") != null &&
                        (defSlotIdx == 0 || defSlotIdx == 1 || defSlotIdx == 4 || defSlotIdx == 5) && UnityEngine.Random.value < 0.25f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Mystic Intuition") != null && UnityEngine.Random.value < 0.25f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Mystic Reflex") != null && UnityEngine.Random.value < 0.25f)
                    {
                        enemyMonster.bonusAtk += 2;
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 REFLEX +2 ATK!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Phase Shift") != null && UnityEngine.Random.value < 0.30f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 PHASED!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    if (enemyMonster.HasPassiveSubstr("Ethereal Body") != null &&
                        attackerMonster.data.element != "Light" && attackerMonster.data.element != "Arcane" &&
                        attackerMonster.data.tribe != "Undead" && attackerMonster.HasPassiveSubstr("Phase Shift") == null &&
                        UnityEngine.Random.value < 0.35f)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "👻 ETHEREAL!", new Color(0.80f, 0.70f, 1f));
                        return;
                    }
                    if (IsEnvElement(activeEnv, "Air") && enemyMonster.data != null && EnvironmentCardData.AreSameElement(enemyMonster.data.element, "Air"))
                    {
                        float airEv = new[] { 0.06f, 0.12f, 0.18f }[lvlIdx];
                        if (UnityEngine.Random.value < airEv)
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                            SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "🌪️ WIND EVADE!", new Color(0.65f, 1f, 0.85f));
                            return;
                        }
                    }
                    else if (IsEnvElement(activeEnv, "Sand") && enemyMonster.data != null && EnvironmentCardData.AreSameElement(enemyMonster.data.element, "Sand"))
                    {
                        float desertEv = new[] { 0.05f, 0.10f, 0.15f }[lvlIdx];
                        if (UnityEngine.Random.value < desertEv)
                        {
                            MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                            SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "🏜️ MIRAGE EVADE!", new Color(0.95f, 0.82f, 0.45f));
                            return;
                        }
                    }
                    float spiritEvade = CommanderSpiritEffects.GetCombatEvasionChance(defender, defSlotIdx, enemyMonster);
                    if (spiritEvade > 0f && UnityEngine.Random.value < spiritEvade)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 DODGE", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    float covEvade = V2CardMechanicsEngine.GetCovenantEvasionChance(defender);
                    if (covEvade > 0f && UnityEngine.Random.value < covEvade)
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 COVENANT EVADE!", new Color(0.75f, 0.92f, 1f));
                        return;
                    }
                    int effBonusEv = Mathf.Min(65, Mathf.Max(enemyMonster.bonusEvasionPct, enemyMonster.evasionTurns > 0 ? 50 : 0) + EvoMechanicsEngine.GetExtraEvasion(defender, enemyMonster) + BarrierMechanicsEngine.GetEvasionBonus(defender, enemyMonster) + MonsterMechanicsEngine.GetEvasionBonus(defender, enemyMonster));
                    if (effBonusEv > 0 && UnityEngine.Random.value < Mathf.Clamp01(effBonusEv / 100f))
                    {
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayCardEvade();
                        SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "💨 EVADE!", new Color(0.75f, 0.92f, 1f));
                        EvoMechanicsEngine.OnEvade(defender, attacker, enemyMonster, attackerMonster);
                        BarrierMechanicsEngine.OnEvade(defender, attacker, enemyMonster, attackerMonster);
                        MonsterMechanicsEngine.OnEvade(defender, attacker, enemyMonster, attackerMonster);
                        return;
                    }
                }

                // Immunity / Resistance / Water Env Reduction / Flat Reductions
                int worldCbRed = V2CardMechanicsEngine.GetWorldCombatDmgReduce();
                if (worldCbRed > 0 && atkPower > 0) atkPower = Mathf.Max(1, atkPower - worldCbRed);
                atkPower = ApplyIncomingDefenseMods(enemyMonster, defender, attackerMonster, atkPower,
                    isCombat: true, isSpell: false, isSingleSpell: false, ignoreImmunity: cyclonePierce);
                if (atkPower <= 0)
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayCardImmune();
                    SpawnSlotStatusVfx(defIsHuman, defSlotIdx, "🛡️ IMMUNE!", new Color(0.75f, 0.85f, 1f));
                    return;
                }

                // Stone Roots flank bodyguard
                if ((defSlotIdx == 0 || defSlotIdx == 1 || defSlotIdx == 4 || defSlotIdx == 5) && atkPower > 0)
                {
                    foreach (int adj in new[] { defSlotIdx - 1, defSlotIdx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && defender.slots[adj] != null && defender.slots[adj].IsOccupied && defender.slots[adj].currentMonster.IsAlive)
                        {
                            var bg = defender.slots[adj].currentMonster;
                            if (bg.HasPassiveSubstr("Stone Roots") != null && bg.currentDef > 8)
                            {
                                int absorbed = Mathf.Min(6, atkPower);
                                bg.TakeDamage(absorbed);
                                atkPower -= absorbed;
                                if (!bg.IsAlive)
                                    HandleMonsterDeath(defender, attacker, adj, bg, attackerMonster);
                                break;
                            }
                        }
                    }
                }

                int preDef = enemyMonster.currentDef;
                bool enemyWasWounded = enemyMonster.currentDef < enemyMonster.baseDef;
                bool hadBubbleBeforeTake = enemyMonster.bubbleShield;
                if (cyclonePierce && hadBubbleBeforeTake)
                {
                    enemyMonster.bubbleShield = false;
                }
                int dealtM = (hadBubbleBeforeTake && !cyclonePierce) ? 0 : atkPower;
                if (hadBubbleBeforeTake && !cyclonePierce)
                {
                    enemyMonster.TakeDamage(atkPower);
                    return;
                }
                int defPreDefM = enemyMonster.currentDef;
                bool defWasBurningM = enemyMonster.burnTurns > 0;
                bool defWasPoisonedM = enemyMonster.poisonDmg > 0;
                bool defWasRootedM = enemyMonster.rootedTurns > 0;
                bool defWasImpairedM = enemyMonster.frozenTurns > 0 || enemyMonster.disarmTurns > 0 || enemyMonster.sleepTurns > 0 || enemyMonster.skillLockedTurns > 0;
                bool defWasWeakenedM = enemyMonster.weakenedTurns > 0 || enemyMonster.GetEffectiveAtk(null) < enemyMonster.baseAtk;
                if (defWasImpairedM) enemyMonster.monWasImpairedDeath = true;
                int evoAtkBonus = EvoMechanicsEngine.GetAttackBonusDamage(attacker, defender, attackerMonster, enemyMonster) + BarrierMechanicsEngine.GetAtkMod(attacker, defender, attackerMonster) + MonsterMechanicsEngine.GetAttackBonusDamage(attacker, defender, attackerMonster, enemyMonster);
                if (evoAtkBonus != 0) atkPower = Mathf.Max(0, atkPower + evoAtkBonus);
                int monCondDr = MonsterMechanicsEngine.GetCombatDmgReduce(defender, enemyMonster, attackerMonster);
                if (monCondDr > 0 && atkPower > 0) atkPower = Mathf.Max(1, atkPower - monCondDr);
                int barBp = BarrierMechanicsEngine.GetBypassPct(attacker, attackerMonster);
                if (barBp > 0 && enemyMonster.IsBarrier && atkPower > 0)
                    defender?.TakeLeaderDamage(Mathf.Max(1, Mathf.RoundToInt(atkPower * barBp / 100f)));
                int preTakeDef = enemyMonster.currentDef;
                enemyMonster.TakeDamage(atkPower);
                int actualDealtM = Mathf.Max(0, preTakeDef - enemyMonster.currentDef);
                EvoMechanicsEngine.OnAttackAfter(attacker, defender, attackerMonster, enemyMonster, enemyWasWounded);
                MonsterMechanicsEngine.OnAttackAfter(attacker, defender, attackerMonster, enemyMonster, atkPower, actualDealtM, defPreDefM, defWasBurningM, defWasPoisonedM, defWasRootedM, defWasImpairedM, defWasWeakenedM);
                if (enemyMonster.IsAlive) enemyMonster.monWasImpairedDeath = false;
                if (enemyMonster.IsAlive && dealtM > 0)
                    EvoMechanicsEngine.OnDamageTaken(defender, attacker, enemyMonster, attackerMonster, dealtM, 0, isCombat: true);
                BarrierMechanicsEngine.OnCombatRetaliate(defender, enemyMonster, attacker, attackerMonster);
                BarrierMechanicsEngine.OnSurviveHit(defender, attacker, enemyMonster, attackerMonster, dealtM, isCombat: true);
                MonsterMechanicsEngine.OnCombatDefended(defender, enemyMonster, attacker, attackerMonster, actualDealtM);
                bool combatIsSingleTarget = !attackerMonster.IsAllAttack && !attackerMonster.IsAllBoardAndCommander;
                if (combatIsSingleTarget && dealtM > 0 && enemyMonster.IsAlive)
                    TriggerSharedPainSingleTarget(defender, attacker, enemyMonster, dealtM, attackerMonster);
                // V4.2 Mythic Evolution Passive: corrode_max_def permanently reduces target max DEF & applies DoT!
                if (dealtM > 0 && attackerMonster.silencedTurns <= 0 && attackerMonster.corrodeMaxDef > 0 && enemyMonster.IsAlive)
                {
                    enemyMonster.baseDef = Mathf.Max(1, enemyMonster.baseDef - attackerMonster.corrodeMaxDef);
                    enemyMonster.currentDef = Mathf.Min(enemyMonster.currentDef, enemyMonster.baseDef);
                    if (!enemyMonster.statusImmune && !V2CardMechanicsEngine.IsSelfDotsBanned(attacker))
                    {
                        var aMopsC = V2CardMechanicsEngine.GetMonsterOps(attackerMonster);
                        if (aMopsC != null && aMopsC.passives != null)
                        {
                            foreach (var cp in aMopsC.passives)
                            {
                                if (cp != null && cp.kind == "corrode_max_def" && cp.dot_v > 0)
                                {
                                    if (cp.dot_k == "poison" && enemyMonster.HasPassiveSubstr("Immunity to Poison") == null) enemyMonster.poisonDmg = 3;
                                    else if (cp.dot_k == "burn") { enemyMonster.burnDmg = 6; enemyMonster.burnTurns = Mathf.Max(enemyMonster.burnTurns, 2); }
                                    else if (cp.dot_k == "bleed" && !enemyMonster.IsBarrier) { enemyMonster.bleedDmg = 5; enemyMonster.bleedTurns = Mathf.Max(enemyMonster.bleedTurns, 3); }
                                }
                            }
                        }
                    }
                }
                if (dealtM > 0 && enemyWasWounded && attackerMonster.IsAlive && attackerMonster.isEvolving)
                {
                    V2CardMechanicsEngine.AdvanceEvolution(attacker, defender, attackerMonster, "attack_wounded_enemy", 1);
                }
                if (MonsterCardGame.Audio.SoundManager.Instance != null)
                    MonsterCardGame.Audio.SoundManager.Instance.PlayCardHit();

                // On-Hit Attacker Passives (100% Life Leech + Fixed Burn 6 / Poison 3 / Bleed 5 / Contagion 2)
                if (attackerMonster.HasPassiveSubstr("Ember Fangs") != null || attackerMonster.HasPassiveSubstr("Eternal Flame") != null)
                    attackerMonster.bonusAtk += 2;
                int siphonPct = attackerMonster.GetTotalBloodSiphonPct();
                if (siphonPct > 0 && dealtM > 0 && attackerMonster.currentDef > 0)
                {
                    int siphonHeal = Mathf.Max(1, Mathf.RoundToInt(dealtM * siphonPct / 100f));
                    attackerMonster.ApplyBloodSiphonDef(siphonHeal);
                }
                else if (attackerMonster.HasActiveLeech() && dealtM > 0)
                {
                    int leechHeal = Mathf.Max(1, Mathf.RoundToInt(dealtM * MonsterInstance.FixedLeechPct / 100f));
                    attacker.HealLeader(leechHeal, defender);
                }
                if (attackerMonster.HasPassiveSubstr("Bloodscratch") != null && dealtM > 0)
                    attacker.HealLeader(dealtM, defender);
                bool attackerDotsBanned = V2CardMechanicsEngine.IsSelfDotsBanned(attacker);
                if (!attackerDotsBanned && !enemyMonster.statusImmune)
                {
                    if (attackerMonster.HasPassiveSubstr("Briar Dart") != null || attackerMonster.HasPassiveSubstr("Slow Poison") != null || attackerMonster.HasPassiveSubstr("Venomous Fang") != null)
                        if (enemyMonster.HasPassiveSubstr("Immunity to Poison") == null) enemyMonster.poisonDmg = 3;
                    if (attackerMonster.silencedTurns <= 0)
                    {
                        var aOps = V2CardMechanicsEngine.GetMonsterOps(attackerMonster);
                        if (aOps != null && aOps.passives != null)
                        {
                            foreach (var pa in aOps.passives)
                            {
                                if (pa == null) continue;
                                if (pa.kind == "on_hit_burn") { enemyMonster.burnDmg = 6; enemyMonster.burnTurns = Mathf.Max(enemyMonster.burnTurns, 2); }
                                else if (pa.kind == "on_hit_poison" && enemyMonster.HasPassiveSubstr("Immunity to Poison") == null) enemyMonster.poisonDmg = 3;
                                else if (pa.kind == "on_hit_bleed" && !enemyMonster.IsBarrier) { enemyMonster.bleedDmg = 5; enemyMonster.bleedTurns = Mathf.Max(enemyMonster.bleedTurns, 3); }
                                else if (pa.kind == "on_hit_contagion" && !enemyMonster.IsBarrier && enemyMonster.contagionTurns <= 0) enemyMonster.contagionTurns = 4;
                            }
                        }
                    }
                }
                // Pure-Positive Environment Combat Hooks:
                // 1. Dark Arena: Dark non-Barrier attackers restore +3/+6/+10 fixed DEF to themselves on attack (NO Commander heal, NO shields!)
                if (IsEnvElement(activeEnv, "Dark") && dealtM > 0 && attackerMonster.IsAlive && !attackerMonster.IsBarrier &&
                    attackerMonster.data != null && EnvironmentCardData.AreSameElement(attackerMonster.data.element, "Dark"))
                {
                    int darkHeal = new[] { 5, 10, 15 }[lvlIdx];
                    int maxDefCap = attackerMonster.baseDef;
                    int covCap = V2CardMechanicsEngine.GetUnitCovenantDefCap(attackerMonster);
                    if (covCap > 0) maxDefCap = Mathf.Min(maxDefCap, covCap);
                    if (attackerMonster.currentDef < maxDefCap)
                    {
                        attackerMonster.currentDef = Mathf.Min(maxDefCap, attackerMonster.currentDef + darkHeal);
                    }
                }
                int attackerPreReflectDef = attackerMonster.currentDef;
                int combinedReflectDmg = 0;
                bool worldNoReflect = V2CardMechanicsEngine.HasWorldCovenantFlag(c => c.both_no_reflect);
                // 2. Earth Arena (+6/+12/+18) & Ice Arena (+4/+8/+12): Flat combat Reflect for matching-element defenders ONLY (skipped under both_no_reflect!)
                if (!worldNoReflect && !attackerMonster.IsSpy)
                {
                    if (IsEnvElement(activeEnv, "Earth") && enemyMonster.data != null &&
                        EnvironmentCardData.AreSameElement(enemyMonster.data.element, "Earth") && attackerMonster.IsAlive)
                    {
                        combinedReflectDmg += new[] { 6, 12, 18 }[lvlIdx];
                    }
                    else if (IsEnvElement(activeEnv, "Ice") && enemyMonster.data != null &&
                        EnvironmentCardData.AreSameElement(enemyMonster.data.element, "Ice") && attackerMonster.IsAlive)
                    {
                        combinedReflectDmg += new[] { 4, 8, 12 }[lvlIdx];
                    }
                    if (dealtM > 0)
                        combinedReflectDmg += V2CardMechanicsEngine.GetDefenderLeaderAndCovenantReflect(defender, enemyMonster, atkPower);
                }
                if (attackerMonster.HasPassiveSubstr("Psychic Drain") != null)
                {
                    int dealtPd = GetLeaderDmgDealt(defender, 4);
                    if (dealtPd > 0) attacker.HealLeader(dealtPd, defender);
                }

                CommanderSpiritEffects.OnCombatHitDealt(attacker, attackerMonster, defender, enemyMonster, atkPower);
                V2CardMechanicsEngine.OnCovenantCombatHitDealt(attacker, attackerMonster, defender, enemyMonster, dealtM);

                // Chain Lightning & Riptide Surge
                if (attackerMonster.HasPassiveSubstr("Chain Lightning") != null)
                {
                    int splash = Mathf.Max(3, Mathf.RoundToInt(atkPower * 0.30f));
                    foreach (int adj in new[] { defSlotIdx - 1, defSlotIdx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && defender.slots[adj] != null && defender.slots[adj].IsOccupied && defender.slots[adj].currentMonster.IsAlive)
                        {
                            defender.slots[adj].currentMonster.TakeDamage(splash);
                            if (!defender.slots[adj].currentMonster.IsAlive)
                                HandleMonsterDeath(defender, attacker, adj, defender.slots[adj].currentMonster, attackerMonster);
                            break;
                        }
                    }
                }
                if (attackerMonster.HasPassiveSubstr("Riptide Surge") != null)
                {
                    foreach (int adj in new[] { defSlotIdx - 1, defSlotIdx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && defender.slots[adj] != null && defender.slots[adj].IsOccupied && defender.slots[adj].currentMonster.IsAlive)
                        {
                            var adjM = defender.slots[adj].currentMonster;
                            if (adjM.HasPassiveSubstr("Immunity to Water") == null)
                            {
                                adjM.TakeDamage(4);
                                if (!adjM.IsAlive)
                                    HandleMonsterDeath(defender, attacker, adj, adjM, attackerMonster);
                            }
                        }
                    }
                }

                // Defensive Counter-Passives & Spell Reflect Buffs (skipped under both_no_reflect / both_no_counter!)
                if (!attackerMonster.IsSpy && !worldNoReflect && !V2CardMechanicsEngine.HasWorldCovenantFlag(c => c.both_no_counter))
                {
                // V2 Monster Intrinsic Reflect Passives ("reflect" & "taunt_reflect_pct") — works even while Frozen, suppressed only by Silence!
                if (enemyMonster.silencedTurns <= 0)
                {
                    var dOps = V2CardMechanicsEngine.GetMonsterOps(enemyMonster);
                    if (dOps != null && dOps.passives != null)
                    {
                        foreach (var pa in dOps.passives)
                        {
                            if (pa == null) continue;
                            if (pa.kind == "reflect" && pa.v1 > 0)
                            {
                                combinedReflectDmg += pa.v1;
                                if (attackerMonster.IsAlive && !attackerMonster.statusImmune && !string.IsNullOrEmpty(pa.dot_k))
                                {
                                    if (pa.dot_k == "burn") { attackerMonster.burnDmg = 6; attackerMonster.burnTurns = Mathf.Max(attackerMonster.burnTurns, 2); }
                                    else if (pa.dot_k == "poison" && attackerMonster.HasPassiveSubstr("Immunity to Poison") == null) attackerMonster.poisonDmg = 3;
                                    else if (pa.dot_k == "bleed" && !attackerMonster.IsBarrier) { attackerMonster.bleedDmg = 5; attackerMonster.bleedTurns = Mathf.Max(attackerMonster.bleedTurns, 3); }
                                }
                            }
                            else if (pa.kind == "taunt_reflect_pct" && atkPower > 0)
                            {
                                // Handled once below via unified fixed 50% percentage Reflect rule
                            }
                        }
                    }
                }
                if (enemyMonster.bonusReflectFlat > 0)
                    combinedReflectDmg += enemyMonster.bonusReflectFlat;
                if (enemyMonster.HasActiveReflectPct() && atkPower > 0)
                    combinedReflectDmg += Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(atkPower, MonsterInstance.FixedReflectPct));
                if (enemyMonster.HasPassiveSubstr("Static Discharge") != null && attackerMonster.IsAlive && !attackerMonster.statusImmune && attackerMonster.HasPassiveSubstr("Immunity to Electric") == null)
                    attackerMonster.silencedTurns = Mathf.Max(attackerMonster.silencedTurns, 1);
                if (enemyMonster.HasPassiveSubstr("Static Stinger") != null)
                    combinedReflectDmg += 2;
                if (enemyMonster.HasPassiveSubstr("Poison Thorns") != null)
                {
                    combinedReflectDmg += 3;
                    if (attackerMonster.IsAlive && !attackerMonster.statusImmune && attackerMonster.HasPassiveSubstr("Immunity to Poison") == null)
                        attackerMonster.poisonDmg = 3;
                }
                // V2 Cleave Passive (50% of main damage to left/right neighbors)
                if (dealtM > 0 && attackerMonster.silencedTurns <= 0 &&
                    (V2CardMechanicsEngine.UnitHasPassiveKind(attackerMonster, "cleave") || attackerMonster.HasPassiveSubstr("Cleave") != null) &&
                    defender != null && defender.slots != null)
                {
                    int clvDmg = Mathf.Max(1, dealtM / 2);
                    foreach (int adj in new[] { defSlotIdx - 1, defSlotIdx + 1 })
                    {
                        if (adj >= 0 && adj < 6 && defender.slots[adj] != null && defender.slots[adj].IsOccupied && defender.slots[adj].currentMonster.IsAlive)
                        {
                            var adjM = defender.slots[adj].currentMonster;
                            adjM.TakeDamage(clvDmg);
                            if (!adjM.IsAlive) HandleMonsterDeath(defender, attacker, adj, adjM, attackerMonster);
                        }
                    }
                }
                if (enemyMonster.HasPassiveSubstr("Backlash Spark") != null)
                {
                    combinedReflectDmg += 3;
                    if (enemyMonster.IsAlive) enemyMonster.bonusAtk += 1;
                }
                if (enemyMonster.HasPassiveSubstr("Flint Skin") != null)
                    combinedReflectDmg += 5;
                if (enemyMonster.HasPassiveSubstr("Permafrost Spike") != null)
                {
                    combinedReflectDmg += 4;
                    if (attackerMonster.IsAlive && !attackerMonster.statusImmune && attackerMonster.HasPassiveSubstr("Immunity to Ice") == null)
                        attackerMonster.bonusAtk = Mathf.Max(-attackerMonster.baseAtk + 1, attackerMonster.bonusAtk - 2);
                }
                if (enemyMonster.HasPassiveSubstr("Magma Core") != null)
                {
                    combinedReflectDmg += 4;
                    if (enemyMonster.IsAlive) enemyMonster.AddBonusDef(2);
                }
                }
                if (!worldNoReflect)
                {
                    if (enemyMonster.HasPassiveSubstr("Protective Flame") != null)
                        combinedReflectDmg += 2;
                    if (enemyMonster.HasPassiveSubstr("Burning Embers") != null)
                        combinedReflectDmg += Mathf.Max(2, Mathf.RoundToInt(atkPower * 0.25f));
                }
                if (combinedReflectDmg > 0 && attackerMonster.IsAlive)
                    attackerMonster.TakeDamage(combinedReflectDmg);
                if (enemyMonster.HasPassiveSubstr("Auto-Freeze Attacker") != null && attackerMonster.IsAlive && !attackerMonster.statusImmune && attackerMonster.HasPassiveSubstr("Immunity to Ice") == null)
                    attackerMonster.frozenTurns = Mathf.Max(attackerMonster.frozenTurns, 1);

                if (defenderSlotView != null && BattleUIManager.Instance != null)
                {
                    BattleUIManager.Instance.TriggerHitShake(defenderSlotView.transform, Color.red);
                    BattleUIManager.Instance.SpawnDamageNumber(defenderSlotView.transform.position, atkPower, false);
                }

                int totalReflectedDmg = attackerPreReflectDef - attackerMonster.currentDef;
                if (totalReflectedDmg > 0 && BattleUIManager.Instance != null)
                {
                    bool attackerIsHuman = GameManager.Instance != null && attacker == GameManager.Instance.humanPlayer;
                    var attackerSlotView = BattleUIManager.Instance.GetSlotView(slotIdx, attackerIsHuman);
                    if (attackerSlotView != null)
                    {
                        BattleUIManager.Instance.TriggerHitShake(attackerSlotView.transform, new Color(1.0f, 0.56f, 0.16f));
                        BattleUIManager.Instance.SpawnDamageNumber(attackerSlotView.transform.position, totalReflectedDmg, false);
                    }
                    BattleUIManager.Instance.LogCombatMessage($"✴️ [{enemyMonster.DisplayName}] reflected {totalReflectedDmg} damage back to [{attackerMonster.DisplayName}]!");
                }

                if (!enemyMonster.IsAlive)
                {
                    if (attackerMonster.HasPassiveSubstr("Colossus Trample") != null && dealtM > preDef)
                    {
                        defender.TakeLeaderDamage(dealtM - preDef);
                    }
                    int covOvPct = V2CardMechanicsEngine.GetTotalOverkillPct(attacker);
                    if (covOvPct > 0 && atkPower > preDef && defender.IsAlive)
                    {
                        int ovDmg = Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(atkPower - preDef, covOvPct));
                        defender.TakeLeaderDamage(ovDmg);
                        BattleUIManager.Instance?.LogCombatMessage($"💥 Overkill Covenant carried {ovDmg} excess damage to [{defender.playerName}]!");
                    }
                    HandleMonsterDeath(defender, attacker, defSlotIdx, enemyMonster, attackerMonster);
                }
                else if (dealtM > 0)
                {
                    V2CardMechanicsEngine.TryTriggerHydraSplit(defender, attacker, enemyMonster);
                }

                if (!attackerMonster.IsAlive)
                {
                    HandleMonsterDeath(attacker, defender, slotIdx, attackerMonster, enemyMonster);
                }
            }
            else
            {
                // V4.2 Hidden Stance Interception on Direct Commander Face Attack (smart Spy guard)
                if (!attackerMonster.IsSpy && V2CardMechanicsEngine.TryTriggerHiddenStances(defender, attacker, "attack_face", attackerUnit: attackerMonster, amount: atkPower))
                {
                    BattleUIManager.Instance?.UpdateUI();
                    return;
                }
                if (!attackerMonster.IsAlive)
                {
                    BattleUIManager.Instance?.UpdateUI();
                    return;
                }
                if (attackerMonster.HasPassiveSubstr("Volt Dash") != null) atkPower += 2;
                if (attackerMonster.HasPassiveSubstr("Ember Fangs") != null || attackerMonster.HasPassiveSubstr("Eternal Flame") != null)
                    attackerMonster.bonusAtk += 2;
                int worldCbRedFace = V2CardMechanicsEngine.GetWorldCombatDmgReduce();
                if (worldCbRedFace > 0 && atkPower > 0) atkPower = Mathf.Max(1, atkPower - worldCbRedFace);

                int dealtDirect = GetLeaderDmgDealt(defender, atkPower);
                if (dealtDirect > 0)
                {
                    if (attackerMonster.IsAlive && attackerMonster.isEvolving)
                        V2CardMechanicsEngine.AdvanceEvolution(attacker, defender, attackerMonster, "self_hits_commander", 1);
                    // Dark Arena: Dark non-Barrier attackers restore +3/+6/+10 fixed DEF to themselves on direct attack too!
                    if (IsEnvElement(activeEnv, "Dark") && attackerMonster.IsAlive && !attackerMonster.IsBarrier &&
                        attackerMonster.data != null && EnvironmentCardData.AreSameElement(attackerMonster.data.element, "Dark"))
                    {
                        int darkHeal = new[] { 5, 10, 15 }[lvlIdx];
                        int maxDefCap = attackerMonster.baseDef;
                        int covCap = V2CardMechanicsEngine.GetUnitCovenantDefCap(attackerMonster);
                        if (covCap > 0) maxDefCap = Mathf.Min(maxDefCap, covCap);
                        if (attackerMonster.currentDef < maxDefCap)
                        {
                            attackerMonster.currentDef = Mathf.Min(maxDefCap, attackerMonster.currentDef + darkHeal);
                        }
                    }
                    int siphonFacePct = attackerMonster.GetTotalBloodSiphonPct();
                    if (siphonFacePct > 0 && dealtDirect > 0 && attackerMonster.currentDef > 0)
                    {
                        int siphonFaceHeal = Mathf.Max(1, Mathf.RoundToInt(dealtDirect * siphonFacePct / 100f));
                        attackerMonster.ApplyBloodSiphonDef(siphonFaceHeal);
                    }
                    else if (attackerMonster.HasActiveLeech())
                    {
                        int leechFaceHeal = Mathf.Max(1, Mathf.RoundToInt(dealtDirect * MonsterInstance.FixedLeechPct / 100f));
                        attacker.HealLeader(leechFaceHeal, defender);
                    }
                    V2CardMechanicsEngine.OnLeaderCombatHitDealt(attacker, attackerMonster, defender, null, dealtDirect);
                    V2CardMechanicsEngine.OnCovenantCombatHitDealt(attacker, attackerMonster, defender, null, dealtDirect);
                }
                if (attackerMonster.HasPassiveSubstr("Psychic Drain") != null)
                {
                    int dPd = GetLeaderDmgDealt(defender, 4);
                    if (dPd > 0) attacker.HealLeader(dPd, defender);
                }
                if (attackerMonster.HasPassiveSubstr("Mana Steal") != null && dealtDirect > 0)
                {
                    attacker.currentMana += 1;
                }
                if (dealtDirect > 0 && attackerMonster.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.UnitHasPassiveKind(attackerMonster, "steal_aether_face") &&
                    defender.power > 0)
                {
                    defender.power = Mathf.Max(0, defender.power - 1);
                    int capAether = V2CardMechanicsEngine.GetPlayerManaCap(attacker);
                    if (attacker.power < capAether) attacker.power += 1;
                    bool atkIsHuman = GameManager.Instance != null && (attacker == GameManager.Instance.humanPlayer);
                    SpawnLeaderStatusVfx(atkIsHuman, "⚡ +1 AETHER STOLEN!", new Color(0.45f, 0.90f, 1f));
                    SpawnLeaderStatusVfx(!atkIsHuman, "⚡ -1 AETHER!", new Color(1f, 0.35f, 0.35f));
                }
                else if (dealtDirect > 0 && attackerMonster.silencedTurns <= 0 &&
                    V2CardMechanicsEngine.UnitHasPassiveKind(attackerMonster, "burn_enemy_aether_face") &&
                    defender.power > 0)
                {
                    defender.power = Mathf.Max(0, defender.power - 1);
                    bool atkIsHuman = GameManager.Instance != null && (attacker == GameManager.Instance.humanPlayer);
                    SpawnLeaderStatusVfx(!atkIsHuman, "🔥 -1 AETHER BURNED!", new Color(1f, 0.35f, 0.25f));
                }

                if (BattleUIManager.Instance != null)
                {
                    if (defenderLeaderTransform != null)
                    {
                        BattleUIManager.Instance.TriggerHitShake(defenderLeaderTransform, Color.red);
                        BattleUIManager.Instance.SpawnDamageNumber(defenderLeaderTransform.position, atkPower, true);
                    }
                    BattleUIManager.Instance.ShakeScreen();
                }
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.UpdateUI();
            }
        }
    }
}
