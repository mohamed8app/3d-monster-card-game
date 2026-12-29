using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public class MonsterInstance
    {
        public const int MaxPermBonusAtk = 10;
        public const int MaxPermBonusDef = 15;

        public CardData data;
        public int currentDef;
        public int baseAtk;
        public int baseDef;
        public int bonusAtk;
        public int permBonusDef;
        public int leaderDefApplied = 0;
        public int covDefApplied = 0;
        public int envDefApplied = 0;
        public int covDefCapApplied = 0;
        public bool covTauntApplied = false;
        public int summonedTurn;
        public bool canAttack;
        public BoardSlot currentSlot;

        // Tactical status effects (Synced 100% with the V2 1,470-Card Constitution)
        public int prevTurnDef = 0;
        public List<string> passives = new List<string>();
        public List<string> actives = new List<string>();
        public List<bool> activeUsedThisTurn = new List<bool>();
        public List<int> activeUseCountsThisTurn = new List<int>();
        public bool hasUsedActiveThisTurn = false;
        public int skillsUsedThisTurn = 0;
        public bool doubleSkillOneTurn = false;
        public int frozenTurns = 0;
        public int silencedTurns = 0;
        public int rootedTurns = 0;
        public int burnDmg = 0;
        public int burnTurns = 0;
        private int _poisonDmg = 0;
        public int poisonDmg { get => IsBarrier ? 0 : _poisonDmg; set => _poisonDmg = IsBarrier ? 0 : value; }
        private int _bleedDmg = 0;
        public int bleedDmg { get => IsBarrier ? 0 : _bleedDmg; set => _bleedDmg = IsBarrier ? 0 : value; }
        public int bleedTurns = 0;
        private int _contagionTurns = 0;
        public int contagionTurns { get => IsBarrier ? 0 : _contagionTurns; set => _contagionTurns = IsBarrier ? 0 : value; }
        public int weakenedTurns = 0;
        public int weakenedAtkFlat = 0;
        public int ascendTurns = 0;
        public bool ascendTriggered = false;
        public bool salvationUsed = false;
        public bool bubbleShield = false; // Deprecated by V2 Constitution (all defense is explicit +DEF)
        public bool doubleStrike = false;
        public int tempTurnAtk = 0;
        public bool soulPhylacteryUsed = false;
        public bool cycloneDiveUsed = false;
        public bool attackedThisTurn = false;
        public bool hasHaste = false;

        // Spell-granted keywords, curses & temporary control state
        public bool statusImmune = false;
        public bool covStatusImmuneApplied = false;
        public bool stealthGranted = false;
        public bool tauntGranted = false;
        public int bonusReflectFlat = 0;
        public int bonusReflectPct = 0;
        public int bonusEvasionPct = 0;
        public int bonusLeechPct = 0;
        public int bonusBloodSiphonPct = 0;
        public int bonusPiercePct = 0;

        // Law #15: Fixed Combat Ratios (50% Self Blood Siphon, 25% Commander Leech, 50% Percentage Reflect — non-stacking)
        public const int FixedBloodSiphonPct = 50;
        public const int FixedLeechPct = 25;
        public const int FixedReflectPct = 50;

        public bool HasActiveReflectPct()
        {
            if (bonusReflectPct > 0) return true;
            if (silencedTurns <= 0 && V2CardMechanicsEngine.UnitHasPassiveKind(this, "taunt_reflect_pct")) return true;
            return false;
        }

        /// <summary>
        /// Engine Rule: Leech (heals Commander 25%) and Blood Siphon (heals Monster's own DEF 50%) are strictly mutually exclusive.
        /// </summary>
        public bool HasActiveBloodSiphon()
        {
            if (IsBarrier) return false;
            if (bonusBloodSiphonPct > 0) return true;
            if (silencedTurns <= 0 && V2CardMechanicsEngine.GetUnitPassivePct(this, "blood_siphon") > 0) return true;
            return false;
        }

        public bool HasActiveLeech()
        {
            if (IsBarrier || HasActiveBloodSiphon()) return false;
            if (bonusLeechPct > 0) return true;
            if (silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(this, "life_leech") || HasPassiveSubstr("Leech") != null))
                return true;
            return false;
        }

        public bool HasActiveTaunt()
        {
            if (!IsAlive) return false;
            if (tauntGranted || covTauntApplied) return true;
            if (silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(this, "taunt") || HasPassiveSubstr("Taunt") != null))
                return true;
            return false;
        }

        public int GetTotalBloodSiphonPct()
        {
            return HasActiveBloodSiphon() ? FixedBloodSiphonPct : 0;
        }

        /// <summary>Grants fixed 25% Life Leech ONLY if non-Barrier and does NOT have Blood Siphon (never stacks).</summary>
        public bool TryGrantLeech(int pct)
        {
            if (IsBarrier || pct <= 0 || HasActiveBloodSiphon()) return false;
            bonusLeechPct = FixedLeechPct;
            return true;
        }

        /// <summary>Grants fixed 50% Blood Siphon ONLY if non-Barrier and does NOT have Life Leech (never stacks).</summary>
        public bool TryGrantBloodSiphon(int pct)
        {
            if (IsBarrier || pct <= 0 || HasActiveLeech()) return false;
            bonusBloodSiphonPct = FixedBloodSiphonPct;
            return true;
        }
        public int shiftingCurseDmg = 0;
        public bool shiftingCurseEnemyOnly = false;
        public int spyParasiteDmg = 0;
        public bool spyParasitePoison = false;
        public string spyParasiteEffect = "none"; // "none", "poison", "freeze", "burn", "bleed", "weaken"
        public string spyArtResource = "";        // e.g. "Tokens/spy_parasite" or "Tokens/spy_saboteur"
        public bool IsSpy => spyParasiteDmg > 0;
        public PlayerState tempMindControlReturnOwner = null;
        public int tempMindControlReturnSlot = -1;

        // V2.6 Strategic Passive & Active Status Fields
        public int abilityImmuneTurns = 0;
        public int vulnerableTurns = 0;
        public int guardLinkSlot = -1;
        public bool freezeLockSlot = false;
        public int spellInterceptTurn = -1;
        public bool isSummonedSpawn = false;
        public int hydraSplitTurn = -1;

        // V2.8 Evolving Trait state (Stage 1 -> Stage 2 -> Stage 3 cap)
        public bool isEvolving = false;
        public string evoCond = "";
        public int evoTargetS2 = 0;
        public int evoTargetS3 = 0;
        public int evoStage = 1;
        public int evoProgress = 0;
        public bool evoEvolvedThisTurn = false;
        public int evoMana10DoneTurn = -1;
        public string evoDisplayName = "";
        public V2CardMechanicsEngine.V2MonsterOps evoStageOps = null;

        // V4.2 Hidden Dual-Stance state (mode: 0=unarmed, 1=Stance A, 2=Stance B)
        public bool hasHiddenStance = false;
        public int hiddenStanceMode = 0;
        public int hiddenStanceId = 0;
        public int hiddenStanceV1 = 0;
        public int hiddenStanceV2 = 0;
        public bool hiddenStanceArmedOnce = false;

        // V4.2 10 Brand-New Mythic Evolution Passive cached values
        public int corrodeMaxDef = 0;
        public int damageCapArmor = 0;
        public int flatDamageReduction = 0;
        public int overhealShieldV1 = 0;
        public int overhealPingV2 = 0;
        public int saviorSacrificeHp = 0;
        public int unspentManaAtk = 0;
        public int unspentManaDef = 0;
        public int burnEscalateV = 0;
        public int killChainDmg = 0;
        public int fullDefDoubleAtk = 0;
        public int lowHandFrenzyAtk = 0;
        public bool lowHandDouble = false;
        public int copyDiscAtk = 0;
        public int copyDiscDef = 0;

        // V4.3 Single-Effect Spell state
        public bool elixirRevive = false;
        public int disarmTurns = 0;
        public int skillLockedTurns = 0;
        public int cocoonTurns = 0;
        public int undyingTurns = 0;
        public int halfDmgTurns = 0;
        public int stealthTurns = 0;
        public int evasionTurns = 0;
        public bool manaSiphonSpy = false;
        public bool tempMcDoubleStrike = false;
        public bool ephemeralDieEot = false;
        public bool tempCleave1t = false;
        public int deathLegacyBuff = 0;
        public int vengefulCurseDmg = 0;
        public bool fullRebirth1x = false;
        public bool nextSkillCost1 = false;
        public int deathProphecyTurns = 0;
        public bool spellReflectShield = false;
        public int vengeanceTurns = 0;
        public int vengeanceStored = 0;
        public bool legacyTransfer = false;
        public bool revengeKill = false;
        public int fateLinkSlot = -1;
        public int sharedPainTurns = 0;
        public int atkHalvedTurns = 0;
        public int atkOverride1t = -1;
        public bool spellImmuneGranted = false;
        public int spellImmuneTempTurns = 0;
        public bool hsAttackedThisOppTurn = false;
        public bool hsTargetedThisOppTurn = false;
        public int hsDmgTakenOppTurn = 0;
        public int hsCombatHitsOppTurn = 0;
        public int hsDirectHitsOppTurn = 0;
        public bool hsDidAttackTurn = false;
        public int hsTempDmgReduceFlat = 0;
        public int hsTempHitCap = 0;
        public bool hsOppStrongerAtkSeen = false;
        public int hive970DefGained = 0;
        public int tact1251DefGained = 0;
        public bool hsNextDoubleSkill = false;
        public int statusImmuneTurns = 0;
        public bool hsSpellDmgOppTurn = false;
        public bool covFirstLethalUsed = false;
        public int barrierDmgTakenTotal = 0;

        // V4.4 New Tactical Status Effects (Sleep, Anti-Heal, Blind, Berserk)
        public int sleepTurns = 0;
        public int sleepWakeBonusPct = 40;
        public int antiHealTurns = 0;
        public int blindTurns = 0;
        public int onHitPoison = 0;
        public int onHitBleed = 0;
        public int spellInterceptDmg = 0;
        public int berserkTurns = 0;
        public int berserkAtkPct = 45;
        public int berserkRecoil = 3;
        public int surviveHealTurn = -1;

        // V5.2 Evolving Monsters Refactor runtime fields
        public int evoDmgImmuneTurns = 0;
        public int evoTempEvasion = 0;
        public int evoTempDmgRed = 0;
        public int evoTempDmgRedDur = 0;
        public int evoAtkDamp1t = 0;
        public int evoTauntDur = 0;
        public bool evoUndyingUsed = false;
        public int evoLbTriggeredTurn = -1;
        public int evoHpFreezeTurn = -1;
        public int evoDiscTurn = -1;
        public int evoBurstDoneTurn = -1;
        public int evoFirstArmorTurn = -1;
        public int evoFirstEvadeTurn = -1;
        public int gravityPullTurn = -1;
        [NonSerialized] public readonly Dictionary<string, int> barOnceTurns = new Dictionary<string, int>();
        [NonSerialized] public bool barFrzWkDone = false;
        [NonSerialized] public bool barBounceUsed = false;
        [NonSerialized] public bool barUndyingReady = false;
        [NonSerialized] public readonly Dictionary<string, int> monOnceTurns = new Dictionary<string, int>();
        [NonSerialized] public readonly HashSet<string> monOnceMatch = new HashSet<string>();
        [NonSerialized] public int monTotalBuff = 0;
        [NonSerialized] public int monTempDefExp = 0;
        [NonSerialized] public bool monTempTaunt = false;
        [NonSerialized] public bool monCocoonPending = false;
        [NonSerialized] public bool monStealthAmbushReady = false;
        [NonSerialized] public int mon541PendingBurn = 0;
        [NonSerialized] public bool monWasBurningDeath = false;
        [NonSerialized] public bool monRebirthUsed = false;
        [NonSerialized] public int mon613FirstDr = 0;
        [NonSerialized] public int mon594SpellTurn = -1;
        [NonSerialized] public bool mon637CocoonPending = false;
        [NonSerialized] public int mon694ReflectPct = 0;
        [NonSerialized] public bool mon726CocoonPending = false;
        [NonSerialized] public int mon719BloomUsed = 0;
        [NonSerialized] public bool mon990CocoonPending = false;
        [NonSerialized] public int monTempDr = 0;
        [NonSerialized] public int monTempCap = 0;
        [NonSerialized] public bool monSurvivedOppTurn = false;
        [NonSerialized] public int mon1058TempDef = 0;
        [NonSerialized] public bool mon937CocoonPending = false;
        [NonSerialized] public bool monWasImpairedDeath = false;
        [NonSerialized] public int mon911AtkDrained = 0;
        [NonSerialized] public bool mon911Locked = false;
        [NonSerialized] public int mon946AtkDrained = 0;
        [NonSerialized] public bool mon946Locked = false;
        [NonSerialized] public int mon967Buffed = 0;
        [NonSerialized] public bool mon798CocoonPending = false;
        [NonSerialized] public int mon839Buffed = 0;
        [NonSerialized] public int mon860Buffed = 0;
        [NonSerialized] public bool mon868Locked = false;
        [NonSerialized] public int mon816PierceTurn = -1;
        [NonSerialized] public int mon855ProcsTurn = 0;
        [NonSerialized] public int mon855ProcT = -1;
        [NonSerialized] public int mon870ProcsTurn = 0;
        [NonSerialized] public int mon870ProcT = -1;
        [NonSerialized] public bool mon1130CocoonPending = false;
        [NonSerialized] public int mon1099Buffed = 0;
        [NonSerialized] public int mon1137Buffed = 0;
        [NonSerialized] public bool monWasDarkCursedDeath = false;
        [NonSerialized] public bool monPreVuln = false;
        [NonSerialized] public bool mon1224CocoonPending = false;
        [NonSerialized] public int mon1266Buffed = 0;
        [NonSerialized] public int mon1263Buffed = 0;
        [NonSerialized] public bool mon1369CocoonPending = false;
        [NonSerialized] public int mon1299Buffed = 0;
        [NonSerialized] public int mon1313Buffed = 0;
        [NonSerialized] public int mon1333Buffed = 0;
        [NonSerialized] public int monRelocatedTurn = -1;
        [NonSerialized] public int monTempEv = 0;
        [NonSerialized] public bool mon1409CocoonPending = false;
        [NonSerialized] public int mon1427Buffed = 0;
        [NonSerialized] public bool monWasWoundedBleedDeath = false;
        [NonSerialized] public int tr590Buffed = 0;
        [NonSerialized] public int tr1436Buffed = 0;
        [NonSerialized] public int tr732Buffed = 0;
        [NonSerialized] public int tr1255Buffed = 0;
        [NonSerialized] public int tr1281LastDrawTurn = -99;
        [NonSerialized] public bool trPreStealth = false;
        [NonSerialized] public int tr1075Buffed = 0;
        [NonSerialized] public int tr939Buffed = 0;
        [NonSerialized] public int tr1356Buffed = 0;
        [NonSerialized] public int tr1147Buffed = 0;
        [NonSerialized] public bool trTempPierce = false;
        [NonSerialized] public string trInCocoonKind = "";
        [NonSerialized] public int tr586LastDrawTurn = -99;
        [NonSerialized] public int tr656LastDrawTurn = -99;
        [NonSerialized] public int tr728Buffed = 0;
        [NonSerialized] public int tr1239Buffed = 0;
        [NonSerialized] public int tr764Buffed = 0;
        [NonSerialized] public int trUn611LastDrawTurn = -99;
        [NonSerialized] public int trUn1016Buffed = 0;
        [NonSerialized] public int trUn1464Buffed = 0;
        [NonSerialized] public bool trUnPreDebuffed = false;
        [NonSerialized] public bool trUnPreWoundedBleed = false;
        [NonSerialized] public bool trUnPrePoisRoot = false;
        [NonSerialized] public int trMa1063Buffed = 0;
        [NonSerialized] public int trMa1048Buffed = 0;
        [NonSerialized] public int trMa664LastDrawTurn = -99;
        [NonSerialized] public int trMa1308LastDrawTurn = -99;
        [NonSerialized] public int trMa661LastDrawTurn = -99;
        [NonSerialized] public bool trMaPreBurning = false;
        [NonSerialized] public bool trMaPreWkFrz = false;
        [NonSerialized] public bool trMaPreRoot = false;
        [NonSerialized] public bool trMaPreHandGe4 = false;
        [NonSerialized] public int trDeNextSkillDisc = 0;
        [NonSerialized] public int trDe587LastDrawTurn = -99;
        [NonSerialized] public int trDe643LastDrawTurn = -99;
        [NonSerialized] public int trDe665LastDrawTurn = -99;
        [NonSerialized] public int trDe707Buffed = 0;
        [NonSerialized] public int trDe1087AtkGained = 0;
        [NonSerialized] public int trDe1060Gained = 0;
        [NonSerialized] public int trDe1397AtkGained = 0;
        [NonSerialized] public int trDe1267AtkGained = 0;
        [NonSerialized] public int trDe851P1Turn = -99;
        [NonSerialized] public int trDe851AtkUntil = -1;
        [NonSerialized] public int trDeTempReflect = 0;
        [NonSerialized] public bool trDePreBleed = false;
        [NonSerialized] public bool trDePreBurn = false;
        [NonSerialized] public bool trDePreDebuffed = false;
        [NonSerialized] public bool trDePreWeakened = false;
        [NonSerialized] public bool trDePreBlindWkVuln = false;
        [NonSerialized] public bool trCeTempTaunt = false;
        [NonSerialized] public int trCeTempDefNext = 0;
        [NonSerialized] public int trCeTempAtkNext = 0;
        [NonSerialized] public int trCe572LastDrawTurn = -99;
        [NonSerialized] public int trCe606LastDrawTurn = -99;
        [NonSerialized] public int trCe1399AtkGained = 0;
        [NonSerialized] public int trCe766AtkGained = 0;
        [NonSerialized] public bool trCePreFullDef = false;
        [NonSerialized] public bool trCePreBurn = false;
        [NonSerialized] public bool trCePreBleed = false;
        [NonSerialized] public bool trCePrePoisRoot = false;
        [NonSerialized] public bool trCePreBlindVuln = false;
        [NonSerialized] public bool trCePreWoundedDeb = false;
        [NonSerialized] public bool trCePreStealthOrBuff = false;
        [NonSerialized] public bool trGiTempTaunt = false;
        [NonSerialized] public int trGiTempDefNext = 0;
        [NonSerialized] public int trGiTempAtkNext = 0;
        [NonSerialized] public int trGi592LastDrawTurn = -99;
        [NonSerialized] public int trGi646LastDrawTurn = -99;
        [NonSerialized] public int trGi634LastDrawTurn = -99;
        [NonSerialized] public int trGi1135DefGained = 0;
        [NonSerialized] public int trGi725DefGained = 0;
        [NonSerialized] public int trGi991DefGained = 0;
        [NonSerialized] public int trGi827AtkGained = 0;
        [NonSerialized] public int trGi513AtkGained = 0;
        [NonSerialized] public int trGi751AtkGained = 0;
        [NonSerialized] public int trGi1070AtkGained = 0;
        [NonSerialized] public bool trGiPre727 = false;
        [NonSerialized] public bool trGiPre1135 = false;
        [NonSerialized] public bool trGiPre725 = false;
        [NonSerialized] public bool trGiPre513 = false;
        [NonSerialized] public bool trGiPre1185 = false;
        [NonSerialized] public bool trGiPre714 = false;
        [NonSerialized] public bool trGiPre1363 = false;
        [NonSerialized] public bool trGiPre1166 = false;
        [NonSerialized] public bool trGiPre1460 = false;
        [NonSerialized] public int trHyEvadeCharges = 0;
        [NonSerialized] public int trHyTempDr = 0;
        [NonSerialized] public bool trHyTempTaunt = false;
        [NonSerialized] public int trHyTempDefNext = 0;
        [NonSerialized] public int trHyTempAtkNext = 0;
        [NonSerialized] public bool trHy955PierceNext = false;
        [NonSerialized] public int trHySkillsBeforeCast = 0;
        [NonSerialized] public int trHy493Gained = 0;
        [NonSerialized] public int trHy602DefGained = 0;
        [NonSerialized] public int trHy778AtkGained = 0;
        [NonSerialized] public int trHy1071DefGained = 0;
        [NonSerialized] public int trHy1277Gained = 0;
        [NonSerialized] public int trHy1407Gained = 0;
        [NonSerialized] public bool trHy1407StealthUsed = false;
        [NonSerialized] public int trHy1389AtkGained = 0;
        [NonSerialized] public bool trHy1120StealthUsed = false;
        [NonSerialized] public int trHy1136Gained = 0;
        [NonSerialized] public int trHy960DefGained = 0;
        [NonSerialized] public int trHy955AtkGained = 0;
        [NonSerialized] public int trHy955SelfAtk = 0;
        [NonSerialized] public bool trHyPreWounded = false;
        [NonSerialized] public bool trHyPreDebuffed = false;
        [NonSerialized] public bool trHyPrePb = false;
        [NonSerialized] public bool trHyPrePbw = false;
        [NonSerialized] public bool trHyPreBurn = false;
        [NonSerialized] public bool trHyPreFrozen = false;
        [NonSerialized] public bool trHyPreWeakened = false;
        [NonSerialized] public bool trHyPreStealth = false;
        [NonSerialized] public bool trHyPreBuffed = false;
        [NonSerialized] public bool trHyPreDefGe18 = false;
        [NonSerialized] public bool trHyPreAtkGeSelf = false;
        [NonSerialized] public int trHyPreEnemiesCnt = 0;
        [NonSerialized] public int trHy1007Form = 0;
        [NonSerialized] public bool trHy891FreezeArmed = false;
        [NonSerialized] public bool trHy1172Stripped = false;
        [NonSerialized] public int trHy1413Form = 0;
        [NonSerialized] public bool trHy932FreezeArmed = false;
        [NonSerialized] public bool trHy964SweepArmed = false;
        [NonSerialized] public int trAbEvadeCharges = 0;
        [NonSerialized] public int trAbTempDr = 0;
        [NonSerialized] public bool trAbTempTaunt = false;
        [NonSerialized] public int trAbTempDefNext = 0;
        [NonSerialized] public int trAbTempAtkNext = 0;
        [NonSerialized] public bool trAb607Used = false;
        [NonSerialized] public int trAb607DefGained = 0;
        [NonSerialized] public bool trAb657ShardUsed = false;
        [NonSerialized] public bool trAb936ShardUsed = false;
        [NonSerialized] public int trAb1152DefGained = 0;
        [NonSerialized] public int trAb1109Gained = 0;
        [NonSerialized] public bool trAb1384VeilUsed = false;
        [NonSerialized] public bool trAb1457OozeUsed = false;
        [NonSerialized] public bool trAb1227ShardUsed = false;
        [NonSerialized] public bool trAbPreMental = false;
        [NonSerialized] public bool trAbPreSilSlp = false;
        [NonSerialized] public bool trAbPreSlpVB = false;
        [NonSerialized] public bool trAbPreCSV = false;
        [NonSerialized] public bool trAbPreFSS = false;
        [NonSerialized] public bool trAbPreSFC = false;
        [NonSerialized] public bool trAbPreCP = false;
        [NonSerialized] public bool trAbPreBuffed = false;
        [NonSerialized] public bool trAbPreAtkHigher = false;
        [NonSerialized] public int trAbPreOppGrave = 0;
        [NonSerialized] public bool trAbPreOppDeckEmpty = false;
        [NonSerialized] public bool trAb476Armed = false;
        [NonSerialized] public bool trAb687Armed = false;
        [NonSerialized] public bool trAb1197Armed = false;
        [NonSerialized] public bool trAb1384Armed = false;
        [NonSerialized] public bool trAb533BurnArmed = false;
        [NonSerialized] public bool trAb738ContagionArmed = false;
        /// <summary>
        /// Law #35 Arrival Ward (30%): active on newly summoned non-Barrier, non-Haste monsters
        /// until their owner's next turn (read HasArrivalWard for VFX/UI shield binding).
        /// </summary>
        public bool arrivalWardActive = false;
        public bool HasArrivalWard => IsAlive && arrivalWardActive && !IsBarrier && !IsSpy && !hasHaste && HasPassiveSubstr("Haste") == null;

        public bool CleanseAllDebuffs()
        {
            bool had = burnDmg > 0 || poisonDmg > 0 || bleedDmg > 0 || contagionTurns > 0
                || frozenTurns > 0 || silencedTurns > 0 || rootedTurns > 0
                || weakenedTurns > 0 || weakenedAtkFlat > 0 || shiftingCurseDmg > 0
                || sleepTurns > 0 || antiHealTurns > 0 || blindTurns > 0 || berserkTurns > 0;
            if (!had) return false;
            bool lockDots = V2CardMechanicsEngine.IsUnitDotUncleansableByEnemyCovenant(this);
            if (!lockDots)
            {
                burnDmg = 0; burnTurns = 0;
                poisonDmg = 0;
                bleedDmg = 0; bleedTurns = 0;
                contagionTurns = 0;
            }
            frozenTurns = 0;
            silencedTurns = 0;
            rootedTurns = 0;
            weakenedTurns = 0; weakenedAtkFlat = 0;
            shiftingCurseDmg = 0;
            sleepTurns = 0;
            antiHealTurns = 0;
            blindTurns = 0;
            berserkTurns = 0;
            return true;
        }

        public int HealDef(int amount)
        {
            if (antiHealTurns > 0 || amount <= 0 || currentDef >= baseDef) return 0;
            if (GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState hOwner, out _, out _) && V2CardMechanicsEngine.IsSelfHealBanned(hOwner))
                return 0;
            int healed = Mathf.Min(amount, baseDef - currentDef);
            currentDef += healed;
            if (healed > 0 && GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState ehOwner, out PlayerState ehOpp, out _))
            {
                EvoMechanicsEngine.OnActualHeal(ehOwner, ehOpp, this, healed);
                BarrierMechanicsEngine.OnActualHeal(ehOwner, healed);
                MonsterMechanicsEngine.OnActualHeal(ehOwner, healed, this);
            }
            return healed;
        }

        public string GetHiddenStanceBadgeText(bool isOwner)
        {
            if (!hasHiddenStance || hiddenStanceMode == 0) return "";
            if (isOwner) return hiddenStanceMode == 1 ? "🔒 STANCE A" : "🔒 STANCE B";
            return "❓ SECRET";
        }

        public string DisplayName => !string.IsNullOrEmpty(evoDisplayName) ? evoDisplayName : (data != null ? data.name : "Monster");
        public int CurrentEvoTarget => evoStage == 1 ? evoTargetS2 : (evoStage == 2 ? evoTargetS3 : 0);
        public string GetEvoBadgeText()
        {
            if (!isEvolving) return "";
            if (evoStage >= 3) return "★S3 APEX";
            int tgt = Mathf.Max(1, CurrentEvoTarget);
            return $"⚡S{evoStage} {Mathf.Min(evoProgress, tgt)}/{tgt}";
        }

        public bool IsAlive => currentDef > 0;
        public bool IsStealthed => (stealthGranted || (silencedTurns <= 0 && HasPassiveSubstr("Night Stealth") != null))
            && !(GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState sOwner, out _, out _) && V2CardMechanicsEngine.IsSelfTauntStealthBanned(sOwner));
        public bool IsBarrier => data != null && (data.is_barrier ||
            string.Equals(data.role, "Barrier", StringComparison.OrdinalIgnoreCase) ||
            string.Equals(data.role, "Pure Shield", StringComparison.OrdinalIgnoreCase));
        public bool IsAllAttack => data != null && (data.is_all_attack || HasPassiveSubstr("All-Attack") != null || V2CardMechanicsEngine.UnitHasPassiveKind(this, "all_attack"));
        public bool IsStrikeLaneAndCommander => silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(this, "strike_lane_and_commander") || HasPassiveSubstr("Dual Assault") != null);
        public bool IsAllBoardAndCommander => silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(this, "all_board_and_commander") || HasPassiveSubstr("Total Sweep") != null);
        public bool IsAtkLocked => IsAllAttack || IsStrikeLaneAndCommander || IsAllBoardAndCommander;
        public bool IsAbilityImmune => abilityImmuneTurns > 0 || (silencedTurns <= 0 && (V2CardMechanicsEngine.UnitHasPassiveKind(this, "ability_immune") || HasPassiveSubstr("Ability Immunity") != null));
        public bool IsLocked => rootedTurns > 0 || HasPassiveSubstr("Tectonic Anchor") != null || HasPassiveSubstr("Locked") != null;
        public bool HasActiveSkill => (!IsBarrier || hasHiddenStance) && actives != null && actives.Count > 0;
        public int ActiveSkillCount => ((!IsBarrier || hasHiddenStance) && actives != null) ? actives.Count : 0;

        public bool HasActiveSkillAt(int skillIndex)
        {
            return actives != null && skillIndex >= 0 && skillIndex < actives.Count && !string.IsNullOrEmpty(actives[skillIndex]);
        }

        public int GetMaxUsesPerSkill(PlayerState owner = null)
        {
            if (doubleSkillOneTurn) return 2;
            if (owner != null && V2CardMechanicsEngine.IsCovenantActiveForPlayer(owner))
            {
                var cov = V2CardMechanicsEngine.GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.rew_double_skill) return 2;
            }
            return 1;
        }

        public int GetActiveSkillUses(int skillIndex)
        {
            if (activeUseCountsThisTurn != null && skillIndex >= 0 && skillIndex < activeUseCountsThisTurn.Count)
                return activeUseCountsThisTurn[skillIndex];
            if (activeUsedThisTurn != null && skillIndex >= 0 && skillIndex < activeUsedThisTurn.Count)
                return activeUsedThisTurn[skillIndex] ? 1 : 0;
            return 0;
        }

        public bool IsActiveSkillUsed(int skillIndex, PlayerState owner = null)
        {
            if ((IsBarrier && !hasHiddenStance) || !HasActiveSkillAt(skillIndex)) return true;
            // V4.2 Same-Turn Lock: arming either Hidden Stance A or B immediately locks BOTH buttons for this turn!
            if (hasHiddenStance && skillsUsedThisTurn >= 1) return true;
            int maxPerSkill = GetMaxUsesPerSkill(owner);
            return GetActiveSkillUses(skillIndex) >= maxPerSkill;
        }

        public bool AreAllActiveSkillsUsed(PlayerState owner = null)
        {
            if (!HasActiveSkill) return true;
            for (int i = 0; i < ActiveSkillCount; i++)
            {
                if (!IsActiveSkillUsed(i, owner)) return false;
            }
            return true;
        }

        public void MarkActiveSkillUsed(int skillIndex, PlayerState owner = null)
        {
            if (skillIndex < 0) return;
            skillsUsedThisTurn++;
            int maxPerSkill = GetMaxUsesPerSkill(owner);
            if (activeUsedThisTurn == null) activeUsedThisTurn = new List<bool>();
            if (activeUseCountsThisTurn == null) activeUseCountsThisTurn = new List<int>();
            int count = actives != null ? actives.Count : 0;
            int targetLen = Mathf.Max(count, skillIndex + 1);
            while (activeUsedThisTurn.Count < targetLen)
                activeUsedThisTurn.Add(false);
            while (activeUseCountsThisTurn.Count < targetLen)
                activeUseCountsThisTurn.Add(0);

            if (hasHiddenStance)
            {
                // V4.2 Same-Turn Lock: arming either A or B immediately disables BOTH stance buttons for the rest of this turn!
                for (int i = 0; i < targetLen; i++)
                {
                    activeUseCountsThisTurn[i] = Mathf.Max(activeUseCountsThisTurn[i], maxPerSkill);
                    activeUsedThisTurn[i] = true;
                }
            }
            else
            {
                activeUseCountsThisTurn[skillIndex]++;
                activeUsedThisTurn[skillIndex] = (activeUseCountsThisTurn[skillIndex] >= maxPerSkill);
            }
            hasUsedActiveThisTurn = (skillsUsedThisTurn > 0);
        }

        public void ResetActiveSkillsUsage()
        {
            hasUsedActiveThisTurn = false;
            skillsUsedThisTurn = 0;
            if (activeUsedThisTurn != null)
            {
                for (int i = 0; i < activeUsedThisTurn.Count; i++)
                    activeUsedThisTurn[i] = false;
            }
            if (activeUseCountsThisTurn != null)
            {
                for (int i = 0; i < activeUseCountsThisTurn.Count; i++)
                    activeUseCountsThisTurn[i] = 0;
            }
        }

        public MonsterInstance(CardData monsterData, int currentTurn)
        {
            data = monsterData;
            baseAtk = (monsterData != null && monsterData.is_barrier) ? 0 : (monsterData != null ? monsterData.atk : 0);
            baseDef = monsterData != null ? Mathf.Max(1, monsterData.def) : 1;
            currentDef = baseDef;
            prevTurnDef = baseDef;
            bonusAtk = 0;
            permBonusDef = 0;
            summonedTurn = currentTurn;
            canAttack = false;
            if (monsterData != null && monsterData.is_evolving)
            {
                isEvolving = true;
                evoCond = monsterData.evo_cond ?? "";
                evoTargetS2 = monsterData.evo_target_s2;
                evoTargetS3 = monsterData.evo_target_s3;
                evoStage = 1;
                evoProgress = 0;
                evoEvolvedThisTurn = false;
                evoDisplayName = monsterData.name ?? "";
            }

            if (monsterData.passives != null && monsterData.passives.Count > 0)
            {
                passives = new List<string>(monsterData.passives);
            }
            else if (!string.IsNullOrEmpty(monsterData.passives_text) && !monsterData.passives_text.StartsWith("None"))
            {
                foreach (var p in monsterData.passives_text.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                {
                    string clean = p.Trim();
                    if (clean.StartsWith("1. ") || clean.StartsWith("2. ")) clean = clean.Substring(3).Trim();
                    if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None")) passives.Add(clean);
                }
            }

            // Detect V4.2 Hidden Dual-Stance cards (including 30 Hidden-Stance Barriers!)
            var initMops = V2CardMechanicsEngine.GetMonsterOps(monsterData);
            if (initMops != null && initMops.actives != null && initMops.actives.Count > 0)
            {
                foreach (var aop in initMops.actives)
                {
                    if (aop != null && (aop.kind == "arm_stance_a" || aop.kind == "arm_stance_b"))
                    {
                        hasHiddenStance = true;
                        if (aop.stance_id > 0) hiddenStanceId = aop.stance_id;
                        if (aop.v1 > 0 && hiddenStanceV1 == 0) hiddenStanceV1 = aop.v1;
                        if (aop.v2 > 0 && hiddenStanceV2 == 0) hiddenStanceV2 = aop.v2;
                    }
                }
            }

            if (!IsBarrier || hasHiddenStance)
            {
                if (monsterData.active_skills != null && monsterData.active_skills.Count > 0)
                {
                    actives = new List<string>(monsterData.active_skills);
                }
                else if (!string.IsNullOrEmpty(monsterData.active_skill) && !monsterData.active_skill.StartsWith("None"))
                {
                    foreach (var a in monsterData.active_skill.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        string clean = a.Trim();
                        if (clean.StartsWith("1. ") || clean.StartsWith("2. ")) clean = clean.Substring(3).Trim();
                        if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None")) actives.Add(clean);
                    }
                }
            }

            V2CardMechanicsEngine.SyncMythicEvoPassives(this);

            activeUsedThisTurn = new List<bool>();
            activeUseCountsThisTurn = new List<int>();
            for (int i = 0; i < actives.Count; i++)
            {
                activeUsedThisTurn.Add(false);
                activeUseCountsThisTurn.Add(0);
            }

            // Law #35 Arrival Ward (30%): immediately active on every newly summoned non-Barrier, non-Haste monster (both Player & Enemy!)
            arrivalWardActive = (!IsBarrier && !IsSpy && !hasHaste && HasPassiveSubstr("Haste") == null);
        }

        public string HasPassiveSubstr(string substr)
        {
            if (silencedTurns > 0 || passives == null) return null;
            foreach (var p in passives)
            {
                if (!string.IsNullOrEmpty(p) && p.Contains(substr))
                    return p;
            }
            return null;
        }

        public bool HasEarthSteadfastness(EnvironmentCardData activeEnv)
        {
            return HasPassiveSubstr("Earth Steadfastness") != null;
        }

        public int GetEffectiveAtk(EnvironmentCardData activeEnv) => GetEffectiveAtk(activeEnv, null);

        public int GetEffectiveAtk(EnvironmentCardData activeEnv, PlayerState owner)
        {
            // V2 Constitution Rule #31: Barrier cards are strictly locked at 0 ATK forever!
            if (IsBarrier) return 0;

            // V2 Constitution Rule #35 & V2.6: All-Attack / Dual Assault / Total Sweep monsters cannot gain ATK from any buff or aura
            if (IsAtkLocked)
            {
                int lockedAtk = Mathf.Max(0, baseAtk - weakenedAtkFlat);
                if (weakenedTurns > 0) lockedAtk = Mathf.RoundToInt(lockedAtk * 0.70f);
                return Mathf.Clamp(lockedAtk, 0, baseAtk);
            }

            // V4.4 Unified +100% (2x base) permanent ATK cap
            int clampedBonusAtk = Mathf.Clamp(bonusAtk, -99, MaxPermAtkCap);
            int totalAtk = baseAtk + clampedBonusAtk + tempTurnAtk - weakenedAtkFlat;

            int slotIdx = currentSlot != null ? currentSlot.slotIndex : -1;

            if (activeEnv != null && data != null)
            {
                int lvlIdx = Mathf.Clamp(activeEnv.level - 1, 0, 2);
                bool matchesEnvElem = EnvironmentCardData.AreSameElement(activeEnv.element, data.element);
                if (matchesEnvElem)
                {
                    if (EnvironmentCardData.AreSameElement(activeEnv.element, "Fire"))
                    {
                        // Fire Arena: +5/+10/+15 ATK for Fire monsters ONLY
                        totalAtk += new[] { 5, 10, 15 }[lvlIdx];
                    }
                    else if (EnvironmentCardData.AreSameElement(activeEnv.element, "Light"))
                    {
                        // Light Arena: +2/+4/+6 ATK for Light monsters ONLY
                        totalAtk += new[] { 2, 4, 6 }[lvlIdx];
                    }
                    else if (EnvironmentCardData.AreSameElement(activeEnv.element, "Ice"))
                    {
                        // Ice Arena: +3/+6/+10 ATK for Ice monsters ONLY
                        totalAtk += new[] { 3, 6, 10 }[lvlIdx];
                    }
                }
            }
            if (owner == null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState resolvedOwner, out _, out _))
            {
                owner = resolvedOwner;
            }
            if (HasPassiveSubstr("Skyborne Agility") != null && (slotIdx == 0 || slotIdx == 1 || slotIdx == 4 || slotIdx == 5))
            {
                totalAtk += 3;
            }
            if (HasPassiveSubstr("Riptide Pounce") != null && (slotIdx == 2 || slotIdx == 3))
            {
                totalAtk += 2;
            }
            if (HasPassiveSubstr("Zephyr Talon") != null && (slotIdx == 0 || slotIdx == 1 || slotIdx == 4 || slotIdx == 5))
            {
                totalAtk += 2;
            }
            if (owner != null && owner.slots != null)
            {
                if (HasPassiveSubstr("Infernal Pack") != null)
                {
                    int packCount = 0;
                    foreach (var s in owner.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != this && s.currentMonster.IsAlive &&
                            (string.Equals(s.currentMonster.data.tribe, "Beasts", StringComparison.OrdinalIgnoreCase) ||
                             string.Equals(s.currentMonster.data.tribe, "Demons", StringComparison.OrdinalIgnoreCase)))
                        {
                            packCount++;
                        }
                    }
                    totalAtk += 3 * packCount;
                }
                if (HasPassiveSubstr("Chitin Swarm") != null || HasPassiveSubstr("Swarm Synergy") != null)
                {
                    int swarmCount = 0;
                    foreach (var s in owner.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != this && s.currentMonster.IsAlive)
                        {
                            swarmCount++;
                        }
                    }
                    totalAtk += 2 * swarmCount;
                }
                if (string.Equals(data.tribe, "Mages", StringComparison.OrdinalIgnoreCase))
                {
                    bool hasAstralTwin = false;
                    foreach (var s in owner.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                            s.currentMonster.HasPassiveSubstr("Astral Twin") != null)
                        {
                            hasAstralTwin = true;
                            break;
                        }
                    }
                    if (hasAstralTwin) totalAtk += 4;
                }
            }
            if (weakenedTurns > 0)
            {
                totalAtk = Mathf.RoundToInt(totalAtk * 0.70f);
            }
            if (HasPassiveSubstr("Targeting System") != null)
            {
                totalAtk += Mathf.Max(2, Mathf.RoundToInt(totalAtk * 0.15f));
            }
            totalAtk += CommanderSpiritEffects.GetContinuousAtkBonusForInstance(this);
            if (silencedTurns <= 0 && fullDefDoubleAtk > 0 && currentDef >= baseDef)
            {
                totalAtk += fullDefDoubleAtk;
            }
            if (owner != null)
            {
                totalAtk += V2CardMechanicsEngine.GetUnitAuraAndCovenantAtkDelta(this, owner);
            }
            if (evoAtkDamp1t > 0) totalAtk = Mathf.Max(0, totalAtk - evoAtkDamp1t);
            if (atkOverride1t >= 0) return Mathf.Max(0, atkOverride1t);
            if (atkHalvedTurns > 0) totalAtk = Mathf.Max(0, totalAtk / 2);
            return Mathf.Max(0, totalAtk);
        }

        public float GetEnvironmentModifier(EnvironmentCardData activeEnv)
        {
            if (activeEnv == null) return 1.0f;
            return activeEnv.GetModifier(data.element);
        }

        public void TakeDamage(int damage)
        {
            if (damage <= 0) return;
            if (cocoonTurns > 0 || evoDmgImmuneTurns > 0) return;
            monWasWoundedBleedDeath = (currentDef < baseDef || bleedTurns > 0);
            // V4.4 Sleep: first hit wakes the monster immediately and deals +40% wake-up bonus damage
            if (sleepTurns > 0)
            {
                int wakeExtra = Mathf.Max(1, (damage * sleepWakeBonusPct) / 100);
                damage += wakeExtra;
                sleepTurns = 0;
            }
            // Flat Damage Reduction passive (dmg_reduce) + V5.0 Bastion temp reduction
            int totalFlatRed = ((silencedTurns <= 0 && flatDamageReduction > 0) ? flatDamageReduction : 0) + Mathf.Max(0, hsTempDmgReduceFlat);
            if (currentSlot != null && GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState gOwner, out _, out _))
            {
                int myIdx = currentSlot.slotIndex;
                int curT = GameManager.Instance.currentTurn;
                if (gOwner?.slots != null)
                    foreach (int adj in new[] { myIdx - 1, myIdx + 1 })
                        if (adj >= 0 && adj < gOwner.slots.Length && gOwner.slots[adj]?.currentMonster != null && gOwner.slots[adj].currentMonster.IsBarrier && gOwner.slots[adj].currentMonster.IsAlive && gOwner.slots[adj].currentMonster.silencedTurns <= 0 && gOwner.slots[adj].currentMonster.spellInterceptTurn != curT)
                        {
                            var bOps = V2CardMechanicsEngine.GetMonsterOps(gOwner.slots[adj].currentMonster.data);
                            if (bOps?.passives != null)
                                foreach (var pa in bOps.passives)
                                    if (pa.kind == "barrier_bastion_guard_adj_first_hit")
                                    {
                                        gOwner.slots[adj].currentMonster.spellInterceptTurn = curT;
                                        totalFlatRed += Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 4);
                                        break;
                                    }
                        }
            }
            if (totalFlatRed > 0)
            {
                damage = Mathf.Max(0, damage - totalFlatRed);
                if (damage <= 0) return;
            }
            int evoRedAmt = 0;
            if (GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState erOwner, out _, out _))
            {
                int er = EvoMechanicsEngine.GetExtraDamageReduction(erOwner, this, null, false) + BarrierMechanicsEngine.GetDmgReduce(erOwner, this);
                if (er > 0)
                {
                    int preEr = damage;
                    damage = Mathf.Max(0, damage - er);
                    evoRedAmt = Mathf.Max(0, preEr - damage);
                    if (damage <= 0) return;
                }
            }
            // Bastion T5 #313 Law of Granite: 50% damage reduction for 1 full round
            if (halfDmgTurns > 0 && damage > 0)
            {
                damage = Mathf.Max(1, Mathf.RoundToInt(damage * 0.5f));
            }
            // V4.2 Mythic Evolution Passive: damage_cap_armor + V5.0 Bastion #588 temp single-hit cap
            if (silencedTurns <= 0 && damageCapArmor > 0 && damage > damageCapArmor)
            {
                damage = damageCapArmor;
            }
            if (silencedTurns <= 0)
            {
                int monCap = MonsterMechanicsEngine.GetCombatDmgCap(this);
                if (monCap > 0 && damage > monCap) damage = monCap;
                var capPs = EvoMechanicsEngine.GetPassives(this);
                if (capPs != null)
                {
                    foreach (var cp in capPs)
                        if (cp != null && cp.kind == "evo_combat_dmg_cap" && cp.v1 > 0 && damage > cp.v1)
                            { damage = cp.v1; break; }
                }
            }
            if (hsTempHitCap > 0)
            {
                if (damage > hsTempHitCap) damage = hsTempHitCap;
                hsTempHitCap = 0;
            }
            damage = V2CardMechanicsEngine.ModifyUnitIncomingDamageCovenant(this, damage);
            // V2 Constitution Rule #20: Bubble Shield & Digital Armor are eliminated; all protection is explicit +DEF
            bubbleShield = false;
            int preDef = currentDef;
            if (undyingTurns > 0 && damage >= currentDef)
            {
                currentDef = Mathf.Max(1, Mathf.Min(currentDef, 1));
            }
            else if (!covFirstLethalUsed && damage >= currentDef && V2CardMechanicsEngine.HasUnitCovenantFirstLethalSave(this))
            {
                currentDef = 1;
                covFirstLethalUsed = true;
            }
            else if (damage >= currentDef &&
                     ((GameManager.Instance != null &&
                       CommanderSpiritEffects.TryResolveOwner(this, out PlayerState euOwner, out _, out _) &&
                       EvoMechanicsEngine.CheckUndyingSave(euOwner, this)) ||
                      BarrierMechanicsEngine.CheckUndyingSave(this)))
            {
                currentDef = 1;
            }
            else
            {
                currentDef = Mathf.Max(0, currentDef - damage);
            }
            int actualDealt = Mathf.Max(0, preDef - currentDef);
            if (actualDealt > 0 && vengeanceTurns > 0) vengeanceStored += actualDealt;
            if (actualDealt > 0 && IsBarrier && GameManager.Instance != null &&
                CommanderSpiritEffects.TryResolveOwner(this, out PlayerState bOwner, out PlayerState bOpp, out _))
            {
                V2CardMechanicsEngine.OnBarrierDamaged(bOwner, bOpp, this, actualDealt);
            }
            if (actualDealt > 0 && GameManager.Instance != null &&
                CommanderSpiritEffects.TryResolveOwner(this, out PlayerState dOwner, out PlayerState dOpp, out _))
            {
                bool isOwnersTurnD = (dOwner == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                     (dOwner == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                if (!isOwnersTurnD && dOpp != null)
                {
                    hsDmgTakenOppTurn += actualDealt;
                    hsDirectHitsOppTurn++;
                    dOwner.hsTotalOppDmgTurn += actualDealt;
                    V2CardMechanicsEngine.TryTriggerHiddenStances(dOwner, dOpp, "ally_dmg_taken", defenderUnit: this, amount: actualDealt);
                }
            }
            Debug.Log($"[{DisplayName}] took {damage} damage. Remaining DEF: {currentDef}");
            if (currentDef > 0)
            {
                if (actualDealt > 0 && GameManager.Instance != null &&
                    CommanderSpiritEffects.TryResolveOwner(this, out PlayerState edOwner, out PlayerState edOpp, out _))
                {
                    EvoMechanicsEngine.OnDamageTaken(edOwner, edOpp, this, null, actualDealt, evoRedAmt, isCombat: false);
                    BarrierMechanicsEngine.OnSurviveHit(edOwner, edOpp, this, null, actualDealt, isCombat: false);
                }
                // V4.3 World Covenants: Execution Threshold & Pain to Fury
                if (damage > 0)
                {
                    int exPct = Mathf.Min(50, V2CardMechanicsEngine.GetWorldCovenantSum(c => c.both_execute_below_pct));
                    if (exPct > 0 && baseDef > 0 && (currentDef * 100) <= (baseDef * exPct))
                    {
                        currentDef = 0;
                        return;
                    }
                    if ((poisonDmg > 0 || bleedDmg > 0) && baseDef > 0 && V2CardMechanicsEngine.ShouldExecuteDotUnitByEnemyCovenant(this))
                    {
                        currentDef = 0;
                        return;
                    }
                    int p2aPct = V2CardMechanicsEngine.GetWorldCovenantSum(c => c.both_pain_to_atk_pct);
                    if (p2aPct > 0 && !IsBarrier && !IsAtkLocked)
                    {
                        ApplyPermBuff(Mathf.Max(1, V2CardMechanicsEngine.StrictRoundPct(damage, p2aPct)), 0);
                    }
                }
                if (isEvolving && evoCond == "self_dmg_taken")
                {
                    V2CardMechanicsEngine.OnUnitSurvivedDamage(this);
                }
                // V4.2 HS-19B: Ally takes non-lethal damage on opponent's turn -> Chain Lightning!
                if (GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(this, out PlayerState uOwner, out PlayerState uOpp, out _))
                {
                    bool isOwnersTurn = (uOwner == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                        (uOwner == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                    if (!isOwnersTurn && uOpp != null)
                    {
                        V2CardMechanicsEngine.TryTriggerHiddenStances(uOwner, uOpp, "ally_nonlethal_dmg", defenderUnit: this, amount: damage);
                    }
                }
            }
        }

        public void HealDefense(int amount)
        {
            if (antiHealTurns > 0 || amount <= 0) return;
            if ((poisonDmg > 0 || bleedDmg > 0) && V2CardMechanicsEngine.IsUnitHealBlockedByEnemyCovenant(this)) return;
            if (V2CardMechanicsEngine.IsUnitCovenantDoubleHeal(this)) amount *= 2;
            // baseDef already includes permBonusDef (up to +MaxPermBonusDef = +15); never double-add MaxPermBonusDef!
            int maxCap = baseDef;
            int covCap = V2CardMechanicsEngine.GetUnitCovenantDefCap(this);
            if (covCap > 0) maxCap = Mathf.Min(maxCap, covCap);
            int missing = Mathf.Max(0, maxCap - currentDef);
            int healed = Mathf.Min(amount, missing);
            int excess = Mathf.Max(0, amount - healed);
            if (healed > 0) currentDef += healed;
            if (healed > 0 || excess > 0)
                V2CardMechanicsEngine.OnUnitHealedCovenant(this, healed, excess);
        }

        /// <summary>
        /// Blood Siphon (50%): restores missing DEF first, then raises permanent DEF up to the universal +100% cap (OrigBaseDef * 2).
        /// </summary>
        public void ApplyBloodSiphonDef(int siphonAmount)
        {
            if (antiHealTurns > 0 || siphonAmount <= 0 || !IsAlive) return;
            if ((poisonDmg > 0 || bleedDmg > 0) && V2CardMechanicsEngine.IsUnitHealBlockedByEnemyCovenant(this)) return;
            int missing = Mathf.Max(0, baseDef - currentDef);
            int healPart = Mathf.Min(siphonAmount, missing);
            if (healPart > 0) HealDefense(healPart);
            int overPart = Mathf.Max(0, siphonAmount - healPart);
            if (overPart > 0) ApplyPermBuff(0, overPart);
        }

        // V4.4 Unified +100% (2x original base) permanent ATK/DEF cap helpers
        public int OrigBaseAtk => data != null ? Mathf.Max(0, data.atk) : Mathf.Max(0, baseAtk);
        public int OrigBaseDef => data != null ? Mathf.Max(1, data.def) : Mathf.Max(1, baseDef - permBonusDef);
        public int MaxPermAtkCap => (IsBarrier || IsAtkLocked) ? 0 : OrigBaseAtk;
        public int MaxPermDefCap => OrigBaseDef;
        public bool IsAtkPermCapped => !IsBarrier && !IsAtkLocked && MaxPermAtkCap > 0 && bonusAtk >= MaxPermAtkCap;
        public bool IsDefPermCapped => MaxPermDefCap > 0 && permBonusDef >= MaxPermDefCap;

        public void AddBonusDef(int amount)
        {
            if (amount <= 0) return;
            int capDef = MaxPermDefCap;
            int allowed = Mathf.Min(amount, Mathf.Max(0, capDef - permBonusDef));
            if (allowed > 0)
            {
                permBonusDef += allowed;
                baseDef += allowed;
                currentDef += allowed;
            }
            int covCap = V2CardMechanicsEngine.GetUnitCovenantDefCap(this);
            if (covCap > 0)
            {
                if (baseDef > covCap)
                {
                    covDefCapApplied += (baseDef - covCap);
                    baseDef = covCap;
                }
                currentDef = Mathf.Min(currentDef, covCap);
            }
        }

        public void ApplyPermBuff(int atkDelta, int defDelta)
        {
            if (!IsBarrier && !IsAtkLocked && atkDelta > 0)
            {
                bonusAtk = Mathf.Min(MaxPermAtkCap, bonusAtk + atkDelta);
            }
            if (defDelta > 0)
            {
                AddBonusDef(defDelta);
            }
        }

        public void ResetTurnReadiness(int currentTurn)
        {
            if (IsAlive)
            {
                prevTurnDef = currentDef;
                attackedThisTurn = false;
                arrivalWardActive = false; // Law #35: Arrival Ward expires at start of owner's next turn
                ResetActiveSkillsUsage();
                doubleSkillOneTurn = false; // V2 Constitution Rule #36: Double Skill lasts 1 turn only!
                tempTurnAtk = 0;
                cycloneDiveUsed = false;
                guardLinkSlot = -1;
                if (abilityImmuneTurns > 0) abilityImmuneTurns--;
                if (spellImmuneTempTurns > 0)
                {
                    spellImmuneTempTurns--;
                    if (spellImmuneTempTurns <= 0) spellImmuneGranted = false;
                }
                if (vulnerableTurns > 0) vulnerableTurns--;
                // Protective self-buffs expire at the start of the owner's next turn (after shielding through opp turn).
                // Enemy debuffs (frozenTurns, silencedTurns, rootedTurns, weakenedTurns, disarmTurns, skillLockedTurns,
                // sharedPainTurns, atkHalvedTurns, atkOverride1t) tick ONLY at EndTurn (ApplyTurnEndV2Rules)!
                if (cocoonTurns > 0) cocoonTurns--;
                if (undyingTurns > 0) undyingTurns--;
                if (halfDmgTurns > 0) halfDmgTurns--;
                if (stealthTurns > 0)
                {
                    stealthTurns--;
                    if (stealthTurns <= 0) stealthGranted = false;
                }
                if (evasionTurns > 0) evasionTurns--;
                if (vengeanceTurns > 0)
                {
                    vengeanceTurns--;
                    if (vengeanceStored > 0 && GameManager.Instance != null &&
                        CommanderSpiritEffects.TryResolveOwner(this, out PlayerState vOwner, out PlayerState vOpp, out _) && vOpp != null)
                    {
                        vOpp.TakeLeaderDamage(vengeanceStored);
                        vengeanceStored = 0;
                    }
                }
                if (deathProphecyTurns > 0)
                {
                    deathProphecyTurns--;
                    if (deathProphecyTurns <= 0)
                    {
                        currentDef = 0;
                    }
                }
                doubleStrike = HasPassiveSubstr("Twin Strike") != null || V2CardMechanicsEngine.UnitHasPassiveKind(this, "double_strike");
                evoEvolvedThisTurn = false;
                if (isEvolving && evoCond == "turn_summon_burst") evoProgress = 0;
                if (!IsBarrier && currentTurn > summonedTurn && frozenTurns <= 0 && sleepTurns <= 0 && disarmTurns <= 0 && cocoonTurns <= 0)
                {
                    canAttack = true;
                }
                else if (IsBarrier)
                {
                    canAttack = false;
                }
            }
        }
    }
}
