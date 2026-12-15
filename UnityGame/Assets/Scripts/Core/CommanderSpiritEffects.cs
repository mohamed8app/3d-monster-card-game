using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;
using MonsterCardGame.UI;
using MonsterCardGame.Utils;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Centralized engine for all 20 Commander Spirit cards (IDs 451–470) across the 10 clans:
    /// Positive monster perks apply strictly to allied members of the Spirit's own clan (tribe),
    /// while negative curses and combat penalties punish enemy / rival clans.
    /// </summary>
    public static class CommanderSpiritEffects
    {
        private static int ResolveSpiritEffectId(CardData spirit)
        {
            if (spirit == null) return 0;
            if (spirit.id >= 451 && spirit.id <= 470) return spirit.id;

            // Graceful fallback mapping for altar test presets (IDs 8001..8010)
            string tribe = (spirit.tribe ?? "").Trim().ToLowerInvariant();
            return tribe switch
            {
                "undead" => 451,
                "demons" => 453,
                "celestials" => 455,
                "mages" => 457,
                "warriors" => 459,
                "beasts" => 461,
                "hybrids" => 463,
                "abyssals" => 465,
                "giants" => 467,
                "insects" => 469,
                _ => 0
            };
        }

        private static bool IsTribe(MonsterInstance m, string expectedTribe)
        {
            return m != null && m.data != null && !string.IsNullOrEmpty(expectedTribe)
                && string.Equals(m.data.tribe, expectedTribe, StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsRivalTribe(MonsterInstance m, string commanderTribe)
        {
            return m != null && m.data != null && !string.IsNullOrEmpty(commanderTribe)
                && !string.Equals(m.data.tribe, commanderTribe, StringComparison.OrdinalIgnoreCase);
        }

        private static List<BoardSlot> FilterTribeSlots(List<BoardSlot> slots, string tribe)
        {
            var res = new List<BoardSlot>();
            if (slots == null) return res;
            foreach (var s in slots)
            {
                if (s != null && s.IsOccupied && IsTribe(s.currentMonster, tribe)) res.Add(s);
            }
            return res;
        }

        private static List<BoardSlot> FilterRivalTribeSlots(List<BoardSlot> slots, string commanderTribe)
        {
            var res = new List<BoardSlot>();
            if (slots == null) return res;
            foreach (var s in slots)
            {
                if (s != null && s.IsOccupied && IsRivalTribe(s.currentMonster, commanderTribe)) res.Add(s);
            }
            return res;
        }

        private static bool IsOwnerHuman(PlayerState player)
        {
            return GameManager.Instance != null && player == GameManager.Instance.humanPlayer;
        }

        private static void SpawnSlotFloating(bool targetIsHuman, int slotIdx, string text, Color col)
        {
            var ui = BattleUIManager.Instance;
            if (ui == null) return;
            var sv = ui.GetSlotView(slotIdx, targetIsHuman);
            var canvas = ui.GetComponentInParent<Canvas>();
            if (sv != null && canvas != null)
            {
                ui.StartCoroutine(BattleAnimations.AnimateFloatingStatus(canvas.transform, sv.transform.position, text, col));
            }
        }

        private static void SpawnLeaderFloating(bool targetIsHuman, string text, Color col, bool isHeal = false, int healAmt = 0)
        {
            var ui = BattleUIManager.Instance;
            if (ui == null) return;
            var leaderTr = ui.GetLeaderTransform(targetIsHuman);
            var canvas = ui.GetComponentInParent<Canvas>();
            if (leaderTr != null && canvas != null)
            {
                if (isHeal && healAmt > 0)
                    ui.StartCoroutine(BattleAnimations.AnimateFloatingHeal(canvas.transform, leaderTr.position, healAmt));
                else
                    ui.StartCoroutine(BattleAnimations.AnimateFloatingStatus(canvas.transform, leaderTr.position, text, col));
            }
        }

        private static void HitEnemyLeader(PlayerState target, int damage, string tag, Color col)
        {
            if (target == null || damage <= 0) return;
            target.TakeLeaderDamage(damage);
            bool oppHuman = IsOwnerHuman(target);
            var ui = BattleUIManager.Instance;
            if (ui != null)
            {
                var leaderTr = ui.GetLeaderTransform(oppHuman);
                if (leaderTr != null) ui.TriggerHitShake(leaderTr, col);
                SpawnLeaderFloating(oppHuman, $"-{damage} {tag}", col);
            }
        }

        private static void HealFriendlyLeader(PlayerState owner, PlayerState opponent, int heal)
        {
            if (owner == null || heal <= 0) return;
            int before = owner.currentHp;
            owner.HealLeader(heal, opponent);
            int gained = owner.currentHp - before;
            if (gained > 0)
            {
                SpawnLeaderFloating(IsOwnerHuman(owner), "", Color.green, true, gained);
            }
        }

        private static void GrantLeaderShield(PlayerState owner, int amount)
        {
            if (owner == null || amount <= 0) return;
            owner.shield += amount;
            SpawnLeaderFloating(IsOwnerHuman(owner), $"🛡️ +{amount} SHIELD", new Color(0.95f, 0.85f, 0.35f));
        }

        private static List<BoardSlot> GetOccupiedSlots(PlayerState player)
        {
            var result = new List<BoardSlot>();
            if (player == null || player.slots == null) return result;
            foreach (var s in player.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                    result.Add(s);
            }
            return result;
        }

        /// <summary>
        /// Resolves the board owner & opponent of an active MonsterInstance for live continuous aura queries.
        /// </summary>
        public static bool TryResolveOwner(MonsterInstance m, out PlayerState owner, out PlayerState opponent, out int slotIdx)
        {
            owner = null;
            opponent = null;
            slotIdx = m != null && m.currentSlot != null ? m.currentSlot.slotIndex : -1;

            var gm = GameManager.Instance;
            if (m == null || gm == null) return false;

            if (gm.humanPlayer != null && gm.humanPlayer.slots != null)
            {
                for (int i = 0; i < gm.humanPlayer.slots.Length; i++)
                {
                    if (gm.humanPlayer.slots[i] != null && gm.humanPlayer.slots[i].currentMonster == m)
                    {
                        owner = gm.humanPlayer;
                        opponent = gm.aiPlayer;
                        slotIdx = i;
                        return true;
                    }
                }
            }

            if (gm.aiPlayer != null && gm.aiPlayer.slots != null)
            {
                for (int i = 0; i < gm.aiPlayer.slots.Length; i++)
                {
                    if (gm.aiPlayer.slots[i] != null && gm.aiPlayer.slots[i].currentMonster == m)
                    {
                        owner = gm.aiPlayer;
                        opponent = gm.humanPlayer;
                        slotIdx = i;
                        return true;
                    }
                }
            }

            return false;
        }

        /// <summary>
        /// Triggers the one-time battlefield entry power when a Commander Spirit is summoned onto the Spirit Altar.
        /// Positive unit buffs apply strictly to matching clan allies; negative debuffs hit enemy rival clans.
        /// </summary>
        public static void ApplyOnSummoned(PlayerState owner, PlayerState opponent, CardData spirit)
        {
            // V2.3 Leaders (IDs 11..70) are Pure Continuous Tribal Ancestor Blessings with ZERO On-Summon bursts.
            if (spirit != null && V2CardMechanicsEngine.GetLeaderOps(spirit) != null) return;
            int sid = ResolveSpiritEffectId(spirit);
            if (sid == 0 || owner == null) return;

            bool ownerHuman = IsOwnerHuman(owner);
            bool oppHuman = IsOwnerHuman(opponent);
            var allies = GetOccupiedSlots(owner);
            var enemies = GetOccupiedSlots(opponent);
            Color spiritCol = MonsterArtLoader.GetSpiritCategoryColor(spirit, ownerHuman);

            switch (sid)
            {
                case 451: // Archlich Valkor (Undead): Drain 16 HP & weaken 1 non-Undead enemy
                {
                    HitEnemyLeader(opponent, 16, "💀 DRAIN", spiritCol);
                    HealFriendlyLeader(owner, opponent, 16);
                    var rival = FilterRivalTribeSlots(enemies, "Undead");
                    ApplyToRandomEnemies(rival, 1, (es) =>
                    {
                        es.currentMonster.weakenedTurns = Mathf.Max(es.currentMonster.weakenedTurns, 2);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "💀 CURSED 2T", spiritCol);
                    });
                    break;
                }

                case 452: // Lady Morghana (Undead): Drain 8 HP & weaken up to 2 enemy non-Undeads
                {
                    HitEnemyLeader(opponent, 8, "👻 DRAIN", spiritCol);
                    HealFriendlyLeader(owner, opponent, 8);
                    var rival = FilterRivalTribeSlots(enemies, "Undead");
                    ApplyToRandomEnemies(rival, 2, (es) =>
                    {
                        es.currentMonster.weakenedTurns = Mathf.Max(es.currentMonster.weakenedTurns, 2);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "👻 WEAKENED 2T", spiritCol);
                    });
                    break;
                }

                case 453: // Emberlord Malakor (Demons): 8 fire dmg to enemy non-Demons (5 to Demons) & burn 2 rival foes (4/T)
                {
                    if (enemies.Count > 0 && CombatSystem.Instance != null)
                    {
                        foreach (var es in enemies)
                        {
                            int dmg = IsRivalTribe(es.currentMonster, "Demons") ? 8 : 5;
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmg, null, opponent, owner, false, true);
                        }
                        var rival = FilterRivalTribeSlots(GetOccupiedSlots(opponent), "Demons");
                        ApplyToRandomEnemies(rival, 2, (es) =>
                        {
                            es.currentMonster.burnDmg = Mathf.Max(es.currentMonster.burnDmg, 4);
                            SpawnSlotFloating(oppHuman, es.slotIndex, "🔥 BURN 4/T", spiritCol);
                        });
                    }
                    else
                    {
                        HitEnemyLeader(opponent, 6, "🔥 HELLFIRE", spiritCol);
                    }
                    break;
                }

                case 454: // Blood Baroness Lilitha (Demons): +16 Shield, 10 dmg & all allied Demons +6 ATK / +6 DEF
                {
                    GrantLeaderShield(owner, 16);
                    HitEnemyLeader(opponent, 10, "🩸 PACT", spiritCol);
                    foreach (var al in FilterTribeSlots(allies, "Demons"))
                    {
                        al.currentMonster.bonusAtk += 6;
                        al.currentMonster.AddBonusDef(6);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🩸 +6/+6", spiritCol);
                    }
                    break;
                }

                case 455: // Archon Seraph Orion (Celestials): +20 Shield, Draw 1, allied Celestials +8 DEF
                {
                    GrantLeaderShield(owner, 20);
                    owner.DrawCard();
                    foreach (var al in FilterTribeSlots(allies, "Celestials"))
                    {
                        al.currentMonster.AddBonusDef(8);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "☀️ +8 DEF", spiritCol);
                    }
                    break;
                }

                case 456: // Dawnkeeper Celestia (Celestials): Restore +22 HP & cleanse debuffs on allied Celestials
                {
                    HealFriendlyLeader(owner, opponent, 22);
                    foreach (var al in FilterTribeSlots(allies, "Celestials"))
                    {
                        var am = al.currentMonster;
                        am.burnDmg = 0;
                        am.poisonDmg = 0;
                        am.frozenTurns = 0;
                        am.weakenedTurns = 0;
                        am.silencedTurns = 0;
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "✨ CLEANSED", spiritCol);
                    }
                    break;
                }

                case 457: // Archmagus Zarathos (Mages): +1 Mana, +4 Spell Surge & Draw 1
                {
                    owner.currentMana += 1;
                    owner.freeSkillBonus += 4;
                    owner.DrawCard();
                    SpawnLeaderFloating(ownerHuman, "🔮 +1 MANA • +4 SURGE", spiritCol);
                    break;
                }

                case 458: // Astrea the Voidseer (Mages): +12 Shield, Draw 1, Silence up to 2 enemies 2T & weaken rival clans
                {
                    GrantLeaderShield(owner, 12);
                    owner.DrawCard();
                    ApplyToRandomEnemies(enemies, 2, (es) =>
                    {
                        es.currentMonster.silencedTurns = Mathf.Max(es.currentMonster.silencedTurns, 2);
                        if (IsRivalTribe(es.currentMonster, "Mages"))
                            es.currentMonster.weakenedTurns = Mathf.Max(es.currentMonster.weakenedTurns, 1);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "🔮 SILENCED 2T", spiritCol);
                    });
                    break;
                }

                case 459: // Iron Marshal Garik (Warriors): +14 Shield, Warriors +7/+7, Draw 1 if <2 Warriors
                {
                    GrantLeaderShield(owner, 14);
                    var wAllies = FilterTribeSlots(allies, "Warriors");
                    foreach (var al in wAllies)
                    {
                        al.currentMonster.bonusAtk += 7;
                        al.currentMonster.AddBonusDef(7);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "⚔️ +7/+7", spiritCol);
                    }
                    if (wAllies.Count < 2)
                    {
                        owner.DrawCard();
                    }
                    break;
                }

                case 460: // Valeria the Shieldmaiden (Warriors): +20 Shield, Draw 1, Bubble on 2 weakest Warriors & +6/+6 weakest
                {
                    GrantLeaderShield(owner, 20);
                    owner.DrawCard();
                    var wAllies = FilterTribeSlots(allies, "Warriors");
                    wAllies.Sort((a, b) => a.currentMonster.currentDef.CompareTo(b.currentMonster.currentDef));
                    int bCount = Mathf.Min(2, wAllies.Count);
                    for (int i = 0; i < bCount; i++)
                    {
                        wAllies[i].currentMonster.bubbleShield = true;
                        SpawnSlotFloating(ownerHuman, wAllies[i].slotIndex, "🫧 BUBBLE", spiritCol);
                    }
                    if (wAllies.Count > 0)
                    {
                        wAllies[0].currentMonster.bonusAtk += 6;
                        wAllies[0].currentMonster.AddBonusDef(6);
                        SpawnSlotFloating(ownerHuman, wAllies[0].slotIndex, "🛡️ +6/+6", spiritCol);
                    }
                    break;
                }

                case 461: // Ashmane Fenrir (Beasts): +12 Shield, 12 dmg to 2 non-Beasts & Beasts +6/+4
                {
                    GrantLeaderShield(owner, 12);
                    var rivals = FilterRivalTribeSlots(enemies, "Beasts");
                    if (rivals.Count == 0) rivals = enemies;
                    if (rivals.Count > 0 && CombatSystem.Instance != null)
                    {
                        ApplyToRandomEnemies(rivals, 2, (es) =>
                        {
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 12, null, opponent, owner, false, true);
                        });
                    }
                    foreach (var al in FilterTribeSlots(allies, "Beasts"))
                    {
                        al.currentMonster.bonusAtk += 6;
                        al.currentMonster.AddBonusDef(4);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🐺 +6/+4", spiritCol);
                    }
                    break;
                }

                case 462: // Clawmother Ravika (Beasts): +12 HP, Beasts +6/+6 & weaken 2 non-Beasts 2T
                {
                    HealFriendlyLeader(owner, opponent, 12);
                    foreach (var al in FilterTribeSlots(allies, "Beasts"))
                    {
                        al.currentMonster.bonusAtk += 6;
                        al.currentMonster.AddBonusDef(6);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🐾 +6/+6", spiritCol);
                    }
                    ApplyToRandomEnemies(FilterRivalTribeSlots(enemies, "Beasts"), 2, (es) =>
                    {
                        es.currentMonster.weakenedTurns = Mathf.Max(es.currentMonster.weakenedTurns, 2);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "🐾 MAULED 2T", spiritCol);
                    });
                    break;
                }

                case 463: // Rootwarden Sylvandor (Hybrids): +1 Mana, Draw 1, +8 HP & Hybrids +7 DEF
                {
                    owner.currentMana += 1;
                    owner.DrawCard();
                    HealFriendlyLeader(owner, opponent, 8);
                    SpawnLeaderFloating(ownerHuman, "🌿 +1 MANA • +8 HP", spiritCol);
                    foreach (var al in FilterTribeSlots(allies, "Hybrids"))
                    {
                        al.currentMonster.AddBonusDef(7);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🌿 +7 DEF", spiritCol);
                    }
                    break;
                }

                case 464: // Moonbow Elara (Hybrids): +12 HP & 12 lunar dmg to 2 enemy non-Hybrids (8 to Hybrids), else 10 leader
                {
                    HealFriendlyLeader(owner, opponent, 12);
                    var targets = FilterRivalTribeSlots(enemies, "Hybrids");
                    if (targets.Count == 0) targets = enemies;
                    if (targets.Count > 0 && CombatSystem.Instance != null)
                    {
                        ApplyToRandomEnemies(targets, 2, (es) =>
                        {
                            int dmg = IsRivalTribe(es.currentMonster, "Hybrids") ? 12 : 8;
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmg, null, opponent, owner, false, true);
                        });
                    }
                    else
                    {
                        HitEnemyLeader(opponent, 10, "🌙 LUNAR", spiritCol);
                    }
                    break;
                }

                case 465: // Forgeking Thorin (Abyssals): +14 Shield, 12 fire dmg to 2 non-Abyssals & Abyssals +8 DEF
                {
                    GrantLeaderShield(owner, 14);
                    var rivals = FilterRivalTribeSlots(enemies, "Abyssals");
                    if (rivals.Count == 0) rivals = enemies;
                    if (rivals.Count > 0 && CombatSystem.Instance != null)
                    {
                        ApplyToRandomEnemies(rivals, 2, (es) =>
                        {
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 12, null, opponent, owner, false, true);
                        });
                    }
                    foreach (var al in FilterTribeSlots(allies, "Abyssals"))
                    {
                        al.currentMonster.AddBonusDef(8);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "⚒️ +8 DEF", spiritCol);
                    }
                    break;
                }

                case 466: // Runesmith Brunda (Abyssals): +14 Shield, 9 dmg to 2 non-Abyssals, Abyssals +8 DEF & cleanse
                {
                    GrantLeaderShield(owner, 14);
                    var rivals = FilterRivalTribeSlots(enemies, "Abyssals");
                    if (rivals.Count == 0) rivals = enemies;
                    if (rivals.Count > 0 && CombatSystem.Instance != null)
                    {
                        ApplyToRandomEnemies(rivals, 2, (es) =>
                        {
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, 9, null, opponent, owner, false, true);
                        });
                    }
                    foreach (var al in FilterTribeSlots(allies, "Abyssals"))
                    {
                        var am = al.currentMonster;
                        am.frozenTurns = 0;
                        am.weakenedTurns = 0;
                        am.AddBonusDef(8);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "⚒️ +8 DEF", spiritCol);
                    }
                    break;
                }

                case 467: // Crag Titan Kronos (Giants): 12 quake dmg to non-Giant enemies (8 to Giants)
                {
                    if (enemies.Count > 0 && CombatSystem.Instance != null)
                    {
                        foreach (var es in enemies)
                        {
                            int dmg = IsRivalTribe(es.currentMonster, "Giants") ? 12 : 8;
                            CombatSystem.Instance.DealSpellOrSkillDamage(es.slotIndex, es.currentMonster, dmg, null, opponent, owner, false, true);
                        }
                    }
                    else
                    {
                        HitEnemyLeader(opponent, 10, "🗿 QUAKE", spiritCol);
                    }
                    break;
                }

                case 468: // Basalt Matriarch Skaya (Giants): Freeze strongest enemy 1T & allied Giants +5 DEF
                {
                    var freezeTarget = FindStrongestAlly(enemies);
                    if (freezeTarget != null)
                    {
                        freezeTarget.currentMonster.frozenTurns = Mathf.Max(freezeTarget.currentMonster.frozenTurns, 1);
                        SpawnSlotFloating(oppHuman, freezeTarget.slotIndex, "❄️ FROZEN 1T", spiritCol);
                    }
                    foreach (var al in FilterTribeSlots(allies, "Giants"))
                    {
                        al.currentMonster.AddBonusDef(5);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "❄️ +5 DEF", spiritCol);
                    }
                    break;
                }

                case 469: // Hive Emperor Chitinus (Insects): +10 Shield, Poison 2 non-Insects (6/T) & Insects +6 DEF
                {
                    GrantLeaderShield(owner, 10);
                    ApplyToRandomEnemies(FilterRivalTribeSlots(enemies, "Insects"), 2, (es) =>
                    {
                        es.currentMonster.poisonDmg = Mathf.Max(es.currentMonster.poisonDmg, 6);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "☠️ POISON 6/T", spiritCol);
                    });
                    foreach (var al in FilterTribeSlots(allies, "Insects"))
                    {
                        al.currentMonster.AddBonusDef(6);
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🪲 +6 DEF", spiritCol);
                    }
                    break;
                }

                case 470: // Mantis Queen Zerilla (Insects): +8 Shield, Insects +7 ATK & poison 2 non-Insect foes (6/T)
                {
                    GrantLeaderShield(owner, 8);
                    foreach (var al in FilterTribeSlots(allies, "Insects"))
                    {
                        al.currentMonster.bonusAtk += 7;
                        SpawnSlotFloating(ownerHuman, al.slotIndex, "🪲 +7 ATK", spiritCol);
                    }
                    ApplyToRandomEnemies(FilterRivalTribeSlots(enemies, "Insects"), 2, (es) =>
                    {
                        es.currentMonster.poisonDmg = Mathf.Max(es.currentMonster.poisonDmg, 6);
                        SpawnSlotFloating(oppHuman, es.slotIndex, "☠️ POISON 6/T", spiritCol);
                    });
                    break;
                }
            }
        }

        public static void OnMonsterSummoned(PlayerState owner, PlayerState opponent, int slotIdx, MonsterInstance m)
        {
            if (owner == null || owner.activeLeader == null || m == null) return;
            if (V2CardMechanicsEngine.GetLeaderOps(owner.activeLeader) != null) return;
            int sid = ResolveSpiritEffectId(owner.activeLeader);
            bool ownerHuman = IsOwnerHuman(owner);
            Color spiritCol = MonsterArtLoader.GetSpiritCategoryColor(owner.activeLeader, ownerHuman);

            switch (sid)
            {
                case 456: // Celestia: strictly allied Celestials gain +8 DEF
                    if (IsTribe(m, "Celestials"))
                    {
                        m.AddBonusDef(8);
                        SpawnSlotFloating(ownerHuman, slotIdx, "☀️ +8 DEF", spiritCol);
                    }
                    break;
                case 460: // Valeria: strictly allied Warriors gain +9 DEF
                    if (IsTribe(m, "Warriors"))
                    {
                        m.AddBonusDef(9);
                        SpawnSlotFloating(ownerHuman, slotIdx, "🛡️ +9 DEF", spiritCol);
                    }
                    break;
                case 462: // Ravika: strictly allied Beasts gain +5/+5
                    if (IsTribe(m, "Beasts"))
                    {
                        m.bonusAtk += 5;
                        m.AddBonusDef(5);
                        SpawnSlotFloating(ownerHuman, slotIdx, "🐾 +5/+5", spiritCol);
                    }
                    break;
                case 465: // Thorin: strictly summoning a Dwarf grants +4 Leader Shield
                    if (IsTribe(m, "Abyssals"))
                    {
                        GrantLeaderShield(owner, 4);
                    }
                    break;
            }
        }

        public static void OnCardSacrificed(PlayerState owner, PlayerState opponent)
        {
            if (owner == null || owner.activeLeader == null) return;
            if (V2CardMechanicsEngine.GetLeaderOps(owner.activeLeader) != null) return;
            int sid = ResolveSpiritEffectId(owner.activeLeader);
            if (sid != 454) return; // Blood Baroness Lilitha

            bool ownerHuman = IsOwnerHuman(owner);
            Color spiritCol = MonsterArtLoader.GetSpiritCategoryColor(owner.activeLeader, ownerHuman);
            foreach (var al in FilterTribeSlots(GetOccupiedSlots(owner), "Demons"))
            {
                al.currentMonster.bonusAtk += 4;
                SpawnSlotFloating(ownerHuman, al.slotIndex, "🩸 +4 ATK", spiritCol);
            }
            HitEnemyLeader(opponent, 12, "🩸 BLOOD PACT", spiritCol);
        }

        public static void OnSpellCast(PlayerState owner, PlayerState opponent)
        {
            if (owner == null || owner.activeLeader == null) return;
            if (V2CardMechanicsEngine.GetLeaderOps(owner.activeLeader) != null) return;
            int sid = ResolveSpiritEffectId(owner.activeLeader);
            if (sid != 457) return; // Archmagus Zarathos

            bool ownerHuman = IsOwnerHuman(owner);
            Color spiritCol = MonsterArtLoader.GetSpiritCategoryColor(owner.activeLeader, ownerHuman);
            foreach (var al in FilterTribeSlots(GetOccupiedSlots(owner), "Mages"))
            {
                al.currentMonster.bonusAtk += 3;
                SpawnSlotFloating(ownerHuman, al.slotIndex, "🔮 +3 ATK", spiritCol);
            }
            HitEnemyLeader(opponent, 7, "🔮 ARCANE SURGE", spiritCol);
        }

        public static void OnStartOfTurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null || activePlayer.activeLeader == null) return;
            if (V2CardMechanicsEngine.GetLeaderOps(activePlayer.activeLeader) != null)
            {
                V2CardMechanicsEngine.ApplyLeaderStartOfTurn(activePlayer, otherPlayer);
                return;
            }
            int sid = ResolveSpiritEffectId(activePlayer.activeLeader);
            bool activeHuman = IsOwnerHuman(activePlayer);
            Color spiritCol = MonsterArtLoader.GetSpiritCategoryColor(activePlayer.activeLeader, activeHuman);

            switch (sid)
            {
                case 452: // Morghana: +7 HP each turn & chill 1 rival enemy
                    HealFriendlyLeader(activePlayer, otherPlayer, 7);
                    ApplyToRandomEnemies(FilterRivalTribeSlots(GetOccupiedSlots(otherPlayer), "Undead"), 1, (es) =>
                    {
                        es.currentMonster.weakenedTurns = Mathf.Max(es.currentMonster.weakenedTurns, 1);
                        SpawnSlotFloating(!activeHuman, es.slotIndex, "👻 DREAD 1T", spiritCol);
                    });
                    break;
                case 455: // Orion: +8 HP each turn
                    HealFriendlyLeader(activePlayer, otherPlayer, 8);
                    break;
                case 456: // Celestia: strictly allied Celestials heal +4 DEF/turn
                    foreach (var al in FilterTribeSlots(GetOccupiedSlots(activePlayer), "Celestials"))
                    {
                        al.currentMonster.HealDefense(4);
                    }
                    break;
                case 463: // Sylvandor: strictly allied Hybrids heal +4 DEF & Leader restores +4 HP
                    HealFriendlyLeader(activePlayer, otherPlayer, 4);
                    foreach (var al in FilterTribeSlots(GetOccupiedSlots(activePlayer), "Hybrids"))
                    {
                        al.currentMonster.HealDefense(4);
                        SpawnSlotFloating(activeHuman, al.slotIndex, "🌿 +4 DEF", spiritCol);
                    }
                    break;
            }
        }

        public static int GetContinuousAtkBonusForInstance(MonsterInstance m)
        {
            if (!TryResolveOwner(m, out PlayerState owner, out _, out int slotIdx)) return 0;
            return GetContinuousAtkBonus(owner, slotIdx, m);
        }

        public static int GetContinuousAtkBonus(PlayerState owner, int slotIdx, MonsterInstance m)
        {
            if (owner == null || owner.activeLeader == null || m == null) return 0;
            // V2.3 Leaders apply ATK auras exclusively via V2CardMechanicsEngine.GetUnitAuraAndCovenantAtkDelta
            if (V2CardMechanicsEngine.GetLeaderOps(owner.activeLeader) != null) return 0;
            int sid = ResolveSpiritEffectId(owner.activeLeader);

            switch (sid)
            {
                case 451: return IsTribe(m, "Undead") ? 6 : 0;
                case 453: return IsTribe(m, "Demons") ? 4 : 0;
                case 454: return IsTribe(m, "Demons") ? 4 : 0;
                case 455: return IsTribe(m, "Celestials") ? 5 : 0;
                case 457: return IsTribe(m, "Mages") ? 5 : 0;
                case 458: return IsTribe(m, "Mages") ? 4 : 0;
                case 459: return IsTribe(m, "Warriors") ? 5 : 0;
                case 460: return IsTribe(m, "Warriors") ? 3 : 0;
                case 461: return IsTribe(m, "Beasts") ? 5 : 0;
                case 462: return IsTribe(m, "Beasts") ? 3 : 0;
                case 463: return IsTribe(m, "Hybrids") ? 2 : 0;
                case 464: return IsTribe(m, "Hybrids") ? 5 : 0;
                case 465: return IsTribe(m, "Abyssals") ? 6 : 0;
                case 466: return IsTribe(m, "Abyssals") ? 5 : 0;
                case 467: return IsTribe(m, "Giants") ? 6 : 0;
                case 468: return IsTribe(m, "Giants") ? 4 : 0;
                case 469: return IsTribe(m, "Insects") ? 4 : 0;
                case 470: return IsTribe(m, "Insects") ? 4 : 0;
                default: return 0;
            }
        }

        /// <summary>
        /// Negative ATK aura suffered by opposing monsters from OTHER (rival) clans.
        /// </summary>
        public static int GetEnemyDreadAtkPenalty(PlayerState opponent, MonsterInstance attackerM)
        {
            if (opponent == null || opponent.activeLeader == null || attackerM == null) return 0;
            if (V2CardMechanicsEngine.GetLeaderOps(opponent.activeLeader) != null)
                return V2CardMechanicsEngine.GetLeaderEnemyDreadPenalty(opponent);
            int sid = ResolveSpiritEffectId(opponent.activeLeader);
            return sid switch
            {
                452 => IsRivalTribe(attackerM, "Undead") ? 3 : 0,
                456 => IsRivalTribe(attackerM, "Celestials") ? 2 : 0,
                463 => IsRivalTribe(attackerM, "Hybrids") ? 2 : 0,
                468 => IsRivalTribe(attackerM, "Giants") ? 2 : 0,
                _ => 0
            };
        }

        public static int GetSkillManaDiscount(PlayerState owner, MonsterInstance m)
        {
            if (owner == null || owner.activeLeader == null || m == null) return 0;
            if (V2CardMechanicsEngine.GetLeaderOps(owner.activeLeader) != null)
                return V2CardMechanicsEngine.GetLeaderSkillManaDiscount(owner, m);
            int sid = ResolveSpiritEffectId(owner.activeLeader);
            if (sid == 458 && IsTribe(m, "Mages")) return 1;
            if (sid == 456 && IsTribe(m, "Celestials")) return 1;
            return 0;
        }

        public static float GetCombatEvasionChance(PlayerState defenderOwner, int slotIdx, MonsterInstance defenderM)
        {
            if (defenderOwner == null || defenderOwner.activeLeader == null || defenderM == null) return 0f;
            if (V2CardMechanicsEngine.GetLeaderOps(defenderOwner.activeLeader) != null)
                return V2CardMechanicsEngine.GetLeaderEvasionChance(defenderOwner, defenderM);
            int sid = ResolveSpiritEffectId(defenderOwner.activeLeader);
            return sid switch
            {
                452 => IsTribe(defenderM, "Undead") ? 0.22f : 0f,
                458 => IsTribe(defenderM, "Mages") ? 0.20f : 0f,
                464 => IsTribe(defenderM, "Hybrids") ? 0.25f : 0f,
                _ => 0f
            };
        }

        public static int GetCombatIncomingReduction(PlayerState defenderOwner, MonsterInstance defenderM)
        {
            if (defenderOwner == null || defenderOwner.activeLeader == null || defenderM == null) return 0;
            if (V2CardMechanicsEngine.GetLeaderOps(defenderOwner.activeLeader) != null)
                return V2CardMechanicsEngine.GetLeaderIncomingReduction(defenderOwner, defenderM);
            int sid = ResolveSpiritEffectId(defenderOwner.activeLeader);
            return sid switch
            {
                455 => IsTribe(defenderM, "Celestials") ? 4 : 0,
                460 => IsTribe(defenderM, "Warriors") ? 4 : 0,
                465 => IsTribe(defenderM, "Abyssals") ? 4 : 0,
                _ => 0
            };
        }

        public static int ModifyOutgoingCombatAttack(PlayerState attackerOwner, MonsterInstance attackerM, MonsterInstance defenderM, int atkPower)
        {
            if (attackerOwner == null || attackerOwner.activeLeader == null || attackerM == null) return atkPower;
            if (V2CardMechanicsEngine.GetLeaderOps(attackerOwner.activeLeader) != null)
                return V2CardMechanicsEngine.ModifyLeaderOutgoingAttack(attackerOwner, attackerM, defenderM, atkPower);
            int sid = ResolveSpiritEffectId(attackerOwner.activeLeader);

            if (sid == 459 && IsTribe(attackerM, "Warriors") && defenderM != null)
            {
                atkPower += 5;
            }
            else if (sid == 462 && IsTribe(attackerM, "Beasts") && UnityEngine.Random.value < 0.30f)
            {
                atkPower = Mathf.RoundToInt(atkPower * 1.50f);
            }
            else if (sid == 466 && IsTribe(attackerM, "Abyssals") && defenderM != null && defenderM.currentDef < defenderM.baseDef)
            {
                atkPower += 5;
            }
            else if (sid == 470 && IsTribe(attackerM, "Insects") && defenderM != null && defenderM.poisonDmg > 0)
            {
                atkPower += 5;
            }
            return Mathf.Max(0, atkPower);
        }

        public static void OnCombatHitDealt(PlayerState attackerOwner, MonsterInstance attackerM, PlayerState defenderOwner, MonsterInstance defenderM, int dmgDealt)
        {
            if (attackerM == null || defenderM == null) return;
            bool attV2 = attackerOwner != null && attackerOwner.activeLeader != null && V2CardMechanicsEngine.GetLeaderOps(attackerOwner.activeLeader) != null;
            bool defV2 = defenderOwner != null && defenderOwner.activeLeader != null && V2CardMechanicsEngine.GetLeaderOps(defenderOwner.activeLeader) != null;
            if (attV2 || defV2)
            {
                V2CardMechanicsEngine.OnLeaderCombatHitDealt(attackerOwner, attackerM, defenderOwner, defenderM, dmgDealt);
                if (attV2 && defV2) return;
            }

            if (!attV2 && attackerOwner != null && attackerOwner.activeLeader != null && !V2CardMechanicsEngine.IsSelfDotsBanned(attackerOwner))
            {
                int attSid = ResolveSpiritEffectId(attackerOwner.activeLeader);
                if (attSid == 453 && IsTribe(attackerM, "Demons"))
                {
                    defenderM.burnDmg = 6;
                    defenderM.burnTurns = Mathf.Max(defenderM.burnTurns, 2);
                }
                else if (attSid == 454 && IsTribe(attackerM, "Demons"))
                {
                    attackerOwner.HealLeader(dmgDealt, defenderOwner);
                }
                else if (attSid == 469 && IsTribe(attackerM, "Insects"))
                {
                    defenderM.poisonDmg = 3;
                }
                else if (attSid == 470 && IsTribe(attackerM, "Insects"))
                {
                    defenderM.poisonDmg = 3;
                }
            }

            if (!defV2 && defenderOwner != null && defenderOwner.activeLeader != null && attackerM.IsAlive)
            {
                int defSid = ResolveSpiritEffectId(defenderOwner.activeLeader);
                if (defSid == 460 && IsTribe(defenderM, "Warriors") && IsRivalTribe(attackerM, "Warriors"))
                {
                    attackerM.TakeDamage(5);
                }
                else if (defSid == 466 && IsTribe(defenderM, "Abyssals"))
                {
                    attackerM.TakeDamage(7);
                }
                else if (defSid == 468 && IsTribe(defenderM, "Giants"))
                {
                    attackerM.TakeDamage(4);
                }
            }
        }

        public static void OnMonsterDied(PlayerState deadOwner, PlayerState killerOwner, MonsterInstance deadM, MonsterInstance killerM)
        {
            if (deadM == null) return;
            bool deadV2 = deadOwner != null && deadOwner.activeLeader != null && V2CardMechanicsEngine.GetLeaderOps(deadOwner.activeLeader) != null;
            bool killerV2 = killerOwner != null && killerOwner.activeLeader != null && V2CardMechanicsEngine.GetLeaderOps(killerOwner.activeLeader) != null;
            if (deadV2 || killerV2)
            {
                V2CardMechanicsEngine.OnLeaderMonsterDied(deadOwner, killerOwner, deadM, killerM);
                return;
            }

            // Archlich Valkor (451): any death hits Enemy Leader & heals weakest allied Ghost
            var gm = GameManager.Instance;
            if (gm != null)
            {
                ApplyValkorDeathHarvest(gm.humanPlayer, gm.aiPlayer);
                ApplyValkorDeathHarvest(gm.aiPlayer, gm.humanPlayer);
            }

            // Crag Titan Kronos (467): allied Giant death triggers 12 seismic damage
            if (deadOwner != null && deadOwner.activeLeader != null && ResolveSpiritEffectId(deadOwner.activeLeader) == 467 && IsTribe(deadM, "Giants"))
            {
                var opp = (deadOwner == gm?.humanPlayer) ? gm?.aiPlayer : gm?.humanPlayer;
                HitEnemyLeader(opp, 12, "🗿 TITANFALL", MonsterArtLoader.GetSpiritCategoryColor(deadOwner.activeLeader, IsOwnerHuman(deadOwner)));
            }

            // Ashmane Fenrir (461): allied Beast killer gains +4 ATK & +6 DEF
            if (killerOwner != null && killerOwner.activeLeader != null && ResolveSpiritEffectId(killerOwner.activeLeader) == 461
                && killerM != null && killerM.IsAlive && IsTribe(killerM, "Beasts"))
            {
                killerM.bonusAtk += 4;
                killerM.HealDefense(6);
                if (killerM.currentSlot != null)
                {
                    SpawnSlotFloating(IsOwnerHuman(killerOwner), killerM.currentSlot.slotIndex, "🐺 +4/+6 KILL FEAST", MonsterArtLoader.GetSpiritCategoryColor(killerOwner.activeLeader, IsOwnerHuman(killerOwner)));
                }
            }
        }

        private static void ApplyValkorDeathHarvest(PlayerState possessor, PlayerState enemy)
        {
            if (possessor == null || possessor.activeLeader == null) return;
            if (ResolveSpiritEffectId(possessor.activeLeader) != 451) return;

            Color col = MonsterArtLoader.GetSpiritCategoryColor(possessor.activeLeader, IsOwnerHuman(possessor));
            HitEnemyLeader(enemy, 7, "💀 SOUL HARVEST", col);
            var weakestGhost = FindWeakestAlly(FilterTribeSlots(GetOccupiedSlots(possessor), "Undead"));
            if (weakestGhost != null)
            {
                weakestGhost.currentMonster.HealDefense(5);
                SpawnSlotFloating(IsOwnerHuman(possessor), weakestGhost.slotIndex, "💀 +5 DEF", col);
            }
        }

        private static void ApplyToRandomEnemies(List<BoardSlot> enemies, int count, Action<BoardSlot> action)
        {
            if (enemies == null || enemies.Count == 0 || action == null) return;
            var pool = new List<BoardSlot>(enemies);
            int n = Mathf.Min(count, pool.Count);
            for (int i = 0; i < n; i++)
            {
                int idx = UnityEngine.Random.Range(0, pool.Count);
                var chosen = pool[idx];
                pool.RemoveAt(idx);
                action(chosen);
            }
        }

        private static BoardSlot FindStrongestAlly(List<BoardSlot> list)
        {
            BoardSlot best = null;
            int bestVal = -1;
            foreach (var s in list)
            {
                if (s == null || !s.IsOccupied) continue;
                int v = s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef;
                if (v > bestVal)
                {
                    bestVal = v;
                    best = s;
                }
            }
            return best;
        }

        private static BoardSlot FindWeakestAlly(List<BoardSlot> list)
        {
            BoardSlot best = null;
            int lowest = int.MaxValue;
            foreach (var s in list)
            {
                if (s == null || !s.IsOccupied) continue;
                if (s.currentMonster.currentDef < lowest)
                {
                    lowest = s.currentMonster.currentDef;
                    best = s;
                }
            }
            return best;
        }
    }
}
