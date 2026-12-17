using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Pure-C# Zero-Dependency Inference Engine for Arena_Lab_V2's trained PyTorch FighterNet
    /// (OBS_DIM = 220 -> Linear(256) -> LayerNorm -> ReLU -> Linear(128) -> LayerNorm -> ReLU -> Policy(62) + Value(1)).
    /// Runs exact float32 inference natively inside Unity in < 0.2 ms per decision!
    /// </summary>
    public class V2NeuralBrain
    {
        public const int ExpectedObsDim = 220;
        public const int ExpectedActionDim = 63;

        public string ModelId { get; private set; }
        public int ObsDim { get; private set; }
        public int Hidden1 { get; private set; }
        public int Hidden2 { get; private set; }
        public int ActionDim { get; private set; }
        public bool LoadedFromLiveArenaLab { get; private set; }
        public long LiveFileTicks { get; private set; }

        private float[] fc1W, fc1B;
        private float[] ln1W, ln1B;
        private float[] fc2W, fc2B;
        private float[] ln2W, ln2B;
        private float[] polW, polB;
        private float[] valW, valB;

        // Reusable inference scratchpads (zero GC per move)
        private float[] h1Buf;
        private float[] h2Buf;
        private float[] logitsBuf;

        private static readonly Dictionary<string, V2NeuralBrain> BrainCache =
            new Dictionary<string, V2NeuralBrain>(StringComparer.OrdinalIgnoreCase);

        private static string cachedLiveArenaDir = null;
        private static bool liveArenaDirSearched = false;

        private static readonly Dictionary<string, int> ElementIndexMap =
            new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)
            {
                ["Fire"] = 0, ["Water"] = 1, ["Nature"] = 2, ["Electric"] = 3, ["Ice"] = 4,
                ["Earth"] = 5, ["Dark"] = 6, ["Light"] = 7, ["Air"] = 8, ["Sand"] = 9, ["Desert"] = 9
            };

        public static void ClearCache()
        {
            BrainCache.Clear();
            liveArenaDirSearched = false;
            cachedLiveArenaDir = null;
        }

        /// <summary>
        /// Automatically locates the live `Arena_Lab_V2` training directory on disk relative to
        /// the Unity Editor project OR the standalone Windows .EXE (`Game_Windows_Exe/MonsterCardGame.exe`)
        /// so Unity ALWAYS plays against the newest trained neural brains & settled decks without rebuilding!
        /// </summary>
        public static string FindLiveArenaLabV2Directory()
        {
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            liveArenaDirSearched = true;
            cachedLiveArenaDir = null;
            return null;
            #endif
            if (liveArenaDirSearched) return cachedLiveArenaDir;
            liveArenaDirSearched = true;

            var candidates = new List<string>();
            try
            {
                string dataPath = Application.dataPath;
                if (!string.IsNullOrEmpty(dataPath))
                {
                    candidates.Add(Path.GetFullPath(Path.Combine(dataPath, "../../Arena_Lab_V2")));
                    candidates.Add(Path.GetFullPath(Path.Combine(dataPath, "../Arena_Lab_V2")));
                    candidates.Add(Path.GetFullPath(Path.Combine(dataPath, "../../../Arena_Lab_V2")));
                }
            }
            catch { }

            candidates.Add(@"D:\deck game\Arena_Lab_V2");

            // Also check configured LAN PC #2 share (pc2_host_info.json) & mapped network drives (Y:\ / Z:\)
            try
            {
                string hostInfoPath = @"D:\deck game\Arena_Lab_V2\logs\pc2_host_info.json";
                if (File.Exists(hostInfoPath))
                {
                    string jsonTxt = File.ReadAllText(hostInfoPath);
                    int shIdx = jsonTxt.IndexOf("\"share\"", StringComparison.OrdinalIgnoreCase);
                    if (shIdx >= 0)
                    {
                        int q1 = jsonTxt.IndexOf('"', jsonTxt.IndexOf(':', shIdx) + 1);
                        int q2 = q1 >= 0 ? jsonTxt.IndexOf('"', q1 + 1) : -1;
                        if (q1 >= 0 && q2 > q1)
                        {
                            string shareDir = jsonTxt.Substring(q1 + 1, q2 - q1 - 1).Replace(@"\\", @"\");
                            if (!string.IsNullOrEmpty(shareDir)) candidates.Add(shareDir);
                        }
                    }
                }
            }
            catch { }

            candidates.Add(@"Y:\");
            candidates.Add(@"Z:\");

            foreach (var dir in candidates)
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) continue;
                string v3DecksDir = Path.Combine(dir, "saved_models_v3_decks");
                if (Directory.Exists(v3DecksDir) &&
                    (File.Exists(Path.Combine(v3DecksDir, "style_sparta", "settled_deck.json")) ||
                     File.Exists(Path.Combine(v3DecksDir, "free_01", "settled_deck.json"))))
                {
                    cachedLiveArenaDir = dir;
                    Debug.Log($"🔗 Live Arena Lab V3 Directory Linked: {cachedLiveArenaDir}");
                    return cachedLiveArenaDir;
                }
                string savedDir = Path.Combine(dir, "saved_models");
                if (Directory.Exists(savedDir) &&
                    File.Exists(Path.Combine(savedDir, "free_01", "brain_unity.bytes")))
                {
                    cachedLiveArenaDir = dir;
                    Debug.Log($"🔗 Live Arena_Lab_V2 Directory Linked: {cachedLiveArenaDir}");
                    return cachedLiveArenaDir;
                }
            }

            cachedLiveArenaDir = null;
            return null;
        }

        public static V2NeuralBrain LoadForModel(string modelId, bool forceLiveReload = false)
        {
            if (string.IsNullOrEmpty(modelId)) return null;
            BrainCache.TryGetValue(modelId, out var cached);
            if (!forceLiveReload && cached != null) return cached;

            // 1. PRIORITY: Load LIVE latest trained neural brain directly from Arena_Lab_V2/saved_models/<modelId>/brain_unity.bytes
            string arenaDir = FindLiveArenaLabV2Directory();
            if (!string.IsNullOrEmpty(arenaDir))
            {
                string livePath = Path.Combine(arenaDir, "saved_models", modelId, "brain_unity.bytes");
                if (File.Exists(livePath))
                {
                    try
                    {
                        long fileTicks = File.GetLastWriteTimeUtc(livePath).Ticks;
                        if (cached != null && cached.LoadedFromLiveArenaLab && cached.LiveFileTicks == fileTicks)
                        {
                            return cached;
                        }

                        byte[] raw = File.ReadAllBytes(livePath);
                        if (raw != null && raw.Length >= 32)
                        {
                            var liveBrain = ParseBinary(modelId, raw);
                            liveBrain.LoadedFromLiveArenaLab = true;
                            liveBrain.LiveFileTicks = fileTicks;
                            BrainCache[modelId] = liveBrain;
                            Debug.Log($"🧠 [LIVE Arena_Lab_V2] Loaded latest Neural Brain [{modelId}] ({liveBrain.ObsDim}->{liveBrain.Hidden1}->{liveBrain.Hidden2}->{liveBrain.ActionDim}) from {livePath}");
                            return liveBrain;
                        }
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"⚠️ Could not read live brain {livePath}: {ex.Message}. Falling back to embedded Resources.");
                    }
                }
            }

            if (cached != null) return cached;

            // 2. FALLBACK: Load embedded Resources/V2Brains/<modelId>.bytes
            var asset = Resources.Load<TextAsset>($"V2Brains/{modelId}");
            if (asset == null || asset.bytes == null || asset.bytes.Length < 32)
            {
                Debug.LogWarning($"⚠️ V2NeuralBrain binary not found for [{modelId}]");
                return null;
            }

            try
            {
                var brain = ParseBinary(modelId, asset.bytes);
                brain.LoadedFromLiveArenaLab = false;
                brain.LiveFileTicks = 0;
                BrainCache[modelId] = brain;
                Debug.Log($"🧠 [Embedded] Loaded Neural Brain [{modelId}] ({brain.ObsDim}->{brain.Hidden1}->{brain.Hidden2}->{brain.ActionDim})");
                return brain;
            }
            catch (Exception ex)
            {
                Debug.LogError($"❌ Failed to parse V2NeuralBrain [{modelId}]: {ex.Message}");
                return null;
            }
        }

        private static float[] ReadFloatArray(byte[] src, ref int offset, int count)
        {
            var arr = new float[count];
            int byteCount = count * 4;
            int available = Mathf.Max(0, Mathf.Min(byteCount, src.Length - offset));
            if (available > 0)
            {
                Buffer.BlockCopy(src, offset, arr, 0, available);
                offset += available;
            }
            return arr;
        }

        private static V2NeuralBrain ParseBinary(string modelId, byte[] bytes)
        {
            if (bytes == null || bytes.Length < 24 ||
                bytes[0] != 'V' || bytes[1] != '2' || bytes[2] != 'B' || bytes[3] != 'R')
                throw new InvalidDataException("Invalid V2BR neural checkpoint header.");

            uint version = BitConverter.ToUInt32(bytes, 4);
            int obsDim = BitConverter.ToInt32(bytes, 8);
            int h1 = BitConverter.ToInt32(bytes, 12);
            int h2 = BitConverter.ToInt32(bytes, 16);
            int actDim = BitConverter.ToInt32(bytes, 20);
            if (version != 1 || obsDim <= 0 || h1 <= 0 || h2 <= 0 || actDim <= 0)
                throw new InvalidDataException($"Unsupported V2BR dimensions: v{version} {obsDim}/{h1}/{h2}/{actDim}");

            int offset = 24;
            var b = new V2NeuralBrain
            {
                ModelId = modelId,
                ObsDim = obsDim,
                Hidden1 = h1,
                Hidden2 = h2,
                ActionDim = actDim,
                fc1W = ReadFloatArray(bytes, ref offset, h1 * obsDim),
                fc1B = ReadFloatArray(bytes, ref offset, h1),
                ln1W = ReadFloatArray(bytes, ref offset, h1),
                ln1B = ReadFloatArray(bytes, ref offset, h1),
                fc2W = ReadFloatArray(bytes, ref offset, h2 * h1),
                fc2B = ReadFloatArray(bytes, ref offset, h2),
                ln2W = ReadFloatArray(bytes, ref offset, h2),
                ln2B = ReadFloatArray(bytes, ref offset, h2),
                polW = ReadFloatArray(bytes, ref offset, actDim * h2),
                polB = ReadFloatArray(bytes, ref offset, actDim),
                valW = ReadFloatArray(bytes, ref offset, h2),
                valB = ReadFloatArray(bytes, ref offset, 1),
                h1Buf = new float[h1],
                h2Buf = new float[h2],
                logitsBuf = new float[actDim]
            };
            return b;
        }

        private static void LinearLayerNormRelu(
            float[] input, int inDim,
            float[] weight, float[] bias,
            float[] lnW, float[] lnB,
            float[] output, int outDim)
        {
            float sum = 0f;
            for (int o = 0; o < outDim; o++)
            {
                int row = o * inDim;
                float acc = bias[o];
                for (int i = 0; i < inDim; i++)
                {
                    acc += weight[row + i] * input[i];
                }
                output[o] = acc;
                sum += acc;
            }

            float mean = sum / outDim;
            float varSum = 0f;
            for (int o = 0; o < outDim; o++)
            {
                float d = output[o] - mean;
                varSum += d * d;
            }
            float invStd = 1f / Mathf.Sqrt((varSum / outDim) + 1e-5f);

            for (int o = 0; o < outDim; o++)
            {
                float norm = (output[o] - mean) * invStd * lnW[o] + lnB[o];
                output[o] = norm > 0f ? norm : 0f;
            }
        }

        private float ForwardHiddenAndValue(float[] obs)
        {
            LinearLayerNormRelu(obs, ObsDim, fc1W, fc1B, ln1W, ln1B, h1Buf, Hidden1);
            LinearLayerNormRelu(h1Buf, Hidden1, fc2W, fc2B, ln2W, ln2B, h2Buf, Hidden2);

            float val = valB[0];
            for (int i = 0; i < Hidden2; i++) val += valW[i] * h2Buf[i];
            return val;
        }

        /// <summary>
        /// Evaluates ONLY the FighterNet value head on a given 220-float observation (~0.08 ms, zero GC).
        /// </summary>
        public float EvaluateStateValueOnly(float[] obs)
        {
            if (obs == null || obs.Length < ObsDim) return 0f;
            return ForwardHiddenAndValue(obs);
        }

        /// <summary>
        /// Computes masked policy softmax probabilities over all legal actions and populates `outActs`/`outProbs`
        /// sorted descending (returns count stored, up to `maxK`). Zero-GC via instance buffers.
        /// </summary>
        public int GetTopLegalActions(
            float[] obs,
            bool[] legalMask,
            int maxK,
            int[] outActs,
            float[] outProbs,
            out float rootStateValue,
            out float maxSoftmaxProb)
        {
            rootStateValue = ForwardHiddenAndValue(obs);
            float maxLogit = float.NegativeInfinity;
            for (int a = 0; a < ActionDim; a++)
            {
                if (legalMask == null || a >= legalMask.Length || !legalMask[a])
                {
                    logitsBuf[a] = -1e9f;
                    continue;
                }
                int row = a * Hidden2;
                float acc = polB[a];
                for (int i = 0; i < Hidden2; i++) acc += polW[row + i] * h2Buf[i];
                logitsBuf[a] = acc;
                if (acc > maxLogit) maxLogit = acc;
            }

            float expSum = 0f;
            for (int a = 0; a < ActionDim; a++)
            {
                if (legalMask != null && a < legalMask.Length && legalMask[a])
                    expSum += Mathf.Exp(Mathf.Clamp(logitsBuf[a] - maxLogit, -20f, 0f));
            }
            if (expSum <= 0f) expSum = 1f;
            maxSoftmaxProb = 1f / expSum;

            int count = 0;
            int limit = Mathf.Min(maxK, Mathf.Min(outActs.Length, outProbs.Length));
            for (int k = 0; k < limit; k++)
            {
                int bestA = -1;
                float bestL = float.NegativeInfinity;
                for (int a = 0; a < ActionDim; a++)
                {
                    if (legalMask == null || a >= legalMask.Length || !legalMask[a]) continue;
                    bool already = false;
                    for (int prev = 0; prev < count; prev++)
                    {
                        if (outActs[prev] == a) { already = true; break; }
                    }
                    if (!already && logitsBuf[a] > bestL)
                    {
                        bestL = logitsBuf[a];
                        bestA = a;
                    }
                }
                if (bestA < 0) break;
                outActs[count] = bestA;
                outProbs[count] = Mathf.Exp(Mathf.Clamp(bestL - maxLogit, -20f, 0f)) / expSum;
                count++;
            }
            return count;
        }

        /// <summary>
        /// Runs exact FighterNet inference on obs[220] with legalMask[63] and picks the
        /// highest-probability legal action (with optional slight temperature sampling).
        /// </summary>
        public int SelectAction(
            float[] obs,
            bool[] legalMask,
            out float confidencePct,
            out float stateValue,
            bool deterministic = true)
        {
            stateValue = ForwardHiddenAndValue(obs);

            // Policy head + masking
            float maxLogit = float.NegativeInfinity;
            int bestAct = 0;
            for (int a = 0; a < ActionDim; a++)
            {
                if (a >= legalMask.Length || !legalMask[a])
                {
                    logitsBuf[a] = -1e9f;
                    continue;
                }
                int row = a * Hidden2;
                float acc = polB[a];
                for (int i = 0; i < Hidden2; i++) acc += polW[row + i] * h2Buf[i];
                logitsBuf[a] = acc;
                if (acc > maxLogit)
                {
                    maxLogit = acc;
                    bestAct = a;
                }
            }

            // Compute softmax confidence for telemetry / debugging
            float expSum = 0f;
            for (int a = 0; a < ActionDim; a++)
            {
                if (a < legalMask.Length && legalMask[a])
                    expSum += Mathf.Exp(Mathf.Clamp(logitsBuf[a] - maxLogit, -20f, 0f));
            }

            if (deterministic || expSum <= 0f)
            {
                confidencePct = expSum > 0f ? (100f / expSum) : 100f;
                return bestAct;
            }

            float r = UnityEngine.Random.value * expSum;
            float cum = 0f;
            for (int a = 0; a < ActionDim; a++)
            {
                if (a >= legalMask.Length || !legalMask[a]) continue;
                float p = Mathf.Exp(Mathf.Clamp(logitsBuf[a] - maxLogit, -20f, 0f));
                cum += p;
                if (cum >= r)
                {
                    confidencePct = 100f * p / expSum;
                    return a;
                }
            }

            confidencePct = 100f / Mathf.Max(1e-5f, expSum);
            return bestAct;
        }

        internal static bool HasAnyPassiveKind(CardData data, int silencedTurns, params string[] kinds)
        {
            if (data == null || silencedTurns > 0) return false;
            var mops = V2CardMechanicsEngine.GetMonsterOps(data);
            if (mops == null || mops.passives == null) return false;
            for (int i = 0; i < mops.passives.Count; i++)
            {
                var k = mops.passives[i]?.kind;
                if (string.IsNullOrEmpty(k)) continue;
                for (int j = 0; j < kinds.Length; j++)
                {
                    if (string.Equals(k, kinds[j], StringComparison.OrdinalIgnoreCase))
                        return true;
                }
            }
            return false;
        }

        private static bool HasAnyPassiveKind(MonsterInstance u, params string[] kinds)
        {
            if (u == null) return false;
            return HasAnyPassiveKind(u.data, u.silencedTurns, kinds);
        }

        internal static bool ListHasSubstr(List<string> passives, int silencedTurns, string substr)
        {
            if (silencedTurns > 0 || passives == null) return false;
            for (int i = 0; i < passives.Count; i++)
            {
                if (!string.IsNullOrEmpty(passives[i]) && passives[i].Contains(substr))
                    return true;
            }
            return false;
        }

        internal static bool UnitHasTaunt(CardData data, int silencedTurns, bool covTauntApplied, List<string> passives)
        {
            if (silencedTurns > 0) return false;
            return covTauntApplied
                || HasAnyPassiveKind(data, silencedTurns, "taunt", "taunt_reflect_pct", "taunt_evasion")
                || ListHasSubstr(passives, silencedTurns, "Taunt")
                || ListHasSubstr(passives, silencedTurns, "Vanguard");
        }

        internal static bool UnitHasStealth(CardData data, int silencedTurns, List<string> passives)
        {
            if (silencedTurns > 0) return false;
            return HasAnyPassiveKind(data, silencedTurns, "stealth") || ListHasSubstr(passives, silencedTurns, "Stealth");
        }

        internal static bool UnitIsMultiStrikeOrAllAttack(CardData data, bool doubleStrike, bool isAllAttack, int silencedTurns)
        {
            return doubleStrike || isAllAttack || HasAnyPassiveKind(data, silencedTurns, "double_strike", "all_attack", "strike_lane_and_commander", "all_board_and_commander");
        }

        internal static bool UnitIsDefenseOrImmune(CardData data, int silencedTurns)
        {
            return HasAnyPassiveKind(data, silencedTurns,
                "reflect", "reflect_flat", "reflect_pct", "taunt_reflect_pct",
                "evasion", "taunt_evasion", "spell_immune", "ability_immune", "spell_intercept",
                "status_immune", "rooted_immune_regen", "undying_1def", "undying_once");
        }

        internal static bool UnitIsEngineOrAura(CardData data, int silencedTurns)
        {
            return HasAnyPassiveKind(data, silencedTurns,
                "turn_heal_aura", "turn_heal_def", "turn_heal_hp", "cleanse_heal_aura", "cleanse_aura",
                "spell_power_aura", "spell_ping", "skill_conduit", "cost_discount",
                "on_spell_grow", "on_spell_buff", "on_skill_grow", "on_death_grow", "death_growth",
                "on_death_dmg", "aura_weaken_opp", "hydra_split", "ascend", "grave_scaling", "pack_aura",
                "on_summon_ping_leader", "on_elem_summon_ping_leader", "on_tribe_summon_ping_leader",
                "on_elem_summon_ping_opp", "on_tribe_summon_ping_opp",
                "on_elem_ability_ping_leader", "on_tribe_ability_ping_leader",
                "aura_tribe_atk_pct", "aura_elem_atk_pct", "aura_adj_atk");
        }

        internal static bool UnitIsLeechOrOnHitDot(CardData data, int silencedTurns)
        {
            return HasAnyPassiveKind(data, silencedTurns,
                "life_leech", "on_hit_burn", "on_hit_poison", "on_hit_bleed", "enrage", "strip_buffs_hit");
        }

        internal static bool UnitIsCleaveOrPierce(CardData data, int silencedTurns)
        {
            return HasAnyPassiveKind(data, silencedTurns, "cleave", "bypass", "pierce");
        }

        internal static int ResolveEnvElementIndex(string elem)
        {
            if (string.IsNullOrEmpty(elem)) return -1;
            string norm = EnvironmentCardData.NormalizeElement(elem);
            return ElementIndexMap.TryGetValue(norm, out int idx) ? idx : -1;
        }

        private static bool HasTaunt(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitHasTaunt(u.data, u.silencedTurns, u.covTauntApplied, u.passives);
        }

        private static bool HasStealth(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitHasStealth(u.data, u.silencedTurns, u.passives);
        }

        private static bool IsMultiStrikeOrAllAttack(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitIsMultiStrikeOrAllAttack(u.data, u.doubleStrike, u.IsAllAttack, u.silencedTurns);
        }

        private static bool IsDefenseOrImmune(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitIsDefenseOrImmune(u.data, u.silencedTurns);
        }

        private static bool IsEngineOrAura(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitIsEngineOrAura(u.data, u.silencedTurns);
        }

        private static bool IsLeechOrOnHitDot(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitIsLeechOrOnHitDot(u.data, u.silencedTurns);
        }

        private static bool IsCleaveOrPierce(MonsterInstance u)
        {
            if (u == null) return false;
            return UnitIsCleaveOrPierce(u.data, u.silencedTurns);
        }

        private static int CountBoardUnits(PlayerState p)
        {
            int c = 0;
            if (p != null && p.slots != null)
            {
                for (int i = 0; i < p.slots.Length; i++)
                    if (p.slots[i] != null && p.slots[i].IsOccupied && p.slots[i].currentMonster != null && p.slots[i].currentMonster.IsAlive)
                        c++;
            }
            return c;
        }

        /// <summary>
        /// Builds the exact 220-float normalized observation vector mirroring `battle_engine.py::get_obs()`,
        /// including the 60 Pure-RL Passive/Active/Status indicator lights at indices 160..219.
        /// </summary>
        public static float[] BuildObservation220(
            PlayerState p,
            PlayerState opp,
            int currentTurn,
            EnvironmentCardData activeEnv)
        {
            var obs = new float[ExpectedObsDim];
            if (p == null || opp == null) return obs;

            int envIdx = -1;
            if (activeEnv != null)
            {
                string norm = EnvironmentCardData.NormalizeElement(activeEnv.element);
                if (!ElementIndexMap.TryGetValue(norm, out envIdx)) envIdx = -1;
            }

            // 0..19: Global scalars
            obs[0] = p.currentHp / 500f;
            obs[1] = opp.currentHp / 500f;
            obs[2] = Mathf.Min(5f, p.currentMana / 10f);
            obs[3] = Mathf.Min(5f, p.power / 10f);
            obs[4] = Mathf.Min(5f, opp.power / 10f);
            obs[5] = (p.hand != null ? p.hand.Count : 0) / 7f;
            obs[6] = (opp.hand != null ? opp.hand.Count : 0) / 7f;
            obs[7] = (p.deck != null ? p.deck.Count : 0) / 40f;
            obs[8] = (opp.deck != null ? opp.deck.Count : 0) / 40f;
            obs[9] = (p.graveyard != null ? p.graveyard.Count : 0) / 30f;
            obs[10] = (opp.graveyard != null ? opp.graveyard.Count : 0) / 30f;
            // Unity currentTurn increments every half-turn (P1=1, P2=2, P1=3, P2=4...), whereas battle_engine.py increments once per full round.
            int fullRound = Mathf.Max(1, (currentTurn + 1) / 2);
            obs[11] = Mathf.Min(1f, fullRound / 40f);
            obs[12] = p.hasSacrificedThisTurn ? 1f : 0f;
            obs[13] = V2CardMechanicsEngine.IsLeaderActiveForPlayer(p) ? 1f : 0f;
            obs[14] = V2CardMechanicsEngine.IsCovenantActiveForPlayer(p) ? 1f : 0f;
            obs[15] = V2CardMechanicsEngine.IsLeaderActiveForPlayer(opp) ? 1f : 0f;
            obs[16] = V2CardMechanicsEngine.IsCovenantActiveForPlayer(opp) ? 1f : 0f;
            obs[17] = envIdx >= 0 ? (envIdx + 1) / 10f : 0f;
            obs[18] = activeEnv != null ? activeEnv.level / 3f : 0f;
            obs[19] = activeEnv != null ? Mathf.Min(1f, activeEnv.turnsRemaining / 10f) : 0f;

            // 20..73: Ally board (6 slots x 9 features)
            int idx = 20;
            for (int sl = 0; sl < 6; sl++)
            {
                var u = (p.slots != null && sl < p.slots.Length && p.slots[sl] != null && p.slots[sl].IsOccupied)
                    ? p.slots[sl].currentMonster : null;
                if (u != null && u.IsAlive)
                {
                    obs[idx] = 1f;
                    obs[idx + 1] = u.GetEffectiveAtk(activeEnv, p) / 35f;
                    obs[idx + 2] = u.currentDef / 60f;
                    obs[idx + 3] = (u.canAttack && u.frozenTurns <= 0) ? 1f : 0f;
                    obs[idx + 4] = HasTaunt(u) ? 1f : 0f;
                    obs[idx + 5] = u.IsBarrier ? 1f : 0f;
                    obs[idx + 6] = (u.frozenTurns > 0 || u.silencedTurns > 0) ? 1f : 0f;
                    obs[idx + 7] = (u.burnDmg + u.poisonDmg + u.bleedDmg) / 15f;
                    obs[idx + 8] = u.ActiveSkillCount / 2f;
                }
                idx += 9;
            }

            // 74..127: Enemy board (6 slots x 9 features)
            for (int sl = 0; sl < 6; sl++)
            {
                var u = (opp.slots != null && sl < opp.slots.Length && opp.slots[sl] != null && opp.slots[sl].IsOccupied)
                    ? opp.slots[sl].currentMonster : null;
                if (u != null && u.IsAlive)
                {
                    obs[idx] = 1f;
                    obs[idx + 1] = u.GetEffectiveAtk(activeEnv, opp) / 35f;
                    obs[idx + 2] = u.currentDef / 60f;
                    obs[idx + 3] = HasTaunt(u) ? 1f : 0f;
                    obs[idx + 4] = HasStealth(u) ? 1f : 0f;
                    obs[idx + 5] = u.IsBarrier ? 1f : 0f;
                    obs[idx + 6] = 0f; // spy
                    obs[idx + 7] = (u.burnDmg + u.poisonDmg + u.bleedDmg) / 15f;
                    obs[idx + 8] = (u.data != null ? u.data.cost : 1) / 7f;
                }
                idx += 9;
            }

            // 128..155: Hand cards (up to 7 x 4 features)
            int handCount = p.hand != null ? p.hand.Count : 0;
            for (int h = 0; h < 7; h++)
            {
                if (h < handCount && p.hand[h] != null)
                {
                    var c = p.hand[h];
                    float tc = 0.2f;
                    if (c.cardType == CardType.Spell) tc = 0.4f;
                    else if (c.cardType == CardType.Environment) tc = 0.6f;
                    else if (c.cardType == CardType.Leader) tc = 0.8f;
                    else if (c.cardType == CardType.Covenant) tc = 1.0f;

                    int effCost = p.GetEffectiveCardCost(c);
                    obs[idx] = tc;
                    obs[idx + 1] = effCost / 7f;
                    obs[idx + 2] = effCost <= p.currentMana ? 1f : 0f;
                    obs[idx + 3] = c.cardType == CardType.Monster
                        ? (c.atk + c.def) / 70f
                        : Mathf.Max(1, c.tier_num) / 7f;
                }
                idx += 4;
            }

            // 156..159: Summary
            obs[156] = CountBoardUnits(p) / 6f;
            obs[157] = CountBoardUnits(opp) / 6f;
            obs[158] = 0f;
            obs[159] = p.freeSkillBonus / 10f;

            // 160..177: Ally board passive lights (6 x 3)
            idx = 160;
            for (int sl = 0; sl < 6; sl++)
            {
                var u = (p.slots != null && sl < p.slots.Length && p.slots[sl] != null && p.slots[sl].IsOccupied)
                    ? p.slots[sl].currentMonster : null;
                if (u != null && u.IsAlive)
                {
                    obs[idx] = (IsMultiStrikeOrAllAttack(u) || IsCleaveOrPierce(u)) ? 1f : 0f;
                    obs[idx + 1] = IsEngineOrAura(u) ? 1f : 0f;
                    obs[idx + 2] = (IsDefenseOrImmune(u) || HasAnyPassiveKind(u, "life_leech")) ? 1f : 0f;
                }
                idx += 3;
            }

            // 178..219: Enemy board passive/active/status lights (6 x 7)
            for (int sl = 0; sl < 6; sl++)
            {
                var u = (opp.slots != null && sl < opp.slots.Length && opp.slots[sl] != null && opp.slots[sl].IsOccupied)
                    ? opp.slots[sl].currentMonster : null;
                if (u != null && u.IsAlive)
                {
                    obs[idx] = IsMultiStrikeOrAllAttack(u) ? 1f : 0f;
                    obs[idx + 1] = IsDefenseOrImmune(u) ? 1f : 0f;
                    obs[idx + 2] = IsLeechOrOnHitDot(u) ? 1f : 0f;
                    obs[idx + 3] = IsEngineOrAura(u) ? 1f : 0f;
                    obs[idx + 4] = IsCleaveOrPierce(u) ? 1f : 0f;
                    obs[idx + 5] = u.ActiveSkillCount / 2f;
                    obs[idx + 6] = (u.frozenTurns > 0 || u.silencedTurns > 0 || u.rootedTurns > 0) ? 1f : 0f;
                }
                idx += 7;
            }

            return obs;
        }

        /// <summary>
        /// Builds the exact 62-action legality mask mirroring `battle_engine.py::get_legal_mask()`.
        ///   0       : End Turn
        ///   1..7    : Sacrifice hand[h]
        ///   8..49   : Play hand[h] targeting slot s (8 + h * 6 + s)
        ///   50..61  : Activate slot s active skill k (50 + s * 2 + k)
        /// </summary>
        public static bool[] BuildLegalActionMask62(PlayerState p, PlayerState opp, GameManager gm)
        {
            var mask = new bool[ExpectedActionDim];
            mask[0] = true; // End Turn is always legal
            if (p == null || opp == null || gm == null) return mask;

            int handCount = Mathf.Min(7, p.hand != null ? p.hand.Count : 0);

            // 1..7: Sacrifice hand card h (1x/turn, UNBOUNDED Aether — never locks at 6/7/10!)
            if (!p.hasSacrificedThisTurn && p.denyDrawSacTurns <= 0 && p.power < V2CardMechanicsEngine.GetPlayerManaCap(p))
            {
                for (int h = 0; h < handCount; h++)
                {
                    if (p.hand[h] != null) mask[1 + h] = true;
                }
            }

            // 8..49: Play hand[h] at slot s
            bool canPlayAnyCard = V2CardMechanicsEngine.CanPlayerPlayAnyCard(p, out _);
            for (int h = 0; h < handCount && canPlayAnyCard; h++)
            {
                var c = p.hand[h];
                if (c == null) continue;
                int effCost = p.GetEffectiveCardCost(c);
                if (effCost > p.currentMana) continue;

                int baseAct = 8 + h * 6;
                if (c.cardType == CardType.Monster)
                {
                    if (!V2CardMechanicsEngine.CanPlayerSummonMonster(p, c, out _)) continue;
                    for (int sl = 0; sl < 6; sl++)
                    {
                        if (p.slots != null && sl < p.slots.Length && p.slots[sl] != null && !p.slots[sl].IsOccupied &&
                            V2CardMechanicsEngine.CanPlayerSummonMonsterInSlot(p, c, sl, out _))
                            mask[baseAct + sl] = true;
                    }
                }
                else if (c.cardType == CardType.Spell)
                {
                    if (V2CardMechanicsEngine.IsCovenantActiveForPlayer(p))
                    {
                        var cov = V2CardMechanicsEngine.GetCovenantOps(p.activeCovenant);
                        if (cov != null && cov.ban_self_spells) continue;
                    }
                    if (!gm.IsSpellPlayable(p, opp, c, out _)) continue;
                    SpellDatabase.NormalizeSpellMetadata(c);
                    var tmode = SpellDatabase.GetResolvedTargetMode(c);
                    if (tmode == SpellTargetMode.Enemy)
                    {
                        bool anyTarget = false;
                        for (int sl = 0; sl < 6; sl++)
                        {
                            var es = opp.slots != null && sl < opp.slots.Length ? opp.slots[sl] : null;
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive &&
                                !es.currentMonster.IsStealthed)
                            {
                                mask[baseAct + sl] = true;
                                anyTarget = true;
                            }
                        }
                        if (!anyTarget) mask[baseAct] = true;
                    }
                    else if (tmode == SpellTargetMode.Ally)
                    {
                        bool anyTarget = false;
                        for (int sl = 0; sl < 6; sl++)
                        {
                            var al = p.slots != null && sl < p.slots.Length ? p.slots[sl] : null;
                            if (al != null && al.IsOccupied && al.currentMonster != null && al.currentMonster.IsAlive)
                            {
                                mask[baseAct + sl] = true;
                                anyTarget = true;
                            }
                        }
                        if (!anyTarget) mask[baseAct] = true;
                    }
                    else
                    {
                        mask[baseAct] = true;
                    }
                }
                else if (c.cardType == CardType.Environment)
                {
                    mask[baseAct] = true;
                }
                else if (c.cardType == CardType.Leader)
                {
                    if (!p.leaderExorcised && (p.activeLeader == null || p.activeLeader.id != c.id))
                        mask[baseAct] = true;
                }
                else if (c.cardType == CardType.Covenant)
                {
                    // V4.3 Option A — Sacred Irreversible Oath: Altar locks once active until shattered!
                    if (!p.covenantDestroyed && p.activeCovenant == null)
                    {
                        var cops = V2CardMechanicsEngine.GetCovenantOps(c);
                        if (cops == null || cops.self_hp_init_loss <= 0 || p.currentHp > cops.self_hp_init_loss)
                            mask[baseAct] = true;
                    }
                }
            }

            // 50..61: Active skills on board slots 0..5, skill 0..1
            for (int sl = 0; sl < 6; sl++)
            {
                var bs = p.slots != null && sl < p.slots.Length ? p.slots[sl] : null;
                if (bs == null || !bs.IsOccupied || bs.currentMonster == null) continue;
                var m = bs.currentMonster;
                if (!m.IsAlive || m.frozenTurns > 0 || m.silencedTurns > 0 || !m.HasActiveSkill) continue;
                var mops = V2CardMechanicsEngine.GetMonsterOps(m.data);
                for (int k = 0; k < Mathf.Min(2, m.ActiveSkillCount); k++)
                {
                    if (m.IsActiveSkillUsed(k, p)) continue;
                    int skillCost = CombatSystem.Instance != null
                        ? CombatSystem.Instance.GetActiveSkillCost(p, opp, sl, m.actives[k], k)
                        : ((mops != null && mops.actives != null && k < mops.actives.Count && mops.actives[k] != null) ? Mathf.Max(0, mops.actives[k].cost) : 1);
                    if (p.freeSkillManaZero) skillCost = 0;
                    if (V2CardMechanicsEngine.IsSkillAbove1ManaBanned(p) && skillCost > 1) continue;
                    if (skillCost <= p.currentMana)
                    {
                        var v2op = (mops != null && mops.actives != null && k < mops.actives.Count) ? mops.actives[k] : null;
                        if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                        {
                            string ak = v2op.kind;
                            bool ok = true;
                            if (ak == "revive_board")
                            {
                                ok = !V2CardMechanicsEngine.IsSelfReviveBanned(p) && V2CardMechanicsEngine.CanAddMonsterToBoard(p) && p.graveyard != null && p.graveyard.Count > 0;
                            }
                            else if (ak == "spawn_token" || ak == "warrior_call")
                            {
                                ok = V2CardMechanicsEngine.CanAddMonsterToBoard(p);
                            }
                            else if (ak == "absorb_ally_atk")
                            {
                                ok = !m.IsBarrier && !m.IsAtkLocked && HasOtherAlly(p, sl, nonBarrierOnly: true, requirePositiveAtk: true);
                            }
                            else if (ak == "def_to_atk")
                            {
                                int req = v2op.v1 > 0 ? v2op.v1 : 4;
                                ok = !m.IsBarrier && !m.IsAtkLocked && m.currentDef > req + 1 && m.bonusAtk < MonsterInstance.MaxPermBonusAtk;
                            }
                            else if (ak == "flip_enemy_stats")
                            {
                                ok = HasValidEnemy(opp, nonBarrierOnly: true, excludeAtkLocked: true, excludeSpellImmune: true, requirePositiveAtk: false);
                            }
                            else if (ak == "sac_ally_draw2")
                            {
                                ok = !V2CardMechanicsEngine.IsExtraDrawBanned(p) && p.denyDrawSacTurns <= 0 && p.hand.Count < p.maxHandSize && HasOtherAlly(p, sl, false, false);
                            }
                            else if (ak == "sac_ally_aether")
                            {
                                ok = p.power < V2CardMechanicsEngine.GetPlayerManaCap(p) && HasOtherAlly(p, sl, false, false);
                            }
                            else if (ak == "mirror_enemy_exact")
                            {
                                ok = HasValidEnemy(opp, nonBarrierOnly: true, excludeAtkLocked: false, excludeSpellImmune: false, requirePositiveAtk: false);
                            }
                            else if (ak == "discard_hand_mana")
                            {
                                ok = p.hand != null && p.hand.Count > 0;
                            }
                            else if (ak == "discard_hand_2aether")
                            {
                                ok = p.hand != null && p.hand.Count > 0 && p.power < V2CardMechanicsEngine.GetPlayerManaCap(p);
                            }
                            else if (ak == "dmg_face_aether")
                            {
                                ok = p.power > 0;
                            }
                            else if (ak == "relocate_self")
                            {
                                ok = !m.IsLocked && HasEmptyBoardSlot(p);
                            }
                            else if (ak == "reposition_ally")
                            {
                                ok = HasEmptyBoardSlot(p) && HasMovableOtherAlly(p, sl);
                            }
                            else if (ak == "ally_atk_to_def")
                            {
                                ok = HasOtherAlly(p, sl, nonBarrierOnly: true, requirePositiveAtk: true, excludeAtkLocked: true);
                            }
                            else if (ak == "betray_commander")
                            {
                                ok = HasValidEnemy(opp, nonBarrierOnly: true, excludeAtkLocked: false, excludeSpellImmune: true, requirePositiveAtk: true);
                            }
                            else if (ak == "recall_enemy")
                            {
                                ok = HasValidEnemy(opp, nonBarrierOnly: false, excludeAtkLocked: false, excludeSpellImmune: false, requirePositiveAtk: false);
                            }
                            if (!ok) continue;
                        }
                        mask[50 + sl * 2 + k] = true;
                    }
                }
            }

            // 62: Aether Well Extra Draw (2 Mana -> +1 Card, once per turn)
            if (ExpectedActionDim > 62 && p.CanAetherDraw(out _))
                mask[62] = true;

            return mask;
        }

        private static bool HasEmptyBoardSlot(PlayerState p)
        {
            if (p == null || p.slots == null) return false;
            for (int i = 0; i < p.slots.Length; i++)
                if (p.slots[i] != null && !p.slots[i].IsOccupied) return true;
            return false;
        }

        private static bool HasMovableOtherAlly(PlayerState p, int selfSlot)
        {
            if (p == null || p.slots == null) return false;
            for (int i = 0; i < p.slots.Length; i++)
            {
                if (i == selfSlot || p.slots[i] == null || !p.slots[i].IsOccupied) continue;
                var u = p.slots[i].currentMonster;
                if (u != null && u.IsAlive && !u.IsLocked) return true;
            }
            return false;
        }

        private static bool HasOtherAlly(PlayerState p, int selfSlot, bool nonBarrierOnly, bool requirePositiveAtk, bool excludeAtkLocked = false)
        {
            if (p == null || p.slots == null) return false;
            for (int i = 0; i < p.slots.Length; i++)
            {
                if (i == selfSlot || p.slots[i] == null || !p.slots[i].IsOccupied) continue;
                var u = p.slots[i].currentMonster;
                if (u == null || !u.IsAlive) continue;
                if (nonBarrierOnly && u.IsBarrier) continue;
                if (excludeAtkLocked && (u.IsBarrier || u.IsAllAttack)) continue;
                if (requirePositiveAtk && (u.baseAtk + u.bonusAtk) <= 0) continue;
                return true;
            }
            return false;
        }

        private static bool HasValidEnemy(PlayerState opp, bool nonBarrierOnly, bool excludeAtkLocked, bool excludeSpellImmune, bool requirePositiveAtk)
        {
            if (opp == null || opp.slots == null) return false;
            for (int i = 0; i < opp.slots.Length; i++)
            {
                if (opp.slots[i] == null || !opp.slots[i].IsOccupied) continue;
                var u = opp.slots[i].currentMonster;
                if (u == null || !u.IsAlive) continue;
                if (nonBarrierOnly && u.IsBarrier) continue;
                if (excludeAtkLocked && (u.IsBarrier || u.IsAllAttack)) continue;
                if (excludeSpellImmune && V2CardMechanicsEngine.UnitHasPassiveKind(u, "spell_immune")) continue;
                if (requirePositiveAtk && (u.baseAtk + u.bonusAtk) <= 0) continue;
                return true;
            }
            return false;
        }
    }
}
