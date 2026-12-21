using System;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;
using MonsterCardGame.UI;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// V2 Master Mechanics Engine implementing the 1,470-Card Database (IDs 1..1470)
    /// and the 37 Constitution Rules (Strict Integer Rounding, 60 Owner-Only Leaders,
    /// 100 Right-Wing Altar Covenants, 300 Spells incl. 4 Counter-Tech Spells,
    /// 1,800 Monster Passives/Actives, Barrier 0-ATK Lock, All-Attack Lock, and Turn 40 Sudden Death).
    /// </summary>
    public static class V2CardMechanicsEngine
    {
        [Serializable]
        public class V2Rider
        {
            public string r = "";
            public int v = 0;
            public int v2 = 0;
        }

        [Serializable]
        public class V2OpItem
        {
            public V2OpItem ShallowClone() => (V2OpItem)MemberwiseClone();
            public string kind = "";
            public int cost = 1;
            public int v1 = 0;
            public int v2 = 0;
            public int bdef = 0;
            public int temp = 0;
            public int pct = 0;
            public int cnt = 1;
            public int count = 1;
            public int cap = 99;
            public int max_cost = 99;
            public int draw = 0;
            public int dmg = 0;
            public int burn = 0;
            public int weaken = 0;
            public int atk = 0;
            public int deff = 0;
            public int hp = 0;
            public int heal = 0;
            public int heal_hp = 0;
            public int self_def = 0;
            public int self_dmg = 0;
            public int leech = 0;
            public int reflect = 0;
            public int ev = 0;
            public int mana = 0;
            public int dur = 1;
            public int exec_below = 0;
            public int disc = 0;
            public int buff = 0;
            public int poison = 0;
            public int bleed = 0;
            public int reflect_pct = 0;
            public int grave_mult = 0;
            public int board_atk_cap = 0;
            public string fx = "";
            public bool perm = false;
            public bool cleanse = false;
            public bool root = false;
            public bool silence = false;
            public bool silence_all = false;
            public bool root_all = false;
            public bool cleave = false;
            public bool center_aoe = false;
            public bool face_match = false;
            public bool req_skill = false;
            public bool disc_spells_to_1 = false;
            public bool dbl = false;
            public bool haste = false;
            public bool taunt = false;
            public bool stealth = false;
            public bool imm = false;
            public bool double_burn = false;
            public bool enemy_only = false;
            public bool to_board = false;
            public bool refresh = false;
            public bool from_enemy = false;
            public bool enemy = false;
            public bool sac = false;
            public int fallback_dmg = 0;
            public int[] spawn = null;
            public V2Rider rider = null;
            // Missing Spell JSON fields added during 300-Spell audit
            public bool aoe = false;
            public int bonus_def = 0;
            public int bonus_if_dmg = 0;
            public bool bypass = false;
            public bool dbl_atk = false;
            public int face = 0;
            public int fallback = 0;
            public bool free = false;
            public bool freeze = false;
            public bool full_heal = false;
            public int gain = 0;
            public int hp_cost = 0;
            public int hp_heal = 0;
            public int mana_on_kill = 0;
            public int max_hp = 0;
            public int mult = 1;
            public bool overkill = false;
            public int poison_all = 0;
            public int sp = 0;
            public int splash = 0;
            public bool twin = false;
            // Normalized boolean forms of dual-typed JSON keys (leech / poison)
            public bool leech_bool = false;
            public bool poison_bool = false;
            // V2.7 Real Catalog Monster Spawn ID (471..1470; 0 = legacy fallback)
            public int spawn_id = 0;
            // V4.2 Hidden Dual-Stance & Mythic Evolution fields
            public int stance_id = 0;
            public string dot_k = "";
            public int dot_v = 0;
            // V4.3 Single-Effect Spell fields
            public bool spell_imm = false;
            public bool weakest = false;
            public bool strongest = false;
            public bool ignore_imm = false;
            public bool to_deck = false;
        }

        [Serializable]
        public class V2MonsterOps
        {
            public bool is_barrier = false;
            public bool is_all_attack = false;
            public List<V2OpItem> passives = new List<V2OpItem>();
            public List<V2OpItem> actives = new List<V2OpItem>();
        }

        [Serializable]
        public class V2EvoStageItem
        {
            public int stage = 2;
            public string name = "";
            public int atk = 0;
            public int def = 0;
            public List<V2OpItem> passives = new List<V2OpItem>();
            public List<V2OpItem> actives = new List<V2OpItem>();
            public List<string> passives_text = new List<string>();
            public List<string> active_skills_text = new List<string>();
        }

        [Serializable]
        public class V2EvoStagesSpec
        {
            public List<V2EvoStageItem> stages = new List<V2EvoStageItem>();
        }

        [Serializable]
        public class V2LeaderPassiveOp
        {
            public string kind = "";
            public int v1 = 0;
            public int v2 = 0;
        }

        [Serializable]
        public class V2LeaderOps
        {
            public int tribe = -1;
            public int style = 0;
            public int subfaction_id = 0;
            public V2LeaderPassiveOp tribe_passive;
            public V2LeaderPassiveOp sf_passive;
            public int aura_atk = 0;
            public int aura_def = 0;
            public int aura_heal_def = 0;
            public int aura_heal_hp = 0;
            public int aura_cleanse_turn = 0;
            public int aura_banner_token = 0;
            public int aura_evasion = 0;
            public int aura_reflect = 0;
            public int aura_dmg_reduce = 0;
            public int aura_leech = 0;
            public int aura_burn = 0;
            public int aura_poison = 0;
            public int aura_bleed = 0;
            public int aura_cleave_pct = 0;
            public int aura_pierce_pct = 0;
            public int aura_anti_barrier = 0;
            public int aura_center_atk = 0;
            public int aura_flank_atk = 0;
            public int aura_open_lane_atk = 0;
            public int aura_pack_atk = 0;
            public int aura_grave_atk = 0;
            public int aura_low_hp_atk = 0;
            public int aura_high_hp_atk = 0;
            public int aura_skill_disc = 0;
            public int aura_skill_power = 0;
            public int aura_spell_power = 0;
            public int aura_spell_ping = 0;
            public int aura_death_ping = 0;
            public int aura_weaken_opp = 0;
            public int aura_survive_atk = 0;
            public int aura_kill_heal = 0;
            public int spawn_id = 0;
            // V4.2 Leader Playstyle-Themed Immediate On-Play Effects
            public int on_play_draw = 0;
            public int on_play_heal_hp = 0;
            public int on_play_dmg_face = 0;
            public int on_play_dmg_enemy = 0;
            public int on_play_dot_k = 0;
            public int on_play_dot_v = 0;
            public int on_play_buff_atk = 0;
            public int on_play_buff_def = 0;
            public int on_play_spawn_atk = 0;
            public int on_play_spawn_def = 0;
            public int on_play_mana_lock = 0;
            public int on_play_temp_mana = 0;
            public int on_play_cleanse = 0;
            public int on_play_disc_spells = 0;
            // V4.3 Reform #7: Pure-Positive Tribal Leader Engines (0 on_play, 0 enemy debuffs)
            public int aura_tribe_cost_disc = 0;
            public int aura_spell_disc = 0;
            public int aura_tribe_summon_draw = 0;
            public int aura_tribe_summon_mana = 0;
            public int aura_tribe_kill_mana = 0;
            public int aura_tribe_kill_draw = 0;
            public int aura_tribe_death_draw = 0;
            public int aura_tribe_turn_mana = 0;
            public int aura_tribe_aether_ramp = 0;
            public int aura_heavy_tribe_mana = 0;
            public int aura_tribe_2nd_draw_mana = 0;
        }

        [Serializable]
        public class V2CovenantOps
        {
            public int style = 0;
            public int tier = 1;
            public int self_hp_turn = 0;
            public int self_hp_cap = 0;
            public int self_hp_init_loss = 0;
            public int self_hp_on_attack = 0;
            public int self_atk_pen = 0;
            public int self_def_pen = 0;
            public int self_atk_pct_pen = 0;
            public int self_def_pct_pen = 0;
            public int ally_dmg_eot = 0;
            public bool ban_self_spells = false;
            public bool ban_face_attack = false;
            public bool ban_face_spell = false;
            public bool ban_normal_attack = false;
            public bool ban_self_heal = false;
            public bool ban_self_extra_draw = false;
            public bool ban_skill_gt1 = false;
            public int monster_tax_high = 0;
            public int monster_tax_all = 0;
            public int spell_tax_all = 0;
            public bool discard_hand_eot = false;
            public bool discard_cheapest_2t = false;
            public bool single_attacker_turn = false;
            public int max_plays_turn = 99;
            public int max_summons_turn = 99;
            public int max_board_self = 6;
            public int max_hand_self = 7;
            public int max_mana_self = 0;
            public int turn_limit_lose = 0;
            public int self_def_cap = 0;
            public int rew_atk = 0;
            public int rew_def = 0;
            public int rew_hp_turn = 0;
            public int rew_burn = 0;
            public int rew_poison = 0;
            public int rew_bleed = 0;
            public int rew_reflect = 0;
            public int rew_reflect_pct = 0;
            public int rew_leech_pct = 0;
            public bool rew_haste = false;
            public bool rew_taunt = false;
            public bool rew_cleanse = false;
            // V4.6 Alpha Covenants (1 Binding x 1 Game-Bending Law)
            public bool cov_overheal_to_opp_leader = false;
            public bool cov_unit_heal_mirrors_leader = false;
            public bool cov_combat_survive_full_def = false;
            public bool cov_first_lethal_survive_1def = false;
            public bool cov_double_all_healing = false;
            public bool cov_leader_heal_dmg_opp_100 = false;
            public bool cov_turn_start_cleanse_heal75 = false;
            public int cov_uncap_hp_win_at_500 = 0;
            // V4.6 Sparta Covenants (1 Binding x 1 Self-Economy Law)
            public int ban_summon_tier_le = 0;
            public int cov_mana_bank_cap = 0;
            public bool cov_topdeck_disc_1 = false;
            public bool cov_second_play_half_cost = false;
            public int cov_opp_spell_bank_mana = 0;
            public bool cov_double_mana_ramp = false;
            public int cov_kill_grant_mana = 0;
            public int cov_blood_mana_hp_per_mana = 0;
            public bool cov_first_play_free_0m = false;
            // V4.6 Pyro Covenants (1 Binding x 1 Direct-Burn Law)
            public bool ban_self_taunt_stealth = false;
            public bool discard_cheapest_eot = false;
            public bool ban_self_active_skills = false;
            public bool cov_overkill_to_opp_leader = false;
            public int cov_burn_death_spread_ping = 0;
            public bool cov_pierce_reduce_evasion = false;
            public int cov_ally_death_50pct_atk_face = 0;
            public bool cov_double_burn_dmg = false;
            public int cov_play_cost_x2_face_dmg = 0;
            public bool cov_dmg_spell_double_cast = false;
            public bool cov_double_opp_leader_dmg = false;
            // V4.6 Viper Covenants (1 Binding x 1 Poison/Bleed Law)
            public bool self_summon_poisoned = false;
            public bool mute_own_leader = false;
            public int self_hp_on_spell_skill = 0;
            public bool cov_dot_blocks_enemy_heal = false;
            public int cov_dot_enemy_vuln_25 = 0;
            public bool cov_combat_inflicts_poison = false;
            public int cov_dot_50pct_to_opp_leader = 0;
            public bool cov_dot_death_spread_all = false;
            public bool cov_dot_uncleanse_double_tick = false;
            public int cov_dot_exec_below_35 = 0;
            public int cov_poison_bleed_combo_exec_20 = 0;
            // V4.6 Bastion Covenants (1 Binding x 1 Defense/Fortress Law)
            public bool ban_self_haste = false;
            public bool ban_self_environments = false;
            public bool ban_flank_1_6_summon = false;
            public bool ban_self_sacrifice = false;
            public bool freeze_self_base_atk = false;
            public bool cov_barriers_immune_silence_bounce = false;
            public bool cov_split_dmg_with_barrier_50 = false;
            public bool cov_all_allies_taunt = false;
            public bool cov_strike_with_def = false;
            public bool cov_reflect_spell_skill_50_leader = false;
            public bool cov_double_counter_and_barrier_ref50 = false;
            public bool cov_all_allies_spell_status_immune = false;
            public bool cov_lone_colossus_taunt_2x_cap15_ref50 = false;
            // V4.6 Mirage Covenants (1 Binding x 1 Copy/Steal Law)
            public int self_hp_on_copied_play = 0;
            public int self_hp_eot_if_no_copied_hand = 0;
            public bool ban_own_deck_draw = false;
            public int ban_orig_monster_ge = 0;
            public int orig_monster_tax = 0;
            public bool discard_hand_on_play = false;
            public bool ban_orig_spells = false;
            public int require_sac_3_allies_on_play = 0;
            public int cov_copied_cards_disc_2 = 0;
            public bool cov_kill_copy_victim_once = false;
            public bool cov_draw_from_opp_deck = false;
            public bool cov_first_copied_echo_plus1 = false;
            public int cov_opp_first_summon_copy_disc2 = 0;
            public int cov_copy_opp_hand_and_steal_3t = 0;
            public bool cov_first_summon_phantom_twin_50 = false;
            public bool cov_mirror_opp_board_and_2t_50def = false;
            // V4.6 Hive Covenants (1 Binding x 1 Swarm/Breeding Law)
            public int ban_face_attack_lt3_board = 0;
            public int self_hp_eot_lt3_board = 0;
            public int ban_spell_ge_3 = 0;
            public int self_vuln_50_le2_board = 0;
            public int skip_draw_if_hand_ge4 = 0;
            public int ban_summon_tier_ge4 = 0;
            public int self_hp_eot_not_full6 = 0;
            public bool cov_adj_pair_first_summon_haste = false;
            public bool cov_t12_summon_spawn_t1_tribe_once = false;
            public bool cov_4plus_board_aoe_immune = false;
            public bool cov_4plus_board_ignore_taunt = false;
            public bool cov_first_t13_summon_clone_once = false;
            public int cov_empty_hand_eot_draw3_t13_1m = 0;
            public int cov_every_3_ally_deaths_spawn_t67 = 0;
            public bool cov_turn_start_fill_t12_and_5atk_2x = false;
            public int self_hp_on_ally_death = 0;
            public int self_hp_eot_if_grave_lt3 = 0;
            public bool discard_random_on_turn_start = false;
            public int ban_summon_from_hand_if_board_ge3 = 0;
            public int self_hp_on_revive = 0;
            public bool self_sac_weakest_eot = false;
            public bool cov_first_ally_death_return_hand_disc1 = false;
            public int cov_every_2_ally_deaths_recover_random_spell = 0;
            public bool cov_revived_units_gain_haste = false;
            public bool cov_turn_start_revive_random_50def = false;
            public bool cov_first_ally_death_revive_50_once = false;
            public bool cov_first_enemy_death_revive_ally_50 = false;
            public bool cov_death_revive_strongest_grave_once = false;
            public bool cov_lich_king_fill_revive_50pct_boost = false;
            public int self_hp_eot_if_no_skill_turn = 0;
            public int self_hp_on_skill_use = 0;
            public bool self_skill_user_skip_attack = false;
            public bool ban_attack_if_no_skill_turn = false;
            public int self_skill_costs_2_def = 0;
            public int max_1_skill_per_turn = 0;
            public bool self_2nd_skill_user_dies_eot = false;
            public int self_combat_atk_halved = 0;
            public int cov_first_skill_turn_refund_1m = 0;
            public bool cov_first_skill_silence_immune_1r = false;
            public bool cov_skill_debuffs_plus1_round = false;
            public int cov_skill_power_plus_50pct = 0;
            public int cov_every_2_skills_draw1_and_1m = 0;
            public bool cov_single_skill_free_double_trigger = false;
            public bool cov_all_skills_usable_twice_turn = false;
            public int cov_all_skills_cost_1_and_12_face = 0;
            public bool max_1_summon_on_spell_turn = false;
            public int self_spell_weakens_weakest_ally_1atk = 0;
            public int lock_1_mana_next_if_no_spell_turn = 0;
            public int tax_summon_before_spell_turn = 0;
            public int tax_low_monsters_t13_plus1 = 0;
            public int eot_discard_monster_if_gt2_in_hand = 0;
            public int self_board_2_dmg_on_spell = 0;
            public bool ban_all_hand_summons_forever = false;
            public bool freeze_max_mana_ramp = false;
            public int cov_every_2_spells_ping_strongest_6 = 0;
            public int cov_first_spell_turn_disc_1 = 0;
            public bool cov_spell_debuffs_plus1_round = false;
            public bool cov_spells_pierce_spell_immune = false;
            public int cov_spell_storm_chain_plus4 = 0;
            public int cov_spell_play_draw1_cap2 = 0;
            public int cov_spells_plus50pct_and_aoe4 = 0;
            public int cov_all_spells_double_cast_and_disc2 = 0;
            public int rew_extra_draw = 0;
            public int rew_token_turn = 0;
            public int rew_skill_disc = 0;
            public int rew_spell_disc = 0;
            public int rew_spell_power = 0;
            public int rew_skill_power = 0;
            public int rew_temp_mana = 0;
            public bool rew_double_skill = false;
            public int rew_stat_pct = 0;
            public int rew_enemy_face = 0;
            public int ban_hand_monster_ge = 99;
            public bool ban_self_dots = false;
            public bool ban_self_revive = false;
            public bool delay_leader_turn5 = false;
            public int rew_disrupt_eot = 0;
            public int rew_dmg_reduce = 0;
            public int rew_enemy_mana_loss = 0;
            public int rew_revive_disc = 0;
            public int rew_steal_copy = 0;
            public bool sac_every_2nd = false;
            public int self_hp_extra_spell_dmg = 0;
            public int self_mana_tax_if_lt2 = 0;
            public bool self_minor_restriction = false;
            public bool skip_every_3rd = false;
            public int spawn_id = 0;
            // V4.3 Reform #13: Wild & Strictly Fair World / Positional / Trade-Off Covenants
            public int both_hp_turn = 0;
            public int opp_hp_turn = 0;
            public int both_extra_draw = 0;
            public int both_atk_boost = 0;
            public int both_def_cut = 0;
            public int both_spell_power = 0;
            public int both_death_face_dmg = 0;
            public int both_eot_board_dmg = 0;
            public bool both_no_heal = false;
            public int both_hand_ge5_dmg = 0;
            public int both_unspent_mana_dmg = 0;
            public bool only_opposing_summon = false;
            public bool only_open_lane_summon = false;
            public bool center_only_summon = false;
            public bool flanks_only_summon = false;
            public int rew_evasion = 0;
            public bool rew_status_immune = false;
            public int opp_multi_summon_dmg = 0;
            public int both_skill_self_dmg = 0;
            public int opp_skill_self_dmg = 0;
            public int opp_spell_heal_you = 0;
            public int both_heavy_cost_ge = 0;
            public int both_heavy_summon_dmg = 0;
            public int opp_face_hit_recoil = 0;
            public int both_combat_dmg_reduce = 0;
            public bool swap_stats_on_summon = false;
            // V4.3 Final Innovative Zero-Filler Covenants (24 Rare Laws)
            public int self_summon_atk_pct_cut = 0;
            public int self_summon_def_pct_cut = 0;
            public int opp_summon_atk_pct_cut = 0;
            public int opp_summon_def_pct_cut = 0;
            public int opp_summon_hp_dmg = 0;
            public int opp_heavy_cost_ge = 0;
            public int opp_heavy_def_pct_cut = 0;
            public int self_skill_tax = 0;
            public int opp_spell_vuln_pct = 0;
            public int rew_corrode_max_def = 0;
            public bool opp_disable_taunt_evasion = false;
            public bool self_summon_skill_delay = false;
            public bool opp_disable_haste = false;
            public int opp_summon_weaken = 0;
            public int rew_overkill_pct = 0;
            public bool rew_ignore_dmg_reduce = false;
            public bool ban_self_barriers = false;
            public int opp_barrier_taunt_vuln_pct = 0;
            public int both_hp_escalate_step = 0;
            public int both_overkill_pct = 0;
            public bool both_no_counter = false;
            public bool both_no_reflect = false;
            public int both_mana_bank_cap = 0;
            public int both_execute_below_pct = 0;
            public int both_pain_to_atk_pct = 0;
            public int both_face_recoil_pct = 0;
            public int both_dual_status_boom = 0;
            public int both_sac_hp_cost = 0;
            public int both_death_mana_cap = 0;
            public int both_narrow_lanes = 0;
            public int both_idle_dmg = 0;
            public int both_active3_heal = 0;
        }

        private static readonly Dictionary<int, V2MonsterOps> monsterOpsCache = new Dictionary<int, V2MonsterOps>();
        private static readonly Dictionary<int, V2EvoStagesSpec> evoStagesCache = new Dictionary<int, V2EvoStagesSpec>();
        private static readonly Dictionary<int, V2LeaderOps> leaderOpsCache = new Dictionary<int, V2LeaderOps>();
        private static readonly Dictionary<int, V2CovenantOps> covenantOpsCache = new Dictionary<int, V2CovenantOps>();
        private static readonly Dictionary<int, V2OpItem> spellOpsCache = new Dictionary<int, V2OpItem>();

        /// <summary>
        /// V2 Constitution Rule #16: Strict Integer Rounding for all percentage calculations.
        /// </summary>
        public static int StrictRoundPct(int baseValue, int pct)
        {
            return Mathf.RoundToInt(baseValue * pct / 100f);
        }

        public static V2MonsterOps GetMonsterOps(CardData card)
        {
            if (card == null || string.IsNullOrEmpty(card.v2_ops_json)) return null;
            if (monsterOpsCache.TryGetValue(card.id, out var cached)) return cached;
            try
            {
                var parsed = JsonUtility.FromJson<V2MonsterOps>(card.v2_ops_json);
                monsterOpsCache[card.id] = parsed;
                return parsed;
            }
            catch
            {
                return null;
            }
        }

        public static V2MonsterOps GetMonsterOps(MonsterInstance unit)
        {
            if (unit == null) return null;
            if (unit.evoStageOps != null) return unit.evoStageOps;
            return GetMonsterOps(unit.data);
        }

        public static V2EvoStagesSpec GetEvoStagesSpec(CardData card)
        {
            if (card == null || !card.is_evolving || string.IsNullOrEmpty(card.evo_stages_json)) return null;
            if (evoStagesCache.TryGetValue(card.id, out var cached)) return cached;
            try
            {
                var parsed = JsonUtility.FromJson<V2EvoStagesSpec>(card.evo_stages_json);
                evoStagesCache[card.id] = parsed;
                return parsed;
            }
            catch
            {
                return null;
            }
        }

        public static V2OpItem GetV2ActiveOp(MonsterInstance unit, int skillIndex)
        {
            if (unit == null || unit.data == null || skillIndex < 0) return null;
            var mops = GetMonsterOps(unit);
            if (mops == null || mops.actives == null || skillIndex >= mops.actives.Count) return null;
            var op = mops.actives[skillIndex];
            return (op != null && !string.IsNullOrEmpty(op.kind)) ? op : null;
        }

        public static bool UnitHasPassiveKind(MonsterInstance unit, string kind)
        {
            if (unit == null || unit.data == null || string.IsNullOrEmpty(kind)) return false;
            var mops = GetMonsterOps(unit);
            if (mops == null || mops.passives == null) return false;
            for (int i = 0; i < mops.passives.Count; i++)
            {
                var p = mops.passives[i];
                if (p != null && string.Equals(p.kind, kind, StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        public static int GetUnitPassivePct(MonsterInstance unit, string kind)
        {
            if (unit == null || unit.data == null || string.IsNullOrEmpty(kind)) return 0;
            var mops = GetMonsterOps(unit);
            if (mops == null || mops.passives == null) return 0;
            int total = 0;
            for (int i = 0; i < mops.passives.Count; i++)
            {
                var p = mops.passives[i];
                if (p != null && string.Equals(p.kind, kind, StringComparison.OrdinalIgnoreCase))
                    total += (p.pct > 0 ? p.pct : (p.v1 > 0 ? p.v1 : 50));
            }
            return total;
        }

        private static string UnwrapV2OpsJson(string json, string wrapperKey)
        {
            if (string.IsNullOrEmpty(json) || string.IsNullOrEmpty(wrapperKey)) return json;
            string t = json.Trim();
            string token = "\"" + wrapperKey + "\"";
            if (!t.StartsWith("{") || t.IndexOf(token, StringComparison.Ordinal) < 0) return json;
            int colon = t.IndexOf(':', t.IndexOf(token, StringComparison.Ordinal) + token.Length);
            if (colon < 0) return json;
            int innerStart = t.IndexOf('{', colon);
            int innerEnd = t.LastIndexOf('}');
            if (innerStart < 0 || innerEnd <= innerStart) return json;
            int innerClose = t.LastIndexOf('}', innerEnd - 1);
            if (innerClose > innerStart) return t.Substring(innerStart, innerClose - innerStart + 1);
            return json;
        }

        public static V2LeaderOps GetLeaderOps(CardData card)
        {
            if (card == null || string.IsNullOrEmpty(card.v2_ops_json)) return null;
            if (leaderOpsCache.TryGetValue(card.id, out var cached)) return cached;
            try
            {
                var parsed = JsonUtility.FromJson<V2LeaderOps>(UnwrapV2OpsJson(card.v2_ops_json, "leader_ops"));
                leaderOpsCache[card.id] = parsed;
                return parsed;
            }
            catch
            {
                return null;
            }
        }

        public static V2CovenantOps GetCovenantOps(CardData card)
        {
            if (card == null || string.IsNullOrEmpty(card.v2_ops_json)) return null;
            if (card.id > 0 && covenantOpsCache.TryGetValue(card.id, out var cached)) return cached;
            try
            {
                var parsed = JsonUtility.FromJson<V2CovenantOps>(UnwrapV2OpsJson(card.v2_ops_json, "covenant_ops"));
                if (card.id > 0) covenantOpsCache[card.id] = parsed;
                return parsed;
            }
            catch
            {
                return null;
            }
        }

        private static string NormalizeSpellOpJson(string json)
        {
            if (string.IsNullOrEmpty(json)) return json;
            string s = System.Text.RegularExpressions.Regex.Replace(
                json, @"""leech""\s*:\s*true\b", "\"leech_bool\": true", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            s = System.Text.RegularExpressions.Regex.Replace(
                s, @"""leech""\s*:\s*false\b", "\"leech_bool\": false", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            s = System.Text.RegularExpressions.Regex.Replace(
                s, @"""poison""\s*:\s*true\b", "\"poison_bool\": true", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            s = System.Text.RegularExpressions.Regex.Replace(
                s, @"""poison""\s*:\s*false\b", "\"poison_bool\": false", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            return s;
        }

        public static V2OpItem GetSpellOps(CardData card)
        {
            if (card == null || string.IsNullOrEmpty(card.v2_ops_json)) return null;
            if (spellOpsCache.TryGetValue(card.id, out var cached)) return cached;
            try
            {
                var parsed = JsonUtility.FromJson<V2OpItem>(NormalizeSpellOpJson(UnwrapV2OpsJson(card.v2_ops_json, "spell_ops")));
                spellOpsCache[card.id] = parsed;
                return parsed;
            }
            catch
            {
                return null;
            }
        }

        public static int GetCurrentFullRound(int currentTurn = -1)
        {
            int rawTurn = currentTurn > 0 ? currentTurn : (GameManager.Instance != null ? GameManager.Instance.currentTurn : 1);
            return Mathf.Max(1, (rawTurn + 1) / 2);
        }

        public static bool IsLeaderActiveForPlayer(PlayerState p)
        {
            if (p == null || p.activeLeader == null || p.leaderExorcised || p.leaderMutedTurns > 0) return false;
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.mute_own_leader) return false;
                if (cov != null && cov.delay_leader_turn5 && GetCurrentFullRound() < 5)
                    return false;
            }
            return true;
        }

        public static bool IsCovenantActiveForPlayer(PlayerState p)
        {
            return p != null && p.activeCovenant != null && !p.covenantDestroyed && p.covenantMutedTurns <= 0;
        }

        public static int GetWorldCovenantSum(Func<V2CovenantOps, int> selector)
        {
            if (selector == null || GameManager.Instance == null) return 0;
            int sum = 0;
            PlayerState[] both = { GameManager.Instance.humanPlayer, GameManager.Instance.aiPlayer };
            for (int i = 0; i < both.Length; i++)
            {
                if (IsCovenantActiveForPlayer(both[i]))
                {
                    var cov = GetCovenantOps(both[i].activeCovenant);
                    if (cov != null) sum += selector(cov);
                }
            }
            return sum;
        }

        public static bool HasWorldCovenantFlag(Func<V2CovenantOps, bool> selector)
        {
            if (selector == null || GameManager.Instance == null) return false;
            PlayerState[] both = { GameManager.Instance.humanPlayer, GameManager.Instance.aiPlayer };
            for (int i = 0; i < both.Length; i++)
            {
                if (IsCovenantActiveForPlayer(both[i]))
                {
                    var cov = GetCovenantOps(both[i].activeCovenant);
                    if (cov != null && selector(cov)) return true;
                }
            }
            return false;
        }

        public static int GetWorldSpellPowerBonus()
        {
            return GetWorldCovenantSum(c => c.both_spell_power);
        }

        public static bool HasFreezeMaxManaRamp(PlayerState owner)
        {
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.freeze_max_mana_ramp) return true;
            }
            return false;
        }

        public static int GetWorldCombatDmgReduce()
        {
            return GetWorldCovenantSum(c => c.both_combat_dmg_reduce);
        }

        public static float GetCovenantEvasionChance(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.rew_evasion > 0) return Mathf.Clamp01(cov.rew_evasion / 100f);
            }
            return 0f;
        }

        public static void OnMonsterDiedWorldCovenant(PlayerState deadOwner, MonsterInstance deadM)
        {
            if (deadOwner == null || deadM == null || deadM.IsSpy) return;
            int deathFace = GetWorldCovenantSum(c => c.both_death_face_dmg);
            if (deathFace > 0)
            {
                deadOwner.TakeLeaderDamage(deathFace);
                BattleUIManager.Instance?.LogCombatMessage($"💥 World Covenant dealt {deathFace} Commander damage to [{deadOwner.playerName}] on monster death!");
            }
            int deathManaCap = GetWorldCovenantSum(c => c.both_death_mana_cap);
            if (deathManaCap > 0)
            {
                deadOwner.covDeathManaNext = Mathf.Min(deathManaCap, deadOwner.covDeathManaNext + 1);
            }
        }

        public static bool IsEnemyTauntEvasionDisabled(PlayerState attacker)
        {
            if (attacker != null && attacker.ignoreOppRefEvRound == GetCurrentFullRound()) return true;
            if (IsCovenantActiveForPlayer(attacker))
            {
                var cov = GetCovenantOps(attacker.activeCovenant);
                if (cov != null && cov.opp_disable_taunt_evasion) return true;
            }
            return false;
        }

        public static bool HasBoard4PlusIgnoreTaunt(PlayerState attacker)
        {
            if (attacker != null && IsCovenantActiveForPlayer(attacker))
            {
                var cov = GetCovenantOps(attacker.activeCovenant);
                if (cov != null && cov.cov_4plus_board_ignore_taunt && CountAliveBoardMonsters(attacker) >= 4)
                    return true;
            }
            return false;
        }

        public static bool HasSelfSummonSkillDelay(PlayerState owner)
        {
            if (IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.self_summon_skill_delay) return true;
            }
            return false;
        }

        public static int GetCovenantSpellVulnPct(PlayerState caster)
        {
            if (IsCovenantActiveForPlayer(caster))
            {
                var cov = GetCovenantOps(caster.activeCovenant);
                if (cov != null && cov.opp_spell_vuln_pct > 0) return cov.opp_spell_vuln_pct;
            }
            return 0;
        }

        public static int GetCovenantBarrierTauntVulnPct(PlayerState attacker)
        {
            if (IsCovenantActiveForPlayer(attacker))
            {
                var cov = GetCovenantOps(attacker.activeCovenant);
                if (cov != null && cov.opp_barrier_taunt_vuln_pct > 0) return cov.opp_barrier_taunt_vuln_pct;
            }
            return 0;
        }

        public static bool DoesCovenantIgnoreDmgReduce(PlayerState attacker)
        {
            if (IsCovenantActiveForPlayer(attacker))
            {
                var cov = GetCovenantOps(attacker.activeCovenant);
                if (cov != null && (cov.rew_ignore_dmg_reduce || cov.cov_pierce_reduce_evasion)) return true;
            }
            return false;
        }

        public static int GetTotalOverkillPct(PlayerState attacker)
        {
            int tot = GetWorldCovenantSum(c => c.both_overkill_pct);
            if (IsCovenantActiveForPlayer(attacker))
            {
                var cov = GetCovenantOps(attacker.activeCovenant);
                if (cov != null && cov.rew_overkill_pct > 0) tot += cov.rew_overkill_pct;
                if (cov != null && cov.cov_overkill_to_opp_leader) tot += 100;
            }
            return Mathf.Clamp(tot, 0, 100);
        }

        public static void CheckDualStatusDetonationOnBoard(PlayerState owner, PlayerState opponent)
        {
            if (owner == null || owner.slots == null) return;
            int boom = GetWorldCovenantSum(c => c.both_dual_status_boom);
            if (boom <= 0) return;
            foreach (var s in owner.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                var m = s.currentMonster;
                int ail = (m.burnDmg > 0 ? 1 : 0) + (m.poisonDmg > 0 ? 1 : 0) + (m.bleedDmg > 0 ? 1 : 0)
                    + (m.frozenTurns > 0 ? 1 : 0) + (m.silencedTurns > 0 ? 1 : 0)
                    + (m.rootedTurns > 0 ? 1 : 0) + ((m.weakenedTurns > 0 || m.weakenedAtkFlat > 0) ? 1 : 0);
                if (ail >= 2)
                {
                    m.burnDmg = 0; m.poisonDmg = 0; m.bleedDmg = 0;
                    m.frozenTurns = 0; m.silencedTurns = 0; m.rootedTurns = 0;
                    m.weakenedTurns = 0; m.weakenedAtkFlat = 0;
                    m.TakeDamage(boom);
                    BattleUIManager.Instance?.LogCombatMessage($"💥 Status Detonation Covenant exploded on [{m.DisplayName}] for {boom} damage!");
                    if (!m.IsAlive) HandleSpellMonsterDeath(owner, opponent, s);
                }
            }
        }

        public static void OnActiveSkillUsedWorldCovenant(PlayerState player, PlayerState opponent)
        {
            if (player == null) return;
            int skDmg = GetWorldCovenantSum(c => c.both_skill_self_dmg);
            if (IsCovenantActiveForPlayer(opponent))
            {
                var ocov = GetCovenantOps(opponent.activeCovenant);
                if (ocov != null && ocov.opp_skill_self_dmg > 0) skDmg += ocov.opp_skill_self_dmg;
            }
            if (skDmg > 0)
            {
                player.TakeLeaderDamage(skDmg);
                BattleUIManager.Instance?.LogCombatMessage($"⚡ Covenant skill tax dealt {skDmg} Commander damage to [{player.playerName}]!");
            }
        }

        public static void OnSpellCastWorldCovenant(PlayerState caster, PlayerState target)
        {
            if (target == null || !IsCovenantActiveForPlayer(target)) return;
            var ocov = GetCovenantOps(target.activeCovenant);
            if (ocov != null && ocov.opp_spell_heal_you > 0)
            {
                target.HealLeader(ocov.opp_spell_heal_you, caster);
                BattleUIManager.Instance?.LogCombatMessage($"✨ Covenant [{target.activeCovenant.name}] healed [{target.playerName}] for +{ocov.opp_spell_heal_you} HP on enemy Spell!");
            }
            if (ocov != null && ocov.cov_opp_spell_bank_mana > 0)
            {
                target.covManaBankNext += ocov.cov_opp_spell_bank_mana;
            }
        }

        public static bool DoesUnitMatchOwnerLeader(MonsterInstance unit, PlayerState owner)
        {
            if (unit == null || unit.data == null || !IsLeaderActiveForPlayer(owner)) return false;
            if (unit.IsBarrier) return false;
            if (unit.HasPassiveSubstr("Chameleon") != null) return true;
            return !string.IsNullOrEmpty(owner.activeLeader.tribe) &&
                   string.Equals(unit.data.tribe, owner.activeLeader.tribe, StringComparison.OrdinalIgnoreCase);
        }

        public static bool DoesUnitMatchOwnerSubFaction(MonsterInstance unit, PlayerState owner)
        {
            if (!DoesUnitMatchOwnerLeader(unit, owner)) return false;
            var lops = GetLeaderOps(owner.activeLeader);
            int sfId = lops != null ? lops.subfaction_id : 0;
            if (sfId <= 0 && owner.activeLeader != null) sfId = owner.activeLeader.visualFamilyId;
            return sfId > 0 && unit.data != null && unit.data.visualFamilyId == sfId;
        }

        /// <summary>
        /// Returns true ONLY when the equipped Leader is not muted/exorcised AND currently has an active battlefield role.
        /// For #58 (outnumber_opp_first_monster_tax), glows ONLY while owner has a Hybrid AND outnumbers enemy board monsters!
        /// </summary>
        public static bool IsLeaderEffectCurrentlyActive(PlayerState owner)
        {
            if (!IsLeaderActiveForPlayer(owner)) return false;
            var lops = GetLeaderOps(owner.activeLeader);
            if (lops != null && lops.tribe_passive != null)
            {
                string tk = lops.tribe_passive.kind ?? "";
                if (tk == "turn_start_heal_leader") return true;
                if (tk == "outnumber_opp_first_monster_tax")
                {
                    var gm = GameManager.Instance;
                    var opp = (gm != null) ? (owner == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
                    return HasMatchingTribeAlly(owner) && opp != null && CountAliveBoardMonsters(owner) > CountAliveBoardMonsters(opp);
                }
            }
            return HasMatchingTribeAlly(owner);
        }

        public static int GetPlayerManaCap(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.max_mana_self > 0 && cov.max_mana_self < 10)
                    return cov.max_mana_self;
            }
            return 999; // Unbounded Aether (no global cap!)
        }

        public static bool IsSelfHealBanned(PlayerState p)
        {
            if (HasWorldCovenantFlag(c => c.both_no_heal)) return true;
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.ban_self_heal) return true;
            }
            return false;
        }

        public static bool IsExtraDrawBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.ban_self_extra_draw) return true;
            }
            return false;
        }

        public static bool IsSelfDotsBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.ban_self_dots) return true;
            }
            return false;
        }

        public static bool IsSelfReviveBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.ban_self_revive) return true;
            }
            return false;
        }

        public static int GetCovenantIncomingReduction(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.rew_dmg_reduce > 0) return cov.rew_dmg_reduce;
            }
            return 0;
        }

        public static int GetCovenantReviveDiscount(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.rew_revive_disc > 0) return cov.rew_revive_disc;
            }
            return 0;
        }

        public static bool IsFaceAttackBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && (cov.ban_face_attack || (cov.ban_face_attack_lt3_board > 0 && CountAliveBoardMonsters(p) < cov.ban_face_attack_lt3_board)))
                    return true;
            }
            return false;
        }

        public static bool IsUnitBounceImmune(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null) return false;
            if (u.IsBarrier && IsCovenantActiveForPlayer(owner))
            {
                var covB = GetCovenantOps(owner.activeCovenant);
                if (covB != null && covB.cov_barriers_immune_silence_bounce) return true;
            }
            if (IsLeaderActiveForPlayer(owner) && DoesUnitMatchOwnerLeader(u, owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_anchor_immune_bounce")
                    return true;
            }
            return false;
        }

        public static bool IsUnitBarrierSilenceImmune(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null || !u.IsBarrier) return false;
            if (IsCovenantActiveForPlayer(owner))
            {
                var covB = GetCovenantOps(owner.activeCovenant);
                if (covB != null && covB.cov_barriers_immune_silence_bounce) return true;
            }
            return false;
        }

        public static bool IsUnitAoeImmuneByCovenant(PlayerState owner)
        {
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var covA = GetCovenantOps(owner.activeCovenant);
                if (covA != null && covA.cov_4plus_board_aoe_immune && CountAliveBoardMonsters(owner) >= 4)
                    return true;
            }
            return false;
        }

        public static bool IsUnitDotUncleansableByEnemyCovenant(MonsterInstance u)
        {
            if (u == null || GameManager.Instance == null) return false;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out _, out PlayerState uOpp, out _)) return false;
            if (uOpp != null && IsCovenantActiveForPlayer(uOpp))
            {
                var ocov = GetCovenantOps(uOpp.activeCovenant);
                if (ocov != null && ocov.cov_dot_uncleanse_double_tick) return true;
            }
            return false;
        }

        public static bool IsSelfTauntStealthBanned(PlayerState owner)
        {
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.ban_self_taunt_stealth) return true;
            }
            return false;
        }

        public static bool IsSelfSacrificeBanned(PlayerState owner)
        {
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.ban_self_sacrifice) return true;
            }
            return false;
        }

        public static bool IsSelfEnvironmentBanned(PlayerState owner)
        {
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.ban_self_environments) return true;
            }
            return false;
        }

        public static void OnEnemyDotTickCovenantHooks(PlayerState victimOwner, MonsterInstance victim, int dotDmg)
        {
            if (victimOwner == null || victim == null || GameManager.Instance == null) return;
            var opp = (victimOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
            if (opp == null || !IsCovenantActiveForPlayer(opp)) return;
            var ocov = GetCovenantOps(opp.activeCovenant);
            if (ocov == null) return;
            if (dotDmg > 0 && ocov.cov_dot_50pct_to_opp_leader > 0)
            {
                int leak = Mathf.Max(1, StrictRoundPct(dotDmg, ocov.cov_dot_50pct_to_opp_leader));
                victimOwner.TakeLeaderDamage(leak);
            }
            if (victim.IsAlive && victim.poisonDmg > 0 && victim.bleedDmg > 0 && ocov.cov_poison_bleed_combo_exec_20 > 0)
            {
                victim.currentDef = 0;
                victimOwner.TakeLeaderDamage(ocov.cov_poison_bleed_combo_exec_20);
            }
        }

        public static bool IsFaceSpellBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.ban_face_spell) return true;
            }
            return false;
        }

        public static bool IsNormalAttackBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && (cov.ban_normal_attack || (cov.skip_every_3rd && GetCurrentFullRound() % 3 == 0) || (cov.ban_attack_if_no_skill_turn && p.leaderAllSkillsTurn <= 0)))
                    return true;
            }
            return false;
        }

        public static bool IsSkillAbove1ManaBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && (cov.ban_skill_gt1 || cov.ban_self_active_skills)) return true;
            }
            return false;
        }

        public static bool IsAllActiveSkillsBanned(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && (cov.ban_self_active_skills || (cov.max_1_skill_per_turn > 0 && p.leaderAllSkillsTurn >= cov.max_1_skill_per_turn))) return true;
            }
            return false;
        }

        public static bool IsSingleAttackerTurn(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.single_attacker_turn) return true;
            }
            return false;
        }

        public static int GetSelfHpOnAttack(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.self_hp_on_attack > 0) return cov.self_hp_on_attack;
            }
            return 0;
        }

        public static int GetMaxBoardSlots(PlayerState p)
        {
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null && cov.max_board_self > 0 && cov.max_board_self < 6)
                    return Mathf.Clamp(cov.max_board_self, 1, 6);
            }
            return 6;
        }

        public static int CountAliveBoardMonsters(PlayerState p)
        {
            if (p == null || p.slots == null) return 0;
            int occ = 0;
            foreach (var s in p.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                    occ++;
            }
            return occ;
        }

        public static bool CanAddMonsterToBoard(PlayerState p)
        {
            return CountAliveBoardMonsters(p) < GetMaxBoardSlots(p) && FindFirstEmptySlot(p) != null;
        }

        public static BoardSlot FindEmptySlotRespectingCap(PlayerState p)
        {
            if (CountAliveBoardMonsters(p) >= GetMaxBoardSlots(p)) return null;
            return FindFirstEmptySlot(p);
        }

        public static bool IsMonsterTaunt(MonsterInstance m)
        {
            if (m == null || !m.IsAlive || m.data == null) return false;
            if (GameManager.Instance != null && CommanderSpiritEffects.TryResolveOwner(m, out PlayerState tOwner, out _, out _) && IsSelfTauntStealthBanned(tOwner))
                return false;
            if (m.covTauntApplied || m.tauntGranted) return true;
            if (m.silencedTurns > 0) return false;
            return UnitHasPassiveKind(m, "taunt")
                || UnitHasPassiveKind(m, "taunt_reflect_pct")
                || UnitHasPassiveKind(m, "taunt_evasion")
                || m.HasPassiveSubstr("Taunt") != null;
        }

        public static int FindBestTauntSlot(PlayerState defender, int preferredLane)
        {
            if (defender == null || defender.slots == null) return -1;
            if (preferredLane >= 0 && preferredLane < defender.slots.Length)
            {
                var opp = defender.slots[preferredLane];
                if (opp != null && opp.IsOccupied && IsMonsterTaunt(opp.currentMonster))
                    return preferredLane;
            }
            int bestIdx = -1;
            int bestDist = int.MaxValue;
            for (int i = 0; i < defender.slots.Length; i++)
            {
                var s = defender.slots[i];
                if (s == null || !s.IsOccupied || !IsMonsterTaunt(s.currentMonster)) continue;
                int dist = Mathf.Abs(i - preferredLane);
                if (dist < bestDist)
                {
                    bestDist = dist;
                    bestIdx = i;
                }
            }
            return bestIdx;
        }

        public static int GetUnitCovenantDefCap(MonsterInstance unit)
        {
            if (unit == null) return 0;
            if (!CommanderSpiritEffects.TryResolveOwner(unit, out PlayerState owner, out _, out _))
                return 0;
            if (IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null && cov.self_def_cap > 0) return cov.self_def_cap;
            }
            return 0;
        }

        public static bool CanPlayerPlayAnyCard(PlayerState p, out string reason)
        {
            reason = string.Empty;
            if (p == null) return false;
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null)
                {
                    if (cov.skip_every_3rd && GetCurrentFullRound() % 3 == 0)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids playing cards on every 3rd turn!";
                        return false;
                    }
                    if (cov.max_plays_turn > 0 && cov.max_plays_turn < 99 && p.cardsPlayedThisTurn >= cov.max_plays_turn)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] limits you to {cov.max_plays_turn} card play(s) per turn!";
                        return false;
                    }
                }
            }
            return true;
        }

        public static bool HasMatchingTribeAlly(PlayerState owner)
        {
            if (!IsLeaderActiveForPlayer(owner) || owner.slots == null) return false;
            foreach (var s in owner.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                    DoesUnitMatchOwnerLeader(s.currentMonster, owner))
                {
                    return true;
                }
            }
            return false;
        }

        public static void SyncLeaderDefAura(PlayerState player)
        {
            if (player == null || player.slots == null) return;
            int targetDef = 0;
            if (IsLeaderActiveForPlayer(player))
            {
                var lops = GetLeaderOps(player.activeLeader);
                if (lops != null && lops.aura_def > 0) targetDef = lops.aura_def;
            }
            foreach (var s in player.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                var m = s.currentMonster;
                int want = (targetDef > 0 && DoesUnitMatchOwnerLeader(m, player)) ? targetDef : 0;
                int diff = want - m.leaderDefApplied;
                if (diff > 0)
                {
                    m.baseDef += diff;
                    m.currentDef += diff;
                    m.leaderDefApplied = want;
                }
                else if (diff < 0)
                {
                    m.baseDef = Mathf.Max(1, m.baseDef + diff);
                    m.currentDef = Mathf.Max(1, Mathf.Min(m.currentDef, m.baseDef + m.permBonusDef));
                    m.leaderDefApplied = want;
                }
            }
        }

        public static int GetUnitPiercePct(MonsterInstance unit, PlayerState owner = null)
        {
            if (unit == null || unit.data == null) return 0;
            int best = 0;
            if (unit.silencedTurns <= 0)
            {
                var mops = GetMonsterOps(unit);
                if (mops != null && mops.passives != null)
                {
                    for (int i = 0; i < mops.passives.Count; i++)
                    {
                        var p = mops.passives[i];
                        if (p == null) continue;
                        if (string.Equals(p.kind, "pierce", StringComparison.OrdinalIgnoreCase) ||
                            string.Equals(p.kind, "bypass", StringComparison.OrdinalIgnoreCase))
                        {
                            int pct = p.pct > 0 ? p.pct : (p.v1 > 0 ? p.v1 : 25);
                            if (pct > best) best = pct;
                        }
                    }
                }
            }
            if (unit.bonusPiercePct > 0)
                best += unit.bonusPiercePct;
            if (owner != null && DoesUnitMatchOwnerLeader(unit, owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null && lops.aura_pierce_pct > 0)
                    best += lops.aura_pierce_pct;
            }
            return Mathf.Clamp(best, 0, 100);
        }

        public static int GetCardCostDelta(PlayerState p, CardData card)
        {
            if (p == null || card == null) return 0;
            int delta = 0;
            // Electric Arena: Electric Monsters in hand cost -1/-2/-3 less Mana (minimum 0 Mana, never negative!)
            var activeEnv = GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null;
            if (activeEnv != null && activeEnv.level > 0 &&
                card.cardType == CardType.Monster &&
                EnvironmentCardData.AreSameElement(activeEnv.element, "Electric") &&
                EnvironmentCardData.AreSameElement(card.element, "Electric"))
            {
                int lvlIdx = Mathf.Clamp(activeEnv.level - 1, 0, 2);
                delta -= new[] { 1, 2, 3 }[lvlIdx];
            }
            // V4.3 Leader Pure-Positive Tribal Card Cost Discounts
            if (IsLeaderActiveForPlayer(p))
            {
                var lopsC = GetLeaderOps(p.activeLeader);
                if (lopsC != null)
                {
                    if (card.cardType == CardType.Monster && !card.is_barrier && p.leaderTribeSummonsTurn == 0)
                    {
                        int tDisc = lopsC.aura_tribe_cost_disc;
                        if (lopsC.tribe_passive != null && lopsC.tribe_passive.kind == "first_tribe_summon_disc")
                            tDisc += (lopsC.tribe_passive.v1 > 0 ? lopsC.tribe_passive.v1 : 1);
                        if (tDisc > 0)
                        {
                            bool matchesTribe = (!string.IsNullOrEmpty(p.activeLeader.tribe) &&
                                                 string.Equals(card.tribe, p.activeLeader.tribe, StringComparison.OrdinalIgnoreCase))
                                                || (GetMonsterOps(card)?.passives?.Exists(pa => pa != null && pa.kind == "chameleon") ?? false);
                            if (matchesTribe && card.cost >= 1)
                                delta -= Mathf.Min(card.cost - 1, tDisc);
                        }
                    }
                    else if (card.cardType == CardType.Spell && !p.leaderSpellDiscUsedTurn && lopsC.aura_spell_disc > 0 && HasMatchingTribeAlly(p))
                    {
                        delta -= lopsC.aura_spell_disc;
                    }
                    if (card.cardType == CardType.Spell && p.spellsPlayedThisTurn == 0 &&
                        lopsC.sf_passive != null && lopsC.sf_passive.kind == "sf_turn_start_3grave_first_spell_disc" &&
                        p.slots != null && p.graveyard != null)
                    {
                        bool hasSf3g = false;
                        foreach (var sl in p.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, p))
                                { hasSf3g = true; break; }
                        if (hasSf3g)
                        {
                            int gMon3 = 0;
                            foreach (var gc in p.graveyard) if (gc != null && gc.cardType == CardType.Monster) gMon3++;
                            if (gMon3 >= (lopsC.sf_passive.v2 > 0 ? lopsC.sf_passive.v2 : 3))
                                delta -= (lopsC.sf_passive.v1 > 0 ? lopsC.sf_passive.v1 : 1);
                        }
                    }
                    if (card.cardType == CardType.Spell && p.spellsPlayedThisTurn == 0 &&
                        lopsC.tribe_passive != null && lopsC.tribe_passive.kind == "first_spell_disc_if_tribe" &&
                        HasMatchingTribeAlly(p))
                    {
                        delta -= (lopsC.tribe_passive.v1 > 0 ? lopsC.tribe_passive.v1 : 1);
                    }
                    if (card.cardType == CardType.Spell && lopsC.tribe_passive != null &&
                        lopsC.tribe_passive.kind == "heavy_spell_4plus_cost_disc" &&
                        card.cost >= (lopsC.tribe_passive.v2 > 0 ? lopsC.tribe_passive.v2 : 4) &&
                        HasMatchingTribeAlly(p))
                    {
                        delta -= (lopsC.tribe_passive.v1 > 0 ? lopsC.tribe_passive.v1 : 1);
                    }
                    if (card.cardType == CardType.Monster && !card.is_barrier && card.cost == 2 &&
                        lopsC.sf_passive != null && lopsC.sf_passive.kind == "sf_t2_cost_1" &&
                        !string.IsNullOrEmpty(p.activeLeader.tribe) &&
                        string.Equals(card.tribe, p.activeLeader.tribe, StringComparison.OrdinalIgnoreCase))
                    {
                        int sfId = lopsC.subfaction_id > 0 ? lopsC.subfaction_id : p.activeLeader.visualFamilyId;
                        if (sfId > 0 && card.visualFamilyId == sfId)
                            delta -= 1;
                    }
                    if (card.cardType == CardType.Monster && p.leaderSfNextSummonDisc > 0)
                        delta -= p.leaderSfNextSummonDisc;
                }
            }
            // V4.5 Opponent Sparta Leader Card Taxes (Golden Middle Rule)
            var gmC = GameManager.Instance;
            var oppC = gmC != null ? (p == gmC.humanPlayer ? gmC.aiPlayer : gmC.humanPlayer) : null;
            if (oppC != null && IsLeaderActiveForPlayer(oppC))
            {
                var olops = GetLeaderOps(oppC.activeLeader);
                if (olops != null)
                {
                    if (card.cardType == CardType.Spell && p.spellsPlayedThisTurn == 0 &&
                        olops.sf_passive != null && olops.sf_passive.kind == "sf_opp_first_spell_tax" && oppC.slots != null)
                    {
                        foreach (var sl in oppC.slots)
                        {
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                DoesUnitMatchOwnerSubFaction(sl.currentMonster, oppC))
                            {
                                delta += (olops.sf_passive.v1 > 0 ? olops.sf_passive.v1 : 1);
                                break;
                            }
                        }
                    }
                    else if (card.cardType == CardType.Monster && p.monstersSummonedThisTurn == 0 &&
                             olops.tribe_passive != null && olops.tribe_passive.kind == "outnumber_opp_first_monster_tax" &&
                             HasMatchingTribeAlly(oppC) && CountAliveBoardMonsters(oppC) > CountAliveBoardMonsters(p))
                    {
                        delta += (olops.tribe_passive.v1 > 0 ? olops.tribe_passive.v1 : 2);
                    }
                }
            }
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null)
                {
                    if (card.cardType == CardType.Monster)
                    {
                        delta += cov.monster_tax_all;
                        if (card.cost >= 5) delta += cov.monster_tax_high;
                    }
                    else if (card.cardType == CardType.Spell)
                    {
                        delta += cov.spell_tax_all;
                        delta -= cov.rew_spell_disc;
                    }
                }
            }
            return delta;
        }

        /// <summary>
        /// Synchronizes continuous Environment DEF auras cleanly across BOTH boards (zero farming exploits!):
        ///   - Light Arena  : +2/+4/+6 DEF for Light monsters ONLY
        ///   - Desert Arena : +2/+4/+6 DEF for Desert monsters ONLY
        /// </summary>
        public static void SyncEnvironmentDefAura()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            var activeEnv = gm.activeEnvironment;
            int lvlIdx = (activeEnv != null && activeEnv.level > 0) ? Mathf.Clamp(activeEnv.level - 1, 0, 2) : 0;
            bool isEarth = activeEnv != null && activeEnv.level > 0 &&
                EnvironmentCardData.AreSameElement(activeEnv.element, "Earth");
            bool isLight = activeEnv != null && activeEnv.level > 0 &&
                EnvironmentCardData.AreSameElement(activeEnv.element, "Light");
            bool isSand = activeEnv != null && activeEnv.level > 0 &&
                EnvironmentCardData.AreSameElement(activeEnv.element, "Sand");
            int defBonus = isEarth ? new[] { 7, 14, 20 }[lvlIdx]
                : (isLight ? new[] { 3, 6, 9 }[lvlIdx]
                : (isSand ? new[] { 4, 8, 12 }[lvlIdx] : 0));

            PlayerState[] both = { gm.humanPlayer, gm.aiPlayer };
            for (int pi = 0; pi < both.Length; pi++)
            {
                var pl = both[pi];
                if (pl == null || pl.slots == null) continue;
                int covCap = 0;
                if (IsCovenantActiveForPlayer(pl))
                {
                    var cov = GetCovenantOps(pl.activeCovenant);
                    if (cov != null && cov.self_def_cap > 0) covCap = cov.self_def_cap;
                }
                for (int sl = 0; sl < pl.slots.Length; sl++)
                {
                    var bs = pl.slots[sl];
                    if (bs == null || !bs.IsOccupied || bs.currentMonster == null || !bs.currentMonster.IsAlive) continue;
                    var u = bs.currentMonster;
                    int want = (defBonus > 0 && u.data != null && EnvironmentCardData.AreSameElement(u.data.element, activeEnv.element))
                        ? defBonus : 0;
                    if (IsLeaderActiveForPlayer(pl) && DoesUnitMatchOwnerLeader(u, pl) && pl.graveyard != null)
                    {
                        var lopsGd = GetLeaderOps(pl.activeLeader);
                        if (lopsGd != null && lopsGd.tribe_passive != null && lopsGd.tribe_passive.kind == "aura_tribe_grave_scale_atk_def")
                        {
                            int gmc = 0;
                            foreach (var gc in pl.graveyard) if (gc != null && gc.cardType == CardType.Monster) gmc++;
                            int capGd = lopsGd.tribe_passive.v2 > 0 ? lopsGd.tribe_passive.v2 : 6;
                            int stepGd = lopsGd.tribe_passive.v1 > 0 ? lopsGd.tribe_passive.v1 : 1;
                            want += Mathf.Min(capGd, (gmc / 2) * stepGd);
                        }
                        if (lopsGd != null && lopsGd.sf_passive != null && DoesUnitMatchOwnerSubFaction(u, pl))
                        {
                            if (lopsGd.sf_passive.kind == "sf_center_3_4_aura_atk_def" && (sl == 2 || sl == 3))
                                want += (lopsGd.sf_passive.v2 > 0 ? lopsGd.sf_passive.v2 : 2);
                            else if (lopsGd.sf_passive.kind == "sf_3plus_abilities_aura_atk_def")
                            {
                                int abCnt = (u.passives != null ? u.passives.Count : 0) + (u.actives != null ? u.actives.Count : 0);
                                if (abCnt >= 3) want += (lopsGd.sf_passive.v2 > 0 ? lopsGd.sf_passive.v2 : 3);
                            }
                        }
                    }
                    int d = want - u.envDefApplied;
                    if (d > 0)
                    {
                        u.baseDef += d;
                        u.currentDef += d;
                        if (covCap > 0)
                        {
                            u.baseDef = Mathf.Min(u.baseDef, covCap);
                            u.currentDef = Mathf.Min(u.currentDef, covCap);
                        }
                        u.envDefApplied = want;
                    }
                    else if (d < 0)
                    {
                        u.baseDef = Mathf.Max(1, u.baseDef + d);
                        u.currentDef = Mathf.Max(1, Mathf.Min(u.currentDef, u.baseDef));
                        u.envDefApplied = want;
                    }
                }
            }
        }

        public static bool CanPlayerSummonMonsterInSlot(PlayerState p, CardData card, int slotIdx, out string reason)
        {
            if (!CanPlayerSummonMonster(p, card, out reason)) return false;
            if (slotIdx < 0 || slotIdx >= 6)
            {
                reason = "Invalid board slot.";
                return false;
            }
            // V4.3 World Narrow Bridge Law (4 lanes = seal 0 & 5; 3 lanes = seal 0, 1, 5)
            int narrow = 6;
            if (GameManager.Instance != null)
            {
                PlayerState[] bothN = { GameManager.Instance.humanPlayer, GameManager.Instance.aiPlayer };
                for (int ni = 0; ni < bothN.Length; ni++)
                {
                    if (IsCovenantActiveForPlayer(bothN[ni]))
                    {
                        var nc = GetCovenantOps(bothN[ni].activeCovenant);
                        if (nc != null && nc.both_narrow_lanes > 0 && nc.both_narrow_lanes < narrow)
                            narrow = nc.both_narrow_lanes;
                    }
                }
            }
            if (narrow == 4 && (slotIdx == 0 || slotIdx == 5))
            {
                reason = "Narrow Bridge Covenant seals outer lanes 1 and 6!";
                return false;
            }
            if (narrow <= 3 && (slotIdx == 0 || slotIdx == 1 || slotIdx == 5))
            {
                reason = "Chokepoint Covenant seals lanes 1, 2, and 6!";
                return false;
            }
            if (!IsCovenantActiveForPlayer(p)) return true;
            var cov = GetCovenantOps(p.activeCovenant);
            if (cov == null) return true;
            if (cov.center_only_summon && slotIdx != 2 && slotIdx != 3)
            {
                reason = $"Covenant [{p.activeCovenant.name}] only allows summoning in Center slots (3 & 4)!";
                return false;
            }
            if (cov.flanks_only_summon && (slotIdx == 2 || slotIdx == 3))
            {
                reason = $"Covenant [{p.activeCovenant.name}] forbids summoning in Center slots (Flanks only)!";
                return false;
            }
            var opp = (GameManager.Instance != null)
                ? ((p == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer)
                : null;
            if (cov.ban_flank_1_6_summon && (slotIdx == 0 || slotIdx == 5))
            {
                reason = $"Covenant [{p.activeCovenant.name}] forbids summoning on outer flank slots 1 and 6!";
                return false;
            }
            if (opp != null && opp.slots != null && p.slots != null)
            {
                if (cov.only_opposing_summon)
                {
                    bool anyOppAvailable = false;
                    for (int i = 0; i < 6 && i < p.slots.Length && i < opp.slots.Length; i++)
                    {
                        if (p.slots[i] != null && !p.slots[i].IsOccupied && !p.IsSlotLocked(i) &&
                            opp.slots[i] != null && opp.slots[i].IsOccupied && opp.slots[i].currentMonster != null && opp.slots[i].currentMonster.IsAlive)
                        {
                            anyOppAvailable = true;
                            break;
                        }
                    }
                    bool thisOpp = slotIdx < opp.slots.Length && opp.slots[slotIdx] != null && opp.slots[slotIdx].IsOccupied &&
                                   opp.slots[slotIdx].currentMonster != null && opp.slots[slotIdx].currentMonster.IsAlive;
                    if (anyOppAvailable && !thisOpp)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] requires summoning opposite an enemy monster when available!";
                        return false;
                    }
                }
                if (cov.only_open_lane_summon)
                {
                    bool anyOpenAvailable = false;
                    for (int i = 0; i < 6 && i < p.slots.Length && i < opp.slots.Length; i++)
                    {
                        bool oppOcc = opp.slots[i] != null && opp.slots[i].IsOccupied && opp.slots[i].currentMonster != null && opp.slots[i].currentMonster.IsAlive;
                        if (p.slots[i] != null && !p.slots[i].IsOccupied && !p.IsSlotLocked(i) && !oppOcc)
                        {
                            anyOpenAvailable = true;
                            break;
                        }
                    }
                    bool thisOppOcc = slotIdx < opp.slots.Length && opp.slots[slotIdx] != null && opp.slots[slotIdx].IsOccupied &&
                                      opp.slots[slotIdx].currentMonster != null && opp.slots[slotIdx].currentMonster.IsAlive;
                    if (anyOpenAvailable && thisOppOcc)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] requires summoning in an open lane when available!";
                        return false;
                    }
                }
            }
            return true;
        }

        public static bool CanPlayerSummonMonster(PlayerState p, CardData card, out string reason)
        {
            reason = string.Empty;
            if (p == null || card == null) return false;
            if (!CanPlayerPlayAnyCard(p, out reason)) return false;
            if (IsCovenantActiveForPlayer(p))
            {
                var cov = GetCovenantOps(p.activeCovenant);
                if (cov != null)
                {
                    if (cov.ban_self_barriers && card.is_barrier)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning Barriers!";
                        return false;
                    }
                    if (cov.ban_hand_monster_ge > 0 && cov.ban_hand_monster_ge < 99 && card.cost >= cov.ban_hand_monster_ge)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning monsters costing {cov.ban_hand_monster_ge}+ Mana!";
                        return false;
                    }
                    if (cov.ban_summon_tier_le > 0 && card.cost <= cov.ban_summon_tier_le)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning Tier 1-{cov.ban_summon_tier_le} monsters!";
                        return false;
                    }
                    if (cov.ban_orig_monster_ge > 0 && !p.copiedHandCards.Contains(card) && card.cost >= cov.ban_orig_monster_ge)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning original Tier {cov.ban_orig_monster_ge}+ monsters!";
                        return false;
                    }
                    if (cov.ban_summon_tier_ge4 > 0 && card.cost >= cov.ban_summon_tier_ge4)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning Tier {cov.ban_summon_tier_ge4}-7 monsters!";
                        return false;
                    }
                    if (cov.ban_all_hand_summons_forever)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning monsters from hand!";
                        return false;
                    }
                    if (cov.max_1_summon_on_spell_turn && p.spellsPlayedThisTurn > 0 && p.monstersSummonedThisTurn >= 1)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] limits summons to 1 on turns you cast a spell!";
                        return false;
                    }
                    if (cov.ban_summon_from_hand_if_board_ge3 > 0 && CountAliveBoardMonsters(p) >= cov.ban_summon_from_hand_if_board_ge3)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] forbids summoning from hand while {cov.ban_summon_from_hand_if_board_ge3}+ allies are on board!";
                        return false;
                    }
                    if (p.monstersSummonedThisTurn >= cov.max_summons_turn)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] limits you to {cov.max_summons_turn} summon(s) per turn!";
                        return false;
                    }
                    int occupied = CountAliveBoardMonsters(p);
                    int maxSlots = GetMaxBoardSlots(p);
                    if (occupied >= maxSlots)
                    {
                        reason = $"Covenant [{p.activeCovenant.name}] caps your board at {maxSlots} occupied slots!";
                        return false;
                    }
                }
            }
            return true;
        }

        public static int GetUnitAuraAndCovenantAtkDelta(MonsterInstance unit, PlayerState owner)
        {
            if (unit == null || owner == null || unit.IsBarrier || unit.IsAtkLocked) return 0;
            int delta = 0;

            // 1. Owner-Only Pure Continuous Tribal Leader ATK Auras (V2.3)
            if (DoesUnitMatchOwnerLeader(unit, owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null)
                {
                    int sign = owner.leaderBetrayedTurns > 0 ? -1 : 1;
                    int slotIdx = unit.currentSlot != null ? unit.currentSlot.slotIndex : -1;
                    int leaderAtk = lops.aura_atk;
                    if (lops.aura_center_atk > 0 && (slotIdx == 2 || slotIdx == 3))
                        leaderAtk += lops.aura_center_atk;
                    if (lops.aura_flank_atk > 0 && (slotIdx == 0 || slotIdx == 1 || slotIdx == 4 || slotIdx == 5))
                        leaderAtk += lops.aura_flank_atk;
                    if (lops.aura_open_lane_atk > 0 && slotIdx >= 0 && slotIdx < 6 && GameManager.Instance != null)
                    {
                        var opp = (owner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                        if (opp != null && opp.slots != null && slotIdx < opp.slots.Length &&
                            (opp.slots[slotIdx] == null || !opp.slots[slotIdx].IsOccupied))
                        {
                            leaderAtk += lops.aura_open_lane_atk;
                        }
                    }
                    if (lops.aura_pack_atk > 0 && owner.slots != null)
                    {
                        int tCnt = 0;
                        foreach (var s in owner.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                                DoesUnitMatchOwnerLeader(s.currentMonster, owner)) tCnt++;
                        if (tCnt > 1) leaderAtk += lops.aura_pack_atk * (tCnt - 1);
                    }
                    if (lops.aura_grave_atk > 0 && owner.graveyard != null && !string.IsNullOrEmpty(owner.activeLeader.tribe))
                    {
                        int gCnt = 0;
                        foreach (var gc in owner.graveyard)
                            if (gc != null && string.Equals(gc.tribe, owner.activeLeader.tribe, StringComparison.OrdinalIgnoreCase)) gCnt++;
                        leaderAtk += Mathf.Min(lops.aura_grave_atk, gCnt * 3);
                    }
                    if (lops.aura_low_hp_atk > 0 && owner.currentHp <= 220)
                        leaderAtk += lops.aura_low_hp_atk;
                    if (lops.aura_high_hp_atk > 0 && owner.currentHp >= 280)
                        leaderAtk += lops.aura_high_hp_atk;
                    if (lops.tribe_passive != null)
                    {
                        if (lops.tribe_passive.kind == "aura_3plus_board_tribe_atk" && CountAliveBoardMonsters(owner) >= 3)
                            leaderAtk += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
                        else if (lops.tribe_passive.kind == "aura_pack_atk_per_other_ally")
                            leaderAtk += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1) * Mathf.Max(0, CountAliveBoardMonsters(owner) - 1);
                        else if (lops.tribe_passive.kind == "aura_tribe_grave_scale_atk_def" && owner.graveyard != null)
                        {
                            int gmcA = 0;
                            foreach (var gc in owner.graveyard) if (gc != null && gc.cardType == CardType.Monster) gmcA++;
                            int capGa = lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 6;
                            int stepGa = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1;
                            leaderAtk += Mathf.Min(capGa, (gmcA / 2) * stepGa);
                        }
                    }
                    if (lops.sf_passive != null && DoesUnitMatchOwnerSubFaction(unit, owner))
                    {
                        if (lops.sf_passive.kind == "sf_flank_1_6_aura_atk" && (slotIdx == 0 || slotIdx == 5))
                            leaderAtk += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3);
                        else if (lops.sf_passive.kind == "sf_center_3_4_aura_atk_def" && (slotIdx == 2 || slotIdx == 3))
                            leaderAtk += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2);
                        else if (lops.sf_passive.kind == "sf_3plus_abilities_aura_atk_def")
                        {
                            int abCntA = (unit.passives != null ? unit.passives.Count : 0) + (unit.actives != null ? unit.actives.Count : 0);
                            if (abCntA >= 3) leaderAtk += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3);
                        }
                        else if (lops.sf_passive.kind == "sf_hand_spells_aura_atk" && owner.hand != null)
                        {
                            int spH = 0;
                            foreach (var hc in owner.hand) if (hc != null && hc.cardType == CardType.Spell) spH++;
                            leaderAtk += Mathf.Min(lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 6, spH * (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2));
                        }
                    }
                    delta += sign * leaderAtk;
                }
            }

            // 2. Right-Wing Altar Covenant ATK Reward & Self-Penalty
            if (IsCovenantActiveForPlayer(owner))
            {
                var cov = GetCovenantOps(owner.activeCovenant);
                if (cov != null)
                {
                    delta += cov.rew_atk;
                    delta -= cov.self_atk_pen;
                    if (cov.rew_stat_pct > 0)
                        delta += StrictRoundPct(unit.baseAtk, cov.rew_stat_pct);
                    if (cov.self_atk_pct_pen > 0)
                        delta -= StrictRoundPct(unit.baseAtk, cov.self_atk_pct_pen);
                }
            }

            // 3. V2.6 Allied Board Continuous ATK Auras (Tribe %, Element %, Adjacent Flat) + V4.2 Team Low-Hand Frenzy Aura
            if (owner.slots != null && unit.data != null)
            {
                if (owner.hand != null && owner.hand.Count <= 3)
                {
                    foreach (var sLf in owner.slots)
                    {
                        if (sLf != null && sLf.IsOccupied && sLf.currentMonster != null && sLf.currentMonster.IsAlive &&
                            sLf.currentMonster.silencedTurns <= 0 && sLf.currentMonster.lowHandFrenzyAtk > 0)
                            delta += sLf.currentMonster.lowHandFrenzyAtk;
                    }
                }
                int mySlot = unit.currentSlot != null ? unit.currentSlot.slotIndex : -1;
                bool unitChameleon = UnitHasPassiveKind(unit, "chameleon");
                foreach (var s in owner.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || s.currentMonster == unit) continue;
                    var au = s.currentMonster;
                    if (!au.IsAlive || au.silencedTurns > 0 || au.data == null) continue;
                    var aMops = GetMonsterOps(au);
                    if (aMops == null || aMops.passives == null) continue;
                    foreach (var ap in aMops.passives)
                    {
                        if (ap == null) continue;
                        if (ap.kind == "aura_tribe_atk_pct")
                        {
                            if (unitChameleon || (!string.IsNullOrEmpty(au.data.tribe) && string.Equals(au.data.tribe, unit.data.tribe, StringComparison.OrdinalIgnoreCase)))
                            {
                                int pctVal = ap.pct > 0 ? ap.pct : (ap.v1 > 0 ? ap.v1 : 15);
                                delta += Mathf.Max(1, StrictRoundPct(unit.baseAtk, pctVal));
                            }
                        }
                        else if (ap.kind == "aura_elem_atk_pct")
                        {
                            if (!string.IsNullOrEmpty(au.data.element) && EnvironmentCardData.AreSameElement(au.data.element, unit.data.element))
                            {
                                int pctVal = ap.pct > 0 ? ap.pct : (ap.v1 > 0 ? ap.v1 : 15);
                                delta += Mathf.Max(1, StrictRoundPct(unit.baseAtk, pctVal));
                            }
                        }
                        else if (ap.kind == "aura_adj_atk")
                        {
                            if (mySlot >= 0 && Mathf.Abs(s.slotIndex - mySlot) == 1)
                            {
                                delta += Mathf.Max(1, ap.v1 > 0 ? ap.v1 : 3);
                            }
                        }
                    }
                }
            }

            return delta;
        }

        public static void ApplyV2OnMonsterSummoned(PlayerState player, PlayerState opponent, int slotIdx, MonsterInstance instance)
        {
            if (player == null || instance == null || instance.data == null) return;

            // #39 Slot Trap trigger: if an armed trap was waiting on this empty slot, snap shut & deal trap damage!
            if (player.slotTraps != null && slotIdx >= 0 && slotIdx < player.slotTraps.Length && player.slotTraps[slotIdx] > 0)
            {
                int trapDmg = player.slotTraps[slotIdx];
                player.slotTraps[slotIdx] = 0;
                bool isHumanSlot = (GameManager.Instance != null && player == GameManager.Instance.humanPlayer);
                var sv = BattleUIManager.Instance != null ? BattleUIManager.Instance.GetSlotView(slotIdx, isHumanSlot) : null;
                if (sv != null) sv.PlaySlotTrapTriggerBurst();
                MonsterCardGame.Audio.SoundManager.Instance?.PlayCardHit();
                instance.TakeDamage(trapDmg);
                if (BattleUIManager.Instance != null && sv != null)
                {
                    BattleUIManager.Instance.SpawnDamageNumber(sv.transform.position, trapDmg, false);
                    BattleUIManager.Instance.LogCombatMessage($"🪤 Slot Trap snapped on [{instance.DisplayName}] for -{trapDmg} DEF!");
                }
                if (!instance.IsAlive && player.slots != null && slotIdx < player.slots.Length && player.slots[slotIdx] != null)
                {
                    player.slots[slotIdx].ClearSlot();
                    if (instance.data.id < 9000) player.graveyard.Add(instance.data);
                    BattleUIManager.Instance?.PlayMonsterDeathEffect(player, slotIdx, instance);
                    return;
                }
            }
            // V4.2 copy_discount_aura: first ally summoned each turn gains +v1/+v2 & +1 temp mana (100% parity with Python!)
            if (!player.copyDiscUsedTurn && instance.spyParasiteDmg <= 0 && player.slots != null)
            {
                foreach (var sCd in player.slots)
                {
                    if (sCd != null && sCd.IsOccupied && sCd.currentMonster != null && sCd.currentMonster != instance &&
                        sCd.currentMonster.IsAlive && sCd.currentMonster.silencedTurns <= 0 &&
                        (sCd.currentMonster.copyDiscAtk > 0 || sCd.currentMonster.copyDiscDef > 0))
                    {
                        instance.ApplyPermBuff(sCd.currentMonster.copyDiscAtk, sCd.currentMonster.copyDiscDef);
                        player.currentMana += 1;
                        player.copyDiscUsedTurn = true;
                        break;
                    }
                }
            }

            // 0. Barrier Summon DEF Aura (#37 Warriors Leader: Barriers gain +4 permanent DEF when summoned)
            if (IsLeaderActiveForPlayer(player) && player.slots != null)
            {
                var lopsS0 = GetLeaderOps(player.activeLeader);
                if (lopsS0 != null && lopsS0.sf_passive != null && lopsS0.sf_passive.kind == "sf_on_ally_summon_buff_adj")
                {
                    bool hasSfAdj = false;
                    foreach (var sA in player.slots)
                        if (sA != null && sA.IsOccupied && sA.currentMonster != null && sA.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sA.currentMonster, player))
                            { hasSfAdj = true; break; }
                    if (hasSfAdj)
                    {
                        int ba = lopsS0.sf_passive.v1 > 0 ? lopsS0.sf_passive.v1 : 1;
                        int bd = lopsS0.sf_passive.v2 > 0 ? lopsS0.sf_passive.v2 : 2;
                        foreach (int ai in new[] { slotIdx - 1, slotIdx + 1 })
                        {
                            if (ai >= 0 && ai < player.slots.Length && player.slots[ai] != null && player.slots[ai].IsOccupied &&
                                player.slots[ai].currentMonster != null && player.slots[ai].currentMonster != instance && player.slots[ai].currentMonster.IsAlive)
                                player.slots[ai].currentMonster.ApplyPermBuff(ba, bd);
                        }
                    }
                }
            }
            if (instance.IsBarrier && IsLeaderActiveForPlayer(player) && HasMatchingTribeAlly(player))
            {
                var lopsBar = GetLeaderOps(player.activeLeader);
                if (lopsBar != null && lopsBar.tribe_passive != null && lopsBar.tribe_passive.kind == "aura_barrier_summon_perm_def")
                    instance.AddBonusDef(lopsBar.tribe_passive.v1 > 0 ? lopsBar.tribe_passive.v1 : 4);
            }

            // 1. Leader Owner-Only Pure Continuous DEF Aura & Tribal Summon Triggers
            if (DoesUnitMatchOwnerLeader(instance, player))
            {
                var lops = GetLeaderOps(player.activeLeader);
                if (lops != null)
                {
                    if (lops.aura_def > 0)
                    {
                        instance.baseDef += lops.aura_def;
                        instance.currentDef += lops.aura_def;
                        instance.leaderDefApplied = lops.aura_def;
                    }
                    player.leaderTribeSummonsTurn++;
                    bool canLDraw = !IsExtraDrawBanned(player) && player.denyDrawSacTurns <= 0;
                    if (player.leaderTribeSummonsTurn == 1)
                    {
                        if (lops.aura_tribe_summon_draw > 0 && canLDraw)
                            player.DrawCard();
                        if (lops.aura_tribe_summon_mana > 0)
                            player.currentMana += lops.aura_tribe_summon_mana;
                    }
                    else if (player.leaderTribeSummonsTurn == 2)
                    {
                        if (lops.aura_tribe_2nd_draw_mana > 0)
                        {
                            player.currentMana += lops.aura_tribe_2nd_draw_mana;
                            if (canLDraw) player.DrawCard();
                        }
                    }
                    if (!player.leaderHeavyManaTurn && instance.data.cost >= 5 && lops.aura_heavy_tribe_mana > 0)
                    {
                        player.leaderHeavyManaTurn = true;
                        player.currentMana += lops.aura_heavy_tribe_mana;
                    }
                    // V4.5 Dual-Passive Leader System — On Summon
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "summon_heal_leader_and_weakest")
                    {
                        player.HealLeader(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 8, opponent);
                        MonsterInstance weakest = null;
                        if (player.slots != null)
                        {
                            foreach (var sl in player.slots)
                            {
                                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                    sl.currentMonster.currentDef < sl.currentMonster.baseDef)
                                {
                                    if (weakest == null || sl.currentMonster.currentDef < weakest.currentDef)
                                        weakest = sl.currentMonster;
                                }
                            }
                        }
                        if (weakest != null)
                            weakest.HealDefense(lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 4);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_summon_perm_def")
                    {
                        instance.AddBonusDef(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "first_tribe_summon_stealth_1t" &&
                             player.leaderTribeSummonsTurn == 1 && !IsMonsterTaunt(instance))
                    {
                        instance.stealthGranted = true;
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "summon_steal_or_copy_opp_hand_2t" &&
                             opponent != null && opponent.hand != null && opponent.hand.Count > 0 &&
                             player.hand != null && player.hand.Count < player.maxHandSize)
                    {
                        int curRhs = GetCurrentFullRound();
                        if ((curRhs - player.leaderHandStealTurn) >= 2)
                        {
                            player.leaderHandStealTurn = curRhs;
                            int rIdx = UnityEngine.Random.Range(0, opponent.hand.Count);
                            int minHand = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 4;
                            CardData chosen = opponent.hand[rIdx];
                            if (opponent.hand.Count >= minHand)
                                opponent.hand.RemoveAt(rIdx);
                            if (chosen != null)
                            {
                                player.AddCardToHandWithBurnLimit(chosen);
                                player.copiedHandCards.Add(chosen);
                            }
                        }
                    }
                    if (lops.sf_passive != null && DoesUnitMatchOwnerSubFaction(instance, player))
                    {
                        if (lops.sf_passive.kind == "sf_grant_taunt_if_no_stealth" && !instance.IsStealthed)
                            instance.tauntGranted = true;
                        else if (lops.sf_passive.kind == "sf_first_summon_ability_immune_1t" && !player.leaderHeavyManaTurn)
                            instance.abilityImmuneTurns = Mathf.Max(instance.abilityImmuneTurns, lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                        else if (lops.sf_passive.kind == "sf_summon_copy_opp_deck_once" && opponent != null && opponent.deck != null && opponent.deck.Count > 0 &&
                                 player.hand != null && player.hand.Count < player.maxHandSize)
                        {
                            int curRcd = GetCurrentFullRound();
                            if (player.leaderSfCopyDeckTurn != curRcd)
                            {
                                player.leaderSfCopyDeckTurn = curRcd;
                                var cDeck = opponent.deck[UnityEngine.Random.Range(0, opponent.deck.Count)];
                                if (cDeck != null)
                                {
                                    player.AddCardToHandWithBurnLimit(cDeck);
                                    player.copiedHandCards.Add(cDeck);
                                }
                            }
                        }
                        else if (lops.sf_passive.kind == "sf_first_summon_haste")
                        {
                            int curRh = GetCurrentFullRound();
                            if (player.leaderSfHasteTurn != curRh && !instance.IsBarrier)
                            {
                                player.leaderSfHasteTurn = curRh;
                                instance.hasHaste = true;
                                instance.canAttack = true;
                                instance.summonedTurn = Mathf.Min(instance.summonedTurn, (GameManager.Instance != null ? GameManager.Instance.currentTurn : 1) - 1);
                            }
                        }
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "second_tribe_summon_allies_perm_atk" &&
                        player.leaderTribeSummonsTurn == 2 && player.slots != null)
                    {
                        int atkB2 = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2;
                        foreach (var sl in player.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive)
                                sl.currentMonster.ApplyPermBuff(atkB2, 0);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "summon_adj_ally_perm_atk_def" && player.slots != null)
                    {
                        bool hasAdj = false;
                        foreach (int ai in new[] { slotIdx - 1, slotIdx + 1 })
                            if (ai >= 0 && ai < player.slots.Length && player.slots[ai] != null && player.slots[ai].IsOccupied &&
                                player.slots[ai].currentMonster != null && player.slots[ai].currentMonster != instance && player.slots[ai].currentMonster.IsAlive)
                                { hasAdj = true; break; }
                        if (hasAdj)
                            instance.ApplyPermBuff(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2, lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 2);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_summon_entomb_perm_atk_def_once" &&
                             player.leaderEntombTurn != GetCurrentFullRound() && player.deck != null && player.graveyard != null)
                    {
                        for (int di = player.deck.Count - 1; di >= 0; di--)
                        {
                            if (player.deck[di] != null && player.deck[di].cardType == CardType.Monster)
                            {
                                player.leaderEntombTurn = GetCurrentFullRound();
                                var entC = player.deck[di];
                                player.deck.RemoveAt(di);
                                player.graveyard.Add(entC);
                                instance.ApplyPermBuff(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2, lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 2);
                                break;
                            }
                        }
                    }
                    if (lops.sf_passive != null && lops.sf_passive.kind == "sf_summon_scale_tribe_grave_perm" &&
                        DoesUnitMatchOwnerSubFaction(instance, player) && player.graveyard != null && player.activeLeader != null)
                    {
                        int gTr = 0;
                        foreach (var gc in player.graveyard)
                            if (gc != null && gc.cardType == CardType.Monster && string.Equals(gc.tribe, player.activeLeader.tribe, StringComparison.OrdinalIgnoreCase))
                                gTr++;
                        int bonSg = Mathf.Min(lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 5, (gTr / 2) * (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1));
                        if (bonSg > 0) instance.ApplyPermBuff(bonSg, bonSg);
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_first_summon_spell_immune_1t" &&
                             DoesUnitMatchOwnerSubFaction(instance, player) && player.leaderSfSpellImmTurn != GetCurrentFullRound())
                    {
                        player.leaderSfSpellImmTurn = GetCurrentFullRound();
                        instance.spellImmuneGranted = true;
                        instance.spellImmuneTempTurns = Mathf.Max(instance.spellImmuneTempTurns, lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_summon_draw_spell_once" &&
                             DoesUnitMatchOwnerSubFaction(instance, player) && player.leaderSfSumDrawSpellTurn != GetCurrentFullRound() &&
                             !IsExtraDrawBanned(player) && player.denyDrawSacTurns <= 0 &&
                             player.hand != null && player.hand.Count < player.maxHandSize && player.deck != null)
                    {
                        var spDeck = new List<int>();
                        for (int di = 0; di < player.deck.Count; di++)
                            if (player.deck[di] != null && player.deck[di].cardType == CardType.Spell) spDeck.Add(di);
                        if (spDeck.Count > 0)
                        {
                            player.leaderSfSumDrawSpellTurn = GetCurrentFullRound();
                            int pickDi = spDeck[UnityEngine.Random.Range(0, spDeck.Count)];
                            var spCard = player.deck[pickDi];
                            player.deck.RemoveAt(pickDi);
                            player.AddCardToHandWithBurnLimit(spCard);
                        }
                    }
                    if (lops.sf_passive != null && lops.sf_passive.kind == "sf_summon_perm_def" &&
                        DoesUnitMatchOwnerSubFaction(instance, player))
                    {
                        instance.AddBonusDef(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2);
                    }
                    var covSm = IsCovenantActiveForPlayer(player) ? GetCovenantOps(player.activeCovenant) : null;
                    if (covSm != null && covSm.self_summon_poisoned)
                        instance.poisonDmg = 3;
                    if (covSm != null && covSm.ban_self_taunt_stealth)
                    {
                        instance.tauntGranted = false;
                        instance.stealthGranted = false;
                    }
                    if (covSm != null && covSm.ban_self_haste)
                    {
                        instance.canAttack = false;
                    }
                    if (covSm != null && covSm.cov_all_allies_taunt && !instance.stealthGranted)
                    {
                        instance.tauntGranted = true;
                    }
                    if (covSm != null && covSm.cov_all_allies_spell_status_immune)
                    {
                        instance.spellImmuneGranted = true;
                        instance.statusImmune = true;
                    }
                    if (covSm != null && covSm.cov_lone_colossus_taunt_2x_cap15_ref50)
                    {
                        instance.tauntGranted = true;
                        instance.baseDef *= 2;
                        instance.currentDef = Mathf.Min(instance.baseDef, instance.currentDef * 2);
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "first_heavy_tribe_refund_mana" &&
                        !player.leaderHeavyManaTurn && instance.data.cost >= (lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 5))
                    {
                        player.leaderHeavyManaTurn = true;
                        player.currentMana += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2);
                    }
                    if (player.leaderSfNextSummonDisc > 0) player.leaderSfNextSummonDisc = 0;
                    if (lops.sf_passive != null && opponent != null && opponent.slots != null &&
                        DoesUnitMatchOwnerSubFaction(instance, player))
                    {
                        int slIdx = instance.currentSlot != null ? instance.currentSlot.slotIndex : -1;
                        string sfk = lops.sf_passive.kind ?? "";
                        if (sfk == "sf_summon_lock_or_disarm_opp" && slIdx >= 0 && slIdx < opponent.slots.Length)
                        {
                            var oSl = opponent.slots[slIdx];
                            if (oSl == null || !oSl.IsOccupied || oSl.currentMonster == null || !oSl.currentMonster.IsAlive)
                            {
                                if (opponent.laneLockedTurns != null && slIdx < opponent.laneLockedTurns.Length)
                                    opponent.laneLockedTurns[slIdx] = Mathf.Max(opponent.laneLockedTurns[slIdx], 1);
                            }
                            else if (!oSl.currentMonster.IsBarrier && !oSl.currentMonster.IsSpy)
                            {
                                oSl.currentMonster.disarmTurns = Mathf.Max(oSl.currentMonster.disarmTurns, 1);
                            }
                        }
                        else if (sfk == "sf_summon_silence_strongest_opp")
                        {
                            MonsterInstance bestOpp = null;
                            int bestPow = -1;
                            foreach (var sl in opponent.slots)
                            {
                                if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive || sl.currentMonster.IsSpy) continue;
                                int pow = sl.currentMonster.baseAtk + sl.currentMonster.bonusAtk + sl.currentMonster.currentDef;
                                if (pow > bestPow) { bestPow = pow; bestOpp = sl.currentMonster; }
                            }
                            if (bestOpp != null && !IsUnitBarrierSilenceImmune(opponent, bestOpp)) bestOpp.silencedTurns = Mathf.Max(bestOpp.silencedTurns, 1);
                        }
                        else if (sfk == "sf_summon_root_opp" && slIdx >= 0 && slIdx < opponent.slots.Length)
                        {
                            var oSl = opponent.slots[slIdx];
                            if (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive && !oSl.currentMonster.IsSpy)
                                oSl.currentMonster.rootedTurns = Mathf.Max(oSl.currentMonster.rootedTurns, 1);
                        }
                        else if (sfk == "sf_summon_weaken_opp_perm" && slIdx >= 0 && slIdx < opponent.slots.Length)
                        {
                            var oSl = opponent.slots[slIdx];
                            if (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive &&
                                !oSl.currentMonster.IsSpy && !oSl.currentMonster.IsBarrier)
                            {
                                var om = oSl.currentMonster;
                                int wAmt = (om.poisonDmg > 0 || om.bleedDmg > 0)
                                    ? (lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 3)
                                    : (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2);
                                om.baseAtk = Mathf.Max(0, om.baseAtk - wAmt);
                            }
                        }
                        else if (sfk == "sf_summon_corrode_opp_max_def" && slIdx >= 0 && slIdx < opponent.slots.Length)
                        {
                            var oSl = opponent.slots[slIdx];
                            if (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive && !oSl.currentMonster.IsSpy)
                            {
                                var om = oSl.currentMonster;
                                int cutC = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3;
                                om.baseDef = Mathf.Max(1, om.baseDef - cutC);
                                om.currentDef = Mathf.Min(om.currentDef, om.baseDef);
                            }
                        }
                    }
                    // V4.5 Pyro Leader On-Summon Hooks (#48, #127)
                    if (opponent != null && lops.tribe_passive != null)
                    {
                        int slIdxP = instance.currentSlot != null ? instance.currentSlot.slotIndex : -1;
                        if (lops.tribe_passive.kind == "summon_ping_opp_or_leader")
                        {
                            int pd = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 6;
                            var oSl = (opponent.slots != null && slIdxP >= 0 && slIdxP < opponent.slots.Length) ? opponent.slots[slIdxP] : null;
                            if (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive && !oSl.currentMonster.IsSpy)
                            {
                                oSl.currentMonster.TakeDamage(pd);
                                if (!oSl.currentMonster.IsAlive)
                                    CombatSystem.Instance?.HandleMonsterDeath(opponent, player, slIdxP, oSl.currentMonster, instance);
                            }
                            else
                            {
                                opponent.TakeLeaderDamage(pd);
                            }
                        }
                        else if (lops.tribe_passive.kind == "first_tribe_summon_burn_opp" && player.leaderTribeSummonsTurn == 1 && !IsSelfDotsBanned(player))
                        {
                            var oSl = (opponent.slots != null && slIdxP >= 0 && slIdxP < opponent.slots.Length) ? opponent.slots[slIdxP] : null;
                            MonsterInstance oppTgt = (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive && !oSl.currentMonster.IsSpy) ? oSl.currentMonster : null;
                            if (oppTgt != null && !oppTgt.statusImmune)
                            {
                                oppTgt.burnDmg = 6;
                                oppTgt.burnTurns = Mathf.Max(oppTgt.burnTurns, 2);
                            }
                            if (lops.sf_passive != null && lops.sf_passive.kind == "sf_summon_burn_other_or_burst" &&
                                DoesUnitMatchOwnerSubFaction(instance, player) && opponent.slots != null)
                            {
                                var others = new List<BoardSlot>();
                                foreach (var sl in opponent.slots)
                                {
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                        !sl.currentMonster.IsSpy && sl.currentMonster != oppTgt)
                                        others.Add(sl);
                                }
                                if (others.Count > 0)
                                {
                                    var pickSl = others[UnityEngine.Random.Range(0, others.Count)];
                                    var pm = pickSl.currentMonster;
                                    if (pm.burnDmg > 0)
                                    {
                                        pm.TakeDamage(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4);
                                        if (!pm.IsAlive)
                                            CombatSystem.Instance?.HandleMonsterDeath(opponent, player, pickSl.slotIndex, pm, instance);
                                    }
                                    else if (!pm.statusImmune)
                                    {
                                        pm.burnDmg = 6;
                                        pm.burnTurns = Mathf.Max(pm.burnTurns, 2);
                                    }
                                }
                            }
                        }
                        else if (lops.tribe_passive.kind == "first_tribe_summon_poison_opp" && player.leaderTribeSummonsTurn == 1 && !IsSelfDotsBanned(player))
                        {
                            var oSl = (opponent.slots != null && slIdxP >= 0 && slIdxP < opponent.slots.Length) ? opponent.slots[slIdxP] : null;
                            if (oSl != null && oSl.IsOccupied && oSl.currentMonster != null && oSl.currentMonster.IsAlive &&
                                !oSl.currentMonster.IsSpy && !oSl.currentMonster.statusImmune &&
                                oSl.currentMonster.HasPassiveSubstr("Immunity to Poison") == null &&
                                !IsUnitImmuneToPoisonBleed(opponent, oSl.currentMonster))
                            {
                                oSl.currentMonster.poisonDmg = 3;
                            }
                        }
                    }
                }
            }

            // 1.5 Sync Light/Desert pure-positive Environment DEF aura on summon
            SyncEnvironmentDefAura();

            // 1.8 V4.3 Covenant Summon Stat Laws (swap_stats_on_summon, cross-axis % cuts, world laws, opp_summon_hp_dmg, opp_multi_summon_dmg)
            if (IsCovenantActiveForPlayer(player))
            {
                var sCov = GetCovenantOps(player.activeCovenant);
                if (sCov != null)
                {
                    if (sCov.swap_stats_on_summon && !instance.IsBarrier)
                    {
                        int origAtk = instance.baseAtk;
                        int origDef = instance.baseDef;
                        instance.baseAtk = origDef;
                        instance.baseDef = Mathf.Max(1, origAtk);
                        instance.currentDef = instance.baseDef;
                    }
                    if (sCov.self_summon_atk_pct_cut > 0 && !instance.IsBarrier)
                        instance.baseAtk = Mathf.Max(1, instance.baseAtk - StrictRoundPct(instance.baseAtk, sCov.self_summon_atk_pct_cut));
                    if (sCov.self_summon_def_pct_cut > 0)
                    {
                        instance.baseDef = Mathf.Max(1, instance.baseDef - StrictRoundPct(instance.baseDef, sCov.self_summon_def_pct_cut));
                        instance.currentDef = Mathf.Min(instance.currentDef, instance.baseDef);
                    }
                }
            }
            if (opponent != null && IsCovenantActiveForPlayer(opponent))
            {
                var oCovS = GetCovenantOps(opponent.activeCovenant);
                if (oCovS != null)
                {
                    if (oCovS.opp_summon_atk_pct_cut > 0 && !instance.IsBarrier)
                        instance.baseAtk = Mathf.Max(1, instance.baseAtk - StrictRoundPct(instance.baseAtk, oCovS.opp_summon_atk_pct_cut));
                    if (oCovS.opp_summon_def_pct_cut > 0)
                    {
                        instance.baseDef = Mathf.Max(1, instance.baseDef - StrictRoundPct(instance.baseDef, oCovS.opp_summon_def_pct_cut));
                        instance.currentDef = Mathf.Min(instance.currentDef, instance.baseDef);
                    }
                    if (oCovS.opp_heavy_cost_ge > 0 && oCovS.opp_heavy_def_pct_cut > 0 && instance.data.cost >= oCovS.opp_heavy_cost_ge)
                    {
                        instance.baseDef = Mathf.Max(1, instance.baseDef - StrictRoundPct(instance.baseDef, oCovS.opp_heavy_def_pct_cut));
                        instance.currentDef = Mathf.Min(instance.currentDef, instance.baseDef);
                    }
                    if (oCovS.opp_summon_weaken > 0 && !instance.IsBarrier && !instance.statusImmune)
                    {
                        instance.weakenedAtkFlat += oCovS.opp_summon_weaken;
                    }
                    if (oCovS.opp_summon_hp_dmg > 0)
                    {
                        player.TakeLeaderDamage(oCovS.opp_summon_hp_dmg);
                        BattleUIManager.Instance?.LogCombatMessage($"🩸 Covenant [{opponent.activeCovenant.name}] dealt {oCovS.opp_summon_hp_dmg} Commander damage for summoning!");
                    }
                }
            }
            int worldAtkBoost = GetWorldCovenantSum(c => c.both_atk_boost);
            if (worldAtkBoost > 0 && !instance.IsBarrier)
            {
                instance.baseAtk += worldAtkBoost;
            }
            int worldDefCut = GetWorldCovenantSum(c => c.both_def_cut);
            if (worldDefCut > 0)
            {
                instance.baseDef = Mathf.Max(1, instance.baseDef - worldDefCut);
                instance.currentDef = Mathf.Min(instance.currentDef, instance.baseDef);
            }
            if (GameManager.Instance != null)
            {
                PlayerState[] bothPl = { GameManager.Instance.humanPlayer, GameManager.Instance.aiPlayer };
                for (int bi = 0; bi < bothPl.Length; bi++)
                {
                    if (IsCovenantActiveForPlayer(bothPl[bi]))
                    {
                        var wcov = GetCovenantOps(bothPl[bi].activeCovenant);
                        if (wcov != null && wcov.both_heavy_cost_ge > 0 && wcov.both_heavy_summon_dmg > 0 && instance.data.cost >= wcov.both_heavy_cost_ge)
                        {
                            instance.baseDef = Mathf.Max(1, instance.baseDef - wcov.both_heavy_summon_dmg);
                            instance.currentDef = Mathf.Min(instance.currentDef, instance.baseDef);
                        }
                    }
                }
            }
            if (player.monstersSummonedThisTurn > 1 && opponent != null && IsCovenantActiveForPlayer(opponent))
            {
                var oppCovM = GetCovenantOps(opponent.activeCovenant);
                if (oppCovM != null && oppCovM.opp_multi_summon_dmg > 0)
                {
                    player.TakeLeaderDamage(oppCovM.opp_multi_summon_dmg);
                    BattleUIManager.Instance?.LogCombatMessage($"⚖️ Covenant [{opponent.activeCovenant.name}] dealt {oppCovM.opp_multi_summon_dmg} Commander damage for multi-summoning!");
                }
            }

            // 2. Covenant DEF Reward / Penalty / Keywords
            ApplyCovenantEffectsToUnit(player, instance, isSummonOrActivate: true);
            if (!instance.isSummonedSpawn && instance.data != null)
            {
                int curRSum = GetCurrentFullRound();
                if (IsCovenantActiveForPlayer(player))
                {
                    var covSum = GetCovenantOps(player.activeCovenant);
                    if (covSum != null)
                    {
                        if (covSum.cov_adj_pair_first_summon_haste && player.covHasteTurn != curRSum && !instance.IsBarrier && player.slots != null)
                        {
                            bool hasAdjPair = false;
                            for (int pi = 0; pi < player.slots.Length - 1; pi++)
                                if (player.slots[pi] != null && player.slots[pi].IsOccupied && player.slots[pi + 1] != null && player.slots[pi + 1].IsOccupied)
                                { hasAdjPair = true; break; }
                            if (hasAdjPair)
                            {
                                player.covHasteTurn = curRSum;
                                instance.hasHaste = true;
                                instance.canAttack = true;
                            }
                        }
                        if (covSum.cov_t12_summon_spawn_t1_tribe_once && (instance.data.cost == 1 || instance.data.cost == 2) &&
                            player.covT12SpawnTurn != curRSum && FindEmptySlotRespectingCap(player) != null)
                        {
                            player.covT12SpawnTurn = curRSum;
                            SpawnVanillaCatalogTier1(player, opponent, instance.data.tribe ?? "Beasts", 0);
                        }
                        if (covSum.cov_first_t13_summon_clone_once && instance.data.cost >= 1 && instance.data.cost <= 3 &&
                            player.covT13CloneTurn != curRSum && FindEmptySlotRespectingCap(player) != null)
                        {
                            player.covT13CloneTurn = curRSum;
                            var cl13 = SpawnRealCatalogMonster(player, opponent, instance.data.id, haste: false,
                                fallbackAtk: instance.OrigBaseAtk, fallbackDef: instance.OrigBaseDef, fallbackName: instance.data.name, fallbackTribe: instance.data.tribe ?? "Insects", overrideStats: false);
                            if (cl13 != null) cl13.isSummonedSpawn = true;
                        }
                        if (covSum.cov_first_summon_phantom_twin_50 && player.covT13CloneTurn != curRSum && FindEmptySlotRespectingCap(player) != null)
                        {
                            player.covT13CloneTurn = curRSum;
                            int pAtk = instance.IsBarrier ? 0 : Mathf.Max(1, StrictRoundPct(instance.OrigBaseAtk, 50));
                            int pDef = Mathf.Max(1, StrictRoundPct(instance.OrigBaseDef, 50));
                            var tw50 = SpawnRealCatalogMonster(player, opponent, instance.data.id, haste: false,
                                fallbackAtk: pAtk, fallbackDef: pDef, fallbackName: instance.data.name, fallbackTribe: instance.data.tribe ?? "Mages", overrideStats: true, keepAbilities: true);
                            if (tw50 != null) tw50.isSummonedSpawn = true;
                        }
                    }
                }
                if (opponent != null && IsCovenantActiveForPlayer(opponent) && GameManager.Instance != null)
                {
                    var ocovSum = GetCovenantOps(opponent.activeCovenant);
                    if (ocovSum != null && ocovSum.cov_opp_first_summon_copy_disc2 > 0 && opponent.covOppSumCopyTurn != curRSum &&
                        opponent.hand != null && opponent.hand.Count < opponent.maxHandSize)
                    {
                        var cpOpp = GameManager.Instance.CloneCardById(instance.data.id);
                        if (cpOpp != null)
                        {
                            opponent.covOppSumCopyTurn = curRSum;
                            opponent.AddCardToHandWithBurnLimit(cpOpp);
                            opponent.copiedHandCards.Add(cpOpp);
                            opponent.exactCardManaDiscounts[cpOpp] = (opponent.exactCardManaDiscounts.TryGetValue(cpOpp, out int od) ? od : 0) + ocovSum.cov_opp_first_summon_copy_disc2;
                        }
                    }
                }
            }

            // 3. Monster V2 Structured Summon Passives
            var mops = GetMonsterOps(instance);
            if (mops != null && mops.passives != null && instance.silencedTurns <= 0)
            {
                foreach (var p in mops.passives)
                {
                    if (p == null) continue;
                    switch (p.kind)
                    {
                        case "env_summon":
                        {
                            string[] envElems = { "Fire", "Water", "Nature", "Electric", "Ice", "Earth", "Dark", "Light", "Air", "Sand" };
                            string targetElem = (p.v1 >= 0 && p.v1 < envElems.Length)
                                ? envElems[p.v1]
                                : (instance.data != null ? instance.data.element : "");
                            if (!string.IsNullOrEmpty(targetElem) && GameManager.Instance != null)
                            {
                                GameManager.Instance.ApplySharedEnvironmentChange(player, targetElem, instance.data != null ? instance.data.name : "Domain Herald", instance.data);
                            }
                            break;
                        }
                        case "on_summon_bounce_opp":
                        {
                            int mySlot = instance.currentSlot != null ? instance.currentSlot.slotIndex : -1;
                            if (opponent != null && opponent.slots != null && mySlot >= 0 && mySlot < opponent.slots.Length)
                            {
                                var oppSlot = opponent.slots[mySlot];
                                if (oppSlot != null && oppSlot.IsOccupied && oppSlot.currentMonster != null)
                                {
                                    var em = oppSlot.currentMonster;
                                    if (em.IsAlive && !em.IsLocked && em.rootedTurns <= 0 && em.cocoonTurns <= 0)
                                    {
                                        if (opponent.hand.Count < opponent.maxHandSize) opponent.hand.Add(em.data);
                                        oppSlot.ClearSlot();
                                        SyncEnvironmentDefAura();
                                    }
                                }
                            }
                            break;
                        }
                        case "haste":
                            bool hasteBlocked = opponent != null && IsCovenantActiveForPlayer(opponent) &&
                                (GetCovenantOps(opponent.activeCovenant)?.opp_disable_haste ?? false);
                            if (!instance.IsBarrier && !hasteBlocked)
                            {
                                instance.canAttack = true;
                                instance.hasHaste = true;
                                if (p.v1 > 0) instance.ApplyPermBuff(p.v1, 0);
                            }
                            break;
                        case "ability_immune":
                            if (p.v1 > 0) instance.ApplyPermBuff(0, p.v1);
                            break;
                        case "on_summon_heal":
                            player.HealLeader(Mathf.Max(4, p.v1), opponent);
                            break;
                        case "on_summon_draw":
                        case "summon_draw":
                            if (!IsExtraDrawBanned(player))
                            {
                                int dCnt = Mathf.Max(1, p.v1);
                                for (int i = 0; i < dCnt; i++) player.DrawCard();
                            }
                            break;
                        case "on_summon_dmg":
                            if (opponent != null && slotIdx >= 0 && slotIdx < opponent.slots.Length)
                            {
                                var es = opponent.slots[slotIdx];
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                                {
                                    es.currentMonster.TakeDamage(Mathf.Max(4, p.v1));
                                    if (!es.currentMonster.IsAlive)
                                    {
                                        opponent.graveyard.Add(es.currentMonster.data);
                                        es.ClearSlot();
                                    }
                                }
                            }
                            break;
                        case "flank_bonus":
                            if (slotIdx == 0 || slotIdx == 1 || slotIdx == 4 || slotIdx == 5)
                                instance.ApplyPermBuff(p.v1, p.v2);
                            break;
                        case "center_bonus":
                            if (slotIdx == 2 || slotIdx == 3)
                                instance.ApplyPermBuff(p.v1, p.v2);
                            break;
                        case "temp_mana_summon":
                            int tmGain = Mathf.Max(1, p.v1);
                            player.currentMana += tmGain;
                            if (p.v2 > 0) instance.ApplyPermBuff(0, p.v2);
                            BattleUIManager.Instance?.LogCombatMessage($"💧 [{instance.data.name}] Mana Surge: +{tmGain} temporary Mana this turn!", instance.data);
                            break;
                        case "perm_mana_summon":
                            int pmCap = GetPlayerManaCap(player);
                            if (player.power < pmCap)
                                player.power = Mathf.Min(pmCap, player.power + 1);
                            if (p.temp > 0)
                                player.currentMana += p.temp;
                            if (p.v2 > 0)
                                player.HealLeader(p.v2, opponent);
                            if (p.bdef > 0)
                                instance.ApplyPermBuff(0, p.bdef);
                            BattleUIManager.Instance?.LogCombatMessage($"✨ [{instance.data.name}] Aether Spring: +1 permanent Aether{(p.temp > 0 ? $" (+{p.temp} Mana)" : "")}!", instance.data);
                            break;
                        case "bonus_stats_summon":
                            instance.ApplyPermBuff(p.v1, p.v2);
                            break;
                        case "summon_token":
                        {
                            int sCnt = Mathf.Max(1, p.count > 0 ? p.count : 1);
                            for (int ti = 0; ti < sCnt; ti++)
                            {
                                SpawnRealCatalogMonster(player, opponent, p.spawn_id, haste: false,
                                    fallbackAtk: Mathf.Max(2, p.v1), fallbackDef: Mathf.Max(2, p.v2),
                                    fallbackName: "Hive Spawn", fallbackTribe: instance.data.tribe ?? "Insects");
                            }
                            break;
                        }
                        case "spy_plant":
                        {
                            int spySid = p.spawn_id > 0 ? p.spawn_id : (instance.data != null ? instance.data.id : 0);
                            string spyFx = !string.IsNullOrEmpty(p.fx) ? p.fx : ((p.poison_bool || p.poison > 0) ? "poison" : "none");
                            PlantRealSpyParasite(player, opponent, spySid,
                                Mathf.Max(8, p.v1), Mathf.Max(3, p.v2), p.poison_bool || p.poison > 0,
                                spyFx: spyFx, spyArtResource: "");
                            break;
                        }
                    }

                    if (p.rider != null && !string.IsNullOrEmpty(p.rider.r))
                    {
                        ApplySummonPassiveRider(player, opponent, instance, p.rider);
                    }
                }
            }

            // 4. V2.6 Trigger Allied Board Summon-Ping Passives (Any Ally / Same Element / Same Tribe)
            if (player.slots != null && opponent != null && instance.spyParasiteDmg <= 0)
            {
                AdvanceBoardEvolution(player, opponent, "ally_summons", 1, exclude: instance);
                bool instChameleon = UnitHasPassiveKind(instance, "chameleon");
                foreach (var s in player.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || s.currentMonster == instance) continue;
                    var au = s.currentMonster;
                    if (!au.IsAlive || au.silencedTurns > 0 || au.data == null) continue;
                    var aMops = GetMonsterOps(au);
                    if (aMops == null || aMops.passives == null) continue;
                    bool sameElem = !string.IsNullOrEmpty(au.data.element) && EnvironmentCardData.AreSameElement(au.data.element, instance.data.element);
                    bool sameTribe = instChameleon || (!string.IsNullOrEmpty(au.data.tribe) && string.Equals(au.data.tribe, instance.data.tribe, StringComparison.OrdinalIgnoreCase));
                    foreach (var ap in aMops.passives)
                    {
                        if (ap == null) continue;
                        int pv = Mathf.Max(1, ap.v1);
                        if (ap.kind == "on_summon_ping_leader")
                        {
                            opponent.TakeLeaderDamage(pv);
                        }
                        else if (ap.kind == "on_elem_summon_ping_leader" && sameElem)
                        {
                            opponent.TakeLeaderDamage(pv);
                        }
                        else if (ap.kind == "on_tribe_summon_ping_leader" && sameTribe)
                        {
                            opponent.TakeLeaderDamage(pv);
                        }
                        else if ((ap.kind == "on_elem_summon_ping_opp" && sameElem) ||
                                 (ap.kind == "on_tribe_summon_ping_opp" && sameTribe))
                        {
                            BoardSlot tgtSlot = (opponent.slots != null && s.slotIndex >= 0 && s.slotIndex < opponent.slots.Length &&
                                opponent.slots[s.slotIndex] != null && opponent.slots[s.slotIndex].IsOccupied && opponent.slots[s.slotIndex].currentMonster.IsAlive)
                                ? opponent.slots[s.slotIndex]
                                : PickEnemySlot(opponent, -1);
                            if (tgtSlot != null && tgtSlot.currentMonster != null && tgtSlot.currentMonster.IsAlive)
                            {
                                ApplyTargetDamageWithReduction(opponent, tgtSlot.currentMonster, pv);
                                if (!tgtSlot.currentMonster.IsAlive)
                                    CombatSystem.Instance?.HandleMonsterDeath(opponent, player, tgtSlot.slotIndex, tgtSlot.currentMonster, au);
                            }
                        }
                    }
                }
            }
        }

        public static void TriggerV2OnAbilityUsedPassives(PlayerState player, PlayerState opponent, MonsterInstance caster)
        {
            if (player == null || opponent == null || caster == null || caster.data == null || player.slots == null) return;
            bool casterChameleon = UnitHasPassiveKind(caster, "chameleon");
            foreach (var s in player.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null) continue;
                var au = s.currentMonster;
                if (!au.IsAlive || au.silencedTurns > 0 || au.data == null) continue;
                var aMops = GetMonsterOps(au.data);
                if (aMops == null || aMops.passives == null) continue;
                bool sameElem = !string.IsNullOrEmpty(au.data.element) && EnvironmentCardData.AreSameElement(au.data.element, caster.data.element);
                bool sameTribe = casterChameleon || (!string.IsNullOrEmpty(au.data.tribe) && string.Equals(au.data.tribe, caster.data.tribe, StringComparison.OrdinalIgnoreCase));
                foreach (var ap in aMops.passives)
                {
                    if (ap == null) continue;
                    int pv = Mathf.Max(1, ap.v1);
                    if (ap.kind == "on_elem_ability_ping_leader" && sameElem)
                    {
                        opponent.TakeLeaderDamage(pv);
                        BattleUIManager.Instance?.LogCombatMessage($"⚡ [{au.data.name}] Elemental Resonance dealt {pv} Commander damage!", au.data);
                    }
                    else if (ap.kind == "on_tribe_ability_ping_leader" && sameTribe)
                    {
                        opponent.TakeLeaderDamage(pv);
                        BattleUIManager.Instance?.LogCombatMessage($"⚡ [{au.data.name}] Tribal Resonance dealt {pv} Commander damage!", au.data);
                    }
                }
            }
        }

        private static void ApplySummonPassiveRider(PlayerState player, PlayerState opponent, MonsterInstance instance, V2Rider rider)
        {
            if (player == null || instance == null || rider == null) return;
            int rv = rider.v;
            switch (rider.r)
            {
                case "cleanse_def":
                    instance.burnDmg = 0;
                    instance.poisonDmg = 0;
                    instance.bleedDmg = 0;
                    instance.frozenTurns = 0;
                    instance.silencedTurns = 0;
                    instance.rootedTurns = 0;
                    instance.weakenedTurns = 0;
                    instance.weakenedAtkFlat = 0;
                    if (rv > 0) instance.ApplyPermBuff(0, rv);
                    break;
                case "heal_hp":
                case "leech_hp":
                    if (rv > 0) player.HealLeader(rv, opponent);
                    break;
                case "def_bonus":
                    if (rv > 0) instance.ApplyPermBuff(0, rv);
                    break;
                case "def_reflect":
                    if (rv > 0) instance.ApplyPermBuff(0, rv);
                    if (rider.v2 > 0) instance.bonusReflectFlat += rider.v2;
                    break;
                case "ping_opp":
                    if (rv > 0 && opponent != null)
                    {
                        var es = PickEnemySlot(opponent, -1);
                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                        {
                            es.currentMonster.TakeDamage(rv);
                            if (!es.currentMonster.IsAlive)
                                CombatSystem.Instance?.HandleMonsterDeath(opponent, player, es.slotIndex, es.currentMonster, instance);
                        }
                    }
                    break;
                case "weaken_opp":
                    if (rv > 0 && opponent != null)
                    {
                        var es = PickEnemySlot(opponent, -1);
                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                            es.currentMonster.weakenedAtkFlat += rv;
                    }
                    break;
                case "root_opp":
                    if (opponent != null)
                    {
                        var es = PickEnemySlot(opponent, -1);
                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                            es.currentMonster.rootedTurns = Mathf.Max(es.currentMonster.rootedTurns, 1);
                    }
                    break;
            }
        }

        public static void ApplyV2LastBreath(PlayerState owner, PlayerState killerOwner, MonsterInstance deadM, int slotIdx = -1)
        {
            if (owner == null || deadM == null || deadM.data == null || deadM.silencedTurns > 0) return;
            var mops = GetMonsterOps(deadM);
            if (mops == null || mops.passives == null) return;

            int resolvedSlot = slotIdx >= 0 ? slotIdx : (deadM.currentSlot != null ? deadM.currentSlot.slotIndex : -1);
            bool grantedMana = false;
            foreach (var p in mops.passives)
            {
                if (p == null) continue;
                if (p.kind == "lb_mana")
                {
                    int gain = Mathf.Max(1, p.v1);
                    owner.currentMana += gain;
                    grantedMana = true;
                    BattleUIManager.Instance?.LogCombatMessage($"💧 [{deadM.data.name}] Last Breath: +{gain} temporary Mana!", deadM.data);
                }
                else if (p.kind == "lb_dmg_leader" && deadM.HasPassiveSubstr("Inner Quake") == null)
                {
                    int d = Mathf.Max(1, p.v1);
                    killerOwner?.TakeLeaderDamage(d);
                    BattleUIManager.Instance?.LogCombatMessage($"💥 [{deadM.data.name}] Last Breath dealt {d} Commander damage!", deadM.data);
                }
                else if (p.kind == "lb_dmg_opp" && killerOwner != null)
                {
                    int d = Mathf.Max(1, p.v1);
                    BoardSlot oppSlot = (killerOwner.slots != null && resolvedSlot >= 0 && resolvedSlot < killerOwner.slots.Length &&
                        killerOwner.slots[resolvedSlot] != null && killerOwner.slots[resolvedSlot].IsOccupied && killerOwner.slots[resolvedSlot].currentMonster.IsAlive)
                        ? killerOwner.slots[resolvedSlot]
                        : PickEnemySlot(killerOwner, -1);
                    if (oppSlot != null && oppSlot.currentMonster != null && oppSlot.currentMonster.IsAlive)
                    {
                        ApplyTargetDamageWithReduction(killerOwner, oppSlot.currentMonster, d);
                        if (!oppSlot.currentMonster.IsAlive)
                            CombatSystem.Instance?.HandleMonsterDeath(killerOwner, owner, oppSlot.slotIndex, oppSlot.currentMonster, deadM);
                    }
                    else
                    {
                        killerOwner.TakeLeaderDamage(Mathf.Max(1, d / 2));
                    }
                    BattleUIManager.Instance?.LogCombatMessage($"💥 [{deadM.data.name}] Last Breath blast dealt {d} damage!", deadM.data);
                }
                else if (p.kind == "lb_dmg_all_enemies" && killerOwner != null && killerOwner.slots != null)
                {
                    int d = Mathf.Max(1, p.v1);
                    foreach (var es in killerOwner.slots)
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.spyParasiteDmg > 0) continue;
                        var em = es.currentMonster;
                        ApplyTargetDamageWithReduction(killerOwner, em, d);
                        if (!em.IsAlive)
                            CombatSystem.Instance?.HandleMonsterDeath(killerOwner, owner, es.slotIndex, em, deadM);
                    }
                    BattleUIManager.Instance?.LogCombatMessage($"💥 [{deadM.data.name}] Last Breath Nova dealt {d} damage to all enemy monsters!", deadM.data);
                }
                else if (p.kind == "lb_dmg_both_leaders")
                {
                    int d = Mathf.Max(1, p.v1);
                    killerOwner?.TakeLeaderDamage(d);
                    if (owner.IsAlive && (killerOwner == null || killerOwner.IsAlive))
                        owner.TakeLeaderDamage(d);
                    BattleUIManager.Instance?.LogCombatMessage($"🔥 [{deadM.data.name}] Cataclysm Last Breath dealt {d} damage to BOTH Commanders!", deadM.data);
                }
                else if (p.kind == "barrier_lb_discard_lock" && killerOwner != null)
                {
                    int lockM = Mathf.Max(1, p.v1);
                    int discN = Mathf.Max(1, p.v2);
                    killerOwner.lockedManaNext += lockM;
                    for (int di = 0; di < discN && killerOwner.hand.Count > 0; di++)
                    {
                        int rIdx = UnityEngine.Random.Range(0, killerOwner.hand.Count);
                        var dc = killerOwner.hand[rIdx];
                        killerOwner.hand.RemoveAt(rIdx);
                        killerOwner.graveyard.Add(dc);
                    }
                    BattleUIManager.Instance?.LogCombatMessage($"🔒 [{deadM.data.name}] Last Breath discarded {discN} card & locked {lockM} Mana!", deadM.data);
                }
                else if (p.kind == "barrier_lb_burn_leader" && killerOwner != null)
                {
                    killerOwner.TakeLeaderDamage(Mathf.Max(1, p.v1));
                    MonsterInstance topB = null;
                    if (killerOwner.slots != null)
                        foreach (var es in killerOwner.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                if (topB == null || es.currentMonster.data.tier_num > topB.data.tier_num || (es.currentMonster.data.tier_num == topB.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topB.GetEffectiveAtk(null)))
                                    topB = es.currentMonster;
                    if (topB != null && !topB.statusImmune && topB.HasPassiveSubstr("Immunity to Fire") == null)
                    { topB.burnDmg = 6; topB.burnTurns = Mathf.Max(topB.burnTurns, Mathf.Max(1, p.dur > 0 ? p.dur : 2)); }
                    BattleUIManager.Instance?.LogCombatMessage($"🔥 [{deadM.data.name}] Last Breath dealt {p.v1} face dmg & Burned strongest enemy!", deadM.data);
                }
                else if (p.kind == "barrier_lb_summon_deck_t12")
                {
                    HsSummonFromDeck(owner, 1, 2);
                    BattleUIManager.Instance?.LogCombatMessage($"🐝 [{deadM.data.name}] Last Breath summoned a T1-T2 monster from deck!", deadM.data);
                }
                else if (p.kind == "barrier_lb_recover_spell")
                {
                    HsRecoverFromGrave(owner, wantSpell: true, latest: true, costMod: 0);
                    BattleUIManager.Instance?.LogCombatMessage($"💀 [{deadM.data.name}] Last Breath recovered latest Spell from graveyard!", deadM.data);
                }
                else if (p.kind == "barrier_pyro_lb_inferno" && killerOwner != null && killerOwner.slots != null)
                {
                    int bInf = Mathf.Max(1, p.v1 > 0 ? p.v1 : 18);
                    int bonInf = Mathf.Max(0, p.v2 > 0 ? p.v2 : 4);
                    foreach (var es in killerOwner.slots)
                        if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                        {
                            ApplyTargetDamageWithReduction(killerOwner, es.currentMonster, bInf + (es.currentMonster.burnTurns > 0 ? bonInf : 0), isAoe: true);
                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(killerOwner, owner, es);
                        }
                }
                else if (p.kind == "barrier_viper_lb_plague_wave" && killerOwner != null && killerOwner.slots != null)
                {
                    var nbL = new List<MonsterInstance>();
                    foreach (var es in killerOwner.slots)
                        if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier) nbL.Add(es.currentMonster);
                    nbL.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                    int cutV = Mathf.Max(1, p.v1 > 0 ? p.v1 : 6);
                    for (int i = 0; i < Mathf.Min(2, nbL.Count); i++)
                    {
                        if (!nbL[i].statusImmune) nbL[i].contagionTurns = Mathf.Max(nbL[i].contagionTurns, 4);
                        nbL[i].baseDef = Mathf.Max(1, nbL[i].baseDef - cutV);
                        nbL[i].currentDef = Mathf.Min(nbL[i].currentDef, nbL[i].baseDef);
                    }
                }
                else if (p.kind == "barrier_reaper_lb_revive_t15")
                {
                    HsReviveFromGrave(owner, owner, 1, 5, latest: false, slotPref: slotIdx);
                }
                else if (p.kind == "lb_token")
                {
                    int lCnt = Mathf.Max(1, p.count > 0 ? p.count : 1);
                    for (int ti = 0; ti < lCnt; ti++)
                    {
                        SpawnRealCatalogMonster(owner, killerOwner, p.spawn_id, haste: false,
                            fallbackAtk: Mathf.Max(2, p.v1), fallbackDef: Mathf.Max(2, p.v2),
                            fallbackName: "Brood Spawn", fallbackTribe: deadM.data.tribe ?? "Insects");
                    }
                }
            }

            if (grantedMana && GameManager.Instance != null && owner == GameManager.Instance.humanPlayer &&
                GameManager.Instance.isPlayerTurn && GameManager.Instance.currentPhase == GamePhase.ActionPhase)
            {
                GameManager.Instance.CancelAutoEndTurn();
                BattleUIManager.Instance?.UpdateUI();
            }
        }

        public static bool UnitHasLastBreath(MonsterInstance unit)
        {
            if (unit == null || unit.data == null || unit.silencedTurns > 0) return false;
            var mops = GetMonsterOps(unit);
            if (mops != null && mops.passives != null)
            {
                foreach (var p in mops.passives)
                {
                    if (p != null && !string.IsNullOrEmpty(p.kind) && p.kind.StartsWith("lb_", StringComparison.OrdinalIgnoreCase))
                        return true;
                }
            }
            string[] legacyLb =
            {
                "Shadow Chitin", "Thermal Explosion", "Cinder Vengeance",
                "Resurrection Ashes", "Inner Quake", "Spirit Possession", "Soul Phylactery"
            };
            foreach (var kw in legacyLb)
                if (unit.HasPassiveSubstr(kw) != null) return true;
            return false;
        }

        public static bool TriggerLastBreathDirect(PlayerState owner, PlayerState opp, int slotIdx, MonsterInstance unit)
        {
            if (owner == null || unit == null || !UnitHasLastBreath(unit)) return false;
            ApplyV2LastBreath(owner, opp, unit, slotIdx);
            var oppSlot = (opp != null && opp.slots != null && slotIdx >= 0 && slotIdx < opp.slots.Length) ? opp.slots[slotIdx] : null;
            foreach (var p in unit.passives)
            {
                if (string.IsNullOrEmpty(p)) continue;
                if (p.Contains("Shadow Chitin"))
                {
                    if (oppSlot != null && oppSlot.IsOccupied && oppSlot.currentMonster != null)
                    {
                        oppSlot.currentMonster.TakeDamage(3);
                        if (!oppSlot.currentMonster.IsAlive) HandleSpellMonsterDeath(opp, owner, oppSlot);
                    }
                    else opp?.TakeLeaderDamage(3);
                }
                else if (p.Contains("Thermal Explosion"))
                {
                    if (oppSlot != null && oppSlot.IsOccupied && oppSlot.currentMonster != null)
                    {
                        oppSlot.currentMonster.TakeDamage(10);
                        if (!oppSlot.currentMonster.IsAlive) HandleSpellMonsterDeath(opp, owner, oppSlot);
                    }
                    else opp?.TakeLeaderDamage(10);
                }
                else if (p.Contains("Cinder Vengeance") && opp?.slots != null)
                {
                    foreach (var es in opp.slots)
                    {
                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                            es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                        {
                            es.currentMonster.TakeDamage(6);
                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(opp, owner, es);
                        }
                    }
                }
                else if (p.Contains("Resurrection Ashes"))
                {
                    owner.HealLeader(20, opp);
                }
                else if (p.Contains("Inner Quake"))
                {
                    opp?.TakeLeaderDamage(10);
                }
                else if (p.Contains("Spirit Possession") && oppSlot != null && oppSlot.IsOccupied && oppSlot.currentMonster != null)
                {
                    var t = oppSlot.currentMonster;
                    if (!t.statusImmune)
                    {
                        t.frozenTurns = Mathf.Max(t.frozenTurns, 2);
                        t.silencedTurns = Mathf.Max(t.silencedTurns, 2);
                        t.canAttack = false;
                    }
                }
                else if (p.Contains("Soul Phylactery") && owner.graveyard != null)
                {
                    var emp = FindEmptySlotRespectingCap(owner);
                    if (emp != null)
                    {
                        for (int gi = owner.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var g = owner.graveyard[gi];
                            if (g != null && g.cardType == CardType.Monster && (g.tribe == "Undead" || g.element == "Dark"))
                            {
                                owner.graveyard.RemoveAt(gi);
                                var rev = new MonsterInstance(g, GameManager.Instance != null ? GameManager.Instance.currentTurn : 1);
                                rev.soulPhylacteryUsed = true;
                                rev.canAttack = false;
                                emp.PlaceMonster(rev);
                                break;
                            }
                        }
                    }
                }
            }
            return true;
        }

        public static void ApplyV2LeaderOnSummon(PlayerState player, PlayerState opponent, CardData leaderCard)
        {
            if (player == null || leaderCard == null) return;
            player.leaderExorcised = false;
            player.leaderBetrayedTurns = 0;
            player.leaderMutedTurns = 0;

            // Synchronize continuous +DEF aura to all matching-Tribe allies on board
            SyncLeaderDefAura(player);

            // V4.2 Immediate Playstyle-Themed On-Play Effects (stops AI burning Leaders as Aether!)
            var lops = GetLeaderOps(leaderCard);
            if (lops == null) return;

            if (lops.on_play_draw > 0 && !IsExtraDrawBanned(player) && player.denyDrawSacTurns <= 0)
            {
                for (int di = 0; di < lops.on_play_draw; di++)
                {
                    if (player.hand != null && player.hand.Count < player.maxHandSize)
                        player.DrawCard();
                }
            }
            if (lops.on_play_heal_hp > 0)
            {
                player.HealLeader(lops.on_play_heal_hp, opponent);
            }
            if (lops.on_play_dmg_face > 0 && opponent != null && opponent.IsAlive)
            {
                opponent.TakeLeaderDamage(lops.on_play_dmg_face);
            }
            if (lops.on_play_dmg_enemy > 0 && opponent != null && opponent.slots != null)
            {
                var tgtSlot = FindStrongestEnemySlot(opponent);
                if (tgtSlot != null && tgtSlot.currentMonster != null)
                {
                    tgtSlot.currentMonster.TakeDamage(lops.on_play_dmg_enemy);
                    if (!tgtSlot.currentMonster.IsAlive)
                        HandleSpellMonsterDeath(opponent, player, tgtSlot);
                }
                else if (opponent.IsAlive)
                {
                    opponent.TakeLeaderDamage(lops.on_play_dmg_enemy);
                }
            }
            if (lops.on_play_dot_v > 0 && lops.on_play_dot_k > 0 && opponent != null && !IsSelfDotsBanned(player))
            {
                var tgtSlot = FindStrongestEnemySlot(opponent);
                if (tgtSlot != null && tgtSlot.currentMonster != null && !tgtSlot.currentMonster.statusImmune)
                {
                    var tm = tgtSlot.currentMonster;
                    if (lops.on_play_dot_k == 1) tm.burnDmg += lops.on_play_dot_v;
                    else if (lops.on_play_dot_k == 2 && tm.HasPassiveSubstr("Immunity to Poison") == null) tm.poisonDmg += lops.on_play_dot_v;
                    else if (lops.on_play_dot_k == 3 && !tm.IsBarrier) { tm.bleedDmg = 5; tm.bleedTurns = Mathf.Max(tm.bleedTurns, 3); }
                }
            }
            if ((lops.on_play_buff_atk > 0 || lops.on_play_buff_def > 0) && player.slots != null)
            {
                bool anyMatched = false;
                foreach (var s in player.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                        DoesUnitMatchOwnerLeader(s.currentMonster, player))
                    {
                        s.currentMonster.ApplyPermBuff(lops.on_play_buff_atk, lops.on_play_buff_def);
                        anyMatched = true;
                    }
                }
                if (!anyMatched)
                {
                    foreach (var s in player.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            s.currentMonster.ApplyPermBuff(lops.on_play_buff_atk, lops.on_play_buff_def);
                    }
                }
            }
            if (lops.on_play_spawn_def > 0)
            {
                var tok = SpawnRealCatalogMonster(player, opponent, lops.spawn_id, haste: false,
                    fallbackAtk: Mathf.Max(0, lops.on_play_spawn_atk), fallbackDef: lops.on_play_spawn_def,
                    fallbackName: $"{leaderCard.tribe} Guard", fallbackTribe: leaderCard.tribe ?? "",
                    overrideStats: true);
                if (tok != null)
                {
                    if (lops.on_play_spawn_atk <= 0)
                    {
                        tok.baseAtk = 0;
                        tok.tauntGranted = true;
                        tok.canAttack = false;
                    }
                    SyncLeaderDefAura(player);
                }
            }
            if (lops.on_play_mana_lock > 0 && opponent != null)
            {
                opponent.lockedManaNext = Mathf.Min(4, opponent.lockedManaNext + lops.on_play_mana_lock);
                BattleUIManager.Instance?.LogCombatMessage($"🔒 [{leaderCard.name}] locked -{lops.on_play_mana_lock} Mana on [{opponent.playerName}]'s next turn!", leaderCard);
            }
            if (lops.on_play_temp_mana > 0)
            {
                player.currentMana += lops.on_play_temp_mana;
            }
            if (lops.on_play_cleanse > 0 && player.slots != null)
            {
                foreach (var s in player.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var am = s.currentMonster;
                    am.burnDmg = 0; am.poisonDmg = 0; am.bleedDmg = 0;
                    am.frozenTurns = 0; am.silencedTurns = 0; am.rootedTurns = 0;
                    am.weakenedTurns = 0; am.weakenedAtkFlat = 0;
                    am.HealDefense(4);
                }
            }
            if (lops.on_play_disc_spells > 0 && player.hand != null)
            {
                foreach (var hc in player.hand)
                {
                    if (hc != null && hc.cardType == CardType.Spell)
                    {
                        int curD = player.exactCardManaDiscounts.TryGetValue(hc, out int cd) ? cd : 0;
                        player.exactCardManaDiscounts[hc] = Mathf.Min(4, curD + lops.on_play_disc_spells);
                    }
                }
            }
        }

        public static void ApplyLeaderStartOfTurn(PlayerState activePlayer, PlayerState otherPlayer)
        {
            if (activePlayer == null) return;
            activePlayer.leaderTribeSummonsTurn = 0;
            activePlayer.leaderSpellDiscUsedTurn = false;
            activePlayer.leaderHeavyManaTurn = false;
            activePlayer.leaderTribeSkillsTurn = 0;
            activePlayer.leaderAllSkillsTurn = 0;
            activePlayer.leaderSfNextSummonDisc = 0;
            // V5.0 Hive #810: snapshot opponent's weakest ally at start of active player's turn
            if (otherPlayer != null && otherPlayer.slots != null)
            {
                MonsterInstance wkAll = null, wkNon810 = null;
                foreach (var os in otherPlayer.slots)
                    if (os != null && os.IsOccupied && os.currentMonster != null && os.currentMonster.IsAlive)
                    {
                        var m = os.currentMonster;
                        if (wkAll == null || m.currentDef < wkAll.currentDef) wkAll = m;
                        if (m.hiddenStanceId != 163 && (wkNon810 == null || m.currentDef < wkNon810.currentDef)) wkNon810 = m;
                    }
                otherPlayer.hsWeakestAllyStartRef = wkNon810 ?? wkAll;
                otherPlayer.hsWeakestAllyDiedTurn = false;
                otherPlayer.hsOppGraveStartLen = activePlayer.graveyard != null ? activePlayer.graveyard.Count : 0;
                otherPlayer.hsOppSacOrDiscardTurn = false;
            }
            // V5.0 Bastion T7 Barrier (#768): barrier_aegis_turn_def — start of owner's turn grants weakest other ally +5 perm DEF
            if (activePlayer.slots != null)
            {
                foreach (var sl in activePlayer.slots)
                {
                    if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive || sl.currentMonster.silencedTurns > 0) continue;
                    var opsB = GetMonsterOps(sl.currentMonster.data);
                    if (opsB?.passives == null) continue;
                    foreach (var pa in opsB.passives)
                    {
                        if (pa.kind == "barrier_aegis_turn_def")
                        {
                            MonsterInstance wkA = null;
                            foreach (var os in activePlayer.slots)
                                if (os != null && os.IsOccupied && os.currentMonster != null && os.currentMonster != sl.currentMonster && os.currentMonster.IsAlive)
                                    if (wkA == null || os.currentMonster.currentDef < wkA.currentDef)
                                        wkA = os.currentMonster;
                            if (wkA != null) wkA.ApplyPermBuff(0, Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 5));
                        }
                        else if (pa.kind == "barrier_alpha_turn_leader_heal")
                        {
                            activePlayer.HealLeader(Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 8), otherPlayer);
                        }
                        else if (pa.kind == "barrier_alpha_adj_cleanse_heal")
                        {
                            int hvA = Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 8);
                            int bIdx = sl.slotIndex;
                            foreach (int adj in new[] { bIdx - 1, bIdx + 1 })
                                if (adj >= 0 && adj < activePlayer.slots.Length && activePlayer.slots[adj]?.currentMonster != null && activePlayer.slots[adj].currentMonster.IsAlive)
                                {
                                    activePlayer.slots[adj].currentMonster.CleanseAllDebuffs();
                                    activePlayer.slots[adj].currentMonster.HealDefense(hvA);
                                }
                        }
                        else if (pa.kind == "barrier_pyro_turn_burn_pulse" && otherPlayer != null && otherPlayer.slots != null)
                        {
                            bool anyBurn = false;
                            foreach (var es in otherPlayer.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && es.currentMonster.burnTurns > 0) { anyBurn = true; break; }
                            if (anyBurn) otherPlayer.TakeLeaderDamage(Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 4));
                        }
                        else if (pa.kind == "barrier_viper_turn_poison_weakest" && otherPlayer != null && otherPlayer.slots != null)
                        {
                            MonsterInstance wkVp = null;
                            foreach (var es in otherPlayer.slots)
                                if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier && es.currentMonster.poisonDmg <= 0 && !es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                                    if (wkVp == null || es.currentMonster.currentDef < wkVp.currentDef) wkVp = es.currentMonster;
                            if (wkVp != null) wkVp.poisonDmg = 3;
                        }
                        else if (pa.kind == "barrier_mirage_turn_stealth_weakest")
                        {
                            MonsterInstance wkMs = null;
                            foreach (var os in activePlayer.slots)
                                if (os?.currentMonster != null && os.currentMonster.IsAlive && !os.currentMonster.IsBarrier && !os.currentMonster.IsStealthed)
                                    if (wkMs == null || os.currentMonster.currentDef < wkMs.currentDef) wkMs = os.currentMonster;
                            if (wkMs != null) wkMs.stealthGranted = true;
                        }
                        else if (pa.kind == "barrier_hive_turn_swarm_def" && activePlayer.GetOccupiedSlotCount() >= 3)
                        {
                            int incH = Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 2);
                            int capH = Mathf.Max(incH, pa.cap > 0 ? pa.cap : 10);
                            foreach (var os in activePlayer.slots)
                                if (os?.currentMonster != null && os.currentMonster.IsAlive && os.currentMonster.hive970DefGained < capH)
                                {
                                    int addH = Mathf.Min(incH, capH - os.currentMonster.hive970DefGained);
                                    os.currentMonster.ApplyPermBuff(0, addH);
                                    os.currentMonster.hive970DefGained += addH;
                                }
                        }
                        else if (pa.kind == "barrier_reaper_turn_entomb" && GameManager.Instance != null && GameManager.Instance.currentTurn % 2 == 0)
                        {
                            HsEntombTopFromDeck(activePlayer);
                            activePlayer.HealLeader(Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 8), otherPlayer);
                        }
                    }
                }
            }
            if (!IsLeaderActiveForPlayer(activePlayer)) return;
            var lops = GetLeaderOps(activePlayer.activeLeader);
            if (lops == null) return;

            if (lops.aura_heal_hp > 0 && HasMatchingTribeAlly(activePlayer))
                activePlayer.HealLeader(lops.aura_heal_hp, otherPlayer);

            if (lops.aura_heal_def > 0 && activePlayer.slots != null)
            {
                foreach (var s in activePlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                        DoesUnitMatchOwnerLeader(s.currentMonster, activePlayer))
                    {
                        s.currentMonster.HealDefense(lops.aura_heal_def);
                    }
                }
            }

            if (lops.aura_cleanse_turn > 0 && activePlayer.slots != null)
            {
                foreach (var s in activePlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var m = s.currentMonster;
                    if (!DoesUnitMatchOwnerLeader(m, activePlayer)) continue;
                    m.burnDmg = 0; m.poisonDmg = 0; m.bleedDmg = 0;
                    m.frozenTurns = 0; m.silencedTurns = 0; m.rootedTurns = 0;
                    m.weakenedTurns = 0; m.weakenedAtkFlat = 0;
                    m.HealDefense(lops.aura_cleanse_turn);
                }
            }

            if (lops.aura_tribe_turn_mana > 0 && HasMatchingTribeAlly(activePlayer))
            {
                activePlayer.currentMana += lops.aura_tribe_turn_mana;
            }

            if (lops.aura_tribe_aether_ramp > 0 && activePlayer.slots != null)
            {
                int tCntR = 0;
                foreach (var s in activePlayer.slots)
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                        DoesUnitMatchOwnerLeader(s.currentMonster, activePlayer)) tCntR++;
                int mCap = GetPlayerManaCap(activePlayer);
                if (tCntR >= 2 && activePlayer.power < mCap)
                {
                    activePlayer.power = Mathf.Min(mCap, activePlayer.power + lops.aura_tribe_aether_ramp);
                    activePlayer.currentMana = Mathf.Min(mCap, activePlayer.currentMana + lops.aura_tribe_aether_ramp);
                }
            }

            if (lops.aura_banner_token > 0 && activePlayer.slots != null)
            {
                int aliveCount = CountAliveBoardMonsters(activePlayer);
                if (aliveCount <= 2)
                {
                    var tokInst = SpawnRealCatalogMonster(activePlayer, otherPlayer, lops.spawn_id, haste: false,
                        fallbackAtk: lops.aura_banner_token, fallbackDef: lops.aura_banner_token + 2,
                        fallbackName: $"{activePlayer.activeLeader.tribe} Banner",
                        fallbackTribe: activePlayer.activeLeader.tribe ?? "");
                    if (tokInst != null)
                        SyncLeaderDefAura(activePlayer);
                }
            }

            // V4.5 Dual-Passive Leader System (tribe_passive 75% + sf_passive 25%) — Turn Start
            string tk = lops.tribe_passive != null ? (lops.tribe_passive.kind ?? "") : "";
            string sk = lops.sf_passive != null ? (lops.sf_passive.kind ?? "") : "";
            if (tk == "turn_grant_blood_siphon_one" && activePlayer.slots != null)
            {
                foreach (var s in activePlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var m = s.currentMonster;
                    if (DoesUnitMatchOwnerLeader(m, activePlayer) && !m.IsBarrier && !m.HasActiveBloodSiphon() && !m.HasActiveLeech())
                    {
                        m.TryGrantBloodSiphon(MonsterInstance.FixedBloodSiphonPct);
                        break;
                    }
                }
            }
            else if (tk == "turn_grant_leech_one" && activePlayer.slots != null)
            {
                foreach (var s in activePlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var m = s.currentMonster;
                    if (DoesUnitMatchOwnerLeader(m, activePlayer) && !m.IsBarrier && !m.HasActiveLeech() && !m.HasActiveBloodSiphon())
                    {
                        m.TryGrantLeech(MonsterInstance.FixedLeechPct);
                        break;
                    }
                }
            }
            else if (tk == "turn_start_heal_leader")
            {
                int amt = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 10;
                if (sk == "sf_presence_bonus_leader_heal" && activePlayer.slots != null)
                {
                    foreach (var s in activePlayer.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                            DoesUnitMatchOwnerSubFaction(s.currentMonster, activePlayer))
                        {
                            amt += lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 5;
                            break;
                        }
                    }
                }
                if (amt > 0) activePlayer.HealLeader(amt, otherPlayer);
            }
            if (sk == "sf_turn_start_heal_def" && activePlayer.slots != null)
            {
                int hv = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3;
                foreach (var s in activePlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                        DoesUnitMatchOwnerSubFaction(s.currentMonster, activePlayer))
                    {
                        s.currentMonster.HealDefense(hv);
                    }
                }
            }
            else if (sk == "sf_turn_grant_blood_siphon_rand" && activePlayer.slots != null)
            {
                var eligSf = new List<MonsterInstance>();
                foreach (var s in activePlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var m = s.currentMonster;
                    if (DoesUnitMatchOwnerSubFaction(m, activePlayer) && !m.IsBarrier && !m.HasActiveLeech() && !m.HasActiveBloodSiphon())
                        eligSf.Add(m);
                }
                if (eligSf.Count > 0)
                {
                    var pick = eligSf[UnityEngine.Random.Range(0, eligSf.Count)];
                    pick.TryGrantBloodSiphon(MonsterInstance.FixedBloodSiphonPct);
                }
            }
            else if (sk == "sf_turn_cleanse_one" && activePlayer.slots != null)
            {
                int curRound = GetCurrentFullRound();
                if (activePlayer.leaderCleanseTurn != curRound)
                {
                    foreach (var s in activePlayer.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                            DoesUnitMatchOwnerSubFaction(s.currentMonster, activePlayer) &&
                            s.currentMonster.CleanseAllDebuffs())
                        {
                            activePlayer.leaderCleanseTurn = curRound;
                            break;
                        }
                    }
                }
            }
            if (tk == "turn_start_temp_mana_if_tribe" && HasMatchingTribeAlly(activePlayer))
            {
                activePlayer.currentMana += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1);
            }
            else if (tk == "turn_start_aoe_enemies_if_tribe" && HasMatchingTribeAlly(activePlayer) && otherPlayer != null && otherPlayer.slots != null)
            {
                int aoeD = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2;
                foreach (var es in otherPlayer.slots)
                {
                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                    {
                        es.currentMonster.TakeDamage(aoeD);
                        if (!es.currentMonster.IsAlive)
                            CombatSystem.Instance?.HandleMonsterDeath(otherPlayer, activePlayer, es.slotIndex, es.currentMonster, null);
                    }
                }
            }
            else if (tk == "turn_start_strongest_tribe_perm_def" && HasMatchingTribeAlly(activePlayer) && activePlayer.slots != null)
            {
                MonsterInstance strongest = null;
                int bestPow = -1;
                foreach (var s in activePlayer.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    var m = s.currentMonster;
                    if (!DoesUnitMatchOwnerLeader(m, activePlayer)) continue;
                    int pow = m.baseAtk + m.bonusAtk + m.currentDef;
                    if (pow > bestPow) { bestPow = pow; strongest = m; }
                }
                if (strongest != null)
                    strongest.AddBonusDef(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2);
            }
            else if (tk == "turn_start_2t_copy_opp_grave" && HasMatchingTribeAlly(activePlayer) &&
                     otherPlayer != null && otherPlayer.graveyard != null &&
                     activePlayer.hand != null && activePlayer.hand.Count < activePlayer.maxHandSize)
            {
                int curRgc = GetCurrentFullRound();
                if ((curRgc - activePlayer.leaderGraveCopyTurn) >= 2)
                {
                    CardData lastOppMon = null;
                    for (int gi = otherPlayer.graveyard.Count - 1; gi >= 0; gi--)
                    {
                        if (otherPlayer.graveyard[gi] != null && otherPlayer.graveyard[gi].cardType == CardType.Monster)
                        {
                            lastOppMon = otherPlayer.graveyard[gi];
                            break;
                        }
                    }
                    if (lastOppMon != null)
                    {
                        activePlayer.leaderGraveCopyTurn = curRgc;
                        activePlayer.AddCardToHandWithBurnLimit(lastOppMon);
                        activePlayer.copiedHandCards.Add(lastOppMon);
                    }
                }
            }
            else if (tk == "turn_start_le2_spawn_tribe_t1_vanilla" && HasMatchingTribeAlly(activePlayer))
            {
                if (CountAliveBoardMonsters(activePlayer) <= (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2))
                {
                    SpawnVanillaCatalogTier1(activePlayer, otherPlayer, activePlayer.activeLeader.tribe ?? "Undead", 0);
                }
            }
            else if (tk == "turn_start_2t_return_best_tribe_grave" && HasMatchingTribeAlly(activePlayer) && activePlayer.graveyard != null)
            {
                int curRbg = GetCurrentFullRound();
                if ((curRbg - activePlayer.leaderBestGraveTurn) >= 2 && activePlayer.hand != null && activePlayer.hand.Count < activePlayer.maxHandSize)
                {
                    CardData bestG = null; int bestScore = -1;
                    foreach (var gc in activePlayer.graveyard)
                    {
                        if (gc != null && gc.cardType == CardType.Monster && string.Equals(gc.tribe, activePlayer.activeLeader.tribe, StringComparison.OrdinalIgnoreCase))
                        {
                            int sc = gc.cost * 1000 + gc.atk + gc.def;
                            if (sc > bestScore) { bestScore = sc; bestG = gc; }
                        }
                    }
                    if (bestG != null && GameManager.Instance != null)
                    {
                        var retC = GameManager.Instance.CloneCardById(bestG.id);
                        if (retC != null)
                        {
                            activePlayer.leaderBestGraveTurn = curRbg;
                            retC.cost = Mathf.Max(0, retC.cost - (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1));
                            activePlayer.AddCardToHandWithBurnLimit(retC);
                            OnGraveyardRecovered(activePlayer);
                        }
                    }
                }
            }
            else if (tk == "turn_start_poison_strongest_opp" && HasMatchingTribeAlly(activePlayer) && !IsSelfDotsBanned(activePlayer) && otherPlayer != null && otherPlayer.slots != null)
            {
                MonsterInstance nonP = null; int bestNp = -1;
                MonsterInstance anyE = null; int bestAny = -1;
                int anySlot = -1;
                foreach (var es in otherPlayer.slots)
                {
                    if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.IsSpy) continue;
                    var em = es.currentMonster;
                    int pow = em.baseAtk + em.bonusAtk + em.currentDef;
                    if (em.poisonDmg <= 0 && pow > bestNp) { bestNp = pow; nonP = em; }
                    if (pow > bestAny) { bestAny = pow; anyE = em; anySlot = es.slotIndex; }
                }
                if (nonP != null)
                {
                    if (!nonP.statusImmune && nonP.HasPassiveSubstr("Immunity to Poison") == null && !IsUnitImmuneToPoisonBleed(otherPlayer, nonP))
                        nonP.poisonDmg = 3;
                }
                else if (anyE != null)
                {
                    anyE.TakeDamage(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
                    if (!anyE.IsAlive && anySlot >= 0)
                        CombatSystem.Instance?.HandleMonsterDeath(otherPlayer, activePlayer, anySlot, anyE, null);
                }
            }
        }

        public static float GetLeaderEvasionChance(PlayerState defenderOwner, MonsterInstance defender)
        {
            if (!DoesUnitMatchOwnerLeader(defender, defenderOwner)) return 0f;
            var lops = GetLeaderOps(defenderOwner.activeLeader);
            int ev = (lops != null && lops.aura_evasion > 0) ? lops.aura_evasion : 0;
            if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_evasion_pct")
                ev += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 12);
            return ev > 0 ? (ev / 100f) : 0f;
        }

        public static void OnPlayerPlayedCopiedCard(PlayerState player)
        {
            if (player == null || !IsLeaderActiveForPlayer(player) || !HasMatchingTribeAlly(player)) return;
            var lops = GetLeaderOps(player.activeLeader);
            if (lops == null || lops.tribe_passive == null || lops.tribe_passive.kind != "first_copied_play_refund_draw") return;
            int curR = GetCurrentFullRound();
            if (player.leaderCopiedPlayTurn == curR) return;
            player.leaderCopiedPlayTurn = curR;
            player.currentMana += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1);
            if (!IsExtraDrawBanned(player) && player.denyDrawSacTurns <= 0)
                player.DrawCard();
        }

        public static void OnPlayerExtraCardDrawn(PlayerState drawer, CardData drawnCard)
        {
            if (drawer == null || drawnCard == null) return;
            var gm = GameManager.Instance;
            var opp = gm != null ? (drawer == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            if (opp != null)
            {
                bool drawerIsActive = (drawer == gm.humanPlayer && gm.isPlayerTurn) || (drawer == gm.aiPlayer && !gm.isPlayerTurn);
                if (drawerIsActive) TryTriggerHiddenStances(opp, drawer, "extra_draw");
            }
            if (opp == null || !IsLeaderActiveForPlayer(opp) || opp.slots == null || opp.hand == null || opp.hand.Count >= opp.maxHandSize) return;
            var olops = GetLeaderOps(opp.activeLeader);
            if (olops == null || olops.sf_passive == null || olops.sf_passive.kind != "sf_opp_extra_draw_copy_once") return;
            int curR = GetCurrentFullRound();
            if (opp.leaderOppXDrawCopyTurn == curR) return;
            foreach (var sl in opp.slots)
            {
                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                    DoesUnitMatchOwnerSubFaction(sl.currentMonster, opp))
                {
                    opp.leaderOppXDrawCopyTurn = curR;
                    opp.AddCardToHandWithBurnLimit(drawnCard);
                    opp.copiedHandCards.Add(drawnCard);
                    break;
                }
            }
        }

        public static int ModifyLeaderIncomingCommanderDamage(PlayerState victim, int damage)
        {
            if (victim == null || damage <= 0 || !IsLeaderActiveForPlayer(victim) || !HasMatchingTribeAlly(victim))
                return damage;
            var lops = GetLeaderOps(victim.activeLeader);
            if (lops != null && lops.tribe_passive != null &&
                (lops.tribe_passive.kind == "aura_reduce_leader_dmg_if_tribe" || lops.tribe_passive.kind == "aura_reduce_commander_dmg"))
            {
                return Mathf.Max(1, damage - (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3));
            }
            return damage;
        }

        public static bool IsUnitImmuneToBurnFreeze(PlayerState owner, MonsterInstance unit)
        {
            if (owner == null || unit == null || !IsLeaderActiveForPlayer(owner)) return false;
            var lops = GetLeaderOps(owner.activeLeader);
            return lops != null && lops.sf_passive != null && lops.sf_passive.kind == "sf_immune_burn_freeze" &&
                   DoesUnitMatchOwnerSubFaction(unit, owner);
        }

        public static int GetLeaderIncomingReduction(PlayerState defenderOwner, MonsterInstance defender)
        {
            if (!DoesUnitMatchOwnerLeader(defender, defenderOwner)) return 0;
            var lops = GetLeaderOps(defenderOwner.activeLeader);
            return (lops != null && lops.aura_dmg_reduce > 0) ? lops.aura_dmg_reduce : 0;
        }

        /// <summary>
        /// Applies Leader-specific combat reduction, spell/skill tribe aura reduction, and Sub-Faction active skill damage cap.
        /// </summary>
        public static int ApplyLeaderIncomingDefenseMods(PlayerState defenderOwner, MonsterInstance victim, int dmg, bool isCombat, bool isSpell, bool covIgnoreRed)
        {
            if (covIgnoreRed || dmg <= 0 || defenderOwner == null || victim == null || !IsLeaderActiveForPlayer(defenderOwner))
                return Mathf.Max(0, dmg);

            var lops = GetLeaderOps(defenderOwner.activeLeader);
            if (lops == null) return dmg;

            if (isCombat && lops.sf_passive != null &&
                (lops.sf_passive.kind == "sf_dmg_reduce_flat" || lops.sf_passive.kind == "sf_combat_dmg_reduce") &&
                DoesUnitMatchOwnerSubFaction(victim, defenderOwner))
            {
                dmg = Mathf.Max(1, dmg - (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2));
            }

            if (!isCombat && !isSpell && lops.sf_passive != null && lops.sf_passive.kind == "sf_skill_dmg_cap" &&
                DoesUnitMatchOwnerSubFaction(victim, defenderOwner))
            {
                dmg = Mathf.Min(dmg, lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 8);
            }

            if (!isCombat && lops.tribe_passive != null &&
                (lops.tribe_passive.kind == "aura_reduce_spell_skill_dmg_if_tribe" || lops.tribe_passive.kind == "aura_reduce_skill_spell_dmg_if_tribe") &&
                HasMatchingTribeAlly(defenderOwner))
            {
                dmg = Mathf.Max(1, dmg - (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3));
            }
            else if (!isCombat && lops.tribe_passive != null && lops.tribe_passive.kind == "aura_3plus_board_aoe_reduce_50" &&
                     HasMatchingTribeAlly(defenderOwner) && CountAliveBoardMonsters(defenderOwner) >= 3)
            {
                dmg = Mathf.Max(1, dmg - StrictRoundPct(dmg, lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 50));
            }

            return Mathf.Max(0, dmg);
        }

        /// <summary>
        /// Reflects Leader Sub-Faction damage back to the enemy active-skill caster when an ally takes active skill damage.
        /// </summary>
        public static void OnAllyTookActiveSkillDamage(PlayerState defenderOwner, PlayerState attackerOwner, MonsterInstance caster)
        {
            if (defenderOwner == null || attackerOwner == null || defenderOwner == attackerOwner || caster == null || !caster.IsAlive)
                return;
            if (!IsLeaderActiveForPlayer(defenderOwner) || defenderOwner.slots == null)
                return;

            var lops = GetLeaderOps(defenderOwner.activeLeader);
            if (lops == null || lops.sf_passive == null ||
                (lops.sf_passive.kind != "sf_on_ally_skill_dmg_reflect_leader" &&
                 lops.sf_passive.kind != "sf_on_ally_skill_dmg_reflect_caster"))
                return;

            bool hasSf = false;
            foreach (var sl in defenderOwner.slots)
            {
                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                    DoesUnitMatchOwnerSubFaction(sl.currentMonster, defenderOwner))
                {
                    hasSf = true;
                    break;
                }
            }
            if (!hasSf) return;

            int refDmg = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4;
            caster.TakeDamage(refDmg);
            if (!caster.IsAlive)
            {
                int casterSlot = caster.currentSlot != null ? caster.currentSlot.slotIndex : -1;
                if (casterSlot < 0 && attackerOwner.slots != null)
                {
                    for (int i = 0; i < attackerOwner.slots.Length; i++)
                    {
                        if (attackerOwner.slots[i] != null && attackerOwner.slots[i].currentMonster == caster)
                        {
                            casterSlot = i;
                            break;
                        }
                    }
                }
                if (casterSlot >= 0)
                    CombatSystem.Instance?.HandleMonsterDeath(attackerOwner, defenderOwner, casterSlot, caster, null);
            }
        }

        public static int GetLeaderEnemyDreadPenalty(PlayerState opponent)
        {
            if (!HasMatchingTribeAlly(opponent)) return 0;
            var lops = GetLeaderOps(opponent.activeLeader);
            return (lops != null && lops.aura_weaken_opp > 0) ? lops.aura_weaken_opp : 0;
        }

        public static int GetLeaderSkillManaDiscount(PlayerState owner, MonsterInstance unit)
        {
            int disc = 0;
            if (DoesUnitMatchOwnerLeader(unit, owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null && lops.aura_skill_disc > 0) disc += lops.aura_skill_disc;
                if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "first_tribe_skill_cost_disc" &&
                    owner.leaderTribeSkillsTurn == 0)
                    disc += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1);
            }
            var gm = GameManager.Instance;
            var opp = gm != null ? (owner == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            if (opp != null && IsLeaderActiveForPlayer(opp))
            {
                var olops = GetLeaderOps(opp.activeLeader);
                if (olops != null && olops.tribe_passive != null && olops.tribe_passive.kind == "aura_opp_skill_tax" &&
                    HasMatchingTribeAlly(opp))
                {
                    disc -= (olops.tribe_passive.v1 > 0 ? olops.tribe_passive.v1 : 1);
                }
            }
            return disc;
        }

        public static int GetLeaderSkillPowerBonus(PlayerState owner, MonsterInstance unit)
        {
            if (!DoesUnitMatchOwnerLeader(unit, owner)) return 0;
            var lops = GetLeaderOps(owner.activeLeader);
            int bonus = (lops != null && lops.aura_skill_power > 0) ? lops.aura_skill_power : 0;
            if (lops != null && lops.sf_passive != null && lops.sf_passive.kind == "sf_skill_power_bonus" &&
                DoesUnitMatchOwnerSubFaction(unit, owner))
                bonus += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4);
            if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_skill_dmg_bonus")
                bonus += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
            return bonus;
        }

        public static int GetLeaderSkillBuffHealAmp(PlayerState owner, MonsterInstance unit)
        {
            if (owner == null || unit == null || !DoesUnitMatchOwnerLeader(unit, owner)) return 0;
            var lops = GetLeaderOps(owner.activeLeader);
            if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_skill_buff_heal_amp")
                return lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2;
            return 0;
        }

        public static int GetLeaderSkillCcBonusRounds(PlayerState owner, MonsterInstance unit)
        {
            int extra = 0;
            if (owner != null && unit != null && DoesUnitMatchOwnerLeader(unit, owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_skill_cc_dur_plus_1")
                    extra += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1);
            }
            if (owner != null && IsCovenantActiveForPlayer(owner))
            {
                var covCc = GetCovenantOps(owner.activeCovenant);
                if (covCc != null && covCc.cov_skill_debuffs_plus1_round)
                    extra += 1;
            }
            return extra;
        }

        public static int ApplyCovenantSkillPowerScale(PlayerState owner, int baseVal)
        {
            if (baseVal <= 0 || owner == null || !IsCovenantActiveForPlayer(owner)) return baseVal;
            var covSp = GetCovenantOps(owner.activeCovenant);
            if (covSp != null && covSp.cov_skill_power_plus_50pct > 0)
                return baseVal + Mathf.Max(1, StrictRoundPct(baseVal, covSp.cov_skill_power_plus_50pct));
            return baseVal;
        }

        public static void OnMonsterActiveSkillUsed(PlayerState owner, PlayerState opponent, MonsterInstance unit, int resolvedSkillIdx)
        {
            if (owner == null || unit == null) return;
            owner.leaderAllSkillsTurn++;
            if (IsCovenantActiveForPlayer(owner))
            {
                var covSkH = GetCovenantOps(owner.activeCovenant);
                if (covSkH != null)
                {
                    if (covSkH.self_hp_on_spell_skill > 0)
                        owner.TakeLeaderDamage(covSkH.self_hp_on_spell_skill);
                    if (covSkH.self_hp_on_skill_use > 0)
                        owner.TakeLeaderDamage(covSkH.self_hp_on_skill_use);
                    if (covSkH.self_skill_user_skip_attack)
                    {
                        unit.canAttack = false;
                    }
                    if (covSkH.self_skill_costs_2_def > 0 && unit.IsAlive)
                        unit.TakeDamage(covSkH.self_skill_costs_2_def);
                    if (covSkH.cov_first_skill_turn_refund_1m > 0 && owner.leaderAllSkillsTurn == 1)
                        owner.currentMana += covSkH.cov_first_skill_turn_refund_1m;
                    if (covSkH.cov_first_skill_silence_immune_1r && owner.leaderAllSkillsTurn == 1 && unit.IsAlive)
                        unit.abilityImmuneTurns = Mathf.Max(unit.abilityImmuneTurns, 1);
                    if (covSkH.cov_every_2_skills_draw1_and_1m > 0 && owner.leaderAllSkillsTurn % covSkH.cov_every_2_skills_draw1_and_1m == 0)
                    {
                        if (!IsExtraDrawBanned(owner) && owner.denyDrawSacTurns <= 0) owner.DrawCard();
                        owner.currentMana += 1;
                    }
                    if (covSkH.cov_all_skills_cost_1_and_12_face > 0 && opponent != null)
                        opponent.TakeLeaderDamage(covSkH.cov_all_skills_cost_1_and_12_face);
                }
            }
            if (!IsLeaderActiveForPlayer(owner)) return;
            var lops = GetLeaderOps(owner.activeLeader);
            if (lops == null) return;
            int curR = GetCurrentFullRound();
            bool isTr = DoesUnitMatchOwnerLeader(unit, owner);
            bool isSf = DoesUnitMatchOwnerSubFaction(unit, owner);
            if (isTr)
            {
                owner.leaderTribeSkillsTurn++;
                if (lops.tribe_passive != null)
                {
                    if (lops.tribe_passive.kind == "tribe_skill_use_draw_once" && owner.leaderSkillDrawTurn != curR &&
                        !IsExtraDrawBanned(owner) && owner.denyDrawSacTurns <= 0)
                    {
                        owner.leaderSkillDrawTurn = curR;
                        owner.DrawCard();
                    }
                    else if (lops.tribe_passive.kind == "tribe_skill_use_refund_mana_once" && owner.leaderSkillManaRefTurn != curR)
                    {
                        owner.leaderSkillManaRefTurn = curR;
                        owner.currentMana += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1);
                    }
                }
            }
            if (lops.tribe_passive != null && lops.tribe_passive.kind == "second_skill_turn_allies_perm_atk_def" &&
                owner.leaderAllSkillsTurn == 2 && owner.leader2ndSkillBuffTurn != curR && HasMatchingTribeAlly(owner) && owner.slots != null)
            {
                owner.leader2ndSkillBuffTurn = curR;
                int b2a = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2;
                int b2d = lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 2;
                foreach (var sl in owner.slots)
                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive)
                        sl.currentMonster.ApplyPermBuff(b2a, b2d);
            }
            if (isSf && lops.sf_passive != null)
            {
                string sfk = lops.sf_passive.kind;
                if (sfk == "sf_skill_use_self_def_and_leader_heal_once" && owner.leaderSfSkillDefHealTurn != curR)
                {
                    owner.leaderSfSkillDefHealTurn = curR;
                    if (unit.IsAlive) unit.AddBonusDef(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2);
                    owner.HealLeader(lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 6, opponent);
                }
                else if (sfk == "sf_first_skill_recast_once" && owner.leaderSfRecastTurn != curR && resolvedSkillIdx >= 0)
                {
                    owner.leaderSfRecastTurn = curR;
                    if (unit.activeUseCountsThisTurn != null && resolvedSkillIdx < unit.activeUseCountsThisTurn.Count && unit.activeUseCountsThisTurn[resolvedSkillIdx] > 0)
                        unit.activeUseCountsThisTurn[resolvedSkillIdx]--;
                    if (unit.activeUsedThisTurn != null && resolvedSkillIdx < unit.activeUsedThisTurn.Count)
                        unit.activeUsedThisTurn[resolvedSkillIdx] = false;
                }
                else if (sfk == "sf_skill_use_weaken_strongest_opp_once" && owner.leaderSfSkillWeakenTurn != curR && opponent != null && opponent.slots != null)
                {
                    MonsterInstance stEw = null;
                    foreach (var es in opponent.slots)
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.IsSpy || es.currentMonster.IsBarrier) continue;
                        if (stEw == null || (es.currentMonster.baseAtk + es.currentMonster.bonusAtk) > (stEw.baseAtk + stEw.bonusAtk)) stEw = es.currentMonster;
                    }
                    if (stEw != null)
                    {
                        owner.leaderSfSkillWeakenTurn = curR;
                        stEw.baseAtk = Mathf.Max(0, stEw.baseAtk - (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2));
                    }
                }
                else if (sfk == "sf_skill_use_next_summon_disc_once" && owner.leaderSfNextSummonDiscTurn != curR)
                {
                    owner.leaderSfNextSummonDiscTurn = curR;
                    owner.leaderSfNextSummonDisc = Mathf.Max(owner.leaderSfNextSummonDisc, lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                }
                else if (sfk == "sf_skill_use_self_perm_atk_def_once" && owner.leaderSfSkillSelfBuffTurn != curR && unit.IsAlive)
                {
                    owner.leaderSfSkillSelfBuffTurn = curR;
                    unit.ApplyPermBuff(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2, lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 2);
                }
            }
        }

        public static int GetOpponentLeaderBurnBonus(PlayerState victim)
        {
            var gm = GameManager.Instance;
            var opp = gm != null ? (victim == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            if (opp == null) return 0;
            int extra = 0;
            if (IsCovenantActiveForPlayer(opp))
            {
                var ocovB = GetCovenantOps(opp.activeCovenant);
                if (ocovB != null && ocovB.cov_double_burn_dmg) extra += 6;
            }
            if (!IsLeaderActiveForPlayer(opp) || opp.slots == null) return extra;
            var olops = GetLeaderOps(opp.activeLeader);
            if (olops == null || olops.sf_passive == null || olops.sf_passive.kind != "sf_bonus_burn_dmg") return extra;
            foreach (var sl in opp.slots)
            {
                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                    DoesUnitMatchOwnerSubFaction(sl.currentMonster, opp))
                    return extra + (olops.sf_passive.v1 > 0 ? olops.sf_passive.v1 : 2);
            }
            return extra;
        }

        public static int GetOpponentLeaderPoisonBonus(PlayerState victim)
        {
            var gm = GameManager.Instance;
            var opp = gm != null ? (victim == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            if (opp == null) return 0;
            int extraP = 0;
            if (IsCovenantActiveForPlayer(opp))
            {
                var ocovP = GetCovenantOps(opp.activeCovenant);
                if (ocovP != null && ocovP.cov_dot_uncleanse_double_tick) extraP += 3;
            }
            if (!IsLeaderActiveForPlayer(opp) || opp.slots == null) return extraP;
            var olops = GetLeaderOps(opp.activeLeader);
            if (olops == null || olops.sf_passive == null || olops.sf_passive.kind != "sf_bonus_poison_dmg") return extraP;
            foreach (var sl in opp.slots)
            {
                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                    DoesUnitMatchOwnerSubFaction(sl.currentMonster, opp))
                    return extraP + (olops.sf_passive.v1 > 0 ? olops.sf_passive.v1 : 2);
            }
            return extraP;
        }

        public static bool IsUnitImmuneToPoisonBleed(PlayerState owner, MonsterInstance unit)
        {
            if (owner == null || unit == null || !IsLeaderActiveForPlayer(owner)) return false;
            var lops = GetLeaderOps(owner.activeLeader);
            return lops != null && lops.sf_passive != null && lops.sf_passive.kind == "sf_immune_poison_bleed" &&
                   DoesUnitMatchOwnerSubFaction(unit, owner);
        }

        public static void OnEnemyTookPoisonOrBleedDamage(PlayerState victim)
        {
            var gm = GameManager.Instance;
            var att = gm != null ? (victim == gm.humanPlayer ? gm.aiPlayer : gm.humanPlayer) : null;
            if (att == null || !IsLeaderActiveForPlayer(att) || att.slots == null) return;
            var lops = GetLeaderOps(att.activeLeader);
            if (lops == null || lops.sf_passive == null || lops.sf_passive.kind != "sf_dot_tick_heal_weakest_once") return;
            int curR = GetCurrentFullRound();
            if (att.leaderDotHealTurn == curR) return;
            bool hasSf = false;
            MonsterInstance weakest = null;
            foreach (var sl in att.slots)
            {
                if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive) continue;
                var m = sl.currentMonster;
                if (DoesUnitMatchOwnerSubFaction(m, att)) hasSf = true;
                if (m.currentDef < m.baseDef && (weakest == null || m.currentDef < weakest.currentDef))
                    weakest = m;
            }
            if (hasSf && weakest != null)
            {
                weakest.HealDefense(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3);
                att.leaderDotHealTurn = curR;
            }
        }

        public static int GetLeaderSpellPowerBonus(PlayerState owner)
        {
            if (!HasMatchingTribeAlly(owner)) return 0;
            var lops = GetLeaderOps(owner.activeLeader);
            int spL = (lops != null && lops.aura_spell_power > 0) ? lops.aura_spell_power : 0;
            if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "aura_tribe_spell_power")
                spL += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 4);
            return spL;
        }

        public static int ModifyLeaderOutgoingAttack(PlayerState attackerOwner, MonsterInstance attacker, MonsterInstance defender, int atkPower)
        {
            if (defender != null && DoesUnitMatchOwnerLeader(attacker, attackerOwner))
            {
                var lops = GetLeaderOps(attackerOwner.activeLeader);
                if (lops != null)
                {
                    if (lops.aura_anti_barrier > 0 && (defender.IsBarrier || IsMonsterTaunt(defender)))
                        atkPower += lops.aura_anti_barrier;
                    if (defender.IsBarrier && lops.sf_passive != null && lops.sf_passive.kind == "sf_bonus_vs_barrier" &&
                        DoesUnitMatchOwnerSubFaction(attacker, attackerOwner))
                        atkPower += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 5);
                    if (defender.bleedDmg > 0 && lops.sf_passive != null && lops.sf_passive.kind == "sf_bonus_vs_bleeding" &&
                        DoesUnitMatchOwnerSubFaction(attacker, attackerOwner))
                        atkPower += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4);
                    if (attacker.skillsUsedThisTurn > 0 && lops.tribe_passive != null &&
                        lops.tribe_passive.kind == "tribe_post_skill_attack_bonus_once" &&
                        attackerOwner.leaderPostSkillAtkTurn != GetCurrentFullRound())
                    {
                        attackerOwner.leaderPostSkillAtkTurn = GetCurrentFullRound();
                        atkPower += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 5);
                    }
                    if (attackerOwner.spellsPlayedThisTurn > 0 && lops.sf_passive != null &&
                        lops.sf_passive.kind == "sf_post_spell_first_attack_bonus_once" &&
                        attackerOwner.leaderSfPostSpellAtkTurn != GetCurrentFullRound() &&
                        DoesUnitMatchOwnerSubFaction(attacker, attackerOwner))
                    {
                        attackerOwner.leaderSfPostSpellAtkTurn = GetCurrentFullRound();
                        atkPower += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4);
                    }
                }
            }
            if (defender != null && (defender.poisonDmg > 0 || defender.bleedDmg > 0) && IsCovenantActiveForPlayer(attackerOwner))
            {
                var covDv = GetCovenantOps(attackerOwner.activeCovenant);
                if (covDv != null && covDv.cov_dot_enemy_vuln_25 > 0)
                    atkPower += Mathf.Max(1, StrictRoundPct(atkPower, covDv.cov_dot_enemy_vuln_25));
            }
            if (attacker != null && IsCovenantActiveForPlayer(attackerOwner))
            {
                var covAt = GetCovenantOps(attackerOwner.activeCovenant);
                if (covAt != null && covAt.cov_strike_with_def && !attacker.IsBarrier)
                    atkPower = attacker.currentDef;
                else if (covAt != null && covAt.freeze_self_base_atk)
                    atkPower = Mathf.Min(atkPower, attacker.OrigBaseAtk);
                attackerOwner.attacksMadeTurn++;
                if (covAt != null && covAt.cov_turn_start_fill_t12_and_5atk_2x && attackerOwner.attacksMadeTurn >= 5)
                    atkPower *= 2;
                if (covAt != null && covAt.self_combat_atk_halved > 0 && atkPower > 0)
                    atkPower = Mathf.Max(1, StrictRoundPct(atkPower, 100 - covAt.self_combat_atk_halved));
            }
            return Mathf.Max(0, atkPower);
        }

        public static void OnLeaderCombatHitDealt(PlayerState attackerOwner, MonsterInstance attacker, PlayerState defenderOwner, MonsterInstance defender, int dmgDealt)
        {
            if (dmgDealt > 0 && attacker != null && attacker.IsAlive && IsCovenantActiveForPlayer(attackerOwner))
            {
                var covCa = GetCovenantOps(attackerOwner.activeCovenant);
                if (covCa != null && covCa.cov_combat_survive_full_def && attacker.currentDef < attacker.baseDef)
                    attacker.HealDefense(attacker.baseDef);
                if (covCa != null && covCa.cov_combat_inflicts_poison && defender != null && defender.IsAlive && !IsUnitImmuneToPoisonBleed(defenderOwner, defender))
                    defender.poisonDmg = 3;
            }
            if (dmgDealt > 0 && defender != null && defender.IsAlive && IsCovenantActiveForPlayer(defenderOwner))
            {
                var covCd = GetCovenantOps(defenderOwner.activeCovenant);
                if (covCd != null && covCd.cov_combat_survive_full_def && defender.currentDef < defender.baseDef)
                    defender.HealDefense(defender.baseDef);
                if (covCd != null && covCd.cov_combat_inflicts_poison && attacker != null && attacker.IsAlive && !IsUnitImmuneToPoisonBleed(attackerOwner, attacker))
                    attacker.poisonDmg = 3;
                if (covCd != null && covCd.cov_double_counter_and_barrier_ref50)
                {
                    if (defender.IsBarrier)
                    {
                        int refB = Mathf.Max(1, StrictRoundPct(dmgDealt, 50));
                        if (attacker != null && attacker.IsAlive) attacker.TakeDamage(refB);
                        attackerOwner?.TakeLeaderDamage(refB);
                    }
                    else if (attacker != null && attacker.IsAlive && defender.baseAtk > 0)
                    {
                        attacker.TakeDamage(defender.baseAtk + defender.bonusAtk);
                    }
                }
                if (covCd != null && covCd.cov_lone_colossus_taunt_2x_cap15_ref50)
                {
                    int refLc = Mathf.Max(1, StrictRoundPct(dmgDealt, 50));
                    if (attacker != null && attacker.IsAlive) attacker.TakeDamage(refLc);
                    attackerOwner?.TakeLeaderDamage(refLc);
                }
            }
            if (dmgDealt > 0 && attacker != null && DoesUnitMatchOwnerLeader(attacker, attackerOwner))
            {
                var lops = GetLeaderOps(attackerOwner.activeLeader);
                if (lops != null)
                {
                    if (attacker.IsAlive && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_attack_survive_perm_def")
                    {
                        attacker.AddBonusDef(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2);
                    }
                    if (lops.aura_leech > 0 && !attacker.HasActiveBloodSiphon() && !attacker.HasActiveLeech())
                    {
                        int auraLeechHeal = Mathf.Max(1, Mathf.RoundToInt(dmgDealt * MonsterInstance.FixedLeechPct / 100f));
                        attackerOwner.HealLeader(auraLeechHeal, defenderOwner);
                    }
                    if (defender == null)
                    {
                        int curR = GetCurrentFullRound();
                        if (attackerOwner.leaderFaceHitTurn != curR)
                        {
                            bool hasFhDraw = lops.tribe_passive != null && lops.tribe_passive.kind == "first_face_hit_draw";
                            bool hasFhBank = lops.sf_passive != null && lops.sf_passive.kind == "sf_face_hit_bank_mana" &&
                                             DoesUnitMatchOwnerSubFaction(attacker, attackerOwner);
                            if (hasFhDraw || hasFhBank)
                            {
                                attackerOwner.leaderFaceHitTurn = curR;
                                if (hasFhDraw && !IsExtraDrawBanned(attackerOwner) && attackerOwner.denyDrawSacTurns <= 0)
                                    attackerOwner.DrawCard();
                                if (hasFhBank)
                                    attackerOwner.leaderManaBankNext += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                            }
                        }
                        if (lops.tribe_passive != null && lops.tribe_passive.kind == "face_hit_steal_opp_deck_every_2t" &&
                            (curR - attackerOwner.leaderFaceStealTurn) >= 2 &&
                            defenderOwner != null && defenderOwner.deck != null && defenderOwner.deck.Count > 0 &&
                            attackerOwner.hand != null && attackerOwner.hand.Count < attackerOwner.maxHandSize)
                        {
                            attackerOwner.leaderFaceStealTurn = curR;
                            int rIdx = UnityEngine.Random.Range(0, defenderOwner.deck.Count);
                            var stolenC = defenderOwner.deck[rIdx];
                            defenderOwner.deck.RemoveAt(rIdx);
                            if (stolenC != null)
                            {
                                attackerOwner.AddCardToHandWithBurnLimit(stolenC);
                                attackerOwner.copiedHandCards.Add(stolenC);
                            }
                        }
                    }
                    if (defender != null && defender.IsAlive && !IsSelfDotsBanned(attackerOwner))
                    {
                        if (lops.aura_burn > 0) { defender.burnDmg = 6; defender.burnTurns = Mathf.Max(defender.burnTurns, 2); }
                        if (lops.aura_poison > 0 && defender.HasPassiveSubstr("Immunity to Poison") == null) defender.poisonDmg = 3;
                        if (lops.aura_bleed > 0 && !defender.IsBarrier) { defender.bleedDmg = 5; defender.bleedTurns = Mathf.Max(defender.bleedTurns, 3); }
                    }
                    if ((lops.aura_cleave_pct > 0 || attacker.tempCleave1t) && defender != null && defender.currentSlot != null && defenderOwner != null && defenderOwner.slots != null)
                    {
                        int cDmg = Mathf.Max(1, dmgDealt / 2);
                        int dSlot = defender.currentSlot.slotIndex;
                        foreach (int adj in new[] { dSlot - 1, dSlot + 1 })
                        {
                            if (adj >= 0 && adj < defenderOwner.slots.Length &&
                                defenderOwner.slots[adj] != null && defenderOwner.slots[adj].IsOccupied &&
                                defenderOwner.slots[adj].currentMonster != null && defenderOwner.slots[adj].currentMonster.IsAlive)
                            {
                                var adjM = defenderOwner.slots[adj].currentMonster;
                                adjM.TakeDamage(cDmg);
                                if (!adjM.IsAlive)
                                    CombatSystem.Instance?.HandleMonsterDeath(defenderOwner, attackerOwner, adj, adjM, attacker);
                            }
                        }
                    }
                    // V4.5 Pyro Leader Combat Hooks (#11, #54, #66)
                    if (defender != null && lops.sf_passive != null && DoesUnitMatchOwnerSubFaction(attacker, attackerOwner))
                    {
                        string sfCb = lops.sf_passive.kind ?? "";
                        if (sfCb == "sf_combat_splash_leader")
                        {
                            defenderOwner?.TakeLeaderDamage(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3);
                        }
                        else if (sfCb == "sf_attack_cleave_flat_once" && defender.currentSlot != null && defenderOwner != null && defenderOwner.slots != null)
                        {
                            int curRc = GetCurrentFullRound();
                            if (attackerOwner.leaderSfCleaveTurn != curRc)
                            {
                                attackerOwner.leaderSfCleaveTurn = curRc;
                                int flD = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3;
                                int dSlot = defender.currentSlot.slotIndex;
                                foreach (int adj in new[] { dSlot - 1, dSlot + 1 })
                                {
                                    if (adj >= 0 && adj < defenderOwner.slots.Length &&
                                        defenderOwner.slots[adj] != null && defenderOwner.slots[adj].IsOccupied &&
                                        defenderOwner.slots[adj].currentMonster != null && defenderOwner.slots[adj].currentMonster.IsAlive &&
                                        !defenderOwner.slots[adj].currentMonster.IsSpy)
                                    {
                                        var adjM = defenderOwner.slots[adj].currentMonster;
                                        adjM.TakeDamage(flD);
                                        if (!adjM.IsAlive)
                                            CombatSystem.Instance?.HandleMonsterDeath(defenderOwner, attackerOwner, adj, adjM, attacker);
                                    }
                                }
                            }
                        }
                        else if (sfCb == "sf_combat_25pct_leader_no_barrier" && !defender.IsBarrier)
                        {
                            int pctD = Mathf.Max(1, Mathf.RoundToInt(dmgDealt * (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 25) / 100f));
                            defenderOwner?.TakeLeaderDamage(pctD);
                        }
                        else if (sfCb == "sf_attack_dot_heal_self" && attacker.IsAlive && (defender.poisonDmg > 0 || defender.bleedDmg > 0))
                        {
                            attacker.HealDefense(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3);
                        }
                        else if (sfCb == "sf_attack_steal_perm_buffs" && attacker.IsAlive)
                        {
                            int stA = Mathf.Max(0, defender.bonusAtk);
                            int stD = Mathf.Max(0, defender.permBonusDef);
                            if (stA > 0) defender.bonusAtk = 0;
                            if (stD > 0)
                            {
                                defender.baseDef = Mathf.Max(1, defender.baseDef - stD);
                                defender.currentDef = Mathf.Min(defender.currentDef, defender.baseDef);
                                defender.permBonusDef = 0;
                            }
                            if (stA > 0 || stD > 0) attacker.ApplyPermBuff(stA, stD);
                        }
                        else if (sfCb == "sf_attack_blind_1t" && defender.IsAlive && !defender.IsBarrier && !defender.statusImmune)
                        {
                            defender.blindTurns = Mathf.Max(defender.blindTurns, lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                        }
                        else if (sfCb == "sf_attack_steal_perm_def" && attacker.IsAlive && defender.baseDef > 1)
                        {
                            int stV = Mathf.Min(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2, defender.baseDef - 1);
                            defender.baseDef = Mathf.Max(1, defender.baseDef - stV);
                            defender.currentDef = Mathf.Min(defender.currentDef, defender.baseDef);
                            attacker.AddBonusDef(stV);
                        }
                        else if (sfCb == "sf_attack_swarm4_ping_per_ally_once")
                        {
                            int curRsw = GetCurrentFullRound();
                            int boardCnt = CountAliveBoardMonsters(attackerOwner);
                            if (attackerOwner.leaderSwarm4PingTurn != curRsw && boardCnt >= 4)
                            {
                                attackerOwner.leaderSwarm4PingTurn = curRsw;
                                int swDmg = (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2) * Mathf.Max(1, boardCnt - 1);
                                defenderOwner?.TakeLeaderDamage(swDmg);
                            }
                        }
                    }
                    if (defender != null && defender.IsAlive && !IsSelfDotsBanned(attackerOwner) && lops.tribe_passive != null)
                    {
                        if (lops.tribe_passive.kind == "tribe_attack_bleed" && !defender.IsBarrier && !defender.statusImmune &&
                            !IsUnitImmuneToPoisonBleed(defenderOwner, defender))
                        {
                            defender.bleedDmg = 5;
                            defender.bleedTurns = Mathf.Max(defender.bleedTurns, lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
                        }
                        else if (lops.tribe_passive.kind == "tribe_attack_poison" && !defender.statusImmune &&
                                 defender.HasPassiveSubstr("Immunity to Poison") == null &&
                                 !IsUnitImmuneToPoisonBleed(defenderOwner, defender))
                        {
                            defender.poisonDmg = 3;
                        }
                    }
                }
            }

            if (dmgDealt > 0 && defender != null && DoesUnitMatchOwnerLeader(defender, defenderOwner))
            {
                var dlops = GetLeaderOps(defenderOwner.activeLeader);
                if (dlops != null)
                {
                    if (dlops.sf_passive != null && dlops.sf_passive.kind == "sf_on_attacked_weaken_attacker_perm" &&
                        DoesUnitMatchOwnerSubFaction(defender, defenderOwner) &&
                        attacker != null && attacker.IsAlive && !attacker.IsBarrier)
                    {
                        attacker.baseAtk = Mathf.Max(0, attacker.baseAtk - (dlops.sf_passive.v1 > 0 ? dlops.sf_passive.v1 : 2));
                    }
                    if (dlops.aura_survive_atk > 0 && defender.IsAlive && !defender.IsBarrier && !defender.IsAllAttack)
                    {
                        defender.ApplyPermBuff(dlops.aura_survive_atk, 0);
                    }
                    int curR = GetCurrentFullRound();
                    if (defender.IsAlive && defender.surviveHealTurn != curR)
                    {
                        bool trigSv = false;
                        if (dlops.tribe_passive != null && dlops.tribe_passive.kind == "survive_hit_heal_def")
                        {
                            defender.HealDefense(dlops.tribe_passive.v1 > 0 ? dlops.tribe_passive.v1 : 4);
                            trigSv = true;
                        }
                        if (dlops.sf_passive != null && dlops.sf_passive.kind == "sf_survive_hit_perm_def" &&
                            DoesUnitMatchOwnerSubFaction(defender, defenderOwner))
                        {
                            defender.AddBonusDef(dlops.sf_passive.v1 > 0 ? dlops.sf_passive.v1 : 1);
                            trigSv = true;
                        }
                        if (trigSv) defender.surviveHealTurn = curR;
                        if (dlops.tribe_passive != null && dlops.tribe_passive.kind == "survive_hit_ping_leader_once" &&
                            defenderOwner.leaderSurvivePingTurn != curR)
                        {
                            defenderOwner.leaderSurvivePingTurn = curR;
                            attackerOwner?.TakeLeaderDamage(dlops.tribe_passive.v1 > 0 ? dlops.tribe_passive.v1 : 4);
                        }
                        else if (dlops.tribe_passive != null && dlops.tribe_passive.kind == "survive_hit_contagion_attacker_once" &&
                                 attacker != null && attacker.IsAlive && !attacker.IsBarrier && !attacker.statusImmune &&
                                 !IsSelfDotsBanned(defenderOwner) &&
                                 defenderOwner.leaderSurviveContagionTurn != curR && attacker.contagionTurns <= 0)
                        {
                            defenderOwner.leaderSurviveContagionTurn = curR;
                            attacker.contagionTurns = dlops.tribe_passive.v1 > 0 ? dlops.tribe_passive.v1 : 4;
                        }
                        else if (dlops.tribe_passive != null && dlops.tribe_passive.kind == "survive_hit_adapt_atk_once" &&
                                 attacker != null && defenderOwner.leaderAdaptAtkTurn != curR)
                        {
                            int defA = defender.baseAtk + defender.bonusAtk;
                            int attA = attacker.baseAtk + attacker.bonusAtk;
                            if (defA < attA)
                            {
                                defenderOwner.leaderAdaptAtkTurn = curR;
                                int gainAd = Mathf.Min(dlops.tribe_passive.v1 > 0 ? dlops.tribe_passive.v1 : 2, attA - defA);
                                if (gainAd > 0) defender.ApplyPermBuff(gainAd, 0);
                            }
                        }
                        if (dlops.sf_passive != null && dlops.sf_passive.kind == "sf_survive_spawn_mirror_token_once" &&
                            DoesUnitMatchOwnerSubFaction(defender, defenderOwner) && defenderOwner.leaderSfMirrorTokTurn != curR)
                        {
                            var mTok = SpawnRealCatalogMonster(defenderOwner, attackerOwner, 0, haste: false,
                                fallbackAtk: dlops.sf_passive.v1 > 0 ? dlops.sf_passive.v1 : 1,
                                fallbackDef: dlops.sf_passive.v2 > 0 ? dlops.sf_passive.v2 : 3,
                                fallbackName: "Illusion Twin", fallbackTribe: "Abyssals", overrideStats: true);
                            if (mTok != null) defenderOwner.leaderSfMirrorTokTurn = curR;
                        }
                    }
                }
            }
        }

        public static void OnLeaderMonsterDied(PlayerState deadOwner, PlayerState killerOwner, MonsterInstance deadM, MonsterInstance killerM)
        {
            int curRound = GetCurrentFullRound();
            if (deadM != null && DoesUnitMatchOwnerLeader(deadM, deadOwner))
            {
                var lops = GetLeaderOps(deadOwner.activeLeader);
                if (lops != null)
                {
                    if (lops.aura_death_ping > 0)
                    {
                        var gm = GameManager.Instance;
                        var opp = killerOwner ?? ((gm != null && deadOwner == gm.humanPlayer) ? gm.aiPlayer : gm?.humanPlayer);
                        opp?.TakeLeaderDamage(lops.aura_death_ping);
                    }
                    if (lops.aura_tribe_death_draw > 0 && deadOwner.leaderDeathDrawTurn != curRound &&
                        !IsExtraDrawBanned(deadOwner) && deadOwner.denyDrawSacTurns <= 0)
                    {
                        deadOwner.leaderDeathDrawTurn = curRound;
                        deadOwner.DrawCard();
                    }
                    var gmD = GameManager.Instance;
                    var turnOwner = gmD != null ? (gmD.isPlayerTurn ? gmD.humanPlayer : gmD.aiPlayer) : null;
                    bool diedOnOppTurn = (turnOwner != null && turnOwner != deadOwner);
                    if (diedOnOppTurn && lops.tribe_passive != null && lops.tribe_passive.kind == "opp_turn_death_hand_disc" &&
                        deadOwner.leaderOppDeathDiscRound != curRound && deadOwner.hand != null && deadOwner.hand.Count > 0)
                    {
                        var elig = new List<CardData>();
                        foreach (var hc in deadOwner.hand)
                        {
                            if (hc != null && deadOwner.GetEffectiveCardCost(hc) > 1) elig.Add(hc);
                        }
                        if (elig.Count > 0)
                        {
                            var pick = elig[UnityEngine.Random.Range(0, elig.Count)];
                            if (deadOwner.exactCardManaDiscounts.TryGetValue(pick, out int curD))
                                deadOwner.exactCardManaDiscounts[pick] = curD + 1;
                            else
                                deadOwner.exactCardManaDiscounts[pick] = 1;
                            deadOwner.leaderOppDeathDiscRound = curRound;
                        }
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_death_ping_leader")
                    {
                        var gmP = GameManager.Instance;
                        var oppP = killerOwner ?? ((gmP != null && deadOwner == gmP.humanPlayer) ? gmP.aiPlayer : gmP?.humanPlayer);
                        oppP?.TakeLeaderDamage(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 5);
                        if (lops.sf_passive != null && lops.sf_passive.kind == "sf_death_aoe_enemies" &&
                            DoesUnitMatchOwnerSubFaction(deadM, deadOwner) && oppP != null && oppP.slots != null)
                        {
                            int aoeD = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 3;
                            foreach (var sl in oppP.slots)
                            {
                                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && !sl.currentMonster.IsSpy)
                                {
                                    sl.currentMonster.TakeDamage(aoeD);
                                    if (!sl.currentMonster.IsAlive)
                                        CombatSystem.Instance?.HandleMonsterDeath(oppP, deadOwner, sl.slotIndex, sl.currentMonster, deadM);
                                }
                            }
                        }
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_death_bleed_killer_or_strongest")
                    {
                        var gmB = GameManager.Instance;
                        var oppB = killerOwner ?? ((gmB != null && deadOwner == gmB.humanPlayer) ? gmB.aiPlayer : gmB?.humanPlayer);
                        MonsterInstance bTgt = null;
                        if (killerM != null && killerM.IsAlive && !killerM.IsBarrier && !killerM.IsSpy && killerOwner == oppB)
                        {
                            bTgt = killerM;
                        }
                        else if (oppB != null && oppB.slots != null)
                        {
                            int bestP = -1;
                            foreach (var sl in oppB.slots)
                            {
                                if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive ||
                                    sl.currentMonster.IsBarrier || sl.currentMonster.IsSpy) continue;
                                int pow = sl.currentMonster.baseAtk + sl.currentMonster.bonusAtk + sl.currentMonster.currentDef;
                                if (pow > bestP) { bestP = pow; bTgt = sl.currentMonster; }
                            }
                        }
                        if (bTgt != null && !bTgt.statusImmune && !IsUnitImmuneToPoisonBleed(oppB, bTgt))
                        {
                            bTgt.bleedDmg = 5;
                            bTgt.bleedTurns = Mathf.Max(bTgt.bleedTurns, lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3);
                        }
                    }
                    if (lops.sf_passive != null && lops.sf_passive.kind == "sf_death_plant_spy" &&
                        DoesUnitMatchOwnerSubFaction(deadM, deadOwner))
                    {
                        var gmSp = GameManager.Instance;
                        var oppSp = killerOwner ?? ((gmSp != null && deadOwner == gmSp.humanPlayer) ? gmSp.aiPlayer : gmSp?.humanPlayer);
                        if (oppSp != null && oppSp.slots != null)
                        {
                            foreach (var osl in oppSp.slots)
                            {
                                if (osl != null && !osl.IsOccupied && (oppSp.laneLockedTurns == null || oppSp.laneLockedTurns[osl.slotIndex] <= 0))
                                {
                                    var spyData = new CardData { id = 0, name = "Imp Spy", cardType = CardType.Monster, cost = 1, atk = 1, def = lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 4, element = "Dark", tribe = "Demons" };
                                    var spyInst = new MonsterInstance(spyData, curRound);
                                    spyInst.spyParasiteDmg = 2;
                                    osl.PlaceMonster(spyInst);
                                    break;
                                }
                            }
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_death_draw_monster_once" &&
                             DoesUnitMatchOwnerSubFaction(deadM, deadOwner) && deadOwner.leaderSfDeathDrawTurn != curRound &&
                             !IsExtraDrawBanned(deadOwner) && deadOwner.denyDrawSacTurns <= 0 &&
                             deadOwner.deck != null && deadOwner.hand != null && deadOwner.hand.Count < deadOwner.maxHandSize)
                    {
                        var monIdxs = new List<int>();
                        for (int di = 0; di < deadOwner.deck.Count; di++)
                            if (deadOwner.deck[di] != null && deadOwner.deck[di].cardType == CardType.Monster) monIdxs.Add(di);
                        if (monIdxs.Count > 0)
                        {
                            deadOwner.leaderSfDeathDrawTurn = curRound;
                            int pickIdx = monIdxs[UnityEngine.Random.Range(0, monIdxs.Count)];
                            var mCard = deadOwner.deck[pickIdx];
                            deadOwner.deck.RemoveAt(pickIdx);
                            deadOwner.AddCardToHandWithBurnLimit(mCard);
                        }
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_nontoken_death_split_50_once" &&
                        !deadM.isSummonedSpawn && deadOwner.leaderSplit50Turn != curRound && deadM.data != null)
                    {
                        var fSlot = (deadM.currentSlot != null && !deadM.currentSlot.IsOccupied) ? deadM.currentSlot : FindEmptySlotRespectingCap(deadOwner);
                        if (fSlot != null)
                        {
                            deadOwner.leaderSplit50Turn = curRound;
                            int pct50 = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 50;
                            int ca50 = deadM.IsBarrier ? 0 : Mathf.Max(1, StrictRoundPct(deadM.OrigBaseAtk, pct50));
                            int cd50 = Mathf.Max(1, StrictRoundPct(deadM.OrigBaseDef, pct50));
                            var spTok = SpawnRealCatalogMonster(deadOwner, killerOwner, deadM.data.id, haste: false,
                                fallbackAtk: ca50, fallbackDef: cd50, fallbackName: deadM.data.name, fallbackTribe: deadM.data.tribe ?? "Insects",
                                overrideStats: true, forcedSlot: fSlot, keepAbilities: true);
                            if (spTok != null) { spTok.isSummonedSpawn = true; }
                        }
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_death_return_rand_spell_once" &&
                             deadOwner.leaderDeathSpellRetTurn != curRound && deadOwner.graveyard != null &&
                             deadOwner.hand != null && deadOwner.hand.Count < deadOwner.maxHandSize)
                    {
                        var spPool = new List<CardData>();
                        foreach (var gc in deadOwner.graveyard)
                            if (gc != null && gc.cardType == CardType.Spell) spPool.Add(gc);
                        if (spPool.Count > 0 && GameManager.Instance != null)
                        {
                            var pickSp = spPool[UnityEngine.Random.Range(0, spPool.Count)];
                            var cloneSp = GameManager.Instance.CloneCardById(pickSp.id);
                            if (cloneSp != null)
                            {
                                deadOwner.leaderDeathSpellRetTurn = curRound;
                                deadOwner.AddCardToHandWithBurnLimit(cloneSp);
                                OnGraveyardRecovered(deadOwner);
                            }
                        }
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_death_disc_priciest_hand_once" &&
                             deadOwner.leaderDeathDiscHandTurn != curRound && deadOwner.hand != null && deadOwner.activeLeader != null)
                    {
                        CardData priciest = null;
                        foreach (var hc in deadOwner.hand)
                        {
                            if (hc != null && hc.cardType == CardType.Monster &&
                                string.Equals(hc.tribe, deadOwner.activeLeader.tribe, StringComparison.OrdinalIgnoreCase) && hc.cost > 1)
                            {
                                if (priciest == null || hc.cost > priciest.cost) priciest = hc;
                            }
                        }
                        if (priciest != null)
                        {
                            deadOwner.leaderDeathDiscHandTurn = curRound;
                            priciest.cost = Mathf.Max(1, priciest.cost - (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1));
                        }
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_death_2t_30pct_atk_strike_heal" &&
                             (curRound - deadOwner.leaderEclipseDeathTurn) >= 2)
                    {
                        int ecDmg = Mathf.Max(1, StrictRoundPct(deadM.OrigBaseAtk, lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 30));
                        deadOwner.leaderEclipseDeathTurn = curRound;
                        var oppEc = killerOwner ?? ((GameManager.Instance != null && deadOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance?.humanPlayer);
                        if (oppEc != null)
                        {
                            int sIdx = deadM.currentSlot != null ? deadM.currentSlot.slotIndex : -1;
                            if (sIdx >= 0 && oppEc.slots != null && sIdx < oppEc.slots.Length && oppEc.slots[sIdx] != null &&
                                oppEc.slots[sIdx].IsOccupied && oppEc.slots[sIdx].currentMonster != null && oppEc.slots[sIdx].currentMonster.IsAlive && !oppEc.slots[sIdx].currentMonster.IsSpy)
                                oppEc.slots[sIdx].currentMonster.TakeDamage(ecDmg);
                            else
                                oppEc.TakeLeaderDamage(ecDmg);
                            deadOwner.HealLeader(ecDmg, oppEc);
                        }
                    }
                    if (lops.sf_passive != null && lops.sf_passive.kind == "sf_first_death_return_hand_disc" &&
                        DoesUnitMatchOwnerSubFaction(deadM, deadOwner) && deadOwner.leaderSfDeathHandTurn != curRound &&
                        deadM.data != null && deadOwner.hand != null && deadOwner.hand.Count < deadOwner.maxHandSize && GameManager.Instance != null)
                    {
                        var retSf = GameManager.Instance.CloneCardById(deadM.data.id);
                        if (retSf != null)
                        {
                            deadOwner.leaderSfDeathHandTurn = curRound;
                            retSf.cost = Mathf.Max(0, retSf.cost - (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1));
                            deadOwner.AddCardToHandWithBurnLimit(retSf);
                            OnGraveyardRecovered(deadOwner);
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_death_weaken_strongest_opp_grave5" &&
                             DoesUnitMatchOwnerSubFaction(deadM, deadOwner))
                    {
                        var oppWk = killerOwner ?? ((GameManager.Instance != null && deadOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance?.humanPlayer);
                        if (oppWk != null && oppWk.slots != null)
                        {
                            MonsterInstance stE = null;
                            foreach (var es in oppWk.slots)
                            {
                                if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.IsSpy || es.currentMonster.IsBarrier) continue;
                                if (stE == null || (es.currentMonster.baseAtk + es.currentMonster.bonusAtk) > (stE.baseAtk + stE.bonusAtk)) stE = es.currentMonster;
                            }
                            if (stE != null)
                            {
                                int gM5 = 0;
                                if (deadOwner.graveyard != null) foreach (var gc in deadOwner.graveyard) if (gc != null && gc.cardType == CardType.Monster) gM5++;
                                int wkAmt = gM5 >= 5 ? (lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 4) : (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2);
                                stE.baseAtk = Mathf.Max(0, stE.baseAtk - wkAmt);
                            }
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_death_weakest_ally_perm_atk" &&
                             DoesUnitMatchOwnerSubFaction(deadM, deadOwner) && deadOwner.slots != null)
                    {
                        MonsterInstance wkA = null;
                        foreach (var sl in deadOwner.slots)
                        {
                            if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive || sl.currentMonster == deadM || sl.currentMonster.IsBarrier) continue;
                            if (wkA == null || (sl.currentMonster.baseAtk + sl.currentMonster.bonusAtk + sl.currentMonster.currentDef) < (wkA.baseAtk + wkA.bonusAtk + wkA.currentDef))
                                wkA = sl.currentMonster;
                        }
                        if (wkA != null) wkA.ApplyPermBuff(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4, 0);
                    }
                }
            }
            // V4.5 Leader #23 TP: when an enemy dies while controlling Undead (once/turn), revive random Tier 1-2 monster from graveyard
            {
                var gmRev = GameManager.Instance;
                var oppRev = killerOwner ?? ((gmRev != null && deadOwner == gmRev.humanPlayer) ? gmRev.aiPlayer : gmRev?.humanPlayer);
                if (oppRev != null && IsLeaderActiveForPlayer(oppRev) && oppRev.leaderOppDeathRevTurn != curRound && oppRev.graveyard != null)
                {
                    var olopsRev = GetLeaderOps(oppRev.activeLeader);
                    if (olopsRev != null && olopsRev.tribe_passive != null && olopsRev.tribe_passive.kind == "opp_death_revive_t12_if_tribe_once" &&
                        HasMatchingTribeAlly(oppRev) && !IsSelfReviveBanned(oppRev))
                    {
                        int maxT = olopsRev.tribe_passive.v1 > 0 ? olopsRev.tribe_passive.v1 : 2;
                        var gT12 = new List<CardData>();
                        foreach (var gc in oppRev.graveyard)
                            if (gc != null && gc.cardType == CardType.Monster && !gc.is_barrier && gc.cost >= 1 && gc.cost <= maxT)
                                gT12.Add(gc);
                        if (gT12.Count > 0)
                        {
                            var pickRv = gT12[UnityEngine.Random.Range(0, gT12.Count)];
                            var revM = SpawnRealCatalogMonster(oppRev, deadOwner, pickRv.id, haste: false,
                                fallbackAtk: pickRv.atk, fallbackDef: pickRv.def, fallbackName: pickRv.name, fallbackTribe: pickRv.tribe ?? "Undead", overrideStats: false);
                            if (revM != null)
                            {
                                oppRev.leaderOppDeathRevTurn = curRound;
                                OnMonsterRevivedFromGrave(oppRev, revM);
                            }
                        }
                    }
                }
            }
            // V4.5 Leader #143 SF: when ANY ally dies while a Skeleton is on board (once/turn), strongest Skeleton gains +2/+2
            if (deadOwner != null && IsLeaderActiveForPlayer(deadOwner) && deadOwner.leaderSfAllyDeathBuffTurn != curRound && deadOwner.slots != null)
            {
                var lopsAd = GetLeaderOps(deadOwner.activeLeader);
                if (lopsAd != null && lopsAd.sf_passive != null && lopsAd.sf_passive.kind == "sf_ally_death_strongest_perm_atk_def_once")
                {
                    MonsterInstance strongSf = null;
                    int bestP = -1;
                    foreach (var sl in deadOwner.slots)
                    {
                        if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive || sl.currentMonster == deadM) continue;
                        if (!DoesUnitMatchOwnerSubFaction(sl.currentMonster, deadOwner)) continue;
                        int pow = sl.currentMonster.baseAtk + sl.currentMonster.bonusAtk + sl.currentMonster.currentDef;
                        if (pow > bestP) { bestP = pow; strongSf = sl.currentMonster; }
                    }
                    if (strongSf != null)
                    {
                        deadOwner.leaderSfAllyDeathBuffTurn = curRound;
                        strongSf.ApplyPermBuff(lopsAd.sf_passive.v1 > 0 ? lopsAd.sf_passive.v1 : 2, lopsAd.sf_passive.v2 > 0 ? lopsAd.sf_passive.v2 : 2);
                    }
                }
            }
            // V4.5 Leader #138 SF: DoT-afflicted enemy death pings enemy Commander
            if (deadM != null && (deadM.poisonDmg > 0 || deadM.bleedDmg > 0 || deadM.contagionTurns > 0))
            {
                var gmD2 = GameManager.Instance;
                var oppD2 = killerOwner ?? ((gmD2 != null && deadOwner == gmD2.humanPlayer) ? gmD2.aiPlayer : gmD2?.humanPlayer);
                if (oppD2 != null && IsLeaderActiveForPlayer(oppD2) && oppD2.slots != null)
                {
                    var olops2 = GetLeaderOps(oppD2.activeLeader);
                    if (olops2 != null && olops2.sf_passive != null && olops2.sf_passive.kind == "sf_dot_enemy_death_ping_leader")
                    {
                        foreach (var sl in oppD2.slots)
                        {
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                DoesUnitMatchOwnerSubFaction(sl.currentMonster, oppD2))
                            {
                                deadOwner?.TakeLeaderDamage(olops2.sf_passive.v1 > 0 ? olops2.sf_passive.v1 : 5);
                                break;
                            }
                        }
                    }
                }
            }
            if (killerOwner != null && killerOwner != deadOwner && IsCovenantActiveForPlayer(killerOwner))
            {
                var kcovM = GetCovenantOps(killerOwner.activeCovenant);
                if (kcovM != null && kcovM.cov_kill_grant_mana > 0)
                    killerOwner.currentMana += kcovM.cov_kill_grant_mana;
                if (kcovM != null && kcovM.cov_kill_copy_victim_once && deadM != null && deadM.data != null &&
                    killerOwner.covKillCopyTurn != curRound && killerOwner.hand != null && killerOwner.hand.Count < killerOwner.maxHandSize && GameManager.Instance != null)
                {
                    var vicC = GameManager.Instance.CloneCardById(deadM.data.id);
                    if (vicC != null)
                    {
                        killerOwner.covKillCopyTurn = curRound;
                        killerOwner.AddCardToHandWithBurnLimit(vicC);
                        killerOwner.copiedHandCards.Add(vicC);
                    }
                }
            }
            var oppRd = (deadOwner != null && GameManager.Instance != null)
                ? (deadOwner == GameManager.Instance.humanPlayer ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer)
                : killerOwner;
            if (oppRd != null && deadM != null && deadM.data != null && IsCovenantActiveForPlayer(oppRd))
            {
                var ocovRd = GetCovenantOps(oppRd.activeCovenant);
                if (ocovRd != null && ocovRd.cov_first_enemy_death_revive_ally_50 && oppRd.covEnemyDeathReviveTurn != curRound &&
                    FindEmptySlotRespectingCap(oppRd) != null)
                {
                    oppRd.covEnemyDeathReviveTurn = curRound;
                    int halfD = Mathf.Max(1, StrictRoundPct(deadM.OrigBaseDef, 50));
                    var revE = SpawnRealCatalogMonster(oppRd, deadOwner, deadM.data.id, haste: false,
                        fallbackAtk: deadM.OrigBaseAtk, fallbackDef: halfD, fallbackName: deadM.data.name, fallbackTribe: deadM.data.tribe ?? "Undead", overrideStats: false);
                    if (revE != null)
                    {
                        revE.currentDef = Mathf.Min(revE.currentDef, halfD);
                        OnMonsterRevivedFromGrave(oppRd, revE);
                    }
                }
            }
            if (deadOwner != null && deadM != null && IsCovenantActiveForPlayer(deadOwner))
            {
                var dcov50 = GetCovenantOps(deadOwner.activeCovenant);
                if (dcov50 != null && dcov50.self_hp_on_ally_death > 0)
                    deadOwner.TakeLeaderDamage(dcov50.self_hp_on_ally_death);
                if (dcov50 != null && dcov50.cov_first_ally_death_return_hand_disc1 && deadM.data != null &&
                    deadOwner.covDeathReturnTurn != curRound && deadOwner.hand != null && deadOwner.hand.Count < deadOwner.maxHandSize && GameManager.Instance != null)
                {
                    var retC = GameManager.Instance.CloneCardById(deadM.data.id);
                    if (retC != null)
                    {
                        deadOwner.covDeathReturnTurn = curRound;
                        deadOwner.AddCardToHandWithBurnLimit(retC);
                        if (retC.cost > 1) retC.cost -= 1;
                    }
                }
                if (dcov50 != null && dcov50.cov_every_2_ally_deaths_recover_random_spell > 0 && GameManager.Instance != null)
                {
                    deadOwner.covAllyDeathsAcc++;
                    if (deadOwner.covAllyDeathsAcc >= dcov50.cov_every_2_ally_deaths_recover_random_spell)
                    {
                        deadOwner.covAllyDeathsAcc = 0;
                        var gSpells = new List<CardData>();
                        if (deadOwner.graveyard != null)
                            foreach (var gc in deadOwner.graveyard)
                                if (gc != null && gc.cardType == CardType.Spell) gSpells.Add(gc);
                        if (gSpells.Count > 0 && deadOwner.hand != null && deadOwner.hand.Count < deadOwner.maxHandSize)
                        {
                            var pickSp = gSpells[UnityEngine.Random.Range(0, gSpells.Count)];
                            var cloneSp = GameManager.Instance.CloneCardById(pickSp.id) ?? pickSp;
                            deadOwner.AddCardToHandWithBurnLimit(cloneSp);
                        }
                    }
                }
                if (dcov50 != null && dcov50.cov_first_ally_death_revive_50_once && deadM.data != null &&
                    deadOwner.covFirstDeathReviveTurn != curRound && FindEmptySlotRespectingCap(deadOwner) != null)
                {
                    deadOwner.covFirstDeathReviveTurn = curRound;
                    int halfD1 = Mathf.Max(1, StrictRoundPct(deadM.OrigBaseDef, 50));
                    var revA1 = SpawnRealCatalogMonster(deadOwner, oppRd, deadM.data.id, haste: false,
                        fallbackAtk: deadM.OrigBaseAtk, fallbackDef: halfD1, fallbackName: deadM.data.name, fallbackTribe: deadM.data.tribe ?? "Undead", overrideStats: false);
                    if (revA1 != null)
                    {
                        revA1.currentDef = Mathf.Min(revA1.currentDef, halfD1);
                        OnMonsterRevivedFromGrave(deadOwner, revA1);
                    }
                }
                if (dcov50 != null && dcov50.cov_death_revive_strongest_grave_once &&
                    deadOwner.covFirstDeathReviveTurn != curRound && FindEmptySlotRespectingCap(deadOwner) != null && deadOwner.graveyard != null)
                {
                    CardData bestG = null;
                    foreach (var gc in deadOwner.graveyard)
                        if (gc != null && gc.cardType == CardType.Monster &&
                            (bestG == null || gc.cost > bestG.cost || (gc.cost == bestG.cost && (gc.atk + gc.def) > (bestG.atk + bestG.def))))
                            bestG = gc;
                    if (bestG != null)
                    {
                        deadOwner.covFirstDeathReviveTurn = curRound;
                        var revSg = SpawnRealCatalogMonster(deadOwner, oppRd, bestG.id, haste: false,
                            fallbackAtk: bestG.atk, fallbackDef: bestG.def, fallbackName: bestG.name, fallbackTribe: bestG.tribe ?? "Undead", overrideStats: false);
                        if (revSg != null) OnMonsterRevivedFromGrave(deadOwner, revSg);
                    }
                }
                if (dcov50 != null && dcov50.cov_every_3_ally_deaths_spawn_t67 > 0 && GameManager.Instance != null && GameManager.Instance.allMonsters != null)
                {
                    deadOwner.covAllyDeathsAcc++;
                    if (deadOwner.covAllyDeathsAcc >= dcov50.cov_every_3_ally_deaths_spawn_t67)
                    {
                        deadOwner.covAllyDeathsAcc = 0;
                        var t67Pool = new List<MonsterData>();
                        foreach (var md in GameManager.Instance.allMonsters)
                            if (md != null && !md.is_barrier && !md.is_evolving && (md.cost == 6 || md.cost == 7))
                                t67Pool.Add(md);
                        if (t67Pool.Count > 0)
                        {
                            var pick67 = t67Pool[UnityEngine.Random.Range(0, t67Pool.Count)];
                            var sp67 = SpawnRealCatalogMonster(deadOwner, killerOwner, pick67.id, haste: false,
                                fallbackAtk: pick67.atk, fallbackDef: pick67.def, fallbackName: pick67.name, fallbackTribe: pick67.tribe ?? "Giants", overrideStats: false);
                            if (sp67 != null) sp67.isSummonedSpawn = true;
                        }
                    }
                }
                if (dcov50 != null && dcov50.cov_ally_death_50pct_atk_face > 0 && deadM.OrigBaseAtk > 0)
                {
                    var oppD50 = killerOwner ?? ((GameManager.Instance != null && deadOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance?.humanPlayer);
                    oppD50?.TakeLeaderDamage(Mathf.Max(1, StrictRoundPct(deadM.OrigBaseAtk, dcov50.cov_ally_death_50pct_atk_face)));
                }
            }
            if (deadM != null && deadM.burnTurns > 0 && deadOwner != null)
            {
                var oppBs = killerOwner ?? ((GameManager.Instance != null && deadOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance?.humanPlayer);
                if (oppBs != null && IsCovenantActiveForPlayer(oppBs))
                {
                    var ocovBs = GetCovenantOps(oppBs.activeCovenant);
                    if (ocovBs != null && ocovBs.cov_burn_death_spread_ping > 0)
                    {
                        if (deadOwner.slots != null)
                        {
                            var bCands = new List<MonsterInstance>();
                            foreach (var sl in deadOwner.slots)
                                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && sl.currentMonster != deadM && !sl.currentMonster.IsSpy)
                                    bCands.Add(sl.currentMonster);
                            if (bCands.Count > 0)
                            {
                                var pickB = bCands[UnityEngine.Random.Range(0, bCands.Count)];
                                pickB.burnDmg = 6;
                                pickB.burnTurns = Mathf.Max(pickB.burnTurns, 2);
                            }
                        }
                        deadOwner.TakeLeaderDamage(ocovBs.cov_burn_death_spread_ping);
                    }
                }
            }
            if (deadM != null && (deadM.poisonDmg > 0 || deadM.bleedDmg > 0 || deadM.contagionTurns > 0) && deadOwner != null)
            {
                var oppDs = killerOwner ?? ((GameManager.Instance != null && deadOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance?.humanPlayer);
                if (oppDs != null && IsCovenantActiveForPlayer(oppDs))
                {
                    var ocovDs = GetCovenantOps(oppDs.activeCovenant);
                    if (ocovDs != null && ocovDs.cov_dot_death_spread_all && deadOwner.slots != null)
                    {
                        var dCands = new List<MonsterInstance>();
                        foreach (var sl in deadOwner.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && sl.currentMonster != deadM && !sl.currentMonster.IsSpy)
                                dCands.Add(sl.currentMonster);
                        if (dCands.Count > 0)
                        {
                            var pickD = dCands[UnityEngine.Random.Range(0, dCands.Count)];
                            if (deadM.poisonDmg > 0 && !IsUnitImmuneToPoisonBleed(deadOwner, pickD)) pickD.poisonDmg = 3;
                            if (deadM.bleedDmg > 0 && !pickD.IsBarrier && !IsUnitImmuneToPoisonBleed(deadOwner, pickD)) { pickD.bleedDmg = 5; pickD.bleedTurns = Mathf.Max(pickD.bleedTurns, 3); }
                            if (deadM.contagionTurns > 0 && !pickD.IsBarrier) pickD.contagionTurns = Mathf.Max(pickD.contagionTurns, 4);
                        }
                    }
                }
            }
            if (killerM != null && killerOwner != null && killerOwner != deadOwner &&
                DoesUnitMatchOwnerLeader(killerM, killerOwner))
            {
                var klops = GetLeaderOps(killerOwner.activeLeader);
                if (klops != null)
                {
                    if (killerM.IsAlive && klops.aura_kill_heal > 0)
                    {
                        killerM.HealDefense(klops.aura_kill_heal);
                    }
                    if (klops.tribe_passive != null && klops.tribe_passive.kind == "kill_heal_self_and_leader")
                    {
                        if (killerM.IsAlive)
                            killerM.HealDefense(klops.tribe_passive.v1 > 0 ? klops.tribe_passive.v1 : 6);
                        killerOwner.HealLeader(klops.tribe_passive.v2 > 0 ? klops.tribe_passive.v2 : 8, deadOwner);
                    }
                    if (klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_allies_perm_atk" &&
                        DoesUnitMatchOwnerSubFaction(killerM, killerOwner) && killerOwner.slots != null)
                    {
                        int atkG = klops.sf_passive.v1 > 0 ? klops.sf_passive.v1 : 1;
                        foreach (var sl in killerOwner.slots)
                        {
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                sl.currentMonster != killerM)
                            {
                                sl.currentMonster.ApplyPermBuff(atkG, 0);
                            }
                        }
                    }
                    if (klops.tribe_passive != null && klops.tribe_passive.kind == "kill_ping_leader")
                    {
                        deadOwner?.TakeLeaderDamage(klops.tribe_passive.v1 > 0 ? klops.tribe_passive.v1 : 6);
                    }
                    if (klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_self_perm_atk" &&
                        killerM.IsAlive && DoesUnitMatchOwnerSubFaction(killerM, killerOwner))
                    {
                        killerM.ApplyPermBuff(klops.sf_passive.v1 > 0 ? klops.sf_passive.v1 : 2, 0);
                    }
                    else if (klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_gain_stealth_1t" &&
                             killerM.IsAlive && !IsMonsterTaunt(killerM) && DoesUnitMatchOwnerSubFaction(killerM, killerOwner))
                    {
                        killerM.stealthGranted = true;
                    }
                    else if (klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_spawn_sf_t1_vanilla_once" &&
                             DoesUnitMatchOwnerSubFaction(killerM, killerOwner) && killerOwner.leaderSfKillSpawnTurn != curRound)
                    {
                        int sfIdK = klops.subfaction_id > 0 ? klops.subfaction_id : (killerOwner.activeLeader != null ? killerOwner.activeLeader.visualFamilyId : 0);
                        var kTok = SpawnVanillaCatalogTier1(killerOwner, deadOwner, killerOwner.activeLeader.tribe ?? "Hybrids", sfIdK);
                        if (kTok != null) killerOwner.leaderSfKillSpawnTurn = curRound;
                    }
                    else if (klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_perm_def_and_3grave_draw" &&
                             DoesUnitMatchOwnerSubFaction(killerM, killerOwner))
                    {
                        if (killerM.IsAlive)
                            killerM.AddBonusDef(klops.sf_passive.v1 > 0 ? klops.sf_passive.v1 : 3);
                        if (killerOwner.leaderSfKillG3DrawTurn != curRound && killerOwner.graveyard != null &&
                            !IsExtraDrawBanned(killerOwner) && killerOwner.denyDrawSacTurns <= 0)
                        {
                            int gMk = 0;
                            foreach (var gc in killerOwner.graveyard) if (gc != null && gc.cardType == CardType.Monster) gMk++;
                            if (gMk >= (klops.sf_passive.v2 > 0 ? klops.sf_passive.v2 : 3))
                            {
                                killerOwner.leaderSfKillG3DrawTurn = curRound;
                                killerOwner.DrawCard();
                            }
                        }
                    }
                    bool hasKillLock = klops.tribe_passive != null && klops.tribe_passive.kind == "kill_lock_opp_mana_once";
                    bool hasKillDisc = klops.sf_passive != null && klops.sf_passive.kind == "sf_kill_discard_if_hand_4" &&
                                       DoesUnitMatchOwnerSubFaction(killerM, killerOwner);
                    if (killerOwner.leaderKillTrigTurn != curRound &&
                        (klops.aura_tribe_kill_mana > 0 || klops.aura_tribe_kill_draw > 0 || hasKillLock || hasKillDisc))
                    {
                        killerOwner.leaderKillTrigTurn = curRound;
                        if (klops.aura_tribe_kill_mana > 0)
                            killerOwner.currentMana += klops.aura_tribe_kill_mana;
                        if (klops.aura_tribe_kill_draw > 0 && !IsExtraDrawBanned(killerOwner) && killerOwner.denyDrawSacTurns <= 0)
                            killerOwner.DrawCard();
                        if (hasKillLock && deadOwner != null)
                        {
                            int lockAmt = klops.tribe_passive.v1 > 0 ? klops.tribe_passive.v1 : 1;
                            deadOwner.lockedManaNext = Mathf.Min(3, deadOwner.lockedManaNext + lockAmt);
                        }
                        if (hasKillDisc && deadOwner != null && deadOwner.hand != null)
                        {
                            int minH = klops.sf_passive.v1 > 0 ? klops.sf_passive.v1 : 4;
                            if (deadOwner.hand.Count >= minH)
                            {
                                int rIdx = UnityEngine.Random.Range(0, deadOwner.hand.Count);
                                var dCard = deadOwner.hand[rIdx];
                                deadOwner.hand.RemoveAt(rIdx);
                                deadOwner.graveyard.Add(dCard);
                            }
                        }
                    }
                }
            }
        }

        public static void RemoveActiveCovenantEffects(PlayerState player, bool sendToGraveyard = true)
        {
            if (player == null || player.activeCovenant == null) return;
            var oldOps = GetCovenantOps(player.activeCovenant);
            var oldCov = player.activeCovenant;
            if (oldOps != null)
            {
                if (oldOps.self_hp_cap > 0)
                {
                    player.maxHp = Mathf.Max(player.currentHp, 400 - player.covPermHpLost);
                }
                if (oldOps.max_hand_self > 0 && oldOps.max_hand_self < 7)
                {
                    player.maxHandSize = 7;
                }
            }
            if (sendToGraveyard && oldCov != null)
            {
                player.graveyard.Add(oldCov);
            }
            player.activeCovenant = null;
            SyncCovenantBoardEffects(player);
        }

        public static void ApplyCovenantEffects(PlayerState player, V2CovenantOps ops)
        {
            if (player == null || player.slots == null) return;
            foreach (var s in player.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                ApplyCovenantEffectsToUnit(player, s.currentMonster, isSummonOrActivate: true);
            }
        }

        public static void SyncCovenantBoardEffects(PlayerState player)
        {
            if (player == null || player.slots == null) return;
            foreach (var s in player.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                ApplyCovenantEffectsToUnit(player, s.currentMonster, isSummonOrActivate: false);
            }
        }

        private static void ApplyCovenantEffectsToUnit(PlayerState player, MonsterInstance m, bool isSummonOrActivate)
        {
            if (player == null || m == null || !m.IsAlive) return;

            // Undo any prior DEF cap clamp before recomputing net Covenant DEF delta
            if (m.covDefCapApplied > 0)
            {
                m.baseDef += m.covDefCapApplied;
                m.currentDef = Mathf.Min(m.baseDef, m.currentDef + m.covDefCapApplied);
                m.covDefCapApplied = 0;
            }

            bool active = IsCovenantActiveForPlayer(player);
            var cov = active ? GetCovenantOps(player.activeCovenant) : null;

            int wantApplied = 0;
            if (cov != null)
            {
                int origBase = Mathf.Max(1, m.baseDef - m.covDefApplied);
                int pctRef = (m.data != null && m.data.def > 0) ? m.data.def : origBase;
                int wantNetDef = cov.rew_def - cov.self_def_pen;
                if (cov.rew_stat_pct > 0)
                    wantNetDef += StrictRoundPct(pctRef, cov.rew_stat_pct);
                if (cov.self_def_pct_pen > 0)
                    wantNetDef -= StrictRoundPct(pctRef, cov.self_def_pct_pen);

                int targetUncappedBase = Mathf.Max(1, origBase + wantNetDef);
                wantApplied = targetUncappedBase - origBase;
            }

            int diff = wantApplied - m.covDefApplied;
            if (diff != 0)
            {
                m.baseDef = Mathf.Max(1, m.baseDef + diff);
                if (diff > 0) m.currentDef += diff;
                else m.currentDef = Mathf.Max(1, Mathf.Min(m.currentDef, m.baseDef));
                m.covDefApplied = wantApplied;
            }

            if (cov != null && cov.self_def_cap > 0)
            {
                if (m.baseDef > cov.self_def_cap)
                {
                    m.covDefCapApplied = m.baseDef - cov.self_def_cap;
                    m.baseDef = cov.self_def_cap;
                }
                m.currentDef = Mathf.Min(m.currentDef, cov.self_def_cap);
            }

            m.covTauntApplied = (cov != null && cov.rew_taunt);

            if (cov != null && cov.rew_status_immune)
            {
                if (!m.statusImmune)
                {
                    m.statusImmune = true;
                    m.covStatusImmuneApplied = true;
                }
            }
            else if (m.covStatusImmuneApplied)
            {
                m.statusImmune = false;
                m.covStatusImmuneApplied = false;
            }

            if (isSummonOrActivate && cov != null)
            {
                if (cov.rew_haste && !m.IsBarrier && m.frozenTurns <= 0)
                {
                    m.canAttack = true;
                    m.hasHaste = true;
                }
                if ((cov.rew_double_skill || cov.cov_all_skills_usable_twice_turn) && !m.IsBarrier)
                    m.doubleSkillOneTurn = true;
            }
        }

        public static void OnCovenantCombatHitDealt(PlayerState attacker, MonsterInstance attackerMonster, PlayerState defender, MonsterInstance defenderMonster, int dmgDealt)
        {
            if (dmgDealt <= 0) return;
            if (attackerMonster != null && attackerMonster.onHitPoison > 0 && defenderMonster != null && defenderMonster.IsAlive &&
                !defenderMonster.statusImmune && !IsSelfDotsBanned(attacker) && defenderMonster.HasPassiveSubstr("Immunity to Poison") == null)
            {
                defenderMonster.poisonDmg = 3;
            }
            if (attackerMonster != null && attackerMonster.onHitBleed > 0 && defenderMonster != null && defenderMonster.IsAlive &&
                !defenderMonster.IsBarrier && !defenderMonster.statusImmune && !IsSelfDotsBanned(attacker))
            {
                defenderMonster.bleedDmg = 5;
                defenderMonster.bleedTurns = Mathf.Max(defenderMonster.bleedTurns, 3);
            }

            if (attacker != null && attackerMonster != null && IsCovenantActiveForPlayer(attacker))
            {
                var attCov = GetCovenantOps(attacker.activeCovenant);
                if (attCov != null)
                {
                    if (attCov.rew_leech_pct > 0)
                    {
                        int healAmt = Mathf.Max(1, StrictRoundPct(dmgDealt, attCov.rew_leech_pct));
                        attacker.HealLeader(healAmt, defender);
                    }
                    if (defenderMonster != null && defenderMonster.IsAlive && attCov.rew_corrode_max_def > 0)
                    {
                        defenderMonster.baseDef = Mathf.Max(1, defenderMonster.baseDef - attCov.rew_corrode_max_def);
                        defenderMonster.currentDef = Mathf.Min(defenderMonster.currentDef, defenderMonster.baseDef);
                    }
                    if (defenderMonster != null && defenderMonster.IsAlive && !IsSelfDotsBanned(attacker))
                    {
                        if (attCov.rew_burn > 0 &&
                            defenderMonster.HasPassiveSubstr("Moisture Shield") == null &&
                            defenderMonster.HasPassiveSubstr("Immunity to Fire") == null &&
                            defenderMonster.HasPassiveSubstr("Water Resilience") == null)
                        {
                            defenderMonster.burnDmg = 6;
                            defenderMonster.burnTurns = Mathf.Max(defenderMonster.burnTurns, 2);
                        }
                        if (attCov.rew_poison > 0 && defenderMonster.HasPassiveSubstr("Immunity to Poison") == null)
                        {
                            defenderMonster.poisonDmg = 3;
                        }
                        if (attCov.rew_bleed > 0 && !defenderMonster.IsBarrier)
                        {
                            defenderMonster.bleedDmg = 5;
                            defenderMonster.bleedTurns = Mathf.Max(defenderMonster.bleedTurns, 3);
                        }
                    }
                }
            }

            if (defenderMonster == null && attackerMonster != null && attackerMonster.IsAlive)
            {
                int wFrPct = Mathf.Min(80, GetWorldCovenantSum(c => c.both_face_recoil_pct));
                if (defender != null && defender.leaderFaceRecoilTurns > 0) wFrPct = Mathf.Max(wFrPct, 50);
                if (wFrPct > 0)
                {
                    int rec = Mathf.Max(1, StrictRoundPct(dmgDealt, wFrPct));
                    attackerMonster.TakeDamage(rec);
                    BattleUIManager.Instance?.LogCombatMessage($"🩸 Commander Recoil Covenant reflected {rec} damage back onto [{attackerMonster.DisplayName}]!");
                }
            }
            if (defender != null && IsCovenantActiveForPlayer(defender))
            {
                var defCov = GetCovenantOps(defender.activeCovenant);
                if (defCov != null)
                {
                    if (defenderMonster == null && defCov.opp_face_hit_recoil > 0 && attacker != null)
                    {
                        attacker.TakeLeaderDamage(defCov.opp_face_hit_recoil);
                        BattleUIManager.Instance?.LogCombatMessage($"🩸 Covenant [{defender.activeCovenant.name}] dealt {defCov.opp_face_hit_recoil} recoil damage to [{attacker.playerName}]!");
                    }
                }
            }
        }

        /// <summary>
        /// Computes combined Defender Leader + Covenant combat Reflect damage (respecting both_no_reflect)
        /// so CombatSystem applies all Reflect sources in a single unified TakeDamage hit matching battle_engine.py.
        /// </summary>
        public static int GetDefenderLeaderAndCovenantReflect(PlayerState defenderOwner, MonsterInstance defender, int atkPower)
        {
            if (defenderOwner == null || defender == null || HasWorldCovenantFlag(c => c.both_no_reflect))
                return 0;

            int total = 0;
            if (DoesUnitMatchOwnerLeader(defender, defenderOwner))
            {
                var dlops = GetLeaderOps(defenderOwner.activeLeader);
                if (dlops != null)
                {
                    if (dlops.aura_reflect > 0) total += dlops.aura_reflect;
                    if (dlops.tribe_passive != null &&
                        (dlops.tribe_passive.kind == "tribe_reflect_flat" || dlops.tribe_passive.kind == "aura_tribe_reflect_flat"))
                    {
                        total += (dlops.tribe_passive.v1 > 0 ? dlops.tribe_passive.v1 : 3);
                    }
                }
            }

            if (IsCovenantActiveForPlayer(defenderOwner))
            {
                var defCov = GetCovenantOps(defenderOwner.activeCovenant);
                if (defCov != null)
                {
                    if (defCov.rew_reflect > 0) total += defCov.rew_reflect;
                    if (defCov.rew_reflect_pct > 0 && atkPower > 0 && !defender.HasActiveReflectPct())
                        total += Mathf.Max(1, StrictRoundPct(atkPower, MonsterInstance.FixedReflectPct));
                }
            }

            return Mathf.Max(0, total);
        }

        public static void ApplyCovenantPreTurnCleanse(PlayerState activePlayer)
        {
            if (activePlayer == null || activePlayer.slots == null || !IsCovenantActiveForPlayer(activePlayer)) return;
            var cov = GetCovenantOps(activePlayer.activeCovenant);
            if (cov == null || !cov.rew_cleanse) return;

            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            bool anyCleansed = false;
            foreach (var s in activePlayer.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                var m = s.currentMonster;
                bool hadAilment = m.burnDmg > 0 || m.poisonDmg > 0 || m.bleedDmg > 0 ||
                                  m.frozenTurns > 0 || m.silencedTurns > 0 || m.rootedTurns > 0 ||
                                  m.weakenedTurns > 0 || m.weakenedAtkFlat > 0;
                if (hadAilment)
                {
                    m.burnDmg = 0;
                    m.poisonDmg = 0;
                    m.bleedDmg = 0;
                m.bleedTurns = 0;
                m.contagionTurns = 0;
                    m.frozenTurns = 0;
                    m.silencedTurns = 0;
                    m.rootedTurns = 0;
                    m.weakenedTurns = 0;
                    m.weakenedAtkFlat = 0;
                    if (!m.IsBarrier && curTurn > m.summonedTurn)
                        m.canAttack = true;
                    anyCleansed = true;
                }
            }
            if (anyCleansed)
            {
                BattleUIManager.Instance?.LogCombatMessage($"✨ Covenant [{activePlayer.activeCovenant.name}] cleansed negative ailments from all allied monsters!");
            }
        }

        public static int ApplyTargetDamageWithReduction(PlayerState defenderOwner, MonsterInstance victim, int rawDmg, bool isSpell = true, bool isAoe = false)
        {
            if (victim == null || !victim.IsAlive || rawDmg <= 0) return 0;
            if (isAoe && defenderOwner != null && GameManager.Instance != null)
            {
                bool isOwnersTurn = (defenderOwner == GameManager.Instance.humanPlayer && GameManager.Instance.isPlayerTurn) ||
                                    (defenderOwner == GameManager.Instance.aiPlayer && !GameManager.Instance.isPlayerTurn);
                if (!isOwnersTurn)
                {
                    var oppA = (defenderOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    TryTriggerHiddenStances(defenderOwner, oppA, "ally_aoe_dmg", defenderUnit: victim, amount: rawDmg);
                }
            }
            if (isAoe && IsUnitAoeImmuneByCovenant(defenderOwner)) return 0;
            int dmg = rawDmg;
            if (CombatSystem.Instance != null)
            {
                dmg = CombatSystem.Instance.ApplyIncomingDefenseMods(victim, defenderOwner, null, rawDmg, isCombat: false, isSpell: isSpell, isSingleSpell: false, ignoreImmunity: false);
            }
            else
            {
                int red = GetCovenantIncomingReduction(defenderOwner) + GetLeaderIncomingReduction(defenderOwner, victim);
                if (red > 0) dmg = Mathf.Max(1, dmg - red);
                dmg = ApplyLeaderIncomingDefenseMods(defenderOwner, victim, dmg, false, isSpell, false);
            }
            // V4.3 Barrier Gravity Ward Tower (barrier_guard_adj)
            if (dmg > 1 && !victim.IsBarrier && defenderOwner != null && defenderOwner.slots != null)
            {
                int vIdx = -1;
                for (int i = 0; i < defenderOwner.slots.Length; i++)
                    if (defenderOwner.slots[i] != null && defenderOwner.slots[i].currentMonster == victim) { vIdx = i; break; }
                if (vIdx >= 0)
                {
                    int[] adjs = { vIdx - 1, vIdx + 1 };
                    foreach (int ai in adjs)
                    {
                        if (ai < 0 || ai >= defenderOwner.slots.Length) continue;
                        var bs = defenderOwner.slots[ai];
                        if (bs == null || !bs.IsOccupied || bs.currentMonster == null || !bs.currentMonster.IsAlive || !bs.currentMonster.IsBarrier || bs.currentMonster.silencedTurns > 0) continue;
                        var bmops = GetMonsterOps(bs.currentMonster);
                        if (bmops == null || bmops.passives == null) continue;
                        int pctAbs = 0;
                        foreach (var bp in bmops.passives) if (bp != null && bp.kind == "barrier_guard_adj") { pctAbs = bp.v1 > 0 ? bp.v1 : 40; break; }
                        if (pctAbs > 0)
                        {
                            int share = Mathf.Max(1, Mathf.RoundToInt(dmg * (pctAbs / 100f)));
                            dmg = Mathf.Max(1, dmg - share);
                            bs.currentMonster.TakeDamage(share);
                            break;
                        }
                    }
                }
            }
            if (dmg > 0 && defenderOwner != null && IsCovenantActiveForPlayer(defenderOwner) && GameManager.Instance != null)
            {
                var covRefS = GetCovenantOps(defenderOwner.activeCovenant);
                if (covRefS != null && covRefS.cov_reflect_spell_skill_50_leader)
                {
                    var attOpp = (defenderOwner == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    attOpp?.TakeLeaderDamage(Mathf.Max(1, StrictRoundPct(dmg, 50)));
                }
            }
            if (dmg > 0) victim.TakeDamage(dmg);
            return dmg;
        }

        public static void OnBarrierDamaged(PlayerState owner, PlayerState opp, MonsterInstance barrier, int dealt, MonsterInstance attacker = null)
        {
            if (owner == null || barrier == null || !barrier.IsBarrier || dealt <= 0 || barrier.silencedTurns > 0) return;
            var mops = GetMonsterOps(barrier);
            if (mops == null || mops.passives == null) return;
            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            barrier.barrierDmgTakenTotal += dealt;
            foreach (var p in mops.passives)
            {
                if (p == null) continue;
                if (p.kind == "barrier_absorb_heal")
                {
                    int hv = Mathf.Max(1, Mathf.RoundToInt(dealt * ((p.v1 > 0 ? p.v1 : 45) / 100f)));
                    owner.HealLeader(hv, opp);
                }
                else if (p.kind == "barrier_survive_draw")
                {
                    int th = Mathf.Max(10, p.v1 > 0 ? p.v1 : 18);
                    if ((barrier.barrierDmgTakenTotal / th) > ((barrier.barrierDmgTakenTotal - dealt) / th))
                        owner.DrawCard();
                }
                else if (p.kind == "barrier_survive_mana" && barrier.IsAlive && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    owner.currentMana += Mathf.Max(1, p.v1 > 0 ? p.v1 : 1);
                    if (p.v2 > 0) owner.HealLeader(p.v2, opp);
                }
                else if (p.kind == "barrier_wall_split" && barrier.IsAlive && barrier.hydraSplitTurn < 0 && owner.slots != null)
                {
                    foreach (var es in owner.slots)
                    {
                        if (es != null && !es.IsOccupied)
                        {
                            barrier.hydraSplitTurn = curTurn;
                            int wd = Mathf.Max(10, p.v1 > 0 ? p.v1 : 20);
                            var wallData = new CardData { id = 9901, name = "Stone Wall", cardType = CardType.Monster, role = "Barrier", is_barrier = true, atk = 0, def = wd, cost = 1 };
                            var wallInst = new MonsterInstance(wallData, curTurn) { spyArtResource = "Tokens/token_stone_wall" };
                            es.PlaceMonster(wallInst);
                            break;
                        }
                    }
                }
                else if (p.kind == "barrier_retaliate_cc" && attacker != null && attacker.IsAlive && !attacker.statusImmune)
                {
                    int dur = Mathf.Max(1, p.dur);
                    if (p.fx == "disarm") { attacker.disarmTurns = Mathf.Max(attacker.disarmTurns, dur); attacker.canAttack = false; if (p.v1 > 0) attacker.bonusAtk -= p.v1; }
                    else if (p.fx == "silence") { attacker.silencedTurns = Mathf.Max(attacker.silencedTurns, dur); if (p.v1 > 0) attacker.currentDef = Mathf.Max(1, attacker.currentDef - p.v1); }
                    else { attacker.frozenTurns = Mathf.Max(attacker.frozenTurns, dur); if (p.v1 > 0) attacker.TakeDamage(p.v1); }
                }
                else if (p.kind == "barrier_retaliate_dot" && attacker != null && attacker.IsAlive && !attacker.statusImmune)
                {
                    int sv = Mathf.Max(1, p.v1 > 0 ? p.v1 : 5);
                    if (p.fx == "burn") { attacker.burnDmg = 6; attacker.burnTurns = Mathf.Max(attacker.burnTurns, 2); }
                    else if (p.fx == "poison" && attacker.HasPassiveSubstr("Immunity to Poison") == null) attacker.poisonDmg = 3;
                    else if (p.fx == "bleed" && !attacker.IsBarrier) { attacker.bleedDmg = 5; attacker.bleedTurns = Mathf.Max(attacker.bleedTurns, 3); }
                    else if (p.fx == "weaken") { attacker.weakenedAtkFlat += sv; attacker.weakenedTurns = 1; }
                }
                else if (p.kind == "barrier_mana_tax_on_hit" && opp != null && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    opp.lockedManaNext += Mathf.Max(1, p.v1);
                }
                else if (p.kind == "barrier_retaliate_copy_deck" && opp != null && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    if (opp.deck != null && opp.deck.Count > 0 && owner.hand != null && owner.hand.Count < owner.maxHandSize)
                    {
                        var rCard = opp.deck[UnityEngine.Random.Range(0, opp.deck.Count)];
                        if (rCard != null)
                        {
                            var cp = rCard.Clone();
                            owner.AddCardToHandWithBurnLimit(cp);
                            owner.copiedHandCards.Add(cp);
                        }
                    }
                }
                else if (p.kind == "barrier_alpha_hit_sustain" && opp != null && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    owner.HealLeader(Mathf.Max(1, p.v1 > 0 ? p.v1 : 12), opp);
                    MonsterInstance wkA = null;
                    if (owner.slots != null)
                        foreach (var os in owner.slots)
                            if (os?.currentMonster != null && os.currentMonster != barrier && os.currentMonster.IsAlive)
                                if (wkA == null || os.currentMonster.currentDef < wkA.currentDef) wkA = os.currentMonster;
                    if (wkA != null) wkA.ApplyPermBuff(0, Mathf.Max(1, p.v2 > 0 ? p.v2 : 6));
                }
                else if (p.kind == "barrier_sparta_hit_drain_mana" && opp != null && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    opp.currentMana = Mathf.Max(0, opp.currentMana - Mathf.Max(1, p.v1 > 0 ? p.v1 : 1));
                }
                else if (p.kind == "barrier_viper_hit_poison" && attacker != null && attacker.IsAlive && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    if (!attacker.statusImmune && attacker.HasPassiveSubstr("Immunity to Poison") == null) attacker.poisonDmg = 3;
                }
                else if (p.kind == "barrier_bastion_hit_fortify" && barrier.IsAlive && attacker != null && barrier.spellInterceptTurn != curTurn)
                {
                    barrier.spellInterceptTurn = curTurn;
                    barrier.ApplyPermBuff(0, Mathf.Max(1, p.v1 > 0 ? p.v1 : 4));
                }
            }
        }

        private static void ApplySpellLeaderDamage(PlayerState caster, PlayerState target, int dmg)
        {
            if (target == null || dmg <= 0) return;
            if (IsFaceSpellBanned(caster))
            {
                BattleUIManager.Instance?.LogCombatMessage($"🛡️ Covenant [{caster.activeCovenant.name}] blocked {dmg} direct spell damage to enemy Commander!");
                return;
            }
            if (target.leaderSpellSkillImmuneTurns > 0)
            {
                BattleUIManager.Instance?.LogCombatMessage($"🛡️ [{target.playerName}] Sanctuary blocked {dmg} spell damage!");
                return;
            }
            target.TakeLeaderDamage(dmg);
        }

        public static bool CanPlayCovenantUpgrade(PlayerState player, CardData covCard)
        {
            if (player == null || covCard == null || covCard.cardType != CardType.Covenant) return false;
            if (player.covenantDestroyed) return false;
            return player.activeCovenant == null || covCard.cost > player.activeCovenant.cost;
        }

        public static bool PlayCovenantCard(PlayerState player, CardData covCard, bool bypassPlayLimit = false)
        {
            if (player == null || covCard == null || covCard.cardType != CardType.Covenant) return false;
            // Covenant Ascension Law: free upgrade ONLY to a strictly higher Tier (newTier > activeTier); equal/lower Tiers are blocked!
            if (player.activeCovenant != null && !bypassPlayLimit && covCard.cost <= player.activeCovenant.cost)
            {
                BattleUIManager.Instance?.LogCombatMessage($"⚖️ Covenant Ascension requires a higher Tier than [{player.activeCovenant.name}] (T{player.activeCovenant.tier})!");
                return false;
            }
            if (!bypassPlayLimit && !CanPlayerPlayAnyCard(player, out string playReason))
            {
                BattleUIManager.Instance?.LogCombatMessage($"❌ {playReason}");
                return false;
            }
            var ops = GetCovenantOps(covCard);
            if (ops != null && ops.self_hp_init_loss > 0 && player.currentHp <= ops.self_hp_init_loss)
            {
                BattleUIManager.Instance?.LogCombatMessage($"❌ Insufficient Commander HP to activate Covenant [{covCard.name}]!");
                return false;
            }
            int effCost = player.GetEffectiveCardCost(covCard);
            if (effCost > player.currentMana)
            {
                BattleUIManager.Instance?.LogCombatMessage($"❌ Not enough Mana for Covenant [{covCard.name}]!");
                return false;
            }

            bool simKeepHand = GameManager.Instance != null
                && GameManager.Instance.isSimulatorMode
                && player == GameManager.Instance.humanPlayer;

            player.currentMana -= effCost;
            player.RecordManaSpent(effCost);
            player.ConsumeCardDiscount(covCard);
            if (!simKeepHand)
                player.hand.Remove(covCard);
            else
                player.currentMana = Mathf.Max(20, player.currentMana);
            if (!bypassPlayLimit)
                player.cardsPlayedThisTurn++;

            if (player.activeCovenant != null)
            {
                RemoveActiveCovenantEffects(player, sendToGraveyard: true);
            }

            player.activeCovenant = simKeepHand
                ? (GameManager.Instance.CloneCardById(covCard.id) ?? covCard)
                : covCard;
            player.covenantDestroyed = false;
            player.covenantMutedTurns = 0;
            player.covenantPlayedRound = GetCurrentFullRound();
            var actCovOps = GetCovenantOps(player.activeCovenant);
            if (actCovOps != null && GameManager.Instance != null)
            {
                var oppCovP = (player == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                if (actCovOps.discard_hand_on_play && player.hand != null)
                {
                    while (player.hand.Count > 0)
                    {
                        var dc = player.hand[player.hand.Count - 1];
                        player.hand.RemoveAt(player.hand.Count - 1);
                        if (dc != null) player.graveyard?.Add(dc);
                    }
                }
                if (actCovOps.cov_copy_opp_hand_and_steal_3t > 0 && oppCovP != null && oppCovP.hand != null)
                {
                    foreach (var ohc in oppCovP.hand)
                    {
                        if (ohc == null || player.hand.Count >= player.maxHandSize) break;
                        var clC = GameManager.Instance.CloneCardById(ohc.id);
                        if (clC != null) { player.AddCardToHandWithBurnLimit(clC); player.copiedHandCards.Add(clC); }
                    }
                }
                if (actCovOps.require_sac_3_allies_on_play > 0 && player.slots != null)
                {
                    foreach (var sl in player.slots)
                        if (sl != null && sl.IsOccupied && sl.currentMonster != null)
                        {
                            if (sl.currentMonster.data != null) player.graveyard?.Add(sl.currentMonster.data);
                            sl.ClearSlot();
                        }
                }
                if (actCovOps.cov_mirror_opp_board_and_2t_50def && oppCovP != null && oppCovP.slots != null)
                {
                    foreach (var es in oppCovP.slots)
                    {
                        if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.IsSpy || es.currentMonster.data == null) continue;
                        var em = es.currentMonster;
                        var clM = SpawnRealCatalogMonster(player, oppCovP, em.data.id, haste: false,
                            fallbackAtk: em.baseAtk + em.bonusAtk, fallbackDef: em.currentDef, fallbackName: em.data.name, fallbackTribe: em.data.tribe ?? "Hybrids",
                            overrideStats: false);
                        if (clM != null) { clM.baseAtk = em.baseAtk; clM.bonusAtk = em.bonusAtk; clM.baseDef = em.baseDef; clM.currentDef = em.currentDef; clM.isSummonedSpawn = true; }
                    }
                }
            }

            if (ops != null)
            {
                if (ops.self_hp_init_loss > 0)
                {
                    player.currentHp = Mathf.Max(1, player.currentHp - ops.self_hp_init_loss);
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayHpDamage();
                }
                if (ops.self_hp_cap > 0)
                {
                    player.maxHp = Mathf.Min(player.maxHp, ops.self_hp_cap);
                    player.currentHp = Mathf.Min(player.currentHp, player.maxHp);
                }
                if (ops.cov_lich_king_fill_revive_50pct_boost && player.graveyard != null && GameManager.Instance != null)
                {
                    var oppLk = (player == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    var gMonsLk = new List<CardData>();
                    foreach (var gc in player.graveyard)
                        if (gc != null && gc.cardType == CardType.Monster) gMonsLk.Add(gc);
                    gMonsLk.Sort((a, b) => b.cost != a.cost ? b.cost.CompareTo(a.cost) : (b.atk + b.def).CompareTo(a.atk + a.def));
                    foreach (var gmLk in gMonsLk)
                    {
                        if (FindEmptySlotRespectingCap(player) == null) break;
                        var spLk = SpawnRealCatalogMonster(player, oppLk, gmLk.id, haste: true,
                            fallbackAtk: gmLk.atk, fallbackDef: gmLk.def, fallbackName: gmLk.name, fallbackTribe: gmLk.tribe ?? "Undead", overrideStats: false);
                        if (spLk != null) OnMonsterRevivedFromGrave(player, spLk);
                    }
                }
                if (ops.max_mana_self > 0 && ops.max_mana_self < 10)
                {
                    player.power = Mathf.Min(player.power, ops.max_mana_self);
                    player.currentMana = Mathf.Min(player.currentMana, ops.max_mana_self);
                }
                if (ops.max_hand_self > 0 && ops.max_hand_self < 7)
                {
                    player.maxHandSize = ops.max_hand_self;
                    while (player.hand.Count > player.maxHandSize)
                    {
                        var burned = player.hand[0];
                        player.hand.RemoveAt(0);
                        player.graveyard.Add(burned);
                    }
                }
                if (ops.rew_enemy_mana_loss > 0 && GameManager.Instance != null)
                {
                    int curTurn = GameManager.Instance.currentTurn;
                    var opp = (player == GameManager.Instance.humanPlayer) ? GameManager.Instance.aiPlayer : GameManager.Instance.humanPlayer;
                    if (opp != null && player.lastCovEnemyManaLockTurn != curTurn)
                    {
                        opp.lockedManaNext = Mathf.Min(3, opp.lockedManaNext + ops.rew_enemy_mana_loss);
                        player.lastCovEnemyManaLockTurn = curTurn;
                    }
                }
                ApplyCovenantEffects(player, ops);
            }

            BattleUIManager.Instance?.LogCombatMessage($"📜 [{player.playerName}] activated Right-Wing Altar Covenant [{covCard.name}]: {covCard.description}", covCard);
            if (BattleUIManager.Instance != null && !BattleUIManager.HasCovenantVfxVideo(covCard.id))
            {
                // Logged cleanly in Battle Chronicle without center banner clutter
            }
            BattleUIManager.Instance?.UpdateUI();
            return true;
        }

        private static void HandleSpellMonsterDeath(PlayerState victimOwner, PlayerState killerOwner, BoardSlot slot)
        {
            if (slot == null || slot.currentMonster == null) return;
            var deadM = slot.currentMonster;
            // V4.3 Elixir of Immortality: revive immediately in place at half ATK & DEF (non-Barrier)
            if (deadM.elixirRevive && !deadM.IsBarrier)
            {
                deadM.elixirRevive = false;
                deadM.baseAtk = Mathf.Max(1, (deadM.baseAtk + deadM.bonusAtk) / 2);
                deadM.bonusAtk = 0;
                deadM.baseDef = Mathf.Max(1, deadM.baseDef / 2);
                deadM.currentDef = deadM.baseDef;
                deadM.burnDmg = 0; deadM.poisonDmg = 0; deadM.bleedDmg = 0;
                deadM.frozenTurns = 0; deadM.silencedTurns = 0; deadM.rootedTurns = 0;
                BattleUIManager.Instance?.LogCombatMessage($"✨ [Elixir of Immortality] [{deadM.DisplayName}] revived at {deadM.baseAtk}/{deadM.currentDef}!", deadM.data);
                return;
            }
            // V4.3 Battle Legacy: transfer half ATK to nearest ally on death
            if (deadM.legacyTransfer && victimOwner != null && victimOwner.slots != null)
            {
                deadM.legacyTransfer = false;
                int bonusA = Mathf.Max(1, (deadM.baseAtk + deadM.bonusAtk) / 2);
                BoardSlot nearest = null;
                int bestDist = 99;
                foreach (var s in victimOwner.slots)
                {
                    if (s == null || s == slot || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                    if (s.currentMonster.IsBarrier || s.currentMonster.IsAtkLocked) continue;
                    int d = Mathf.Abs(s.slotIndex - slot.slotIndex);
                    if (d < bestDist) { bestDist = d; nearest = s; }
                }
                if (nearest != null) nearest.currentMonster.ApplyPermBuff(bonusA, 0);
            }
            int flSlot = deadM.fateLinkSlot;
            deadM.fateLinkSlot = -1;
            if (CombatSystem.Instance != null)
            {
                CombatSystem.Instance.HandleMonsterDeath(victimOwner, killerOwner, slot.slotIndex, deadM, null);
            }
            else
            {
                if (victimOwner != null && deadM.data != null && deadM.data.id < 9000)
                    victimOwner.graveyard.Add(deadM.data);
                slot.ClearSlot();
            }
            if (flSlot >= 0 && killerOwner != null && killerOwner.slots != null && flSlot < killerOwner.slots.Length)
            {
                var linked = killerOwner.slots[flSlot];
                if (linked != null && linked.IsOccupied && linked.currentMonster != null && linked.currentMonster.IsAlive)
                {
                    linked.currentMonster.fateLinkSlot = -1;
                    linked.currentMonster.currentDef = 0;
                    HandleSpellMonsterDeath(killerOwner, victimOwner, linked);
                }
            }
        }

        private static List<BoardSlot> PickTargetAllies(PlayerState caster, int preferredIdx, int cnt, bool strict = false)
        {
            var chosen = new List<BoardSlot>();
            if (caster == null || caster.slots == null) return chosen;
            int need = Mathf.Max(1, cnt);
            var first = PickAllySlot(caster, preferredIdx, strict);
            if (first != null) chosen.Add(first);
            else if (strict && preferredIdx >= 0) return chosen;
            foreach (var s in caster.slots)
            {
                if (chosen.Count >= need) break;
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !chosen.Contains(s))
                    chosen.Add(s);
            }
            return chosen;
        }

        private static BoardSlot PickStrongestAllySlot(PlayerState caster, int preferredIdx = -1)
        {
            if (caster == null || caster.slots == null) return null;
            if (preferredIdx >= 0 && preferredIdx < caster.slots.Length &&
                caster.slots[preferredIdx] != null && caster.slots[preferredIdx].IsOccupied &&
                caster.slots[preferredIdx].currentMonster != null && caster.slots[preferredIdx].currentMonster.IsAlive)
            {
                return caster.slots[preferredIdx];
            }
            BoardSlot best = null;
            int bestScore = -1;
            foreach (var s in caster.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                {
                    int sc = s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef;
                    if (sc > bestScore) { bestScore = sc; best = s; }
                }
            }
            return best;
        }

        private static BoardSlot PickBestAllySlotByCost(PlayerState ally, int maxCost, int preferredIdx = -1, bool strict = false)
        {
            if (ally == null || ally.slots == null) return null;
            if (preferredIdx >= 0)
            {
                if (preferredIdx < ally.slots.Length &&
                    ally.slots[preferredIdx] != null && ally.slots[preferredIdx].IsOccupied &&
                    ally.slots[preferredIdx].currentMonster != null && ally.slots[preferredIdx].currentMonster.IsAlive &&
                    (ally.slots[preferredIdx].currentMonster.data == null || ally.slots[preferredIdx].currentMonster.data.cost <= maxCost))
                {
                    return ally.slots[preferredIdx];
                }
                if (strict) return null;
            }
            BoardSlot best = null;
            int bestScore = -1;
            foreach (var s in ally.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                {
                    if (s.currentMonster.data != null && s.currentMonster.data.cost > maxCost) continue;
                    int sc = s.currentMonster.baseAtk + s.currentMonster.currentDef;
                    if (sc > bestScore) { bestScore = sc; best = s; }
                }
            }
            return best;
        }

        private static void ApplySpellBuffToAlly(MonsterInstance m, V2OpItem op)
        {
            if (m == null || op == null) return;
            bool anyExplicit = op.atk != 0 || op.deff != 0 || op.taunt || op.haste || op.stealth ||
                               op.cleanse || op.imm || op.bypass || op.reflect > 0 || op.reflect_pct > 0 ||
                               op.ev > 0 || op.leech > 0 || op.full_heal || op.v1 > 0 || op.v2 > 0;
            if (!anyExplicit)
            {
                // Plain combat fortification buff (e.g., #191 Radiant Recompense, #216 Vanguard Freeze)
                m.ApplyPermBuff(2, 2);
                return;
            }
            int addAtk = op.atk > 0 ? op.atk : op.v1;
            int addDef = op.deff > 0 ? op.deff : op.v2;
            if (addAtk > 0 || addDef > 0) m.ApplyPermBuff(addAtk, addDef);
            if (op.full_heal && m.currentDef < m.baseDef) m.HealDefense(m.baseDef - m.currentDef);
            if (op.cleanse)
            {
                m.burnDmg = 0;
                m.poisonDmg = 0;
                m.bleedDmg = 0;
                m.bleedTurns = 0;
                m.contagionTurns = 0;
                m.frozenTurns = 0;
                m.silencedTurns = 0;
                m.rootedTurns = 0;
                m.weakenedTurns = 0;
                m.weakenedAtkFlat = 0;
                m.shiftingCurseDmg = 0;
                m.spyParasiteDmg = 0;
                m.spyParasitePoison = false;
            }
            if (op.haste && !m.IsBarrier)
            {
                m.canAttack = true;
                m.hasHaste = true;
                int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                m.summonedTurn = Mathf.Min(m.summonedTurn, curTurn - 1);
            }
            if (op.taunt) m.tauntGranted = true;
            if (op.stealth) m.stealthGranted = true;
            if (op.imm) m.statusImmune = true;
            if (op.reflect > 0) m.bonusReflectFlat += op.reflect;
            if (op.reflect_pct > 0) m.bonusReflectPct = MonsterInstance.FixedReflectPct;
            if (op.ev > 0) m.bonusEvasionPct += op.ev;
            if (op.leech > 0) m.TryGrantLeech(25);
        }

        public static bool IsExplicitSpellTargetValid(PlayerState caster, PlayerState target, CardData spellCard, int explicitSlot, out string reason)
        {
            reason = string.Empty;
            if (explicitSlot < 0) return true; // Auto-pick mode
            if (caster == null || target == null || spellCard == null) { reason = "Invalid spell target context."; return false; }

            var op = GetSpellOps(spellCard);
            string sk = (op != null && !string.IsNullOrEmpty(op.kind)) ? op.kind : "";
            int costCap = (op != null && op.cap > 0) ? op.cap : 99;
            int ts = V3MasterFighterBrain.GetTargetSideCodeForSpell(spellCard);

            if (ts == 3)
            {
                bool anyEmpty = target.slots != null && Array.Exists(target.slots, s => s != null && !s.IsOccupied);
                if (anyEmpty)
                {
                    if (target.slots == null || explicitSlot >= target.slots.Length || target.slots[explicitSlot] == null || target.slots[explicitSlot].IsOccupied)
                    {
                        reason = $"Explicit target slot {explicitSlot + 1} is already occupied for [{spellCard.name}]!";
                        return false;
                    }
                }
                else if (explicitSlot != 0)
                {
                    reason = $"Explicit target slot {explicitSlot + 1} is invalid for [{spellCard.name}] when enemy board is full (only base fallback action slot 0 is valid)!";
                    return false;
                }
                return true;
            }
            if (ts == 2)
            {
                if (target.slots == null || explicitSlot >= target.slots.Length || target.slots[explicitSlot] == null || !target.slots[explicitSlot].IsOccupied)
                {
                    reason = $"Explicit enemy slot {explicitSlot + 1} has no living monster for [{spellCard.name}]!";
                    return false;
                }
                var eu = target.slots[explicitSlot].currentMonster;
                if (eu == null || !eu.IsAlive || eu.IsStealthed || UnitHasPassiveKind(eu, "spell_immune"))
                {
                    reason = $"Explicit enemy slot {explicitSlot + 1} cannot be targeted by [{spellCard.name}]!";
                    return false;
                }
                bool hasManaCap = costCap < 99 && (
                    sk == "mind_control" || sk == "dmg_single" || sk == "polymorph" ||
                    (sk == "recall_spell" && op != null && op.enemy) ||
                    (sk == "clone_board" && op != null && op.from_enemy)
                );
                if (hasManaCap && eu.data != null && eu.data.cost > costCap)
                {
                    reason = $"[{eu.data.name}] (Cost {eu.data.cost}) exceeds [{spellCard.name}] limit (Cost <= {costCap})!";
                    return false;
                }
                return true;
            }
            if (ts == 1)
            {
                if (caster.slots == null || explicitSlot >= caster.slots.Length || caster.slots[explicitSlot] == null || !caster.slots[explicitSlot].IsOccupied)
                {
                    reason = $"Explicit ally slot {explicitSlot + 1} has no living monster for [{spellCard.name}]!";
                    return false;
                }
                var au = caster.slots[explicitSlot].currentMonster;
                if (au == null || !au.IsAlive)
                {
                    reason = $"Explicit ally slot {explicitSlot + 1} is not alive for [{spellCard.name}]!";
                    return false;
                }
                if ((sk == "stat_flip" || sk == "swap_atk_enemy") && (au.IsBarrier || au.IsAtkLocked))
                {
                    reason = $"[{au.data?.name}] cannot be targeted by [{spellCard.name}]!";
                    return false;
                }
                bool hasAllyCap = costCap < 99 && (
                    (sk == "clone_board" && (op == null || !op.from_enemy)) ||
                    (sk == "recall_spell" && (op == null || !op.enemy))
                );
                if (hasAllyCap && au.data != null && au.data.cost > costCap)
                {
                    reason = $"[{au.data.name}] (Cost {au.data.cost}) exceeds [{spellCard.name}] limit (Cost <= {costCap})!";
                    return false;
                }
                return true;
            }
            return true;
        }

        public static bool TryExecuteV2Spell(PlayerState caster, PlayerState target, CardData spellCard, int targetSlotIdx, bool strictExplicitTarget = false)
        {
            if (caster == null || target == null || spellCard == null) return false;
            var op = GetSpellOps(spellCard);
            if (op == null || string.IsNullOrEmpty(op.kind)) return false;
            if (spellCard.id > 0) caster.lastSpellPlayedId = spellCard.id;
            if (IsLeaderActiveForPlayer(caster) && HasMatchingTribeAlly(caster))
            {
                var lopsAmp = GetLeaderOps(caster.activeLeader);
                if (lopsAmp != null && lopsAmp.tribe_passive != null && lopsAmp.tribe_passive.kind == "tribe_spell_buff_heal_amp" &&
                    (op.kind == "heal_leader" || op.kind == "buff_ally" || op.kind == "aoe_ally" || op.kind == "heal_ally" || op.kind == "heal_all_allies"))
                {
                    int ampS = lopsAmp.tribe_passive.v1 > 0 ? lopsAmp.tribe_passive.v1 : 3;
                    op = op.ShallowClone();
                    if (op.v1 > 0) op.v1 += ampS;
                    if (op.v2 > 0) op.v2 += ampS;
                    if (op.hp > 0) op.hp += ampS;
                    if (op.heal > 0) op.heal += ampS;
                    if (op.atk > 0) op.atk += ampS;
                    if (op.deff > 0) op.deff += ampS;
                }
            }

            int spBonus = GetLeaderSpellPowerBonus(caster) + caster.tempSpellPowerBonus + caster.nextSpellBonusPower;
            if (IsCovenantActiveForPlayer(caster))
            {
                var cov = GetCovenantOps(caster.activeCovenant);
                if (cov != null)
                {
                    spBonus += cov.rew_spell_power;
                    if (cov.cov_spell_storm_chain_plus4 > 0 && caster.spellsPlayedThisTurn > 1)
                        spBonus += (caster.spellsPlayedThisTurn - 1) * cov.cov_spell_storm_chain_plus4;
                    if (cov.cov_spells_plus50pct_and_aoe4 > 0)
                    {
                        op = op.ShallowClone();
                        if (op.v1 > 0) op.v1 += Mathf.Max(1, StrictRoundPct(op.v1, 50));
                        if (op.v2 > 0) op.v2 += Mathf.Max(1, StrictRoundPct(op.v2, 50));
                        if (op.hp > 0) op.hp += Mathf.Max(1, StrictRoundPct(op.hp, 50));
                        if (op.heal > 0) op.heal += Mathf.Max(1, StrictRoundPct(op.heal, 50));
                        if (op.atk > 0) op.atk += Mathf.Max(1, StrictRoundPct(op.atk, 50));
                        if (op.deff > 0) op.deff += Mathf.Max(1, StrictRoundPct(op.deff, 50));
                    }
                    if (cov.cov_spell_debuffs_plus1_round && op.dur > 0)
                    {
                        op = op.ShallowClone();
                        op.dur += 1;
                    }
                }
            }
            spBonus += GetWorldSpellPowerBonus();
            int v1 = Mathf.Max(0, op.v1 + spBonus);
            int v2 = Mathf.Max(0, op.v2 + spBonus);

            // V2.6 Spell Intercept Passive (once per turn: absorbs offensive/disruptive enemy spell by taking fixed DEF damage!)
            if (target.slots != null && IsSpellInterceptableByDefender(op))
            {
                int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                foreach (var s in target.slots)
                {
                    if (s == null || !s.IsOccupied || s.currentMonster == null) continue;
                    var iu = s.currentMonster;
                    if (!iu.IsAlive || iu.silencedTurns > 0 || iu.spellInterceptTurn == curTurn || iu.data == null) continue;
                    var iMops = GetMonsterOps(iu);
                    if (iMops == null || iMops.passives == null) continue;
                    int interceptCost = iu.spellInterceptDmg > 0 ? iu.spellInterceptDmg : 0;
                    int mirrorDmg = 0;
                    foreach (var ip in iMops.passives)
                    {
                        if (ip != null && ip.kind == "barrier_spell_mirror")
                        {
                            mirrorDmg = Mathf.Max(10, ip.v1 > 0 ? ip.v1 : 15);
                            break;
                        }
                        if (ip != null && ip.kind == "spell_intercept")
                        {
                            interceptCost = Mathf.Max(4, ip.v1 > 0 ? ip.v1 : 10);
                            break;
                        }
                    }
                    if (mirrorDmg > 0)
                    {
                        iu.spellInterceptTurn = curTurn;
                        caster.TakeLeaderDamage(mirrorDmg);
                        BattleUIManager.Instance?.LogCombatMessage($"🔄 [{iu.data.name}] reflected [{spellCard.name}] for {mirrorDmg} damage to [{caster.playerName}]!", iu.data);
                        BattleUIManager.Instance?.UpdateUI();
                        return true;
                    }
                    if (interceptCost > 0)
                    {
                        iu.spellInterceptTurn = curTurn;
                        ApplyTargetDamageWithReduction(target, iu, interceptCost);
                        BattleUIManager.Instance?.LogCombatMessage($"🛡️ [{iu.data.name}] intercepted [{spellCard.name}] (-{interceptCost} DEF)!", iu.data);
                        if (!iu.IsAlive)
                        {
                            HandleSpellMonsterDeath(target, caster, s);
                        }
                        BattleUIManager.Instance?.UpdateUI();
                        return true;
                    }
                }
            }

            switch (op.kind)
            {
                case "counter_exorcism":
                    if (target.activeLeader != null)
                    {
                        target.graveyard.Add(target.activeLeader);
                        target.activeLeader = null;
                    }
                    target.leaderExorcised = true;
                    SyncLeaderDefAura(target);
                    BattleUIManager.Instance?.LogCombatMessage($"⚡ [Exorcism] Banished [{target.playerName}]'s Commander Spirit Talisman!", spellCard);
                    BattleUIManager.Instance?.UpdateLeaderSlotsUI();
                    break;

                case "counter_betrayal":
                    if (op.self_dmg > 0) caster.TakeLeaderDamage(op.self_dmg);
                    if (op.kind == "counter_betrayal")
                    {
                        RemoveActiveCovenantEffects(target, sendToGraveyard: true);
                        target.covenantDestroyed = false;
                    }
                    target.leaderBetrayedTurns = 2;
                    SyncLeaderDefAura(target);
                    BattleUIManager.Instance?.LogCombatMessage($"⚡ [Betrayal] Shattered [{target.playerName}]'s Covenant & inverted Commander Spirit Aura!", spellCard);
                    break;

                case "counter_oblivion":
                    RemoveActiveCovenantEffects(target, sendToGraveyard: true);
                    target.covenantDestroyed = false;
                    BattleUIManager.Instance?.LogCombatMessage($"⚡ [Oblivion] Shattered [{target.playerName}]'s Right-Wing Altar Covenant!", spellCard);
                    break;

                case "counter_stand_alone":
                {
                    int muteDur = Mathf.Max(2, op.dur);
                    target.leaderMutedTurns = Mathf.Max(target.leaderMutedTurns, muteDur);
                    target.covenantMutedTurns = Mathf.Max(target.covenantMutedTurns, muteDur);
                    SyncLeaderDefAura(target);
                    SyncCovenantBoardEffects(target);
                    BattleUIManager.Instance?.LogCombatMessage($"⚡ [Stand Alone] Muted [{target.playerName}]'s Spirit & Covenant for {muteDur} turns!", spellCard);
                    break;
                }

                case "dmg_single":
                {
                    int capCost = op.cap > 0 ? op.cap : 99;
                    var es = PickBestEnemySlotByCost(target, capCost, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                    {
                        var em = es.currentMonster;
                        int preDef = em.currentDef;
                        int hitDmg = 0;
                        if (op.bonus_if_dmg > 0 && em.currentDef < em.baseDef)
                            hitDmg = op.bonus_if_dmg + spBonus;
                        else if (op.v1 > 0)
                            hitDmg = v1;

                        if (hitDmg > 0)
                        {
                            ApplyTargetDamageWithReduction(target, em, hitDmg);
                            int actualDealt = Mathf.Max(0, preDef - Mathf.Max(0, em.currentDef));
                            if (op.leech > 0 && actualDealt > 0)
                                caster.HealLeader(op.leech, target);
                            else if (op.leech_bool && actualDealt > 0)
                                caster.HealLeader(actualDealt, target);
                        }
                        if (em.IsAlive) ApplySpellFxOnUnit(em, op, caster);
                        if (!em.IsAlive)
                        {
                            if (op.overkill && hitDmg > preDef)
                                ApplySpellLeaderDamage(caster, target, hitDmg - preDef);
                            if (op.mana_on_kill > 0)
                                caster.currentMana += op.mana_on_kill;
                            HandleSpellMonsterDeath(target, caster, es);
                        }
                    }
                    break;
                }

                case "dmg_leader":
                    if (op.self_dmg > 0) caster.TakeLeaderDamage(op.self_dmg);
                    if (op.board_atk_cap > 0 && caster.slots != null)
                    {
                        int bSum = 0;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                bSum += s.currentMonster.GetEffectiveAtk(GameManager.Instance != null ? GameManager.Instance.activeEnvironment : null, caster);
                        ApplySpellLeaderDamage(caster, target, Mathf.Min(op.board_atk_cap, bSum) + spBonus);
                    }
                    else if (op.grave_mult > 0)
                    {
                        int gCnt = caster.graveyard != null ? caster.graveyard.Count : 0;
                        int gDmg = op.v1 + Mathf.Min(60, op.grave_mult * gCnt) + spBonus;
                        ApplySpellLeaderDamage(caster, target, gDmg);
                    }
                    else
                    {
                        ApplySpellLeaderDamage(caster, target, op.v1 > 0 ? v1 : Mathf.Max(8, v1));
                    }
                    break;

                case "heal_leader":
                    caster.HealLeader(Mathf.Max(1, op.v1), target);
                    if (op.max_hp > 0)
                    {
                        caster.maxHp += op.max_hp;
                        caster.HealLeader(op.max_hp, target);
                    }
                    if (op.cleanse && caster.slots != null)
                    {
                        foreach (var s in caster.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null)
                                s.currentMonster.CleanseAllDebuffs();
                        }
                    }
                    break;

                case "heal_ally":
                    foreach (var hSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        hSlot.currentMonster.HealDefense(Mathf.Max(1, op.v1));
                    break;

                case "blood_to_ally_def":
                {
                    int hpCost = Mathf.Max(1, op.v1);
                    int defGain = Mathf.Max(1, op.deff);
                    if (caster.currentHp > hpCost)
                    {
                        foreach (var bSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        {
                            caster.TakeLeaderDamage(hpCost);
                            if (caster.IsAlive && bSlot.currentMonster != null && bSlot.currentMonster.IsAlive)
                                bSlot.currentMonster.ApplyPermBuff(0, defGain);
                        }
                    }
                    break;
                }

                case "heal_all_allies":
                    if (caster.slots != null)
                    {
                        int hAll = Mathf.Max(1, op.v1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.HealDefense(hAll);
                    }
                    break;

                case "cleanse_all":
                    if (caster.slots != null)
                    {
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.CleanseAllDebuffs();
                    }
                    break;

                case "heal_most_injured_pct":
                    if (caster.slots != null)
                    {
                        MonsterInstance mostInj = null;
                        int maxMiss = 0;
                        foreach (var s in caster.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int miss = s.currentMonster.baseDef - s.currentMonster.currentDef;
                                if (miss > maxMiss) { maxMiss = miss; mostInj = s.currentMonster; }
                            }
                        }
                        if (mostInj != null && maxMiss > 0)
                            mostInj.HealDefense(Mathf.Max(1, StrictRoundPct(maxMiss, Mathf.Max(1, op.pct > 0 ? op.pct : 50))));
                    }
                    break;

                case "grant_ability_ward":
                    foreach (var wSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        wSlot.currentMonster.abilityImmuneTurns = Mathf.Max(wSlot.currentMonster.abilityImmuneTurns, Mathf.Max(1, op.dur));
                    break;

                case "grant_leech_25":
                    foreach (var lSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!lSlot.currentMonster.IsBarrier)
                            lSlot.currentMonster.TryGrantLeech(25);
                    break;

                case "strip_buffs_heal_3x":
                {
                    var stSlot = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (stSlot != null && stSlot.IsOccupied && stSlot.currentMonster != null && stSlot.currentMonster.IsAlive)
                    {
                        var em = stSlot.currentMonster;
                        int bonusA = Mathf.Max(0, em.bonusAtk);
                        int bonusD = Mathf.Max(0, em.baseDef - em.OrigBaseDef);
                        int stripped = bonusA + bonusD;
                        if (stripped > 0)
                        {
                            if (bonusA > 0) em.bonusAtk -= bonusA;
                            if (bonusD > 0)
                            {
                                em.baseDef = Mathf.Max(1, em.baseDef - bonusD);
                                em.currentDef = Mathf.Min(em.currentDef, em.baseDef);
                            }
                            caster.HealLeader(stripped * Mathf.Max(1, op.v1 > 0 ? op.v1 : 3), target);
                        }
                    }
                    break;
                }

                case "heal_leader_per_ally":
                {
                    int cntAl = CountAliveBoardMonsters(caster);
                    if (cntAl > 0) caster.HealLeader(cntAl * Mathf.Max(1, op.v1 > 0 ? op.v1 : 10), target);
                    break;
                }

                case "leader_sanctuary_1r":
                    caster.leaderSpellSkillImmuneTurns = Mathf.Max(caster.leaderSpellSkillImmuneTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "cleanse_antiheal_heal_leader":
                    caster.leaderAntiHealTurns = 0;
                    caster.HealLeader(Mathf.Max(1, op.v1 > 0 ? op.v1 : 25), target);
                    break;

                case "time_rewind_single":
                    foreach (var rwSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var rwM = rwSlot.currentMonster;
                        rwM.CleanseAllDebuffs();
                        int missRw = Mathf.Max(0, rwM.baseDef - rwM.currentDef);
                        if (missRw > 0) rwM.HealDefense(missRw);
                    }
                    break;

                case "equalize_allies_def":
                    if (caster.slots != null)
                    {
                        var eqList = new List<MonsterInstance>();
                        int totDef = 0;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                eqList.Add(s.currentMonster);
                                totDef += s.currentMonster.currentDef;
                            }
                        if (eqList.Count >= 2)
                        {
                            int nEq = eqList.Count;
                            int baseD = totDef / nEq;
                            int remD = totDef % nEq;
                            int overflow = 0;
                            for (int ei = 0; ei < nEq; ei++)
                            {
                                var u = eqList[ei];
                                int tgtD = baseD + (ei < remD ? 1 : 0);
                                int capD = Mathf.Max(1, u.baseDef);
                                if (tgtD > capD) { overflow += (tgtD - capD); u.currentDef = capD; }
                                else u.currentDef = Mathf.Max(1, tgtD);
                            }
                            if (overflow > 0)
                            {
                                eqList.Sort((a, b) => Mathf.Max(0, b.baseDef - b.currentDef).CompareTo(Mathf.Max(0, a.baseDef - a.currentDef)));
                                foreach (var u in eqList)
                                {
                                    int capD = Mathf.Max(1, u.baseDef);
                                    int room = Mathf.Max(0, capD - u.currentDef);
                                    int addO = Mathf.Min(room, overflow);
                                    u.currentDef += addO;
                                    overflow -= addO;
                                    if (overflow <= 0) break;
                                }
                            }
                        }
                    }
                    break;

                case "heal_all_and_leader":
                    if (caster.slots != null)
                    {
                        int hU = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.HealDefense(hU);
                    }
                    caster.HealLeader(Mathf.Max(1, op.hp > 0 ? op.hp : 15), target);
                    break;

                case "cleanse_all_heal_cleansed":
                    if (caster.slots != null)
                    {
                        int hCl = Mathf.Max(1, op.v1 > 0 ? op.v1 : 12);
                        foreach (var s in caster.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var cm = s.currentMonster;
                                bool hadDebuff = cm.burnDmg > 0 || cm.poisonDmg > 0 || cm.bleedDmg > 0 || cm.contagionTurns > 0 ||
                                    cm.frozenTurns > 0 || cm.silencedTurns > 0 || cm.rootedTurns > 0 || cm.blindTurns > 0 ||
                                    cm.sleepTurns > 0 || cm.antiHealTurns > 0 || cm.weakenedTurns > 0 || cm.weakenedAtkFlat > 0;
                                cm.CleanseAllDebuffs();
                                if (hadDebuff) cm.HealDefense(hCl);
                            }
                        }
                    }
                    break;

                case "heal_leader_half_deficit":
                {
                    int diffHp = target.currentHp - caster.currentHp;
                    if (diffHp > 0)
                    {
                        int pctD = Mathf.Max(1, op.pct > 0 ? op.pct : 50);
                        int minH = Mathf.Max(1, op.v1 > 0 ? op.v1 : 15);
                        caster.HealLeader(Mathf.Max(minH, StrictRoundPct(diffHp, pctD)), target);
                    }
                    break;
                }

                case "grant_blood_siphon_50":
                    foreach (var bsSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!bsSlot.currentMonster.IsBarrier)
                        {
                            bsSlot.currentMonster.TryGrantBloodSiphon(50);
                        }
                    break;

                case "heal_ally_strike_strongest_2x":
                    foreach (var hrSlot in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var hm = hrSlot.currentMonster;
                        int preD = hm.currentDef;
                        hm.HealDefense(Mathf.Max(1, op.v1 > 0 ? op.v1 : 12));
                        int actualHealed = Mathf.Max(0, hm.currentDef - preD);
                        if (actualHealed > 0 && target.slots != null)
                        {
                            BoardSlot stSlot = null;
                            int bestSc = -1;
                            foreach (var es in target.slots)
                            {
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    int sc = es.currentMonster.baseAtk + es.currentMonster.bonusAtk + es.currentMonster.currentDef;
                                    if (sc > bestSc) { bestSc = sc; stSlot = es; }
                                }
                            }
                            if (stSlot != null && stSlot.currentMonster != null)
                            {
                                ApplyTargetDamageWithReduction(target, stSlot.currentMonster, actualHealed * Mathf.Max(1, op.v2 > 0 ? op.v2 : 2));
                                if (!stSlot.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, stSlot);
                            }
                        }
                    }
                    break;

                case "heal_all_allies_pct":
                    if (caster.slots != null)
                    {
                        int pctA = Mathf.Max(1, op.pct > 0 ? op.pct : 50);
                        foreach (var s in caster.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int missA = Mathf.Max(0, s.currentMonster.baseDef - s.currentMonster.currentDef);
                                if (missA > 0) s.currentMonster.HealDefense(Mathf.Max(1, StrictRoundPct(missA, pctA)));
                            }
                        }
                    }
                    break;

                case "full_heal_cleanse_all_allies":
                    if (caster.slots != null)
                    {
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.CleanseAllDebuffs();
                                int missFh = Mathf.Max(0, s.currentMonster.baseDef - s.currentMonster.currentDef);
                                if (missFh > 0) s.currentMonster.HealDefense(missFh);
                            }
                    }
                    break;

                case "sanctuary_all_allies_1r":
                    if (caster.slots != null)
                    {
                        int durS = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.spellImmuneGranted = true;
                                s.currentMonster.spellImmuneTempTurns = Mathf.Max(s.currentMonster.spellImmuneTempTurns, durS);
                                s.currentMonster.abilityImmuneTurns = Mathf.Max(s.currentMonster.abilityImmuneTurns, durS);
                            }
                    }
                    break;

                case "heal_leader_top2_allies_def":
                    if (caster.slots != null)
                    {
                        var defs2 = new List<int>();
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                defs2.Add(s.currentMonster.currentDef);
                        defs2.Sort((a, b) => b.CompareTo(a));
                        int sumTop2 = (defs2.Count > 0 ? defs2[0] : 0) + (defs2.Count > 1 ? defs2[1] : 0);
                        if (sumTop2 > 0) caster.HealLeader(sumTop2, target);
                    }
                    break;

                case "hp_lead_strike_leader_50pct":
                {
                    int leadHp = caster.currentHp - target.currentHp;
                    if (leadHp > 0)
                    {
                        int capL = Mathf.Max(1, op.cap > 0 ? op.cap : 60);
                        int pctL = Mathf.Max(1, op.pct > 0 ? op.pct : 50);
                        int dmgL = Mathf.Min(capL, Mathf.Max(1, StrictRoundPct(leadHp, pctL)));
                        ApplySpellLeaderDamage(caster, target, dmgL);
                    }
                    break;
                }

                case "sacred_balance_heal_75":
                    caster.leaderAntiHealTurns = 0;
                    caster.HealLeader(Mathf.Max(1, op.v1 > 0 ? op.v1 : 75), target);
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.CleanseAllDebuffs();
                    break;

                case "heal_leader_missing_pct":
                {
                    int missHp = Mathf.Max(0, caster.maxHp - caster.currentHp);
                    if (missHp > 0)
                    {
                        int pctM = Mathf.Max(1, op.pct > 0 ? op.pct : 25);
                        int minH = Mathf.Max(1, op.v1 > 0 ? op.v1 : 25);
                        caster.HealLeader(Mathf.Max(minH, StrictRoundPct(missHp, pctM)), target);
                    }
                    break;
                }

                case "eternal_radiance_t7":
                    caster.leaderAntiHealTurns = 0;
                    caster.HealLeader(Mathf.Max(1, op.v1 > 0 ? op.v1 : 80), target);
                    if (caster.slots != null)
                    {
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int missEr = Mathf.Max(0, s.currentMonster.baseDef - s.currentMonster.currentDef);
                                if (missEr > 0) s.currentMonster.HealDefense(missEr);
                                if (!s.currentMonster.IsBarrier) s.currentMonster.elixirRevive = true;
                            }
                    }
                    break;

                case "freeze_enemy":
                    var fs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (fs != null && fs.IsOccupied && fs.currentMonster != null && fs.currentMonster.IsAlive &&
                        (op.cap <= 0 || op.cap >= 99 || fs.currentMonster.data == null || fs.currentMonster.data.cost <= op.cap))
                    {
                        if (!fs.currentMonster.statusImmune && fs.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                            fs.currentMonster.frozenTurns = Mathf.Max(1, fs.currentMonster.frozenTurns + Mathf.Max(1, op.dur));
                        if (op.v1 > 0) ApplyTargetDamageWithReduction(target, fs.currentMonster, v1);
                        if (!fs.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, fs);
                    }
                    break;

                case "silence_enemy":
                    var ss = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (ss != null && ss.IsOccupied && ss.currentMonster != null && !ss.currentMonster.statusImmune)
                    {
                        if (!IsUnitBarrierSilenceImmune(target, ss.currentMonster))
                            ss.currentMonster.silencedTurns = Mathf.Max(1, ss.currentMonster.silencedTurns + Mathf.Max(1, op.dur));
                        if (op.v1 > 0) ss.currentMonster.weakenedAtkFlat += op.v1;
                    }
                    break;

                case "dispel_single_buffs":
                {
                    var ds = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                    {
                        var dm = ds.currentMonster;
                        if (dm.bonusAtk > 0) dm.bonusAtk = 0;
                        if (dm.baseDef > dm.OrigBaseDef)
                        {
                            dm.baseDef = dm.OrigBaseDef;
                            dm.currentDef = Mathf.Min(dm.currentDef, dm.baseDef);
                        }
                    }
                    break;
                }

                case "weaken_single_perm":
                {
                    var ws = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (ws != null && ws.IsOccupied && ws.currentMonster != null && ws.currentMonster.IsAlive && !ws.currentMonster.IsBarrier)
                    {
                        var wm = ws.currentMonster;
                        int curA = wm.baseAtk + wm.bonusAtk;
                        int cut = Mathf.Min(Mathf.Max(0, curA - 1), Mathf.Max(1, op.v1 > 0 ? op.v1 : 4));
                        wm.bonusAtk -= cut;
                    }
                    break;
                }

                case "deny_enemy_draw_1t":
                    target.denyDrawSacTurns = Mathf.Max(target.denyDrawSacTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "recall_enemy_tax1":
                {
                    var rs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (rs != null && rs.IsOccupied && rs.currentMonster != null && rs.currentMonster.IsAlive &&
                        (op.cap <= 0 || op.cap >= 99 || rs.currentMonster.data == null || rs.currentMonster.data.cost <= op.cap))
                    {
                        var rm = rs.currentMonster;
                        if (!IsUnitBounceImmune(target, rm))
                        {
                            var rc = rm.data;
                            rs.ClearSlot();
                            if (rc != null && target.hand != null && target.hand.Count < target.maxHandSize)
                            {
                                var retCard = (GameManager.Instance != null ? GameManager.Instance.CloneCardById(rc.id) : null) ?? rc;
                                target.AddCardToHandWithBurnLimit(retCard);
                                int taxV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 1);
                                target.exactCardManaTaxes[retCard] = (target.exactCardManaTaxes.TryGetValue(retCard, out int curT) ? curT : 0) + taxV;
                            }
                        }
                    }
                    break;
                }

                case "steal_enemy_mana_1":
                {
                    int amtS = Mathf.Max(1, op.v1 > 0 ? op.v1 : 1);
                    target.lockedManaNext = Mathf.Min(3, target.lockedManaNext + amtS);
                    caster.currentMana += amtS;
                    break;
                }

                case "spell_tax_enemy_1r":
                    target.spellTaxTurns = Mathf.Max(target.spellTaxTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    target.spellTaxAmt = Mathf.Max(target.spellTaxAmt, Mathf.Max(1, op.v1 > 0 ? op.v1 : 2));
                    break;

                case "punish_enemy_hand_ge4":
                {
                    int minH = Mathf.Max(1, op.v2 > 0 ? op.v2 : 4);
                    if (target.hand != null && target.hand.Count >= minH)
                    {
                        int dmgP = target.hand.Count * Mathf.Max(1, op.v1 > 0 ? op.v1 : 6);
                        ApplySpellLeaderDamage(caster, target, dmgP);
                    }
                    break;
                }

                case "shatter_enemy_aether_1":
                    if (target.power > 1)
                        target.power = Mathf.Max(1, target.power - Mathf.Max(1, op.v1 > 0 ? op.v1 : 1));
                    break;

                case "freeze_enemy_center_1r":
                    if (target.slots != null)
                    {
                        int durFc = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (int ci in new[] { 2, 3 })
                        {
                            if (ci < target.slots.Length && target.slots[ci] != null && target.slots[ci].IsOccupied && target.slots[ci].currentMonster != null)
                            {
                                var cm = target.slots[ci].currentMonster;
                                if (cm.IsAlive && !cm.spellImmuneGranted && !cm.statusImmune && cm.HasPassiveSubstr("Immunity to Ice") == null)
                                    cm.frozenTurns = Mathf.Max(1, cm.frozenTurns + durFc);
                            }
                        }
                    }
                    break;

                case "phase_out_enemy_1r":
                {
                    var pe = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (pe != null && pe.IsOccupied && pe.currentMonster != null && pe.currentMonster.IsAlive)
                    {
                        pe.currentMonster.cocoonTurns = Mathf.Max(pe.currentMonster.cocoonTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                        pe.currentMonster.canAttack = false;
                    }
                    break;
                }

                case "monster_tax_enemy_1r":
                    target.monsterTaxTurns = Mathf.Max(target.monsterTaxTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    target.monsterTaxAmt = Mathf.Max(target.monsterTaxAmt, Mathf.Max(1, op.v1 > 0 ? op.v1 : 2));
                    break;

                case "silence_all_enemies_1r":
                    if (target.slots != null)
                    {
                        int durSa = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var es in target.slots)
                        {
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune && !IsUnitBarrierSilenceImmune(target, es.currentMonster))
                                es.currentMonster.silencedTurns = Mathf.Max(1, es.currentMonster.silencedTurns + durSa);
                        }
                    }
                    break;

                case "narrow_enemy_lanes_2r":
                {
                    int durNl = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                    foreach (int flI in new[] { 0, 5 })
                    {
                        if (target.laneLockedTurns != null && flI < target.laneLockedTurns.Length)
                            target.laneLockedTurns[flI] = Mathf.Max(target.laneLockedTurns[flI], durNl);
                        if (target.slots != null && flI < target.slots.Length && target.slots[flI] != null && target.slots[flI].IsOccupied && target.slots[flI].currentMonster != null)
                        {
                            var fm = target.slots[flI].currentMonster;
                            if (fm.IsAlive && !fm.spellImmuneGranted && !fm.statusImmune && fm.HasPassiveSubstr("Immunity to Ice") == null)
                                fm.frozenTurns = Mathf.Max(1, fm.frozenTurns + 1);
                        }
                    }
                    break;
                }

                case "equalize_mana_and_hand":
                {
                    int maxMCut = Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    int maxHCut = Mathf.Max(1, op.v2 > 0 ? op.v2 : 2);
                    if (target.power > caster.power)
                        target.power = Mathf.Max(1, target.power - Mathf.Min(maxMCut, target.power - caster.power));
                    if (target.hand != null && caster.hand != null && target.hand.Count > caster.hand.Count)
                    {
                        int cutH = Mathf.Min(maxHCut, target.hand.Count - caster.hand.Count);
                        for (int ci = 0; ci < cutH && target.hand.Count > 0; ci++)
                        {
                            int ri = UnityEngine.Random.Range(0, target.hand.Count);
                            var dc = target.hand[ri];
                            target.hand.RemoveAt(ri);
                            if (dc != null && target.graveyard != null) target.graveyard.Add(dc);
                        }
                    }
                    break;
                }

                case "lock_enemy_mana_3":
                    target.lockedManaNext = Mathf.Min(3, target.lockedManaNext + Mathf.Max(1, op.v1 > 0 ? op.v1 : 3));
                    target.noSacTurns = Mathf.Max(target.noSacTurns, 1);
                    break;

                case "banish_top2_enemies_to_deck":
                    if (target.slots != null)
                    {
                        int cntB = Mathf.Max(1, op.cnt > 0 ? op.cnt : 2);
                        var candsB = new List<BoardSlot>();
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                candsB.Add(es);
                        candsB.Sort((a, b) =>
                        {
                            int ca = a.currentMonster.data != null ? a.currentMonster.data.cost : 0;
                            int cb = b.currentMonster.data != null ? b.currentMonster.data.cost : 0;
                            if (cb != ca) return cb.CompareTo(ca);
                            return (b.currentMonster.baseAtk + b.currentMonster.bonusAtk + b.currentMonster.currentDef)
                                .CompareTo(a.currentMonster.baseAtk + a.currentMonster.bonusAtk + a.currentMonster.currentDef);
                        });
                        for (int bi = 0; bi < Mathf.Min(cntB, candsB.Count); bi++)
                        {
                            var bSl = candsB[bi];
                            var bm = bSl.currentMonster;
                            if (bm != null && !IsUnitBounceImmune(target, bm))
                            {
                                var bData = bm.data;
                                bSl.ClearSlot();
                                if (bData != null && bData.id > 0 && bData.id < 9000 && target.deck != null)
                                    target.deck.Add(bData);
                            }
                        }
                    }
                    break;

                case "piercing_bolt_overkill":
                {
                    var pbSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (pbSl != null && pbSl.IsOccupied && pbSl.currentMonster != null && pbSl.currentMonster.IsAlive)
                    {
                        int dmgP = Mathf.Max(1, op.v1 > 0 ? op.v1 : 7) + spBonus;
                        int preD = pbSl.currentMonster.currentDef;
                        ApplyTargetDamageWithReduction(target, pbSl.currentMonster, dmgP);
                        if (!pbSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, pbSl);
                        int ovP = Mathf.Max(0, dmgP - preD);
                        if (ovP > 0) ApplySpellLeaderDamage(caster, target, ovP);
                    }
                    break;
                }

                case "burn_single_2r":
                {
                    var bs2 = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bs2 != null && bs2.IsOccupied && bs2.currentMonster != null && bs2.currentMonster.IsAlive &&
                        !bs2.currentMonster.statusImmune && !IsSelfDotsBanned(caster) &&
                        bs2.currentMonster.HasPassiveSubstr("Moisture Shield") == null &&
                        bs2.currentMonster.HasPassiveSubstr("Immunity to Fire") == null &&
                        bs2.currentMonster.HasPassiveSubstr("Water Resilience") == null)
                    {
                        bs2.currentMonster.burnDmg = 6;
                        bs2.currentMonster.burnTurns = Mathf.Max(bs2.currentMonster.burnTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 2));
                    }
                    break;
                }

                case "grant_haste_1":
                    foreach (var hSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!hSl.currentMonster.IsBarrier)
                        {
                            hSl.currentMonster.hasHaste = true;
                            hSl.currentMonster.canAttack = true;
                        }
                    break;

                case "pain_to_atk_buff_1":
                {
                    int selfD = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                    int atkG = Mathf.Max(1, op.atk > 0 ? op.atk : 5);
                    foreach (var pSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!pSl.currentMonster.IsBarrier && pSl.currentMonster.currentDef > selfD)
                        {
                            pSl.currentMonster.TakeDamage(selfD);
                            if (pSl.currentMonster.IsAlive) pSl.currentMonster.ApplyPermBuff(atkG, 0);
                        }
                    break;
                }

                case "extend_all_burns_1r":
                    if (target.slots != null)
                    {
                        int addR = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        int pingB = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3) + spBonus;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && es.currentMonster.burnTurns > 0)
                            {
                                es.currentMonster.burnTurns += addR;
                                ApplyTargetDamageWithReduction(target, es.currentMonster, pingB, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    }
                    break;

                case "dmg_enemy_center_6":
                    if (target.slots != null)
                    {
                        int dmgC = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus;
                        foreach (int ci in new[] { 2, 3 })
                            if (ci < target.slots.Length && target.slots[ci] != null && target.slots[ci].IsOccupied &&
                                target.slots[ci].currentMonster != null && target.slots[ci].currentMonster.IsAlive &&
                                !target.slots[ci].currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, target.slots[ci].currentMonster, dmgC, isAoe: true);
                                if (!target.slots[ci].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, target.slots[ci]);
                            }
                    }
                    break;

                case "bounty_strike_mana":
                {
                    var bsSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bsSl != null && bsSl.IsOccupied && bsSl.currentMonster != null && bsSl.currentMonster.IsAlive)
                    {
                        int dmgB = Mathf.Max(1, op.v1 > 0 ? op.v1 : 11) + spBonus;
                        ApplyTargetDamageWithReduction(target, bsSl.currentMonster, dmgB);
                        if (!bsSl.currentMonster.IsAlive)
                        {
                            HandleSpellMonsterDeath(target, caster, bsSl);
                            caster.currentMana += Mathf.Max(1, op.v2 > 0 ? op.v2 : 2);
                        }
                    }
                    break;
                }

                case "exec_damaged_enemy_12":
                {
                    var exSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (exSl != null && exSl.IsOccupied && exSl.currentMonster != null && exSl.currentMonster.IsAlive)
                    {
                        var em = exSl.currentMonster;
                        int baseD = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8);
                        bool isVuln = em.currentDef < em.baseDef || em.burnTurns > 0;
                        int dmgE = (isVuln ? baseD * 2 : baseD) + spBonus;
                        ApplyTargetDamageWithReduction(target, em, dmgE);
                        if (!em.IsAlive) HandleSpellMonsterDeath(target, caster, exSl);
                    }
                    break;
                }

                case "dmg_leader_if_opp_below_200":
                {
                    int thresh = Mathf.Max(1, op.cap > 0 ? op.cap : 200);
                    int dmgF = (target.currentHp <= thresh ? Mathf.Max(1, op.v2 > 0 ? op.v2 : 28) : Mathf.Max(1, op.v1 > 0 ? op.v1 : 15)) + spBonus;
                    ApplySpellLeaderDamage(caster, target, dmgF);
                    break;
                }

                case "dmg_leader_per_enemy_5":
                {
                    int cntE = CountAliveBoardMonsters(target);
                    if (cntE > 0) ApplySpellLeaderDamage(caster, target, cntE * Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus);
                    break;
                }

                case "ember_splash_adj":
                {
                    var spSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (spSl != null && spSl.IsOccupied && spSl.currentMonster != null && spSl.currentMonster.IsAlive)
                    {
                        int tIdx = spSl.slotIndex;
                        int mainD = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8) + spBonus;
                        int adjD = Mathf.Max(1, op.v2 > 0 ? op.v2 : 4) + spBonus;
                        ApplyTargetDamageWithReduction(target, spSl.currentMonster, mainD);
                        if (!spSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, spSl);
                        if (target.slots != null)
                        {
                            foreach (int ai in new[] { tIdx - 1, tIdx + 1 })
                                if (ai >= 0 && ai < target.slots.Length && target.slots[ai] != null && target.slots[ai].IsOccupied &&
                                    target.slots[ai].currentMonster != null && target.slots[ai].currentMonster.IsAlive &&
                                    !target.slots[ai].currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, target.slots[ai].currentMonster, adjD, isAoe: true);
                                    if (!target.slots[ai].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, target.slots[ai]);
                                }
                        }
                    }
                    break;
                }

                case "titan_scorch_30pct":
                {
                    var tsSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (tsSl != null && tsSl.IsOccupied && tsSl.currentMonster != null && tsSl.currentMonster.IsAlive)
                    {
                        int minD = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6);
                        int pctD = Mathf.Max(1, op.pct > 0 ? op.pct : 35);
                        int dmgTs = Mathf.Max(minD, StrictRoundPct(tsSl.currentMonster.baseDef, pctD)) + spBonus;
                        ApplyTargetDamageWithReduction(target, tsSl.currentMonster, dmgTs);
                        if (!tsSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, tsSl);
                    }
                    break;
                }

                case "overkill_cannon_ally_atk":
                {
                    var ocSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    int bestAtk = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                                bestAtk = Mathf.Max(bestAtk, s.currentMonster.baseAtk + s.currentMonster.bonusAtk);
                    if (ocSl != null && ocSl.IsOccupied && ocSl.currentMonster != null && ocSl.currentMonster.IsAlive && bestAtk > 0)
                    {
                        int dmgOc = bestAtk + spBonus;
                        int preD = ocSl.currentMonster.currentDef;
                        ApplyTargetDamageWithReduction(target, ocSl.currentMonster, dmgOc);
                        if (!ocSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, ocSl);
                        int ovC = Mathf.Max(0, dmgOc - preD);
                        if (ovC > 0) ApplySpellLeaderDamage(caster, target, ovC);
                    }
                    break;
                }

                case "random_bolts_fire":
                {
                    int nB = Mathf.Max(1, op.cnt > 0 ? op.cnt : 4);
                    int dB = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus;
                    for (int bi = 0; bi < nB; bi++)
                    {
                        var elig = new List<BoardSlot>();
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                    elig.Add(es);
                        if (elig.Count > 0)
                        {
                            var pick = elig[UnityEngine.Random.Range(0, elig.Count)];
                            ApplyTargetDamageWithReduction(target, pick.currentMonster, dB);
                            if (!pick.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, pick);
                        }
                        else
                        {
                            ApplySpellLeaderDamage(caster, target, dB);
                        }
                    }
                    break;
                }

                case "aoe_burn_all_2r":
                    if (target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int durAb = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune &&
                                es.currentMonster.HasPassiveSubstr("Moisture Shield") == null &&
                                es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null &&
                                es.currentMonster.HasPassiveSubstr("Water Resilience") == null)
                            {
                                es.currentMonster.burnDmg = 6;
                                es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, durAb);
                            }
                    }
                    break;

                case "break_reflect_evasion_1t":
                    if (target.slots != null)
                    {
                        int pingRe = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                var em = es.currentMonster;
                                bool hasRefEv = em.bonusReflectFlat > 0 || em.HasActiveReflectPct() || em.bonusEvasionPct > 0 || em.evasionTurns > 0 || UnitHasPassiveKind(em, "reflect") || em.HasPassiveSubstr("Reflect") != null || em.HasPassiveSubstr("Evasion") != null;
                                if (hasRefEv)
                                {
                                    em.bonusReflectFlat = 0;
                                    em.bonusReflectPct = 0;
                                    em.bonusEvasionPct = 0;
                                    em.evasionTurns = 0;
                                    ApplyTargetDamageWithReduction(target, em, pingRe, isAoe: true);
                                    if (!em.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                            }
                    }
                    break;

                case "dmg_leader_per_own_hand_5":
                    if (caster.hand != null && caster.hand.Count > 0)
                        ApplySpellLeaderDamage(caster, target, caster.hand.Count * Mathf.Max(1, op.v1 > 0 ? op.v1 : 5) + spBonus);
                    break;

                case "solar_strike_blood":
                {
                    int hpC = Mathf.Max(1, op.self_dmg > 0 ? op.self_dmg : 15);
                    if (caster.currentHp > hpC)
                    {
                        caster.TakeLeaderDamage(hpC);
                        if (caster.IsAlive) ApplySpellLeaderDamage(caster, target, Mathf.Max(1, op.v1 > 0 ? op.v1 : 34) + spBonus);
                    }
                    break;
                }

                case "aoe_enemy_and_leader_10":
                {
                    int dmgV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 10) + spBonus;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgV, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    ApplySpellLeaderDamage(caster, target, dmgV);
                    break;
                }

                case "detonate_burns_x2":
                    if (target.slots != null)
                    {
                        int multB = Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && es.currentMonster.burnTurns > 0)
                            {
                                int remB = es.currentMonster.burnTurns * 6;
                                if (!IsUnitDotUncleansableByEnemyCovenant(es.currentMonster))
                                {
                                    es.currentMonster.burnTurns = 0;
                                    es.currentMonster.burnDmg = 0;
                                }
                                ApplyTargetDamageWithReduction(target, es.currentMonster, remB * multB + spBonus, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    }
                    break;

                case "meteor_shatter_barriers":
                    if (target.slots != null)
                    {
                        int baseM = Mathf.Max(1, op.v1 > 0 ? op.v1 : 12);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int dm = ((es.currentMonster.IsBarrier || IsMonsterTaunt(es.currentMonster)) ? baseM * 2 : baseM) + spBonus;
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dm, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    }
                    break;

                case "arena_firestorm_16_burn":
                    if (target.slots != null)
                    {
                        int dmgFs = Mathf.Max(1, op.v1 > 0 ? op.v1 : 16) + spBonus;
                        int durFs = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgFs, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                else if (!es.currentMonster.statusImmune && !IsSelfDotsBanned(caster) &&
                                    es.currentMonster.HasPassiveSubstr("Moisture Shield") == null &&
                                    es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null &&
                                    es.currentMonster.HasPassiveSubstr("Water Resilience") == null)
                                {
                                    es.currentMonster.burnDmg = 6;
                                    es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, durFs);
                                }
                            }
                    }
                    break;

                case "triple_blaze_3x12":
                {
                    int hitsTb = Mathf.Max(1, op.cnt > 0 ? op.cnt : 3);
                    int dmgTb = Mathf.Max(1, op.v1 > 0 ? op.v1 : 12) + spBonus;
                    var eligTb = new List<BoardSlot>();
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                eligTb.Add(es);
                    int struck = 0;
                    while (struck < hitsTb && eligTb.Count > 0)
                    {
                        int ri = UnityEngine.Random.Range(0, eligTb.Count);
                        var pick = eligTb[ri];
                        eligTb.RemoveAt(ri);
                        ApplyTargetDamageWithReduction(target, pick.currentMonster, dmgTb);
                        if (!pick.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, pick);
                        struck++;
                    }
                    int left = hitsTb - struck;
                    if (left > 0) ApplySpellLeaderDamage(caster, target, left * dmgTb);
                    break;
                }

                case "pyro_apocalypse_both_18":
                {
                    int dmgPa = Mathf.Max(1, op.v1 > 0 ? op.v1 : 18) + spBonus;
                    int perKill = Mathf.Max(1, op.v2 > 0 ? op.v2 : 8);
                    int killsPa = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                ApplyTargetDamageWithReduction(caster, s.currentMonster, dmgPa, isAoe: true);
                                if (!s.currentMonster.IsAlive) { HandleSpellMonsterDeath(caster, target, s); }
                            }
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgPa, isAoe: true);
                                if (!es.currentMonster.IsAlive) { HandleSpellMonsterDeath(target, caster, es); killsPa++; }
                            }
                    if (killsPa > 0) ApplySpellLeaderDamage(caster, target, killsPa * perKill);
                    break;
                }

                case "pyroclasm_20pct_leader":
                {
                    int pctPc = Mathf.Max(1, op.pct > 0 ? op.pct : 20);
                    int minPc = Mathf.Max(1, op.v1 > 0 ? op.v1 : 25);
                    int capPc = Mathf.Max(minPc, op.cap > 0 ? op.cap : 60);
                    int dmgPc = Mathf.Min(capPc, Mathf.Max(minPc, StrictRoundPct(target.currentHp, pctPc))) + spBonus;
                    ApplySpellLeaderDamage(caster, target, dmgPc);
                    break;
                }

                case "supernova_allies_atk_haste":
                    if (caster.slots != null)
                    {
                        int atkSn = Mathf.Max(1, op.atk > 0 ? op.atk : 6);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                s.currentMonster.ApplyPermBuff(atkSn, 0);
                                s.currentMonster.hasHaste = true;
                                s.currentMonster.canAttack = true;
                            }
                    }
                    break;

                case "starfire_cataclysm_t7":
                {
                    int dmgAoe = Mathf.Max(1, op.v1 > 0 ? op.v1 : 22) + spBonus;
                    int dmgFace = Mathf.Max(1, op.v2 > 0 ? op.v2 : 35) + spBonus;
                    int durSc = Mathf.Max(1, op.dur > 0 ? op.dur : 3);
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgAoe, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                else if (!es.currentMonster.statusImmune && !IsSelfDotsBanned(caster) &&
                                    es.currentMonster.HasPassiveSubstr("Moisture Shield") == null &&
                                    es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null &&
                                    es.currentMonster.HasPassiveSubstr("Water Resilience") == null)
                                {
                                    es.currentMonster.burnDmg = 6;
                                    es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, durSc);
                                }
                            }
                    ApplySpellLeaderDamage(caster, target, dmgFace);
                    break;
                }

                case "poison_single_perm":
                {
                    var ps1 = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (ps1 != null && ps1.IsOccupied && ps1.currentMonster != null && ps1.currentMonster.IsAlive &&
                        !ps1.currentMonster.statusImmune && !IsSelfDotsBanned(caster) &&
                        ps1.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                        ps1.currentMonster.poisonDmg = 3;
                    break;
                }

                case "bleed_single_3r":
                {
                    var bls1 = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bls1 != null && bls1.IsOccupied && bls1.currentMonster != null && bls1.currentMonster.IsAlive &&
                        !bls1.currentMonster.IsBarrier && !bls1.currentMonster.statusImmune && !IsSelfDotsBanned(caster))
                    {
                        bls1.currentMonster.bleedDmg = 5;
                        bls1.currentMonster.bleedTurns = Mathf.Max(bls1.currentMonster.bleedTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 3));
                    }
                    break;
                }

                case "grant_on_hit_poison":
                    foreach (var pSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!pSl.currentMonster.IsBarrier)
                            pSl.currentMonster.onHitPoison = Mathf.Max(pSl.currentMonster.onHitPoison, 3);
                    break;

                case "corrode_enemy_max_def_6":
                {
                    var cs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (cs != null && cs.IsOccupied && cs.currentMonster != null && cs.currentMonster.IsAlive)
                    {
                        int cutD = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6);
                        cs.currentMonster.baseDef = Mathf.Max(1, cs.currentMonster.baseDef - cutD);
                        cs.currentMonster.currentDef = Mathf.Min(cs.currentMonster.currentDef, cs.currentMonster.baseDef);
                    }
                    break;
                }

                case "apply_vulnerable_1r":
                {
                    var vs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (vs != null && vs.IsOccupied && vs.currentMonster != null && vs.currentMonster.IsAlive && !vs.currentMonster.statusImmune)
                        vs.currentMonster.vulnerableTurns = Mathf.Max(vs.currentMonster.vulnerableTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;
                }

                case "apply_contagion_3r":
                {
                    var cts = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (cts != null && cts.IsOccupied && cts.currentMonster != null && cts.currentMonster.IsAlive &&
                        !cts.currentMonster.IsBarrier && !cts.currentMonster.statusImmune && !IsSelfDotsBanned(caster))
                    {
                        cts.currentMonster.contagionTurns = Mathf.Max(cts.currentMonster.contagionTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 3));
                    }
                    break;
                }

                case "anti_heal_leader_1r":
                    target.leaderAntiHealTurns = Mathf.Max(target.leaderAntiHealTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "blighted_fang_strike":
                {
                    var bfSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bfSl != null && bfSl.IsOccupied && bfSl.currentMonster != null && bfSl.currentMonster.IsAlive)
                    {
                        var em = bfSl.currentMonster;
                        bool hasDot = em.poisonDmg > 0 || em.bleedDmg > 0 || em.contagionTurns > 0;
                        int dmgBf = (hasDot ? Mathf.Max(1, op.v2 > 0 ? op.v2 : 15) : Mathf.Max(1, op.v1 > 0 ? op.v1 : 7)) + spBonus;
                        ApplyTargetDamageWithReduction(target, em, dmgBf);
                        if (!em.IsAlive) HandleSpellMonsterDeath(target, caster, bfSl);
                    }
                    break;
                }

                case "bleed_two_random_3r":
                    if (target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int durBt = Mathf.Max(1, op.dur > 0 ? op.dur : 3);
                        int cntBt = Mathf.Max(1, op.cnt > 0 ? op.cnt : 2);
                        var eligBt = new List<BoardSlot>();
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsBarrier && !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                                eligBt.Add(es);
                        for (int bi = 0; bi < cntBt && eligBt.Count > 0; bi++)
                        {
                            int ri = UnityEngine.Random.Range(0, eligBt.Count);
                            var pick = eligBt[ri];
                            eligBt.RemoveAt(ri);
                            pick.currentMonster.bleedDmg = 5;
                            pick.currentMonster.bleedTurns = Mathf.Max(pick.currentMonster.bleedTurns, durBt);
                        }
                    }
                    break;

                case "trigger_all_dots_now":
                    if (target.slots != null)
                    {
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                var em = es.currentMonster;
                                int totDot = (em.poisonDmg > 0 ? 3 : 0) + (em.bleedDmg > 0 ? 5 : 0) + (em.contagionTurns > 0 ? 2 : 0);
                                if (totDot > 0)
                                {
                                    ApplyTargetDamageWithReduction(target, em, totDot, isAoe: true);
                                    if (!em.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                            }
                    }
                    break;

                case "sleep_enemy_2r":
                {
                    var sls = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (sls != null && sls.IsOccupied && sls.currentMonster != null && sls.currentMonster.IsAlive && !sls.currentMonster.statusImmune)
                        sls.currentMonster.sleepTurns = Mathf.Max(sls.currentMonster.sleepTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 2));
                    break;
                }

                case "blind_and_poison_enemy":
                {
                    var bpSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bpSl != null && bpSl.IsOccupied && bpSl.currentMonster != null && bpSl.currentMonster.IsAlive && !bpSl.currentMonster.statusImmune)
                    {
                        bpSl.currentMonster.blindTurns = Mathf.Max(bpSl.currentMonster.blindTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                        if (!IsSelfDotsBanned(caster) && bpSl.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                            bpSl.currentMonster.poisonDmg = 3;
                    }
                    break;
                }

                case "poison_target_and_adj":
                {
                    var pnSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (pnSl != null && target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int tIdx = pnSl.slotIndex;
                        foreach (int ai in new[] { tIdx - 1, tIdx, tIdx + 1 })
                            if (ai >= 0 && ai < target.slots.Length && target.slots[ai] != null && target.slots[ai].IsOccupied &&
                                target.slots[ai].currentMonster != null && target.slots[ai].currentMonster.IsAlive &&
                                !target.slots[ai].currentMonster.spellImmuneGranted && !target.slots[ai].currentMonster.statusImmune &&
                                target.slots[ai].currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                                target.slots[ai].currentMonster.poisonDmg = 3;
                    }
                    break;
                }

                case "aoe_bleed_all_3r":
                    if (target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int durBa = Mathf.Max(1, op.dur > 0 ? op.dur : 3);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsBarrier && !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                            {
                                es.currentMonster.bleedDmg = 5;
                                es.currentMonster.bleedTurns = Mathf.Max(es.currentMonster.bleedTurns, durBa);
                            }
                    }
                    break;

                case "acid_melt_halve_max_def":
                {
                    var amSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (amSl != null && amSl.IsOccupied && amSl.currentMonster != null && amSl.currentMonster.IsAlive)
                    {
                        int cutAm = Mathf.Max(1, StrictRoundPct(amSl.currentMonster.baseDef, Mathf.Max(1, op.pct > 0 ? op.pct : 40)));
                        amSl.currentMonster.baseDef = Mathf.Max(1, amSl.currentMonster.baseDef - cutAm);
                        amSl.currentMonster.currentDef = Mathf.Min(amSl.currentMonster.currentDef, amSl.currentMonster.baseDef);
                    }
                    break;
                }

                case "mercy_kill_dot_below_50":
                {
                    var mkSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (mkSl != null && mkSl.IsOccupied && mkSl.currentMonster != null && mkSl.currentMonster.IsAlive)
                    {
                        var em = mkSl.currentMonster;
                        if (em.poisonDmg > 0 || em.bleedDmg > 0 || em.contagionTurns > 0)
                        {
                            int thresh = Mathf.Max(1, StrictRoundPct(em.baseDef, Mathf.Max(1, op.pct > 0 ? op.pct : 50)));
                            if (em.currentDef <= thresh)
                            {
                                em.currentDef = 0;
                                HandleSpellMonsterDeath(target, caster, mkSl);
                            }
                        }
                    }
                    break;
                }

                case "aoe_contagion_all_4r":
                    if (target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int durCa = Mathf.Max(1, op.dur > 0 ? op.dur : 4);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsBarrier && !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                            {
                                es.currentMonster.contagionTurns = Mathf.Max(es.currentMonster.contagionTurns, durCa);
                            }
                    }
                    break;

                case "grant_on_hit_bleed_double_strike":
                    foreach (var bSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!bSl.currentMonster.IsBarrier)
                        {
                            bSl.currentMonster.onHitBleed = Mathf.Max(bSl.currentMonster.onHitBleed, 5);
                            bSl.currentMonster.doubleStrike = true;
                        }
                    break;

                case "hemorrhage_bleed_to_leader":
                {
                    int uDmg = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus;
                    int lDmg = Mathf.Max(1, op.v2 > 0 ? op.v2 : 8);
                    int hitsHm = 0;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted &&
                                (es.currentMonster.poisonDmg > 0 || es.currentMonster.bleedDmg > 0 || es.currentMonster.contagionTurns > 0))
                            {
                                hitsHm++;
                                ApplyTargetDamageWithReduction(target, es.currentMonster, uDmg, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    if (hitsHm > 0) ApplySpellLeaderDamage(caster, target, hitsHm * lDmg);
                    break;
                }

                case "plague_spread_all":
                {
                    var psSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (psSl != null && psSl.IsOccupied && psSl.currentMonster != null && target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        var src = psSl.currentMonster;
                        foreach (var es in target.slots)
                            if (es != null && es != psSl && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                            {
                                var dst = es.currentMonster;
                                if (src.poisonDmg > 0 && dst.HasPassiveSubstr("Immunity to Poison") == null) dst.poisonDmg = 3;
                                if (src.bleedDmg > 0 && !dst.IsBarrier) { dst.bleedDmg = 5; dst.bleedTurns = Mathf.Max(dst.bleedTurns, Mathf.Max(1, src.bleedTurns)); }
                                if (src.contagionTurns > 0 && !dst.IsBarrier) { dst.contagionTurns = Mathf.Max(dst.contagionTurns, src.contagionTurns); }
                                if (src.burnTurns > 0 && dst.HasPassiveSubstr("Immunity to Fire") == null) { dst.burnDmg = 6; dst.burnTurns = Mathf.Max(dst.burnTurns, src.burnTurns); }
                            }
                    }
                    break;
                }

                case "no_heal_all_2r":
                {
                    int durNh = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                    int dmgNh = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6) + spBonus;
                    target.leaderAntiHealTurns = Mathf.Max(target.leaderAntiHealTurns, durNh);
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                if (!es.currentMonster.statusImmune) es.currentMonster.antiHealTurns = Mathf.Max(es.currentMonster.antiHealTurns, durNh);
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgNh, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    break;
                }

                case "shifting_curse_heavy_8":
                {
                    var scSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (scSl != null && scSl.IsOccupied && scSl.currentMonster != null && scSl.currentMonster.IsAlive)
                        scSl.currentMonster.shiftingCurseDmg = Mathf.Max(scSl.currentMonster.shiftingCurseDmg, Mathf.Max(1, op.v1 > 0 ? op.v1 : 8));
                    break;
                }

                case "plague_cloud_poison_vuln_all":
                    if (target.slots != null)
                    {
                        int durPv = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                            {
                                if (!IsSelfDotsBanned(caster) && es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null)
                                    es.currentMonster.poisonDmg = 3;
                                es.currentMonster.vulnerableTurns = Mathf.Max(es.currentMonster.vulnerableTurns, durPv);
                            }
                    }
                    break;

                case "black_pestilence_triple_dot":
                    if (target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        int cntBp = Mathf.Max(1, op.cnt > 0 ? op.cnt : 2);
                        var candsBp = new List<MonsterInstance>();
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                                candsBp.Add(es.currentMonster);
                        candsBp.Sort((a, b) =>
                        {
                            int ca = a.data != null ? a.data.cost : 0;
                            int cb = b.data != null ? b.data.cost : 0;
                            if (cb != ca) return cb.CompareTo(ca);
                            return (b.baseAtk + b.bonusAtk + b.currentDef).CompareTo(a.baseAtk + a.bonusAtk + a.currentDef);
                        });
                        for (int bi = 0; bi < Mathf.Min(cntBp, candsBp.Count); bi++)
                        {
                            var bm = candsBp[bi];
                            if (bm.HasPassiveSubstr("Immunity to Poison") == null) bm.poisonDmg = 3;
                            if (!bm.IsBarrier)
                            {
                                bm.bleedDmg = 5; bm.bleedTurns = Mathf.Max(bm.bleedTurns, 3);
                                bm.contagionTurns = Mathf.Max(bm.contagionTurns, 4);
                            }
                        }
                    }
                    break;

                case "corrode_all_enemies_30pct":
                    if (target.slots != null)
                    {
                        int pctCa = Mathf.Max(1, op.pct > 0 ? op.pct : 30);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int cutCa = Mathf.Max(1, StrictRoundPct(es.currentMonster.baseDef, pctCa));
                                es.currentMonster.baseDef = Mathf.Max(1, es.currentMonster.baseDef - cutCa);
                                es.currentMonster.currentDef = Mathf.Min(es.currentMonster.currentDef, es.currentMonster.baseDef);
                            }
                    }
                    break;

                case "mass_sleep_and_blind_2r":
                    if (target.slots != null)
                    {
                        int durSl = Mathf.Max(1, op.dur > 0 ? op.dur : 2);
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.statusImmune)
                            {
                                var em = es.currentMonster;
                                if (em.poisonDmg > 0 || em.bleedDmg > 0 || em.contagionTurns > 0)
                                    em.sleepTurns = Mathf.Max(em.sleepTurns, durSl);
                                else
                                    em.blindTurns = Mathf.Max(em.blindTurns, 1);
                            }
                    }
                    break;

                case "plague_drain_exec_heal":
                    if (target.slots != null)
                    {
                        int healK = Mathf.Max(1, op.v1 > 0 ? op.v1 : 15);
                        int killsPd = 0;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                var em = es.currentMonster;
                                int aff = (em.poisonDmg > 0 ? 1 : 0) + (em.bleedDmg > 0 ? 1 : 0) + (em.contagionTurns > 0 ? 1 : 0);
                                if (aff >= 2)
                                {
                                    em.currentDef = 0;
                                    HandleSpellMonsterDeath(target, caster, es);
                                    killsPd++;
                                }
                            }
                        if (killsPd > 0) caster.HealLeader(killsPd * healK, target);
                    }
                    break;

                case "eternal_viper_doom_t7":
                    if (target.slots != null)
                    {
                        int dmgVd = Mathf.Max(1, op.v1 > 0 ? op.v1 : 20) + spBonus;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                var em = es.currentMonster;
                                if (!em.statusImmune && !IsSelfDotsBanned(caster))
                                {
                                    if (em.HasPassiveSubstr("Immunity to Poison") == null) em.poisonDmg = 3;
                                    if (!em.IsBarrier)
                                    {
                                        em.bleedDmg = 5; em.bleedTurns = Mathf.Max(em.bleedTurns, 3);
                                        em.contagionTurns = Mathf.Max(em.contagionTurns, 4);
                                    }
                                }
                                ApplyTargetDamageWithReduction(target, em, dmgVd, isAoe: true);
                                if (!em.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    }
                    break;

                case "buff_ally_def_7":
                    foreach (var dSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        dSl.currentMonster.ApplyPermBuff(0, Mathf.Max(1, op.deff > 0 ? op.deff : 7));
                    break;

                case "grant_taunt_perm":
                    foreach (var tSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!tSl.currentMonster.IsStealthed) tSl.currentMonster.tauntGranted = !IsSelfTauntStealthBanned(caster);
                    break;

                case "grant_reflect_50_perm":
                    foreach (var rSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        rSl.currentMonster.bonusReflectPct = MonsterInstance.FixedReflectPct;
                    break;

                case "root_enemy_2r":
                {
                    var rtSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (rtSl != null && rtSl.IsOccupied && rtSl.currentMonster != null && rtSl.currentMonster.IsAlive && !rtSl.currentMonster.statusImmune)
                        rtSl.currentMonster.rootedTurns = Mathf.Max(rtSl.currentMonster.rootedTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 2));
                    break;
                }

                case "fortify_barriers_taunts_5":
                    if (caster.slots != null)
                    {
                        int defB = Mathf.Max(1, op.deff > 0 ? op.deff : 5);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                                (s.currentMonster.IsBarrier || IsMonsterTaunt(s.currentMonster)))
                                s.currentMonster.ApplyPermBuff(0, defB);
                    }
                    break;

                case "grant_armor_reduce_3_perm":
                    foreach (var aSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        aSl.currentMonster.flatDamageReduction += Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                    break;

                case "fortify_center_allies_4":
                    if (caster.slots != null)
                    {
                        int defC = Mathf.Max(1, op.deff > 0 ? op.deff : 4);
                        foreach (int ci in new[] { 2, 3 })
                            if (ci < caster.slots.Length && caster.slots[ci] != null && caster.slots[ci].IsOccupied &&
                                caster.slots[ci].currentMonster != null && caster.slots[ci].currentMonster.IsAlive)
                                caster.slots[ci].currentMonster.ApplyPermBuff(0, defC);
                    }
                    break;

                case "leader_face_recoil_50_1r":
                    caster.leaderFaceRecoilTurns = Mathf.Max(caster.leaderFaceRecoilTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "summon_real_barrier_t2":
                    if (GameManager.Instance != null && GameManager.Instance.allMonsters != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int bTier = Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                        var bPool = new List<MonsterData>();
                        foreach (var md in GameManager.Instance.allMonsters)
                            if (md != null && md.is_barrier && md.cost == bTier) bPool.Add(md);
                        if (bPool.Count > 0)
                        {
                            var pickB = bPool[UnityEngine.Random.Range(0, bPool.Count)];
                            var spB = SpawnRealCatalogMonster(caster, target, pickB.id, haste: false,
                                fallbackAtk: pickB.atk, fallbackDef: pickB.def, fallbackName: pickB.name, fallbackTribe: pickB.tribe ?? "Golems", overrideStats: false);
                            if (spB != null) spB.isSummonedSpawn = true;
                        }
                    }
                    break;

                case "grant_spell_immune_perm":
                    foreach (var siSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        siSl.currentMonster.spellImmuneGranted = true;
                        siSl.currentMonster.spellImmuneTempTurns = 0;
                    }
                    break;

                case "def_slam_single_50":
                {
                    var dsSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    int topD = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                topD = Mathf.Max(topD, s.currentMonster.currentDef);
                    if (dsSl != null && dsSl.IsOccupied && dsSl.currentMonster != null && dsSl.currentMonster.IsAlive && topD > 0)
                    {
                        int capDs = Mathf.Max(1, op.cap > 0 ? op.cap : 22);
                        int pctDs = Mathf.Max(1, op.pct > 0 ? op.pct : 50);
                        int dmgDs = Mathf.Min(capDs, Mathf.Max(1, StrictRoundPct(topD, pctDs))) + spBonus;
                        ApplyTargetDamageWithReduction(target, dsSl.currentMonster, dmgDs);
                        if (!dsSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, dsSl);
                    }
                    break;
                }

                case "grant_undying_1r":
                    foreach (var udSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        udSl.currentMonster.undyingTurns = Mathf.Max(udSl.currentMonster.undyingTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "phalanx_def5_center_taunt":
                    if (caster.slots != null)
                    {
                        int defP = Mathf.Max(1, op.deff > 0 ? op.deff : 5);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.ApplyPermBuff(0, defP);
                        foreach (int ci in new[] { 2, 3 })
                            if (ci < caster.slots.Length && caster.slots[ci] != null && caster.slots[ci].IsOccupied &&
                                caster.slots[ci].currentMonster != null && caster.slots[ci].currentMonster.IsAlive && !caster.slots[ci].currentMonster.IsStealthed)
                                caster.slots[ci].currentMonster.tauntGranted = !IsSelfTauntStealthBanned(caster);
                    }
                    break;

                case "grant_damage_cap_armor_8":
                {
                    int capA = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8);
                    foreach (var caSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        caSl.currentMonster.damageCapArmor = caSl.currentMonster.damageCapArmor <= 0 ? capA : Mathf.Min(caSl.currentMonster.damageCapArmor, capA);
                    break;
                }

                case "grant_spell_intercept_perm":
                {
                    int icV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8);
                    foreach (var icSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        icSl.currentMonster.spellInterceptDmg = icV;
                    break;
                }

                case "retribution_seal_50_atk":
                {
                    if (target.slots != null)
                    {
                        BoardSlot stRs = null;
                        int bestA = 0;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsBarrier && !es.currentMonster.spellImmuneGranted)
                            {
                                int ea = es.currentMonster.baseAtk + es.currentMonster.bonusAtk;
                                if (ea > bestA) { bestA = ea; stRs = es; }
                            }
                        if (stRs != null && bestA > 0)
                        {
                            int dmgRs = Mathf.Max(1, StrictRoundPct(bestA, 50)) + spBonus;
                            ApplyTargetDamageWithReduction(target, stRs.currentMonster, dmgRs);
                            if (!stRs.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, stRs);
                        }
                    }
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && s.currentMonster.IsBarrier)
                                s.currentMonster.bonusReflectPct = MonsterInstance.FixedReflectPct;
                    break;
                }

                case "def_slam_cleave_60":
                {
                    var dcSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    int topD = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                topD = Mathf.Max(topD, s.currentMonster.currentDef);
                    if (dcSl != null && dcSl.IsOccupied && dcSl.currentMonster != null && dcSl.currentMonster.IsAlive && topD > 0)
                    {
                        int tIdx = dcSl.slotIndex;
                        int mainDc = Mathf.Min(Mathf.Max(1, op.cap > 0 ? op.cap : 28), Mathf.Max(1, StrictRoundPct(topD, Mathf.Max(1, op.pct > 0 ? op.pct : 60)))) + spBonus;
                        int adjDc = Mathf.Max(1, StrictRoundPct(mainDc, 50));
                        ApplyTargetDamageWithReduction(target, dcSl.currentMonster, mainDc);
                        if (!dcSl.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, dcSl);
                        if (target.slots != null)
                            foreach (int ai in new[] { tIdx - 1, tIdx + 1 })
                                if (ai >= 0 && ai < target.slots.Length && target.slots[ai] != null && target.slots[ai].IsOccupied &&
                                    target.slots[ai].currentMonster != null && target.slots[ai].currentMonster.IsAlive &&
                                    !target.slots[ai].currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, target.slots[ai].currentMonster, adjDc, isAoe: true);
                                    if (!target.slots[ai].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, target.slots[ai]);
                                }
                    }
                    break;
                }

                case "summon_real_barrier_t4":
                    if (GameManager.Instance != null && GameManager.Instance.allMonsters != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int bTier = Mathf.Max(1, op.v1 > 0 ? op.v1 : 4);
                        var bPool = new List<MonsterData>();
                        foreach (var md in GameManager.Instance.allMonsters)
                            if (md != null && md.is_barrier && md.cost == bTier) bPool.Add(md);
                        if (bPool.Count > 0)
                        {
                            var pickB = bPool[UnityEngine.Random.Range(0, bPool.Count)];
                            var spB = SpawnRealCatalogMonster(caster, target, pickB.id, haste: false,
                                fallbackAtk: pickB.atk, fallbackDef: pickB.def, fallbackName: pickB.name, fallbackTribe: pickB.tribe ?? "Golems", overrideStats: false);
                            if (spB != null) spB.isSummonedSpawn = true;
                        }
                    }
                    break;

                case "copy_highest_def_to_ally":
                {
                    int maxD = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                maxD = Mathf.Max(maxD, s.currentMonster.currentDef);
                    if (target.slots != null)
                        foreach (var s in target.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                maxD = Mathf.Max(maxD, s.currentMonster.currentDef);
                    foreach (var cpSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (maxD > cpSl.currentMonster.currentDef)
                            cpSl.currentMonster.ApplyPermBuff(0, maxD - cpSl.currentMonster.currentDef);
                    break;
                }

                case "all_allies_armor4_cleanse":
                    if (caster.slots != null)
                    {
                        int armV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 4);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.flatDamageReduction += armV;
                                s.currentMonster.CleanseAllDebuffs();
                            }
                    }
                    break;

                case "barrier_sum_aoe_40":
                {
                    int bSum = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && s.currentMonster.data != null && s.currentMonster.data.is_barrier)
                                bSum += s.currentMonster.currentDef;
                    int pctB = op.pct > 0 ? op.pct : 40;
                    int capB = op.cap > 0 ? op.cap : 28;
                    int aoeD = bSum > 0
                        ? Mathf.Min(capB, Mathf.Max(1, Mathf.RoundToInt(bSum * pctB / 100f)))
                        : Mathf.Max(1, op.v1 > 0 ? op.v1 : 6);
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, aoeD, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    break;
                }

                case "all_allies_half_dmg_1r":
                    if (caster.slots != null)
                    {
                        int durH = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.halfDmgTurns = Mathf.Max(s.currentMonster.halfDmgTurns, durH);
                    }
                    break;

                case "double_ally_def_taunt":
                {
                    int capDd = op.cap > 0 ? op.cap : 35;
                    foreach (var ddSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        int addD = Mathf.Min(capDd, Mathf.Max(0, ddSl.currentMonster.currentDef));
                        if (addD > 0) ddSl.currentMonster.ApplyPermBuff(0, addD);
                        if (!ddSl.currentMonster.IsStealthed) ddSl.currentMonster.tauntGranted = !IsSelfTauntStealthBanned(caster);
                    }
                    break;
                }

                case "summon_two_real_barriers_t3":
                    if (GameManager.Instance != null && GameManager.Instance.allMonsters != null)
                    {
                        int bTier = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                        int cntB = Mathf.Max(1, op.cnt > 0 ? op.cnt : 2);
                        var bPool = new List<MonsterData>();
                        foreach (var md in GameManager.Instance.allMonsters)
                            if (md != null && md.is_barrier && md.cost == bTier) bPool.Add(md);
                        if (bPool.Count > 0)
                        {
                            for (int bi = 0; bi < cntB; bi++)
                            {
                                if (FindEmptySlotRespectingCap(caster) == null) break;
                                var pickB = bPool[UnityEngine.Random.Range(0, bPool.Count)];
                                var spB = SpawnRealCatalogMonster(caster, target, pickB.id, haste: false,
                                    fallbackAtk: pickB.atk, fallbackDef: pickB.def, fallbackName: pickB.name, fallbackTribe: pickB.tribe ?? "Golems", overrideStats: false);
                                if (spB != null) spB.isSummonedSpawn = true;
                            }
                        }
                    }
                    break;

                case "siphon_enemy_atk_to_ally_def":
                {
                    int pctS = op.pct > 0 ? op.pct : 50;
                    int capS = op.cap > 0 ? op.cap : 45;
                    int drained = 0;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int curA = Mathf.Max(0, es.currentMonster.baseAtk + es.currentMonster.bonusAtk);
                                if (curA > 0)
                                {
                                    int cut = Mathf.Min(curA, Mathf.Max(1, Mathf.RoundToInt(curA * pctS / 100f)));
                                    es.currentMonster.baseAtk = Mathf.Max(0, curA - cut);
                                    es.currentMonster.bonusAtk = 0;
                                    drained += cut;
                                }
                            }
                    if (drained > 0 && caster.slots != null)
                    {
                        MonsterInstance topA = null;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                if (topA == null || s.currentMonster.currentDef > topA.currentDef)
                                    topA = s.currentMonster;
                        if (topA != null) topA.ApplyPermBuff(0, Mathf.Min(capS, drained));
                    }
                    break;
                }

                case "total_board_def_aoe_face_50":
                {
                    int totD = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                totD += s.currentMonster.currentDef;
                    if (totD > 0)
                    {
                        int pctF = op.pct > 0 ? op.pct : 50;
                        int capF = op.cap > 0 ? op.cap : 50;
                        int aoeF = Mathf.Min(capF, Mathf.Max(1, Mathf.RoundToInt(totD * pctF / 100f)));
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, aoeF, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, aoeF);
                    }
                    break;
                }

                case "copy_enemy_deck_card":
                    if (target.deck != null && target.deck.Count > 0 && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        var cpCard = target.deck[UnityEngine.Random.Range(0, target.deck.Count)];
                        if (cpCard != null) caster.AddCardToHandWithBurnLimit(cpCard);
                    }
                    break;

                case "grant_stealth_1r":
                    foreach (var stSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        stSl.currentMonster.stealthGranted = !IsSelfTauntStealthBanned(caster);
                        stSl.currentMonster.stealthTurns = Mathf.Max(stSl.currentMonster.stealthTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    }
                    break;

                case "grant_evasion_1r":
                    foreach (var evSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        evSl.currentMonster.evasionTurns = Mathf.Max(evSl.currentMonster.evasionTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 1));
                    break;

                case "steal_atk_3_to_weakest_ally":
                {
                    var saEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (saEs != null && saEs.IsOccupied && saEs.currentMonster != null && saEs.currentMonster.IsAlive)
                    {
                        int curSaA = Mathf.Max(0, saEs.currentMonster.baseAtk + saEs.currentMonster.bonusAtk);
                        int sv = Mathf.Min(curSaA, Mathf.Max(1, op.v1 > 0 ? op.v1 : 3));
                        if (sv > 0)
                        {
                            saEs.currentMonster.baseAtk = Mathf.Max(0, curSaA - sv);
                            saEs.currentMonster.bonusAtk = 0;
                            MonsterInstance wkA = null;
                            if (caster.slots != null)
                                foreach (var s in caster.slots)
                                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                                        if (wkA == null || (s.currentMonster.baseAtk + s.currentMonster.bonusAtk) < (wkA.baseAtk + wkA.bonusAtk))
                                            wkA = s.currentMonster;
                            if (wkA != null) wkA.ApplyPermBuff(sv, 0);
                        }
                    }
                    break;
                }

                case "mirage_lane_swap_enemy":
                {
                    var msEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (msEs != null && msEs.IsOccupied && msEs.currentMonster != null && msEs.currentMonster.IsAlive && caster.slots != null && target.slots != null)
                    {
                        BoardSlot bestAllySlot = null;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                if (bestAllySlot == null || (s.currentMonster.baseAtk + s.currentMonster.bonusAtk) > (bestAllySlot.currentMonster.baseAtk + bestAllySlot.currentMonster.bonusAtk) ||
                                    ((s.currentMonster.baseAtk + s.currentMonster.bonusAtk) == (bestAllySlot.currentMonster.baseAtk + bestAllySlot.currentMonster.bonusAtk) && s.currentMonster.currentDef > bestAllySlot.currentMonster.currentDef))
                                    bestAllySlot = s;
                        if (bestAllySlot != null)
                        {
                            int dstIdx = bestAllySlot.slotIndex;
                            int srcIdx = msEs.slotIndex;
                            if (dstIdx >= 0 && dstIdx < target.slots.Length && srcIdx >= 0 && srcIdx < target.slots.Length && dstIdx != srcIdx)
                            {
                                var m1 = msEs.currentMonster;
                                var m2 = target.slots[dstIdx].currentMonster;
                                msEs.ClearSlot();
                                target.slots[dstIdx].ClearSlot();
                                target.slots[dstIdx].PlaceMonster(m1);
                                if (m2 != null) msEs.PlaceMonster(m2);
                            }
                        }
                    }
                    break;
                }

                case "thief_recall_ally_disc1":
                {
                    var trAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (trAs != null && trAs.IsOccupied && trAs.currentMonster != null && !trAs.currentMonster.IsLocked &&
                        trAs.currentMonster.data != null && trAs.currentMonster.data.id > 0 && !trAs.currentMonster.isSummonedSpawn &&
                        caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        var cd = trAs.currentMonster.data;
                        trAs.ClearSlot();
                        caster.AddCardToHandWithBurnLimit(cd);
                        if (!caster.recalledDiscountedIds.Contains(cd.id) && cd.cost > 1)
                        {
                            caster.recalledDiscountedIds.Add(cd.id);
                            caster.discountedCardIds[cd.id] = 1;
                        }
                    }
                    break;
                }

                case "copy_last_enemy_spell":
                    if (caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        CardData spCopy = null;
                        var allSpList = SpellDatabase.GetAllSpells();
                        if (target.lastSpellPlayedId > 0 && allSpList != null)
                        {
                            foreach (var sd in allSpList)
                                if (sd != null && sd.id == target.lastSpellPlayedId) { spCopy = sd; break; }
                        }
                        if (spCopy == null && target.deck != null && target.deck.Count > 0)
                        {
                            var spPool = new List<CardData>();
                            foreach (var dc in target.deck)
                                if (dc != null && dc.cardType == CardType.Spell) spPool.Add(dc);
                            if (spPool.Count > 0) spCopy = spPool[UnityEngine.Random.Range(0, spPool.Count)];
                        }
                        if (spCopy != null) caster.AddCardToHandWithBurnLimit(spCopy);
                    }
                    break;

                case "phantom_copy_ally_50":
                {
                    int capT = op.cap > 0 ? op.cap : 3;
                    int pctC = op.pct > 0 ? op.pct : 50;
                    var pcAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (pcAs != null && pcAs.IsOccupied && pcAs.currentMonster != null && pcAs.currentMonster.data != null &&
                        pcAs.currentMonster.data.cost <= capT && FindEmptySlotRespectingCap(caster) != null)
                    {
                        var srcM = pcAs.currentMonster;
                        int pa = srcM.IsBarrier ? 0 : Mathf.Max(1, Mathf.RoundToInt(Mathf.Max(0, srcM.baseAtk + srcM.bonusAtk) * pctC / 100f));
                        int pd = Mathf.Max(1, Mathf.RoundToInt(srcM.currentDef * pctC / 100f));
                        var spPh = SpawnRealCatalogMonster(caster, target, 0, haste: false,
                            fallbackAtk: pa, fallbackDef: pd, fallbackName: "Phantom " + srcM.data.name, fallbackTribe: srcM.data.tribe ?? "Spirits", overrideStats: true);
                        if (spPh != null) spPh.isSummonedSpawn = true;
                    }
                    break;
                }

                case "buff_heist_50":
                {
                    var bhEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (bhEs != null && bhEs.IsOccupied && bhEs.currentMonster != null && bhEs.currentMonster.IsAlive && bhEs.currentMonster.data != null)
                    {
                        var em = bhEs.currentMonster;
                        int baseA = em.data.atk;
                        int baseD = em.data.def;
                        int curEmA = Mathf.Max(0, em.baseAtk + em.bonusAtk);
                        int addA = Mathf.Max(0, curEmA - baseA);
                        int addD = Mathf.Max(0, em.currentDef - baseD);
                        if (addA > 0) { em.baseAtk = baseA; em.bonusAtk = 0; }
                        if (addD > 0) { em.currentDef = baseD; em.baseDef = Mathf.Min(em.baseDef, baseD); }
                        if (addA > 0 || addD > 0)
                        {
                            int capBh = op.cap > 0 ? op.cap : 8;
                            int ga = addA > 0 ? Mathf.Min(capBh, Mathf.RoundToInt(addA * 0.5f)) : 0;
                            int gd = addD > 0 ? Mathf.Min(capBh, Mathf.RoundToInt(addD * 0.5f)) : 0;
                            MonsterInstance bestA = null;
                            if (caster.slots != null)
                                foreach (var s in caster.slots)
                                    if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                        if (bestA == null || (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) > (bestA.baseAtk + bestA.bonusAtk + bestA.currentDef))
                                            bestA = s.currentMonster;
                            if (bestA != null && (ga > 0 || gd > 0))
                                bestA.ApplyPermBuff(bestA.IsBarrier ? 0 : ga, gd);
                        }
                    }
                    break;
                }

                case "plant_spy_mana_siphon":
                    if (FindEmptySlotRespectingCap(target) != null)
                    {
                        int spyDef = Mathf.Max(1, op.deff > 0 ? op.deff : 4);
                        var spyM = SpawnRealCatalogMonster(target, caster, 0, haste: false,
                            fallbackAtk: 0, fallbackDef: spyDef, fallbackName: "Mirage Spy", fallbackTribe: "Spirits", overrideStats: true);
                        if (spyM != null)
                        {
                            spyM.isSummonedSpawn = true;
                            spyM.manaSiphonSpy = true;
                        }
                    }
                    break;

                case "flip_enemy_atk_def":
                {
                    var feEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (feEs != null && feEs.IsOccupied && feEs.currentMonster != null && feEs.currentMonster.IsAlive && !feEs.currentMonster.IsBarrier)
                    {
                        var em = feEs.currentMonster;
                        int oldA = Mathf.Max(0, em.baseAtk + em.bonusAtk);
                        int oldD = em.currentDef;
                        em.baseAtk = Mathf.Max(0, oldD);
                        em.bonusAtk = 0;
                        em.currentDef = Mathf.Max(1, oldA);
                        em.baseDef = Mathf.Max(em.baseDef, em.currentDef);
                    }
                    break;
                }

                case "copy_strongest_enemy_grave":
                    if (caster.hand != null && caster.hand.Count < caster.maxHandSize && target.graveyard != null && target.graveyard.Count > 0)
                    {
                        MonsterData bestG = null;
                        foreach (var gc in target.graveyard)
                        {
                            if (gc is MonsterData md)
                                if (bestG == null || md.cost > bestG.cost || (md.cost == bestG.cost && (md.atk + md.def) > (bestG.atk + bestG.def)))
                                    bestG = md;
                        }
                        if (bestG != null) caster.AddCardToHandWithBurnLimit(bestG);
                    }
                    break;

                case "power_mirror_enemy_max_atk":
                {
                    int maxEa = 0;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive)
                                maxEa = Mathf.Max(maxEa, Mathf.Max(0, es.currentMonster.baseAtk + es.currentMonster.bonusAtk));
                    int capPm = op.cap > 0 ? op.cap : 10;
                    foreach (var pmSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        int curPmA = Mathf.Max(0, pmSl.currentMonster.baseAtk + pmSl.currentMonster.bonusAtk);
                        if (!pmSl.currentMonster.IsBarrier && maxEa > curPmA)
                        {
                            int gain = Mathf.Min(capPm, maxEa - curPmA);
                            if (gain > 0) pmSl.currentMonster.ApplyPermBuff(gain, 0);
                        }
                    }
                    break;
                }

                case "doppelganger_enemy_t3":
                {
                    int capDg = op.cap > 0 ? op.cap : 3;
                    var dgEs = PickBestEnemySlotByCost(target, capDg, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (dgEs != null && dgEs.IsOccupied && dgEs.currentMonster != null && dgEs.currentMonster.data != null &&
                        dgEs.currentMonster.data.cost <= capDg && FindEmptySlotRespectingCap(caster) != null)
                    {
                        var srcE = dgEs.currentMonster;
                        int da = srcE.IsBarrier ? 0 : srcE.data.atk;
                        int dd = Mathf.Max(1, srcE.data.def);
                        var spDg = SpawnRealCatalogMonster(caster, target, 0, haste: false,
                            fallbackAtk: da, fallbackDef: dd, fallbackName: "Doppel " + srcE.data.name, fallbackTribe: srcE.data.tribe ?? "Spirits", overrideStats: true);
                        if (spDg != null) spDg.isSummonedSpawn = true;
                    }
                    break;
                }

                case "brief_hijack_t2_1t":
                {
                    int capHj = op.cap > 0 ? op.cap : 2;
                    var hjEs = PickBestEnemySlotByCost(target, capHj, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    var emptyAlly = FindEmptySlotRespectingCap(caster);
                    if (hjEs != null && hjEs.IsOccupied && hjEs.currentMonster != null && hjEs.currentMonster.data != null &&
                        hjEs.currentMonster.data.cost <= capHj && emptyAlly != null)
                    {
                        var stolen = hjEs.currentMonster;
                        int origSlot = hjEs.slotIndex;
                        hjEs.ClearSlot();
                        emptyAlly.PlaceMonster(stolen);
                        stolen.canAttack = !stolen.IsBarrier;
                        stolen.tempMindControlReturnOwner = target;
                        stolen.tempMindControlReturnSlot = origSlot;
                    }
                    break;
                }

                case "steal_highest_tier_enemy_deck":
                    if (target.deck != null && target.deck.Count > 0 && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int bestIdx = 0;
                        for (int di = 1; di < target.deck.Count; di++)
                            if (target.deck[di] != null && (target.deck[bestIdx] == null || target.deck[di].cost > target.deck[bestIdx].cost))
                                bestIdx = di;
                        var stolenDeckCard = target.deck[bestIdx];
                        target.deck.RemoveAt(bestIdx);
                        if (stolenDeckCard != null) caster.AddCardToHandWithBurnLimit(stolenDeckCard);
                    }
                    break;

                case "swap_ally_atk_with_strongest_enemy":
                {
                    var saAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    MonsterInstance topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsBarrier && !es.currentMonster.spellImmuneGranted)
                                if (topE == null || (es.currentMonster.baseAtk + es.currentMonster.bonusAtk) > (topE.baseAtk + topE.bonusAtk))
                                    topE = es.currentMonster;
                    if (saAs != null && saAs.IsOccupied && saAs.currentMonster != null && !saAs.currentMonster.IsBarrier && topE != null)
                    {
                        int tmpA = Mathf.Max(0, saAs.currentMonster.baseAtk + saAs.currentMonster.bonusAtk);
                        int topEA = Mathf.Max(0, topE.baseAtk + topE.bonusAtk);
                        saAs.currentMonster.baseAtk = topEA;
                        saAs.currentMonster.bonusAtk = 0;
                        topE.baseAtk = tmpA;
                        topE.bonusAtk = 0;
                    }
                    break;
                }

                case "twin_bounce_enemy_t4":
                {
                    int capTb = op.cap > 0 ? op.cap : 4;
                    int cntTb = op.cnt > 0 ? op.cnt : 2;
                    int handSpace = target.hand != null ? Mathf.Max(0, target.maxHandSize - target.hand.Count) : 0;
                    int toBounce = Mathf.Min(cntTb, handSpace);
                    if (toBounce > 0 && target.slots != null)
                    {
                        var cands = new List<BoardSlot>();
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.isSummonedSpawn &&
                                !es.currentMonster.IsLocked && !IsUnitBounceImmune(target, es.currentMonster) &&
                                es.currentMonster.data != null && es.currentMonster.data.id > 0 && es.currentMonster.data.cost <= capTb)
                                cands.Add(es);
                        cands.Sort((a, b) =>
                        {
                            int cCmp = b.currentMonster.data.cost.CompareTo(a.currentMonster.data.cost);
                            return cCmp != 0 ? cCmp : (b.currentMonster.baseAtk + b.currentMonster.bonusAtk).CompareTo(a.currentMonster.baseAtk + a.currentMonster.bonusAtk);
                        });
                        for (int bi = 0; bi < Mathf.Min(toBounce, cands.Count); bi++)
                        {
                            var bSl = cands[bi];
                            var bData = bSl.currentMonster.data;
                            bSl.ClearSlot();
                            target.AddCardToHandWithBurnLimit(bData);
                        }
                    }
                    break;
                }

                case "polymorph_enemy_t5":
                {
                    int capPm = op.cap > 0 ? op.cap : 5;
                    var pmEs = PickBestEnemySlotByCost(target, capPm, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (pmEs != null && pmEs.IsOccupied && pmEs.currentMonster != null && pmEs.currentMonster.data != null && pmEs.currentMonster.data.cost <= capPm)
                    {
                        pmEs.ClearSlot();
                        var sheepM = SpawnRealCatalogMonster(target, caster, 0, haste: false,
                            fallbackAtk: 1, fallbackDef: 1, fallbackName: "Sheep Token", fallbackTribe: "Beasts", overrideStats: true);
                        if (sheepM != null) sheepM.isSummonedSpawn = true;
                    }
                    break;
                }

                case "all_allies_stealth_evasion_1r":
                    if (caster.slots != null)
                    {
                        int durSe = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.stealthGranted = !IsSelfTauntStealthBanned(caster);
                                s.currentMonster.stealthTurns = Mathf.Max(s.currentMonster.stealthTurns, durSe);
                                s.currentMonster.evasionTurns = Mathf.Max(s.currentMonster.evasionTurns, durSe);
                            }
                    }
                    break;

                case "blood_mind_control_t3_perm":
                {
                    int capBm = op.cap > 0 ? op.cap : 3;
                    int hpC = Mathf.Max(1, op.hp_cost > 0 ? op.hp_cost : 30);
                    var bmEs = PickBestEnemySlotByCost(target, capBm, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    var emptyAlly = FindEmptySlotRespectingCap(caster);
                    if (caster.currentHp > hpC && bmEs != null && bmEs.IsOccupied && bmEs.currentMonster != null &&
                        bmEs.currentMonster.data != null && bmEs.currentMonster.data.cost <= capBm && emptyAlly != null)
                    {
                        caster.TakeLeaderDamage(hpC);
                        var stolen = bmEs.currentMonster;
                        bmEs.ClearSlot();
                        emptyAlly.PlaceMonster(stolen);
                        stolen.canAttack = false;
                        stolen.tempMindControlReturnOwner = null;
                        stolen.tempMindControlReturnSlot = -1;
                    }
                    break;
                }

                case "steal_enemy_aura_keywords":
                {
                    MonsterInstance topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                if (topE == null || (es.currentMonster.data != null ? es.currentMonster.data.cost : 0) > (topE.data != null ? topE.data.cost : 0))
                                    topE = es.currentMonster;
                    MonsterInstance topA = null;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                if (topA == null || (s.currentMonster.data != null ? s.currentMonster.data.cost : 0) > (topA.data != null ? topA.data.cost : 0))
                                    topA = s.currentMonster;
                    if (topE != null && topA != null)
                    {
                        if (IsMonsterTaunt(topE) || topE.tauntGranted)
                        {
                            topE.tauntGranted = false;
                            topE.covTauntApplied = false;
                            if (!topA.IsStealthed) topA.tauntGranted = !IsSelfTauntStealthBanned(caster);
                        }
                        if (topE.bonusReflectPct > 0)
                        {
                            topE.bonusReflectPct = 0;
                            topA.bonusReflectPct = MonsterInstance.FixedReflectPct;
                        }
                        if (topE.bonusEvasionPct > 0 || topE.evasionTurns > 0)
                        {
                            int evS = Mathf.Max(topE.bonusEvasionPct, topE.evasionTurns > 0 ? 50 : 0);
                            topE.bonusEvasionPct = 0;
                            topE.evasionTurns = 0;
                            topA.bonusEvasionPct = Mathf.Max(topA.bonusEvasionPct, evS);
                        }
                    }
                    break;
                }

                case "mirage_army_two_phantoms_t4":
                {
                    int capMa = op.cap > 0 ? op.cap : 4;
                    int cntMa = op.cnt > 0 ? op.cnt : 2;
                    int pctMa = op.pct > 0 ? op.pct : 50;
                    var maAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (maAs != null && maAs.IsOccupied && maAs.currentMonster != null && maAs.currentMonster.data != null &&
                        maAs.currentMonster.data.cost <= capMa)
                    {
                        var srcM = maAs.currentMonster;
                        int pa = srcM.IsBarrier ? 0 : Mathf.Max(1, Mathf.RoundToInt(Mathf.Max(0, srcM.baseAtk + srcM.bonusAtk) * pctMa / 100f));
                        int pd = Mathf.Max(1, Mathf.RoundToInt(srcM.currentDef * pctMa / 100f));
                        for (int mi = 0; mi < cntMa; mi++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var spMa = SpawnRealCatalogMonster(caster, target, 0, haste: false,
                                fallbackAtk: pa, fallbackDef: pd, fallbackName: "Mirage " + srcM.data.name, fallbackTribe: srcM.data.tribe ?? "Spirits", overrideStats: true);
                            if (spMa != null) spMa.isSummonedSpawn = true;
                        }
                    }
                    break;
                }

                case "copy_two_enemy_hand_spells":
                    if (target.hand != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int cntCs = op.cnt > 0 ? op.cnt : 2;
                        var eSpells = new List<CardData>();
                        foreach (var hc in target.hand)
                            if (hc != null && hc.cardType == CardType.Spell) eSpells.Add(hc);
                        for (int ci = 0; ci < cntCs && eSpells.Count > 0 && caster.hand.Count < caster.maxHandSize; ci++)
                        {
                            int rIdx = UnityEngine.Random.Range(0, eSpells.Count);
                            caster.AddCardToHandWithBurnLimit(eSpells[rIdx]);
                            eSpells.RemoveAt(rIdx);
                        }
                    }
                    break;

                case "clone_ally_full_token":
                {
                    var cfAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (cfAs != null && cfAs.IsOccupied && cfAs.currentMonster != null && cfAs.currentMonster.data != null &&
                        cfAs.currentMonster.data.id > 0 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        var md = cfAs.currentMonster.data;
                        var spCf = SpawnRealCatalogMonster(caster, target, md.id, haste: false,
                            fallbackAtk: md.atk, fallbackDef: md.def, fallbackName: md.name, fallbackTribe: md.tribe ?? "Spirits", overrideStats: false);
                        if (spCf != null) { spCf.isSummonedSpawn = true; spCf.canAttack = false; }
                    }
                    break;
                }

                case "perm_mind_control_t5":
                {
                    int capMc = op.cap > 0 ? op.cap : 5;
                    var pmEs = PickBestEnemySlotByCost(target, capMc, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    var emptyAlly = FindEmptySlotRespectingCap(caster);
                    if (pmEs != null && pmEs.IsOccupied && pmEs.currentMonster != null && pmEs.currentMonster.data != null &&
                        pmEs.currentMonster.data.cost <= capMc && emptyAlly != null)
                    {
                        var stolen = pmEs.currentMonster;
                        pmEs.ClearSlot();
                        emptyAlly.PlaceMonster(stolen);
                        stolen.canAttack = false;
                        stolen.tempMindControlReturnOwner = null;
                        stolen.tempMindControlReturnSlot = -1;
                    }
                    break;
                }

                case "doppelganger_enemy_t5_haste":
                {
                    int capDg5 = op.cap > 0 ? op.cap : 5;
                    var dg5Es = PickBestEnemySlotByCost(target, capDg5, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (dg5Es != null && dg5Es.IsOccupied && dg5Es.currentMonster != null && dg5Es.currentMonster.data != null &&
                        dg5Es.currentMonster.data.id > 0 && dg5Es.currentMonster.data.cost <= capDg5 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        var md = dg5Es.currentMonster.data;
                        var spDg5 = SpawnRealCatalogMonster(caster, target, md.id, haste: !md.is_barrier,
                            fallbackAtk: md.atk, fallbackDef: md.def, fallbackName: md.name, fallbackTribe: md.tribe ?? "Spirits", overrideStats: false);
                        if (spDg5 != null) spDg5.isSummonedSpawn = true;
                    }
                    break;
                }

                case "perm_mind_control_any":
                {
                    var paEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    var emptyAlly = FindEmptySlotRespectingCap(caster);
                    if (paEs != null && paEs.IsOccupied && paEs.currentMonster != null && emptyAlly != null)
                    {
                        var stolen = paEs.currentMonster;
                        paEs.ClearSlot();
                        emptyAlly.PlaceMonster(stolen);
                        stolen.canAttack = false;
                        stolen.tempMindControlReturnOwner = null;
                        stolen.tempMindControlReturnSlot = -1;
                    }
                    break;
                }

                case "destiny_theft_two_haste_dbl":
                {
                    int cntDt = op.cnt > 0 ? op.cnt : 2;
                    if (target.slots != null)
                    {
                        var cands = new List<BoardSlot>();
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                cands.Add(es);
                        cands.Sort((a, b) =>
                        {
                            int ca = a.currentMonster.data != null ? a.currentMonster.data.cost : 0;
                            int cb = b.currentMonster.data != null ? b.currentMonster.data.cost : 0;
                            int cmp = cb.CompareTo(ca);
                            return cmp != 0 ? cmp : (b.currentMonster.baseAtk + b.currentMonster.bonusAtk).CompareTo(a.currentMonster.baseAtk + a.currentMonster.bonusAtk);
                        });
                        for (int di = 0; di < Mathf.Min(cntDt, cands.Count); di++)
                        {
                            var emptyAlly = FindEmptySlotRespectingCap(caster);
                            if (emptyAlly == null) break;
                            var stSl = cands[di];
                            var stolen = stSl.currentMonster;
                            int origSlot = stSl.slotIndex;
                            stSl.ClearSlot();
                            emptyAlly.PlaceMonster(stolen);
                            stolen.canAttack = !stolen.IsBarrier;
                            if (!stolen.IsBarrier && !stolen.doubleStrike)
                            {
                                stolen.doubleStrike = true;
                                stolen.tempMcDoubleStrike = true;
                            }
                            stolen.tempMindControlReturnOwner = target;
                            stolen.tempMindControlReturnSlot = origSlot;
                        }
                    }
                    break;
                }

                case "clone_ally_two_full_haste":
                {
                    int cntC2 = op.cnt > 0 ? op.cnt : 2;
                    var c2As = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (c2As != null && c2As.IsOccupied && c2As.currentMonster != null && c2As.currentMonster.data != null && c2As.currentMonster.data.id > 0)
                    {
                        var md = c2As.currentMonster.data;
                        for (int ci = 0; ci < cntC2; ci++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var spC2 = SpawnRealCatalogMonster(caster, target, md.id, haste: !md.is_barrier,
                                fallbackAtk: md.atk, fallbackDef: md.def, fallbackName: md.name, fallbackTribe: md.tribe ?? "Spirits", overrideStats: false);
                            if (spC2 != null) spC2.isSummonedSpawn = true;
                        }
                    }
                    break;
                }

                case "summon_deck_monster_t1":
                    if (caster.deck != null && caster.deck.Count > 0 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : 1;
                        var idxs = new List<int>();
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost == tReq)
                                idxs.Add(di);
                        if (idxs.Count > 0)
                        {
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI] as MonsterData;
                            caster.deck.RemoveAt(pickI);
                            if (pickMd != null)
                            {
                                var spDm = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                                if (spDm != null) spDm.canAttack = false;
                            }
                        }
                    }
                    break;

                case "pack_howl_all_atk_2":
                    if (caster.slots != null)
                    {
                        int atkP = Mathf.Max(1, op.atk > 0 ? op.atk : 2);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                                s.currentMonster.ApplyPermBuff(atkP, 0);
                    }
                    break;

                case "swift_deck_clone_t1_ephemeral":
                    if (caster.deck != null && caster.deck.Count > 0 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : 1;
                        var cands = new List<MonsterData>();
                        foreach (var dc in caster.deck)
                            if (dc is MonsterData md && !md.is_barrier && md.cost == tReq)
                                cands.Add(md);
                        if (cands.Count > 0)
                        {
                            var pickMd = cands[UnityEngine.Random.Range(0, cands.Count)];
                            var spEph = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: true,
                                fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                            if (spEph != null)
                            {
                                spEph.isSummonedSpawn = true;
                                spEph.ephemeralDieEot = true;
                            }
                        }
                    }
                    break;

                case "pack_solidarity_per_ally":
                {
                    int capPs = op.cap > 0 ? op.cap : 5;
                    int aliveCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) aliveCnt++;
                    int gain = Mathf.Min(capPs, Mathf.Max(0, aliveCnt - 1));
                    if (gain > 0)
                        foreach (var psSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                            psSl.currentMonster.ApplyPermBuff(psSl.currentMonster.IsBarrier ? 0 : gain, gain);
                    break;
                }

                case "swarm_spark_mana_2_if_3":
                {
                    int reqN = op.v2 > 0 ? op.v2 : 3;
                    int aliveCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) aliveCnt++;
                    if (aliveCnt >= reqN)
                        caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    break;
                }

                case "tutor_deck_monster_t1":
                    if (caster.deck != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : 1;
                        for (int di = 0; di < caster.deck.Count; di++)
                        {
                            if (caster.deck[di] is MonsterData md && md.cost == tReq)
                            {
                                caster.deck.RemoveAt(di);
                                caster.AddCardToHandWithBurnLimit(md);
                                break;
                            }
                        }
                    }
                    break;

                case "tactical_harvest_sac_draw_2":
                {
                    var thAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (thAs != null && thAs.IsOccupied && thAs.currentMonster != null)
                    {
                        thAs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, thAs);
                        int drawCnt = Mathf.Max(1, op.draw > 0 ? op.draw : 2);
                        for (int dr = 0; dr < drawCnt; dr++)
                            if (caster.hand != null && caster.hand.Count < caster.maxHandSize)
                                if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    }
                    break;
                }

                case "burst_spawn_clone_ally_t2":
                {
                    int capBs = op.cap > 0 ? op.cap : 2;
                    var bsAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (bsAs != null && bsAs.IsOccupied && bsAs.currentMonster != null && !bsAs.currentMonster.IsBarrier &&
                        bsAs.currentMonster.data != null && bsAs.currentMonster.data.id > 0 && bsAs.currentMonster.data.cost <= capBs &&
                        FindEmptySlotRespectingCap(caster) != null)
                    {
                        var md = bsAs.currentMonster.data;
                        var spBs = SpawnRealCatalogMonster(caster, target, md.id, haste: false,
                            fallbackAtk: md.atk, fallbackDef: md.def, fallbackName: md.name, fallbackTribe: md.tribe ?? "Insects", overrideStats: false);
                        if (spBs != null) { spBs.isSummonedSpawn = true; spBs.canAttack = false; }
                    }
                    break;
                }

                case "summon_deck_monster_t2":
                    if (caster.deck != null && caster.deck.Count > 0 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : 2;
                        var idxs = new List<int>();
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost == tReq)
                                idxs.Add(di);
                        if (idxs.Count > 0)
                        {
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI] as MonsterData;
                            caster.deck.RemoveAt(pickI);
                            if (pickMd != null)
                            {
                                var spDm = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                                if (spDm != null) spDm.canAttack = false;
                            }
                        }
                    }
                    break;

                case "stampede_all_haste_atk_1":
                    if (caster.slots != null)
                    {
                        int atkSt = Mathf.Max(1, op.atk > 0 ? op.atk : 1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                s.currentMonster.ApplyPermBuff(atkSt, 0);
                                s.currentMonster.canAttack = true;
                            }
                    }
                    break;

                case "tutor_two_deck_monsters_t12":
                    if (caster.deck != null && caster.hand != null)
                    {
                        int cntTu = op.cnt > 0 ? op.cnt : 2;
                        int capTu = op.cap > 0 ? op.cap : 2;
                        for (int ti = 0; ti < cntTu && caster.hand.Count < caster.maxHandSize; ti++)
                        {
                            var idxs = new List<int>();
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md && md.cost <= capTu) idxs.Add(di);
                            if (idxs.Count == 0) break;
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI];
                            caster.deck.RemoveAt(pickI);
                            caster.AddCardToHandWithBurnLimit(pickMd);
                        }
                    }
                    break;

                case "fission_sac_summon_two_t1_deck":
                {
                    int cntFs = op.cnt > 0 ? op.cnt : 2;
                    var fsAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (fsAs != null && fsAs.IsOccupied && fsAs.currentMonster != null && !fsAs.currentMonster.IsBarrier &&
                        fsAs.currentMonster.data != null && fsAs.currentMonster.data.cost >= 2)
                    {
                        fsAs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, fsAs);
                        for (int fi = 0; fi < cntFs && caster.deck != null && caster.deck.Count > 0; fi++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var idxs = new List<int>();
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost == 1) idxs.Add(di);
                            if (idxs.Count == 0) break;
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI] as MonsterData;
                            caster.deck.RemoveAt(pickI);
                            if (pickMd != null)
                            {
                                var spF = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                                if (spF != null) spF.canAttack = false;
                            }
                        }
                    }
                    break;
                }

                case "flank_ambush_atk4_cleave_1t":
                    if (caster.slots != null && caster.slots.Length >= 6)
                    {
                        int atkFl = Mathf.Max(1, op.atk > 0 ? op.atk : 4);
                        int[] flanks = { 0, caster.slots.Length - 1 };
                        foreach (int fIdx in flanks)
                        {
                            var flSl = caster.slots[fIdx];
                            if (flSl != null && flSl.IsOccupied && flSl.currentMonster != null && flSl.currentMonster.IsAlive && !flSl.currentMonster.IsBarrier)
                            {
                                flSl.currentMonster.ApplyPermBuff(atkFl, 0);
                                flSl.currentMonster.tempCleave1t = true;
                            }
                        }
                    }
                    break;

                case "swarm_slot_trap_10":
                    if (target.slots != null && target.slotTraps != null)
                    {
                        var empties = new List<int>();
                        for (int i = 0; i < target.slots.Length && i < target.slotTraps.Length; i++)
                            if (target.slots[i] != null && !target.slots[i].IsOccupied) empties.Add(i);
                        if (empties.Count > 0)
                        {
                            int trIdx = empties[UnityEngine.Random.Range(0, empties.Count)];
                            target.slotTraps[trIdx] = Mathf.Max(target.slotTraps[trIdx], Mathf.Max(1, op.v1 > 0 ? op.v1 : 10) + spBonus);
                        }
                    }
                    break;

                case "locust_overrun_4_per_ally":
                {
                    int allyCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) allyCnt++;
                    BoardSlot topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int ca = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                int cb = topE != null && topE.currentMonster.data != null ? topE.currentMonster.data.cost : -1;
                                if (topE == null || ca > cb || (ca == cb && (es.currentMonster.baseAtk + es.currentMonster.bonusAtk) > (topE.currentMonster.baseAtk + topE.currentMonster.bonusAtk)))
                                    topE = es;
                            }
                    if (allyCnt > 0 && topE != null)
                    {
                        int capLo = op.cap > 0 ? op.cap : 24;
                        int perA = op.v1 > 0 ? op.v1 : 4;
                        int dmgLo = Mathf.Min(capLo, allyCnt * perA) + spBonus;
                        ApplyTargetDamageWithReduction(target, topE.currentMonster, dmgLo);
                        if (!topE.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, topE);
                    }
                    break;
                }

                case "summon_two_deck_monsters_t1":
                case "summon_two_deck_monsters_t2":
                    if (caster.deck != null && caster.deck.Count > 0)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : (op.kind.EndsWith("t1") ? 1 : 2);
                        int cntSd = op.cnt > 0 ? op.cnt : 2;
                        for (int si = 0; si < cntSd; si++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var idxs = new List<int>();
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost == tReq) idxs.Add(di);
                            if (idxs.Count == 0) break;
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI] as MonsterData;
                            caster.deck.RemoveAt(pickI);
                            if (pickMd != null)
                            {
                                var spS = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                                if (spS != null) spS.canAttack = false;
                            }
                        }
                    }
                    break;

                case "pack_roar_all_3_3":
                    if (caster.slots != null)
                    {
                        int atkR = Mathf.Max(1, op.atk > 0 ? op.atk : 3);
                        int defR = Mathf.Max(1, op.deff > 0 ? op.deff : 3);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : atkR, defR);
                    }
                    break;

                case "swarm_refill_draw_per_empty":
                    if (caster.slots != null && caster.hand != null)
                    {
                        int emptyCnt = 0;
                        foreach (var s in caster.slots)
                            if (s != null && !s.IsOccupied) emptyCnt++;
                        int capSr = op.cap > 0 ? op.cap : 3;
                        int nDraw = Mathf.Min(capSr, emptyCnt);
                        for (int dr = 0; dr < nDraw && caster.hand.Count < caster.maxHandSize; dr++)
                            if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    }
                    break;

                case "feed_the_queen_sac_transfer":
                {
                    var fqAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    int aliveCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) aliveCnt++;
                    if (fqAs != null && fqAs.IsOccupied && fqAs.currentMonster != null && aliveCnt >= 2)
                    {
                        int capFq = op.cap > 0 ? op.cap : 12;
                        int ga = fqAs.currentMonster.data != null ? Mathf.Min(capFq, Mathf.Max(0, fqAs.currentMonster.data.atk)) : 0;
                        int gd = fqAs.currentMonster.data != null ? Mathf.Min(capFq, Mathf.Max(0, fqAs.currentMonster.data.def)) : 0;
                        fqAs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, fqAs);
                        MonsterInstance queen = null;
                        if (caster.slots != null)
                            foreach (var s in caster.slots)
                                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                {
                                    int ca = s.currentMonster.data != null ? s.currentMonster.data.cost : 0;
                                    int cb = queen != null && queen.data != null ? queen.data.cost : -1;
                                    if (queen == null || ca > cb || (ca == cb && (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) > (queen.baseAtk + queen.bonusAtk + queen.currentDef)))
                                        queen = s.currentMonster;
                                }
                        if (queen != null) queen.ApplyPermBuff(queen.IsBarrier ? 0 : ga, gd);
                    }
                    break;
                }

                case "hive_invasion_all_cleave_1t":
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                                s.currentMonster.tempCleave1t = true;
                    break;

                case "alpha_rampage_atk5_dbl_1t":
                {
                    int atkAr = Mathf.Max(1, op.atk > 0 ? op.atk : 5);
                    foreach (var arSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!arSl.currentMonster.IsBarrier)
                        {
                            arSl.currentMonster.ApplyPermBuff(atkAr, 0);
                            if (!arSl.currentMonster.doubleStrike)
                            {
                                arSl.currentMonster.doubleStrike = true;
                                arSl.currentMonster.tempMcDoubleStrike = true;
                            }
                        }
                    break;
                }

                case "swarm_detonation_aoe_face_4_per_ally":
                {
                    int allyCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) allyCnt++;
                    if (allyCnt > 0)
                    {
                        int capSd = op.cap > 0 ? op.cap : 24;
                        int perA = op.v1 > 0 ? op.v1 : 4;
                        int dmgSd = Mathf.Min(capSd, allyCnt * perA) + spBonus;
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, dmgSd, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, dmgSd);
                    }
                    break;
                }

                case "empire_swarm_all_plus_per_ally":
                    if (caster.slots != null)
                    {
                        int allyCnt = 0;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive) allyCnt++;
                        if (allyCnt > 0)
                            foreach (var s in caster.slots)
                                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                    s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : allyCnt, allyCnt);
                    }
                    break;

                case "summon_three_deck_monsters_t12":
                    if (caster.deck != null && caster.deck.Count > 0)
                    {
                        int cntS3 = op.cnt > 0 ? op.cnt : 3;
                        int capS3 = op.cap > 0 ? op.cap : 2;
                        for (int si = 0; si < cntS3; si++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var idxs = new List<int>();
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost <= capS3) idxs.Add(di);
                            if (idxs.Count == 0) break;
                            int pickI = idxs[UnityEngine.Random.Range(0, idxs.Count)];
                            var pickMd = caster.deck[pickI] as MonsterData;
                            caster.deck.RemoveAt(pickI);
                            if (pickMd != null)
                            {
                                var sp3 = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Insects", overrideStats: false);
                                if (sp3 != null) sp3.canAttack = false;
                            }
                        }
                    }
                    break;

                case "apex_stampede_all_5_3_haste":
                    if (caster.slots != null)
                    {
                        int atkAp = Mathf.Max(1, op.atk > 0 ? op.atk : 5);
                        int defAp = Mathf.Max(1, op.deff > 0 ? op.deff : 3);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                s.currentMonster.ApplyPermBuff(atkAp, defAp);
                                s.currentMonster.canAttack = true;
                            }
                    }
                    break;

                case "hive_evolution_sac_weakest_summon_top_deck":
                    if (caster.slots != null && caster.deck != null && caster.deck.Count > 0)
                    {
                        int capHe = op.cap > 0 ? op.cap : 6;
                        int bestDeckIdx = -1;
                        MonsterData bestMd = null;
                        for (int di = 0; di < caster.deck.Count; di++)
                        {
                            if (caster.deck[di] is MonsterData md && !md.is_barrier && md.cost <= capHe)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                {
                                    bestMd = md;
                                    bestDeckIdx = di;
                                }
                        }
                        BoardSlot wkSlot = null;
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int ca = s.currentMonster.data != null ? s.currentMonster.data.cost : 0;
                                int cb = wkSlot != null && wkSlot.currentMonster.data != null ? wkSlot.currentMonster.data.cost : 99;
                                if (wkSlot == null || ca < cb || (ca == cb && (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) < (wkSlot.currentMonster.baseAtk + wkSlot.currentMonster.bonusAtk + wkSlot.currentMonster.currentDef)))
                                    wkSlot = s;
                            }
                        if (wkSlot != null && bestDeckIdx >= 0 && bestMd != null)
                        {
                            wkSlot.currentMonster.currentDef = 0;
                            HandleSpellMonsterDeath(caster, caster, wkSlot);
                            caster.deck.RemoveAt(bestDeckIdx);
                            SpawnRealCatalogMonster(caster, target, bestMd.id, haste: true,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Insects", overrideStats: false);
                        }
                    }
                    break;

                case "omni_swarm_tutor_3_disc1":
                    if (caster.deck != null && caster.hand != null)
                    {
                        int cntOs = op.cnt > 0 ? op.cnt : 3;
                        int drawnOs = 0;
                        for (int di = 0; di < caster.deck.Count && drawnOs < cntOs && caster.hand.Count < caster.maxHandSize; )
                        {
                            if (caster.deck[di] is MonsterData md)
                            {
                                caster.deck.RemoveAt(di);
                                caster.AddCardToHandWithBurnLimit(md);
                                if (!caster.recalledDiscountedIds.Contains(md.id) && md.cost > 1)
                                {
                                    caster.recalledDiscountedIds.Add(md.id);
                                    caster.discountedCardIds[md.id] = 1;
                                }
                                drawnOs++;
                            }
                            else di++;
                        }
                    }
                    break;

                case "overwhelming_numbers_all_atk3_dbl":
                    if (caster.slots != null)
                    {
                        int atkOn = Mathf.Max(1, op.atk > 0 ? op.atk : 3);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                s.currentMonster.ApplyPermBuff(atkOn, 0);
                                if (!s.currentMonster.doubleStrike)
                                {
                                    s.currentMonster.doubleStrike = true;
                                    s.currentMonster.tempMcDoubleStrike = true;
                                }
                            }
                    }
                    break;

                case "final_stampede_board_atk_face":
                {
                    int totAtk = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                                totAtk += Mathf.Max(0, s.currentMonster.GetEffectiveAtk(null, caster));
                    if (totAtk > 0)
                    {
                        int capFs = op.cap > 0 ? op.cap : 55;
                        int dmgFs = Mathf.Min(capFs, totAtk) + spBonus;
                        ApplySpellLeaderDamage(caster, target, dmgFs);
                    }
                    break;
                }

                case "arcane_salvage_last_spell":
                    if (caster.graveyard != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        for (int gi = caster.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var gc = caster.graveyard[gi];
                            if (gc != null && gc.cardType == CardType.Spell && gc.id != 381)
                            {
                                caster.graveyard.RemoveAt(gi);
                                caster.AddCardToHandWithBurnLimit(gc);
                                break;
                            }
                        }
                    }
                    break;

                case "monster_extraction_grave_t3":
                    if (caster.graveyard != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int capMe = op.cap > 0 ? op.cap : 3;
                        for (int gi = caster.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            if (caster.graveyard[gi] is MonsterData md && md.cost <= capMe)
                            {
                                caster.graveyard.RemoveAt(gi);
                                caster.AddCardToHandWithBurnLimit(md);
                                break;
                            }
                        }
                    }
                    break;

                case "revive_grave_monster_t1":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int tReq = op.v1 > 0 ? op.v1 : 1;
                        for (int gi = 0; gi < caster.graveyard.Count; gi++)
                        {
                            if (caster.graveyard[gi] is MonsterData md && md.cost == tReq)
                            {
                                caster.graveyard.RemoveAt(gi);
                                var rv = SpawnRealCatalogMonster(caster, target, md.id, haste: false,
                                    fallbackAtk: md.atk, fallbackDef: md.def, fallbackName: md.name, fallbackTribe: md.tribe ?? "Undead", overrideStats: false);
                                if (rv != null) rv.canAttack = false;
                                break;
                            }
                        }
                    }
                    break;

                case "soul_bargain_sac_mana_2":
                {
                    var sbAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (sbAs != null && sbAs.IsOccupied && sbAs.currentMonster != null)
                    {
                        sbAs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, sbAs);
                        caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    }
                    break;
                }

                case "entomb_top_deck_monster":
                    if (caster.deck != null && caster.deck.Count > 0)
                    {
                        int bestIdx = -1;
                        MonsterData bestMd = null;
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] is MonsterData md)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                {
                                    bestMd = md;
                                    bestIdx = di;
                                }
                        if (bestIdx >= 0 && bestMd != null)
                        {
                            caster.deck.RemoveAt(bestIdx);
                            caster.graveyard.Add(bestMd);
                        }
                    }
                    break;

                case "grave_whisper_legacy_3_3":
                {
                    int dlV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                    foreach (var gwSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        gwSl.currentMonster.deathLegacyBuff += dlV;
                    break;
                }

                case "vengeful_curse_10_on_kill":
                {
                    int vcV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 10);
                    foreach (var vcSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        vcSl.currentMonster.vengefulCurseDmg += vcV;
                    break;
                }

                case "death_mana_aura_1t_cap3":
                    if (caster.graveyard != null)
                    {
                        bool hasMon = false;
                        foreach (var gc in caster.graveyard)
                            if (gc is MonsterData) { hasMon = true; break; }
                        if (hasMon) caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    }
                    break;

                case "revive_grave_best_t2":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int capRv = op.cap > 0 ? op.cap : 2;
                        int bestGi = -1;
                        MonsterData bestMd = null;
                        for (int gi = 0; gi < caster.graveyard.Count; gi++)
                            if (caster.graveyard[gi] is MonsterData md && md.cost <= capRv)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                {
                                    bestMd = md;
                                    bestGi = gi;
                                }
                        if (bestGi >= 0 && bestMd != null)
                        {
                            caster.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) rv.canAttack = false;
                        }
                    }
                    break;

                case "bloodrush_pact_hp15_atk5_haste":
                {
                    int hpC = Mathf.Max(1, op.hp_cost > 0 ? op.hp_cost : 15);
                    int atkBp = Mathf.Max(1, op.atk > 0 ? op.atk : 5);
                    var bpAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (caster.currentHp > hpC && bpAs != null && bpAs.IsOccupied && bpAs.currentMonster != null && !bpAs.currentMonster.IsBarrier)
                    {
                        caster.TakeLeaderDamage(hpC);
                        bpAs.currentMonster.ApplyPermBuff(atkBp, 0);
                        bpAs.currentMonster.canAttack = true;
                    }
                    break;
                }

                case "necro_siphon_dmg9_kill_heal15":
                {
                    var nsEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (nsEs != null && nsEs.IsOccupied && nsEs.currentMonster != null && nsEs.currentMonster.IsAlive)
                    {
                        int dmgNs = Mathf.Max(1, op.v1 > 0 ? op.v1 : 9) + spBonus;
                        ApplyTargetDamageWithReduction(target, nsEs.currentMonster, dmgNs);
                        if (!nsEs.currentMonster.IsAlive)
                        {
                            HandleSpellMonsterDeath(target, caster, nsEs);
                            caster.HealLeader(Mathf.Max(1, op.hp > 0 ? op.hp : 15), target);
                        }
                    }
                    break;
                }

                case "tomb_curse_sac_weakest_exec_t3":
                {
                    int capTc = op.cap > 0 ? op.cap : 3;
                    BoardSlot wkSlot = null;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int ca = s.currentMonster.data != null ? s.currentMonster.data.cost : 0;
                                int cb = wkSlot != null && wkSlot.currentMonster.data != null ? wkSlot.currentMonster.data.cost : 99;
                                if (wkSlot == null || ca < cb || (ca == cb && (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) < (wkSlot.currentMonster.baseAtk + wkSlot.currentMonster.bonusAtk + wkSlot.currentMonster.currentDef)))
                                    wkSlot = s;
                            }
                    var tcEs = PickBestEnemySlotByCost(target, capTc, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (wkSlot != null && tcEs != null && tcEs.IsOccupied && tcEs.currentMonster != null && tcEs.currentMonster.data != null && tcEs.currentMonster.data.cost <= capTc)
                    {
                        wkSlot.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, wkSlot);
                        tcEs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(target, caster, tcEs);
                    }
                    break;
                }

                case "wraith_surge_temp_grave_t3":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int capWs = op.cap > 0 ? op.cap : 3;
                        for (int gi = caster.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            if (caster.graveyard[gi] is MonsterData md && md.cost <= capWs)
                            {
                                var spWs = SpawnRealCatalogMonster(caster, target, 0, haste: !md.is_barrier,
                                    fallbackAtk: md.is_barrier ? 0 : md.atk, fallbackDef: Mathf.Max(1, md.def), fallbackName: "Wraith " + md.name, fallbackTribe: md.tribe ?? "Undead", overrideStats: true);
                                if (spWs != null) { spWs.isSummonedSpawn = true; spWs.ephemeralDieEot = true; }
                                break;
                            }
                        }
                    }
                    break;

                case "call_fallen_top_grave_to_hand":
                    if (caster.graveyard != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int bestGi = -1;
                        MonsterData bestMd = null;
                        for (int gi = 0; gi < caster.graveyard.Count; gi++)
                            if (caster.graveyard[gi] is MonsterData md)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                {
                                    bestMd = md;
                                    bestGi = gi;
                                }
                        if (bestGi >= 0 && bestMd != null)
                        {
                            caster.graveyard.RemoveAt(bestGi);
                            caster.AddCardToHandWithBurnLimit(bestMd);
                        }
                    }
                    break;

                case "death_prophecy_t4_2r":
                {
                    int capDp = op.cap > 0 ? op.cap : 4;
                    var dpEs = PickBestEnemySlotByCost(target, capDp, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (dpEs != null && dpEs.IsOccupied && dpEs.currentMonster != null && dpEs.currentMonster.data != null && dpEs.currentMonster.data.cost <= capDp)
                        dpEs.currentMonster.deathProphecyTurns = Mathf.Max(dpEs.currentMonster.deathProphecyTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 2));
                    break;
                }

                case "revive_grave_best_t3_buff2":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int capRv = op.cap > 0 ? op.cap : 3;
                        int bV = Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                        int bestGi = -1;
                        MonsterData bestMd = null;
                        for (int gi = 0; gi < caster.graveyard.Count; gi++)
                            if (caster.graveyard[gi] is MonsterData md && md.cost <= capRv)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                {
                                    bestMd = md;
                                    bestGi = gi;
                                }
                        if (bestGi >= 0 && bestMd != null)
                        {
                            caster.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) { rv.ApplyPermBuff(rv.IsBarrier ? 0 : bV, bV); rv.canAttack = false; }
                        }
                    }
                    break;

                case "grave_hoard_two_monsters_t4":
                    if (caster.graveyard != null && caster.hand != null)
                    {
                        int cntGh = op.cnt > 0 ? op.cnt : 2;
                        int capGh = op.cap > 0 ? op.cap : 4;
                        for (int ci = 0; ci < cntGh && caster.hand.Count < caster.maxHandSize; ci++)
                        {
                            var gIdxs = new List<int>();
                            for (int gi = 0; gi < caster.graveyard.Count; gi++)
                                if (caster.graveyard[gi] is MonsterData md && md.cost <= capGh) gIdxs.Add(gi);
                            if (gIdxs.Count == 0) break;
                            int pickGi = gIdxs[UnityEngine.Random.Range(0, gIdxs.Count)];
                            var pickMd = caster.graveyard[pickGi];
                            caster.graveyard.RemoveAt(pickGi);
                            caster.AddCardToHandWithBurnLimit(pickMd);
                        }
                    }
                    break;

                case "execute_damaged_enemy_t4":
                {
                    int capEx = op.cap > 0 ? op.cap : 4;
                    var exEs = PickBestEnemySlotByCost(target, capEx, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (exEs != null && exEs.IsOccupied && exEs.currentMonster != null && exEs.currentMonster.data != null &&
                        exEs.currentMonster.data.cost <= capEx && exEs.currentMonster.currentDef < exEs.currentMonster.baseDef)
                    {
                        exEs.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(target, caster, exEs);
                    }
                    break;
                }

                case "fate_link_ally_opposing":
                {
                    var flAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (flAs != null && flAs.IsOccupied && flAs.currentMonster != null && target.slots != null)
                    {
                        BoardSlot oppSl = (flAs.slotIndex >= 0 && flAs.slotIndex < target.slots.Length &&
                            target.slots[flAs.slotIndex] != null && target.slots[flAs.slotIndex].IsOccupied &&
                            target.slots[flAs.slotIndex].currentMonster != null && target.slots[flAs.slotIndex].currentMonster.IsAlive &&
                            !target.slots[flAs.slotIndex].currentMonster.spellImmuneGranted)
                            ? target.slots[flAs.slotIndex] : null;
                        if (oppSl == null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                    if (oppSl == null || (es.currentMonster.data != null ? es.currentMonster.data.cost : 0) > (oppSl.currentMonster.data != null ? oppSl.currentMonster.data.cost : -1))
                                        oppSl = es;
                        if (oppSl != null && oppSl.currentMonster != null)
                        {
                            flAs.currentMonster.fateLinkSlot = oppSl.slotIndex;
                            oppSl.currentMonster.fateLinkSlot = flAs.slotIndex;
                        }
                    }
                    break;
                }

                case "rebirth_scroll_self_revive_1x":
                    foreach (var rbSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!rbSl.currentMonster.isSummonedSpawn)
                            rbSl.currentMonster.fullRebirth1x = true;
                    break;

                case "altar_of_souls_sac_aoe_face_12":
                {
                    BoardSlot wkSlot = null;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int ca = s.currentMonster.data != null ? s.currentMonster.data.cost : 0;
                                int cb = wkSlot != null && wkSlot.currentMonster.data != null ? wkSlot.currentMonster.data.cost : 99;
                                if (wkSlot == null || ca < cb || (ca == cb && (s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef) < (wkSlot.currentMonster.baseAtk + wkSlot.currentMonster.bonusAtk + wkSlot.currentMonster.currentDef)))
                                    wkSlot = s;
                            }
                    if (wkSlot != null)
                    {
                        wkSlot.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, wkSlot);
                        int dmgAs = Mathf.Max(1, op.v1 > 0 ? op.v1 : 12) + spBonus;
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, dmgAs, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, dmgAs);
                    }
                    break;
                }

                case "revive_two_grave_monsters_t2":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null)
                    {
                        int cntR2 = op.cnt > 0 ? op.cnt : 2;
                        int capR2 = op.cap > 0 ? op.cap : 2;
                        for (int ri = 0; ri < cntR2; ri++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            var gIdxs = new List<int>();
                            for (int gi = 0; gi < caster.graveyard.Count; gi++)
                                if (caster.graveyard[gi] is MonsterData md && md.cost <= capR2) gIdxs.Add(gi);
                            if (gIdxs.Count == 0) break;
                            int pickGi = gIdxs[UnityEngine.Random.Range(0, gIdxs.Count)];
                            var pickMd = caster.graveyard[pickGi] as MonsterData;
                            caster.graveyard.RemoveAt(pickGi);
                            if (pickMd != null)
                            {
                                var rv = SpawnRealCatalogMonster(caster, target, pickMd.id, haste: false,
                                    fallbackAtk: pickMd.atk, fallbackDef: pickMd.def, fallbackName: pickMd.name, fallbackTribe: pickMd.tribe ?? "Undead", overrideStats: false);
                                if (rv != null) rv.canAttack = false;
                            }
                        }
                    }
                    break;

                case "corpse_theft_revive_enemy_t5":
                    if (IsSelfReviveBanned(caster)) break;
                    if (target.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int capCt = op.cap > 0 ? op.cap : 5;
                        int bestGi = -1;
                        MonsterData bestMd = null;
                        for (int gi = 0; gi < target.graveyard.Count; gi++)
                            if (target.graveyard[gi] is MonsterData md && md.cost <= capCt)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                { bestMd = md; bestGi = gi; }
                        if (bestGi >= 0 && bestMd != null)
                        {
                            target.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) rv.canAttack = false;
                        }
                    }
                    break;

                case "titan_reanimation_any_grave":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int bestGi = -1;
                        MonsterData bestMd = null;
                        for (int gi = 0; gi < caster.graveyard.Count; gi++)
                            if (caster.graveyard[gi] is MonsterData md)
                                if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                { bestMd = md; bestGi = gi; }
                        if (bestGi >= 0 && bestMd != null)
                        {
                            caster.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) rv.canAttack = false;
                        }
                    }
                    break;

                case "corpse_explosion_sac_strongest_def":
                {
                    BoardSlot topSlot = null;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                if (topSlot == null || s.currentMonster.baseDef > topSlot.currentMonster.baseDef)
                                    topSlot = s;
                    if (topSlot != null)
                    {
                        int capCe = op.cap > 0 ? op.cap : 32;
                        int dmgCe = Mathf.Min(capCe, Mathf.Max(1, topSlot.currentMonster.baseDef)) + spBonus;
                        topSlot.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, topSlot);
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, dmgCe, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, dmgCe);
                    }
                    break;
                }

                case "mass_unearth_two_best_t4":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.graveyard != null)
                    {
                        int cntMu = op.cnt > 0 ? op.cnt : 2;
                        int capMu = op.cap > 0 ? op.cap : 4;
                        for (int ri = 0; ri < cntMu; ri++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            int bestGi = -1;
                            MonsterData bestMd = null;
                            for (int gi = 0; gi < caster.graveyard.Count; gi++)
                                if (caster.graveyard[gi] is MonsterData md && md.cost <= capMu)
                                    if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                    { bestMd = md; bestGi = gi; }
                            if (bestGi < 0 || bestMd == null) break;
                            caster.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) rv.canAttack = false;
                        }
                    }
                    break;

                case "underworld_harvest_exec_strongest_heal":
                {
                    BoardSlot topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int ca = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                int cb = topE != null && topE.currentMonster.data != null ? topE.currentMonster.data.cost : -1;
                                if (topE == null || ca > cb || (ca == cb && (es.currentMonster.baseAtk + es.currentMonster.bonusAtk) > (topE.currentMonster.baseAtk + topE.currentMonster.bonusAtk)))
                                    topE = es;
                            }
                    if (topE != null)
                    {
                        int capUh = op.cap > 0 ? op.cap : 45;
                        int healV = Mathf.Min(capUh, Mathf.Max(1, topE.currentMonster.baseDef));
                        topE.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(target, caster, topE);
                        caster.HealLeader(healV, target);
                    }
                    break;
                }

                case "soul_cataclysm_wipe_revive_2":
                    if (IsSelfReviveBanned(caster)) break;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            { s.currentMonster.currentDef = 0; HandleSpellMonsterDeath(caster, caster, s); }
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            { es.currentMonster.currentDef = 0; HandleSpellMonsterDeath(target, caster, es); }
                    if (caster.graveyard != null)
                    {
                        int cntSc = op.cnt > 0 ? op.cnt : 2;
                        for (int ri = 0; ri < cntSc; ri++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            int bestGi = -1;
                            MonsterData bestMd = null;
                            for (int gi = 0; gi < caster.graveyard.Count; gi++)
                                if (caster.graveyard[gi] is MonsterData md)
                                    if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                    { bestMd = md; bestGi = gi; }
                            if (bestGi < 0 || bestMd == null) break;
                            caster.graveyard.RemoveAt(bestGi);
                            var rv = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Undead", overrideStats: false);
                            if (rv != null) rv.canAttack = false;
                        }
                    }
                    break;

                case "tactical_shift_open_lane":
                {
                    var tsAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (tsAs != null && tsAs.IsOccupied && tsAs.currentMonster != null && caster.slots != null && target.slots != null)
                    {
                        int bestDst = -1;
                        int bestDist = 99;
                        for (int sl = 0; sl < caster.slots.Length && sl < target.slots.Length; sl++)
                        {
                            if (sl != tsAs.slotIndex && (target.slots[sl] == null || !target.slots[sl].IsOccupied))
                            {
                                int dist = Mathf.Abs(sl - tsAs.slotIndex);
                                if (dist < bestDist) { bestDist = dist; bestDst = sl; }
                            }
                        }
                        if (bestDst >= 0)
                        {
                            var m1 = tsAs.currentMonster;
                            var m2 = caster.slots[bestDst].currentMonster;
                            tsAs.ClearSlot();
                            caster.slots[bestDst].ClearSlot();
                            caster.slots[bestDst].PlaceMonster(m1);
                            if (m2 != null) tsAs.PlaceMonster(m2);
                        }
                    }
                    break;
                }

                case "quick_charge_next_skill_disc2":
                    caster.nextSkillDisc1t = Mathf.Max(caster.nextSkillDisc1t, Mathf.Max(1, op.v1 > 0 ? op.v1 : 2));
                    break;

                case "clear_mind_unsilence_buff3":
                {
                    int bv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                    foreach (var cmSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = cmSl.currentMonster;
                        am.silencedTurns = 0;
                        am.skillLockedTurns = 0;
                        am.frozenTurns = 0;
                        var mops = GetMonsterOps(am);
                        if (mops != null && mops.actives != null && mops.actives.Count > 0)
                        {
                            if (am.IsBarrier) am.ApplyPermBuff(0, bv);
                            else am.ApplyPermBuff(bv, 0);
                        }
                    }
                    break;
                }

                case "tactical_edge_skill_ally_3_3":
                {
                    int bv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                    foreach (var teSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = teSl.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (mops != null && mops.actives != null && mops.actives.Count > 0)
                            am.ApplyPermBuff(am.IsBarrier ? 0 : bv, bv);
                    }
                    break;
                }

                case "pull_hook_center_vuln_1t":
                {
                    var phEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (phEs != null && phEs.IsOccupied && phEs.currentMonster != null && target.slots != null && target.slots.Length >= 4)
                    {
                        var em = phEs.currentMonster;
                        if (phEs.slotIndex != 2 && phEs.slotIndex != 3)
                        {
                            int dst = !target.slots[2].IsOccupied ? 2 : (!target.slots[3].IsOccupied ? 3 : (Mathf.Abs(phEs.slotIndex - 2) <= Mathf.Abs(phEs.slotIndex - 3) ? 2 : 3));
                            var m2 = target.slots[dst].currentMonster;
                            phEs.ClearSlot();
                            target.slots[dst].ClearSlot();
                            target.slots[dst].PlaceMonster(em);
                            if (m2 != null) phEs.PlaceMonster(m2);
                        }
                        em.vulnerableTurns = Mathf.Max(em.vulnerableTurns, 1);
                    }
                    break;
                }

                case "double_skill_burst_1_ally":
                    foreach (var dsSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = dsSl.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (!am.IsBarrier && mops != null && mops.actives != null && mops.actives.Count > 0)
                            am.doubleSkillOneTurn = true;
                    }
                    break;

                case "tutor_active_skill_monster":
                    if (caster.deck != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        for (int di = 0; di < caster.deck.Count; di++)
                        {
                            if (caster.deck[di] is MonsterData md)
                            {
                                var mops = GetMonsterOps(md);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                {
                                    caster.deck.RemoveAt(di);
                                    caster.AddCardToHandWithBurnLimit(md);
                                    break;
                                }
                            }
                        }
                    }
                    break;

                case "skill_spark_5_per_skill_ally":
                {
                    int skCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) skCnt++;
                            }
                    BoardSlot topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                int ca = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                int cb = topE != null && topE.currentMonster.data != null ? topE.currentMonster.data.cost : -1;
                                if (topE == null || ca > cb || (ca == cb && es.currentMonster.GetEffectiveAtk(null) > topE.currentMonster.GetEffectiveAtk(null)))
                                    topE = es;
                            }
                    if (skCnt > 0 && topE != null)
                    {
                        int capSs = op.cap > 0 ? op.cap : 25;
                        int dmgSs = Mathf.Min(capSs, skCnt * Mathf.Max(1, op.v1 > 0 ? op.v1 : 5)) + spBonus;
                        ApplyTargetDamageWithReduction(target, topE.currentMonster, dmgSs);
                        if (!topE.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, topE);
                    }
                    break;
                }

                case "tempest_strike_skill_ally_atk2_dbl":
                {
                    int atkTs = Mathf.Max(1, op.atk > 0 ? op.atk : 2);
                    foreach (var tsSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = tsSl.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (!am.IsBarrier && mops != null && mops.actives != null && mops.actives.Count > 0)
                        {
                            am.ApplyPermBuff(atkTs, 0);
                            if (!am.doubleStrike) { am.doubleStrike = true; am.tempMcDoubleStrike = true; }
                        }
                    }
                    break;
                }

                case "tutor_two_active_skill_monsters":
                    if (caster.deck != null && caster.hand != null)
                    {
                        int cntTs = op.cnt > 0 ? op.cnt : 2;
                        for (int ci = 0; ci < cntTs && caster.hand.Count < caster.maxHandSize; ci++)
                        {
                            int foundI = -1;
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md)
                                {
                                    var mops = GetMonsterOps(md);
                                    if (mops != null && mops.actives != null && mops.actives.Count > 0) { foundI = di; break; }
                                }
                            if (foundI < 0) break;
                            var pickMd = caster.deck[foundI];
                            caster.deck.RemoveAt(foundI);
                            caster.AddCardToHandWithBurnLimit(pickMd);
                        }
                    }
                    break;

                case "rank_synergy_if_skill_used_3_3":
                {
                    bool usedAny = false;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.skillsUsedThisTurn > 0) { usedAny = true; break; }
                    if (usedAny && caster.slots != null)
                    {
                        int bv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : bv, bv);
                    }
                    break;
                }

                case "skill_recharge_reset_and_cost1":
                    foreach (var srSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = srSl.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (!am.IsBarrier && mops != null && mops.actives != null && mops.actives.Count > 0)
                        {
                            am.ResetActiveSkillsUsage();
                            am.nextSkillCost1 = true;
                        }
                    }
                    break;

                case "field_conductor_two_double_skill":
                    if (caster.slots != null)
                    {
                        int cntFc = op.cnt > 0 ? op.cnt : 2;
                        var skList = new List<MonsterInstance>();
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) skList.Add(s.currentMonster);
                            }
                        skList.Sort((a, b) =>
                        {
                            int ca = a.data != null ? a.data.cost : 0;
                            int cb = b.data != null ? b.data.cost : 0;
                            int cmp = cb.CompareTo(ca);
                            return cmp != 0 ? cmp : (b.GetEffectiveAtk(null) + b.currentDef).CompareTo(a.GetEffectiveAtk(null) + a.currentDef);
                        });
                        for (int fi = 0; fi < Mathf.Min(cntFc, skList.Count); fi++)
                            skList[fi].doubleSkillOneTurn = true;
                    }
                    break;

                case "twin_formation_skill_allies_4_2":
                    if (caster.slots != null)
                    {
                        int atkTf = Mathf.Max(1, op.atk > 0 ? op.atk : 4);
                        int defTf = Mathf.Max(1, op.deff > 0 ? op.deff : 2);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                    s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : atkTf, s.currentMonster.IsBarrier ? atkTf : defTf);
                            }
                    }
                    break;

                case "formation_bypass_atk3_1t":
                {
                    int atkFb = Mathf.Max(1, op.atk > 0 ? op.atk : 3);
                    foreach (var fbSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        if (!fbSl.currentMonster.IsBarrier)
                        {
                            fbSl.currentMonster.ApplyPermBuff(atkFb, 0);
                            fbSl.currentMonster.bonusPiercePct = Mathf.Max(fbSl.currentMonster.bonusPiercePct, 100);
                        }
                    break;
                }

                case "flank_crush_dmg12_freeze_1r":
                    if (target.slots != null && target.slots.Length >= 6)
                    {
                        int dmgFc = Mathf.Max(1, op.v1 > 0 ? op.v1 : 12) + spBonus;
                        int durFc = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        int[] flanks = { 0, target.slots.Length - 1 };
                        foreach (int fIdx in flanks)
                        {
                            var es = target.slots[fIdx];
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgFc, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                else if (!es.currentMonster.statusImmune) es.currentMonster.frozenTurns = Mathf.Max(es.currentMonster.frozenTurns, durFc);
                            }
                        }
                    }
                    break;

                case "tactical_draft_all_skills_disc2_1t":
                    caster.turnSkillCostDiscount = Mathf.Max(caster.turnSkillCostDiscount, Mathf.Max(1, op.v1 > 0 ? op.v1 : 2));
                    break;

                case "masters_aegis_skill_allies_ward_def4":
                    if (caster.slots != null)
                    {
                        int defMa = Mathf.Max(1, op.deff > 0 ? op.deff : 4);
                        int durMa = Mathf.Max(1, op.dur > 0 ? op.dur : 1);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                {
                                    s.currentMonster.ApplyPermBuff(0, defMa);
                                    s.currentMonster.abilityImmuneTurns = Mathf.Max(s.currentMonster.abilityImmuneTurns, durMa);
                                    s.currentMonster.silencedTurns = 0;
                                    s.currentMonster.skillLockedTurns = 0;
                                }
                            }
                    }
                    break;

                case "twin_battle_tempo_dbl_strike_skill":
                    foreach (var tbSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                    {
                        var am = tbSl.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (!am.IsBarrier && mops != null && mops.actives != null && mops.actives.Count > 0)
                        {
                            am.doubleSkillOneTurn = true;
                            if (!am.doubleStrike) { am.doubleStrike = true; am.tempMcDoubleStrike = true; }
                        }
                    }
                    break;

                case "full_arsenal_free_skills_1t":
                    caster.freeSkillManaZero = true;
                    break;

                case "apex_maestro_summon_deck_skill_t3":
                    if (caster.deck != null && caster.deck.Count > 0 && FindEmptySlotRespectingCap(caster) != null)
                    {
                        int capAm = op.cap > 0 ? op.cap : 3;
                        int bestIdx = -1;
                        MonsterData bestMd = null;
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] is MonsterData md && md.cost <= capAm)
                            {
                                var mops = GetMonsterOps(md);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                    if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                    { bestMd = md; bestIdx = di; }
                            }
                        if (bestIdx >= 0 && bestMd != null)
                        {
                            caster.deck.RemoveAt(bestIdx);
                            var spAm = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Mages", overrideStats: false);
                            if (spAm != null) spAm.canAttack = false;
                        }
                    }
                    break;

                case "focus_maneuver_buff2_strike5":
                {
                    var fmAs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (fmAs != null && fmAs.IsOccupied && fmAs.currentMonster != null)
                    {
                        var am = fmAs.currentMonster;
                        var mops = GetMonsterOps(am);
                        if (mops != null && mops.actives != null && mops.actives.Count > 0)
                        {
                            if (!am.IsBarrier) am.ApplyPermBuff(Mathf.Max(1, op.atk > 0 ? op.atk : 2), 0);
                            int dmgFm = Mathf.Max(1, op.v1 > 0 ? op.v1 : 5) + spBonus;
                            if (target.slots != null && fmAs.slotIndex >= 0 && fmAs.slotIndex < target.slots.Length &&
                                target.slots[fmAs.slotIndex] != null && target.slots[fmAs.slotIndex].IsOccupied &&
                                target.slots[fmAs.slotIndex].currentMonster != null && target.slots[fmAs.slotIndex].currentMonster.IsAlive &&
                                !target.slots[fmAs.slotIndex].currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, target.slots[fmAs.slotIndex].currentMonster, dmgFm);
                                if (!target.slots[fmAs.slotIndex].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, target.slots[fmAs.slotIndex]);
                            }
                            else ApplySpellLeaderDamage(caster, target, dmgFm);
                        }
                    }
                    break;
                }

                case "tactical_battery_instant_mana_per_skill_ally":
                {
                    int skCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) skCnt++;
                            }
                    if (skCnt > 0) caster.currentMana += Mathf.Min(op.cap > 0 ? op.cap : 4, skCnt);
                    break;
                }

                case "grand_skill_surge_buff3_aoe8":
                {
                    int atkGs = Mathf.Max(1, op.atk > 0 ? op.atk : 3);
                    int dmgGs = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8) + spBonus;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) s.currentMonster.ApplyPermBuff(atkGs, 0);
                            }
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgGs, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    break;
                }

                case "arena_symphony_reset_all_mana2":
                {
                    bool anySk = false;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                { s.currentMonster.ResetActiveSkillsUsage(); anySk = true; }
                            }
                    if (anySk) caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    break;
                }

                case "unified_strike_6_per_skill_ally":
                {
                    int skCnt = 0;
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) skCnt++;
                            }
                    if (skCnt > 0)
                    {
                        int dmgUs = Mathf.Min(op.cap > 0 ? op.cap : 30, skCnt * Mathf.Max(1, op.v1 > 0 ? op.v1 : 6)) + spBonus;
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, dmgUs, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, dmgUs);
                    }
                    break;
                }

                case "grand_double_tempo_all_skills":
                    if (caster.slots != null)
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsBarrier)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0) s.currentMonster.doubleSkillOneTurn = true;
                            }
                    break;

                case "golden_formation_5_5_roles":
                    if (caster.slots != null)
                    {
                        int bv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 5);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : bv, bv);
                                if (s.slotIndex == 2 || s.slotIndex == 3) { s.currentMonster.tauntGranted = !IsSelfTauntStealthBanned(caster); }
                                else if ((s.slotIndex == 0 || s.slotIndex == caster.slots.Length - 1) && !s.currentMonster.IsBarrier) s.currentMonster.canAttack = true;
                            }
                    }
                    break;

                case "mastery_of_war_summon_two_skill_t4":
                    if (caster.deck != null && caster.deck.Count > 0)
                    {
                        int cntMw = op.cnt > 0 ? op.cnt : 2;
                        int capMw = op.cap > 0 ? op.cap : 4;
                        for (int mi = 0; mi < cntMw; mi++)
                        {
                            if (FindEmptySlotRespectingCap(caster) == null) break;
                            int bestIdx = -1;
                            MonsterData bestMd = null;
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] is MonsterData md && md.cost <= capMw)
                                {
                                    var mops = GetMonsterOps(md);
                                    if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                        if (bestMd == null || md.cost > bestMd.cost || (md.cost == bestMd.cost && (md.atk + md.def) > (bestMd.atk + bestMd.def)))
                                        { bestMd = md; bestIdx = di; }
                                }
                            if (bestIdx < 0 || bestMd == null) break;
                            caster.deck.RemoveAt(bestIdx);
                            var spMw = SpawnRealCatalogMonster(caster, target, bestMd.id, haste: false,
                                fallbackAtk: bestMd.atk, fallbackDef: bestMd.def, fallbackName: bestMd.name, fallbackTribe: bestMd.tribe ?? "Mages", overrideStats: false);
                            if (spMw != null) spMw.canAttack = false;
                        }
                    }
                    break;

                case "arcane_skill_amp_t7_6_6_reset_mana4":
                    if (caster.slots != null)
                    {
                        int bv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 6);
                        foreach (var s in caster.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                var mops = GetMonsterOps(s.currentMonster);
                                if (mops != null && mops.actives != null && mops.actives.Count > 0)
                                {
                                    s.currentMonster.ApplyPermBuff(s.currentMonster.IsBarrier ? 0 : bv, bv);
                                    if (!s.currentMonster.IsBarrier) s.currentMonster.ResetActiveSkillsUsage();
                                }
                            }
                    }
                    caster.currentMana += Mathf.Max(1, op.v2 > 0 ? op.v2 : 4);
                    break;

                case "aether_surge_mana2_if_spell":
                    if (Mathf.Max(0, caster.spellsPlayedThisTurn - 1) >= 1)
                        caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    break;

                case "tutor_first_spell_deck":
                    if (caster.deck != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] != null && caster.deck[di].cardType == CardType.Spell)
                            {
                                var spC = caster.deck[di];
                                caster.deck.RemoveAt(di);
                                caster.AddCardToHandWithBurnLimit(spC);
                                break;
                            }
                    }
                    break;

                case "discount_one_hand_spell_1":
                    if (caster.hand != null && caster.hand.Count > 0)
                    {
                        var elig = new List<CardData>();
                        foreach (var hc in caster.hand)
                            if (hc != null && hc.cardType == CardType.Spell && caster.GetEffectiveCardCost(hc) > 1 && !caster.recalledDiscountedIds.Contains(hc.id))
                                elig.Add(hc);
                        if (elig.Count > 0)
                        {
                            var pickC = elig[UnityEngine.Random.Range(0, elig.Count)];
                            caster.recalledDiscountedIds.Add(pickC.id);
                            caster.discountedCardIds[pickC.id] = 1;
                        }
                    }
                    break;

                case "mana_overload_4_plus_4_per_spell":
                {
                    var moEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (moEs != null && moEs.IsOccupied && moEs.currentMonster != null && moEs.currentMonster.IsAlive)
                    {
                        int prevSp = Mathf.Max(0, caster.spellsPlayedThisTurn - 1);
                        int dmgMo = Mathf.Min(op.cap > 0 ? op.cap : 16, Mathf.Max(1, op.v1 > 0 ? op.v1 : 4) * (1 + prevSp)) + spBonus;
                        ApplyTargetDamageWithReduction(target, moEs.currentMonster, dmgMo);
                        if (!moEs.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, moEs);
                    }
                    break;
                }

                case "chain_spark_aoe_3":
                {
                    int dmgCs = Mathf.Max(1, op.v1 > 0 ? op.v1 : 3) + spBonus;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgCs, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    break;
                }

                case "quick_conversion_discard_top_draw_2":
                    if (caster.hand != null && caster.hand.Count > 0)
                    {
                        int topI = 0;
                        for (int hi = 1; hi < caster.hand.Count; hi++)
                            if (caster.hand[hi] != null && (caster.hand[topI] == null || caster.hand[hi].cost > caster.hand[topI].cost))
                                topI = hi;
                        var discC = caster.hand[topI];
                        caster.hand.RemoveAt(topI);
                        if (discC != null) caster.graveyard.Add(discC);
                        int drN = Mathf.Max(1, op.draw > 0 ? op.draw : 2);
                        for (int dr = 0; dr < drN && caster.hand.Count < caster.maxHandSize; dr++)
                            if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    }
                    break;

                case "mana_recycler_buff_1_per_spell":
                {
                    int prevSp = Mathf.Max(0, caster.spellsPlayedThisTurn - 1);
                    int gain = Mathf.Min(op.cap > 0 ? op.cap : 5, 1 + prevSp);
                    foreach (var mrSl in PickTargetAllies(caster, targetSlotIdx, 1, strictExplicitTarget))
                        mrSl.currentMonster.ApplyPermBuff(mrSl.currentMonster.IsBarrier ? 0 : gain, gain);
                    break;
                }

                case "arcane_mulligan_hand":
                    if (caster.hand != null && caster.hand.Count > 0 && caster.deck != null)
                    {
                        int nM = caster.hand.Count;
                        foreach (var hc in caster.hand)
                            if (hc != null) caster.deck.Add(hc);
                        caster.hand.Clear();
                        for (int i = caster.deck.Count - 1; i > 0; i--)
                        {
                            int j = UnityEngine.Random.Range(0, i + 1);
                            var tmp = caster.deck[i]; caster.deck[i] = caster.deck[j]; caster.deck[j] = tmp;
                        }
                        for (int dr = 0; dr < nM && caster.hand.Count < caster.maxHandSize; dr++)
                            if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    }
                    break;

                case "tutor_two_spells_deck":
                    if (caster.deck != null && caster.hand != null)
                    {
                        int cntTs = op.cnt > 0 ? op.cnt : 2;
                        for (int ci = 0; ci < cntTs && caster.hand.Count < caster.maxHandSize; ci++)
                        {
                            int foundI = -1;
                            for (int di = 0; di < caster.deck.Count; di++)
                                if (caster.deck[di] != null && caster.deck[di].cardType == CardType.Spell) { foundI = di; break; }
                            if (foundI < 0) break;
                            var spC = caster.deck[foundI];
                            caster.deck.RemoveAt(foundI);
                            caster.AddCardToHandWithBurnLimit(spC);
                        }
                    }
                    break;

                case "aether_spring_perm_mana_1":
                    caster.power = Mathf.Min(GetPlayerManaCap(caster), caster.power + Mathf.Max(1, op.v1 > 0 ? op.v1 : 1));
                    break;

                case "arcane_bolt_3x5_random":
                {
                    int cntAb = op.cnt > 0 ? op.cnt : 3;
                    int dmgAb = Mathf.Max(1, op.v1 > 0 ? op.v1 : 5) + spBonus;
                    for (int bi = 0; bi < cntAb; bi++)
                    {
                        var eList = new List<BoardSlot>();
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                    eList.Add(es);
                        int pick = UnityEngine.Random.Range(0, eList.Count + 1);
                        if (pick < eList.Count)
                        {
                            ApplyTargetDamageWithReduction(target, eList[pick].currentMonster, dmgAb);
                            if (!eList[pick].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, eList[pick]);
                        }
                        else ApplySpellLeaderDamage(caster, target, dmgAb);
                    }
                    break;
                }

                case "discount_all_hand_spells_1":
                    if (caster.hand != null)
                        foreach (var hc in caster.hand)
                            if (hc != null && hc.cardType == CardType.Spell && caster.GetEffectiveCardCost(hc) > 1 && !caster.recalledDiscountedIds.Contains(hc.id))
                            {
                                caster.recalledDiscountedIds.Add(hc.id);
                                caster.discountedCardIds[hc.id] = 1;
                            }
                    break;

                case "copy_cheapest_hand_spell_t3":
                    if (caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int capCh = op.cap > 0 ? op.cap : 3;
                        CardData cheapest = null;
                        foreach (var hc in caster.hand)
                            if (hc != null && hc.cardType == CardType.Spell && hc.cost <= capCh)
                                if (cheapest == null || hc.cost < cheapest.cost) cheapest = hc;
                        if (cheapest != null) caster.AddCardToHandWithBurnLimit(cheapest);
                    }
                    break;

                case "melt_enemy_cur_def_50":
                {
                    var meEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (meEs != null && meEs.IsOccupied && meEs.currentMonster != null && meEs.currentMonster.currentDef > 1)
                    {
                        int cutD = Mathf.Max(1, StrictRoundPct(meEs.currentMonster.currentDef, op.pct > 0 ? op.pct : 50));
                        meEs.currentMonster.currentDef = Mathf.Max(1, meEs.currentMonster.currentDef - cutD);
                    }
                    break;
                }

                case "starstorm_aoe_3_plus_2_per_spell":
                {
                    int prevSp = Mathf.Max(0, caster.spellsPlayedThisTurn - 1);
                    int dmgSt = Mathf.Min(op.cap > 0 ? op.cap : 11, Mathf.Max(1, op.v1 > 0 ? op.v1 : 3) + prevSp * Mathf.Max(1, op.v2 > 0 ? op.v2 : 2)) + spBonus;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgSt, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    break;
                }

                case "deep_insight_draw_3":
                {
                    int drN = Mathf.Max(1, op.draw > 0 ? op.draw : 3);
                    for (int dr = 0; dr < drN && caster.hand != null && caster.hand.Count < caster.maxHandSize; dr++)
                        if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    break;
                }

                case "mind_storm_6_per_hand_spell":
                {
                    int spCnt = 0;
                    if (caster.hand != null)
                        foreach (var hc in caster.hand)
                            if (hc != null && hc.cardType == CardType.Spell) spCnt++;
                    if (spCnt > 0)
                    {
                        int dmgMs = Mathf.Min(op.cap > 0 ? op.cap : 30, spCnt * Mathf.Max(1, op.v1 > 0 ? op.v1 : 6)) + spBonus;
                        ApplySpellLeaderDamage(caster, target, dmgMs);
                    }
                    break;
                }

                case "power_battery_perm1_temp2":
                    caster.power = Mathf.Min(GetPlayerManaCap(caster), caster.power + Mathf.Max(1, op.v1 > 0 ? op.v1 : 1));
                    caster.currentMana += Mathf.Max(1, op.v2 > 0 ? op.v2 : 2);
                    break;

                case "arcane_echo_copy_last_own_spell_1m":
                    if (caster.graveyard != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int capAe = op.cap > 0 ? op.cap : 4;
                        for (int gi = caster.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var gc = caster.graveyard[gi];
                            if (gc != null && gc.cardType == CardType.Spell && gc.id != 457 && gc.cost <= capAe)
                            {
                                caster.AddCardToHandWithBurnLimit(gc);
                                caster.exactCardManaCap1.Add(gc);
                                break;
                            }
                        }
                    }
                    break;

                case "arcane_cleave_11_adj_6":
                {
                    var acEs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (acEs != null && acEs.IsOccupied && acEs.currentMonster != null && acEs.currentMonster.IsAlive)
                    {
                        int tIdx = acEs.slotIndex;
                        int dMain = Mathf.Max(1, op.v1 > 0 ? op.v1 : 11) + spBonus;
                        int dAdj = Mathf.Max(1, op.v2 > 0 ? op.v2 : 6) + spBonus;
                        ApplyTargetDamageWithReduction(target, acEs.currentMonster, dMain);
                        if (!acEs.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, acEs);
                        if (target.slots != null)
                        {
                            int[] adjs = { tIdx - 1, tIdx + 1 };
                            foreach (int ai in adjs)
                                if (ai >= 0 && ai < target.slots.Length && target.slots[ai] != null && target.slots[ai].IsOccupied &&
                                    target.slots[ai].currentMonster != null && target.slots[ai].currentMonster.IsAlive &&
                                    !target.slots[ai].currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, target.slots[ai].currentMonster, dAdj, isAoe: true);
                                    if (!target.slots[ai].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, target.slots[ai]);
                                }
                        }
                    }
                    break;
                }

                case "ancient_mana_flood_perm_2":
                    caster.power = Mathf.Min(GetPlayerManaCap(caster), caster.power + Mathf.Max(1, op.v1 > 0 ? op.v1 : 2));
                    break;

                case "magic_torrent_discount_all_hand_2_draw1":
                {
                    int discMt = Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    if (caster.hand != null)
                        foreach (var hc in caster.hand)
                        {
                            if (hc == null || caster.recalledDiscountedIds.Contains(hc.id)) continue;
                            int curC = caster.GetEffectiveCardCost(hc);
                            if (curC > 1)
                            {
                                caster.recalledDiscountedIds.Add(hc.id);
                                int effD = Mathf.Min(discMt, curC - 1);
                                int prevD = caster.exactCardManaDiscounts.TryGetValue(hc, out int pd) ? pd : 0;
                                caster.exactCardManaDiscounts[hc] = Mathf.Max(prevD, effD);
                            }
                        }
                    if (caster.hand != null && caster.hand.Count < caster.maxHandSize) if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    break;
                }

                case "archive_wisdom_bounce_deck_t5_tutor":
                {
                    int capAw = op.cap > 0 ? op.cap : 5;
                    BoardSlot topE = null;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.spellImmuneGranted && !es.currentMonster.IsLocked &&
                                !IsUnitBounceImmune(target, es.currentMonster) &&
                                es.currentMonster.data != null && es.currentMonster.data.cost <= capAw)
                            {
                                int ca = es.currentMonster.data.cost;
                                int cb = topE != null && topE.currentMonster.data != null ? topE.currentMonster.data.cost : -1;
                                if (topE == null || ca > cb || (ca == cb && es.currentMonster.GetEffectiveAtk(null) > topE.currentMonster.GetEffectiveAtk(null)))
                                    topE = es;
                            }
                    if (topE != null)
                    {
                        var md = topE.currentMonster.data;
                        bool isTok = topE.currentMonster.isSummonedSpawn;
                        topE.ClearSlot();
                        if (!isTok && md != null && md.id > 0 && target.deck != null) target.deck.Add(md);
                    }
                    if (caster.deck != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] != null && caster.deck[di].cardType == CardType.Spell)
                            {
                                var spC = caster.deck[di];
                                caster.deck.RemoveAt(di);
                                caster.AddCardToHandWithBurnLimit(spC);
                                break;
                            }
                    }
                    break;
                }

                case "divine_power_burst_4x8_random":
                {
                    int cntDp = op.cnt > 0 ? op.cnt : 4;
                    int dmgDp = Mathf.Max(1, op.v1 > 0 ? op.v1 : 8) + spBonus;
                    for (int bi = 0; bi < cntDp; bi++)
                    {
                        var eList = new List<BoardSlot>();
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                    eList.Add(es);
                        int pick = UnityEngine.Random.Range(0, eList.Count + 1);
                        if (pick < eList.Count)
                        {
                            ApplyTargetDamageWithReduction(target, eList[pick].currentMonster, dmgDp);
                            if (!eList[pick].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, eList[pick]);
                        }
                        else ApplySpellLeaderDamage(caster, target, dmgDp);
                    }
                    break;
                }

                case "starfall_volley_6x7_random":
                {
                    int cntSv = op.cnt > 0 ? op.cnt : 6;
                    int dmgSv = Mathf.Max(1, op.v1 > 0 ? op.v1 : 7) + spBonus;
                    for (int bi = 0; bi < cntSv; bi++)
                    {
                        var eList = new List<BoardSlot>();
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                    eList.Add(es);
                        int pick = UnityEngine.Random.Range(0, eList.Count + 1);
                        if (pick < eList.Count)
                        {
                            ApplyTargetDamageWithReduction(target, eList[pick].currentMonster, dmgSv);
                            if (!eList[pick].currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, eList[pick]);
                        }
                        else ApplySpellLeaderDamage(caster, target, dmgSv);
                    }
                    break;
                }

                case "grand_echo_copy_2x_last_spell_minus2":
                {
                    if (caster.graveyard != null && caster.hand != null && caster.hand.Count < caster.maxHandSize)
                    {
                        int capGe = op.cap > 0 ? op.cap : 5;
                        int copiesGe = op.cnt > 0 ? op.cnt : 2;
                        int discGe = op.v1 > 0 ? op.v1 : 2;
                        for (int gi = caster.graveyard.Count - 1; gi >= 0; gi--)
                        {
                            var gc = caster.graveyard[gi];
                            if (gc != null && gc.cardType == CardType.Spell && gc.id != 465 && gc.cost <= capGe)
                            {
                                int effDisc = Mathf.Min(discGe, Mathf.Max(0, gc.cost - 1));
                                for (int ci = 0; ci < copiesGe && caster.hand.Count < caster.maxHandSize; ci++)
                                {
                                    var copyGe = JsonUtility.FromJson<CardData>(JsonUtility.ToJson(gc));
                                    copyGe.cardType = gc.cardType;
                                    caster.AddCardToHandWithBurnLimit(copyGe);
                                    if (effDisc > 0) caster.exactCardManaDiscounts[copyGe] = effDisc;
                                }
                                break;
                            }
                        }
                    }
                    break;
                }

                case "overwhelming_aether_max7_tutor2_temp2":
                {
                    caster.power = GetPlayerManaCap(caster);
                    caster.currentMana += Mathf.Max(1, op.v1 > 0 ? op.v1 : 2);
                    int wantOa = Mathf.Max(1, op.cnt > 0 ? op.cnt : 2);
                    int gotOa = 0;
                    while (gotOa < wantOa && caster.hand != null && caster.hand.Count < caster.maxHandSize && caster.deck != null)
                    {
                        int foundIdx = -1;
                        for (int di = 0; di < caster.deck.Count; di++)
                            if (caster.deck[di] != null && caster.deck[di].cardType == CardType.Spell) { foundIdx = di; break; }
                        if (foundIdx < 0) break;
                        var spCard = caster.deck[foundIdx];
                        caster.deck.RemoveAt(foundIdx);
                        caster.AddCardToHandWithBurnLimit(spCard);
                        gotOa++;
                    }
                    break;
                }

                case "arcane_tempest_aoe14_draw_per_kill":
                {
                    int dmgAt = Mathf.Max(1, op.v1 > 0 ? op.v1 : 14) + spBonus;
                    int killsAt = 0;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgAt, isAoe: true);
                                if (!es.currentMonster.IsAlive)
                                {
                                    HandleSpellMonsterDeath(target, caster, es);
                                    killsAt++;
                                }
                            }
                    int drCap = Mathf.Min(op.cap > 0 ? op.cap : 3, killsAt);
                    for (int dr = 0; dr < drCap && caster.hand != null && caster.hand.Count < caster.maxHandSize; dr++)
                        if (!IsExtraDrawBanned(caster)) caster.DrawCard();
                    break;
                }

                case "grand_polymorph_all_enemies_sheep":
                {
                    if (target.slots != null)
                    {
                        int turnNow = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
                        foreach (var pSlot in target.slots)
                        {
                            if (pSlot != null && pSlot.IsOccupied && pSlot.currentMonster != null && pSlot.currentMonster.IsAlive && !pSlot.currentMonster.spellImmuneGranted)
                            {
                                var sheepData = new CardData
                                {
                                    id = 0,
                                    name = "Sheep Token",
                                    cardType = CardType.Monster,
                                    card_type = "monster",
                                    element = "None",
                                    tribe = "None",
                                    cost = 1,
                                    atk = 1,
                                    def = 1
                                };
                                pSlot.ClearSlot();
                                var sheepInst = new MonsterInstance(sheepData, turnNow) { spyArtResource = "Tokens/token_goat" };
                                pSlot.PlaceMonster(sheepInst);
                            }
                        }
                    }
                    break;
                }

                case "spellbook_nova_16_plus_4_per_spell_cap36":
                {
                    int handSp = 0;
                    if (caster.hand != null)
                        foreach (var hc in caster.hand)
                            if (hc != null && hc.cardType == CardType.Spell) handSp++;
                    int turnSp = Mathf.Max(0, caster.spellsPlayedThisTurn - 1);
                    int dmgSn = Mathf.Min(op.cap > 0 ? op.cap : 36, Mathf.Max(1, op.v1 > 0 ? op.v1 : 16) + (handSp + turnSp) * Mathf.Max(1, op.v2 > 0 ? op.v2 : 4)) + spBonus;
                    if (target.slots != null)
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                            {
                                ApplyTargetDamageWithReduction(target, es.currentMonster, dmgSn, isAoe: true);
                                if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                            }
                    ApplySpellLeaderDamage(caster, target, dmgSn);
                    break;
                }

                case "stat_flip":
                {
                    if (op.twin)
                    {
                        foreach (var sfs in PickTargetAllies(caster, targetSlotIdx, 2, strictExplicitTarget))
                        {
                            var sm = sfs.currentMonster;
                            if (sm == null || sm.IsBarrier || sm.IsAtkLocked) continue;
                            int oldAtk = Mathf.Max(1, sm.baseAtk + sm.bonusAtk);
                            int oldDef = Mathf.Max(1, sm.currentDef);
                            sm.baseAtk = oldDef;
                            sm.bonusAtk = 0;
                            sm.baseDef = oldAtk;
                            sm.currentDef = oldAtk;
                            if (op.bonus_def > 0) sm.AddBonusDef(op.bonus_def);
                        }
                    }
                    else
                    {
                        var sfs = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                        if (sfs != null && sfs.IsOccupied && sfs.currentMonster != null &&
                            !sfs.currentMonster.IsBarrier && !sfs.currentMonster.IsAtkLocked)
                        {
                            int oldAtk = Mathf.Max(1, sfs.currentMonster.baseAtk + sfs.currentMonster.bonusAtk);
                            int oldDef = Mathf.Max(1, sfs.currentMonster.currentDef);
                            sfs.currentMonster.baseAtk = oldDef;
                            sfs.currentMonster.bonusAtk = 0;
                            sfs.currentMonster.baseDef = oldAtk;
                            sfs.currentMonster.currentDef = oldAtk;
                            if (op.bonus_def > 0) sfs.currentMonster.AddBonusDef(op.bonus_def);
                        }
                    }
                    if (op.hp > 0) caster.HealLeader(op.hp, target);
                    break;
                }

                case "hand_discard_spell":
                    if (target.hand != null && target.hand.Count > 0)
                    {
                        int rIdx = UnityEngine.Random.Range(0, target.hand.Count);
                        var disc = target.hand[rIdx];
                        target.hand.RemoveAt(rIdx);
                        if (disc != null) target.graveyard.Add(disc);
                    }
                    if (op.dmg > 0) ApplySpellLeaderDamage(caster, target, op.dmg + spBonus);
                    break;

                case "recall_spell":
                {
                    int rCnt = Mathf.Max(1, op.cnt);
                    int rCap = op.cap > 0 ? op.cap : 99;
                    for (int ri = 0; ri < rCnt; ri++)
                    {
                        if (op.enemy)
                        {
                            var rEs = PickBestEnemySlotByCost(target, rCap, ri == 0 ? targetSlotIdx : -1, ri == 0 && strictExplicitTarget, skipSpellImmune: true);
                            if (rEs != null && rEs.currentMonster != null && !rEs.currentMonster.IsLocked && !IsUnitBounceImmune(target, rEs.currentMonster))
                            {
                                if (rEs.currentMonster.data != null && rEs.currentMonster.data.id > 0 && !rEs.currentMonster.isSummonedSpawn)
                                    target.AddCardToHandWithBurnLimit(rEs.currentMonster.data);
                                rEs.ClearSlot();
                            }
                        }
                        else
                        {
                            var rAs = PickBestAllySlotByCost(caster, rCap, ri == 0 ? targetSlotIdx : -1, ri == 0 && strictExplicitTarget);
                            if (rAs != null && rAs.currentMonster != null && !rAs.currentMonster.IsLocked)
                            {
                                if (rAs.currentMonster.data != null && rAs.currentMonster.data.id > 0 && !rAs.currentMonster.isSummonedSpawn)
                                    caster.AddCardToHandWithBurnLimit(rAs.currentMonster.data);
                                rAs.ClearSlot();
                            }
                        }
                    }
                    if (op.hp > 0) caster.HealLeader(op.hp, target);
                    if (op.mana > 0) caster.currentMana += op.mana;
                    if (op.spawn_id > 0 || (op.spawn != null && op.spawn.Length >= 2))
                    {
                        int fa = (op.spawn != null && op.spawn.Length >= 2) ? op.spawn[0] : 3;
                        int fd = (op.spawn != null && op.spawn.Length >= 2) ? op.spawn[1] : 4;
                        SpawnRealCatalogMonster(caster, target, op.spawn_id, haste: false,
                            fallbackAtk: fa, fallbackDef: fd, fallbackName: "Recall Spawn", fallbackTribe: "Insects");
                    }
                    break;
                }

                case "drain_enemy_mana":
                {
                    int lockAmt = Mathf.Max(1, op.v1);
                    target.lockedManaNext = Mathf.Min(6, target.lockedManaNext + lockAmt);
                    if (op.gain > 0) caster.currentMana += op.gain;
                    if (op.freeze)
                    {
                        var fsStrong = PickEnemySlot(target, targetSlotIdx, false, skipSpellImmune: true);
                        if (fsStrong != null && fsStrong.IsOccupied && fsStrong.currentMonster != null &&
                            fsStrong.currentMonster.IsAlive && !fsStrong.currentMonster.statusImmune &&
                            fsStrong.currentMonster.HasPassiveSubstr("Immunity to Ice") == null)
                        {
                            fsStrong.currentMonster.frozenTurns = Mathf.Max(fsStrong.currentMonster.frozenTurns, 1);
                            fsStrong.currentMonster.canAttack = false;
                        }
                    }
                    break;
                }

                case "shifting_curse":
                {
                    var cs = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (cs != null && cs.IsOccupied && cs.currentMonster != null && cs.currentMonster.IsAlive &&
                        !cs.currentMonster.statusImmune && !IsSelfDotsBanned(caster))
                    {
                        int manaDmg = Mathf.Max(1, cs.currentMonster.data != null ? cs.currentMonster.data.cost : 5);
                        cs.currentMonster.shiftingCurseDmg = manaDmg;
                        cs.currentMonster.shiftingCurseEnemyOnly = op.enemy_only;
                    }
                    break;
                }
                case "elixir_immortality":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null && !aSl.currentMonster.IsBarrier)
                        aSl.currentMonster.elixirRevive = true;
                    break;
                }
                case "justice_mirror":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null)
                    {
                        var am = aSl.currentMonster;
                        BoardSlot eSl = (target.slots != null && aSl.slotIndex < target.slots.Length && target.slots[aSl.slotIndex] != null && target.slots[aSl.slotIndex].IsOccupied)
                            ? target.slots[aSl.slotIndex] : PickEnemySlot(target, -1, false);
                        if (eSl != null && eSl.IsOccupied && eSl.currentMonster != null)
                        {
                            var em = eSl.currentMonster;
                            am.currentDef = Mathf.Max(1, em.currentDef);
                            am.baseDef = Mathf.Max(am.baseDef, am.currentDef);
                            if (!am.IsBarrier && !am.IsAtkLocked)
                            {
                                am.baseAtk = Mathf.Max(0, em.baseAtk + em.bonusAtk);
                                am.bonusAtk = 0;
                            }
                        }
                    }
                    break;
                }
                case "disarm_enemy":
                {
                    var eSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (eSl != null && eSl.IsOccupied && eSl.currentMonster != null)
                    {
                        eSl.currentMonster.disarmTurns = Mathf.Max(eSl.currentMonster.disarmTurns, Mathf.Max(1, op.dur));
                        eSl.currentMonster.canAttack = false;
                    }
                    break;
                }
                case "shared_pain":
                {
                    var eSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (eSl != null && eSl.IsOccupied && eSl.currentMonster != null && target.slots != null)
                    {
                        int d = Mathf.Max(1, op.dur);
                        eSl.currentMonster.sharedPainTurns = Mathf.Max(eSl.currentMonster.sharedPainTurns, d);
                        foreach (var s in target.slots)
                        {
                            if (s != null && s != eSl && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                s.currentMonster.sharedPainTurns = Mathf.Max(s.currentMonster.sharedPainTurns, d);
                                break;
                            }
                        }
                    }
                    break;
                }
                case "forbidden_slot":
                {
                    int lockIdx = (targetSlotIdx >= 0 && target.slots != null && targetSlotIdx < target.slots.Length && target.slots[targetSlotIdx] != null && !target.slots[targetSlotIdx].IsOccupied)
                        ? targetSlotIdx : -1;
                    if (lockIdx < 0 && target.slots != null)
                        for (int i = 0; i < target.slots.Length; i++)
                            if (target.slots[i] != null && !target.slots[i].IsOccupied) { lockIdx = i; break; }
                    if (lockIdx >= 0 && target.laneLockedTurns != null && lockIdx < target.laneLockedTurns.Length)
                        target.laneLockedTurns[lockIdx] = Mathf.Max(target.laneLockedTurns[lockIdx], Mathf.Max(1, op.dur));
                    break;
                }
                case "cursed_mirror":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null)
                        aSl.currentMonster.spellReflectShield = true;
                    break;
                }
                case "delayed_vengeance":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null)
                        aSl.currentMonster.vengeanceTurns = Mathf.Max(aSl.currentMonster.vengeanceTurns, Mathf.Max(1, op.dur));
                    break;
                }
                case "skill_tax":
                {
                    target.skillTaxTurns = Mathf.Max(target.skillTaxTurns, Mathf.Max(1, op.dur));
                    target.skillTaxAmt = Mathf.Max(target.skillTaxAmt, Mathf.Max(1, op.v1));
                    break;
                }
                case "martyr_shield":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null)
                        aSl.currentMonster.undyingTurns = Mathf.Max(aSl.currentMonster.undyingTurns, Mathf.Max(1, op.dur));
                    break;
                }
                case "memory_lock":
                {
                    var eSl = PickEnemySlot(target, targetSlotIdx, strictExplicitTarget, skipSpellImmune: true);
                    if (eSl != null && eSl.IsOccupied && eSl.currentMonster != null)
                        eSl.currentMonster.skillLockedTurns = Mathf.Max(eSl.currentMonster.skillLockedTurns, Mathf.Max(1, op.dur));
                    break;
                }
                case "purge_enemy_buffs":
                {
                    if (target.slots != null)
                        foreach (var s in target.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.data != null)
                            {
                                var em = s.currentMonster;
                                em.bonusAtk = 0; em.tempTurnAtk = 0;
                                em.baseAtk = em.data.atk;
                                em.baseDef = Mathf.Max(1, em.data.def);
                                em.currentDef = Mathf.Min(em.currentDef, em.baseDef);
                                em.tauntGranted = false; em.statusImmune = false;
                                em.bonusReflectFlat = 0; em.bonusReflectPct = 0; em.hasHaste = false;
                            }
                    break;
                }
                case "hero_sacrifice":
                {
                    var aSl = PickAllySlot(caster, targetSlotIdx, strictExplicitTarget);
                    if (aSl != null && aSl.IsOccupied && aSl.currentMonster != null && !aSl.currentMonster.IsBarrier)
                    {
                        int pctHs = op.pct > 0 ? op.pct : 50;
                        int capHs = op.cap > 0 ? op.cap : 12;
                        int effAtk = Mathf.Max(0, aSl.currentMonster.GetEffectiveAtk(null, caster));
                        int dmg = Mathf.Min(capHs, Mathf.Max(1, Mathf.RoundToInt(effAtk * pctHs / 100f))) + spBonus;
                        aSl.currentMonster.currentDef = 0;
                        HandleSpellMonsterDeath(caster, caster, aSl);
                        if (target.slots != null)
                            foreach (var es in target.slots)
                                if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.spellImmuneGranted)
                                {
                                    ApplyTargetDamageWithReduction(target, es.currentMonster, dmg, isAoe: true);
                                    if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, es);
                                }
                        ApplySpellLeaderDamage(caster, target, dmg);
                    }
                    break;
                }
                case "mana_burn":
                {
                    target.manaBurnTurns = Mathf.Max(target.manaBurnTurns, Mathf.Max(1, op.dur > 0 ? op.dur : 2));
                    target.manaBurnDmg = Mathf.Max(target.manaBurnDmg, Mathf.Max(1, op.v1 > 0 ? op.v1 : 8));
                    break;
                }
                default:
                    // Fallback general spell effect
                    if (v1 > 0)
                    {
                        var defEs = PickEnemySlot(target, targetSlotIdx, false, skipSpellImmune: true);
                        if (defEs != null && defEs.IsOccupied && defEs.currentMonster != null)
                        {
                            ApplyTargetDamageWithReduction(target, defEs.currentMonster, v1);
                            if (!defEs.currentMonster.IsAlive) HandleSpellMonsterDeath(target, caster, defEs);
                        }
                        else
                        {
                            ApplySpellLeaderDamage(caster, target, v1);
                        }
                    }
                    break;
            }

            // Draw riders attached to spells (e.g., Spartan Hook draw: 1)
            if (op.draw > 0 && op.kind != "draw_cards" && op.kind != "pure_draw" && !IsExtraDrawBanned(caster))
            {
                for (int di = 0; di < op.draw; di++) caster.DrawCard();
            }

            caster.spellsPlayedThisTurn++;
            // V4.5 Leader #139 (Mirage Mirror Entities): mirror opponent's first spell each turn into hand (-1 cost)
            if (target != null && spellCard != null && IsLeaderActiveForPlayer(target) && HasMatchingTribeAlly(target) &&
                target.hand != null && target.hand.Count < target.maxHandSize)
            {
                var tlops = GetLeaderOps(target.activeLeader);
                int curRms = GetCurrentFullRound();
                if (tlops != null && tlops.tribe_passive != null && tlops.tribe_passive.kind == "opp_first_spell_mirror_to_hand" &&
                    target.leaderOppSpellMirrorTurn != curRms)
                {
                    target.leaderOppSpellMirrorTurn = curRms;
                    target.AddCardToHandWithBurnLimit(spellCard);
                    target.copiedHandCards.Add(spellCard);
                    int discAmt = tlops.tribe_passive.v1 > 0 ? tlops.tribe_passive.v1 : 1;
                    if (target.exactCardManaDiscounts.TryGetValue(spellCard, out int curD))
                        target.exactCardManaDiscounts[spellCard] = curD + discAmt;
                    else
                        target.exactCardManaDiscounts[spellCard] = discAmt;
                }
            }
            // Trigger Leader Spell-Ping Aura & Dual-Passive Spell Hooks
            if (IsLeaderActiveForPlayer(caster))
            {
                var lops = GetLeaderOps(caster.activeLeader);
                if (lops != null)
                {
                    if (HasMatchingTribeAlly(caster) && lops.aura_spell_ping > 0)
                    {
                        ApplySpellLeaderDamage(caster, target, lops.aura_spell_ping);
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "spell_heal_weakest_and_leader")
                    {
                        MonsterInstance weakest = null;
                        if (caster.slots != null)
                        {
                            foreach (var sl in caster.slots)
                            {
                                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                    DoesUnitMatchOwnerLeader(sl.currentMonster, caster) &&
                                    sl.currentMonster.currentDef < sl.currentMonster.baseDef)
                                {
                                    if (weakest == null || sl.currentMonster.currentDef < weakest.currentDef)
                                        weakest = sl.currentMonster;
                                }
                            }
                        }
                        if (weakest != null)
                            weakest.HealDefense(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 5);
                        caster.HealLeader(lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 5, target);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "spell_ping_leader_if_tribe" && HasMatchingTribeAlly(caster))
                    {
                        target?.TakeLeaderDamage(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 5);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "spell_poison_random_opp" &&
                             HasMatchingTribeAlly(caster) && target != null && target.slots != null && !IsSelfDotsBanned(caster))
                    {
                        var cands = new List<MonsterInstance>();
                        foreach (var sl in target.slots)
                        {
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                !sl.currentMonster.IsSpy && !sl.currentMonster.statusImmune &&
                                sl.currentMonster.HasPassiveSubstr("Immunity to Poison") == null &&
                                !IsUnitImmuneToPoisonBleed(target, sl.currentMonster))
                                cands.Add(sl.currentMonster);
                        }
                        if (cands.Count > 0)
                            cands[UnityEngine.Random.Range(0, cands.Count)].poisonDmg = 3;
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "spell_2t_spawn_sf_t1_vanilla" && HasMatchingTribeAlly(caster))
                    {
                        int curRss = GetCurrentFullRound();
                        if ((curRss - caster.leaderSpellSpawnTurn) >= 2)
                        {
                            int sfIdS = lops.subfaction_id > 0 ? lops.subfaction_id : (caster.activeLeader != null ? caster.activeLeader.visualFamilyId : 0);
                            var sTok = SpawnVanillaCatalogTier1(caster, target, caster.activeLeader.tribe ?? "Mages", sfIdS);
                            if (sTok != null) caster.leaderSpellSpawnTurn = curRss;
                        }
                    }
                    if (lops.sf_passive != null && lops.sf_passive.kind == "sf_turn_cleanse_one" && caster.slots != null)
                    {
                        int curRound = GetCurrentFullRound();
                        if (caster.leaderCleanseTurn != curRound)
                        {
                            foreach (var sl in caster.slots)
                            {
                                if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                    DoesUnitMatchOwnerSubFaction(sl.currentMonster, caster) &&
                                    sl.currentMonster.CleanseAllDebuffs())
                                {
                                    caster.leaderCleanseTurn = curRound;
                                    break;
                                }
                            }
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_spell_if_3grave_spells_refund_ping" &&
                             caster.leaderSf3SpellRefundTurn != GetCurrentFullRound() && caster.slots != null && caster.graveyard != null)
                    {
                        bool hasSfSp = false;
                        foreach (var sl in caster.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, caster))
                                { hasSfSp = true; break; }
                        if (hasSfSp)
                        {
                            int gSp3 = 0;
                            foreach (var gc in caster.graveyard) if (gc != null && gc.cardType == CardType.Spell) gSp3++;
                            if (gSp3 >= 3)
                            {
                                caster.leaderSf3SpellRefundTurn = GetCurrentFullRound();
                                caster.currentMana += (lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 1);
                                target?.TakeLeaderDamage(lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 5);
                            }
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_spell_ping_debuffed_enemies_once" &&
                             caster.leaderSfSpellPingDebTurn != GetCurrentFullRound() && caster.slots != null && target != null && target.slots != null)
                    {
                        bool hasSfDb = false;
                        foreach (var sl in caster.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, caster))
                                { hasSfDb = true; break; }
                        if (hasSfDb)
                        {
                            int dDeb = lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 4;
                            bool hitAny = false;
                            foreach (var es in target.slots)
                            {
                                if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive || es.currentMonster.IsSpy) continue;
                                var em = es.currentMonster;
                                if (em.frozenTurns > 0 || em.silencedTurns > 0 || em.rootedTurns > 0 || em.blindTurns > 0 || em.sleepTurns > 0 || em.antiHealTurns > 0 || em.poisonDmg > 0 || em.bleedDmg > 0 || em.burnTurns > 0 || em.contagionTurns > 0)
                                {
                                    hitAny = true;
                                    em.TakeDamage(dDeb);
                                }
                            }
                            if (hitAny) caster.leaderSfSpellPingDebTurn = GetCurrentFullRound();
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_spell_strongest_perm_atk_def_once" &&
                             caster.leaderSfSpellStrongTurn != GetCurrentFullRound() && caster.slots != null)
                    {
                        MonsterInstance stSf = null;
                        foreach (var sl in caster.slots)
                        {
                            if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive || !DoesUnitMatchOwnerSubFaction(sl.currentMonster, caster)) continue;
                            if (stSf == null || (sl.currentMonster.baseAtk + sl.currentMonster.bonusAtk + sl.currentMonster.currentDef) > (stSf.baseAtk + stSf.bonusAtk + stSf.currentDef))
                                stSf = sl.currentMonster;
                        }
                        if (stSf != null)
                        {
                            caster.leaderSfSpellStrongTurn = GetCurrentFullRound();
                            stSf.ApplyPermBuff(lops.sf_passive.v1 > 0 ? lops.sf_passive.v1 : 2, lops.sf_passive.v2 > 0 ? lops.sf_passive.v2 : 2);
                        }
                    }
                    else if (lops.sf_passive != null && lops.sf_passive.kind == "sf_second_spell_draw_once" &&
                             caster.spellsPlayedThisTurn == 2 && caster.leaderSf2ndSpellDrawTurn != GetCurrentFullRound() &&
                             caster.slots != null && !IsExtraDrawBanned(caster) && caster.denyDrawSacTurns <= 0)
                    {
                        foreach (var sl in caster.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, caster))
                            {
                                caster.leaderSf2ndSpellDrawTurn = GetCurrentFullRound();
                                caster.DrawCard();
                                break;
                            }
                    }
                    if (lops.tribe_passive != null && lops.tribe_passive.kind == "second_spell_aoe_enemies_once" &&
                        caster.spellsPlayedThisTurn == 2 && caster.leader2ndSpellAoeTurn != GetCurrentFullRound() &&
                        HasMatchingTribeAlly(caster) && target != null && target.slots != null)
                    {
                        caster.leader2ndSpellAoeTurn = GetCurrentFullRound();
                        int aoe2 = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 5;
                        foreach (var es in target.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                es.currentMonster.TakeDamage(aoe2);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "spell_all_tribe_perm_atk_def_once" &&
                             caster.leaderSpellAllTribeTurn != GetCurrentFullRound() && HasMatchingTribeAlly(caster) && caster.slots != null)
                    {
                        caster.leaderSpellAllTribeTurn = GetCurrentFullRound();
                        int ta1 = lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 1;
                        int td1 = lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 1;
                        foreach (var sl in caster.slots)
                            if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerLeader(sl.currentMonster, caster))
                                sl.currentMonster.ApplyPermBuff(ta1, td1);
                    }
                    else if (lops.tribe_passive != null && lops.tribe_passive.kind == "heavy_spell_3plus_refund_mana_once" &&
                             spellCard != null && spellCard.cost >= (lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 3) &&
                             caster.leaderHeavySpellRefTurn != GetCurrentFullRound() && HasMatchingTribeAlly(caster))
                    {
                        caster.leaderHeavySpellRefTurn = GetCurrentFullRound();
                        caster.currentMana += (lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 2);
                    }
                }
            }

            return true;
        }

        /// <summary>
        /// V2 Covenant Start-of-Turn triggers (aligned with fullRound cadence for Human & AI parity).
        /// </summary>
        public static void ApplyCovenantStartOfTurn(PlayerState activePlayer, PlayerState otherPlayer, int currentTurn)
        {
            if (activePlayer == null) return;
            SyncCovenantBoardEffects(activePlayer);
            int fullRound = GetCurrentFullRound(currentTurn);

            if (IsCovenantActiveForPlayer(activePlayer))
            {
                var cov = GetCovenantOps(activePlayer.activeCovenant);
                if (cov != null)
                {
                    if (cov.turn_limit_lose > 0 && activePlayer.covenantPlayedRound > 0 && (fullRound - activePlayer.covenantPlayedRound) >= cov.turn_limit_lose)
                    {
                        BattleUIManager.Instance?.LogCombatMessage($"💀 Covenant [{activePlayer.activeCovenant.name}] turn limit ({cov.turn_limit_lose}) expired!");
                        activePlayer.TakeLeaderDamage(activePlayer.currentHp + 999);
                        return;
                    }
                    if (cov.cov_uncap_hp_win_at_500 > 0 && activePlayer.currentHp >= cov.cov_uncap_hp_win_at_500 && otherPlayer != null)
                    {
                        BattleUIManager.Instance?.LogCombatMessage($"✨ [{activePlayer.playerName}] reached {activePlayer.currentHp} HP! Covenant Instant Victory!");
                        otherPlayer.TakeLeaderDamage(9999);
                        return;
                    }
                    if (cov.cov_turn_start_cleanse_heal75 && activePlayer.slots != null)
                    {
                        foreach (var sl77 in activePlayer.slots)
                        {
                            if (sl77 == null || !sl77.IsOccupied || sl77.currentMonster == null || !sl77.currentMonster.IsAlive) continue;
                            var m77 = sl77.currentMonster;
                            m77.CleanseAllDebuffs();
                            int miss77 = Mathf.Max(0, m77.baseDef - m77.currentDef);
                            if (miss77 > 0) m77.HealDefense(Mathf.Max(1, StrictRoundPct(miss77, 75)));
                        }
                    }
                    activePlayer.attacksMadeTurn = 0;
                    if (cov.discard_random_on_turn_start && activePlayer.hand != null && activePlayer.hand.Count > 0)
                    {
                        int rdi = UnityEngine.Random.Range(0, activePlayer.hand.Count);
                        var dc = activePlayer.hand[rdi];
                        activePlayer.hand.RemoveAt(rdi);
                        if (dc != null && activePlayer.graveyard != null) activePlayer.graveyard.Add(dc);
                    }
                    if (cov.cov_turn_start_revive_random_50def && activePlayer.graveyard != null && FindEmptySlotRespectingCap(activePlayer) != null)
                    {
                        var gMonsR = new List<CardData>();
                        foreach (var gc in activePlayer.graveyard)
                            if (gc != null && gc.cardType == CardType.Monster) gMonsR.Add(gc);
                        if (gMonsR.Count > 0)
                        {
                            var pickR = gMonsR[UnityEngine.Random.Range(0, gMonsR.Count)];
                            int halfDr = Mathf.Max(1, StrictRoundPct(pickR.def, 50));
                            var spR = SpawnRealCatalogMonster(activePlayer, otherPlayer, pickR.id, haste: false,
                                fallbackAtk: pickR.atk, fallbackDef: halfDr, fallbackName: pickR.name, fallbackTribe: pickR.tribe ?? "Undead", overrideStats: false);
                            if (spR != null)
                            {
                                spR.currentDef = Mathf.Min(spR.currentDef, halfDr);
                                OnMonsterRevivedFromGrave(activePlayer, spR);
                            }
                        }
                    }
                    if (cov.cov_turn_start_fill_t12_and_5atk_2x && GameManager.Instance != null && GameManager.Instance.allMonsters != null)
                    {
                        var t12Pool = new List<MonsterData>();
                        foreach (var md in GameManager.Instance.allMonsters)
                            if (md != null && !md.is_barrier && !md.is_evolving && (md.cost == 1 || md.cost == 2))
                                t12Pool.Add(md);
                        while (t12Pool.Count > 0 && FindEmptySlotRespectingCap(activePlayer) != null)
                        {
                            var pick12 = t12Pool[UnityEngine.Random.Range(0, t12Pool.Count)];
                            var sp12 = SpawnRealCatalogMonster(activePlayer, otherPlayer, pick12.id, haste: false,
                                fallbackAtk: pick12.atk, fallbackDef: pick12.def, fallbackName: pick12.name, fallbackTribe: pick12.tribe ?? "Insects", overrideStats: false);
                            if (sp12 == null) break;
                            sp12.isSummonedSpawn = true;
                        }
                    }
                    if (cov.cov_double_mana_ramp)
                    {
                        activePlayer.power++;
                        activePlayer.currentMana++;
                    }
                    if (cov.cov_copy_opp_hand_and_steal_3t > 0 && activePlayer.covenantPlayedRound > 0 && fullRound > activePlayer.covenantPlayedRound &&
                        ((fullRound - activePlayer.covenantPlayedRound) % cov.cov_copy_opp_hand_and_steal_3t == 0) &&
                        otherPlayer != null && otherPlayer.hand != null && otherPlayer.hand.Count > 0 && activePlayer.hand != null && activePlayer.hand.Count < activePlayer.maxHandSize)
                    {
                        int rSt = UnityEngine.Random.Range(0, otherPlayer.hand.Count);
                        var stCard = otherPlayer.hand[rSt];
                        otherPlayer.hand.RemoveAt(rSt);
                        if (stCard != null)
                        {
                            activePlayer.AddCardToHandWithBurnLimit(stCard);
                            activePlayer.copiedHandCards.Add(stCard);
                        }
                    }
                    if (cov.self_hp_turn > 0)
                    {
                        activePlayer.TakeLeaderDamage(cov.self_hp_turn);
                        if (!activePlayer.IsAlive) return;
                    }
                    if (cov.rew_hp_turn > 0)
                    {
                        activePlayer.HealLeader(cov.rew_hp_turn, otherPlayer);
                    }
                    if (cov.sac_every_2nd && fullRound % 2 == 0 && activePlayer.slots != null)
                    {
                        BoardSlot weakest = null;
                        int minScore = int.MaxValue;
                        foreach (var s in activePlayer.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int sc = s.currentMonster.baseAtk + s.currentMonster.currentDef;
                                if (sc < minScore) { minScore = sc; weakest = s; }
                            }
                        }
                        if (weakest != null)
                        {
                            activePlayer.graveyard.Add(weakest.currentMonster.data);
                            weakest.ClearSlot();
                        }
                    }
                    if (cov.self_hp_eot_lt3_board > 0 && CountAliveBoardMonsters(activePlayer) < 3)
                        activePlayer.TakeLeaderDamage(cov.self_hp_eot_lt3_board);
                    if (cov.self_hp_eot_not_full6 > 0 && CountAliveBoardMonsters(activePlayer) < 6)
                        activePlayer.TakeLeaderDamage(cov.self_hp_eot_not_full6);
                    if (cov.self_hp_eot_if_grave_lt3 > 0 && (activePlayer.graveyard == null || activePlayer.graveyard.Count < 3))
                        activePlayer.TakeLeaderDamage(cov.self_hp_eot_if_grave_lt3);
                    if (cov.self_sac_weakest_eot && activePlayer.slots != null)
                    {
                        BoardSlot weakE = null;
                        int minScE = int.MaxValue;
                        foreach (var s in activePlayer.slots)
                        {
                            if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                            {
                                int sc = s.currentMonster.baseAtk + s.currentMonster.currentDef;
                                if (sc < minScE) { minScE = sc; weakE = s; }
                            }
                        }
                        if (weakE != null && weakE.currentMonster != null)
                        {
                            var deadW = weakE.currentMonster;
                            if (activePlayer.graveyard != null && deadW.data != null) activePlayer.graveyard.Add(deadW.data);
                            weakE.ClearSlot();
                            OnLeaderMonsterDied(activePlayer, null, deadW, null);
                        }
                    }
                    if (cov.self_hp_eot_if_no_skill_turn > 0 && activePlayer.leaderAllSkillsTurn <= 0)
                        activePlayer.TakeLeaderDamage(cov.self_hp_eot_if_no_skill_turn);
                    if (cov.self_2nd_skill_user_dies_eot && activePlayer.slots != null)
                    {
                        foreach (var s2 in activePlayer.slots)
                        {
                            if (s2 != null && s2.IsOccupied && s2.currentMonster != null && s2.currentMonster.IsAlive && s2.currentMonster.skillsUsedThisTurn >= 2)
                            {
                                var dead2s = s2.currentMonster;
                                if (activePlayer.graveyard != null && dead2s.data != null) activePlayer.graveyard.Add(dead2s.data);
                                s2.ClearSlot();
                                OnLeaderMonsterDied(activePlayer, null, dead2s, null);
                            }
                        }
                    }
                    if (cov.lock_1_mana_next_if_no_spell_turn > 0 && activePlayer.spellsPlayedThisTurn <= 0)
                        activePlayer.lockedManaNext = Mathf.Min(3, activePlayer.lockedManaNext + cov.lock_1_mana_next_if_no_spell_turn);
                    if (cov.eot_discard_monster_if_gt2_in_hand > 0 && activePlayer.hand != null)
                    {
                        var monIdxs = new List<int>();
                        for (int hi = 0; hi < activePlayer.hand.Count; hi++)
                            if (activePlayer.hand[hi] != null && activePlayer.hand[hi].cardType == CardType.Monster)
                                monIdxs.Add(hi);
                        if (monIdxs.Count > cov.eot_discard_monster_if_gt2_in_hand)
                        {
                            int rmIdx = monIdxs[UnityEngine.Random.Range(0, monIdxs.Count)];
                            var rmC = activePlayer.hand[rmIdx];
                            activePlayer.hand.RemoveAt(rmIdx);
                            if (activePlayer.graveyard != null) activePlayer.graveyard.Add(rmC);
                        }
                    }
                    if (cov.cov_empty_hand_eot_draw3_t13_1m > 0 && (activePlayer.hand == null || activePlayer.hand.Count == 0))
                    {
                        for (int di3 = 0; di3 < cov.cov_empty_hand_eot_draw3_t13_1m; di3++)
                        {
                            var drC = activePlayer.DrawCardAndReturn();
                            if (drC != null && drC.cardType == CardType.Monster && drC.cost >= 1 && drC.cost <= 3)
                                activePlayer.exactCardManaCap1.Add(drC);
                        }
                    }
                    if (cov.self_hp_eot_if_no_copied_hand > 0 && (activePlayer.copiedHandCards == null || activePlayer.copiedHandCards.Count == 0))
                    {
                        activePlayer.TakeLeaderDamage(cov.self_hp_eot_if_no_copied_hand);
                    }
                    if (cov.cov_first_copied_echo_plus1 && activePlayer.covEchoCardId > 0 && GameManager.Instance != null)
                    {
                        if (activePlayer.hand != null && activePlayer.hand.Count < activePlayer.maxHandSize)
                        {
                            var ecC = GameManager.Instance.CloneCardById(activePlayer.covEchoCardId);
                            if (ecC != null)
                            {
                                ecC.cost += 1;
                                activePlayer.AddCardToHandWithBurnLimit(ecC);
                                activePlayer.copiedHandCards.Add(ecC);
                            }
                        }
                        activePlayer.covEchoCardId = 0;
                    }
                    if ((cov.discard_cheapest_eot || (cov.discard_cheapest_2t && fullRound % 2 == 0)) && activePlayer.hand != null && activePlayer.hand.Count > 0)
                    {
                        int cheapIdx = 0;
                        for (int hi = 1; hi < activePlayer.hand.Count; hi++)
                        {
                            if (activePlayer.hand[hi] != null && activePlayer.hand[cheapIdx] != null &&
                                activePlayer.hand[hi].cost < activePlayer.hand[cheapIdx].cost)
                                cheapIdx = hi;
                        }
                        var cheapCard = activePlayer.hand[cheapIdx];
                        activePlayer.hand.RemoveAt(cheapIdx);
                        if (cheapCard != null)
                        {
                            activePlayer.graveyard.Add(cheapCard);
                            BattleUIManager.Instance?.LogCombatMessage($"📜 Covenant [{activePlayer.activeCovenant.name}] discarded cheapest card [{cheapCard.name}]!");
                        }
                    }
                    if (cov.rew_extra_draw > 0 && !IsExtraDrawBanned(activePlayer) && activePlayer.denyDrawSacTurns <= 0)
                    {
                        for (int di = 0; di < cov.rew_extra_draw; di++)
                            activePlayer.DrawCard();
                    }
                    if (cov.rew_enemy_mana_loss > 0 && otherPlayer != null && activePlayer.lastCovEnemyManaLockTurn != currentTurn)
                    {
                        otherPlayer.lockedManaNext = Mathf.Min(3, otherPlayer.lockedManaNext + cov.rew_enemy_mana_loss);
                        activePlayer.lastCovEnemyManaLockTurn = currentTurn;
                    }
                    if (cov.rew_temp_mana > 0)
                    {
                        int manaCap = GetPlayerManaCap(activePlayer);
                        activePlayer.currentMana = Mathf.Min(manaCap, activePlayer.currentMana + cov.rew_temp_mana);
                    }
                    if (cov.rew_disrupt_eot > 0 && fullRound % 2 == 0 && otherPlayer != null && otherPlayer.hand != null && otherPlayer.hand.Count > 0)
                    {
                        int rIdx = UnityEngine.Random.Range(0, otherPlayer.hand.Count);
                        var disc = otherPlayer.hand[rIdx];
                        otherPlayer.hand.RemoveAt(rIdx);
                        if (disc != null) otherPlayer.graveyard.Add(disc);
                    }
                    if (cov.rew_steal_copy > 0 && fullRound % 2 == 0 && otherPlayer != null && otherPlayer.hand != null && otherPlayer.hand.Count > 0)
                    {
                        var stolen = otherPlayer.hand[UnityEngine.Random.Range(0, otherPlayer.hand.Count)];
                        if (stolen != null)
                        {
                            var clonedCopy = GameManager.Instance != null ? (GameManager.Instance.CloneCardById(stolen.id) ?? stolen) : stolen;
                            activePlayer.AddCardToHandWithBurnLimit(clonedCopy);
                            activePlayer.discountedCardIds[clonedCopy.id] = (activePlayer.discountedCardIds.TryGetValue(clonedCopy.id, out int cc) ? cc : 0) + 1;
                        }
                    }
                    if (cov.self_mana_tax_if_lt2 > 0 && activePlayer.slots != null)
                    {
                        int occ = CountAliveBoardMonsters(activePlayer);
                        if (occ < 2) activePlayer.currentMana = Mathf.Max(0, activePlayer.currentMana - cov.self_mana_tax_if_lt2);
                    }
                    if (cov.rew_token_turn > 0)
                    {
                        for (int ti = 0; ti < cov.rew_token_turn; ti++)
                        {
                            var spawned = SpawnRealCatalogMonster(activePlayer, otherPlayer, cov.spawn_id, haste: cov.rew_haste,
                                fallbackAtk: 4, fallbackDef: 5, fallbackName: "Covenant Spawn", fallbackTribe: "Insects");
                            if (spawned == null) break;
                        }
                    }
                }
            }

            // V4.3 World Covenants: Mana Bank & Graveyard Death Mana carry-over + Escalating Blood Clock
            if (activePlayer.covManaBankNext > 0)
            {
                activePlayer.currentMana += activePlayer.covManaBankNext;
                activePlayer.covManaBankNext = 0;
            }
            if (activePlayer.slots != null && otherPlayer != null)
            {
                foreach (var slSpy in activePlayer.slots)
                    if (slSpy != null && slSpy.IsOccupied && slSpy.currentMonster != null && slSpy.currentMonster.IsAlive && slSpy.currentMonster.manaSiphonSpy && activePlayer.currentMana > 0)
                    {
                        activePlayer.currentMana--;
                        otherPlayer.covManaBankNext++;
                    }
            }
            if (activePlayer.covDeathManaNext > 0)
            {
                activePlayer.currentMana += activePlayer.covDeathManaNext;
                activePlayer.covDeathManaNext = 0;
            }
            // V4.3 Symmetric World & Opponent Start-of-Turn Covenant Laws (run for BOTH players!)
            int worldHpTurn = GetWorldCovenantSum(c => c.both_hp_turn);
            int worldHpEsc = GetWorldCovenantSum(c => c.both_hp_escalate_step);
            if (worldHpEsc > 0) worldHpTurn += worldHpEsc * Mathf.Max(1, fullRound);
            if (worldHpTurn > 0)
            {
                activePlayer.TakeLeaderDamage(worldHpTurn);
                if (!activePlayer.IsAlive) return;
            }
            if (otherPlayer != null && IsCovenantActiveForPlayer(otherPlayer))
            {
                var oppCovSt = GetCovenantOps(otherPlayer.activeCovenant);
                if (oppCovSt != null && oppCovSt.opp_hp_turn > 0)
                {
                    activePlayer.TakeLeaderDamage(oppCovSt.opp_hp_turn);
                    if (!activePlayer.IsAlive) return;
                }
            }
            int worldExtraDraw = GetWorldCovenantSum(c => c.both_extra_draw);
            if (worldExtraDraw > 0 && !IsExtraDrawBanned(activePlayer) && activePlayer.denyDrawSacTurns <= 0)
            {
                for (int di = 0; di < worldExtraDraw; di++)
                    activePlayer.DrawCard();
            }
        }

        /// <summary>
        /// V2 Constitution Rule #8: After Round 40, both Commanders automatically lose -100 HP per round (Sudden Death).
        /// </summary>
        public static void ApplyTurnEndV2Rules(PlayerState activePlayer, PlayerState otherPlayer, int currentTurn)
        {
            if (activePlayer != null)
            {
                // Covenant end-of-turn self-restrictions & rewards
                if (IsCovenantActiveForPlayer(activePlayer))
                {
                    var cov = GetCovenantOps(activePlayer.activeCovenant);
                    if (cov != null)
                    {
                        if (cov.ally_dmg_eot > 0 && activePlayer.slots != null)
                        {
                            foreach (var s in activePlayer.slots)
                            {
                                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                                var am = s.currentMonster;
                                am.TakeDamage(cov.ally_dmg_eot);
                                if (!am.IsAlive)
                                {
                                    HandleSpellMonsterDeath(activePlayer, otherPlayer, s);
                                }
                            }
                        }
                        if (cov.rew_enemy_face > 0 && otherPlayer != null) otherPlayer.TakeLeaderDamage(cov.rew_enemy_face);
                        if (cov.discard_hand_eot && activePlayer.hand != null && activePlayer.hand.Count > 0)
                        {
                            foreach (var c in activePlayer.hand)
                                if (c != null) activePlayer.graveyard.Add(c);
                            activePlayer.hand.Clear();
                            BattleUIManager.Instance?.LogCombatMessage($"📜 Covenant [{activePlayer.activeCovenant.name}] discarded remaining hand at end of turn!");
                        }
                    }
                }

                // V4.3 Symmetric World End-of-Turn Covenant Laws (run for BOTH players!)
                int worldEotBoardDmg = GetWorldCovenantSum(c => c.both_eot_board_dmg);
                if (worldEotBoardDmg > 0)
                {
                    PlayerState[] bothEot = { activePlayer, otherPlayer };
                    for (int bi = 0; bi < bothEot.Length; bi++)
                    {
                        var plB = bothEot[bi];
                        var oppB = (bi == 0) ? otherPlayer : activePlayer;
                        if (plB == null || plB.slots == null) continue;
                        foreach (var sB in plB.slots)
                        {
                            if (sB == null || !sB.IsOccupied || sB.currentMonster == null || !sB.currentMonster.IsAlive) continue;
                            sB.currentMonster.TakeDamage(worldEotBoardDmg);
                            if (!sB.currentMonster.IsAlive) HandleSpellMonsterDeath(plB, oppB, sB);
                        }
                    }
                }
                if (activePlayer.IsAlive && activePlayer.hand != null && activePlayer.hand.Count >= 5)
                {
                    int handGe5Dmg = GetWorldCovenantSum(c => c.both_hand_ge5_dmg);
                    if (handGe5Dmg > 0)
                    {
                        activePlayer.TakeLeaderDamage(handGe5Dmg);
                        BattleUIManager.Instance?.LogCombatMessage($"🔥 Hoarder's Tax Covenant dealt {handGe5Dmg} Commander damage to [{activePlayer.playerName}]!");
                    }
                }
                activePlayer.deathManaTurnRem = 0;
                activePlayer.nextSkillDisc1t = 0;
                activePlayer.skillManaRefundRem = 0;
                if (activePlayer.slots != null)
                    foreach (var sNsc in activePlayer.slots)
                        if (sNsc != null && sNsc.IsOccupied && sNsc.currentMonster != null)
                            sNsc.currentMonster.nextSkillCost1 = false;
                if (activePlayer.IsAlive && activePlayer.currentMana > 0)
                {
                    int unspManaDmg = GetWorldCovenantSum(c => c.both_unspent_mana_dmg);
                    if (unspManaDmg > 0)
                    {
                        int totM = unspManaDmg * activePlayer.currentMana;
                        activePlayer.TakeLeaderDamage(totM);
                        BattleUIManager.Instance?.LogCombatMessage($"🔥 Unspent Mana Burn Covenant dealt {totM} Commander damage to [{activePlayer.playerName}]!");
                    }
                    if (activePlayer.manaBurnTurns > 0)
                    {
                        activePlayer.manaBurnTurns--;
                        if (activePlayer.manaBurnDmg > 0)
                        {
                            int mbBurnDmg = Mathf.Min(40, activePlayer.manaBurnDmg * activePlayer.currentMana);
                            activePlayer.TakeLeaderDamage(mbBurnDmg);
                            BattleUIManager.Instance?.LogCombatMessage($"🔥 [Mana Burn] dealt {mbBurnDmg} damage to [{activePlayer.playerName}] (capped at 40/turn)!");
                        }
                        if (activePlayer.manaBurnTurns <= 0) activePlayer.manaBurnDmg = 0;
                    }
                }
                else if (activePlayer.IsAlive && activePlayer.manaBurnTurns > 0)
                {
                    activePlayer.manaBurnTurns--;
                    if (activePlayer.manaBurnTurns <= 0) activePlayer.manaBurnDmg = 0;
                }
                // V4.3 Mana Bank, Tempo Rhythm, and Dual-Status Detonation
                int mbCap = GetWorldCovenantSum(c => c.both_mana_bank_cap);
                if (IsCovenantActiveForPlayer(activePlayer))
                {
                    var covMb = GetCovenantOps(activePlayer.activeCovenant);
                    if (covMb != null && covMb.cov_mana_bank_cap > 0) mbCap += covMb.cov_mana_bank_cap;
                }
                activePlayer.covManaBankNext = (mbCap > 0) ? Mathf.Min(mbCap, activePlayer.currentMana) : 0;
                if (activePlayer.IsAlive)
                {
                    if (activePlayer.cardsPlayedThisTurn == 0)
                    {
                        int idDmg = GetWorldCovenantSum(c => c.both_idle_dmg);
                        if (idDmg > 0)
                        {
                            activePlayer.TakeLeaderDamage(idDmg);
                            BattleUIManager.Instance?.LogCombatMessage($"🔥 Tempo Covenant dealt {idDmg} Commander damage for ending turn with 0 plays!");
                        }
                    }
                    else if (activePlayer.cardsPlayedThisTurn >= 3)
                    {
                        int a3Heal = GetWorldCovenantSum(c => c.both_active3_heal);
                        if (a3Heal > 0)
                        {
                            activePlayer.HealLeader(a3Heal, otherPlayer);
                            BattleUIManager.Instance?.LogCombatMessage($"✨ Tempo Covenant healed +{a3Heal} HP for playing 3+ cards!");
                        }
                    }
                }
                CheckDualStatusDetonationOnBoard(activePlayer, otherPlayer);
                if (otherPlayer != null) CheckDualStatusDetonationOnBoard(otherPlayer, activePlayer);

                // Return temporarily Mind-Controlled units at End of Turn (e.g., #335 Brief Hijack, #340 Puppet Strings, #350 Destiny Theft)
                if (activePlayer.slots != null)
                {
                    foreach (var s in activePlayer.slots)
                    {
                        if (s == null || !s.IsOccupied || s.currentMonster == null) continue;
                        var m = s.currentMonster;
                        if (m.ephemeralDieEot) { s.ClearSlot(); continue; }
                        if (m.tempCleave1t) m.tempCleave1t = false;
                        if (m.tempMcDoubleStrike && m.tempMindControlReturnOwner == null) { m.doubleStrike = false; m.tempMcDoubleStrike = false; }
                        var origOwner = m.tempMindControlReturnOwner;
                        if (origOwner == null) continue;
                        int origSlotIdx = m.tempMindControlReturnSlot;
                        m.tempMindControlReturnOwner = null;
                        m.tempMindControlReturnSlot = -1;
                        if (m.tempMcDoubleStrike) { m.doubleStrike = false; m.tempMcDoubleStrike = false; }
                        if (!m.IsAlive) continue;

                        s.ClearSlot();
                        BoardSlot returnSlot = null;
                        if (origOwner.slots != null && origSlotIdx >= 0 && origSlotIdx < origOwner.slots.Length &&
                            origOwner.slots[origSlotIdx] != null && !origOwner.slots[origSlotIdx].IsOccupied)
                        {
                            returnSlot = origOwner.slots[origSlotIdx];
                        }
                        if (returnSlot == null) returnSlot = FindEmptySlotRespectingCap(origOwner);

                        if (returnSlot != null)
                        {
                            returnSlot.PlaceMonster(m);
                            m.canAttack = !m.IsBarrier;
                        }
                        else if (m.data != null && m.data.id > 0)
                        {
                            origOwner.AddCardToHandWithBurnLimit(m.data);
                        }
                    }
                }
                // V2.8 End-of-Turn Evolving condition checks (#1476, #1473, #1478, #1481, #1491, #1492, #1499)
                if (activePlayer.IsAlive && (otherPlayer == null || otherPlayer.IsAlive))
                {
                    if (activePlayer.currentMana >= 2)
                        AdvanceBoardEvolution(activePlayer, otherPlayer, "unspent_mana_eot", 1);
                    AdvanceBoardEvolution(activePlayer, otherPlayer, "turns_survived", 1);
                    if (otherPlayer != null && activePlayer.currentHp < otherPlayer.currentHp)
                        AdvanceBoardEvolution(activePlayer, otherPlayer, "lower_hp_eot", 1);
                    if (CountAliveBoardMonsters(activePlayer) >= 4)
                        AdvanceBoardEvolution(activePlayer, otherPlayer, "wide_board_4_eot", 1);
                    if (activePlayer.hand != null && activePlayer.hand.Count <= 3)
                        AdvanceBoardEvolution(activePlayer, otherPlayer, "low_hand_3_eot", 1);
                    if (activePlayer.slots != null)
                    {
                        for (int sl = 0; sl < activePlayer.slots.Length; sl++)
                        {
                            var bs = activePlayer.slots[sl];
                            if (bs == null || !bs.IsOccupied || bs.currentMonster == null || !bs.currentMonster.IsAlive) continue;
                            var eu = bs.currentMonster;
                            // V4.2 Mythic Evolution Passives at End of Turn: unspent_mana_forge & burn_escalate_aura
                            if (eu.silencedTurns <= 0)
                            {
                                if ((eu.unspentManaAtk > 0 || eu.unspentManaDef > 0) && activePlayer.currentMana > 0)
                                {
                                    int unspent = Mathf.Min(4, activePlayer.currentMana);
                                    eu.ApplyPermBuff(unspent * eu.unspentManaAtk, unspent * eu.unspentManaDef);
                                }
                                if (eu.burnEscalateV > 0 && otherPlayer != null && otherPlayer.slots != null && !IsSelfDotsBanned(activePlayer))
                                {
                                    foreach (var osb in otherPlayer.slots)
                                    {
                                        if (osb != null && osb.IsOccupied && osb.currentMonster != null && osb.currentMonster.IsAlive &&
                                            osb.currentMonster.burnDmg > 0 && !osb.currentMonster.statusImmune)
                                        {
                                            osb.currentMonster.burnDmg = Mathf.Min(30, osb.currentMonster.burnDmg + eu.burnEscalateV);
                                        }
                                    }
                                }
                            }
                            if (!eu.isEvolving) continue;
                            if (eu.evoCond == "opp_lane_end_turn" && otherPlayer != null && otherPlayer.slots != null && sl < otherPlayer.slots.Length)
                            {
                                var os = otherPlayer.slots[sl];
                                if (os != null && os.IsOccupied && os.currentMonster != null && os.currentMonster.IsAlive && os.currentMonster.spyParasiteDmg <= 0)
                                    AdvanceEvolution(activePlayer, otherPlayer, eu, "opp_lane_end_turn", 1);
                            }
                            else if (eu.evoCond == "full_def_eot")
                            {
                                if (eu.currentDef >= eu.baseDef)
                                    AdvanceEvolution(activePlayer, otherPlayer, eu, "full_def_eot", 1);
                            }
                        }
                    }
                    // V4.5 Dual-Passive Leader System — Turn End
                    if (IsLeaderActiveForPlayer(activePlayer) && activePlayer.slots != null)
                    {
                        var lopsE = GetLeaderOps(activePlayer.activeLeader);
                        if (lopsE != null)
                        {
                            if (lopsE.tribe_passive != null && lopsE.tribe_passive.kind == "turn_end_heal_all_tribe_def")
                            {
                                int hvE = lopsE.tribe_passive.v1 > 0 ? lopsE.tribe_passive.v1 : 3;
                                foreach (var sl in activePlayer.slots)
                                {
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                        DoesUnitMatchOwnerLeader(sl.currentMonster, activePlayer))
                                    {
                                        sl.currentMonster.HealDefense(hvE);
                                    }
                                }
                            }
                            else if (lopsE.tribe_passive != null && lopsE.tribe_passive.kind == "turn_end_ping_leader_if_tribe" &&
                                     HasMatchingTribeAlly(activePlayer))
                            {
                                otherPlayer?.TakeLeaderDamage(lopsE.tribe_passive.v1 > 0 ? lopsE.tribe_passive.v1 : 5);
                            }
                            else if (lopsE.tribe_passive != null && lopsE.tribe_passive.kind == "turn_end_ping_poison_bleed_enemies" &&
                                     HasMatchingTribeAlly(activePlayer) && otherPlayer != null && otherPlayer.slots != null)
                            {
                                int pvE = lopsE.tribe_passive.v1 > 0 ? lopsE.tribe_passive.v1 : 3;
                                foreach (var sl in otherPlayer.slots)
                                {
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                        !sl.currentMonster.IsSpy && (sl.currentMonster.poisonDmg > 0 || sl.currentMonster.bleedDmg > 0))
                                    {
                                        sl.currentMonster.TakeDamage(pvE);
                                        if (!sl.currentMonster.IsAlive)
                                            CombatSystem.Instance?.HandleMonsterDeath(otherPlayer, activePlayer, sl.slotIndex, sl.currentMonster, null);
                                    }
                                }
                            }
                            if (lopsE.sf_passive != null && lopsE.sf_passive.kind == "sf_turn_end_full_def_perm_atk")
                            {
                                int avE = lopsE.sf_passive.v1 > 0 ? lopsE.sf_passive.v1 : 2;
                                foreach (var sl in activePlayer.slots)
                                {
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive &&
                                        DoesUnitMatchOwnerSubFaction(sl.currentMonster, activePlayer) &&
                                        sl.currentMonster.currentDef >= sl.currentMonster.baseDef)
                                    {
                                        sl.currentMonster.ApplyPermBuff(avE, 0);
                                    }
                                }
                            }
                            else if (lopsE.sf_passive != null && lopsE.sf_passive.kind == "sf_turn_end_weakest_ally_perm_def")
                            {
                                bool hasSfE = false;
                                MonsterInstance weakE = null;
                                foreach (var sl in activePlayer.slots)
                                {
                                    if (sl == null || !sl.IsOccupied || sl.currentMonster == null || !sl.currentMonster.IsAlive) continue;
                                    if (DoesUnitMatchOwnerSubFaction(sl.currentMonster, activePlayer)) hasSfE = true;
                                    if (weakE == null || sl.currentMonster.currentDef < weakE.currentDef) weakE = sl.currentMonster;
                                }
                                if (hasSfE && weakE != null)
                                    weakE.AddBonusDef(lopsE.sf_passive.v1 > 0 ? lopsE.sf_passive.v1 : 3);
                            }
                            else if (lopsE.sf_passive != null && lopsE.sf_passive.kind == "sf_turn_end_swarm4_allies_perm_def" &&
                                     CountAliveBoardMonsters(activePlayer) >= 4)
                            {
                                bool hasSf4 = false;
                                foreach (var sl in activePlayer.slots)
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, activePlayer))
                                        { hasSf4 = true; break; }
                                if (hasSf4)
                                {
                                    int dfSw = lopsE.sf_passive.v1 > 0 ? lopsE.sf_passive.v1 : 2;
                                    foreach (var sl in activePlayer.slots)
                                        if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive)
                                            sl.currentMonster.AddBonusDef(dfSw);
                                }
                            }
                            else if (lopsE.sf_passive != null && lopsE.sf_passive.kind == "sf_turn_end_after_spell_perm_def" &&
                                     activePlayer.spellsPlayedThisTurn > 0)
                            {
                                int dfAs = lopsE.sf_passive.v1 > 0 ? lopsE.sf_passive.v1 : 3;
                                foreach (var sl in activePlayer.slots)
                                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, activePlayer))
                                        sl.currentMonster.AddBonusDef(dfAs);
                            }
                        }
                    }

                    // V4.2 Hidden Stance End-of-Opponent-Turn triggers (HS-06B, HS-13A/B, HS-15B, HS-18A/B, HS-20B)
                    if (otherPlayer != null)
                    {
                        TryTriggerHiddenStances(otherPlayer, activePlayer, "opp_end_turn", unspentMana: activePlayer.currentMana);
                    }
                }

                // V4.3 Reform #12 (Turn vs Full Round Rule):
                // Timed enemy debuffs tick down ONLY at the END of the affected unit's owner's turn (100% Python parity!)
                if (activePlayer.slots != null)
                {
                    foreach (var bs in activePlayer.slots)
                    {
                        if (bs == null || !bs.IsOccupied || bs.currentMonster == null || !bs.currentMonster.IsAlive) continue;
                        var dm = bs.currentMonster;
                        if (dm.frozenTurns > 0)
                        {
                            int fDec = dm.HasPassiveSubstr("Freeze Resistance") != null ? 2 : 1;
                            dm.frozenTurns = Mathf.Max(0, dm.frozenTurns - fDec);
                        }
                        if (dm.silencedTurns > 0) dm.silencedTurns--;
                        if (dm.rootedTurns > 0) dm.rootedTurns--;
                        if (dm.weakenedTurns > 0) dm.weakenedTurns--;
                        dm.weakenedAtkFlat = 0;
                        if (dm.disarmTurns > 0) dm.disarmTurns--;
                        if (dm.skillLockedTurns > 0) dm.skillLockedTurns--;
                        if (dm.sharedPainTurns > 0) dm.sharedPainTurns--;
                        if (dm.atkHalvedTurns > 0) dm.atkHalvedTurns--;
                        if (dm.sleepTurns > 0) dm.sleepTurns--;
                        if (dm.antiHealTurns > 0) dm.antiHealTurns--;
                        if (dm.blindTurns > 0) dm.blindTurns--;
                        if (dm.berserkTurns > 0) dm.berserkTurns--;
                        dm.atkOverride1t = -1;
                    }
                }
                if (activePlayer.leaderAntiHealTurns > 0) activePlayer.leaderAntiHealTurns--;
            }

            // Round 41+ Sudden Death Penalty (-100 HP to BOTH Commanders ONCE per completed full round — 100% Python parity!)
            // Disabled in Simulator Mode so card testing can run indefinitely without Round 40+ shock.
            // Note: Unity `currentTurn` increments on every half-turn (1,2 = Round 1; 79,80 = Round 40).
            bool isSimMode = GameManager.Instance != null && GameManager.Instance.isSimulatorMode;
            if (!isSimMode && currentTurn >= 80 && (currentTurn % 2 == 0) && activePlayer != null && otherPlayer != null)
            {
                int nextRound = (currentTurn / 2) + 1;
                BattleUIManager.Instance?.LogCombatMessage($"⏳ [Sudden Death • Round {nextRound} > 40] Both Commanders suffer -100 HP Overtime Penalty!");
                activePlayer.TakeLeaderDamage(100);
                otherPlayer.TakeLeaderDamage(100);
            }
        }

        private static void ApplySpellFxOnUnit(MonsterInstance m, V2OpItem op, PlayerState caster = null)
        {
            if (m == null || op == null || m.statusImmune) return;
            bool blockDots = IsSelfDotsBanned(caster);
            int dur = Mathf.Max(1, op.dur);
            if (caster != null && IsLeaderActiveForPlayer(caster) && HasMatchingTribeAlly(caster))
            {
                var lopsScc = GetLeaderOps(caster.activeLeader);
                if (lopsScc != null && lopsScc.tribe_passive != null && lopsScc.tribe_passive.kind == "tribe_spell_cc_dur_plus_1" &&
                    (op.fx == "freeze" || op.fx == "silence" || op.fx == "root" || op.fx == "sleep" || op.fx == "anti_heal" || op.fx == "blind" || op.root || op.silence))
                    dur += (lopsScc.tribe_passive.v1 > 0 ? lopsScc.tribe_passive.v1 : 1);
            }
            bool barrierSilenceImm = m.IsBarrier && CommanderSpiritEffects.TryResolveOwner(m, out PlayerState mOwnSil, out _, out _) && IsUnitBarrierSilenceImmune(mOwnSil, m);
            if (!string.IsNullOrEmpty(op.fx))
            {
                switch (op.fx)
                {
                    case "burn": if (!blockDots) { m.burnDmg = 6; m.burnTurns = Mathf.Max(m.burnTurns, dur > 0 ? dur : 2); } break;
                    case "poison": if (!blockDots && m.HasPassiveSubstr("Immunity to Poison") == null) m.poisonDmg = 3; break;
                    case "bleed": if (!blockDots && !m.IsBarrier) { m.bleedDmg = 5; m.bleedTurns = Mathf.Max(m.bleedTurns, dur > 0 ? dur : 3); } break;
                    case "contagion": if (!blockDots && !m.IsBarrier && m.contagionTurns <= 0) m.contagionTurns = 4; break;
                    case "weaken": m.weakenedAtkFlat += Mathf.Max(1, op.v2); m.weakenedTurns = 1; break;
                    case "freeze": if (m.HasPassiveSubstr("Immunity to Ice") == null) m.frozenTurns = Mathf.Max(m.frozenTurns, dur); break;
                    case "silence": if (!barrierSilenceImm) m.silencedTurns = Mathf.Max(m.silencedTurns, dur); break;
                    case "root": m.rootedTurns = Mathf.Max(m.rootedTurns, dur); break;
                    case "sleep": m.sleepTurns = Mathf.Max(m.sleepTurns, dur); m.canAttack = false; break;
                    case "anti_heal": m.antiHealTurns = Mathf.Max(m.antiHealTurns, dur); break;
                    case "blind": m.blindTurns = Mathf.Max(m.blindTurns, dur); break;
                    case "berserk": m.berserkTurns = Mathf.Max(m.berserkTurns, dur); break;
                }
            }
            if (op.weaken > 0) { m.weakenedAtkFlat += op.weaken; m.weakenedTurns = 1; }
            if (op.bleed > 0 && !blockDots && !m.IsBarrier) { m.bleedDmg = 5; m.bleedTurns = Mathf.Max(m.bleedTurns, dur > 0 ? dur : 3); }
            if (op.root) m.rootedTurns = Mathf.Max(m.rootedTurns, dur);
            if (op.silence && !barrierSilenceImm) m.silencedTurns = Mathf.Max(m.silencedTurns, dur);
        }

        private static BoardSlot PickEnemySlot(PlayerState opp, int preferredIdx, bool strict = false, bool skipSpellImmune = false)
        {
            if (opp == null || opp.slots == null) return null;
            if (preferredIdx >= 0)
            {
                if (preferredIdx < opp.slots.Length &&
                    opp.slots[preferredIdx] != null && opp.slots[preferredIdx].IsOccupied &&
                    opp.slots[preferredIdx].currentMonster != null && opp.slots[preferredIdx].currentMonster.IsAlive &&
                    !opp.slots[preferredIdx].currentMonster.IsStealthed &&
                    (!skipSpellImmune || !UnitHasPassiveKind(opp.slots[preferredIdx].currentMonster, "spell_immune")))
                {
                    return opp.slots[preferredIdx];
                }
                if (strict) return null;
            }
            BoardSlot best = null;
            int bestAtk = -1;
            foreach (var s in opp.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsStealthed &&
                    (!skipSpellImmune || !UnitHasPassiveKind(s.currentMonster, "spell_immune")))
                {
                    if (s.currentMonster.baseAtk > bestAtk)
                    {
                        bestAtk = s.currentMonster.baseAtk;
                        best = s;
                    }
                }
            }
            return best;
        }

        private static BoardSlot PickAllySlot(PlayerState ally, int preferredIdx, bool strict = false)
        {
            if (ally == null || ally.slots == null) return null;
            if (preferredIdx >= 0)
            {
                if (preferredIdx < ally.slots.Length &&
                    ally.slots[preferredIdx] != null && ally.slots[preferredIdx].IsOccupied &&
                    ally.slots[preferredIdx].currentMonster != null && ally.slots[preferredIdx].currentMonster.IsAlive)
                {
                    return ally.slots[preferredIdx];
                }
                if (strict) return null;
            }
            foreach (var s in ally.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                    return s;
            }
            return null;
        }

        private static BoardSlot PickBestEnemySlotByCost(PlayerState opp, int maxCost, int preferredIdx = -1, bool strict = false, bool skipSpellImmune = false)
        {
            if (opp == null || opp.slots == null) return null;
            if (preferredIdx >= 0)
            {
                if (preferredIdx < opp.slots.Length &&
                    opp.slots[preferredIdx] != null && opp.slots[preferredIdx].IsOccupied &&
                    opp.slots[preferredIdx].currentMonster != null && opp.slots[preferredIdx].currentMonster.IsAlive &&
                    !opp.slots[preferredIdx].currentMonster.IsStealthed &&
                    (!skipSpellImmune || !UnitHasPassiveKind(opp.slots[preferredIdx].currentMonster, "spell_immune")) &&
                    (opp.slots[preferredIdx].currentMonster.data == null || opp.slots[preferredIdx].currentMonster.data.cost <= maxCost))
                {
                    return opp.slots[preferredIdx];
                }
                if (strict) return null;
            }
            BoardSlot best = null;
            int bestScore = -1;
            foreach (var s in opp.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && !s.currentMonster.IsStealthed &&
                    (!skipSpellImmune || !UnitHasPassiveKind(s.currentMonster, "spell_immune")))
                {
                    if (s.currentMonster.data != null && s.currentMonster.data.cost > maxCost) continue;
                    int sc = s.currentMonster.baseAtk + s.currentMonster.currentDef;
                    if (sc > bestScore)
                    {
                        bestScore = sc;
                        best = s;
                    }
                }
            }
            return best;
        }

        private static bool IsSpellInterceptableByDefender(V2OpItem op)
        {
            if (op == null || string.IsNullOrEmpty(op.kind)) return false;
            switch (op.kind)
            {
                case "heal_leader":
                case "heal_ally":
                case "blood_to_ally_def":
                case "heal_all_allies":
                case "cleanse_all":
                case "heal_most_injured_pct":
                case "grant_ability_ward":
                case "grant_leech_25":
                case "heal_leader_per_ally":
                case "leader_sanctuary_1r":
                case "cleanse_antiheal_heal_leader":
                case "time_rewind_single":
                case "equalize_allies_def":
                case "heal_all_and_leader":
                case "cleanse_all_heal_cleansed":
                case "heal_leader_half_deficit":
                case "grant_blood_siphon_50":
                case "heal_ally_strike_strongest_2x":
                case "heal_all_allies_pct":
                case "martyr_shield":
                case "elixir_immortality":
                case "full_heal_cleanse_all_allies":
                case "sanctuary_all_allies_1r":
                case "heal_leader_top2_allies_def":
                case "sacred_balance_heal_75":
                case "heal_leader_missing_pct":
                case "grant_haste_1":
                case "pain_to_atk_buff_1":
                case "supernova_allies_atk_haste":
                case "grant_on_hit_poison":
                case "grant_on_hit_bleed_double_strike":
                case "buff_ally_def_7":
                case "grant_taunt_perm":
                case "grant_reflect_50_perm":
                case "fortify_barriers_taunts_5":
                case "grant_armor_reduce_3_perm":
                case "fortify_center_allies_4":
                case "leader_face_recoil_50_1r":
                case "summon_real_barrier_t2":
                case "grant_spell_immune_perm":
                case "grant_undying_1r":
                case "cursed_mirror":
                case "delayed_vengeance":
                case "phalanx_def5_center_taunt":
                case "grant_damage_cap_armor_8":
                case "grant_spell_intercept_perm":
                case "summon_real_barrier_t4":
                case "copy_highest_def_to_ally":
                case "justice_mirror":
                case "all_allies_armor4_cleanse":
                case "barrier_sum_aoe_40":
                case "all_allies_half_dmg_1r":
                case "double_ally_def_taunt":
                case "summon_two_real_barriers_t3":
                case "siphon_enemy_atk_to_ally_def":
                case "total_board_def_aoe_face_50":
                case "copy_enemy_deck_card":
                case "grant_stealth_1r":
                case "grant_evasion_1r":
                case "thief_recall_ally_disc1":
                case "copy_last_enemy_spell":
                case "phantom_copy_ally_50":
                case "copy_strongest_enemy_grave":
                case "power_mirror_enemy_max_atk":
                case "steal_highest_tier_enemy_deck":
                case "swap_ally_atk_with_strongest_enemy":
                case "all_allies_stealth_evasion_1r":
                case "mirage_army_two_phantoms_t4":
                case "copy_two_enemy_hand_spells":
                case "clone_ally_full_token":
                case "clone_ally_two_full_haste":
                case "summon_deck_monster_t1":
                case "pack_howl_all_atk_2":
                case "swift_deck_clone_t1_ephemeral":
                case "pack_solidarity_per_ally":
                case "swarm_spark_mana_2_if_3":
                case "tutor_deck_monster_t1":
                case "tactical_harvest_sac_draw_2":
                case "burst_spawn_clone_ally_t2":
                case "summon_deck_monster_t2":
                case "stampede_all_haste_atk_1":
                case "tutor_two_deck_monsters_t12":
                case "fission_sac_summon_two_t1_deck":
                case "flank_ambush_atk4_cleave_1t":
                case "summon_two_deck_monsters_t1":
                case "pack_roar_all_3_3":
                case "swarm_refill_draw_per_empty":
                case "feed_the_queen_sac_transfer":
                case "hive_invasion_all_cleave_1t":
                case "alpha_rampage_atk5_dbl_1t":
                case "summon_two_deck_monsters_t2":
                case "empire_swarm_all_plus_per_ally":
                case "summon_three_deck_monsters_t12":
                case "apex_stampede_all_5_3_haste":
                case "hive_evolution_sac_weakest_summon_top_deck":
                case "omni_swarm_tutor_3_disc1":
                case "overwhelming_numbers_all_atk3_dbl":
                case "arcane_salvage_last_spell":
                case "monster_extraction_grave_t3":
                case "revive_grave_monster_t1":
                case "soul_bargain_sac_mana_2":
                case "entomb_top_deck_monster":
                case "grave_whisper_legacy_3_3":
                case "vengeful_curse_10_on_kill":
                case "death_mana_aura_1t_cap3":
                case "revive_grave_best_t2":
                case "bloodrush_pact_hp15_atk5_haste":
                case "wraith_surge_temp_grave_t3":
                case "call_fallen_top_grave_to_hand":
                case "revive_grave_best_t3_buff2":
                case "grave_hoard_two_monsters_t4":
                case "fate_link_ally_opposing":
                case "return_two_grave_spells":
                case "demonic_pact_hp30_revive_t5_haste":
                case "rebirth_scroll_self_revive_1x":
                case "revive_two_grave_monsters_t2":
                case "corpse_theft_revive_enemy_t5":
                case "titan_reanimation_any_grave":
                case "mass_unearth_two_best_t4":
                case "tactical_shift_open_lane":
                case "quick_charge_next_skill_disc2":
                case "clear_mind_unsilence_buff3":
                case "tactical_edge_skill_ally_3_3":
                case "double_skill_burst_1_ally":
                case "tutor_active_skill_monster":
                case "skill_power_aura_1t_4":
                case "tempest_strike_skill_ally_atk2_dbl":
                case "tutor_two_active_skill_monsters":
                case "rank_synergy_if_skill_used_3_3":
                case "skill_recharge_reset_and_cost1":
                case "field_conductor_two_double_skill":
                case "tactical_battery_skill_refund_cap4":
                case "twin_formation_skill_allies_4_2":
                case "formation_bypass_atk3_1t":
                case "tactical_draft_all_skills_disc2_1t":
                case "masters_aegis_skill_allies_ward_def4":
                case "grand_skill_surge_power_8_1t":
                case "twin_battle_tempo_dbl_strike_skill":
                case "full_arsenal_free_skills_1t":
                case "apex_maestro_summon_deck_skill_t3":
                case "tactical_battery_instant_mana_per_skill_ally":
                case "arena_symphony_reset_all_mana2":
                case "grand_double_tempo_all_skills":
                case "golden_formation_5_5_roles":
                case "mastery_of_war_summon_two_skill_t4":
                case "arcane_skill_amp_t7_6_6_reset_mana4":
                case "aether_surge_mana2_if_spell":
                case "tutor_first_spell_deck":
                case "discount_one_hand_spell_1":
                case "quick_conversion_discard_top_draw_2":
                case "mana_recycler_buff_1_per_spell":
                case "arcane_mulligan_hand":
                case "tutor_two_spells_deck":
                case "aether_spring_perm_mana_1":
                case "discount_all_hand_spells_1":
                case "copy_cheapest_hand_spell_t3":
                case "deep_insight_draw_3":
                case "power_battery_perm1_temp2":
                case "arcane_echo_copy_last_own_spell_1m":
                case "ancient_mana_flood_perm_2":
                case "magic_torrent_refill_mana":
                case "eternal_radiance_t7":
                case "buff_ally":
                case "aoe_ally":
                case "pure_draw":
                case "temp_mana":
                case "perm_mana":
                case "revive_board":
                case "grave_to_hand":
                case "spawn_tokens":
                case "echo_next_spell":
                case "time_rewind":
                case "boost_skills":
                case "grant_double_strike":
                case "double_skill_1t":
                case "trigger_lb":
                case "swap_lanes":
                case "stat_flip":
                    return false;
                case "recall_spell":
                    return op.enemy;
                case "clone_board":
                    return op.from_enemy;
                default:
                    return true;
            }
        }

        public static int ModifyUnitIncomingDamageCovenant(MonsterInstance u, int damage)
        {
            if (u == null || damage <= 0 || GameManager.Instance == null) return damage;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out PlayerState uOwner, out _, out _)) return damage;
            if (!IsCovenantActiveForPlayer(uOwner)) return damage;
            var cov = GetCovenantOps(uOwner.activeCovenant);
            if (cov == null) return damage;
            if (cov.cov_lone_colossus_taunt_2x_cap15_ref50)
                damage = Mathf.Min(damage, 15);
            if (cov.self_vuln_50_le2_board > 0 && CountAliveBoardMonsters(uOwner) <= 2)
                damage += Mathf.Max(1, StrictRoundPct(damage, cov.self_vuln_50_le2_board));
            if (!u.IsBarrier && damage >= 2 && cov.cov_split_dmg_with_barrier_50 && uOwner.slots != null)
            {
                MonsterInstance bestB = null;
                foreach (var sl in uOwner.slots)
                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && sl.currentMonster.IsBarrier)
                        if (bestB == null || sl.currentMonster.currentDef > bestB.currentDef) bestB = sl.currentMonster;
                if (bestB != null)
                {
                    int half = damage / 2;
                    damage -= half;
                    bestB.currentDef = Mathf.Max(0, bestB.currentDef - half);
                }
            }
            return damage;
        }

        public static bool IsUnitHealBlockedByEnemyCovenant(MonsterInstance u)
        {
            if (u == null || GameManager.Instance == null) return false;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out _, out PlayerState uOpp, out _)) return false;
            if (uOpp == null || !IsCovenantActiveForPlayer(uOpp)) return false;
            var ocov = GetCovenantOps(uOpp.activeCovenant);
            return ocov != null && ocov.cov_dot_blocks_enemy_heal;
        }

        public static bool ShouldExecuteDotUnitByEnemyCovenant(MonsterInstance u)
        {
            if (u == null || GameManager.Instance == null) return false;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out _, out PlayerState uOpp, out _)) return false;
            if (uOpp == null || !IsCovenantActiveForPlayer(uOpp)) return false;
            var ocov = GetCovenantOps(uOpp.activeCovenant);
            if (ocov != null && ocov.cov_dot_exec_below_35 > 0 && u.baseDef > 0)
                return (u.currentDef * 100) <= (u.baseDef * ocov.cov_dot_exec_below_35);
            return false;
        }

        public static bool HasUnitCovenantFirstLethalSave(MonsterInstance u)
        {
            if (u == null || GameManager.Instance == null) return false;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out PlayerState uOwner, out _, out _)) return false;
            if (!IsCovenantActiveForPlayer(uOwner)) return false;
            var cov = GetCovenantOps(uOwner.activeCovenant);
            return cov != null && cov.cov_first_lethal_survive_1def;
        }

        public static bool IsUnitCovenantDoubleHeal(MonsterInstance u)
        {
            if (u == null || GameManager.Instance == null) return false;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out PlayerState uOwner, out _, out _)) return false;
            if (!IsCovenantActiveForPlayer(uOwner)) return false;
            var cov = GetCovenantOps(uOwner.activeCovenant);
            return cov != null && cov.cov_double_all_healing;
        }

        public static void OnUnitHealedCovenant(MonsterInstance u, int healed, int excess)
        {
            if (u == null || GameManager.Instance == null) return;
            if (!CommanderSpiritEffects.TryResolveOwner(u, out PlayerState uOwner, out PlayerState uOpp, out _)) return;
            if (!IsCovenantActiveForPlayer(uOwner)) return;
            var cov = GetCovenantOps(uOwner.activeCovenant);
            if (cov == null) return;
            if (excess > 0 && cov.cov_overheal_to_opp_leader && uOpp != null)
                uOpp.TakeLeaderDamage(excess);
            if (healed > 0 && cov.cov_unit_heal_mirrors_leader)
                uOwner.HealLeader(healed, uOpp);
        }

        public static void OnCommanderHealedCovenant(PlayerState owner, PlayerState opp, int gained, int overheal)
        {
            if (owner == null || opp == null || !IsCovenantActiveForPlayer(owner)) return;
            var cov = GetCovenantOps(owner.activeCovenant);
            if (cov == null) return;
            if (overheal > 0 && cov.cov_overheal_to_opp_leader)
                opp.TakeLeaderDamage(overheal);
            if (gained > 0 && cov.cov_leader_heal_dmg_opp_100)
                opp.TakeLeaderDamage(gained);
        }

        public static void OnGraveyardRecovered(PlayerState owner)
        {
            if (owner == null || !IsLeaderActiveForPlayer(owner) || owner.slots == null) return;
            int curR = GetCurrentFullRound();
            if (owner.leaderSfGraveRecDrawTurn == curR) return;
            var lops = GetLeaderOps(owner.activeLeader);
            if (lops != null && lops.sf_passive != null && lops.sf_passive.kind == "sf_on_grave_recover_draw_once")
            {
                if (IsExtraDrawBanned(owner) || owner.denyDrawSacTurns > 0) return;
                foreach (var sl in owner.slots)
                {
                    if (sl != null && sl.IsOccupied && sl.currentMonster != null && sl.currentMonster.IsAlive && DoesUnitMatchOwnerSubFaction(sl.currentMonster, owner))
                    {
                        owner.leaderSfGraveRecDrawTurn = curR;
                        owner.DrawCard();
                        break;
                    }
                }
            }
        }

        public static void OnMonsterRevivedFromGrave(PlayerState owner, MonsterInstance u)
        {
            if (owner == null || u == null) return;
            if (IsLeaderActiveForPlayer(owner))
            {
                var lops = GetLeaderOps(owner.activeLeader);
                if (lops != null && lops.tribe_passive != null && lops.tribe_passive.kind == "tribe_revived_perm_atk_def" &&
                    DoesUnitMatchOwnerLeader(u, owner))
                {
                    u.ApplyPermBuff(lops.tribe_passive.v1 > 0 ? lops.tribe_passive.v1 : 3, lops.tribe_passive.v2 > 0 ? lops.tribe_passive.v2 : 3);
                }
                OnGraveyardRecovered(owner);
            }
            if (IsCovenantActiveForPlayer(owner))
            {
                var covRv = GetCovenantOps(owner.activeCovenant);
                if (covRv != null)
                {
                    if (covRv.cov_revived_units_gain_haste && !u.IsBarrier)
                    {
                        u.hasHaste = true;
                        u.canAttack = true;
                    }
                    if (covRv.cov_lich_king_fill_revive_50pct_boost)
                    {
                        u.ApplyPermBuff(StrictRoundPct(u.OrigBaseAtk, 50), StrictRoundPct(u.OrigBaseDef, 50));
                    }
                    if (covRv.self_hp_on_revive > 0)
                    {
                        owner.TakeLeaderDamage(covRv.self_hp_on_revive);
                    }
                }
            }
        }

        public static MonsterInstance SpawnVanillaCatalogTier1(PlayerState owner, PlayerState opponent, string tribe, int subFactionId = 0)
        {
            if (owner == null || GameManager.Instance == null || GameManager.Instance.allMonsters == null) return null;
            var pool = new List<MonsterData>();
            foreach (var c in GameManager.Instance.allMonsters)
            {
                if (c == null || c.is_barrier || c.is_evolving || c.cost < 1 || c.cost > 2) continue;
                if (!string.Equals(c.tribe, tribe, StringComparison.OrdinalIgnoreCase)) continue;
                if (subFactionId > 0 && c.visualFamilyId != subFactionId) continue;
                pool.Add(c);
            }
            if (pool.Count == 0 && subFactionId > 0)
            {
                foreach (var c in GameManager.Instance.allMonsters)
                    if (c != null && !c.is_barrier && !c.is_evolving && c.cost >= 1 && c.cost <= 2 &&
                        string.Equals(c.tribe, tribe, StringComparison.OrdinalIgnoreCase))
                        pool.Add(c);
            }
            if (pool.Count == 0) return null;
            var pick = pool[UnityEngine.Random.Range(0, pool.Count)];
            var inst = SpawnRealCatalogMonster(owner, opponent, pick.id, haste: false,
                fallbackAtk: pick.atk, fallbackDef: pick.def, fallbackName: pick.name, fallbackTribe: pick.tribe ?? tribe, overrideStats: false);
            if (inst != null)
            {
                inst.isSummonedSpawn = true;
            }
            return inst;
        }

        public static MonsterInstance SpawnRealCatalogMonster(
            PlayerState owner,
            PlayerState opponent,
            int spawnId,
            bool haste = false,
            int fallbackAtk = 4,
            int fallbackDef = 5,
            string fallbackName = "Summoned Unit",
            string fallbackTribe = "Insects",
            bool overrideStats = false,
            BoardSlot forcedSlot = null,
            bool keepAbilities = false)
        {
            if (owner == null) return null;
            var emp = forcedSlot ?? FindEmptySlotRespectingCap(owner);
            if (emp == null) return null;
            int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;

            CardData cardData = null;
            if (spawnId > 0 && GameManager.Instance != null)
            {
                cardData = GameManager.Instance.CloneCardById(spawnId);
            }
            if (cardData == null)
            {
                cardData = new CardData
                {
                    id = 0,
                    name = fallbackName,
                    cardType = CardType.Monster,
                    card_type = "monster",
                    element = "None",
                    tribe = fallbackTribe,
                    cost = 1,
                    atk = Mathf.Max(0, fallbackAtk),
                    def = Mathf.Max(1, fallbackDef)
                };
            }
            else if (overrideStats)
            {
                cardData.atk = cardData.is_barrier ? 0 : Mathf.Max(0, fallbackAtk);
                cardData.def = Mathf.Max(1, fallbackDef);
                if (!keepAbilities)
                {
                    cardData.passives = new List<string>();
                    cardData.active_skills = new List<string>();
                    cardData.passives_text = "None";
                    cardData.active_skill = "None";
                    cardData.v2_ops_json = "";
                }
            }

            var inst = new MonsterInstance(cardData, turn)
            {
                isSummonedSpawn = true
            };
            if (haste && !inst.IsBarrier)
            {
                inst.canAttack = true;
                inst.hasHaste = true;
            }
            emp.PlaceMonster(inst);
            if (!overrideStats)
            {
                ApplyV2OnMonsterSummoned(owner, opponent, emp.slotIndex, inst);
            }
            else if (inst.spyParasiteDmg <= 0)
            {
                AdvanceBoardEvolution(owner, opponent, "ally_summons", 1, exclude: inst);
            }
            return inst;
        }

        public static bool PlantRealSpyParasite(
            PlayerState caster,
            PlayerState target,
            int spawnId,
            int spyDef,
            int spyDmg,
            bool spyPoison,
            int targetSlotIdx = -1,
            bool strictExplicitTarget = false,
            string spyFx = "",
            string spyArtResource = "")
        {
            if (target == null || target.slots == null) return false;
            bool hasTargetSlot = targetSlotIdx >= 0 && targetSlotIdx < target.slots.Length && target.slots[targetSlotIdx] != null;
            BoardSlot spyEmpty = (hasTargetSlot && !target.slots[targetSlotIdx].IsOccupied && !target.IsSlotLocked(targetSlotIdx))
                ? target.slots[targetSlotIdx]
                : ((strictExplicitTarget && targetSlotIdx >= 0) ? null : FindFirstEmptySlot(target));
            if (spyEmpty == null) return false;

            string resolvedFx = string.IsNullOrEmpty(spyFx) ? (spyPoison ? "poison" : "none") : spyFx.Trim().ToLowerInvariant();
            bool resolvedPoison = spyPoison || resolvedFx == "poison";

            CardData spyCard = (spawnId > 0 && GameManager.Instance != null)
                ? GameManager.Instance.CloneCardById(spawnId)
                : null;
            if (spyCard == null)
            {
                bool isParasite = spyArtResource.Contains("parasite") || resolvedFx == "poison";
                spyCard = new CardData
                {
                    id = 0,
                    name = isParasite ? "Parasite Spy" : "Shadow Saboteur Spy",
                    cardType = CardType.Monster,
                    card_type = "monster",
                    element = isParasite ? "Nature" : "Dark",
                    tribe = isParasite ? "Insects" : "Neutral",
                    role = "Disruptor",
                    cost = 1
                };
            }
            else if (!spyCard.name.StartsWith("Shadow Spy"))
            {
                spyCard.name = $"Shadow Spy ({spyCard.name})";
            }

            string fxLabel = resolvedFx switch
            {
                "poison" => "+ Poison",
                "freeze" => "+ Freeze 1 adjacent enemy (1t)",
                "burn" => "+ Burn",
                "bleed" => "+ Bleed",
                "weaken" => "+ Weaken (-2 ATK)",
                _ => "(Pure Sabotage)"
            };

            spyCard.atk = 1;
            spyCard.def = Mathf.Max(5, spyDef);
            spyCard.is_barrier = false;
            spyCard.passives = new List<string>();
            spyCard.active_skills = new List<string>();
            spyCard.passives_text = "None";
            spyCard.active_skill = "None";
            spyCard.v2_ops_json = "";
            spyCard.description = $"Infiltrator Spy (1 ATK / {spyCard.def} DEF): Each turn deals {spyDmg} damage {fxLabel} to adjacent allies.";

            int turn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            var spyInst = new MonsterInstance(spyCard, turn)
            {
                spyParasiteDmg = Mathf.Max(2, spyDmg),
                spyParasitePoison = resolvedPoison,
                spyParasiteEffect = resolvedFx,
                spyArtResource = spyArtResource ?? "",
                isSummonedSpawn = true
            };
            spyEmpty.PlaceMonster(spyInst);
            return true;
        }

        public static void TryTriggerHydraSplit(PlayerState owner, PlayerState opponent, MonsterInstance unit)
        {
            if (owner == null || unit == null || !unit.IsAlive || unit.silencedTurns > 0 || unit.data == null) return;
            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            if (unit.hydraSplitTurn == curTurn) return;
            var mops = GetMonsterOps(unit);
            if (mops == null || mops.passives == null) return;
            foreach (var p in mops.passives)
            {
                if (p != null && p.kind == "hydra_split")
                {
                    int pct = p.pct > 0 ? p.pct : 50;
                    int ca = unit.IsBarrier ? 0 : Mathf.Max(1, StrictRoundPct(unit.baseAtk + unit.bonusAtk, pct));
                    int cd = Mathf.Max(1, StrictRoundPct(unit.currentDef, pct));
                    var spawned = SpawnRealCatalogMonster(owner, opponent, unit.data.id, haste: false,
                        fallbackAtk: ca, fallbackDef: cd, fallbackName: unit.data.name,
                        fallbackTribe: unit.data.tribe ?? "", overrideStats: true);
                    if (spawned != null)
                    {
                        unit.hydraSplitTurn = curTurn;
                        BattleUIManager.Instance?.LogCombatMessage($"🐍 [{unit.data.name}] Hydra Split spawned a {ca}/{cd} copy!", unit.data);
                    }
                    break;
                }
            }
        }

        // =========================================================================
        // V2.8 Evolving Trait Core (30 Evolving Monsters #1471 - #1500)
        // =========================================================================
        public static bool SuppressEvolutionTracking = false;

        public static void OnUnitSurvivedDamage(MonsterInstance u)
        {
            if (u == null || !u.IsAlive || !u.isEvolving || u.evoCond != "self_dmg_taken" || GameManager.Instance == null) return;
            var gm = GameManager.Instance;
            PlayerState owner = null;
            PlayerState opp = null;
            if (gm.humanPlayer != null && gm.humanPlayer.slots != null)
            {
                foreach (var s in gm.humanPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster == u) { owner = gm.humanPlayer; opp = gm.aiPlayer; break; }
                }
            }
            if (owner == null && gm.aiPlayer != null && gm.aiPlayer.slots != null)
            {
                foreach (var s in gm.aiPlayer.slots)
                {
                    if (s != null && s.IsOccupied && s.currentMonster == u) { owner = gm.aiPlayer; opp = gm.humanPlayer; break; }
                }
            }
            if (owner != null)
                AdvanceEvolution(owner, opp, u, "self_dmg_taken", 1);
        }

        public static void AdvanceEvolution(PlayerState owner, PlayerState opponent, MonsterInstance u, string cond, int amount = 1)
        {
            if (SuppressEvolutionTracking || owner == null || u == null || !u.IsAlive || !u.isEvolving) return;
            if (u.evoCond != cond || u.evoStage >= 3 || u.evoEvolvedThisTurn || u.silencedTurns > 0) return;
            u.evoProgress += Mathf.Max(1, amount);
            int target = u.CurrentEvoTarget;
            if (target > 0 && u.evoProgress >= target)
            {
                EvolveUnit(owner, opponent, u);
            }
        }

        public static void AdvanceBoardEvolution(PlayerState owner, PlayerState opponent, string cond, int amount = 1, MonsterInstance exclude = null)
        {
            if (owner == null || owner.slots == null) return;
            var snapshot = new List<MonsterInstance>();
            for (int i = 0; i < owner.slots.Length; i++)
            {
                var s = owner.slots[i];
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != exclude && s.currentMonster.IsAlive &&
                    s.currentMonster.isEvolving && s.currentMonster.evoCond == cond)
                    snapshot.Add(s.currentMonster);
            }
            for (int i = 0; i < snapshot.Count; i++)
                AdvanceEvolution(owner, opponent, snapshot[i], cond, amount);
        }

        public static void CheckBoardBurstEvolution(PlayerState owner, PlayerState opponent, string cond, int currentVal)
        {
            if (SuppressEvolutionTracking || owner == null || owner.slots == null) return;
            for (int i = 0; i < owner.slots.Length; i++)
            {
                var s = owner.slots[i];
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                var u = s.currentMonster;
                if (!u.isEvolving || u.evoCond != cond || u.evoStage >= 3 || u.evoEvolvedThisTurn || u.silencedTurns > 0) continue;
                u.evoProgress = Mathf.Max(u.evoProgress, currentVal);
                int target = u.CurrentEvoTarget;
                if (target > 0 && u.evoProgress >= target)
                    EvolveUnit(owner, opponent, u);
            }
        }

        public static void EvolveUnit(PlayerState owner, PlayerState opponent, MonsterInstance u)
        {
            if (owner == null || u == null || !u.IsAlive || !u.isEvolving || u.evoStage >= 3 || u.evoEvolvedThisTurn || u.data == null) return;
            var spec = GetEvoStagesSpec(u.data);
            int idx = u.evoStage - 1; // 0 -> Stage 2, 1 -> Stage 3
            if (spec == null || spec.stages == null || idx < 0 || idx >= spec.stages.Count) return;

            int prevAtk = (u.evoStage == 1) ? u.data.atk : spec.stages[u.evoStage - 2].atk;
            int prevDef = (u.evoStage == 1) ? u.data.def : spec.stages[u.evoStage - 2].def;
            var st = spec.stages[idx];
            int dAtk = st.atk - prevAtk;
            int dDef = st.def - prevDef;

            var oldPassives = new HashSet<string>();
            var curOps = GetMonsterOps(u);
            if (curOps != null && curOps.passives != null)
            {
                foreach (var p in curOps.passives)
                    if (p != null && !string.IsNullOrEmpty(p.kind)) oldPassives.Add(p.kind);
            }

            string prevName = u.DisplayName;
            u.evoStage++;
            u.evoProgress = 0;
            u.evoEvolvedThisTurn = true;
            u.evoDisplayName = !string.IsNullOrEmpty(st.name) ? st.name : u.DisplayName;

            if (dAtk != 0)
                u.baseAtk = Mathf.Max(0, u.baseAtk + dAtk);
            if (dDef != 0)
            {
                u.baseDef = Mathf.Max(1, u.baseDef + dDef);
                if (dDef > 0) u.currentDef = Mathf.Min(u.baseDef, u.currentDef + dDef);
                else u.currentDef = Mathf.Max(1, Mathf.Min(u.currentDef, u.baseDef));
            }

            bool isAllAtk = false;
            if (st.passives != null)
            {
                foreach (var p in st.passives)
                    if (p != null && p.kind == "all_attack") isAllAtk = true;
            }
            var prevOps = GetMonsterOps(u);
            var nextPassives = (st.passives != null && st.passives.Count > 0)
                ? new List<V2OpItem>(st.passives)
                : (prevOps != null && prevOps.passives != null ? new List<V2OpItem>(prevOps.passives) : new List<V2OpItem>());
            var nextActives = (st.actives != null && st.actives.Count > 0)
                ? new List<V2OpItem>(st.actives)
                : (prevOps != null && prevOps.actives != null ? new List<V2OpItem>(prevOps.actives) : new List<V2OpItem>());

            u.evoStageOps = new V2MonsterOps
            {
                is_barrier = false,
                is_all_attack = isAllAtk,
                passives = nextPassives,
                actives = nextActives,
            };
            if (st.passives_text != null && st.passives_text.Count > 0)
            {
                u.passives = new List<string>(st.passives_text);
            }
            if (st.active_skills_text != null && st.active_skills_text.Count >= nextActives.Count && st.active_skills_text.Count > 0)
            {
                u.actives = new List<string>(st.active_skills_text);
            }
            else if (u.actives == null)
            {
                u.actives = new List<string>();
            }
            // Guarantee UI skill buttons ALWAYS match active op count on evolution!
            while (u.actives.Count < nextActives.Count)
            {
                var aop = nextActives[u.actives.Count];
                u.actives.Add($"[{Mathf.Max(0, aop.cost)} Mana] {aop.kind}");
            }
            while (u.activeUsedThisTurn.Count < u.actives.Count) u.activeUsedThisTurn.Add(false);
            while (u.activeUseCountsThisTurn.Count < u.actives.Count) u.activeUseCountsThisTurn.Add(0);

            // Refresh keyword flags & fire one-shot newly gained evolve passives (summon_token / mana_lock_summon)
            SyncMythicEvoPassives(u);
            u.doubleStrike = UnitHasPassiveKind(u, "double_strike");
            u.statusImmune = UnitHasPassiveKind(u, "status_immune") || UnitHasPassiveKind(u, "rooted_immune_regen");
            if (UnitHasPassiveKind(u, "haste") && !u.IsBarrier)
            {
                u.hasHaste = true;
                u.canAttack = true;
            }
            if (u.evoStageOps.passives != null)
            {
                foreach (var p in u.evoStageOps.passives)
                {
                    if (p == null) continue;
                    if (p.kind == "summon_token" && !oldPassives.Contains("summon_token"))
                    {
                        int sCnt = Mathf.Max(1, p.count > 0 ? p.count : 1);
                        for (int ti = 0; ti < sCnt; ti++)
                        {
                            SpawnRealCatalogMonster(owner, opponent, p.spawn_id, haste: false,
                                fallbackAtk: Mathf.Max(2, p.v1), fallbackDef: Mathf.Max(2, p.v2),
                                fallbackName: "Hive Spawn", fallbackTribe: u.data.tribe ?? "Insects");
                        }
                    }
                    else if (p.kind == "mana_lock_summon" && !oldPassives.Contains("mana_lock_summon") && opponent != null)
                    {
                        opponent.lockedManaNext = Mathf.Min(4, opponent.lockedManaNext + Mathf.Max(1, p.v1));
                    }
                }
            }

            BattleUIManager.Instance?.LogCombatMessage(
                $"🌟 [EVOLVED -> Stage {u.evoStage}] [{prevName}] transformed into [{u.DisplayName}] ({u.baseAtk}/{u.currentDef})!", u.data);
            if (BattleUIManager.Instance != null)
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayMonsterEvolution(u.data, u.evoStage);
            }
            if (CombatSystem.Instance != null && u.currentSlot != null && GameManager.Instance != null)
            {
                bool isHuman = (owner == GameManager.Instance.humanPlayer);
                CombatSystem.Instance.SpawnSlotStatusVfx(isHuman, u.currentSlot.slotIndex, $"🌟 EVOLVED S{u.evoStage}!", new Color(1f, 0.85f, 0.25f));
            }
            BattleUIManager.Instance?.UpdateUI();
        }

        private static BoardSlot FindFirstEmptySlot(PlayerState p)
        {
            if (p == null || p.slots == null) return null;
            foreach (var s in p.slots)
            {
                if (s != null && !s.IsOccupied && !p.IsSlotLocked(s.slotIndex)) return s;
            }
            return null;
        }

        private static BoardSlot FindStrongestEnemySlot(PlayerState opp)
        {
            if (opp == null || opp.slots == null) return null;
            BoardSlot best = null;
            int bestScore = int.MinValue;
            foreach (var s in opp.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive || s.currentMonster.spyParasiteDmg > 0) continue;
                int sc = s.currentMonster.baseAtk + s.currentMonster.bonusAtk + s.currentMonster.currentDef;
                if (sc > bestScore) { bestScore = sc; best = s; }
            }
            return best;
        }

        // =====================================================================
        // V4.2 Mythic Evolution Passives & Hidden Dual-Stance Engine (HS-01..20)
        // =====================================================================
        public static void SyncMythicEvoPassives(MonsterInstance u)
        {
            if (u == null) return;
            u.corrodeMaxDef = 0;
            u.damageCapArmor = 0;
            u.flatDamageReduction = 0;
            u.overhealShieldV1 = 0;
            u.overhealPingV2 = 0;
            u.saviorSacrificeHp = 0;
            u.unspentManaAtk = 0;
            u.unspentManaDef = 0;
            u.burnEscalateV = 0;
            u.killChainDmg = 0;
            u.fullDefDoubleAtk = 0;
            u.lowHandFrenzyAtk = 0;
            u.lowHandDouble = false;
            u.copyDiscAtk = 0;
            u.copyDiscDef = 0;

            var mops = GetMonsterOps(u);
            if (mops == null || mops.passives == null) return;
            foreach (var p in mops.passives)
            {
                if (p == null || string.IsNullOrEmpty(p.kind)) continue;
                switch (p.kind)
                {
                    case "corrode_max_def":
                        u.corrodeMaxDef += Mathf.Max(2, p.v1);
                        break;
                    case "damage_cap_armor":
                        int capV = Mathf.Max(6, p.v1);
                        u.damageCapArmor = u.damageCapArmor > 0 ? Mathf.Min(u.damageCapArmor, capV) : capV;
                        break;
                    case "dmg_reduce":
                        u.flatDamageReduction += Mathf.Max(1, p.v1);
                        break;
                    case "overheal_to_shield":
                        u.overhealShieldV1 += Mathf.Max(2, p.v1);
                        u.overhealPingV2 += Mathf.Max(2, p.v2);
                        break;
                    case "savior_sacrifice":
                        u.saviorSacrificeHp = Mathf.Max(u.saviorSacrificeHp, Mathf.Max(20, p.v1));
                        break;
                    case "unspent_mana_forge":
                        u.unspentManaAtk += Mathf.Max(1, p.v1);
                        u.unspentManaDef += Mathf.Max(1, p.v2);
                        break;
                    case "burn_escalate_aura":
                        u.burnEscalateV += Mathf.Max(2, p.v1);
                        break;
                    case "kill_chain_explode":
                        u.killChainDmg += Mathf.Max(4, p.v1);
                        break;
                    case "full_def_double":
                        u.fullDefDoubleAtk += Mathf.Max(2, p.v1);
                        break;
                    case "low_hand_frenzy":
                        u.lowHandFrenzyAtk += Mathf.Max(2, p.v1);
                        if (p.v2 > 0) u.lowHandDouble = true;
                        break;
                    case "copy_discount_aura":
                        u.copyDiscAtk += Mathf.Max(1, p.v1);
                        u.copyDiscDef += Mathf.Max(2, p.v2);
                        break;
                }
            }
        }

        public static void TriggerOverhealToShield(PlayerState owner, PlayerState opponent)
        {
            if (owner == null || owner.slots == null || !owner.IsAlive) return;
            foreach (var s in owner.slots)
            {
                if (s == null || !s.IsOccupied || s.currentMonster == null || !s.currentMonster.IsAlive) continue;
                var au = s.currentMonster;
                if (au.silencedTurns > 0 || (au.overhealShieldV1 <= 0 && au.overhealPingV2 <= 0)) continue;
                if (au.overhealShieldV1 > 0)
                {
                    MonsterInstance weakest = null;
                    foreach (var ws in owner.slots)
                    {
                        if (ws != null && ws.IsOccupied && ws.currentMonster != null && ws.currentMonster.IsAlive &&
                            (weakest == null || ws.currentMonster.currentDef < weakest.currentDef))
                            weakest = ws.currentMonster;
                    }
                    weakest?.ApplyPermBuff(0, au.overhealShieldV1);
                }
                if (au.overhealPingV2 > 0 && opponent != null && opponent.IsAlive)
                {
                    var tgt = FindStrongestEnemySlot(opponent);
                    if (tgt != null && tgt.currentMonster != null)
                    {
                        tgt.currentMonster.TakeDamage(au.overhealPingV2);
                        if (!tgt.currentMonster.IsAlive) HandleSpellMonsterDeath(opponent, owner, tgt);
                    }
                    else
                    {
                        opponent.TakeLeaderDamage(au.overhealPingV2);
                    }
                }
            }
        }

        public static void NotifyCopyAcquired(PlayerState owner)
        {
            if (owner == null || owner.copyDiscUsedTurn || owner.slots == null) return;
            foreach (var s in owner.slots)
            {
                if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive &&
                    s.currentMonster.silencedTurns <= 0 && (s.currentMonster.copyDiscAtk > 0 || s.currentMonster.copyDiscDef > 0))
                {
                    owner.copyDiscUsedTurn = true;
                    s.currentMonster.ApplyPermBuff(s.currentMonster.copyDiscAtk, s.currentMonster.copyDiscDef);
                    break;
                }
            }
        }

        private static bool _inHsTrigger = false;

        /// <summary>
        /// V4.2 Hidden Dual-Stance Trigger Dispatcher (HS-01..HS-20).
        /// Fires automatically on opponent's turn with ZERO time pauses, reveals & resets stance to 0.
        /// Returns true if the triggering opponent action was cancelled/intercepted!
        /// </summary>
        public static bool TryTriggerHiddenStances(
            PlayerState defender,
            PlayerState attacker,
            string eventKind,
            MonsterInstance unit = null,
            MonsterInstance attackerUnit = null,
            MonsterInstance defenderUnit = null,
            MonsterInstance targetUnit = null,
            MonsterInstance casterUnit = null,
            MonsterInstance deadUnit = null,
            CardData spellCard = null,
            string spellKind = "",
            string specialType = "",
            int amount = 0,
            int unspentMana = 0,
            int triggerSlotIdx = -1)
        {
            if (_inHsTrigger || defender == null || attacker == null || !defender.IsAlive || !attacker.IsAlive)
                return false;
            var gm = GameManager.Instance;
            if (gm != null)
            {
                bool isDefendersOwnTurn = (defender == gm.humanPlayer && gm.isPlayerTurn) ||
                                          (defender == gm.aiPlayer && !gm.isPlayerTurn);
                if (isDefendersOwnTurn) return false; // Fires ONLY on opponent's turn!
            }

            _inHsTrigger = true;
            bool cancelled = false;
            try
            {
                // V5.0 Centralized per-opponent-turn tracking for 100 unique A/B stances
                if (eventKind == "attack_unit")
                {
                    defender.hsOppAttackedUnitTurn = true;
                    defender.hsOppAnyAttackTurn = true;
                    defender.hsOppAttacksTurn++;
                    if (defender.hsOppFirstInit == 0) defender.hsOppFirstInit = 1;
                    if (attackerUnit != null)
                    {
                        attackerUnit.hsDidAttackTurn = true;
                        if (attackerUnit.data != null && attackerUnit.data.tier_num >= 4)
                            defender.hsOppHeavyTierAtkTurn = true;
                    }
                    if (amount >= 10) defender.hsOppHeavyAtk10Turn = true;
                    if (defender.slots != null)
                        foreach (var ds in defender.slots)
                            if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && ds.currentMonster.hiddenStanceId == 141 && amount > ds.currentMonster.GetEffectiveAtk(null))
                                ds.currentMonster.hsOppStrongerAtkSeen = true;
                    if (defenderUnit != null)
                    {
                        defenderUnit.hsAttackedThisOppTurn = true;
                        defenderUnit.hsTargetedThisOppTurn = true;
                        defender.hsAttackedAlliesSet.Add(defenderUnit);
                        defenderUnit.hsCombatHitsOppTurn++;
                        if (defenderUnit.hsCombatHitsOppTurn >= 2) defender.hsOppFocusFiredTurn = true;
                        if (!defenderUnit.IsBarrier && !defenderUnit.HasActiveTaunt()) defender.hsOppAttackedUnprotectedTurn = true;
                        if (defender.slots != null)
                        {
                            int maxA = int.MinValue;
                            foreach (var ds in defender.slots)
                                if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                    maxA = Mathf.Max(maxA, ds.currentMonster.GetEffectiveAtk(null));
                            if (defenderUnit.GetEffectiveAtk(null) >= maxA) defender.hsOppAttackedTopAtkTurn = true;
                        }
                    }
                }
                else if (eventKind == "attack_face")
                {
                    defender.hsOppAttackedFaceTurn = true;
                    defender.hsOppAnyAttackTurn = true;
                    defender.hsOppAttacksTurn++;
                    if (defender.hsOppFirstInit == 0) defender.hsOppFirstInit = 1;
                    if (attackerUnit != null)
                    {
                        attackerUnit.hsDidAttackTurn = true;
                        if (attackerUnit.data != null && attackerUnit.data.tier_num >= 4)
                            defender.hsOppHeavyTierAtkTurn = true;
                    }
                    if (amount >= 10) defender.hsOppHeavyAtk10Turn = true;
                    if (defender.slots != null)
                        foreach (var ds in defender.slots)
                            if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && ds.currentMonster.hiddenStanceId == 141 && amount > ds.currentMonster.GetEffectiveAtk(null))
                                ds.currentMonster.hsOppStrongerAtkSeen = true;
                }
                else if (eventKind == "summon_unit")
                {
                    defender.hsOppPlayedCardTurn = true;
                    defender.hsOppSummonedTurn = true;
                    defender.hsOppCardsPlayedTurn++;
                    if (unit != null && unit.data != null && unit.data.cost >= 4)
                        defender.hsOppPlayed4PlusMsTurn = true;
                }
                else if (eventKind == "spell_cast")
                {
                    defender.hsOppPlayedCardTurn = true;
                    defender.hsOppCardsPlayedTurn++;
                    if (defender.hsOppFirstInit == 0) defender.hsOppFirstInit = 2;
                    if (spellCard != null && spellCard.cost >= 4)
                        defender.hsOppPlayed4PlusMsTurn = true;
                    if (spellCard != null && spellCard.cost >= 3)
                        defender.hsOpp3PlusSsTurn = true;
                    if (targetUnit != null) targetUnit.hsTargetedThisOppTurn = true;
                }
                else if (eventKind == "special_card")
                {
                    defender.hsOppPlayedCardTurn = true;
                    defender.hsOppCardsPlayedTurn++;
                }
                else if (eventKind == "active_skill")
                {
                    defender.hsOppUsedSkillTurn = true;
                    if (defender.hsOppFirstInit == 0) defender.hsOppFirstInit = 2;
                    if (amount >= 3) defender.hsOpp3PlusSsTurn = true;
                    if (targetUnit != null) targetUnit.hsTargetedThisOppTurn = true;
                }
                else if (eventKind == "aether_sac")
                {
                    defender.hsOppSacOrDiscardTurn = true;
                }
                else if (eventKind == "extra_draw")
                {
                    defender.hsOppExtraDrawTurn = true;
                }
                else if (eventKind == "ally_aoe_dmg")
                {
                    defender.hsOppAoeDmgTurn = true;
                }
                else if (eventKind == "ally_died")
                {
                    defender.hsAnyDeathOppTurn = true;
                    defender.hsAllyDeathsOppTurn++;
                    if (triggerSlotIdx >= 0 && defender.slots != null)
                    {
                        foreach (int bSl in new[] { triggerSlotIdx - 1, triggerSlotIdx + 1 })
                            if (bSl >= 0 && bSl < defender.slots.Length && defender.slots[bSl]?.currentMonster != null && defender.slots[bSl].currentMonster.IsBarrier && defender.slots[bSl].currentMonster.IsAlive && defender.slots[bSl].currentMonster.silencedTurns <= 0)
                            {
                                var bM = defender.slots[bSl].currentMonster;
                                var bOps = GetMonsterOps(bM.data);
                                if (bOps?.passives != null)
                                    foreach (var pa in bOps.passives)
                                        if (pa.kind == "barrier_hive_adj_death_buff")
                                        {
                                            int bv = Mathf.Max(1, pa.v1 > 0 ? pa.v1 : 2);
                                            foreach (int nbSl in new[] { bSl - 1, bSl + 1 })
                                                if (nbSl >= 0 && nbSl < defender.slots.Length && nbSl != triggerSlotIdx && defender.slots[nbSl]?.currentMonster != null && defender.slots[nbSl].currentMonster.IsAlive)
                                                { var nbM = defender.slots[nbSl].currentMonster; nbM.ApplyPermBuff(nbM.IsBarrier ? 0 : bv, bv); }
                                        }
                            }
                    }
                    if (deadUnit == defender.hsWeakestAllyStartRef)
                        defender.hsWeakestAllyDiedTurn = true;
                }
                else if (eventKind == "enemy_heal")
                {
                    defender.hsOppHealedTurn = true;
                }
                else if (eventKind == "enemy_died")
                {
                    defender.hsOppEnemyDiedTurn = true;
                    defender.hsAnyDeathOppTurn = true;
                }
                else if (eventKind == "ally_dmg_taken")
                {
                    defender.hsAllyDmgTakenOppTurn = true;
                    if (defenderUnit != null && (!defenderUnit.IsAlive || (defenderUnit.currentDef * 2 < defenderUnit.baseDef)))
                        defender.hsOppBroke50PctTurn = true;
                }

                var candidates = new List<MonsterInstance>(6);
                if (eventKind == "self_died_hs")
                {
                    if (deadUnit != null) candidates.Add(deadUnit);
                }
                else if (defender.slots != null)
                {
                    foreach (var s in defender.slots)
                    {
                        if (s != null && s.IsOccupied && s.currentMonster != null)
                            candidates.Add(s.currentMonster);
                    }
                }

                bool defIsHuman = gm != null && defender == gm.humanPlayer;
                foreach (var u in candidates)
                {
                    if (!defender.IsAlive || !attacker.IsAlive) break;
                    if (u == null || (eventKind != "self_died_hs" && !u.IsAlive) || u.silencedTurns > 0) continue;
                    if (u.hiddenStanceMode != 1 && u.hiddenStanceMode != 2) continue;

                    int sid = u.hiddenStanceId;
                    int mode = u.hiddenStanceMode;
                    int v1 = Mathf.Max(1, u.hiddenStanceV1);
                    int v2 = Mathf.Max(0, u.hiddenStanceV2);
                    int triggerSlotIdx = u.currentSlot != null ? u.currentSlot.slotIndex : -1;
                    bool fired = false;
                    string revealText = "";

                    switch (sid)
                    {
                        case 1:
                            if (mode == 1 && (eventKind == "attack_face" || eventKind == "face_dmg_taken"))
                            {
                                fired = true;
                                if (attacker.hand != null && attacker.hand.Count > 0)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var burned = attacker.hand[rIdx];
                                    attacker.hand.RemoveAt(rIdx);
                                    if (burned != null) attacker.graveyard.Add(burned);
                                }
                                attacker.TakeLeaderDamage(v1 + 4);
                                revealText = $"🔥 Burned Hand + -{v1 + 4} HP!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit")
                            {
                                fired = true;
                                if (defender.hand != null && defender.hand.Count < defender.maxHandSize && defender.denyDrawSacTurns <= 0)
                                {
                                    var drawn = defender.DrawCardAndReturn();
                                    if (drawn != null && v2 > 0)
                                        defender.exactCardManaDiscounts[drawn] = Mathf.Min(3, v2);
                                }
                                revealText = $"✨ Drew Card (-{v2} Mana)!";
                            }
                            break;

                        case 2:
                            if (mode == 1 && eventKind == "spell_cast" && defender.currentHp > v1)
                            {
                                fired = true;
                                cancelled = true;
                                defender.TakeLeaderDamage(v1);
                                revealText = $"🚫 SPELL CANCELLED (-{v1} HP)!";
                            }
                            else if (mode == 2 && eventKind == "active_skill")
                            {
                                fired = true;
                                cancelled = true;
                                u.TakeDamage(Mathf.Max(4, v2));
                                if (!u.IsAlive && u.currentSlot != null)
                                    CombatSystem.Instance?.HandleMonsterDeath(defender, attacker, u.currentSlot.slotIndex, u, casterUnit);
                                revealText = $"🛡️ SKILL ABSORBED (-{Mathf.Max(4, v2)} DEF)!";
                            }
                            break;

                        case 3:
                            if (mode == 1 && eventKind == "spell_cast")
                            {
                                fired = true;
                                attacker.TakeLeaderDamage(v1);
                                revealText = $"⚡ Counter-Blast -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && attackerUnit != null && attackerUnit.IsAlive)
                            {
                                fired = true;
                                if (!attackerUnit.statusImmune && attackerUnit.HasPassiveSubstr("Immunity to Ice") == null)
                                    attackerUnit.frozenTurns = Mathf.Max(attackerUnit.frozenTurns, 1);
                                u.ApplyPermBuff(0, Mathf.Max(2, v2));
                                revealText = $"❄️ FROZE Attacker & +{Mathf.Max(2, v2)} DEF!";
                            }
                            break;

                        case 4:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && u.currentSlot != null && unit.currentSlot != null && Mathf.Abs(unit.currentSlot.slotIndex - u.currentSlot.slotIndex) <= 1)
                            {
                                fired = true;
                                unit.TakeDamage(v1);
                                if (unit.IsAlive && !unit.statusImmune) unit.rootedTurns = Mathf.Max(unit.rootedTurns, 1);
                                else if (!unit.IsAlive) CombatSystem.Instance?.HandleMonsterDeath(attacker, defender, unit.currentSlot.slotIndex, unit, u);
                                revealText = $"⛓️ LANE AMBUSH -{v1} DEF & ROOT!";
                            }
                            else if (mode == 2 && eventKind == "attack_face")
                            {
                                var emp = FindEmptySlotRespectingCap(defender);
                                if (emp != null)
                                {
                                    fired = true;
                                    var bar = SpawnRealCatalogMonster(defender, attacker, 0, haste: false,
                                        fallbackAtk: 0, fallbackDef: Mathf.Max(8, v2),
                                        fallbackName: "Emergency Barrier", fallbackTribe: "Neutral",
                                        overrideStats: true, forcedSlot: emp);
                                    if (bar != null) { bar.baseAtk = 0; bar.tauntGranted = true; bar.canAttack = false; }
                                    revealText = $"🏰 EMERGENCY 0/{Mathf.Max(8, v2)} BARRIER!";
                                }
                            }
                            break;

                        case 5:
                            if (mode == 1 && eventKind == "aether_sac")
                            {
                                fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                attacker.TakeLeaderDamage(v1);
                                revealText = $"🔒 LOCKED 1 MANA & -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "aether_draw")
                            {
                                fired = true;
                                var be = FindStrongestEnemySlot(attacker);
                                if (be != null && be.currentMonster != null)
                                {
                                    be.currentMonster.TakeDamage(Mathf.Max(4, v2));
                                    if (!be.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, be);
                                }
                                int mCap = GetPlayerManaCap(defender);
                                if (defender.power < mCap) defender.power++;
                                revealText = $"💎 +1 AETHER & -{Mathf.Max(4, v2)} Enemy DEF!";
                            }
                            break;

                        case 6:
                            if (mode == 1 && eventKind == "ally_died")
                            {
                                fired = true;
                                var sa = FindStrongestEnemySlot(defender);
                                sa?.currentMonster?.ApplyPermBuff(v1, v1 + 2);
                                revealText = $"⚔️ AVENGE +{v1}/+{v1 + 2}!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsAllyDiedOppTurn)
                            {
                                fired = true;
                                defender.HealLeader(Mathf.Max(8, v2), attacker);
                                revealText = $"💚 SANCTUARY +{Mathf.Max(8, v2)} HP!";
                            }
                            break;

                        case 7:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u && !u.IsLocked && u.currentSlot != null)
                            {
                                var emp = FindEmptySlotRespectingCap(defender);
                                if (emp != null)
                                {
                                    fired = true;
                                    cancelled = true;
                                    u.currentSlot.ClearSlot();
                                    emp.PlaceMonster(u);
                                    u.ApplyPermBuff(v1, 0);
                                    revealText = $"💨 SHADOW STEP & +{v1} ATK!";
                                }
                            }
                            else if (mode == 2 && (eventKind == "spell_cast" || eventKind == "active_skill") && targetUnit == u)
                            {
                                fired = true;
                                cancelled = true;
                                int bd = Mathf.Max(6, v2);
                                var be = FindStrongestEnemySlot(attacker);
                                if (be != null && be.currentMonster != null)
                                {
                                    be.currentMonster.TakeDamage(bd);
                                    if (!be.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, be);
                                }
                                else attacker.TakeLeaderDamage(bd);
                                revealText = $"🔮 DEFLECTED & -{bd} DMG!";
                            }
                            break;

                        case 8:
                            if (mode == 1 && eventKind == "active_skill" && casterUnit != null && casterUnit.IsAlive)
                            {
                                fired = true;
                                if (!casterUnit.statusImmune) casterUnit.silencedTurns = Mathf.Max(casterUnit.silencedTurns, 1);
                                casterUnit.TakeDamage(v1);
                                if (!casterUnit.IsAlive && casterUnit.currentSlot != null)
                                    CombatSystem.Instance?.HandleMonsterDeath(attacker, defender, casterUnit.currentSlot.slotIndex, casterUnit, u);
                                revealText = $"🔇 SILENCED & -{v1} DMG!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && attacker.monstersSummonedThisTurn >= 2 && attacker.slots != null)
                            {
                                fired = true;
                                int ad = Mathf.Max(3, v2);
                                foreach (var es in attacker.slots)
                                {
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && es.currentMonster.spyParasiteDmg <= 0)
                                    {
                                        es.currentMonster.TakeDamage(ad);
                                        if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                    }
                                }
                                revealText = $"💥 SWARM TRAP -{ad} AoE!";
                            }
                            break;

                        case 9:
                            if (mode == 1 && eventKind == "attack_unit" && attackerUnit != null && attackerUnit.IsAlive && attackerUnit.currentSlot != null)
                            {
                                fired = true;
                                int asl = attackerUnit.currentSlot.slotIndex;
                                for (int sl = asl - 1; sl <= asl + 1; sl++)
                                {
                                    if (sl >= 0 && sl < 6 && attacker.slots[sl] != null && attacker.slots[sl].IsOccupied && attacker.slots[sl].currentMonster != null)
                                    {
                                        var em = attacker.slots[sl].currentMonster;
                                        if (!em.statusImmune && em.HasPassiveSubstr("Immunity to Poison") == null && !IsSelfDotsBanned(defender))
                                            em.poisonDmg += v1;
                                    }
                                }
                                revealText = $"☠️ VENOM CLOUD +{v1} POISON!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive)
                            {
                                fired = true;
                                if (!unit.IsBarrier && !unit.statusImmune && !IsSelfDotsBanned(defender))
                                {
                                    unit.bleedDmg = 5;
                                    unit.bleedTurns = Mathf.Max(unit.bleedTurns, 3);
                                }
                                u.HealDefense(Mathf.Max(4, v2));
                                revealText = $"🩸 BLEED & +{Mathf.Max(4, v2)} DEF!";
                            }
                            break;

                        case 10:
                            if (mode == 1 && eventKind == "ally_died" && deadUnit != null && deadUnit != u)
                            {
                                fired = true;
                                if (deadUnit.data != null && deadUnit.data.id > 0 && gm != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var copy = gm.CloneCardById(deadUnit.data.id);
                                    if (copy != null)
                                    {
                                        defender.AddCardToHandWithBurnLimit(copy);
                                        defender.exactCardManaDiscounts[copy] = 1;
                                        NotifyCopyAcquired(defender);
                                    }
                                }
                                var emp = FindEmptySlotRespectingCap(defender);
                                if (emp != null)
                                    SpawnRealCatalogMonster(defender, attacker, 0, false, v1, v1 * 2, "Vengeful Spirit", "Undead", true, emp);
                                revealText = $"👻 RETURNED ALLY + SPIRIT!";
                            }
                            else if (mode == 2 && eventKind == "enemy_died")
                            {
                                fired = true;
                                attacker.TakeLeaderDamage(Mathf.Max(6, v2));
                                revealText = $"💀 DEATH BLAST -{Mathf.Max(6, v2)} HP!";
                            }
                            break;

                        case 11:
                            if (mode == 1 && eventKind == "spell_cast" && spellCard != null && gm != null && defender.hand.Count < defender.maxHandSize)
                            {
                                fired = true;
                                var sc = gm.CloneCardById(spellCard.id);
                                if (sc != null)
                                {
                                    defender.AddCardToHandWithBurnLimit(sc);
                                    defender.exactCardManaDiscounts[sc] = Mathf.Max(1, v1);
                                    NotifyCopyAcquired(defender);
                                }
                                revealText = $"🪞 COPIED SPELL (-{Mathf.Max(1, v1)} Mana)!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.data != null && unit.data.cost >= 3 && gm != null && defender.hand.Count < defender.maxHandSize)
                            {
                                fired = true;
                                var mc = gm.CloneCardById(unit.data.id);
                                if (mc != null)
                                {
                                    defender.AddCardToHandWithBurnLimit(mc);
                                    defender.exactCardManaDiscounts[mc] = 1;
                                    NotifyCopyAcquired(defender);
                                }
                                u.ApplyPermBuff(Mathf.Max(1, v2), 0);
                                revealText = $"🪞 COPIED MONSTER & +{Mathf.Max(1, v2)} ATK!";
                            }
                            break;

                        case 12:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u && attackerUnit != null && attackerUnit.IsAlive && amount > 0)
                            {
                                fired = true;
                                int rDmg = Mathf.Max(2, StrictRoundPct(amount, v1));
                                attackerUnit.TakeDamage(rDmg);
                                if (attackerUnit.IsAlive && !attackerUnit.statusImmune) attackerUnit.weakenedAtkFlat += Mathf.Max(2, v2);
                                else if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null)
                                    CombatSystem.Instance?.HandleMonsterDeath(attacker, defender, attackerUnit.currentSlot.slotIndex, attackerUnit, u);
                                revealText = $"🪞 REFLECT -{rDmg} & WEAKEN!";
                            }
                            else if (mode == 2 && (eventKind == "attack_face" || (eventKind == "attack_unit" && defenderUnit != u)))
                            {
                                fired = true;
                                cancelled = true;
                                int absorbed = Mathf.Max(1, StrictRoundPct(amount, 55));
                                u.TakeDamage(absorbed);
                                if (!u.IsAlive && u.currentSlot != null)
                                    CombatSystem.Instance?.HandleMonsterDeath(defender, attacker, u.currentSlot.slotIndex, u, attackerUnit);
                                revealText = $"🛡️ INTERCEPTED (-{absorbed} DEF)!";
                            }
                            break;

                        case 13:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.manaSpentThisTurn >= Mathf.Max(3, v2))
                            {
                                fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                attacker.TakeLeaderDamage(v1);
                                revealText = $"🔒 MANA TAX: -1 Mana & -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && unspentMana >= 2)
                            {
                                fired = true;
                                int mCap = GetPlayerManaCap(defender);
                                if (defender.power < mCap) defender.power++;
                                if (defender.hand.Count < defender.maxHandSize && defender.denyDrawSacTurns <= 0)
                                    defender.DrawCard();
                                revealText = $"✨ +1 AETHER & +1 DRAW!";
                            }
                            break;

                        case 14:
                            if (mode == 1 && eventKind == "summon_unit" && CountAliveBoardMonsters(attacker) >= 3)
                            {
                                fired = true;
                                for (int ti = 0; ti < 2; ti++)
                                {
                                    var emp = FindEmptySlotRespectingCap(defender);
                                    if (emp != null)
                                    {
                                        var ambushTok = SpawnRealCatalogMonster(defender, attacker, 0, false, v1, v1 * 2, "Swarm Ambush", "Insects", true, emp);
                                        if (ambushTok != null) ambushTok.spyArtResource = "Tokens/token_swarm_ambush";
                                    }
                                }
                                revealText = $"🐝 AMBUSH: 2 TOKENS!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && !unit.IsBarrier &&
                                     unit.GetEffectiveAtk(gm?.activeEnvironment, attacker) >= Mathf.Max(8, v2))
                            {
                                fired = true;
                                if (!unit.statusImmune) unit.weakenedAtkFlat += Mathf.Max(3, unit.baseAtk / 2);
                                revealText = $"⚔️ CRIPPLED HEAVY SUMMON!";
                            }
                            break;

                        case 15:
                            if (mode == 1 && eventKind == "special_card")
                            {
                                fired = true;
                                if (specialType == "leader") attacker.leaderMutedTurns = Mathf.Max(attacker.leaderMutedTurns, 2);
                                else if (specialType == "covenant") attacker.covenantMutedTurns = Mathf.Max(attacker.covenantMutedTurns, 2);
                                else if (specialType == "environment") cancelled = true;
                                attacker.TakeLeaderDamage(v1);
                                revealText = $"🔇 SEALED {specialType.ToUpperInvariant()} & -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !attacker.hsSpecialPlayedTurn && defender.slots != null)
                            {
                                fired = true;
                                foreach (var ds in defender.slots)
                                    if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        ds.currentMonster.ApplyPermBuff(Mathf.Max(1, v2), Mathf.Max(2, v2 + 1));
                                revealText = $"✨ TEAM RALLY +{Mathf.Max(1, v2)}/+{Mathf.Max(2, v2 + 1)}!";
                            }
                            break;

                        case 16:
                            if (mode == 1 && (eventKind == "enemy_heal" || (eventKind == "spell_cast" && spellKind == "heal_leader")))
                            {
                                fired = true;
                                cancelled = true;
                                int revDmg = Mathf.Min(v1, Mathf.Max(6, amount > 0 ? amount : v1));
                                attacker.TakeLeaderDamage(revDmg);
                                revealText = $"🩸 HEAL REVERSED (-{revDmg} HP)!";
                            }
                            else if (mode == 2 && eventKind == "spell_cast" && (spellKind == "buff_ally" || spellKind == "aoe_ally"))
                            {
                                fired = true;
                                var sa = FindStrongestEnemySlot(defender);
                                sa?.currentMonster?.ApplyPermBuff(Mathf.Max(2, v2), Mathf.Max(2, v2));
                                revealText = $"✨ STOLE BUFF +{Mathf.Max(2, v2)}/+{Mathf.Max(2, v2)}!";
                            }
                            break;

                        case 17:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && unit.currentSlot != null &&
                                (unit.currentSlot.slotIndex == 2 || unit.currentSlot.slotIndex == 3))
                            {
                                fired = true;
                                unit.TakeDamage(v1);
                                if (unit.IsAlive && !unit.statusImmune && unit.HasPassiveSubstr("Immunity to Ice") == null)
                                    unit.frozenTurns = Mathf.Max(unit.frozenTurns, 1);
                                else if (!unit.IsAlive)
                                    CombatSystem.Instance?.HandleMonsterDeath(attacker, defender, unit.currentSlot.slotIndex, unit, u);
                                revealText = $"❄️ CENTER TRAP -{v1} & FREEZE!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.currentSlot != null &&
                                     unit.currentSlot.slotIndex != 2 && unit.currentSlot.slotIndex != 3)
                            {
                                fired = true;
                                int fd = Mathf.Max(4, v2);
                                unit.TakeDamage(fd);
                                if (!unit.IsAlive)
                                    CombatSystem.Instance?.HandleMonsterDeath(attacker, defender, unit.currentSlot.slotIndex, unit, u);
                                revealText = $"⚡ FLANK SNIPE -{fd} DEF!";
                            }
                            break;

                        case 18:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.hand != null && attacker.hand.Count >= 5)
                            {
                                fired = true;
                                int hi = 0;
                                for (int i = 1; i < attacker.hand.Count; i++)
                                    if (attacker.hand[i] != null && attacker.hand[hi] != null && attacker.hand[i].cost > attacker.hand[hi].cost) hi = i;
                                var burned = attacker.hand[hi];
                                attacker.hand.RemoveAt(hi);
                                if (burned != null) attacker.graveyard.Add(burned);
                                attacker.TakeLeaderDamage(v1);
                                revealText = $"🔥 BURNED TOP CARD & -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.hand != null && attacker.hand.Count <= 2)
                            {
                                fired = true;
                                attacker.denyDrawSacTurns = Mathf.Max(attacker.denyDrawSacTurns, 1);
                                if (defender.hand.Count < defender.maxHandSize && defender.denyDrawSacTurns <= 0)
                                    defender.DrawCard();
                                revealText = $"🚫 NO DRAW NEXT TURN & +1 DRAW!";
                            }
                            break;

                        case 19:
                            if (mode == 1 && eventKind == "face_dmg_taken" && defender.hsFaceDmgTakenTurn >= 8)
                            {
                                fired = true;
                                attacker.TakeLeaderDamage(v1);
                                var be = FindStrongestEnemySlot(attacker);
                                if (be != null && be.currentMonster != null && !be.currentMonster.statusImmune && !IsSelfDotsBanned(defender))
                                    be.currentMonster.burnDmg += 3;
                                revealText = $"🔥 VENGEANCE BLAST -{v1} HP!";
                            }
                            else if (mode == 2 && eventKind == "ally_nonlethal_dmg" && attacker.slots != null)
                            {
                                fired = true;
                                int hits = 0;
                                int cd = Mathf.Max(3, v2);
                                foreach (var es in attacker.slots)
                                {
                                    if (hits >= 3) break;
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && es.currentMonster.spyParasiteDmg <= 0)
                                    {
                                        es.currentMonster.TakeDamage(cd);
                                        if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        hits++;
                                    }
                                }
                                revealText = $"⚡ CHAIN LIGHTNING -{cd} x{hits}!";
                            }
                            break;

                        case 20:
                            if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u && attacker.slots != null)
                            {
                                fired = true;
                                foreach (var es in attacker.slots)
                                {
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && es.currentMonster.spyParasiteDmg <= 0)
                                    {
                                        es.currentMonster.TakeDamage(v1);
                                        if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                    }
                                }
                                int lockSlot = u.currentSlot != null ? u.currentSlot.slotIndex : -1;
                                if (lockSlot >= 0 && lockSlot < 6 && attacker.laneLockedTurns != null)
                                    attacker.laneLockedTurns[lockSlot] = Mathf.Max(attacker.laneLockedTurns[lockSlot], 1);
                                revealText = $"💥 FINAL DETONATION -{v1} AoE & LANE LOCK!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn")
                            {
                                fired = true;
                                attacker.TakeLeaderDamage(Mathf.Max(6, v2));
                                int g = Mathf.Max(2, v1 / 3);
                                u.ApplyPermBuff(g, g);
                                revealText = $"⚡ SURVIVAL STRIKE -{Mathf.Max(6, v2)} HP & +{g}/+{g}!";
                            }
                            break;

                        // === V5.0 ALPHA (HEALING) 10 UNIQUE A/B STANCES (sid 101..110) ===
                        case 101:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defender.HealLeader(14, attacker);
                                if (attackerUnit != null && attackerUnit.IsAlive && !attackerUnit.IsBarrier)
                                    attackerUnit.ApplyPermBuff(-2, 0);
                                revealText = "⚡ SHOCK WARD +14 HP & -2 ATK!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsAttackedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance weakAl = null;
                                int weakSlot = 99;
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != u && s.currentMonster.IsAlive)
                                            if (weakAl == null || s.currentMonster.currentDef < weakAl.currentDef || (s.currentMonster.currentDef == weakAl.currentDef && s.slotIndex < weakSlot))
                                            { weakAl = s.currentMonster; weakSlot = s.slotIndex; }
                                if (weakAl != null) weakAl.HealDef(8);
                                defender.HealLeader(10, attacker);
                                revealText = "✨ NEGLECT SIPHON +8 DEF & +10 HP!";
                            }
                            break;

                        case 102:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true; cancelled = true;
                                int halved = Mathf.Max(0, amount - StrictRoundPct(amount, 50));
                                if (halved > 0)
                                {
                                    ApplyTargetDamageWithReduction(defender, u, halved);
                                    if (!u.IsAlive && u.currentSlot != null) HandleSpellMonsterDeath(defender, attacker, u.currentSlot);
                                }
                                if (u.IsAlive) u.HealDef(8);
                                revealText = "🛡️ LIVING SAND -50% DMG & +8 DEF!";
                            }
                            else if (mode == 2 && (eventKind == "attack_unit" || eventKind == "attack_face") && !u.hsAttackedThisOppTurn)
                            {
                                if (eventKind == "attack_face" || defenderUnit != u)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.HealLeader(22, attacker);
                                    if (attackerUnit != null && attackerUnit.IsAlive && !attackerUnit.statusImmune)
                                        attackerUnit.blindTurns = Mathf.Max(attackerUnit.blindTurns, 2);
                                    revealText = "🌪️ STORM OASIS +22 HP & BLIND!";
                                }
                            }
                            break;

                        case 103:
                            if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster != u && s.currentMonster.IsAlive)
                                        { s.currentMonster.CleanseAllDebuffs(); s.currentMonster.HealDef(10); }
                                revealText = "🌿 VENGEFUL NECTAR ALL +10 DEF & CLEANSE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(4, 0);
                                u.HealDef(10);
                                revealText = "🌱 RENEWAL THORN +4 ATK & +10 DEF!";
                            }
                            break;

                        case 104:
                            if (mode == 1 && eventKind == "spell_cast")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                            s.currentMonster.CleanseAllDebuffs();
                                defender.HealLeader(28, attacker);
                                revealText = "🌊 CLEANSING TIDE +28 HP & CLEANSE!";
                            }
                            else if (mode == 2 && (eventKind == "attack_unit" || eventKind == "attack_face") && attacker.spellsPlayedThisTurn == 0)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive && !attackerUnit.IsBarrier)
                                    attackerUnit.ApplyPermBuff(-4, 0);
                                if (eventKind == "attack_unit" && defenderUnit != null && defenderUnit.IsAlive)
                                    defenderUnit.HealDef(12);
                                else if (eventKind == "attack_face")
                                    defender.HealLeader(12, attacker);
                                revealText = "🌀 COMBAT VORTEX -4 ATK & +12 HEAL!";
                            }
                            break;

                        case 105:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true; cancelled = true;
                                int beforeD = Mathf.Max(0, u.currentDef);
                                if (amount > 0)
                                {
                                    ApplyTargetDamageWithReduction(defender, u, amount);
                                    if (!u.IsAlive && u.currentSlot != null) HandleSpellMonsterDeath(defender, attacker, u.currentSlot);
                                }
                                int lostD = Mathf.Max(0, beforeD - Mathf.Max(0, u.currentDef));
                                if (lostD > 0) defender.HealLeader(Mathf.Min(35, lostD), attacker);
                                revealText = $"☀️ MARTYR PACT +{Mathf.Min(35, lostD)} HP!";
                            }
                            else if (mode == 1 && eventKind == "ally_nonlethal_dmg" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int lostD = Mathf.Max(0, amount);
                                if (lostD > 0) defender.HealLeader(Mathf.Min(35, lostD), attacker);
                                revealText = $"☀️ MARTYR PACT +{Mathf.Min(35, lostD)} HP!";
                            }
                            else if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defender.HealLeader(Mathf.Min(35, Mathf.Max(0, u.baseDef)), attacker);
                                revealText = "☀️ MARTYR PACT HEAL!";
                            }
                            else if (mode == 1 && eventKind == "opp_end_turn" && u.hsTargetedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                revealText = "☀️ MARTYR PACT CONSUMED!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsTargetedThisOppTurn && u.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.HealDef(Mathf.Max(0, u.baseDef - u.currentDef));
                                u.tempMcDoubleStrike = true;
                                revealText = "✨ SILENT RADIANCE FULL DEF & 2x STRIKE!";
                            }
                            break;

                        case 106:
                            if (mode == 1 && eventKind == "attack_face")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defender.HealLeader(40, attacker);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 18);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null)
                                        HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "⛰️ SACRED AMBUSH +40 HP & 18 DMG!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsOppAttackedUnitTurn && !defender.hsOppAttackedFaceTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive && s.currentMonster.baseDef > s.currentMonster.currentDef)
                                            s.currentMonster.HealDef(StrictRoundPct(s.currentMonster.baseDef - s.currentMonster.currentDef, 50));
                                u.spellImmuneTempTurns = Mathf.Max(u.spellImmuneTempTurns, 1);
                                revealText = "🐾 PREDATOR RISE +50% DEF & SPELL IMMUNE!";
                            }
                            break;

                        case 107:
                            if (mode == 1 && (eventKind == "spell_cast" || eventKind == "active_skill"))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance topE = null;
                                int topSlot = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.statusImmune)
                                        {
                                            int cNew = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int cOld = topE != null && topE.data != null ? topE.data.cost : -1;
                                            int aNew = es.currentMonster.GetEffectiveAtk(null);
                                            int aOld = topE != null ? topE.GetEffectiveAtk(null) : -1;
                                            if (topE == null || cNew > cOld || (cNew == cOld && (aNew > aOld || (aNew == aOld && es.slotIndex < topSlot))))
                                            { topE = es.currentMonster; topSlot = es.slotIndex; }
                                        }
                                if (topE != null) topE.frozenTurns = Mathf.Max(topE.frozenTurns, 1);
                                defender.HealLeader(45, attacker);
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                            s.currentMonster.CleanseAllDebuffs();
                                revealText = "❄️ ABSOLUTE ICE SANCTUARY FREEZE +45 HP & CLEANSE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.spellsPlayedThisTurn == 0 && !defender.hsOppUsedSkillTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                        {
                                            s.currentMonster.HealDef(Mathf.Max(0, s.currentMonster.baseDef - s.currentMonster.currentDef));
                                            s.currentMonster.undyingTurns = Mathf.Max(s.currentMonster.undyingTurns, 1);
                                        }
                                revealText = "💎 STASIS PENALTY FULL DEF & SURVIVAL SHIELD!";
                            }
                            break;

                        case 108:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != u && !u.hsAttackedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true; cancelled = true;
                                int absorbed = StrictRoundPct(amount, 50);
                                int remDmg = Mathf.Max(0, amount - absorbed);
                                if (absorbed > 0 && u.IsAlive)
                                {
                                    ApplyTargetDamageWithReduction(defender, u, absorbed);
                                    if (!u.IsAlive && u.currentSlot != null) HandleSpellMonsterDeath(defender, attacker, u.currentSlot);
                                }
                                if (defenderUnit != null && defenderUnit.IsAlive)
                                {
                                    if (remDmg > 0)
                                    {
                                        ApplyTargetDamageWithReduction(defender, defenderUnit, remDmg);
                                        if (!defenderUnit.IsAlive && defenderUnit.currentSlot != null)
                                            HandleSpellMonsterDeath(defender, attacker, defenderUnit.currentSlot);
                                    }
                                    if (defenderUnit.IsAlive) defenderUnit.HealDef(10);
                                }
                                revealText = "🔥 GUARDIAN FIRE 50% ABSORB & +10 DEF!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.currentSlot != null && u.currentSlot != null)
                            {
                                if (Mathf.Abs(unit.currentSlot.slotIndex - u.currentSlot.slotIndex) <= 1)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    ApplyTargetDamageWithReduction(attacker, unit, 8);
                                    if (!unit.IsAlive && unit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, unit.currentSlot);
                                    defender.HealLeader(18, attacker);
                                    revealText = "🔥 PURIFYING EMBER 8 DMG & +18 HP!";
                                }
                            }
                            break;

                        case 109:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit != u && defenderUnit.currentSlot != null && u.currentSlot != null)
                            {
                                if (Mathf.Abs(defenderUnit.currentSlot.slotIndex - u.currentSlot.slotIndex) == 1)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defenderUnit.HealDef(18);
                                    if (attackerUnit != null && attackerUnit.IsAlive && !attackerUnit.statusImmune)
                                        attackerUnit.blindTurns = Mathf.Max(attackerUnit.blindTurns, 2);
                                    revealText = "🌪️ HEALING SQUALL +18 DEF & BLIND!";
                                }
                            }
                            else if (mode == 2 && eventKind == "active_skill")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defender.HealLeader(30, attacker);
                                u.HealDef(20);
                                revealText = "🏜️ MIRAGE FORTRESS +30 HP & +20 DEF!";
                            }
                            break;

                        case 110:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true; cancelled = true;
                                defender.HealLeader(55, attacker);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (attackerUnit.data == null || attackerUnit.data.id <= 0 || attackerUnit.isSummonedSpawn)
                                    {
                                        attackerUnit.currentSlot?.ClearSlot();
                                    }
                                    else if (attacker.hand != null && attacker.hand.Count < 10)
                                    {
                                        var bCard = attackerUnit.data;
                                        attackerUnit.currentSlot?.ClearSlot();
                                        attacker.AddCardToHandWithBurnLimit(bCard);
                                    }
                                    else if (!attackerUnit.statusImmune)
                                    {
                                        attackerUnit.frozenTurns = Mathf.Max(attackerUnit.frozenTurns, 1);
                                    }
                                }
                                revealText = "🌬️ HOLY CYCLONE +55 HP & BOUNCE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsAttackedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defender.leaderAntiHealTurns = 0;
                                defender.HealLeader(40, attacker);
                                if (defender.slots != null)
                                    foreach (var s in defender.slots)
                                        if (s != null && s.IsOccupied && s.currentMonster != null && s.currentMonster.IsAlive)
                                            s.currentMonster.HealDef(25);
                                revealText = "💨 SANCTUARY WINDS CLEAR ANTI-HEAL +40 HP & ALL +25 DEF!";
                            }
                            break;

                        // === V5.0 SPARTA (RESOURCE SIEGE) 10 UNIQUE A/B STANCES (sid 111..120) ===
                        case 111:
                            if (mode == 1 && eventKind == "aether_sac")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                attacker.TakeLeaderDamage(8);
                                revealText = "⛓️ AETHER TAX LOCK 1 MANA & -8 HP!";
                            }
                            else if (mode == 2 && eventKind == "aether_draw")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand != null && attacker.hand.Count > 0)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    attacker.graveyard.Add(attacker.hand[rIdx]);
                                    attacker.hand.RemoveAt(rIdx);
                                }
                                u.ApplyPermBuff(3, 0);
                                revealText = "🏜️ DRAW AMBUSH DISCARD 1 & +3 ATK!";
                            }
                            break;

                        case 112:
                            if (mode == 1 && eventKind == "opp_end_turn" && unspentMana >= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int bd = Mathf.Min(24, unspentMana * 6);
                                attacker.TakeLeaderDamage(bd);
                                revealText = $"🔥 MANA HOARD BURN -{bd} HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && unspentMana <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                MonsterInstance topE = null; int topSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = topE != null && topE.data != null ? topE.data.cost : -1;
                                            int an = es.currentMonster.GetEffectiveAtk(null);
                                            int ao = topE != null ? topE.GetEffectiveAtk(null) : -1;
                                            if (topE == null || cn > co || (cn == co && (an > ao || (an == ao && es.slotIndex < topSl))))
                                            { topE = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                if (topE != null)
                                {
                                    ApplyTargetDamageWithReduction(attacker, topE, 8);
                                    if (!topE.IsAlive && topE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topE.currentSlot);
                                }
                                revealText = "🔥 EXHAUSTION TAX LOCK 1 MANA & 8 DMG!";
                            }
                            break;

                        case 113:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.data != null && unit.data.cost >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!unit.isSummonedSpawn && unit.data.id > 0 && attacker.hand != null && attacker.hand.Count < 10)
                                {
                                    var bCard = unit.data;
                                    unit.currentSlot?.ClearSlot();
                                    attacker.AddCardToHandWithBurnLimit(bCard);
                                    int prevT = attacker.exactCardManaTaxes.TryGetValue(bCard, out int pt) ? pt : 0;
                                    attacker.exactCardManaTaxes[bCard] = prevT + 1;
                                }
                                else if (!unit.statusImmune) unit.frozenTurns = Mathf.Max(unit.frozenTurns, 2);
                                revealText = "🌪️ HEAVY TOLL BOUNCE +1 MANA!";
                            }
                            else if (mode == 1 && eventKind == "spell_cast" && spellCard != null && spellCard.cost >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 2);
                                revealText = "🌪️ HEAVY SPELL TOLL LOCK 2 MANA!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppPlayed4PlusMsTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.noDrawTurns = Mathf.Max(attacker.noDrawTurns, 1);
                                revealText = "🚫 LIGHT TURN EMBARGO NO DRAW!";
                            }
                            break;

                        case 114:
                            if (mode == 1 && eventKind == "summon_unit" && attacker.monstersSummonedThisTurn >= 2 && unit != null && unit.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!unit.statusImmune)
                                {
                                    unit.silencedTurns = Mathf.Max(unit.silencedTurns, 2);
                                    unit.rootedTurns = Mathf.Max(unit.rootedTurns, 2);
                                }
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                revealText = "⚡ OVER-SUMMON TRAP SILENCE/ROOT & LOCK 1 MANA!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.monstersSummonedThisTurn <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null && attacker.laneLockedTurns != null)
                                    for (int li = 0; li < attacker.slots.Length; li++)
                                        if (attacker.slots[li] != null && !attacker.slots[li].IsOccupied)
                                        { attacker.laneLockedTurns[li] = Mathf.Max(attacker.laneLockedTurns[li], 2); break; }
                                MonsterInstance topE = null; int topSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier)
                                        {
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = topE != null && topE.data != null ? topE.data.cost : -1;
                                            int an = es.currentMonster.GetEffectiveAtk(null);
                                            int ao = topE != null ? topE.GetEffectiveAtk(null) : -1;
                                            if (topE == null || cn > co || (cn == co && (an > ao || (an == ao && es.slotIndex < topSl))))
                                            { topE = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                if (topE != null) topE.ApplyPermBuff(-4, 0);
                                revealText = "⛓️ SPARSE BOARD LOCK LANE & -4 ATK!";
                            }
                            break;

                        case 115:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.hand != null && attacker.hand.Count >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int dCnt = Mathf.Min(2, attacker.hand.Count);
                                for (int di = 0; di < dCnt; di++)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    attacker.graveyard.Add(attacker.hand[rIdx]);
                                    attacker.hand.RemoveAt(rIdx);
                                }
                                attacker.TakeLeaderDamage(12);
                                revealText = "🌿 HAND HOARD DISCARD 2 & -12 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && (attacker.hand == null || attacker.hand.Count <= 3))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.noDrawTurns = Mathf.Max(attacker.noDrawTurns, 1);
                                u.ApplyPermBuff(5, 0);
                                revealText = "🌿 LOW HAND SIEGE NO DRAW & +5 ATK!";
                            }
                            break;

                        case 116:
                            if (mode == 1 && (eventKind == "spell_cast" || eventKind == "special_card"))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.power = Mathf.Max(1, attacker.power - 1);
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                revealText = "🌊 AETHER DRAIN -1 MAX MANA & LOCK 1!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.spellsPlayedThisTurn == 0 && !attacker.hsSpecialPlayedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                var eList = new List<MonsterInstance>();
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            eList.Add(es.currentMonster);
                                eList.Sort((a, b) =>
                                {
                                    int ca = a.data != null ? a.data.cost : 0, cb = b.data != null ? b.data.cost : 0;
                                    if (cb != ca) return cb.CompareTo(ca);
                                    int aa = a.GetEffectiveAtk(null), ab = b.GetEffectiveAtk(null);
                                    if (ab != aa) return ab.CompareTo(aa);
                                    return (a.currentSlot != null ? a.currentSlot.slotIndex : 99).CompareTo(b.currentSlot != null ? b.currentSlot.slotIndex : 99);
                                });
                                for (int ti = 0; ti < Mathf.Min(2, eList.Count); ti++)
                                {
                                    var te = eList[ti];
                                    if (!te.statusImmune) te.frozenTurns = Mathf.Max(te.frozenTurns, 2);
                                    if (te.bonusAtk > 0) te.bonusAtk = 0;
                                    if (te.baseDef > te.baseDef) { te.baseDef = te.baseDef; te.currentDef = Mathf.Min(te.currentDef, te.baseDef); }
                                }
                                revealText = "❄️ MONSTER-ONLY FREEZE TOP 2 & STRIP BUFFS!";
                            }
                            break;

                        case 117:
                            if (mode == 1 && (eventKind == "summon_unit" || eventKind == "spell_cast" || eventKind == "special_card") && attacker.cardsPlayedThisTurn >= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 3);
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.statusImmune)
                                            es.currentMonster.silencedTurns = Mathf.Max(es.currentMonster.silencedTurns, 2);
                                attacker.noSacTurns = Mathf.Max(attacker.noSacTurns, 2);
                                revealText = "⚖️ T7 LOCKDOWN LOCK 3 MANA, SILENCE ALL & NO SAC!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.cardsPlayedThisTurn <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand != null)
                                {
                                    int dCnt = Mathf.Min(2, attacker.hand.Count);
                                    for (int di = 0; di < dCnt; di++)
                                    {
                                        int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                        attacker.graveyard.Add(attacker.hand[rIdx]);
                                        attacker.hand.RemoveAt(rIdx);
                                    }
                                }
                                attacker.power = Mathf.Max(1, attacker.power - 1);
                                MonsterInstance topE = null; int topSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.spellImmuneGranted)
                                        {
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = topE != null && topE.data != null ? topE.data.cost : -1;
                                            int an = es.currentMonster.GetEffectiveAtk(null);
                                            int ao = topE != null ? topE.GetEffectiveAtk(null) : -1;
                                            if (topE == null || cn > co || (cn == co && (an > ao || (an == ao && es.slotIndex < topSl))))
                                            { topE = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                if (topE != null)
                                {
                                    var bCard = topE.data;
                                    bool isTok = topE.isSummonedSpawn || bCard == null || bCard.id <= 0;
                                    topE.currentSlot?.ClearSlot();
                                    if (!isTok && attacker.deck != null) attacker.deck.Add(bCard);
                                }
                                revealText = "⚖️ T7 FAMINE DISCARD 2, -1 MAX MANA & DECK BOUNCE!";
                            }
                            break;

                        case 118:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face") && amount >= 10)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive && !attackerUnit.statusImmune)
                                    attackerUnit.disarmTurns = Mathf.Max(attackerUnit.disarmTurns, 2);
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 1);
                                revealText = "🌊 HEAVY DISARM & LOCK 1 MANA!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppHeavyAtk10Turn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.skillTaxTurns = Mathf.Max(attacker.skillTaxTurns, 2);
                                attacker.skillTaxAmt = Mathf.Max(attacker.skillTaxAmt, 1);
                                if (attacker.slots != null && attacker.laneLockedTurns != null)
                                    for (int li = 0; li < attacker.slots.Length; li++)
                                        if (attacker.slots[li] != null && !attacker.slots[li].IsOccupied)
                                        { attacker.laneLockedTurns[li] = Mathf.Max(attacker.laneLockedTurns[li], 2); break; }
                                revealText = "⛓️ TIMID SIEGE SKILL TAX +1 & LOCK LANE!";
                            }
                            break;

                        case 119:
                            if (mode == 1 && eventKind == "active_skill")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (casterUnit != null && casterUnit.IsAlive && !casterUnit.statusImmune)
                                    casterUnit.skillLockedTurns = Mathf.Max(casterUnit.skillLockedTurns, 2);
                                attacker.TakeLeaderDamage(15);
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 2);
                                revealText = "🔥 SKILL LOCK, -15 HP & LOCK 2 MANA!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppUsedSkillTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.spellTaxTurns = Mathf.Max(attacker.spellTaxTurns, 2);
                                attacker.spellTaxAmt = Mathf.Max(attacker.spellTaxAmt, 2);
                                MonsterInstance topE = null; int topSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = topE != null && topE.data != null ? topE.data.cost : -1;
                                            int an = es.currentMonster.GetEffectiveAtk(null);
                                            int ao = topE != null ? topE.GetEffectiveAtk(null) : -1;
                                            if (topE == null || cn > co || (cn == co && (an > ao || (an == ao && es.slotIndex < topSl))))
                                            { topE = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                if (topE != null)
                                {
                                    if (topE.bonusAtk > 0) topE.bonusAtk = 0;
                                    if (topE.baseDef > topE.baseDef) { topE.baseDef = topE.baseDef; topE.currentDef = Mathf.Min(topE.currentDef, topE.baseDef); }
                                }
                                revealText = "🔥 SPELL TAX +2 & STRIP TOP ENEMY BUFFS!";
                            }
                            break;

                        case 120:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face"))
                            {
                                u.hiddenStanceMode = 0; fired = true; cancelled = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (attackerUnit.data == null || attackerUnit.data.id <= 0 || attackerUnit.isSummonedSpawn)
                                        attackerUnit.currentSlot?.ClearSlot();
                                    else if (attacker.hand != null && attacker.hand.Count < 10)
                                    {
                                        var bCard = attackerUnit.data;
                                        attackerUnit.currentSlot?.ClearSlot();
                                        attacker.AddCardToHandWithBurnLimit(bCard);
                                    }
                                    else if (!attackerUnit.statusImmune)
                                        attackerUnit.frozenTurns = Mathf.Max(attackerUnit.frozenTurns, 2);
                                }
                                attacker.monsterTaxTurns = Mathf.Max(attacker.monsterTaxTurns, 2);
                                attacker.monsterTaxAmt = Mathf.Max(attacker.monsterTaxAmt, 2);
                                revealText = "🏜️ T7 SIEGE BOUNCE & MONSTER TAX +2!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppAnyAttackTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.activeCovenant != null)
                                {
                                    attacker.graveyard.Add(attacker.activeCovenant);
                                    attacker.activeCovenant = null;
                                }
                                else attacker.power = Mathf.Max(1, attacker.power - 1);
                                attacker.lockedManaNext = Mathf.Min(3, attacker.lockedManaNext + 2);
                                attacker.noDrawTurns = Mathf.Max(attacker.noDrawTurns, 1);
                                revealText = "🏜️ T7 TOTAL EMBARGO SHATTER COV, LOCK 2 & NO DRAW!";
                            }
                            break;

                        // === V5.0 PYRO (DIRECT BURN) 10 UNIQUE A/B STANCES (sid 121..130) ===
                        case 121:
                            if (mode == 1 && eventKind == "ally_died" && deadUnit != u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance ku = (attackerUnit != null && attackerUnit.IsAlive && attacker.slots != null && System.Array.Exists(attacker.slots, s => s != null && s.currentMonster == attackerUnit)) ? attackerUnit : null;
                                if (ku == null && attacker.slots != null)
                                {
                                    int topSl = 99;
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = ku != null && ku.data != null ? ku.data.cost : -1;
                                            int an = es.currentMonster.GetEffectiveAtk(null);
                                            int ao = ku != null ? ku.GetEffectiveAtk(null) : -1;
                                            if (ku == null || cn > co || (cn == co && (an > ao || (an == ao && es.slotIndex < topSl))))
                                            { ku = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                }
                                if (ku != null && !ku.statusImmune && ku.HasPassiveSubstr("Immunity to Fire") == null)
                                { ku.burnDmg = 6; ku.burnTurns = Mathf.Max(ku.burnTurns, 2); }
                                attacker.TakeLeaderDamage(6);
                                revealText = "🔥 DEATH IGNITION BURN 2R & -6 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsAllyDiedOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int mySl = u.currentSlot != null ? u.currentSlot.slotIndex : -1;
                                if (mySl >= 0 && attacker.slots != null)
                                    for (int esl = mySl - 1; esl <= mySl + 1; esl++)
                                        if (esl >= 0 && esl < attacker.slots.Length && attacker.slots[esl] != null && attacker.slots[esl].IsOccupied && attacker.slots[esl].currentMonster != null && attacker.slots[esl].currentMonster.IsAlive && !attacker.slots[esl].currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, attacker.slots[esl].currentMonster, 4, isAoe: true);
                                            if (!attacker.slots[esl].currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, attacker.slots[esl]);
                                        }
                                u.ApplyPermBuff(2, 0);
                                revealText = "🔥 ADJACENT SEAR 4 DMG & +2 ATK!";
                            }
                            break;

                        case 122:
                            if (mode == 1 && eventKind == "enemy_heal")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.leaderAntiHealTurns = Mathf.Max(attacker.leaderAntiHealTurns, 2);
                                attacker.TakeLeaderDamage(12);
                                revealText = "❄️🔥 THERMAL SHOCK ANTI-HEAL & -12 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppHealedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance wE = null; int wSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (wE == null || es.currentMonster.currentDef < wE.currentDef || (es.currentMonster.currentDef == wE.currentDef && es.slotIndex < wSl))
                                            { wE = es.currentMonster; wSl = es.slotIndex; }
                                if (wE != null)
                                {
                                    ApplyTargetDamageWithReduction(attacker, wE, 9);
                                    if (!wE.IsAlive && wE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, wE.currentSlot);
                                    else if (wE.IsAlive && !wE.statusImmune && wE.HasPassiveSubstr("Immunity to Fire") == null)
                                    { wE.burnDmg = 6; wE.burnTurns = Mathf.Max(wE.burnTurns, 2); }
                                }
                                revealText = "🔥 FROSTBURN 9 DMG & BURN 2R!";
                            }
                            break;

                        case 123:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                var cEns = new List<BoardSlot>();
                                foreach (int sl in new[] { 2, 3 })
                                    if (sl < attacker.slots.Length && attacker.slots[sl] != null && attacker.slots[sl].IsOccupied && attacker.slots[sl].currentMonster != null && attacker.slots[sl].currentMonster.IsAlive && !attacker.slots[sl].currentMonster.IsSpy)
                                        cEns.Add(attacker.slots[sl]);
                                if (cEns.Count > 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var cs in cEns)
                                    {
                                        ApplyTargetDamageWithReduction(attacker, cs.currentMonster, 10, isAoe: true);
                                        if (!cs.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, cs);
                                        else if (!cs.currentMonster.statusImmune && cs.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                        { cs.currentMonster.burnDmg = 6; cs.currentMonster.burnTurns = Mathf.Max(cs.currentMonster.burnTurns, 2); }
                                    }
                                    revealText = "🔥 CENTER ERUPTION 10 DMG & BURN 2R!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyCenter = false;
                                foreach (int sl in new[] { 2, 3 })
                                    if (sl < attacker.slots.Length && attacker.slots[sl] != null && attacker.slots[sl].IsOccupied && attacker.slots[sl].currentMonster != null && attacker.slots[sl].currentMonster.IsAlive && !attacker.slots[sl].currentMonster.IsSpy)
                                        anyCenter = true;
                                if (!anyCenter)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (int sl in new[] { 0, 1, 4, 5 })
                                        if (sl < attacker.slots.Length && attacker.slots[sl] != null && attacker.slots[sl].IsOccupied && attacker.slots[sl].currentMonster != null && attacker.slots[sl].currentMonster.IsAlive && !attacker.slots[sl].currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, attacker.slots[sl].currentMonster, 8, isAoe: true);
                                            if (!attacker.slots[sl].currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, attacker.slots[sl]);
                                        }
                                    attacker.TakeLeaderDamage(10);
                                    revealText = "🔥 FLANK SCORCH 8 DMG & -10 HP!";
                                }
                            }
                            break;

                        case 124:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                var bEns = new List<BoardSlot>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && es.currentMonster.burnTurns > 0)
                                        bEns.Add(es);
                                if (bEns.Count > 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    int bCnt = bEns.Count;
                                    foreach (var bs in bEns)
                                    {
                                        bs.currentMonster.burnTurns = 0; bs.currentMonster.burnDmg = 0;
                                        ApplyTargetDamageWithReduction(attacker, bs.currentMonster, 12, isAoe: true);
                                        if (!bs.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, bs);
                                    }
                                    attacker.TakeLeaderDamage(Mathf.Min(24, bCnt * 8));
                                    revealText = $"💥 BURN DETONATION 12 DMG & -{Mathf.Min(24, bCnt * 8)} HP!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyBurn = false;
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && es.currentMonster.burnTurns > 0)
                                        anyBurn = true;
                                if (!anyBurn)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                        { es.currentMonster.burnDmg = 6; es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, 2); }
                                    u.ApplyPermBuff(4, 0);
                                    revealText = "🔥 MASS IGNITION BURN ALL 2R & +4 ATK!";
                                }
                            }
                            break;

                        case 125:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                var eAll = new List<BoardSlot>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        eAll.Add(es);
                                if (eAll.Count >= 3)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var es in eAll)
                                    {
                                        ApplyTargetDamageWithReduction(attacker, es.currentMonster, 10, isAoe: true);
                                        if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        else if (!es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                        { es.currentMonster.burnDmg = 6; es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, 2); }
                                    }
                                    revealText = "🔥 SWARM EMBERSTORM 10 AoE & BURN 2R!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                var eAll = new List<BoardSlot>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        eAll.Add(es);
                                if (eAll.Count <= 2)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    attacker.TakeLeaderDamage(22);
                                    foreach (var es in eAll)
                                    {
                                        es.currentMonster.bonusReflectPct = 0;
                                        es.currentMonster.bonusReflectFlat = 0;
                                        es.currentMonster.bonusEvasionPct = 0;
                                    }
                                    revealText = "🔥 EXPOSED THRONE -22 HP & STRIP REFLECT/EVASION!";
                                }
                            }
                            break;

                        case 126:
                            if (mode == 1 && eventKind == "face_dmg_taken")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, 12, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        }
                                attacker.TakeLeaderDamage(18);
                                revealText = "🔥 PYRE RETALIATION 12 AoE & -18 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsFaceDmgTakenTurn == 0)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(9, 0);
                                for (int bi = 0; bi < 3; bi++)
                                {
                                    var poolB = new List<BoardSlot>();
                                    if (attacker.slots != null)
                                        foreach (var es in attacker.slots)
                                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                                poolB.Add(es);
                                    int pick = UnityEngine.Random.Range(0, poolB.Count + 1);
                                    if (pick < poolB.Count)
                                    {
                                        ApplyTargetDamageWithReduction(attacker, poolB[pick].currentMonster, 8);
                                        if (!poolB[pick].currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, poolB[pick]);
                                    }
                                    else attacker.TakeLeaderDamage(8);
                                }
                                revealText = "🔥 UNTOUCHED MAGE +9 ATK & 3x8 FIRE BOLTS!";
                            }
                            break;

                        case 127:
                            if (mode == 1 && eventKind == "enemy_died")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster != deadUnit && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, 14, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        }
                                attacker.TakeLeaderDamage(20);
                                revealText = "☄️ CORPSE PYRE 14 AoE & -20 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppEnemyDiedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, 14, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                            else if (!es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                            { es.currentMonster.burnDmg = 6; es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, 2); }
                                        }
                                attacker.TakeLeaderDamage(25);
                                revealText = "☀️ T7 SOLAR WRATH 14 AoE, -25 HP & BURN 2R!";
                            }
                            break;

                        case 128:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 8);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                    else if (attackerUnit.IsAlive && !attackerUnit.statusImmune)
                                    {
                                        if (attackerUnit.HasPassiveSubstr("Immunity to Fire") == null)
                                        { attackerUnit.burnDmg = 6; attackerUnit.burnTurns = Mathf.Max(attackerUnit.burnTurns, 2); }
                                        attackerUnit.vulnerableTurns = Mathf.Max(attackerUnit.vulnerableTurns, 1);
                                    }
                                }
                                revealText = "🔥 BRIAR FLAME 8 DMG, BURN 2R & VULNERABLE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsAttackedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance topD = null; int topSl = 99;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int dn = es.currentMonster.baseDef;
                                            int doOld = topD != null ? topD.baseDef : -1;
                                            int cn = es.currentMonster.data != null ? es.currentMonster.data.cost : 0;
                                            int co = topD != null && topD.data != null ? topD.data.cost : -1;
                                            if (topD == null || dn > doOld || (dn == doOld && (cn > co || (cn == co && es.slotIndex < topSl))))
                                            { topD = es.currentMonster; topSl = es.slotIndex; }
                                        }
                                if (topD != null)
                                {
                                    int dmgD = Mathf.Clamp(StrictRoundPct(topD.baseDef, 30), 8, 18);
                                    ApplyTargetDamageWithReduction(attacker, topD, dmgD);
                                    if (!topD.IsAlive && topD.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topD.currentSlot);
                                }
                                revealText = "🔥 TANK MELT 30% MAX DEF DMG!";
                            }
                            break;

                        case 129:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.currentSlot != null && (unit.currentSlot.slotIndex == 0 || unit.currentSlot.slotIndex == 5))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                ApplyTargetDamageWithReduction(attacker, unit, 14);
                                if (!unit.IsAlive) HandleSpellMonsterDeath(attacker, defender, unit.currentSlot);
                                attacker.TakeLeaderDamage(12);
                                revealText = "🔥 OUTER EDGE TRAP 14 DMG & -12 HP!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.currentSlot != null && unit.currentSlot.slotIndex >= 1 && unit.currentSlot.slotIndex <= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int slS = unit.currentSlot.slotIndex;
                                ApplyTargetDamageWithReduction(attacker, unit, 10);
                                if (!unit.IsAlive) HandleSpellMonsterDeath(attacker, defender, unit.currentSlot);
                                else if (!unit.statusImmune && unit.HasPassiveSubstr("Immunity to Fire") == null)
                                { unit.burnDmg = 6; unit.burnTurns = Mathf.Max(unit.burnTurns, 2); }
                                if (attacker.slots != null)
                                    foreach (int asl in new[] { slS - 1, slS + 1 })
                                        if (asl >= 0 && asl < attacker.slots.Length && attacker.slots[asl] != null && attacker.slots[asl].IsOccupied && attacker.slots[asl].currentMonster != null && attacker.slots[asl].currentMonster.IsAlive && !attacker.slots[asl].currentMonster.IsSpy)
                                        {
                                            ApplyTargetDamageWithReduction(attacker, attacker.slots[asl].currentMonster, 8, isAoe: true);
                                            if (!attacker.slots[asl].currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, attacker.slots[asl]);
                                            else if (!attacker.slots[asl].currentMonster.statusImmune && attacker.slots[asl].currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                            { attacker.slots[asl].currentMonster.burnDmg = 6; attacker.slots[asl].currentMonster.burnTurns = Mathf.Max(attacker.slots[asl].currentMonster.burnTurns, 2); }
                                        }
                                revealText = "🔥 INTERIOR BLAST 10/8 DMG & BURN 2R!";
                            }
                            break;

                        case 130:
                            if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.TakeLeaderDamage(30);
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Fire") == null)
                                        { es.currentMonster.burnDmg = 6; es.currentMonster.burnTurns = Mathf.Max(es.currentMonster.burnTurns, 3); }
                                revealText = "💥 T7 CORE DETONATION -30 HP & BURN ALL 3R!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int hitB = es.currentMonster.burnTurns > 0 ? 27 : 12;
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, hitB, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        }
                                attacker.TakeLeaderDamage(24);
                                revealText = "🔥 T7 INFERNO PULSE 12/27 AoE & -24 HP!";
                            }
                            break;

                        // ===== V5.0 VIPER A/B STANCES (131..140) =====
                        case 131:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face") && defender.hsOppAttacksTurn == 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.IsBarrier && !attackerUnit.statusImmune)
                                    { attackerUnit.bleedDmg = 5; attackerUnit.bleedTurns = Mathf.Max(attackerUnit.bleedTurns, 4); }
                                    attackerUnit.baseDef = Mathf.Max(1, attackerUnit.baseDef - 3);
                                    attackerUnit.currentDef = Mathf.Min(attackerUnit.currentDef, attackerUnit.baseDef);
                                }
                                revealText = "🩸 BLOOD FRENZY: BLEED 3R & -3 MAX DEF!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsOppAttacksTurn <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance top131 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top131 == null || es.currentMonster.data.tier_num > top131.data.tier_num || (es.currentMonster.data.tier_num == top131.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top131.GetEffectiveAtk(null)))
                                                top131 = es.currentMonster;
                                if (top131 != null)
                                {
                                    if (!top131.statusImmune && top131.HasPassiveSubstr("Immunity to Poison") == null) top131.poisonDmg = 3;
                                    ApplyTargetDamageWithReduction(attacker, top131, 3, isSpell: false);
                                    if (!top131.IsAlive && top131.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top131.currentSlot);
                                }
                                else attacker.TakeLeaderDamage(4);
                                revealText = "☠️ STAGNANT VENOM: POISON & 3 DMG!";
                            }
                            break;

                        case 132:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                MonsterInstance pA = null, pB = null;
                                for (int s = 0; s < attacker.slots.Length - 1; s++)
                                {
                                    var m1 = attacker.slots[s]?.currentMonster;
                                    var m2 = attacker.slots[s + 1]?.currentMonster;
                                    if (m1 != null && m1.IsAlive && !m1.IsSpy && !m1.IsBarrier && m2 != null && m2.IsAlive && !m2.IsSpy && !m2.IsBarrier)
                                    { pA = m1; pB = m2; break; }
                                }
                                if (pA == null)
                                {
                                    for (int s = 0; s < attacker.slots.Length - 1; s++)
                                    {
                                        var m1 = attacker.slots[s]?.currentMonster;
                                        var m2 = attacker.slots[s + 1]?.currentMonster;
                                        if (m1 != null && m1.IsAlive && !m1.IsSpy && m2 != null && m2.IsAlive && !m2.IsSpy)
                                        { pA = m1; pB = m2; break; }
                                    }
                                }
                                if (pA != null && pB != null)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var ex in new[] { pA, pB })
                                    {
                                        if (!ex.IsBarrier && !ex.statusImmune) ex.contagionTurns = Mathf.Max(ex.contagionTurns, 4);
                                        ApplyTargetDamageWithReduction(attacker, ex, 3, isAoe: true);
                                        if (!ex.IsAlive && ex.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, ex.currentSlot);
                                    }
                                    revealText = "🦠 CLUSTER OUTBREAK: CONTAGION 4R & 3 DMG!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool hasAdj = false;
                                for (int s = 0; s < attacker.slots.Length - 1; s++)
                                {
                                    var m1 = attacker.slots[s]?.currentMonster;
                                    var m2 = attacker.slots[s + 1]?.currentMonster;
                                    if (m1 != null && m1.IsAlive && !m1.IsSpy && m2 != null && m2.IsAlive && !m2.IsSpy)
                                    { hasAdj = true; break; }
                                }
                                if (!hasAdj)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    MonsterInstance top132 = null;
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top132 == null || es.currentMonster.data.tier_num > top132.data.tier_num || (es.currentMonster.data.tier_num == top132.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top132.GetEffectiveAtk(null)))
                                                top132 = es.currentMonster;
                                    if (top132 != null)
                                    {
                                        top132.baseDef = Mathf.Max(1, top132.baseDef - 6);
                                        top132.currentDef = Mathf.Min(top132.currentDef, top132.baseDef);
                                        if (!top132.statusImmune && top132.HasPassiveSubstr("Immunity to Poison") == null) top132.poisonDmg = 3;
                                    }
                                    else attacker.TakeLeaderDamage(8);
                                    revealText = "☠️ ISOLATED CORROSION: -6 MAX DEF & POISON!";
                                }
                            }
                            break;

                        case 133:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.currentSlot != null && attacker.slots != null)
                            {
                                int sIdx = unit.currentSlot.slotIndex;
                                var adjs133 = new List<MonsterInstance>();
                                if (sIdx - 1 >= 0 && attacker.slots[sIdx - 1]?.currentMonster != null && attacker.slots[sIdx - 1].currentMonster.IsAlive && !attacker.slots[sIdx - 1].currentMonster.IsSpy)
                                    adjs133.Add(attacker.slots[sIdx - 1].currentMonster);
                                if (sIdx + 1 < attacker.slots.Length && attacker.slots[sIdx + 1]?.currentMonster != null && attacker.slots[sIdx + 1].currentMonster.IsAlive && !attacker.slots[sIdx + 1].currentMonster.IsSpy)
                                    adjs133.Add(attacker.slots[sIdx + 1].currentMonster);
                                if (adjs133.Count > 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    if (!unit.IsBarrier && !unit.statusImmune) unit.contagionTurns = Mathf.Max(unit.contagionTurns, 4);
                                    ApplyTargetDamageWithReduction(attacker, unit, 4);
                                    if (!unit.IsAlive && unit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, unit.currentSlot);
                                    foreach (var au in adjs133)
                                        if (au.IsAlive && !au.statusImmune && au.HasPassiveSubstr("Immunity to Poison") == null) au.poisonDmg = 3;
                                    revealText = "🦠 CROWDED PLAGUE: CONTAGION & POISON NEIGHBORS!";
                                }
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.currentSlot != null && attacker.slots != null)
                            {
                                int sIdx = unit.currentSlot.slotIndex;
                                bool hasN = (sIdx - 1 >= 0 && attacker.slots[sIdx - 1]?.currentMonster != null && attacker.slots[sIdx - 1].currentMonster.IsAlive && !attacker.slots[sIdx - 1].currentMonster.IsSpy)
                                         || (sIdx + 1 < attacker.slots.Length && attacker.slots[sIdx + 1]?.currentMonster != null && attacker.slots[sIdx + 1].currentMonster.IsAlive && !attacker.slots[sIdx + 1].currentMonster.IsSpy);
                                if (!hasN)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    if (!unit.statusImmune) { unit.shiftingCurseDmg = Mathf.Max(unit.shiftingCurseDmg, 5); unit.shiftingCurseEnemyOnly = true; }
                                    unit.baseDef = Mathf.Max(1, unit.baseDef - 5);
                                    unit.currentDef = Mathf.Min(unit.currentDef, unit.baseDef);
                                    revealText = "💀 SOLITARY CURSE: SHIFTING CURSE 5 & -5 MAX DEF!";
                                }
                            }
                            break;

                        case 134:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentDef < defenderUnit.baseDef)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.IsBarrier && !attackerUnit.statusImmune)
                                    { attackerUnit.bleedDmg = 5; attackerUnit.bleedTurns = Mathf.Max(attackerUnit.bleedTurns, 4); }
                                    attackerUnit.vulnerableTurns = Mathf.Max(attackerUnit.vulnerableTurns, 1);
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 6);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "🩸 PREDATOR HEMORRHAGE: BLEED 3R, VULN & 6 DMG!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentDef >= defenderUnit.baseDef)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.statusImmune && attackerUnit.HasPassiveSubstr("Immunity to Poison") == null) attackerUnit.poisonDmg = 3;
                                    attackerUnit.baseDef = Mathf.Max(1, attackerUnit.baseDef - 8);
                                    attackerUnit.currentDef = Mathf.Min(attackerUnit.currentDef, attackerUnit.baseDef);
                                }
                                defenderUnit.ApplyPermBuff(0, 4);
                                revealText = "☠️ INTACT ARMOR VENOM: POISON, -8 MAX DEF & +4 DEF!";
                            }
                            break;

                        case 135:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                var aff135 = new List<MonsterInstance>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy
                                        && (es.currentMonster.poisonDmg > 0 || es.currentMonster.bleedDmg > 0 || es.currentMonster.contagionTurns > 0 || es.currentMonster.burnTurns > 0))
                                        aff135.Add(es.currentMonster);
                                if (aff135.Count > 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var eu in aff135)
                                    {
                                        int distCnt = (eu.poisonDmg > 0 ? 1 : 0) + (eu.bleedDmg > 0 ? 1 : 0) + (eu.contagionTurns > 0 ? 1 : 0) + (eu.burnTurns > 0 ? 1 : 0);
                                        int tickD = (eu.poisonDmg > 0 ? 3 : 0) + (eu.contagionTurns > 0 ? 2 : 0) + (eu.burnTurns > 0 ? 6 : 0);
                                        if (tickD > 0 && eu.IsAlive) ApplyTargetDamageWithReduction(attacker, eu, tickD, isSpell: false);
                                        if (distCnt >= 2 && eu.IsAlive)
                                        {
                                            eu.baseDef = Mathf.Max(1, eu.baseDef - 6);
                                            eu.currentDef = Mathf.Min(eu.currentDef, eu.baseDef);
                                            ApplyTargetDamageWithReduction(attacker, eu, 8, isSpell: false);
                                        }
                                        if (!eu.IsAlive && eu.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, eu.currentSlot);
                                    }
                                    revealText = "☣️ PANDEMIC ACCELERATION: EXTRA DoT TICK & CORRODE!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyAff = false;
                                var list135 = new List<MonsterInstance>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                    {
                                        list135.Add(es.currentMonster);
                                        if (es.currentMonster.poisonDmg > 0 || es.currentMonster.bleedDmg > 0 || es.currentMonster.contagionTurns > 0 || es.currentMonster.burnTurns > 0)
                                            anyAff = true;
                                    }
                                if (!anyAff)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    list135.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                    if (list135.Count > 0)
                                    {
                                        var t1 = list135[0];
                                        if (!t1.statusImmune && t1.HasPassiveSubstr("Immunity to Poison") == null) t1.poisonDmg = 3;
                                        if (!t1.IsBarrier && !t1.statusImmune) t1.contagionTurns = Mathf.Max(t1.contagionTurns, 4);
                                        var t2 = list135.Count >= 2 ? list135[1] : t1;
                                        if (!t2.IsBarrier && !t2.statusImmune) { t2.bleedDmg = 5; t2.bleedTurns = Mathf.Max(t2.bleedTurns, 4); }
                                    }
                                    else attacker.TakeLeaderDamage(16);
                                    revealText = "🦠 FRESH OUTBREAK: POISON, CONTAGION & BLEED!";
                                }
                            }
                            break;

                        case 136:
                            if (mode == 1 && eventKind == "spell_cast")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance top136 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            if (!es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null) es.currentMonster.poisonDmg = 3;
                                            if (top136 == null || es.currentMonster.data.tier_num > top136.data.tier_num || (es.currentMonster.data.tier_num == top136.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top136.GetEffectiveAtk(null)))
                                                top136 = es.currentMonster;
                                        }
                                attacker.leaderAntiHealTurns = Mathf.Max(attacker.leaderAntiHealTurns, 2);
                                if (top136 != null)
                                {
                                    top136.baseDef = Mathf.Max(1, top136.baseDef - 12);
                                    top136.currentDef = Mathf.Min(top136.currentDef, top136.baseDef);
                                }
                                revealText = "☠️ TOXIC ARCANA: POISON ALL, ANTI-HEAL & -12 MAX DEF!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!unit.IsBarrier && !unit.statusImmune) unit.contagionTurns = Mathf.Max(unit.contagionTurns, 4);
                                if (!unit.statusImmune) unit.sleepTurns = Mathf.Max(unit.sleepTurns, 2);
                                MonsterInstance partner136 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster != unit && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (partner136 == null || es.currentMonster.data.tier_num > partner136.data.tier_num || (es.currentMonster.data.tier_num == partner136.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > partner136.GetEffectiveAtk(null)))
                                                partner136 = es.currentMonster;
                                if (partner136 != null)
                                {
                                    unit.sharedPainTurns = Mathf.Max(unit.sharedPainTurns, 2);
                                    partner136.sharedPainTurns = Mathf.Max(partner136.sharedPainTurns, 2);
                                }
                                else if (!unit.statusImmune && unit.HasPassiveSubstr("Immunity to Poison") == null)
                                    unit.poisonDmg = 3;
                                revealText = "💤 PLAGUE OF ARRIVAL: CONTAGION, SLEEP & SHARED PAIN!";
                            }
                            break;

                        case 137:
                            if (mode == 1 && eventKind == "ally_dmg_taken")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            var eu = es.currentMonster;
                                            if (!eu.statusImmune && eu.HasPassiveSubstr("Immunity to Poison") == null) eu.poisonDmg = 3;
                                            if (!eu.IsBarrier && !eu.statusImmune) eu.contagionTurns = Mathf.Max(eu.contagionTurns, 4);
                                            int cut = Mathf.Max(1, StrictRoundPct(eu.baseDef, 25));
                                            eu.baseDef = Mathf.Max(1, eu.baseDef - cut);
                                            eu.currentDef = Mathf.Min(eu.currentDef, eu.baseDef);
                                            int distCnt = (eu.poisonDmg > 0 ? 1 : 0) + (eu.bleedDmg > 0 ? 1 : 0) + (eu.contagionTurns > 0 ? 1 : 0) + (eu.burnTurns > 0 ? 1 : 0);
                                            if (distCnt >= 2 && eu.IsAlive)
                                            {
                                                ApplyTargetDamageWithReduction(attacker, eu, 10, isAoe: true);
                                                if (!eu.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                            }
                                        }
                                revealText = "☣️ T7 PANDEMIC RETRIBUTION: POISON, CONTAGION & -25% MAX DEF!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsAllyDmgTakenOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance affTop = null;
                                var all137 = new List<MonsterInstance>();
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            var eu = es.currentMonster;
                                            all137.Add(eu);
                                            if (eu.poisonDmg > 0 || eu.bleedDmg > 0 || eu.contagionTurns > 0 || eu.burnTurns > 0)
                                                if (affTop == null || eu.data.tier_num > affTop.data.tier_num || (eu.data.tier_num == affTop.data.tier_num && eu.GetEffectiveAtk(null) > affTop.GetEffectiveAtk(null)))
                                                    affTop = eu;
                                        }
                                if (affTop != null)
                                {
                                    ApplyTargetDamageWithReduction(attacker, affTop, Mathf.Max(affTop.currentDef, affTop.baseDef, 999));
                                    if (!affTop.IsAlive && affTop.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, affTop.currentSlot);
                                }
                                else
                                {
                                    all137.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                    for (int i = 0; i < Mathf.Min(2, all137.Count); i++)
                                    {
                                        var eu = all137[i];
                                        if (!eu.statusImmune && eu.HasPassiveSubstr("Immunity to Poison") == null) eu.poisonDmg = 3;
                                        if (!eu.IsBarrier && !eu.statusImmune) { eu.bleedDmg = 5; eu.bleedTurns = Mathf.Max(eu.bleedTurns, 4); }
                                        if (!eu.statusImmune) eu.sleepTurns = Mathf.Max(eu.sleepTurns, 2);
                                    }
                                }
                                attacker.TakeLeaderDamage(18);
                                attacker.leaderAntiHealTurns = Mathf.Max(attacker.leaderAntiHealTurns, 2);
                                revealText = "💀 T7 SILENT PLAGUE: EXECUTE AFFLICTED & -18 HP ANTI-HEAL!";
                            }
                            break;

                        case 138:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && (defenderUnit.currentSlot.slotIndex == 2 || defenderUnit.currentSlot.slotIndex == 3))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.IsBarrier && !attackerUnit.statusImmune) { attackerUnit.bleedDmg = 5; attackerUnit.bleedTurns = Mathf.Max(attackerUnit.bleedTurns, 4); }
                                    if (!attackerUnit.statusImmune && attackerUnit.HasPassiveSubstr("Immunity to Poison") == null) attackerUnit.poisonDmg = 3;
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 6);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "🩸 CENTER VENOM TRAP: BLEED 3R, POISON & 6 DMG!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && defenderUnit.currentSlot.slotIndex != 2 && defenderUnit.currentSlot.slotIndex != 3)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.IsBarrier && !attackerUnit.statusImmune) attackerUnit.contagionTurns = Mathf.Max(attackerUnit.contagionTurns, 4);
                                    attackerUnit.baseDef = Mathf.Max(1, attackerUnit.baseDef - 6);
                                    attackerUnit.currentDef = Mathf.Min(attackerUnit.currentDef, attackerUnit.baseDef);
                                    if (attackerUnit.currentSlot != null && attacker.slots != null)
                                    {
                                        int aIdx = attackerUnit.currentSlot.slotIndex;
                                        foreach (int adj in new[] { aIdx - 1, aIdx + 1 })
                                            if (adj >= 0 && adj < attacker.slots.Length && attacker.slots[adj]?.currentMonster != null && attacker.slots[adj].currentMonster.IsAlive && !attacker.slots[adj].currentMonster.IsSpy)
                                            {
                                                var nb = attacker.slots[adj].currentMonster;
                                                ApplyTargetDamageWithReduction(attacker, nb, 4, isAoe: true);
                                                if (!nb.IsAlive) HandleSpellMonsterDeath(attacker, defender, attacker.slots[adj]);
                                            }
                                    }
                                }
                                revealText = "🦠 FLANK CONTAGION: CONTAGION, -6 MAX DEF & 4 SPLASH!";
                            }
                            break;

                        case 139:
                            if (mode == 1 && ((eventKind == "ally_dmg_taken" && defenderUnit == u && u.hsDmgTakenOppTurn >= 15) || (eventKind == "self_died_hs" && deadUnit == u)))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                var list139 = new List<MonsterInstance>();
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            if (!es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null) es.currentMonster.poisonDmg = 3;
                                            list139.Add(es.currentMonster);
                                        }
                                list139.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                for (int i = 0; i < Mathf.Min(2, list139.Count); i++)
                                {
                                    list139[i].baseDef = Mathf.Max(1, list139[i].baseDef - 8);
                                    list139[i].currentDef = Mathf.Min(list139[i].currentDef, list139[i].baseDef);
                                }
                                attacker.TakeLeaderDamage(12);
                                revealText = "☠️ TOXIC GLAND RUPTURE: POISON ALL, -8 MAX DEF & -12 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive && u.hsDmgTakenOppTurn < 15)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                var list139 = new List<MonsterInstance>();
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            list139.Add(es.currentMonster);
                                list139.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                if (list139.Count > 0)
                                {
                                    var t1 = list139[0];
                                    if (!t1.IsBarrier && !t1.statusImmune) { t1.bleedDmg = 5; t1.bleedTurns = Mathf.Max(t1.bleedTurns, 4); }
                                    if (!t1.statusImmune) t1.sleepTurns = Mathf.Max(t1.sleepTurns, 2);
                                    var t2 = list139.Count >= 2 ? list139[1] : t1;
                                    if (!t2.statusImmune) { t2.shiftingCurseDmg = Mathf.Max(t2.shiftingCurseDmg, 6); t2.shiftingCurseEnemyOnly = true; }
                                }
                                revealText = "💤 CREEPING BLIGHT: BLEED, SLEEP & SHIFTING CURSE 6!";
                            }
                            break;

                        case 140:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face") && defender.hsOppFirstInit == 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            if (!es.currentMonster.IsBarrier && !es.currentMonster.statusImmune) { es.currentMonster.bleedDmg = 5; es.currentMonster.bleedTurns = Mathf.Max(es.currentMonster.bleedTurns, 4); }
                                            es.currentMonster.vulnerableTurns = Mathf.Max(es.currentMonster.vulnerableTurns, 1);
                                        }
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    int cut = Mathf.Max(1, StrictRoundPct(attackerUnit.baseDef, 40));
                                    attackerUnit.baseDef = Mathf.Max(1, attackerUnit.baseDef - cut);
                                    attackerUnit.currentDef = Mathf.Min(attackerUnit.currentDef, attackerUnit.baseDef);
                                }
                                attacker.TakeLeaderDamage(20);
                                revealText = "🩸 T7 FIRST-STRIKE HEMOTOXIN: BLEED+VULN ALL, -40% DEF & -20 HP!";
                            }
                            else if (mode == 2 && (((eventKind == "spell_cast" || eventKind == "active_skill") && defender.hsOppFirstInit == 2) || (eventKind == "opp_end_turn" && defender.hsOppFirstInit == 0)))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.slots != null)
                                {
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            if (!es.currentMonster.statusImmune && es.currentMonster.HasPassiveSubstr("Immunity to Poison") == null) es.currentMonster.poisonDmg = 3;
                                            if (!es.currentMonster.IsBarrier && !es.currentMonster.statusImmune) es.currentMonster.contagionTurns = Mathf.Max(es.currentMonster.contagionTurns, 4);
                                        }
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            var eu = es.currentMonster;
                                            int td = (eu.poisonDmg > 0 ? 3 : 0) + (eu.contagionTurns > 0 ? 2 : 0) + (eu.burnTurns > 0 ? 6 : 0);
                                            if (td > 0)
                                            {
                                                ApplyTargetDamageWithReduction(attacker, eu, td, isSpell: false);
                                                if (!eu.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                            }
                                        }
                                }
                                attacker.TakeLeaderDamage(22);
                                attacker.leaderAntiHealTurns = Mathf.Max(attacker.leaderAntiHealTurns, 2);
                                revealText = "☣️ T7 FIRST-CAST PANDEMIC: POISON, CONTAGION, EXTRA TICK & -22 HP!";
                            }
                            break;

                        // ===== V5.0 BASTION A/B STANCES (141..150) =====
                        case 141:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face") && amount > u.GetEffectiveAtk(null))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.hsTempDmgReduceFlat = Mathf.Max(u.hsTempDmgReduceFlat, 4);
                                MonsterInstance wk141 = null;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                            if (wk141 == null || ds.currentMonster.currentDef < wk141.currentDef) wk141 = ds.currentMonster;
                                if (wk141 != null) wk141.ApplyPermBuff(0, 5);
                                revealText = "🛡️ STRONG-FOE BULWARK: -4 DMG REDUCE & +5 DEF!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsOppStrongerAtkSeen)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(0, 4);
                                u.tauntGranted = true;
                                MonsterInstance top141 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top141 == null || es.currentMonster.data.tier_num > top141.data.tier_num || (es.currentMonster.data.tier_num == top141.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top141.GetEffectiveAtk(null)))
                                                top141 = es.currentMonster;
                                if (top141 != null) { ApplyTargetDamageWithReduction(attacker, top141, 4); if (!top141.IsAlive && top141.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top141.currentSlot); }
                                else attacker.TakeLeaderDamage(4);
                                revealText = "🛡️ TIMID FORTRESS: +4 DEF, TAUNT & 4 DMG!";
                            }
                            break;

                        case 142:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.GetOccupiedSlotCount() > defender.GetOccupiedSlotCount())
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                            ds.currentMonster.ApplyPermBuff(0, 3);
                                u.bonusReflectPct = Mathf.Max(u.bonusReflectPct, 50);
                                revealText = "🛡️ OUTNUMBERED WALL: ALL +3 DEF & 50% REFLECT!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.GetOccupiedSlotCount() <= defender.GetOccupiedSlotCount())
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(0, 6);
                                int d142 = Mathf.Clamp(StrictRoundPct(u.currentDef, 25), 4, 12);
                                MonsterInstance top142 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top142 == null || es.currentMonster.GetEffectiveAtk(null) > top142.GetEffectiveAtk(null)) top142 = es.currentMonster;
                                if (top142 != null) { ApplyTargetDamageWithReduction(attacker, top142, d142); if (!top142.IsAlive && top142.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top142.currentSlot); }
                                else attacker.TakeLeaderDamage(d142);
                                revealText = $"🛡️ FORTIFY COUNTER: +6 DEF & {d142} DMG!";
                            }
                            break;

                        case 143:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && !defenderUnit.IsBarrier && !defenderUnit.HasActiveTaunt())
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defenderUnit.hsTempHitCap = 8;
                                u.ApplyPermBuff(0, 5);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 7);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "🛡️ BREACH GUARD: CAP 8 DMG, +5 DEF & 7 COUNTER!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppAttackedUnprotectedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                bool anyProt = false;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && (ds.currentMonster.IsBarrier || ds.currentMonster.HasActiveTaunt()))
                                        { ds.currentMonster.ApplyPermBuff(0, 6); anyProt = true; }
                                if (!anyProt && u.IsAlive) u.ApplyPermBuff(0, 6);
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && !ds.IsOccupied)
                                        {
                                            var wd = new CardData { id = 9901, name = "Stone Wall", cardType = CardType.Monster, role = "Barrier", is_barrier = true, atk = 0, def = 14, cost = 1 };
                                            var wi = new MonsterInstance(wd, GameManager.Instance != null ? GameManager.Instance.currentTurn : 1) { spyArtResource = "Tokens/token_stone_wall", tauntGranted = true };
                                            ds.PlaceMonster(wi);
                                            break;
                                        }
                                revealText = "🧱 LINE FORTIFY: +6 DEF & STONE WALL 0/14 TAUNT!";
                            }
                            break;

                        case 144:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defender.slots != null)
                            {
                                int maxA = int.MinValue;
                                foreach (var ds in defender.slots)
                                    if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        maxA = Mathf.Max(maxA, ds.currentMonster.GetEffectiveAtk(null));
                                if (defenderUnit.GetEffectiveAtk(null) >= maxA)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defenderUnit.ApplyPermBuff(0, 8);
                                    if (attackerUnit != null && attackerUnit.IsAlive)
                                    {
                                        int cDmg = Mathf.Max(1, StrictRoundPct(amount, 50));
                                        ApplyTargetDamageWithReduction(attacker, attackerUnit, cDmg);
                                        if (!attackerUnit.IsAlive)
                                        {
                                            cancelled = true;
                                            if (attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                        }
                                    }
                                    revealText = "🔥 APEX COUNTER: +8 DEF & 50% ATK RECOIL!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppAttackedTopAtkTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(0, 10);
                                u.spellImmuneTempTurns = Mathf.Max(u.spellImmuneTempTurns, 1);
                                int uSl = u.currentSlot != null ? u.currentSlot.slotIndex : -1;
                                MonsterInstance oppU = (uSl >= 0 && attacker.slots != null && uSl < attacker.slots.Length && attacker.slots[uSl]?.currentMonster != null && attacker.slots[uSl].currentMonster.IsAlive && !attacker.slots[uSl].currentMonster.IsSpy) ? attacker.slots[uSl].currentMonster : null;
                                if (oppU != null) { ApplyTargetDamageWithReduction(attacker, oppU, 10); if (!oppU.IsAlive) HandleSpellMonsterDeath(attacker, defender, attacker.slots[uSl]); }
                                else attacker.TakeLeaderDamage(10);
                                revealText = "🛡️ UNTOUCHED APEX: +10 DEF, SPELL IMMUNE & 10 DMG!";
                            }
                            break;

                        case 145:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.hsCombatHitsOppTurn >= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                defenderUnit.ApplyPermBuff(0, 14);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.statusImmune && attackerUnit.HasPassiveSubstr("Immunity to Freeze") == null) attackerUnit.frozenTurns = Mathf.Max(attackerUnit.frozenTurns, 2);
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 10);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "❄️ ANTI-FOCUS BASTION: +14 DEF, FREEZE & 10 DMG!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppFocusFiredTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                var al145 = new List<MonsterInstance>();
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        { ds.currentMonster.ApplyPermBuff(0, 5); al145.Add(ds.currentMonster); }
                                al145.Sort((a, b) => a.currentDef.CompareTo(b.currentDef));
                                for (int i = 0; i < Mathf.Min(2, al145.Count); i++) al145[i].undyingTurns = Mathf.Max(al145[i].undyingTurns, 1);
                                revealText = "🛡️ UNIFIED WALL: ALL +5 DEF & 2 SURVIVAL SHIELDS!";
                            }
                            break;

                        case 146:
                            if (mode == 1 && eventKind == "ally_dmg_taken" && defenderUnit != null && (!defenderUnit.IsAlive || defenderUnit.currentDef * 2 < defenderUnit.baseDef))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        { ds.currentMonster.ApplyPermBuff(0, 8); ds.currentMonster.hsTempDmgReduceFlat = Mathf.Max(ds.currentMonster.hsTempDmgReduceFlat, 5); }
                                int d146 = Mathf.Min(22, Mathf.Max(1, StrictRoundPct(u.currentDef, 50)));
                                MonsterInstance top146 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top146 == null || es.currentMonster.data.tier_num > top146.data.tier_num || (es.currentMonster.data.tier_num == top146.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top146.GetEffectiveAtk(null)))
                                                top146 = es.currentMonster;
                                if (top146 != null) { ApplyTargetDamageWithReduction(attacker, top146, d146); if (!top146.IsAlive && top146.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top146.currentSlot); }
                                revealText = $"🏰 BESIEGED CITADEL: ALL +8 DEF/-5 RED & {d146} DMG!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppBroke50PctTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                u.ApplyPermBuff(0, 10);
                                u.bonusReflectPct = Mathf.Max(u.bonusReflectPct, 50);
                                MonsterInstance top146 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top146 == null || es.currentMonster.data.tier_num > top146.data.tier_num || (es.currentMonster.data.tier_num == top146.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top146.GetEffectiveAtk(null)))
                                                top146 = es.currentMonster;
                                if (top146 != null) { ApplyTargetDamageWithReduction(attacker, top146, 16); if (!top146.IsAlive && top146.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top146.currentSlot); }
                                attacker.TakeLeaderDamage(16);
                                revealText = "🛡️ UNBROKEN WALL: +10 DEF, 50% REFLECT & 16/16 DMG!";
                            }
                            break;

                        case 147:
                            if (mode == 1 && (eventKind == "ally_dmg_taken" || eventKind == "face_dmg_taken") && defender.hsTotalOppDmgTurn >= 25)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        { ds.currentMonster.ApplyPermBuff(0, 10); ds.currentMonster.bonusReflectPct = Mathf.Max(ds.currentMonster.bonusReflectPct, 50); }
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        { ApplyTargetDamageWithReduction(attacker, es.currentMonster, 20, isAoe: true); if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es); }
                                attacker.TakeLeaderDamage(20);
                                revealText = "🏔️ T7 MOUNTAIN RECOIL: ALL +10 DEF/50% REF & 20 AoE/FACE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsTotalOppDmgTurn < 25)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int d147 = Mathf.Clamp(StrictRoundPct(u.baseDef, 50), 18, 30);
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        { ApplyTargetDamageWithReduction(attacker, es.currentMonster, d147, isAoe: true); if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es); }
                                u.tauntGranted = true;
                                u.spellImmuneTempTurns = Mathf.Max(u.spellImmuneTempTurns, 1);
                                u.undyingTurns = Mathf.Max(u.undyingTurns, 1);
                                revealText = $"🏔️ T7 FORTRESS CRUSH: {d147} AoE, TAUNT, SPELL IMM & SURVIVAL!";
                            }
                            break;

                        case 148:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && defenderUnit.currentSlot.slotIndex <= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    for (int i = 0; i <= 2 && i < defender.slots.Length; i++)
                                        if (defender.slots[i]?.currentMonster != null && defender.slots[i].currentMonster.IsAlive)
                                            defender.slots[i].currentMonster.ApplyPermBuff(0, 6);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    if (!attackerUnit.statusImmune && attackerUnit.HasPassiveSubstr("Immunity to Freeze") == null) attackerUnit.frozenTurns = Mathf.Max(attackerUnit.frozenTurns, 2);
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 6);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "❄️ LEFT FLANK BASTION: +6 DEF, FREEZE & 6 DMG!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && defenderUnit.currentSlot.slotIndex >= 3)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    for (int i = 3; i < defender.slots.Length; i++)
                                        if (defender.slots[i]?.currentMonster != null && defender.slots[i].currentMonster.IsAlive)
                                            defender.slots[i].currentMonster.ApplyPermBuff(0, 6);
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    attackerUnit.disarmTurns = Mathf.Max(attackerUnit.disarmTurns, 2);
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, 6);
                                    if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot);
                                }
                                revealText = "🛡️ RIGHT FLANK BASTION: +6 DEF, DISARM & 6 DMG!";
                            }
                            break;

                        case 149:
                            if (mode == 1 && ((eventKind == "ally_dmg_taken" && defenderUnit == u && u.hsDirectHitsOppTurn >= 2) || (eventKind == "self_died_hs" && deadUnit == u)))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (u.IsAlive) u.HealDefense(18);
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            if (!es.currentMonster.IsBarrier) es.currentMonster.ApplyPermBuff(-4, 0);
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, 8, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                        }
                                revealText = "⚡ SIEGE SHOCKWAVE: +18 DEF, ALL -4 ATK & 8 AoE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive && u.hsDirectHitsOppTurn <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                var al149 = new List<MonsterInstance>();
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive) al149.Add(ds.currentMonster);
                                al149.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                for (int i = 0; i < Mathf.Min(2, al149.Count); i++) { al149[i].ApplyPermBuff(0, 8); al149[i].bonusReflectPct = Mathf.Max(al149[i].bonusReflectPct, 50); }
                                MonsterInstance top149 = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (top149 == null || es.currentMonster.data.tier_num > top149.data.tier_num || (es.currentMonster.data.tier_num == top149.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > top149.GetEffectiveAtk(null)))
                                                top149 = es.currentMonster;
                                if (top149 != null) { ApplyTargetDamageWithReduction(attacker, top149, 12); if (!top149.IsAlive && top149.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, top149.currentSlot); }
                                revealText = "⚡ RESERVE AEGIS: TOP 2 +8 DEF/50% REF & 12 DMG!";
                            }
                            break;

                        case 150:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face" || eventKind == "summon_unit" || eventKind == "spell_cast" || eventKind == "special_card") && defender.hsOppAnyAttackTurn && defender.hsOppPlayedCardTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        { ds.currentMonster.ApplyPermBuff(0, 10); ds.currentMonster.undyingTurns = Mathf.Max(ds.currentMonster.undyingTurns, 1); }
                                MonsterInstance topNb = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        {
                                            int hit150 = es.currentMonster.hsDidAttackTurn ? 25 : 15;
                                            ApplyTargetDamageWithReduction(attacker, es.currentMonster, hit150, isAoe: true);
                                            if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es);
                                            else if (!es.currentMonster.IsBarrier && (topNb == null || es.currentMonster.data.tier_num > topNb.data.tier_num || (es.currentMonster.data.tier_num == topNb.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topNb.GetEffectiveAtk(null))))
                                                topNb = es.currentMonster;
                                        }
                                if (topNb != null) topNb.disarmTurns = Mathf.Max(topNb.disarmTurns, 2);
                                revealText = "🏰 T7 BREAK ALL-OUT: ALL +10 DEF/SURV, 15/25 AoE & DISARM!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !(defender.hsOppAnyAttackTurn && defender.hsOppPlayedCardTurn))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int spawned = 0;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && !ds.IsOccupied && spawned < 2)
                                        {
                                            var wd = new CardData { id = 9901, name = "Stone Wall", cardType = CardType.Monster, role = "Barrier", is_barrier = true, atk = 0, def = 18, cost = 1 };
                                            var wi = new MonsterInstance(wd, GameManager.Instance != null ? GameManager.Instance.currentTurn : 1) { spyArtResource = "Tokens/token_stone_wall", tauntGranted = true };
                                            ds.PlaceMonster(wi);
                                            spawned++;
                                        }
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive)
                                        { ds.currentMonster.bonusReflectPct = Mathf.Max(ds.currentMonster.bonusReflectPct, 50); ds.currentMonster.spellImmuneTempTurns = Mathf.Max(ds.currentMonster.spellImmuneTempTurns, 1); }
                                attacker.TakeLeaderDamage(22);
                                revealText = "🏰 T7 IRON CITADEL: 2 WALLS, ALL 50% REF/SPELL IMM & -22 HP!";
                            }
                            break;

                        // ===== V5.0 MIRAGE A/B STANCES (151..160) =====
                        case 151:
                            if (mode == 1 && eventKind == "extra_draw")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.deck != null && attacker.deck.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var rc = attacker.deck[UnityEngine.Random.Range(0, attacker.deck.Count)];
                                    if (rc != null)
                                    {
                                        var cp = rc.Clone();
                                        cp.cost = Mathf.Max(cp.cardType == CardType.Spell ? 0 : 1, cp.cost - 1);
                                        defender.AddCardToHandWithBurnLimit(cp);
                                        defender.copiedHandCards.Add(cp);
                                    }
                                }
                                revealText = "🪞 MIRROR SUPPLY: COPIED OPP DECK CARD (-1 MANA)!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppExtraDrawTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!u.IsBarrier) u.stealthGranted = true;
                                u.ApplyPermBuff(3, 0);
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    int minC = int.MaxValue;
                                    foreach (var hc in attacker.hand) if (hc != null) minC = Mathf.Min(minC, hc.cost);
                                    var pool = new List<CardData>();
                                    foreach (var hc in attacker.hand) if (hc != null && hc.cost == minC) pool.Add(hc);
                                    if (pool.Count > 0)
                                    {
                                        var cp = pool[UnityEngine.Random.Range(0, pool.Count)].Clone();
                                        defender.AddCardToHandWithBurnLimit(cp);
                                        defender.copiedHandCards.Add(cp);
                                    }
                                }
                                revealText = "👻 WATCHER STEALTH: STEALTH, +3 ATK & COPY CHEAPEST!";
                            }
                            break;

                        case 152:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                MonsterInstance topB = null;
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy
                                        && (es.currentMonster.bonusAtk > 0 || (es.currentMonster.data != null && es.currentMonster.baseDef > es.currentMonster.data.def)))
                                        if (topB == null || es.currentMonster.data.tier_num > topB.data.tier_num || (es.currentMonster.data.tier_num == topB.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topB.GetEffectiveAtk(null)))
                                            topB = es.currentMonster;
                                if (topB != null)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    int stA = Mathf.Min(6, Mathf.Max(0, topB.bonusAtk));
                                    int stD = topB.data != null ? Mathf.Min(6, Mathf.Max(0, topB.baseDef - topB.data.def)) : 0;
                                    if (stA > 0) topB.bonusAtk = Mathf.Max(0, topB.bonusAtk - stA);
                                    if (stD > 0) { topB.baseDef = Mathf.Max(1, topB.baseDef - stD); topB.currentDef = Mathf.Min(topB.currentDef, topB.baseDef); }
                                    if (stA > 0 || stD > 0) u.ApplyPermBuff(stA, stD);
                                    revealText = $"🎭 BUFF HEIST: STOLE +{stA}/+{stD} PERM STATS!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyB = false;
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy
                                        && (es.currentMonster.bonusAtk > 0 || (es.currentMonster.data != null && es.currentMonster.baseDef > es.currentMonster.data.def)))
                                        anyB = true;
                                if (!anyB)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    if (!u.IsBarrier) u.stealthGranted = true;
                                    u.bonusEvasionPct = Mathf.Min(50, u.bonusEvasionPct + 25);
                                    u.ApplyPermBuff(3, 0);
                                    revealText = "👻 MIRAGE EVADE: STEALTH, +25% EVASION & +3 ATK!";
                                }
                            }
                            break;

                        case 153:
                            if (mode == 1 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.data != null && unit.data.tier_num >= 1 && unit.data.tier_num <= 3)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!u.IsBarrier) u.stealthGranted = true;
                                if (unit.data.id > 0 && unit.data.id < 9000)
                                {
                                    if (defender.GetOccupiedSlotCount() < 6)
                                        SpawnRealCatalogMonster(defender, attacker, unit.data.id, haste: false);
                                    else if (defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                    {
                                        var cp = unit.data.Clone();
                                        cp.cost = Mathf.Max(1, cp.cost - 1);
                                        defender.AddCardToHandWithBurnLimit(cp);
                                        defender.copiedHandCards.Add(cp);
                                    }
                                }
                                revealText = "🪞 LIGHT MIRROR: CLONED T1-T3 & STEALTH!";
                            }
                            else if (mode == 2 && eventKind == "summon_unit" && unit != null && unit.IsAlive && unit.data != null && unit.data.tier_num >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!unit.IsBarrier)
                                {
                                    int oa = Mathf.Max(1, unit.GetEffectiveAtk(null));
                                    int od = Mathf.Max(1, unit.currentDef);
                                    unit.baseAtk = od; unit.bonusAtk = 0;
                                    unit.baseDef = oa; unit.currentDef = oa;
                                }
                                if (unit.data.id > 0 && unit.data.id < 9000 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = unit.data.Clone();
                                    cp.cost = Mathf.Max(1, cp.cost - 1);
                                    defender.AddCardToHandWithBurnLimit(cp);
                                    defender.copiedHandCards.Add(cp);
                                }
                                revealText = "🔄 TITAN INVERSION: FLIPPED ATK/DEF & COPIED (-1M)!";
                            }
                            break;

                        case 154:
                            if (mode == 1 && eventKind == "attack_unit" && attackerUnit != null && defenderUnit != null && attackerUnit.currentSlot != null && defenderUnit.currentSlot != null && attackerUnit.currentSlot.slotIndex == defenderUnit.currentSlot.slotIndex)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (defenderUnit != u && u.currentSlot != null)
                                {
                                    var s1 = u.currentSlot; var s2 = defenderUnit.currentSlot;
                                    s1.ClearSlot(); s2.ClearSlot();
                                    s1.PlaceMonster(defenderUnit); s2.PlaceMonster(u);
                                }
                                if (!attackerUnit.IsBarrier && !u.IsBarrier)
                                {
                                    int aa = Mathf.Max(1, attackerUnit.GetEffectiveAtk(null));
                                    int ua = Mathf.Max(1, u.GetEffectiveAtk(null));
                                    attackerUnit.baseAtk = ua; attackerUnit.bonusAtk = 0;
                                    u.baseAtk = aa; u.bonusAtk = 0;
                                }
                                if (!u.IsBarrier) u.stealthGranted = true;
                                revealText = "🪞 MIRROR SWAP: SWAPPED POS, ATK & STEALTH!";
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && attackerUnit != null && defenderUnit != null && attackerUnit.currentSlot != null && defenderUnit.currentSlot != null && attackerUnit.currentSlot.slotIndex != defenderUnit.currentSlot.slotIndex)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance wk = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster != attackerUnit && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                            if (wk == null || es.currentMonster.currentDef < wk.currentDef) wk = es.currentMonster;
                                if (wk != null && wk.currentSlot != null)
                                {
                                    var s1 = attackerUnit.currentSlot; var s2 = wk.currentSlot;
                                    s1.ClearSlot(); s2.ClearSlot();
                                    s1.PlaceMonster(wk); s2.PlaceMonster(attackerUnit);
                                }
                                attackerUnit.blindTurns = Mathf.Max(attackerUnit.blindTurns, 2);
                                if (attackerUnit.data != null && attackerUnit.data.id > 0 && attackerUnit.data.id < 9000 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = attackerUnit.data.Clone();
                                    defender.AddCardToHandWithBurnLimit(cp);
                                    defender.copiedHandCards.Add(cp);
                                }
                                revealText = "🌀 CROSS-LANE CONFUSION: SWAPPED, BLINDED & COPIED!";
                            }
                            break;

                        case 155:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.hand != null && defender.hand != null && attacker.hand.Count > defender.hand.Count)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand.Count > 0 && defender.hand.Count < defender.maxHandSize)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                    if (st != null)
                                    {
                                        st.cost = Mathf.Max(st.cardType == CardType.Spell ? 0 : 1, st.cost - 1);
                                        defender.AddCardToHandWithBurnLimit(st);
                                        defender.copiedHandCards.Add(st);
                                    }
                                }
                                if (attacker.hand.Count > 0 && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = attacker.hand[UnityEngine.Random.Range(0, attacker.hand.Count)]?.Clone();
                                    if (cp != null) { defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp); }
                                }
                                revealText = "🎭 SURPLUS HEIST: STOLE 1 (-1M) & COPIED 1!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.hand != null && defender.hand != null && attacker.hand.Count <= defender.hand.Count)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance topE = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier)
                                            if (topE == null || es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null)) topE = es.currentMonster;
                                if (topE != null && topE.GetEffectiveAtk(null) > u.GetEffectiveAtk(null))
                                {
                                    int ea = topE.GetEffectiveAtk(null), ua = u.GetEffectiveAtk(null);
                                    u.baseAtk = ea; u.bonusAtk = 0;
                                    topE.baseAtk = ua; topE.bonusAtk = 0;
                                }
                                else u.ApplyPermBuff(6, 0);
                                if (!u.IsBarrier) u.stealthGranted = true;
                                revealText = "⚔️ WEAPON SWAP: SWAPPED ATK & STEALTH!";
                            }
                            break;

                        case 156:
                            if (mode == 1 && (eventKind == "attack_unit" || eventKind == "attack_face") && attackerUnit != null && attackerUnit.data != null && attackerUnit.data.tier_num >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (!u.IsBarrier) u.stealthGranted = true;
                                if (attackerUnit.data.id > 0 && attackerUnit.data.id < 9000)
                                {
                                    if (defender.GetOccupiedSlotCount() < 6)
                                        SpawnRealCatalogMonster(defender, attacker, attackerUnit.data.id, haste: false);
                                    else if (defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                    {
                                        var cp = attackerUnit.data.Clone();
                                        cp.cost = Mathf.Max(1, cp.cost - 2);
                                        defender.AddCardToHandWithBurnLimit(cp);
                                        defender.copiedHandCards.Add(cp);
                                    }
                                }
                                revealText = "🪞 TITAN CLONE: SUMMONED COPY & STEALTH!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppHeavyTierAtkTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                    if (st != null) { st.cost = Mathf.Max(st.cardType == CardType.Spell ? 0 : 1, st.cost - 1); defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                }
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = attacker.hand[UnityEngine.Random.Range(0, attacker.hand.Count)]?.Clone();
                                    if (cp != null) { cp.cost = Mathf.Max(cp.cardType == CardType.Spell ? 0 : 1, cp.cost - 1); defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp); }
                                }
                                var nbA = new List<MonsterInstance>();
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier) nbA.Add(ds.currentMonster);
                                nbA.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                for (int i = 0; i < Mathf.Min(2, nbA.Count); i++) nbA[i].stealthGranted = true;
                                revealText = "👻 SHADOW HEIST: STOLE 1, COPIED 1 & 2 STEALTH!";
                            }
                            break;

                        case 157:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                MonsterInstance idleT = null;
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier && !es.currentMonster.hsDidAttackTurn)
                                        if (idleT == null || es.currentMonster.data.tier_num > idleT.data.tier_num || (es.currentMonster.data.tier_num == idleT.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > idleT.GetEffectiveAtk(null)))
                                            idleT = es.currentMonster;
                                if (idleT != null)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    BoardSlot emp = null;
                                    if (defender.slots != null) foreach (var ds in defender.slots) if (ds != null && !ds.IsOccupied) { emp = ds; break; }
                                    var srcSl = idleT.currentSlot;
                                    if (srcSl != null) srcSl.ClearSlot();
                                    if (emp != null) emp.PlaceMonster(idleT);
                                    else
                                    {
                                        if (idleT.data != null && idleT.data.id > 0 && idleT.data.id < 9000) attacker.deck.Add(idleT.data);
                                        if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                        {
                                            int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                            var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                            if (st != null) { st.cost = Mathf.Max(st.cardType == CardType.Spell ? 0 : 1, st.cost - 1); defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                        }
                                    }
                                    if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                    {
                                        CardData bestH = null;
                                        foreach (var hc in attacker.hand) if (hc != null && (bestH == null || hc.cost > bestH.cost)) bestH = hc;
                                        if (bestH != null) { var cp = bestH.Clone(); cp.cost = 1; defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp); }
                                    }
                                    revealText = "🎭 T7 IDLE BETRAYAL: STOLE IDLE UNIT & COPIED TOP HAND (1M)!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyIdle = false;
                                var enemies157 = new List<MonsterInstance>();
                                foreach (var es in attacker.slots)
                                    if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                    {
                                        if (es.currentMonster.data != null && es.currentMonster.data.id > 0 && es.currentMonster.data.id < 9000) enemies157.Add(es.currentMonster);
                                        if (!es.currentMonster.IsBarrier && !es.currentMonster.hsDidAttackTurn) anyIdle = true;
                                    }
                                if (!anyIdle)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    if (defender.slots != null)
                                        foreach (var ds in defender.slots)
                                            if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier)
                                            { ds.currentMonster.stealthGranted = true; ds.currentMonster.bonusEvasionPct = Mathf.Min(50, ds.currentMonster.bonusEvasionPct + 30); }
                                    enemies157.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                    int sumC = 0;
                                    for (int i = 0; i < Mathf.Min(2, enemies157.Count); i++)
                                        if (defender.GetOccupiedSlotCount() < 6) { SpawnRealCatalogMonster(defender, attacker, enemies157[i].data.id, haste: false); sumC++; }
                                    if (sumC == 0 && attacker.hand != null && defender.hand != null)
                                        for (int k = 0; k < 2 && attacker.hand.Count > 0 && defender.hand.Count < defender.maxHandSize; k++)
                                        {
                                            int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                            var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                            if (st != null) { st.cost = Mathf.Max(st.cardType == CardType.Spell ? 0 : 1, st.cost - 2); defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                        }
                                    revealText = "🪞 T7 MIRROR LEGION: ALL STEALTH+30% EVADE & CLONED TOP 2!";
                                }
                            }
                            break;

                        case 158:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.data != null && attackerUnit.data.id > 0 && attackerUnit.data.id < 9000 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = attackerUnit.data.Clone(); cp.cost = Mathf.Max(1, cp.cost - 1);
                                    defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp);
                                }
                                MonsterInstance topA = null;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster != u && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier)
                                            if (topA == null || ds.currentMonster.data.tier_num > topA.data.tier_num || (ds.currentMonster.data.tier_num == topA.data.tier_num && ds.currentMonster.GetEffectiveAtk(null) > topA.GetEffectiveAtk(null)))
                                                topA = ds.currentMonster;
                                if (topA != null && u.IsAlive && u.currentSlot != null && topA.currentSlot != null)
                                {
                                    var s1 = u.currentSlot; var s2 = topA.currentSlot;
                                    s1.ClearSlot(); s2.ClearSlot();
                                    s1.PlaceMonster(topA); s2.PlaceMonster(u);
                                    topA.stealthGranted = true;
                                }
                                revealText = "🪞 MIRAGE SWAP: COPIED ATTACKER, SWAPPED & STEALTH!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsAttackedThisOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                    if (st != null) { defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                }
                                if (u.currentSlot != null && defender.slots != null)
                                {
                                    int idx = u.currentSlot.slotIndex;
                                    foreach (int adj in new[] { idx - 1, idx + 1 })
                                        if (adj >= 0 && adj < defender.slots.Length && defender.slots[adj]?.currentMonster != null && defender.slots[adj].currentMonster.IsAlive && !defender.slots[adj].currentMonster.IsBarrier)
                                            defender.slots[adj].currentMonster.stealthGranted = true;
                                }
                                revealText = "👻 VEIL HEIST: STOLE 1 CARD & STEALTH NEIGHBORS!";
                            }
                            break;

                        case 159:
                            if (mode == 1 && (eventKind == "ally_died" || eventKind == "enemy_died"))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (deadUnit != null && deadUnit.data != null && deadUnit.data.id > 0 && deadUnit.data.id < 9000 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    var cp = deadUnit.data.Clone(); cp.cost = Mathf.Max(1, cp.cost - 2);
                                    defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp);
                                }
                                var nbA = new List<MonsterInstance>();
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier) nbA.Add(ds.currentMonster);
                                nbA.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                for (int i = 0; i < Mathf.Min(2, nbA.Count); i++) nbA[i].stealthGranted = true;
                                revealText = "👻 PHANTOM MASK: COPIED FALLEN (-2M) & 2 STEALTH!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsAnyDeathOppTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance wkA = null, topE = null;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier)
                                            if (wkA == null || ds.currentMonster.GetEffectiveAtk(null) < wkA.GetEffectiveAtk(null)) wkA = ds.currentMonster;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier)
                                            if (topE == null || es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null)) topE = es.currentMonster;
                                if (wkA != null && topE != null && topE.GetEffectiveAtk(null) > wkA.GetEffectiveAtk(null))
                                {
                                    int ea = topE.GetEffectiveAtk(null), wa = wkA.GetEffectiveAtk(null);
                                    wkA.baseAtk = ea; wkA.bonusAtk = 0;
                                    topE.baseAtk = wa; topE.bonusAtk = 0;
                                }
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                    if (st != null) { defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                }
                                revealText = "🔄 SCALE SHIFT: SWAPPED ATK & STOLE 1 HAND CARD!";
                            }
                            break;

                        case 160:
                            if (mode == 1 && ((eventKind == "spell_cast" && spellCard != null && spellCard.cost >= 3) || (eventKind == "active_skill" && amount >= 3)))
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attacker.hand != null && attacker.hand.Count > 0 && defender.hand != null && defender.hand.Count < defender.maxHandSize)
                                {
                                    int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                    var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                    if (st != null) { defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                }
                                CardData srcCp = (eventKind == "spell_cast") ? spellCard : (attackerUnit != null ? attackerUnit.data : null);
                                if (srcCp != null && srcCp.id > 0 && srcCp.id < 9000 && defender.hand != null)
                                    for (int k = 0; k < 2 && defender.hand.Count < defender.maxHandSize; k++)
                                    { var cp = srcCp.Clone(); cp.cost = 1; defender.AddCardToHandWithBurnLimit(cp); defender.copiedHandCards.Add(cp); }
                                revealText = "🪞 T7 ARSENAL THEFT: STOLE 1 & COPIED TWICE (1M)!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOpp3PlusSsTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance topE = null;
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier)
                                            if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null)))
                                                topE = es.currentMonster;
                                BoardSlot emp = null;
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds != null && !ds.IsOccupied) { emp = ds; break; }
                                if (topE != null && emp != null)
                                {
                                    if (topE.currentSlot != null) topE.currentSlot.ClearSlot();
                                    emp.PlaceMonster(topE);
                                }
                                else if (attacker.hand != null && defender.hand != null)
                                    for (int k = 0; k < 2 && attacker.hand.Count > 0 && defender.hand.Count < defender.maxHandSize; k++)
                                    {
                                        int rIdx = UnityEngine.Random.Range(0, attacker.hand.Count);
                                        var st = attacker.hand[rIdx]; attacker.hand.RemoveAt(rIdx);
                                        if (st != null) { st.cost = Mathf.Max(st.cardType == CardType.Spell ? 0 : 1, st.cost - 2); defender.AddCardToHandWithBurnLimit(st); defender.copiedHandCards.Add(st); }
                                    }
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds != null && ds.IsOccupied && ds.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier)
                                            ds.currentMonster.stealthGranted = true;
                                revealText = "🎭 T7 GRAND LABYRINTH: STOLE TOP ENEMY & ALL STEALTH!";
                            }
                            break;

                        // ===== V5.0 HIVE A/B STANCES (161..170) =====
                        case 161:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && defender.slots != null)
                            {
                                int sI = defenderUnit.currentSlot.slotIndex;
                                bool hasN = (sI - 1 >= 0 && defender.slots[sI - 1]?.currentMonster != null && defender.slots[sI - 1].currentMonster.IsAlive)
                                         || (sI + 1 < defender.slots.Length && defender.slots[sI + 1]?.currentMonster != null && defender.slots[sI + 1].currentMonster.IsAlive);
                                if (!hasN)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    int prefS = (sI - 1 >= 0 && !defender.slots[sI - 1].IsOccupied && !defender.IsSlotLocked(sI - 1)) ? (sI - 1)
                                              : ((sI + 1 < defender.slots.Length && !defender.slots[sI + 1].IsOccupied && !defender.IsSlotLocked(sI + 1)) ? (sI + 1) : -1);
                                    if (HsSummonFromDeck(defender, 1, 2, slotPref: prefS) == null) defender.DrawCard();
                                    defenderUnit.ApplyPermBuff(0, 3);
                                    revealText = "🐝 ISOLATED RESCUE: DECK-SUMMON T1-T2 & +3 DEF!";
                                }
                            }
                            else if (mode == 2 && eventKind == "attack_unit" && defenderUnit != null && defenderUnit.currentSlot != null && defender.slots != null)
                            {
                                int sI = defenderUnit.currentSlot.slotIndex;
                                var adjs161 = new List<MonsterInstance>();
                                if (sI - 1 >= 0 && defender.slots[sI - 1]?.currentMonster != null && defender.slots[sI - 1].currentMonster.IsAlive) adjs161.Add(defender.slots[sI - 1].currentMonster);
                                if (sI + 1 < defender.slots.Length && defender.slots[sI + 1]?.currentMonster != null && defender.slots[sI + 1].currentMonster.IsAlive) adjs161.Add(defender.slots[sI + 1].currentMonster);
                                if (adjs161.Count > 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defenderUnit.ApplyPermBuff(defenderUnit.IsBarrier ? 0 : 2, 2);
                                    foreach (var al in adjs161) al.ApplyPermBuff(al.IsBarrier ? 0 : 2, 2);
                                    if (attackerUnit != null && attackerUnit.IsAlive) { ApplyTargetDamageWithReduction(attacker, attackerUnit, 4); if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot); }
                                    revealText = "🐝 PACK SOLIDARITY: +2/+2 NEIGHBORS & 4 COUNTER!";
                                }
                            }
                            break;

                        case 162:
                            if (mode == 1 && eventKind == "ally_aoe_dmg")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (HsSummonFromDeck(defender, 1, 2) == null) defender.DrawCard();
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(0, 3);
                                revealText = "🐝 STORM REBIRTH: DECK-SUMMON T1-T2 & ALL +3 DEF!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppAoeDmgTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (HsSummonFromDeck(defender, 1, 1) == null && defender.slots != null)
                                    foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 2, 1);
                                defender.DrawCard();
                                revealText = "🐝 QUIET SWARM: DECK-SUMMON T1 & DRAW 1!";
                            }
                            break;

                        case 163:
                            if (mode == 1 && eventKind == "ally_died" && deadUnit == defender.hsWeakestAllyStartRef)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsSummonFromDeck(defender, 1, 3);
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 2, 2);
                                revealText = "🐝 WEAKEST AVENGED: DECK-SUMMON T1-T3 & ALL +2/+2!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsWeakestAllyDiedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance sacU = null;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds?.currentMonster != null && ds.currentMonster != u && ds.currentMonster.IsAlive)
                                            if (sacU == null || ds.currentMonster.currentDef < sacU.currentDef) sacU = ds.currentMonster;
                                if (sacU != null)
                                {
                                    var sacSl = sacU.currentSlot;
                                    sacU.TakeDamage(Mathf.Max(sacU.currentDef, sacU.baseDef, 999));
                                    if (!sacU.IsAlive && sacSl != null) HandleSpellMonsterDeath(defender, attacker, sacSl);
                                    HsSummonFromDeck(defender, 2, 4, haste: true);
                                }
                                else u.ApplyPermBuff(4, 4);
                                revealText = "🐝 BROOD SACRIFICE: SACRIFICED WEAKEST -> T2-T4 HASTE!";
                            }
                            break;

                        case 164:
                            if (mode == 1 && eventKind == "opp_end_turn" && defender.GetOccupiedSlotCount() >= 4)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int cntA = defender.GetOccupiedSlotCount();
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive && !ds.currentMonster.IsBarrier) ds.currentMonster.ApplyPermBuff(3, 0);
                                attacker.TakeLeaderDamage(Mathf.Min(24, cntA * 4));
                                revealText = $"🐝 SWARM SURGE: ALL +3 ATK & -{Mathf.Min(24, cntA * 4)} HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.GetOccupiedSlotCount() <= 3)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                for (int k = 0; k < 2; k++) if (HsSummonFromDeck(defender, 1, 3) == null) defender.DrawCard();
                                revealText = "🐝 HIVE REFILL: DECK-SUMMONED UP TO 2 T1-T3!";
                            }
                            break;

                        case 165:
                            if (mode == 1 && eventKind == "opp_end_turn" && defender.slots != null)
                            {
                                var trCnt = new Dictionary<string, int>();
                                foreach (var ds in defender.slots)
                                    if (ds?.currentMonster != null && ds.currentMonster.IsAlive && !string.IsNullOrEmpty(ds.currentMonster.data?.tribe))
                                    { string tr = ds.currentMonster.data.tribe; trCnt[tr] = (trCnt.TryGetValue(tr, out int c) ? c : 0) + 1; }
                                string bestTr = null; int bestC = 1;
                                foreach (var kv in trCnt)
                                    if (kv.Value > bestC || (kv.Value == bestC && bestTr != null && string.CompareOrdinal(kv.Key, bestTr) < 0)) { bestC = kv.Value; bestTr = kv.Key; }
                                if (bestTr != null)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (var ds in defender.slots)
                                        if (ds?.currentMonster != null && ds.currentMonster.IsAlive && ds.currentMonster.data?.tribe == bestTr)
                                            ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 4, 4);
                                    HsSummonFromDeck(defender, 1, 4, preferTribe: bestTr);
                                    revealText = $"🐝 TRIBE CALL ({bestTr}): +4/+4 & DECK-SUMMON T1-T4!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.slots != null)
                            {
                                var trCnt = new Dictionary<string, int>();
                                bool hasPair = false;
                                foreach (var ds in defender.slots)
                                    if (ds?.currentMonster != null && ds.currentMonster.IsAlive && !string.IsNullOrEmpty(ds.currentMonster.data?.tribe))
                                    { string tr = ds.currentMonster.data.tribe; int nc = (trCnt.TryGetValue(tr, out int c) ? c : 0) + 1; trCnt[tr] = nc; if (nc >= 2) hasPair = true; }
                                if (!hasPair)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    HsSummonFromDeck(defender, 1, 4);
                                    int pulled = 0;
                                    for (int i = defender.deck.Count - 1; i >= 0 && pulled < 2 && defender.hand.Count < defender.maxHandSize; i--)
                                        if (defender.deck[i] != null && defender.deck[i].cardType == CardType.Monster)
                                        { var mc = defender.deck[i]; defender.deck.RemoveAt(i); mc.cost = Mathf.Max(1, mc.cost - 1); defender.AddCardToHandWithBurnLimit(mc); pulled++; }
                                    revealText = "🐝 HYBRID SUPPLY: DECK-SUMMON T1-T4 & TUTOR 2 (-1M)!";
                                }
                            }
                            break;

                        case 166:
                            if (mode == 1 && eventKind == "attack_unit" && defender.hsAttackedAlliesSet.Count >= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsSummonFromDeck(defender, 2, 5);
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 3, 3);
                                if (attackerUnit != null && attackerUnit.IsAlive) { ApplyTargetDamageWithReduction(attacker, attackerUnit, 10); if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot); }
                                revealText = "🐝 BESIEGED SWARM: T2-T5 SUMMON, ALL +3/+3 & 10 DMG!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsAttackedAlliesSet.Count <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance sacU = null;
                                if (defender.slots != null)
                                    foreach (var ds in defender.slots)
                                        if (ds?.currentMonster != null && ds.currentMonster != u && ds.currentMonster.IsAlive)
                                            if (sacU == null || ds.currentMonster.currentDef < sacU.currentDef) sacU = ds.currentMonster;
                                if (sacU != null)
                                {
                                    var sacSl = sacU.currentSlot;
                                    sacU.TakeDamage(Mathf.Max(sacU.currentDef, sacU.baseDef, 999));
                                    if (!sacU.IsAlive && sacSl != null) HandleSpellMonsterDeath(defender, attacker, sacSl);
                                    MonsterInstance topNb = null;
                                    if (defender.slots != null)
                                        foreach (var ds in defender.slots)
                                            if (ds?.currentMonster != null && ds.currentMonster.IsAlive)
                                            {
                                                ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 5, 3);
                                                if (!ds.currentMonster.IsBarrier && (topNb == null || ds.currentMonster.data.tier_num > topNb.data.tier_num || (ds.currentMonster.data.tier_num == topNb.data.tier_num && ds.currentMonster.GetEffectiveAtk(null) > topNb.GetEffectiveAtk(null))))
                                                    topNb = ds.currentMonster;
                                            }
                                    if (topNb != null) topNb.tempMcDoubleStrike = true;
                                }
                                else { u.ApplyPermBuff(5, 5); HsSummonFromDeck(defender, 1, 4); }
                                revealText = "👑 QUEEN'S SACRIFICE: ALL +5/+3 & DOUBLE STRIKE!";
                            }
                            break;

                        case 167:
                            if (mode == 1 && eventKind == "ally_died" && defender.hsAllyDeathsOppTurn >= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsSummonFromDeck(defender, 1, 6);
                                HsSummonFromDeck(defender, 1, 6);
                                if (attacker.slots != null)
                                    foreach (var es in attacker.slots)
                                        if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy)
                                        { ApplyTargetDamageWithReduction(attacker, es.currentMonster, 18, isAoe: true); if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es); }
                                attacker.TakeLeaderDamage(18);
                                revealText = "🔥 T7 HIVE UPRISING: 2x T1-T6 SUMMON & 18 AoE/FACE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsAllyDeathsOppTurn <= 1)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsSummonFromDeck(defender, 1, 5);
                                HsSummonFromDeck(defender, 1, 5);
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 4, 4);
                                attacker.TakeLeaderDamage(Mathf.Min(30, defender.GetOccupiedSlotCount() * 5));
                                revealText = "🐝 T7 SWARM EMPIRE: 2x T1-T5, ALL +4/+4 & FACE BURST!";
                            }
                            break;

                        case 168:
                            if (mode == 1 && eventKind == "opp_end_turn" && u.currentSlot != null && defender.slots != null)
                            {
                                int sI = u.currentSlot.slotIndex;
                                var adjIdx = new List<int>();
                                if (sI - 1 >= 0) adjIdx.Add(sI - 1);
                                if (sI + 1 < defender.slots.Length) adjIdx.Add(sI + 1);
                                bool allOcc = adjIdx.Count > 0;
                                foreach (int ai in adjIdx) if (defender.slots[ai]?.currentMonster == null || !defender.slots[ai].currentMonster.IsAlive) allOcc = false;
                                if (allOcc)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    foreach (int ai in adjIdx) { var al = defender.slots[ai].currentMonster; al.ApplyPermBuff(al.IsBarrier ? 0 : 4, 4); }
                                    MonsterInstance topE = null;
                                    if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                    if (topE != null) { ApplyTargetDamageWithReduction(attacker, topE, 8); if (!topE.IsAlive && topE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topE.currentSlot); }
                                    revealText = "🐝 PACKED NEST: NEIGHBORS +4/+4 & 8 DMG!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.currentSlot != null && defender.slots != null)
                            {
                                int sI = u.currentSlot.slotIndex;
                                int empAdj = (sI - 1 >= 0 && !defender.slots[sI - 1].IsOccupied && !defender.IsSlotLocked(sI - 1)) ? (sI - 1)
                                           : ((sI + 1 < defender.slots.Length && !defender.slots[sI + 1].IsOccupied && !defender.IsSlotLocked(sI + 1)) ? (sI + 1) : -1);
                                if (empAdj >= 0)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    var su168 = HsSummonFromDeck(defender, 1, 3, slotPref: empAdj, strictSlot: true);
                                    if (su168 != null) su168.ApplyPermBuff(0, 3);
                                    else defender.DrawCard();
                                    revealText = "🐝 BROOD SPAWN: DECK-SUMMONED T1-T3 ADJACENT (+3 DEF)!";
                                }
                            }
                            break;

                        case 169:
                            if (mode == 1 && eventKind == "summon_unit")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int capT = Mathf.Clamp(unit?.data != null ? unit.data.tier_num : 4, 1, 4);
                                HsSummonFromDeck(defender, 1, capT);
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 2, 2);
                                revealText = "🐝 SUMMON RACE: MATCHING DECK-SUMMON & ALL +2/+2!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppSummonedTurn)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                for (int k = 0; k < 2; k++)
                                    if (HsSummonFromDeck(defender, 1, 3) == null && defender.deck.Count > 0 && defender.hand.Count < defender.maxHandSize)
                                    { var dc = defender.deck[defender.deck.Count - 1]; defender.deck.RemoveAt(defender.deck.Count - 1); dc.cost = Mathf.Max(dc.cardType == CardType.Spell ? 0 : 1, dc.cost - 1); defender.AddCardToHandWithBurnLimit(dc); }
                                revealText = "🐝 BOARD FLOOD: DECK-SUMMONED UP TO 2 T1-T3!";
                            }
                            break;

                        case 170:
                            if (mode == 1 && (eventKind == "summon_unit" || eventKind == "spell_cast" || eventKind == "special_card") && defender.hsOppCardsPlayedTurn >= 3)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsSummonFromDeck(defender, 1, 6);
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(ds.currentMonster.IsBarrier ? 0 : 4, 4);
                                MonsterInstance topE = null;
                                if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                if (topE != null) { ApplyTargetDamageWithReduction(attacker, topE, 16); if (!topE.IsAlive && topE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topE.currentSlot); }
                                revealText = "🐝 T7 COUNTER-SWARM: T1-T6 SUMMON, ALL +4/+4 & 16 DMG!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsOppCardsPlayedTurn <= 2)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                int extraDr = 2;
                                for (int k = 0; k < 2; k++) if (HsSummonFromDeck(defender, 1, 4) == null) extraDr++;
                                var nbE = new List<MonsterInstance>();
                                if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier) nbE.Add(es.currentMonster);
                                nbE.Sort((a, b) => b.data.tier_num != a.data.tier_num ? b.data.tier_num.CompareTo(a.data.tier_num) : b.GetEffectiveAtk(null).CompareTo(a.GetEffectiveAtk(null)));
                                for (int i = 0; i < Mathf.Min(2, nbE.Count); i++) if (!nbE[i].statusImmune && nbE[i].HasPassiveSubstr("Immunity to Freeze") == null) nbE[i].frozenTurns = Mathf.Max(nbE[i].frozenTurns, 2);
                                for (int d = 0; d < extraDr && defender.deck.Count > 0 && defender.hand.Count < defender.maxHandSize; d++)
                                { var dc = defender.deck[defender.deck.Count - 1]; defender.deck.RemoveAt(defender.deck.Count - 1); dc.cost = Mathf.Max(dc.cardType == CardType.Spell ? 0 : 1, dc.cost - 1); defender.AddCardToHandWithBurnLimit(dc); }
                                revealText = "❄️ T7 GLACIAL HIVE: 2x T1-T4, FREEZE TOP 2 & DRAW 2 (-1M)!";
                            }
                            break;

                        // ===== V5.0 REAPER A/B STANCES (171..180) =====
                        case 171:
                            if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsRecoverFromGrave(defender, wantSpell: false, minT: 1, maxT: 2, latest: true, costMod: -1);
                                HsEntombTopFromDeck(defender);
                                revealText = "💀 GRAVE LEGACY: RECOVERED T1-T2 (-1M) & ENTOMBED TOP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (HsReviveFromGrave(defender, defender, 1, 1, latest: true) == null)
                                { HsEntombTopFromDeck(defender); u.ApplyPermBuff(2, 0); }
                                revealText = "🦴 BONE CALL: REVIVED T1 (OR ENTOMB +2 ATK)!";
                            }
                            break;

                        case 172:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.graveyard != null && attacker.graveyard.Count > defender.hsOppGraveStartLen)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (HsReviveFromGrave(defender, attacker, 1, 2, latest: false) == null)
                                    if (!HsRecoverFromGrave(defender, wantSpell: true, latest: true, costMod: 0))
                                        attacker.TakeLeaderDamage(8);
                                revealText = "💀 EARLY GRAVE THEFT: REVIVED FROM OPP GRAVE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && (attacker.graveyard == null || attacker.graveyard.Count <= defender.hsOppGraveStartLen))
                            {
                                if (defender.currentHp > 8)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.currentHp -= 8;
                                    u.ApplyPermBuff(4, 0);
                                    u.bonusLeechPct = Mathf.Max(u.bonusLeechPct, 25);
                                    HsEntombTopFromDeck(defender);
                                    revealText = "🩸 BLOOD PACT (-8 HP): +4 ATK, LEECH & ENTOMB!";
                                }
                            }
                            break;

                        case 173:
                            if (mode == 1 && eventKind == "ally_died" && deadUnit != u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsReviveFromGrave(defender, defender, 1, 3, latest: false);
                                if (attackerUnit != null && attackerUnit.IsAlive) { ApplyTargetDamageWithReduction(attacker, attackerUnit, 8); if (!attackerUnit.IsAlive && attackerUnit.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, attackerUnit.currentSlot); }
                                else
                                {
                                    MonsterInstance topE = null;
                                    if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                    if (topE != null) { ApplyTargetDamageWithReduction(attacker, topE, 8); if (!topE.IsAlive && topE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topE.currentSlot); }
                                }
                                revealText = "💀 SOUL EXCHANGE: REVIVED T1-T3 & 8 COUNTER!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsAllyDiedOppTurn)
                            {
                                MonsterInstance sacU = null;
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster != u && ds.currentMonster.IsAlive) if (sacU == null || ds.currentMonster.currentDef < sacU.currentDef) sacU = ds.currentMonster;
                                if (sacU != null || defender.currentHp > 10)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    if (sacU != null) { var sl = sacU.currentSlot; sacU.TakeDamage(Mathf.Max(sacU.currentDef, sacU.baseDef, 999)); if (!sacU.IsAlive && sl != null) HandleSpellMonsterDeath(defender, attacker, sl); }
                                    else defender.currentHp -= 10;
                                    MonsterInstance topNb = null;
                                    if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && !es.currentMonster.IsBarrier) if (topNb == null || es.currentMonster.data.tier_num > topNb.data.tier_num || (es.currentMonster.data.tier_num == topNb.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topNb.GetEffectiveAtk(null))) topNb = es.currentMonster;
                                    if (topNb != null && !topNb.statusImmune && topNb.HasPassiveSubstr("Immunity to Freeze") == null) topNb.frozenTurns = Mathf.Max(topNb.frozenTurns, 2);
                                    HsRecoverFromGrave(defender, wantSpell: false, minT: 1, maxT: 7, latest: false, costMod: -2);
                                    revealText = "❄️ FROST OFFERING: FREEZE TOP & RECOVER (-2M)!";
                                }
                            }
                            break;

                        case 174:
                            if (mode == 1 && eventKind == "face_dmg_taken" && defender.hsFaceDmgTakenTurn >= 12)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsReviveFromGrave(defender, defender, 1, 4, latest: false, haste: true);
                                defender.HealLeader(15, attacker);
                                attacker.TakeLeaderDamage(12);
                                revealText = "🩸 BLOOD BURST: REVIVE T1-T4 HASTE, +15 HP & -12 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && defender.hsFaceDmgTakenTurn < 12)
                            {
                                if (defender.currentHp > 12)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.currentHp -= 12;
                                    u.ApplyPermBuff(6, 0);
                                    MonsterInstance topE = null;
                                    if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                    if (topE != null)
                                    {
                                        int tId = topE.data != null ? topE.data.id : 0;
                                        var tSl = topE.currentSlot;
                                        ApplyTargetDamageWithReduction(attacker, topE, 14);
                                        if (!topE.IsAlive)
                                        {
                                            if (tSl != null) HandleSpellMonsterDeath(attacker, defender, tSl);
                                            if (tId > 0 && tId < 9000) HsReviveSpecificFromGrave(defender, attacker, tId);
                                        }
                                    }
                                    revealText = "🩸 STORM ALTAR (-12 HP): +6 ATK, 14 DMG & STEAL KILL!";
                                }
                            }
                            break;

                        case 175:
                            if (mode == 1 && eventKind == "spell_cast")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsRecoverFromGrave(defender, wantSpell: true, latest: true, costMod: -2);
                                if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) { ApplyTargetDamageWithReduction(attacker, es.currentMonster, 8, isAoe: true); if (!es.currentMonster.IsAlive) HandleSpellMonsterDeath(attacker, defender, es); }
                                HsEntombTopFromDeck(defender);
                                revealText = "🔥 ASH CONJURE: RECOVER SPELL (-2M), 8 AoE & ENTOMB!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.spellsPlayedThisTurn == 0)
                            {
                                CardData bestPre = null;
                                if (defender.graveyard != null)
                                    foreach (var gc in defender.graveyard)
                                        if (gc != null && gc.cardType == CardType.Monster && gc.tier_num >= 1 && gc.tier_num <= 5)
                                            if (bestPre == null || gc.tier_num > bestPre.tier_num || (gc.tier_num == bestPre.tier_num && (gc.atk > bestPre.atk || (gc.atk == bestPre.atk && gc.id < bestPre.id))))
                                                bestPre = gc;
                                MonsterInstance sacU = null;
                                if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster != u && ds.currentMonster.IsAlive) if (sacU == null || ds.currentMonster.currentDef < sacU.currentDef) sacU = ds.currentMonster;
                                bool hasSpace = defender.GetOccupiedSlotCount() < 6 || sacU != null;
                                if (bestPre != null && hasSpace && (sacU != null || defender.currentHp > 15))
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    int pickId = bestPre.id;
                                    if (sacU != null) { var sl = sacU.currentSlot; sacU.TakeDamage(Mathf.Max(sacU.currentDef, sacU.baseDef, 999)); if (!sacU.IsAlive && sl != null) HandleSpellMonsterDeath(defender, attacker, sl); }
                                    else defender.currentHp -= 15;
                                    var rev = HsReviveSpecificFromGrave(defender, defender, pickId);
                                    if (rev != null) rev.ApplyPermBuff(rev.IsBarrier ? 0 : 3, 3);
                                    revealText = "🔥 PHOENIX RITE: REVIVED T1-T5 WITH +3/+3!";
                                }
                            }
                            break;

                        case 176:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                MonsterInstance wkD = null;
                                foreach (var es in attacker.slots)
                                    if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && es.currentMonster.currentDef < es.currentMonster.baseDef)
                                        if (wkD == null || es.currentMonster.currentDef < wkD.currentDef) wkD = es.currentMonster;
                                if (wkD != null)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    int tId = wkD.data != null ? wkD.data.id : 0;
                                    var tSl = wkD.currentSlot;
                                    ApplyTargetDamageWithReduction(attacker, wkD, Mathf.Max(wkD.currentDef, wkD.baseDef, 999));
                                    if (!wkD.IsAlive)
                                    {
                                        if (tSl != null) HandleSpellMonsterDeath(attacker, defender, tSl);
                                        defender.HealLeader(20, attacker);
                                        if (tId > 0 && tId < 9000) HsReviveSpecificFromGrave(defender, attacker, tId);
                                    }
                                    revealText = "💀 WOUNDED HARVEST: EXECUTED, +20 HP & REVIVED!";
                                }
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.slots != null)
                            {
                                bool anyD = false;
                                foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy && es.currentMonster.currentDef < es.currentMonster.baseDef) anyD = true;
                                if (!anyD && defender.currentHp > 15)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.currentHp -= 15;
                                    HsReviveFromGrave(defender, defender, 1, 6, latest: false);
                                    MonsterInstance topE = null;
                                    foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                    if (topE != null) { ApplyTargetDamageWithReduction(attacker, topE, 16); if (!topE.IsAlive && topE.currentSlot != null) HandleSpellMonsterDeath(attacker, defender, topE.currentSlot); }
                                    else attacker.TakeLeaderDamage(16);
                                    revealText = "⚡ BLOOD BOLT (-15 HP): REVIVE T1-T6 & 16 DMG!";
                                }
                            }
                            break;

                        case 177:
                            if (mode == 1 && eventKind == "attack_unit" && defenderUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (attackerUnit != null && attackerUnit.IsAlive)
                                {
                                    var aSl = attackerUnit.currentSlot;
                                    ApplyTargetDamageWithReduction(attacker, attackerUnit, Mathf.Max(attackerUnit.currentDef, attackerUnit.baseDef, 999));
                                    if (!attackerUnit.IsAlive && aSl != null) HandleSpellMonsterDeath(attacker, defender, aSl);
                                }
                                defender.HealLeader(30, attacker);
                                HsReviveFromGrave(defender, defender, 1, 6, latest: false);
                                revealText = "💀 T7 DARK FATE: EXECUTED ATTACKER, +30 HP & REVIVE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !u.hsAttackedThisOppTurn)
                            {
                                if (defender.currentHp > 20)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.currentHp -= 20;
                                    HsReviveFromGrave(defender, defender, 1, 7, latest: false);
                                    HsReviveFromGrave(defender, defender, 1, 7, latest: false);
                                    attacker.TakeLeaderDamage(18);
                                    revealText = "💀 T7 UNDERWORLD FLOOD (-20 HP): 2x T1-T7 REVIVE & -18 HP!";
                                }
                            }
                            break;

                        case 178:
                            if (mode == 1 && eventKind == "self_died_hs" && deadUnit == u)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsReviveFromGrave(defender, defender, 1, 4, latest: false, slotPref: triggerSlotIdx);
                                defender.HealLeader(15, attacker);
                                revealText = "✨ LIGHT TOMB: REVIVED T1-T4 & +15 HP!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && u.IsAlive)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                HsRecoverFromGrave(defender, wantSpell: false, minT: 1, maxT: 7, latest: true, costMod: -1);
                                HsEntombTopFromDeck(defender);
                                revealText = "💀 GRAVE OMEN: RECOVERED (-1M) & ENTOMBED TOP!";
                            }
                            break;

                        case 179:
                            if (mode == 1 && eventKind == "aether_sac")
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                if (HsReviveFromGrave(defender, attacker, 1, 5, latest: false) == null)
                                { attacker.TakeLeaderDamage(16); defender.HealLeader(16, attacker); }
                                revealText = "💀 OFFERING HARVEST: REVIVED T1-T5 FROM OPP GRAVE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && !defender.hsOppSacOrDiscardTurn)
                            {
                                if (defender.currentHp > 14)
                                {
                                    u.hiddenStanceMode = 0; fired = true;
                                    defender.currentHp -= 14;
                                    HsReviveFromGrave(defender, defender, 1, 5, latest: false);
                                    if (defender.slots != null) foreach (var ds in defender.slots) if (ds?.currentMonster != null && ds.currentMonster.IsAlive) ds.currentMonster.ApplyPermBuff(0, 3);
                                    revealText = "🩸 SILENT PRICE (-14 HP): REVIVE T1-T5 & ALL +3 DEF!";
                                }
                            }
                            break;

                        case 180:
                            if (mode == 1 && eventKind == "opp_end_turn" && attacker.currentHp > defender.currentHp)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                attacker.TakeLeaderDamage(25);
                                defender.HealLeader(25, attacker);
                                HsReviveFromGrave(defender, defender, 1, 7, latest: false);
                                HsReviveFromGrave(defender, defender, 1, 7, latest: false);
                                revealText = "💀 T7 VENGEANCE: -25/+25 HP & 2x T1-T7 REVIVE!";
                            }
                            else if (mode == 2 && eventKind == "opp_end_turn" && attacker.currentHp <= defender.currentHp)
                            {
                                u.hiddenStanceMode = 0; fired = true;
                                MonsterInstance topE = null;
                                if (attacker.slots != null) foreach (var es in attacker.slots) if (es?.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsSpy) if (topE == null || es.currentMonster.data.tier_num > topE.data.tier_num || (es.currentMonster.data.tier_num == topE.data.tier_num && es.currentMonster.GetEffectiveAtk(null) > topE.GetEffectiveAtk(null))) topE = es.currentMonster;
                                if (topE != null)
                                {
                                    var tSl = topE.currentSlot;
                                    ApplyTargetDamageWithReduction(attacker, topE, Mathf.Max(topE.currentDef, topE.baseDef, 999));
                                    if (!topE.IsAlive && tSl != null) HandleSpellMonsterDeath(attacker, defender, tSl);
                                }
                                HsReviveFromGrave(defender, attacker, 1, 7, latest: false);
                                revealText = "💀 T7 DOMINION HARVEST: EXECUTED TOP & REVIVED FROM OPP GRAVE!";
                            }
                            break;
                    }

                    if (fired)
                    {
                        u.hiddenStanceMode = 0;
                        string sTag = mode == 1 ? "STANCE A" : "STANCE B";
                        string sLetter = mode == 1 ? "A" : "B";
                        Color crimson = new Color(1.0f, 0.18f, 0.25f);
                        BattleUIManager.Instance?.LogCombatMessage(
                            $"🩸 [SECRET TRIGGERED — {sTag}] [{u.DisplayName}]: {revealText}", u.data);
                        MonsterCardGame.Audio.SoundManager.Instance?.PlayHiddenStanceTrigger(u.data);
                        int vfxSlot = u.currentSlot != null ? u.currentSlot.slotIndex : triggerSlotIdx;
                        if (vfxSlot >= 0)
                        {
                            if (CombatSystem.Instance != null)
                                CombatSystem.Instance.SpawnSlotStatusVfx(defIsHuman, vfxSlot, $"🩸 {revealText}", crimson);
                            var sv = BattleUIManager.Instance?.GetSlotView(vfxSlot, defIsHuman);
                            if (sv != null)
                                SpellVFXSystem.EnsureOnBattleCanvas()?.PlayHiddenStanceTrigger(sv.transform as RectTransform, sLetter, revealText);
                        }
                        if (cancelled) break;
                    }
                }
            }
            finally
            {
                if (eventKind == "opp_end_turn")
                {
                    defender.hsOppAttackedUnitTurn = false;
                    defender.hsOppAttackedFaceTurn = false;
                    defender.hsOppUsedSkillTurn = false;
                    defender.hsOppPlayed4PlusMsTurn = false;
                    defender.hsOppHeavyAtk10Turn = false;
                    defender.hsOppAnyAttackTurn = false;
                    defender.hsOppHealedTurn = false;
                    defender.hsOppEnemyDiedTurn = false;
                    defender.hsOppAttacksTurn = 0;
                    defender.hsOppFirstInit = 0;
                    defender.hsAllyDmgTakenOppTurn = false;
                    defender.hsOppAttackedUnprotectedTurn = false;
                    defender.hsOppAttackedTopAtkTurn = false;
                    defender.hsOppFocusFiredTurn = false;
                    defender.hsOppBroke50PctTurn = false;
                    defender.hsTotalOppDmgTurn = 0;
                    defender.hsOppPlayedCardTurn = false;
                    defender.hsOppExtraDrawTurn = false;
                    defender.hsOppHeavyTierAtkTurn = false;
                    defender.hsAnyDeathOppTurn = false;
                    defender.hsOpp3PlusSsTurn = false;
                    defender.hsOppAoeDmgTurn = false;
                    defender.hsWeakestAllyDiedTurn = false;
                    defender.hsAttackedAlliesSet.Clear();
                    defender.hsAllyDeathsOppTurn = 0;
                    defender.hsOppSummonedTurn = false;
                    defender.hsOppCardsPlayedTurn = 0;
                    if (defender.slots != null)
                        foreach (var s in defender.slots)
                            if (s != null && s.IsOccupied && s.currentMonster != null)
                            {
                                s.currentMonster.hsAttackedThisOppTurn = false;
                                s.currentMonster.hsTargetedThisOppTurn = false;
                                s.currentMonster.hsDmgTakenOppTurn = 0;
                                s.currentMonster.hsCombatHitsOppTurn = 0;
                                s.currentMonster.hsDirectHitsOppTurn = 0;
                                s.currentMonster.hsTempDmgReduceFlat = 0;
                                s.currentMonster.hsTempHitCap = 0;
                                s.currentMonster.hsOppStrongerAtkSeen = false;
                            }
                    if (attacker.slots != null)
                        foreach (var es in attacker.slots)
                            if (es != null && es.IsOccupied && es.currentMonster != null)
                                es.currentMonster.hsDidAttackTurn = false;
                }
                _inHsTrigger = false;
            }
            return cancelled;
        }

        private static MonsterInstance HsSummonFromDeck(PlayerState owner, int minT, int maxT, string preferTribe = null, int slotPref = -1, bool strictSlot = false, bool haste = false)
        {
            if (owner == null || owner.deck == null || owner.slots == null) return null;
            BoardSlot tgtSlot = null;
            if (slotPref >= 0 && slotPref < owner.slots.Length && owner.slots[slotPref] != null && !owner.slots[slotPref].IsOccupied && !owner.IsSlotLocked(slotPref))
                tgtSlot = owner.slots[slotPref];
            else if (!strictSlot)
                for (int i = 0; i < owner.slots.Length; i++)
                    if (owner.slots[i] != null && !owner.slots[i].IsOccupied && !owner.IsSlotLocked(i)) { tgtSlot = owner.slots[i]; break; }
            if (tgtSlot == null) return null;
            int bestIdx = -1;
            int bestTr = -1, bestTier = -1, bestAtk = -1, bestId = int.MaxValue;
            for (int i = 0; i < owner.deck.Count; i++)
            {
                var cd = owner.deck[i];
                if (cd == null || cd.cardType != CardType.Monster || cd.tier_num < minT || cd.tier_num > maxT) continue;
                int trM = (!string.IsNullOrEmpty(preferTribe) && cd.tribe == preferTribe) ? 1 : 0;
                if (trM > bestTr || (trM == bestTr && (cd.tier_num > bestTier || (cd.tier_num == bestTier && (cd.atk > bestAtk || (cd.atk == bestAtk && cd.id < bestId))))))
                { bestIdx = i; bestTr = trM; bestTier = cd.tier_num; bestAtk = cd.atk; bestId = cd.id; }
            }
            if (bestIdx < 0) return null;
            var pick = owner.deck[bestIdx];
            owner.deck.RemoveAt(bestIdx);
            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            var inst = new MonsterInstance(pick, curTurn) { hiddenStanceMode = 0 };
            if (haste && !inst.IsBarrier) inst.canAttack = true;
            tgtSlot.PlaceMonster(inst);
            return inst;
        }

        private static int HsEntombTopFromDeck(PlayerState owner)
        {
            if (owner == null || owner.deck == null) return 0;
            int bestIdx = -1, bestTier = -1, bestAtk = -1, bestId = int.MaxValue;
            for (int i = 0; i < owner.deck.Count; i++)
            {
                var cd = owner.deck[i];
                if (cd == null || cd.cardType != CardType.Monster) continue;
                if (cd.tier_num > bestTier || (cd.tier_num == bestTier && (cd.atk > bestAtk || (cd.atk == bestAtk && cd.id < bestId))))
                { bestIdx = i; bestTier = cd.tier_num; bestAtk = cd.atk; bestId = cd.id; }
            }
            if (bestIdx < 0) return 0;
            var pick = owner.deck[bestIdx];
            owner.deck.RemoveAt(bestIdx);
            owner.graveyard.Add(pick);
            return pick.id;
        }

        private static bool HsRecoverFromGrave(PlayerState owner, bool wantSpell, int minT = 1, int maxT = 7, bool latest = true, int costMod = 0)
        {
            if (owner == null || owner.graveyard == null || owner.hand == null || owner.hand.Count >= owner.maxHandSize) return false;
            int pickIdx = -1;
            if (latest)
            {
                for (int i = owner.graveyard.Count - 1; i >= 0; i--)
                {
                    var cd = owner.graveyard[i];
                    if (cd == null) continue;
                    if (wantSpell ? cd.cardType == CardType.Spell : (cd.cardType == CardType.Monster && cd.tier_num >= minT && cd.tier_num <= maxT))
                    { pickIdx = i; break; }
                }
            }
            else
            {
                int bestTier = -1, bestAtk = -1, bestId = int.MaxValue;
                for (int i = 0; i < owner.graveyard.Count; i++)
                {
                    var cd = owner.graveyard[i];
                    if (cd == null) continue;
                    if (wantSpell ? cd.cardType != CardType.Spell : (cd.cardType != CardType.Monster || cd.tier_num < minT || cd.tier_num > maxT)) continue;
                    if (cd.tier_num > bestTier || (cd.tier_num == bestTier && (cd.atk > bestAtk || (cd.atk == bestAtk && cd.id < bestId))))
                    { pickIdx = i; bestTier = cd.tier_num; bestAtk = cd.atk; bestId = cd.id; }
                }
            }
            if (pickIdx < 0) return false;
            var pick = owner.graveyard[pickIdx];
            owner.graveyard.RemoveAt(pickIdx);
            if (costMod != 0) pick.cost = Mathf.Max(pick.cardType == CardType.Spell ? 0 : 1, pick.cost + costMod);
            owner.AddCardToHandWithBurnLimit(pick);
            return true;
        }

        private static MonsterInstance HsReviveFromGrave(PlayerState owner, PlayerState graveOwner, int minT, int maxT, bool latest = false, int slotPref = -1, bool haste = false)
        {
            if (owner == null || graveOwner == null || graveOwner.graveyard == null || owner.slots == null) return null;
            BoardSlot tgtSlot = (slotPref >= 0 && slotPref < owner.slots.Length && owner.slots[slotPref] != null && !owner.slots[slotPref].IsOccupied && !owner.IsSlotLocked(slotPref)) ? owner.slots[slotPref] : null;
            if (tgtSlot == null)
                for (int i = 0; i < owner.slots.Length; i++)
                    if (owner.slots[i] != null && !owner.slots[i].IsOccupied && !owner.IsSlotLocked(i)) { tgtSlot = owner.slots[i]; break; }
            if (tgtSlot == null) return null;
            int pickIdx = -1;
            if (latest)
            {
                for (int i = graveOwner.graveyard.Count - 1; i >= 0; i--)
                {
                    var cd = graveOwner.graveyard[i];
                    if (cd != null && cd.cardType == CardType.Monster && cd.tier_num >= minT && cd.tier_num <= maxT) { pickIdx = i; break; }
                }
            }
            else
            {
                int bestTier = -1, bestAtk = -1, bestId = int.MaxValue;
                for (int i = 0; i < graveOwner.graveyard.Count; i++)
                {
                    var cd = graveOwner.graveyard[i];
                    if (cd == null || cd.cardType != CardType.Monster || cd.tier_num < minT || cd.tier_num > maxT) continue;
                    if (cd.tier_num > bestTier || (cd.tier_num == bestTier && (cd.atk > bestAtk || (cd.atk == bestAtk && cd.id < bestId))))
                    { pickIdx = i; bestTier = cd.tier_num; bestAtk = cd.atk; bestId = cd.id; }
                }
            }
            if (pickIdx < 0) return null;
            var pick = graveOwner.graveyard[pickIdx];
            graveOwner.graveyard.RemoveAt(pickIdx);
            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            var inst = new MonsterInstance(pick, curTurn) { hiddenStanceMode = 0 };
            if (haste && !inst.IsBarrier) inst.canAttack = true;
            tgtSlot.PlaceMonster(inst);
            return inst;
        }

        private static MonsterInstance HsReviveSpecificFromGrave(PlayerState owner, PlayerState graveOwner, int cardId)
        {
            if (owner == null || graveOwner == null || graveOwner.graveyard == null || owner.slots == null) return null;
            BoardSlot tgtSlot = null;
            for (int i = 0; i < owner.slots.Length; i++)
                if (owner.slots[i] != null && !owner.slots[i].IsOccupied && !owner.IsSlotLocked(i)) { tgtSlot = owner.slots[i]; break; }
            if (tgtSlot == null) return null;
            int pickIdx = -1;
            for (int i = graveOwner.graveyard.Count - 1; i >= 0; i--)
                if (graveOwner.graveyard[i] != null && graveOwner.graveyard[i].id == cardId) { pickIdx = i; break; }
            if (pickIdx < 0) return null;
            var pick = graveOwner.graveyard[pickIdx];
            graveOwner.graveyard.RemoveAt(pickIdx);
            int curTurn = GameManager.Instance != null ? GameManager.Instance.currentTurn : 1;
            var inst = new MonsterInstance(pick, curTurn) { hiddenStanceMode = 0 };
            tgtSlot.PlaceMonster(inst);
            return inst;
        }
    }
}
