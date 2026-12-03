using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
#if !V3_STANDALONE_PARITY
using UnityEngine;
using MonsterCardGame.Data;
#endif

namespace MonsterCardGame.Core
{
    /// <summary>
    /// Pure-C# Zero-Dependency Inference Core for Arena Lab V3 `MasterFighterV3` (`V3B1` binary).
    /// Supports BOTH exact FP32 (Windows x64) and FP16 quantized weights (Android / mobile),
    /// pre-allocated zero-GC scratchpads, 3-layer Pre-LN 4-head Transformer over 40 tokens,
    /// Action-Aligned 123-Action Policy Head, Critic Value Head, and Auxiliary Threat/Lethal Heads.
    ///
    /// Compile-clean both inside Unity (`UnityGame`) AND as a standalone C# parity verification library
    /// (`#define V3_STANDALONE_PARITY`) for exact Python-vs-C# 600-state Golden Parity testing!
    /// </summary>
    public sealed class V3BrainCore
    {
        public const int TotalTokens = 39;
        public const int SeqLen = 40; // [CLS] + 39 tokens
        public const int LiveFeatDim = 36;
        public const int GlobalFeatDim = 32;
        public const int BoardSlots = 6;
        public const int MaxHand = 7;
        public const int ActionDim = 123;
        public const int NumZones = 10;

        public const int IdxAllyBoard = 0;
        public const int IdxEnemyBoard = 6;
        public const int IdxAllyHand = 12;
        public const int IdxAllyLeader = 19;
        public const int IdxEnemyLeader = 20;
        public const int IdxAllyCovenant = 21;
        public const int IdxEnemyCovenant = 22;
        public const int IdxEnvironment = 23;
        public const int IdxAllyGrave = 24;
        public const int IdxEnemyGrave = 32;

        private static readonly int[] TokenZoneIds = new int[TotalTokens]
        {
            0,0,0,0,0,0,        // Ally Board (6)
            1,1,1,1,1,1,        // Enemy Board (6)
            2,2,2,2,2,2,2,      // Ally Hand (7)
            3,4,5,6,7,          // AllyLeader, EnemyLeader, AllyCov, EnemyCov, Env
            8,8,8,8,8,8,8,8,    // Ally Graveyard (8: mana 1..7 + top spell)
            9,9,9,9,9,9,9       // Enemy Graveyard (7: mana 1..7)
        };

        public bool IsFp16 { get; private set; }
        public int NumCards { get; private set; }
        public int DModel { get; private set; }
        public int NHeads { get; private set; }
        public int NLayers { get; private set; }
        public int DFf { get; private set; }

        // Weights
        private float[] cachedCardEmbs;
        private float[] liveW0, liveB0, liveLnW, liveLnB;
        private float[] zoneEmbW, tokenPosEmb;
        private float[] globW0, globB0, globLn0W, globLn0B, globW1, globB1, globLn1W, globLn1B;
        private float[] clsToken, tokenInLnW, tokenInLnB;

        private struct BlockWeights
        {
            public float[] ln1W, ln1B, qkvW, qkvB, outW, outB;
            public float[] ln2W, ln2B, ff0W, ff0B, ff2W, ff2B;
        }
        private BlockWeights[] blocks;
        private float[] finalLnW, finalLnB;

        private float[] targetSideEmbW, slotCoordEmbW, skillIdxEmbW;
        private float[] endW0, endB0, endW2, endB2;
        private float[] aethW0, aethB0, aethW2, aethB2;
        private float[] sacW0, sacB0, sacW2, sacB2;
        private float[] playW0, playB0, playW2, playB2;
        private float[] actW0, actB0, actW2, actB2;
        private float[] valW0, valB0, valW2, valB2;
        private float[] thrW0, thrB0, thrW2, thrB2;
        private float[] letW0, letB0, letW2, letB2;

        // Reusable zero-GC scratch buffers
        private float[] seqBuf, seqNormBuf, qkvBuf, attnScores, attnCtx, ffnHidden;
        private float[] seqMaskBuf, liveTmp, globTmp0, globTmp1;
        private float[] headInBuf, headHidBuf;
        // Exact algebraic pre-projection caches for PlayHead (42 actions) & ActiveHead (72 actions)
        private float[] playCtxP, playHandP, playTgtAllyP, playTgtEnemyP, playOppAllyP, playOppEnemyP, playSideP, playSlotP;
        private float[] playTgtNoneP, playOppNoneP, actTgtNoneP;
        private float[] actCtxP, actCasterP, actTgtAllyP, actTgtEnemyP, actSkillP, actSideP, actSlotP;

        public static V3BrainCore LoadFromBytes(byte[] data)
        {
            using (var ms = new MemoryStream(data, false))
            using (var br = new BinaryReader(ms))
            {
                return LoadFromReader(br);
            }
        }

        public static V3BrainCore LoadFromFile(string path)
        {
            return LoadFromBytes(File.ReadAllBytes(path));
        }

        private static V3BrainCore LoadFromReader(BinaryReader br)
        {
            byte[] magic = br.ReadBytes(4);
            if (magic.Length != 4 || magic[0] != (byte)'V' || magic[1] != (byte)'3' || magic[2] != (byte)'B' || magic[3] != (byte)'1')
                throw new InvalidDataException("Invalid V3B1 binary header.");

            int flags = br.ReadInt32();
            int numCards = br.ReadInt32();
            int dModel = br.ReadInt32();
            int nHeads = br.ReadInt32();
            int nLayers = br.ReadInt32();
            int dFf = br.ReadInt32();
            int actDim = br.ReadInt32();
            if (actDim != ActionDim)
                throw new InvalidDataException($"Expected ActionDim={ActionDim}, got {actDim}");

            bool fp16 = (flags & 1) != 0;
            var b = new V3BrainCore
            {
                IsFp16 = fp16,
                NumCards = numCards,
                DModel = dModel,
                NHeads = nHeads,
                NLayers = nLayers,
                DFf = dFf
            };

            float[] R(int count) => ReadFloatArray(br, count, fp16);

            b.cachedCardEmbs = R(numCards * dModel);
            b.liveW0 = R(dModel * LiveFeatDim); b.liveB0 = R(dModel);
            b.liveLnW = R(dModel); b.liveLnB = R(dModel);
            b.zoneEmbW = R(NumZones * dModel);
            b.tokenPosEmb = R(TotalTokens * dModel);

            b.globW0 = R(dModel * GlobalFeatDim); b.globB0 = R(dModel);
            b.globLn0W = R(dModel); b.globLn0B = R(dModel);
            b.globW1 = R(dModel * dModel); b.globB1 = R(dModel);
            b.globLn1W = R(dModel); b.globLn1B = R(dModel);
            b.clsToken = R(dModel);
            b.tokenInLnW = R(dModel); b.tokenInLnB = R(dModel);

            b.blocks = new BlockWeights[nLayers];
            for (int l = 0; l < nLayers; l++)
            {
                b.blocks[l] = new BlockWeights
                {
                    ln1W = R(dModel), ln1B = R(dModel),
                    qkvW = R((dModel * 3) * dModel), qkvB = R(dModel * 3),
                    outW = R(dModel * dModel), outB = R(dModel),
                    ln2W = R(dModel), ln2B = R(dModel),
                    ff0W = R(dFf * dModel), ff0B = R(dFf),
                    ff2W = R(dModel * dFf), ff2B = R(dModel),
                };
            }
            b.finalLnW = R(dModel); b.finalLnB = R(dModel);

            b.targetSideEmbW = R(4 * 32);
            b.slotCoordEmbW = R(BoardSlots * 32);
            b.skillIdxEmbW = R(2 * 32);

            b.endW0 = R(64 * dModel); b.endB0 = R(64); b.endW2 = R(64); b.endB2 = R(1);
            b.aethW0 = R(64 * dModel); b.aethB0 = R(64); b.aethW2 = R(64); b.aethB2 = R(1);
            b.sacW0 = R(64 * (dModel * 2)); b.sacB0 = R(64); b.sacW2 = R(64); b.sacB2 = R(1);
            b.playW0 = R(128 * (dModel * 4 + 64)); b.playB0 = R(128); b.playW2 = R(128); b.playB2 = R(1);
            b.actW0 = R(128 * (dModel * 3 + 96)); b.actB0 = R(128); b.actW2 = R(128); b.actB2 = R(1);
            b.valW0 = R(128 * dModel); b.valB0 = R(128); b.valW2 = R(128); b.valB2 = R(1);
            b.thrW0 = R(64 * (dModel * 2)); b.thrB0 = R(64); b.thrW2 = R(64); b.thrB2 = R(1);
            b.letW0 = R(64 * dModel); b.letB0 = R(64); b.letW2 = R(64); b.letB2 = R(1);

            b.AllocateScratch();
            return b;
        }

        private void AllocateScratch()
        {
            seqBuf = new float[SeqLen * DModel];
            seqNormBuf = new float[SeqLen * DModel];
            qkvBuf = new float[SeqLen * DModel * 3];
            attnScores = new float[SeqLen];
            attnCtx = new float[SeqLen * DModel];
            ffnHidden = new float[DFf];
            seqMaskBuf = new float[SeqLen];
            liveTmp = new float[DModel];
            globTmp0 = new float[DModel];
            globTmp1 = new float[DModel];
            headInBuf = new float[DModel * 4 + 96];
            headHidBuf = new float[128];

            // Factored head pre-projection scratchpads (zero GC, algebraically exact)
            playCtxP = new float[128];
            playHandP = new float[MaxHand * 128];
            playTgtAllyP = new float[BoardSlots * 128];
            playTgtEnemyP = new float[BoardSlots * 128];
            playOppAllyP = new float[BoardSlots * 128];
            playOppEnemyP = new float[BoardSlots * 128];
            playSideP = new float[4 * 128];
            playSlotP = new float[BoardSlots * 128];
            playTgtNoneP = new float[128];
            playOppNoneP = new float[128];
            actTgtNoneP = new float[128];

            actCtxP = new float[128];
            actCasterP = new float[BoardSlots * 128];
            actTgtAllyP = new float[BoardSlots * 128];
            actTgtEnemyP = new float[BoardSlots * 128];
            actSkillP = new float[2 * 128];
            actSideP = new float[4 * 128];
            actSlotP = new float[BoardSlots * 128];
        }

        private static float[] ReadFloatArray(BinaryReader br, int count, bool fp16)
        {
            float[] dst = new float[count];
            if (!fp16)
            {
                byte[] raw = br.ReadBytes(count * 4);
                Buffer.BlockCopy(raw, 0, dst, 0, count * 4);
            }
            else
            {
                byte[] raw = br.ReadBytes(count * 2);
                for (int i = 0; i < count; i++)
                {
                    ushort bits = (ushort)(raw[i * 2] | (raw[i * 2 + 1] << 8));
                    dst[i] = HalfToFloat(bits);
                }
            }
            return dst;
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private static float HalfToFloat(ushort h)
        {
            int sign = (h >> 15) & 0x1;
            int exp = (h >> 10) & 0x1F;
            int mant = h & 0x3FF;
            int f;
            if (exp == 0)
            {
                if (mant == 0)
                {
                    f = sign << 31;
                }
                else
                {
                    while ((mant & 0x400) == 0) { mant <<= 1; exp--; }
                    exp++;
                    mant &= ~0x400;
                    f = (sign << 31) | ((exp + 112) << 23) | (mant << 13);
                }
            }
            else if (exp == 31)
            {
                f = (sign << 31) | 0x7F800000 | (mant << 13);
            }
            else
            {
                f = (sign << 31) | ((exp + 112) << 23) | (mant << 13);
            }
            return BitConverter.ToSingle(BitConverter.GetBytes(f), 0);
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private static float Gelu(float x)
        {
            // Exact PyTorch nn.GELU(approximate='none'): 0.5 * x * (1 + erf(x / sqrt(2)))
            double z = x * 0.7071067811865475244;
            double az = Math.Abs(z);
            double t = 1.0 / (1.0 + 0.3275911 * az);
            double poly = (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t;
            double erfAbs = 1.0 - poly * Math.Exp(-az * az);
            double erf = z >= 0.0 ? erfAbs : -erfAbs;
            return (float)(0.5 * x * (1.0 + erf));
        }

        private static void LayerNormInPlace(float[] vec, int offset, int dim, float[] w, float[] b)
        {
            double sum = 0.0;
            for (int i = 0; i < dim; i++) sum += vec[offset + i];
            double mean = sum / dim;
            double vsum = 0.0;
            for (int i = 0; i < dim; i++)
            {
                double d = vec[offset + i] - mean;
                vsum += d * d;
            }
            float invStd = (float)(1.0 / Math.Sqrt(vsum / dim + 1e-5));
            for (int i = 0; i < dim; i++)
                vec[offset + i] = (float)((vec[offset + i] - mean) * invStd) * w[i] + b[i];
        }

        private static void LayerNormCopy(float[] src, int srcOff, float[] dst, int dstOff, int dim, float[] w, float[] b)
        {
            double sum = 0.0;
            for (int i = 0; i < dim; i++) sum += src[srcOff + i];
            double mean = sum / dim;
            double vsum = 0.0;
            for (int i = 0; i < dim; i++)
            {
                double d = src[srcOff + i] - mean;
                vsum += d * d;
            }
            float invStd = (float)(1.0 / Math.Sqrt(vsum / dim + 1e-5));
            for (int i = 0; i < dim; i++)
                dst[dstOff + i] = (float)((src[srcOff + i] - mean) * invStd) * w[i] + b[i];
        }

        private static void Linear(float[] x, int xOff, int inDim, float[] w, float[] b, float[] y, int yOff, int outDim)
        {
            for (int o = 0; o < outDim; o++)
            {
                int wRow = o * inDim;
                float acc0 = b[o], acc1 = 0f, acc2 = 0f, acc3 = 0f;
                int i = 0;
                int lim = inDim - 3;
                for (; i < lim; i += 4)
                {
                    acc0 += x[xOff + i] * w[wRow + i];
                    acc1 += x[xOff + i + 1] * w[wRow + i + 1];
                    acc2 += x[xOff + i + 2] * w[wRow + i + 2];
                    acc3 += x[xOff + i + 3] * w[wRow + i + 3];
                }
                float acc = (acc0 + acc1) + (acc2 + acc3);
                for (; i < inDim; i++) acc += x[xOff + i] * w[wRow + i];
                y[yOff + o] = acc;
            }
        }

        /// <summary>Computes slice matrix-vector product W[:, colOff : colOff+sliceDim] @ x[xOff : xOff+sliceDim] (no bias).</summary>
        private static void LinearSliceNoBias(
            float[] x, int xOff, int sliceDim, float[] w, int totalInDim, int colOff, float[] y, int yOff, int outDim)
        {
            for (int o = 0; o < outDim; o++)
            {
                int wRow = o * totalInDim + colOff;
                float acc0 = 0f, acc1 = 0f, acc2 = 0f, acc3 = 0f;
                int i = 0;
                int lim = sliceDim - 3;
                for (; i < lim; i += 4)
                {
                    acc0 += x[xOff + i] * w[wRow + i];
                    acc1 += x[xOff + i + 1] * w[wRow + i + 1];
                    acc2 += x[xOff + i + 2] * w[wRow + i + 2];
                    acc3 += x[xOff + i + 3] * w[wRow + i + 3];
                }
                float acc = (acc0 + acc1) + (acc2 + acc3);
                for (; i < sliceDim; i++) acc += x[xOff + i] * w[wRow + i];
                y[yOff + o] = acc;
            }
        }

        private float MlpScalar(float[] x, int inDim, float[] w0, float[] b0, int hidDim, float[] w2, float[] b2)
        {
            Linear(x, 0, inDim, w0, b0, headHidBuf, 0, hidDim);
            float acc = b2[0];
            for (int i = 0; i < hidDim; i++) acc += Gelu(headHidBuf[i]) * w2[i];
            return acc;
        }

        public void Evaluate(
            int[] tokenCardIds,
            float[] tokenLiveFeats,
            float[] tokenMask,
            float[] globalFeats,
            int[] handTargetSide,
            int[] skillTargetSide,
            bool[] legalMask,
            float[] outRawLogits,
            float[] outMaskedLogits,
            out float outValue,
            float[] outEnemyThreat,
            out float outLethalLogit
        )
        {
            int D = DModel;

            // 1. Global [CLS] token (seqBuf[0])
            Linear(globalFeats, 0, GlobalFeatDim, globW0, globB0, globTmp0, 0, D);
            LayerNormInPlace(globTmp0, 0, D, globLn0W, globLn0B);
            for (int i = 0; i < D; i++) globTmp0[i] = Gelu(globTmp0[i]);
            Linear(globTmp0, 0, D, globW1, globB1, globTmp1, 0, D);
            LayerNormInPlace(globTmp1, 0, D, globLn1W, globLn1B);
            for (int i = 0; i < D; i++) seqBuf[i] = clsToken[i] + globTmp1[i];
            seqMaskBuf[0] = 1.0f;

            // 2. 39 Entity tokens (seqBuf[1..39])
            for (int t = 0; t < TotalTokens; t++)
            {
                float m = tokenMask[t];
                seqMaskBuf[1 + t] = m;
                int dstOff = (1 + t) * D;
                if (m <= 0.0f)
                {
                    Array.Clear(seqBuf, dstOff, D);
                    continue;
                }
                int cid = tokenCardIds[t];
                if (cid < 0 || cid >= NumCards) cid = 0;
                int cardOff = cid * D;
                int zoneOff = TokenZoneIds[t] * D;
                int posOff = t * D;

                Linear(tokenLiveFeats, t * LiveFeatDim, LiveFeatDim, liveW0, liveB0, liveTmp, 0, D);
                LayerNormInPlace(liveTmp, 0, D, liveLnW, liveLnB);
                for (int i = 0; i < D; i++)
                    seqBuf[dstOff + i] = cachedCardEmbs[cardOff + i] + Gelu(liveTmp[i]) + zoneEmbW[zoneOff + i] + tokenPosEmb[posOff + i];
                LayerNormInPlace(seqBuf, dstOff, D, tokenInLnW, tokenInLnB);
            }

            // 3. 3-Layer Pre-LN 4-Head Self-Attention Transformer (skipping masked-out padded tokens — algebraically exact!)
            int headDim = D / NHeads;
            float invSqrtHd = (float)(1.0 / Math.Sqrt(headDim));

            for (int l = 0; l < NLayers; l++)
            {
                ref BlockWeights blk = ref blocks[l];
                // Pre-LN + QKV only for valid non-padded tokens
                for (int s = 0; s < SeqLen; s++)
                {
                    if (seqMaskBuf[s] <= 0.0f) continue;
                    LayerNormCopy(seqBuf, s * D, seqNormBuf, s * D, D, blk.ln1W, blk.ln1B);
                    Linear(seqNormBuf, s * D, D, blk.qkvW, blk.qkvB, qkvBuf, s * D * 3, D * 3);
                }
                // Multi-head attention over valid tokens only
                for (int s = 0; s < SeqLen; s++)
                {
                    if (seqMaskBuf[s] > 0.0f) Array.Clear(attnCtx, s * D, D);
                }
                for (int h = 0; h < NHeads; h++)
                {
                    int hOff = h * headDim;
                    for (int qi = 0; qi < SeqLen; qi++)
                    {
                        if (seqMaskBuf[qi] <= 0.0f) continue;
                        int qBase = qi * (D * 3) + hOff;
                        float maxSc = -1e30f;
                        for (int ki = 0; ki < SeqLen; ki++)
                        {
                            if (seqMaskBuf[ki] <= 0.0f) continue;
                            int kBase = ki * (D * 3) + D + hOff;
                            float dot = 0.0f;
                            for (int d = 0; d < headDim; d++) dot += qkvBuf[qBase + d] * qkvBuf[kBase + d];
                            float sc = dot * invSqrtHd;
                            attnScores[ki] = sc;
                            if (sc > maxSc) maxSc = sc;
                        }
                        float sumExp = 0.0f;
                        for (int ki = 0; ki < SeqLen; ki++)
                        {
                            if (seqMaskBuf[ki] <= 0.0f) continue;
                            float e = (float)Math.Exp(attnScores[ki] - maxSc);
                            attnScores[ki] = e;
                            sumExp += e;
                        }
                        float invSum = 1.0f / sumExp;
                        int outBase = qi * D + hOff;
                        for (int ki = 0; ki < SeqLen; ki++)
                        {
                            if (seqMaskBuf[ki] <= 0.0f) continue;
                            float p = attnScores[ki] * invSum;
                            int vBase = ki * (D * 3) + (D * 2) + hOff;
                            for (int d = 0; d < headDim; d++) attnCtx[outBase + d] += p * qkvBuf[vBase + d];
                        }
                    }
                }
                // Output projection + Residual + Pre-LN FFN only for valid tokens
                for (int s = 0; s < SeqLen; s++)
                {
                    if (seqMaskBuf[s] <= 0.0f) continue;
                    int sOff = s * D;
                    Linear(attnCtx, sOff, D, blk.outW, blk.outB, liveTmp, 0, D);
                    for (int i = 0; i < D; i++) seqBuf[sOff + i] += liveTmp[i];

                    LayerNormCopy(seqBuf, sOff, seqNormBuf, sOff, D, blk.ln2W, blk.ln2B);
                    Linear(seqNormBuf, sOff, D, blk.ff0W, blk.ff0B, ffnHidden, 0, DFf);
                    for (int i = 0; i < DFf; i++) ffnHidden[i] = Gelu(ffnHidden[i]);
                    Linear(ffnHidden, 0, DFf, blk.ff2W, blk.ff2B, liveTmp, 0, D);
                    for (int i = 0; i < D; i++) seqBuf[sOff + i] += liveTmp[i];
                }
            }

            // Final LayerNorm (exact across all 40 positions, including padded slots -> finalLnB)
            for (int s = 0; s < SeqLen; s++)
            {
                if (seqMaskBuf[s] <= 0.0f)
                {
                    Array.Copy(finalLnB, 0, seqBuf, s * D, D);
                }
                else
                {
                    LayerNormInPlace(seqBuf, s * D, D, finalLnW, finalLnB);
                }
            }

            // 4. Action-Aligned Policy Head (123 Actions) — Exact Algebraic Pre-Projection Factoring!
            // Action 0: EndTurn
            Array.Copy(seqBuf, 0, headInBuf, 0, D);
            outRawLogits[0] = MlpScalar(headInBuf, D, endW0, endB0, 64, endW2, endB2);

            // Actions 1..7: Sacrifice h (0..6)
            for (int h = 0; h < MaxHand; h++)
            {
                Array.Copy(seqBuf, 0, headInBuf, 0, D);
                Array.Copy(seqBuf, (1 + IdxAllyHand + h) * D, headInBuf, D, D);
                outRawLogits[1 + h] = MlpScalar(headInBuf, D * 2, sacW0, sacB0, 64, sacW2, sacB2);
            }

            // Actions 8..49: Play h (0..6) at slot s (0..5) — Factored W*[ctx, hand, tgt, opp, side, slot] + b
            int pIn = D * 4 + 64;
            LinearSliceNoBias(seqBuf, 0, D, playW0, pIn, 0, playCtxP, 0, 128);
            LinearSliceNoBias(seqBuf, 0, D, playW0, pIn, D * 2, playTgtNoneP, 0, 128);
            LinearSliceNoBias(seqBuf, 0, D, playW0, pIn, D * 3, playOppNoneP, 0, 128);
            for (int h = 0; h < MaxHand; h++)
                LinearSliceNoBias(seqBuf, (1 + IdxAllyHand + h) * D, D, playW0, pIn, D, playHandP, h * 128, 128);
            for (int s = 0; s < BoardSlots; s++)
            {
                int aOff = (1 + IdxAllyBoard + s) * D;
                int eOff = (1 + IdxEnemyBoard + s) * D;
                LinearSliceNoBias(seqBuf, aOff, D, playW0, pIn, D * 2, playTgtAllyP, s * 128, 128);
                LinearSliceNoBias(seqBuf, eOff, D, playW0, pIn, D * 2, playTgtEnemyP, s * 128, 128);
                LinearSliceNoBias(seqBuf, aOff, D, playW0, pIn, D * 3, playOppAllyP, s * 128, 128);
                LinearSliceNoBias(seqBuf, eOff, D, playW0, pIn, D * 3, playOppEnemyP, s * 128, 128);
                LinearSliceNoBias(slotCoordEmbW, s * 32, 32, playW0, pIn, D * 4 + 32, playSlotP, s * 128, 128);
            }
            for (int sd = 0; sd < 4; sd++)
                LinearSliceNoBias(targetSideEmbW, sd * 32, 32, playW0, pIn, D * 4, playSideP, sd * 128, 128);

            for (int h = 0; h < MaxHand; h++)
            {
                int side = handTargetSide[h];
                int hP = h * 128;
                int sdP = side * 128;
                for (int s = 0; s < BoardSlots; s++)
                {
                    int sP = s * 128;
                    float[] tArr = (side == 1) ? playTgtAllyP : ((side == 2 || side == 3) ? playTgtEnemyP : playTgtNoneP);
                    float[] oArr = (side == 1) ? playOppEnemyP : ((side == 2 || side == 3) ? playOppAllyP : playOppNoneP);
                    int toOff = (side == 0) ? 0 : sP;
                    float acc = playB2[0];
                    for (int i = 0; i < 128; i++)
                    {
                        float pre = playB0[i] + playCtxP[i] + playHandP[hP + i] + tArr[toOff + i] + oArr[toOff + i] + playSideP[sdP + i] + playSlotP[sP + i];
                        acc += Gelu(pre) * playW2[i];
                    }
                    outRawLogits[8 + h * BoardSlots + s] = acc;
                }
            }

            // Actions 50..121: Active (caster s, skill k, target t) — Factored W*[ctx, caster, tgt, sk, side, slot] + b
            int aIn = D * 3 + 96;
            LinearSliceNoBias(seqBuf, 0, D, actW0, aIn, 0, actCtxP, 0, 128);
            LinearSliceNoBias(seqBuf, 0, D, actW0, aIn, D * 2, actTgtNoneP, 0, 128);
            for (int s = 0; s < BoardSlots; s++)
            {
                int aOff = (1 + IdxAllyBoard + s) * D;
                int eOff = (1 + IdxEnemyBoard + s) * D;
                LinearSliceNoBias(seqBuf, aOff, D, actW0, aIn, D, actCasterP, s * 128, 128);
                LinearSliceNoBias(seqBuf, aOff, D, actW0, aIn, D * 2, actTgtAllyP, s * 128, 128);
                LinearSliceNoBias(seqBuf, eOff, D, actW0, aIn, D * 2, actTgtEnemyP, s * 128, 128);
                LinearSliceNoBias(slotCoordEmbW, s * 32, 32, actW0, aIn, D * 3 + 64, actSlotP, s * 128, 128);
            }
            for (int k = 0; k < 2; k++)
                LinearSliceNoBias(skillIdxEmbW, k * 32, 32, actW0, aIn, D * 3, actSkillP, k * 128, 128);
            for (int sd = 0; sd < 4; sd++)
                LinearSliceNoBias(targetSideEmbW, sd * 32, 32, actW0, aIn, D * 3 + 32, actSideP, sd * 128, 128);

            for (int s = 0; s < BoardSlots; s++)
            {
                int cP = s * 128;
                for (int k = 0; k < 2; k++)
                {
                    int skFlat = s * 2 + k;
                    int side = skillTargetSide[skFlat];
                    int kP = k * 128;
                    int sdP = side * 128;
                    float[] tArr = (side == 1) ? actTgtAllyP : ((side == 2) ? actTgtEnemyP : actTgtNoneP);
                    for (int t = 0; t < BoardSlots; t++)
                    {
                        int tP = t * 128;
                        int toOff = (side == 0) ? 0 : tP;
                        float acc = actB2[0];
                        for (int i = 0; i < 128; i++)
                        {
                            float pre = actB0[i] + actCtxP[i] + actCasterP[cP + i] + tArr[toOff + i] + actSkillP[kP + i] + actSideP[sdP + i] + actSlotP[tP + i];
                            acc += Gelu(pre) * actW2[i];
                        }
                        outRawLogits[50 + skFlat * BoardSlots + t] = acc;
                    }
                }
            }

            // Action 122: Aether Draw
            Array.Copy(seqBuf, 0, headInBuf, 0, D);
            outRawLogits[122] = MlpScalar(headInBuf, D, aethW0, aethB0, 64, aethW2, aethB2);

            // Legal mask
            for (int a = 0; a < ActionDim; a++)
                outMaskedLogits[a] = (legalMask == null || legalMask[a]) ? outRawLogits[a] : -1e9f;

            // Critic Value & Auxiliary Heads
            Array.Copy(seqBuf, 0, headInBuf, 0, D);
            outValue = MlpScalar(headInBuf, D, valW0, valB0, 128, valW2, valB2);
            outLethalLogit = MlpScalar(headInBuf, D, letW0, letB0, 64, letW2, letB2);

            if (outEnemyThreat != null)
            {
                for (int s = 0; s < BoardSlots; s++)
                {
                    Array.Copy(seqBuf, 0, headInBuf, 0, D);
                    Array.Copy(seqBuf, (1 + IdxEnemyBoard + s) * D, headInBuf, D, D);
                    outEnemyThreat[s] = MlpScalar(headInBuf, D * 2, thrW0, thrB0, 64, thrW2, thrB2);
                }
            }
        }
    }

#if !V3_STANDALONE_PARITY
    /// <summary>
    /// Unity Runtime Wrapper for Arena Lab V3 `MasterFighterV3` + 5-Tier Difficulty Ladder Loader.
    /// Automatically uses FP16 weights on Android/iOS and FP32 weights on Windows x64!
    /// </summary>
    public sealed class V3MasterFighterBrain
    {
        public string TierKey { get; private set; }
        public V3BrainCore Core { get; private set; }

        private static readonly Dictionary<string, V3MasterFighterBrain> Cache =
            new Dictionary<string, V3MasterFighterBrain>(StringComparer.OrdinalIgnoreCase);

        private readonly int[] tokenCardIds = new int[V3BrainCore.TotalTokens];
        private readonly float[] tokenLive = new float[V3BrainCore.TotalTokens * V3BrainCore.LiveFeatDim];
        private readonly float[] tokenMask = new float[V3BrainCore.TotalTokens];
        private readonly float[] globalFeats = new float[V3BrainCore.GlobalFeatDim];
        private readonly int[] handTargetSide = new int[V3BrainCore.MaxHand];
        private readonly int[] skillTargetSide = new int[V3BrainCore.BoardSlots * 2];
        private readonly float[] rawLogits = new float[V3BrainCore.ActionDim];
        private readonly float[] maskedLogits = new float[V3BrainCore.ActionDim];
        private readonly float[] enemyThreats = new float[V3BrainCore.BoardSlots];

        private V3MasterFighterBrain(string tierKey, V3BrainCore core)
        {
            TierKey = tierKey;
            Core = core;
        }

        public static void ClearCache() => Cache.Clear();

        /// <summary>
        /// Loads MasterFighterV3 or any Single-Player Difficulty Tier
        /// (`master_fighter_v3`, `tier1_novice`, `tier2_apprentice`, `tier3_tactician`, `tier4_veteran`, `tier5_grandmaster`).
        /// </summary>
        public static V3MasterFighterBrain Load(string tierKey = "master_fighter_v3", bool? preferFp16 = null)
        {
            bool useFp16 = preferFp16 ?? (Application.platform == RuntimePlatform.Android || Application.platform == RuntimePlatform.IPhonePlayer);
            string cacheKey = $"{tierKey}:{(useFp16 ? "fp16" : "fp32")}";
            if (Cache.TryGetValue(cacheKey, out var cached)) return cached;

            string resName = useFp16 ? $"V3Brains/{tierKey}_fp16" : $"V3Brains/{tierKey}";
            TextAsset ta = Resources.Load<TextAsset>(resName);
            if (ta == null && useFp16) ta = Resources.Load<TextAsset>($"V3Brains/{tierKey}");
            if (ta == null && tierKey != "master_fighter_v3")
                ta = Resources.Load<TextAsset>(useFp16 ? "V3Brains/master_fighter_v3_fp16" : "V3Brains/master_fighter_v3");
            if (ta == null) return null;

            var brain = new V3MasterFighterBrain(tierKey, V3BrainCore.LoadFromBytes(ta.bytes));
            Cache[cacheKey] = brain;
            return brain;
        }

        public static int GetTargetSideCodeForActive(string kind)
        {
            switch (kind)
            {
                case "buff_ally":
                case "double_skill_1t":
                case "grant_double_strike":
                case "recall_ally":
                case "sac_ally_draw2":
                case "sac_ally_aether":
                case "reposition_ally":
                case "ally_atk_to_def":
                    return 1; // Ally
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
                    return 2; // Enemy
                default:
                    return 0; // None
            }
        }

        public static int GetTargetSideCodeForSpell(CardData card)
        {
            if (card == null) return 0;
            var sop = V2CardMechanicsEngine.GetSpellOps(card);
            if (sop == null || string.IsNullOrEmpty(sop.kind)) return 0;
            if (sop.kind == "spy_plant_spell") return 3;
            if (sop.kind == "melt_enemy_def") return sop.aoe ? 0 : 2;
            if (sop.kind == "def_slam") return sop.center_aoe ? 0 : 2;
            if (sop.kind == "recall_spell") return sop.enemy ? 2 : 1;
            if (sop.kind == "clone_board") return sop.from_enemy ? 2 : 1;
            switch (sop.kind)
            {
                case "dmg_single":
                case "execute_enemy":
                case "polymorph":
                case "pull_hook_spell":
                case "mind_control":
                case "shifting_curse":
                case "cleave_enemy":
                    return 2;
                case "buff_ally":
                case "stat_flip":
                case "grant_double_strike":
                case "double_skill_1t":
                case "trigger_lb":
                case "swap_lanes":
                case "swap_atk_enemy":
                    return 1;
                default:
                    return 0;
            }
        }

        /// <summary>
        /// Decodes a V3 123-space action index into human/engine coordinates:
        ///   type: 0=EndTurn, 1=Sacrifice(handIdx), 2=PlayHand(handIdx, slot),
        ///         3=ActiveSkill(casterSlot, skillIdx, targetSlot), 4=AetherDraw
        /// </summary>
        public static void DecodeActionV3(int action, out int actionType, out int a, out int b, out int c)
        {
            a = b = c = 0;
            if (action == 0) { actionType = 0; return; }
            if (action >= 1 && action <= 7) { actionType = 1; a = action - 1; return; }
            if (action >= 8 && action <= 49)
            {
                int rel = action - 8;
                actionType = 2; a = rel / 6; b = rel % 6; return;
            }
            if (action >= 50 && action <= 121)
            {
                int rel = action - 50;
                int skFlat = rel / 6;
                actionType = 3; a = skFlat / 2; b = skFlat % 2; c = rel % 6; return;
            }
            actionType = 4;
        }

        /// <summary>
        /// Extracts strictly zero-leakage V3 observation from Unity PlayerState (NEVER reads `opp.hand` IDs!).
        /// Returns chosen action in [0..122], along with Critic value, Lethal probability, and softmax confidence %.
        /// </summary>
        public int SelectAction(
            PlayerState ai,
            PlayerState opp,
            bool[] legalMask123,
            out float outValue,
            out float outLethalProb,
            out float outConfPct,
            int actionsThisTurn = 0)
        {
            Array.Clear(tokenCardIds, 0, tokenCardIds.Length);
            Array.Clear(tokenLive, 0, tokenLive.Length);
            Array.Clear(tokenMask, 0, tokenMask.Length);
            Array.Clear(globalFeats, 0, globalFeats.Length);
            Array.Clear(handTargetSide, 0, handTargetSide.Length);
            Array.Clear(skillTargetSide, 0, skillTargetSide.Length);

            var gm = GameManager.Instance;
            int rawTurn = gm != null ? gm.currentTurn : 1;
            int fullRound = Math.Max(1, (rawTurn + 1) / 2);
            var activeEnv = gm != null ? gm.activeEnvironment : null;

            // 1. Ally Board (0..5) & Enemy Board (6..11)
            int allyBoardCount = FillBoardTokens(ai, V3BrainCore.IdxAllyBoard);
            int enemyBoardCount = FillBoardTokens(opp, V3BrainCore.IdxEnemyBoard);

            // 2. Ally Hand (12..18) — strictly AI's OWN hand
            int availMana = ai.currentMana;
            int hCount = ai.hand != null ? Math.Min(V3BrainCore.MaxHand, ai.hand.Count) : 0;
            for (int h = 0; h < hCount; h++)
            {
                var c = ai.hand[h];
                if (c == null) continue;
                int tokIdx = V3BrainCore.IdxAllyHand + h;
                tokenCardIds[tokIdx] = (c.id > 0 && c.id < Core.NumCards) ? c.id : 0;
                tokenMask[tokIdx] = 1.0f;
                int lo = tokIdx * V3BrainCore.LiveFeatDim;
                int effCost = Math.Max(0, ai.GetEffectiveCardCost(c));
                tokenLive[lo + 0] = 1.0f;
                tokenLive[lo + 1] = effCost / 10.0f;
                tokenLive[lo + 2] = (effCost - c.cost) / 4.0f;
                tokenLive[lo + 3] = effCost <= availMana ? 1.0f : 0.0f;
                int ts = c.cardType == CardType.Monster ? 1 : (c.cardType == CardType.Spell ? GetTargetSideCodeForSpell(c) : 0);
                handTargetSide[h] = ts;
                tokenLive[lo + 5 + ts] = 1.0f;
                tokenLive[lo + 9] = h / (float)V3BrainCore.MaxHand;
            }

            // 3. Active Public Leaders, Covenants, and Shared Environment (19..23)
            if (ai.activeLeader != null && !ai.leaderExorcised)
            {
                tokenCardIds[V3BrainCore.IdxAllyLeader] = ai.activeLeader.id;
                tokenMask[V3BrainCore.IdxAllyLeader] = 1.0f;
                int lo = V3BrainCore.IdxAllyLeader * V3BrainCore.LiveFeatDim;
                tokenLive[lo + 0] = 1.0f;
                tokenLive[lo + 1] = V2CardMechanicsEngine.IsLeaderActiveForPlayer(ai) ? 1.0f : 0.0f;
            }
            if (opp.activeLeader != null && !opp.leaderExorcised)
            {
                tokenCardIds[V3BrainCore.IdxEnemyLeader] = opp.activeLeader.id;
                tokenMask[V3BrainCore.IdxEnemyLeader] = 1.0f;
                int lo = V3BrainCore.IdxEnemyLeader * V3BrainCore.LiveFeatDim;
                tokenLive[lo + 0] = 1.0f;
                tokenLive[lo + 1] = V2CardMechanicsEngine.IsLeaderActiveForPlayer(opp) ? 1.0f : 0.0f;
            }
            if (ai.activeCovenant != null && !ai.covenantDestroyed)
            {
                tokenCardIds[V3BrainCore.IdxAllyCovenant] = ai.activeCovenant.id;
                tokenMask[V3BrainCore.IdxAllyCovenant] = 1.0f;
                tokenLive[V3BrainCore.IdxAllyCovenant * V3BrainCore.LiveFeatDim] = 1.0f;
            }
            if (opp.activeCovenant != null && !opp.covenantDestroyed)
            {
                tokenCardIds[V3BrainCore.IdxEnemyCovenant] = opp.activeCovenant.id;
                tokenMask[V3BrainCore.IdxEnemyCovenant] = 1.0f;
                tokenLive[V3BrainCore.IdxEnemyCovenant * V3BrainCore.LiveFeatDim] = 1.0f;
            }

            int envIdx = -1;
            int envLevel = 0;
            if (activeEnv != null)
            {
                envIdx = V2NeuralBrain.ResolveEnvElementIndex(activeEnv.element);
                envLevel = Math.Max(1, Math.Min(3, activeEnv.level));
                if (envIdx >= 0 && envIdx < 10)
                {
                    int envCid = (activeEnv.id > 0 && activeEnv.id <= 10) ? activeEnv.id : (envIdx + 1);
                    tokenCardIds[V3BrainCore.IdxEnvironment] = envCid;
                    tokenMask[V3BrainCore.IdxEnvironment] = 1.0f;
                    int lo = V3BrainCore.IdxEnvironment * V3BrainCore.LiveFeatDim;
                    tokenLive[lo + 0] = 1.0f;
                    tokenLive[lo + 1] = envLevel / 3.0f;
                    tokenLive[lo + 2] = Math.Min(10, Math.Max(0, activeEnv.turnsRemaining)) / 10.0f;
                }
            }

            // 4. Lossless LIFO Graveyard Candidates (Ally 24..31, Enemy 32..38)
            FillGraveyardTokens(ai.graveyard, V3BrainCore.IdxAllyGrave, includeTopSpell: true);
            FillGraveyardTokens(opp.graveyard, V3BrainCore.IdxEnemyGrave, includeTopSpell: false);

            // 5. Skill target sides (12 skills)
            if (ai.slots != null)
            {
                for (int sl = 0; sl < V3BrainCore.BoardSlots && sl < ai.slots.Length; sl++)
                {
                    var slotObj = ai.slots[sl];
                    if (slotObj == null || !slotObj.IsOccupied || slotObj.currentMonster == null) continue;
                    var m = slotObj.currentMonster;
                    for (int k = 0; k < 2; k++)
                    {
                        var v2op = V2CardMechanicsEngine.GetV2ActiveOp(m, k);
                        if (v2op != null && !string.IsNullOrEmpty(v2op.kind))
                            skillTargetSide[sl * 2 + k] = GetTargetSideCodeForActive(v2op.kind);
                    }
                }
            }

            // 6. Global Public Scalars (STRICTLY PUBLIC COUNTS — NEVER reads opp.hand IDs!)
            int manaCap = V2CardMechanicsEngine.GetPlayerManaCap(ai);
            globalFeats[0] = ai.currentHp / 500.0f;
            globalFeats[1] = ai.maxHp / 500.0f;
            globalFeats[2] = opp.currentHp / 500.0f;
            globalFeats[3] = opp.maxHp / 500.0f;
            globalFeats[4] = Math.Min(3.0f, ai.currentMana / 10.0f);
            globalFeats[6] = Math.Min(3.0f, ai.Aether / 10.0f);
            globalFeats[7] = Math.Min(3.0f, manaCap / 10.0f);
            globalFeats[8] = Math.Min(3.0f, opp.currentMana / 10.0f);
            globalFeats[9] = Math.Min(3.0f, opp.Aether / 10.0f);
            globalFeats[10] = hCount / 7.0f;
            globalFeats[11] = ai.maxHandSize / 7.0f;
            globalFeats[12] = (opp.hand != null ? opp.hand.Count : 0) / 7.0f;
            globalFeats[13] = (ai.deck != null ? ai.deck.Count : 0) / 40.0f;
            globalFeats[14] = (opp.deck != null ? opp.deck.Count : 0) / 40.0f;
            globalFeats[15] = Math.Min(2.0f, (ai.graveyard != null ? ai.graveyard.Count : 0) / 30.0f);
            globalFeats[16] = Math.Min(2.0f, (opp.graveyard != null ? opp.graveyard.Count : 0) / 30.0f);
            globalFeats[17] = allyBoardCount / 6.0f;
            globalFeats[18] = 1.0f;
            globalFeats[19] = enemyBoardCount / 6.0f;
            globalFeats[20] = Math.Min(1.0f, fullRound / 40.0f);
            globalFeats[21] = Math.Min(1.0f, actionsThisTurn / 15.0f);
            globalFeats[22] = ai.hasSacrificedThisTurn ? 1.0f : 0.0f;
            globalFeats[23] = ai.hasAetherDrawnThisTurn ? 1.0f : 0.0f;
            globalFeats[24] = ai.nextSpellRepeats > 0 ? 1.0f : 0.0f;
            globalFeats[25] = Math.Min(3, ai.denyDrawSacTurns) / 3.0f;
            globalFeats[26] = Math.Min(4, ai.lockedManaNext) / 4.0f;
            globalFeats[27] = Math.Min(20, ai.freeSkillBonus) / 20.0f;
            globalFeats[28] = Math.Min(4, ai.turnSkillCostDiscount) / 4.0f;
            globalFeats[29] = Math.Min(20, ai.tempSpellPowerBonus + ai.nextSpellBonusPower) / 20.0f;
            globalFeats[30] = envIdx >= 0 ? (envIdx + 1) / 10.0f : 0.0f;
            globalFeats[31] = envLevel / 3.0f;

            Core.Evaluate(
                tokenCardIds, tokenLive, tokenMask, globalFeats,
                handTargetSide, skillTargetSide, legalMask123,
                rawLogits, maskedLogits, out outValue, enemyThreats, out float lethalLogit
            );
            outLethalProb = 1.0f / (1.0f + (float)Math.Exp(-lethalLogit));

            int bestAct = 0;
            float bestVal = -1e30f;
            for (int a = 0; a < V3BrainCore.ActionDim; a++)
            {
                if (maskedLogits[a] > bestVal) { bestVal = maskedLogits[a]; bestAct = a; }
            }
            double sumExp = 0.0;
            for (int a = 0; a < V3BrainCore.ActionDim; a++)
            {
                if (legalMask123[a]) sumExp += Math.Exp(maskedLogits[a] - bestVal);
            }
            outConfPct = sumExp > 0.0 ? (float)(100.0 / sumExp) : 100.0f;
            return bestAct;
        }

        public int SelectAction(PlayerState ai, PlayerState opp, bool[] legalMask123, out float outValue, out float outLethalProb)
        {
            return SelectAction(ai, opp, legalMask123, out outValue, out outLethalProb, out _, 0);
        }

        /// <summary>
        /// Builds the exact 123-action legality mask mirroring `battle_engine.py::get_legal_mask_v3()`:
        ///   0       : End Turn
        ///   1..7    : Sacrifice hand[h]
        ///   8..49   : Play hand[h] targeting slot s (8 + h * 6 + s)
        ///   50..121 : Active skill (casterSlot 0..5, skillIdx 0..1, targetSlot 0..5) = 50 + (sl * 2 + k) * 6 + t
        ///   122     : Aether Well Extra Draw (2 Mana -> +1 Card)
        /// </summary>
        public static bool[] BuildLegalActionMask123(PlayerState p, PlayerState opp, GameManager gm)
        {
            var mask = new bool[V3BrainCore.ActionDim];
            mask[0] = true; // End Turn is always legal
            if (p == null || opp == null || gm == null) return mask;

            int handCount = Math.Min(V3BrainCore.MaxHand, p.hand != null ? p.hand.Count : 0);

            // 1..7: Sacrifice hand[h]
            if (!p.hasSacrificedThisTurn && p.denyDrawSacTurns <= 0 && p.power < V2CardMechanicsEngine.GetPlayerManaCap(p))
            {
                for (int h = 0; h < handCount; h++)
                    if (p.hand[h] != null) mask[1 + h] = true;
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
                        if (p.slots != null && sl < p.slots.Length && p.slots[sl] != null && !p.slots[sl].IsOccupied)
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
                    int ts = GetTargetSideCodeForSpell(c);
                    if (ts == 3)
                    {
                        // spy_plant_spell: empty enemy slot
                        for (int sl = 0; sl < 6; sl++)
                            if (opp.slots != null && sl < opp.slots.Length && opp.slots[sl] != null && !opp.slots[sl].IsOccupied)
                                mask[baseAct + sl] = true;
                    }
                    else if (ts == 2)
                    {
                        bool anyTgt = false;
                        for (int sl = 0; sl < 6; sl++)
                        {
                            var es = opp.slots != null && sl < opp.slots.Length ? opp.slots[sl] : null;
                            if (es != null && es.IsOccupied && es.currentMonster != null && es.currentMonster.IsAlive && !es.currentMonster.IsStealthed)
                            {
                                mask[baseAct + sl] = true;
                                anyTgt = true;
                            }
                        }
                        if (!anyTgt) mask[baseAct] = true;
                    }
                    else if (ts == 1)
                    {
                        bool anyTgt = false;
                        for (int sl = 0; sl < 6; sl++)
                        {
                            var al = p.slots != null && sl < p.slots.Length ? p.slots[sl] : null;
                            if (al != null && al.IsOccupied && al.currentMonster != null && al.currentMonster.IsAlive)
                            {
                                mask[baseAct + sl] = true;
                                anyTgt = true;
                            }
                        }
                        if (!anyTgt) mask[baseAct] = true;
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
                    if (!p.covenantDestroyed && (p.activeCovenant == null || p.activeCovenant.id != c.id))
                    {
                        var cops = V2CardMechanicsEngine.GetCovenantOps(c);
                        if (cops == null || cops.self_hp_init_loss <= 0 || p.currentHp > cops.self_hp_init_loss)
                            mask[baseAct] = true;
                    }
                }
            }

            // 50..121: Active skill (sl, k) targeting exact slot t (0..5)
            for (int sl = 0; sl < 6; sl++)
            {
                var bs = p.slots != null && sl < p.slots.Length ? p.slots[sl] : null;
                if (bs == null || !bs.IsOccupied || bs.currentMonster == null) continue;
                var m = bs.currentMonster;
                if (!m.IsAlive || m.frozenTurns > 0 || m.silencedTurns > 0 || !m.HasActiveSkill) continue;
                var mops = V2CardMechanicsEngine.GetMonsterOps(m.data);
                for (int k = 0; k < Math.Min(2, m.ActiveSkillCount); k++)
                {
                    if (m.IsActiveSkillUsed(k, p)) continue;
                    int skillCost = CombatSystem.Instance != null
                        ? CombatSystem.Instance.GetActiveSkillCost(p, opp, sl, m.actives[k], k)
                        : ((mops != null && mops.actives != null && k < mops.actives.Count && mops.actives[k] != null) ? Math.Max(0, mops.actives[k].cost) : 1);
                    if (p.freeSkillManaZero) skillCost = 0;
                    if (V2CardMechanicsEngine.IsSkillAbove1ManaBanned(p) && skillCost > 1) continue;
                    if (skillCost > p.currentMana) continue;

                    var v2op = (mops != null && mops.actives != null && k < mops.actives.Count) ? mops.actives[k] : null;
                    string ak = (v2op != null && !string.IsNullOrEmpty(v2op.kind)) ? v2op.kind : "";
                    int tSide = GetTargetSideCodeForActive(ak);
                    int baseAct = 50 + (sl * 2 + k) * 6;

                    if (tSide == 2)
                    {
                        // Explicit Enemy Target Slot (0..5)
                        for (int t = 0; t < 6; t++)
                        {
                            var es = opp.slots != null && t < opp.slots.Length ? opp.slots[t] : null;
                            if (es == null || !es.IsOccupied || es.currentMonster == null || !es.currentMonster.IsAlive) continue;
                            var eu = es.currentMonster;
                            if (eu.IsStealthed) continue;
                            if (ak == "devour_3" && (eu.IsBarrier || eu.data == null || eu.data.cost > 3)) continue;
                            if (ak == "flip_enemy_stats" && (eu.IsBarrier || eu.IsAllAttack || V2CardMechanicsEngine.UnitHasPassiveKind(eu, "spell_immune"))) continue;
                            if (ak == "mirror_enemy_exact" && eu.IsBarrier) continue;
                            if (ak == "betray_commander" && (eu.IsBarrier || V2CardMechanicsEngine.UnitHasPassiveKind(eu, "spell_immune") || (eu.baseAtk + eu.bonusAtk) <= 0)) continue;
                            mask[baseAct + t] = true;
                        }
                    }
                    else if (tSide == 1)
                    {
                        // Explicit Ally Target Slot (0..5)
                        if (ak == "sac_ally_draw2" && (V2CardMechanicsEngine.IsExtraDrawBanned(p) || p.denyDrawSacTurns > 0 || p.hand.Count >= p.maxHandSize)) continue;
                        if (ak == "sac_ally_aether" && p.power >= V2CardMechanicsEngine.GetPlayerManaCap(p)) continue;
                        if (ak == "reposition_ally" && !HasEmptySlot(p)) continue;

                        for (int t = 0; t < 6; t++)
                        {
                            var al = p.slots != null && t < p.slots.Length ? p.slots[t] : null;
                            if (al == null || !al.IsOccupied || al.currentMonster == null || !al.currentMonster.IsAlive) continue;
                            var au = al.currentMonster;
                            if ((ak == "sac_ally_draw2" || ak == "sac_ally_aether" || ak == "reposition_ally" || ak == "ally_atk_to_def") && t == sl) continue;
                            if (ak == "reposition_ally" && au.IsLocked) continue;
                            if (ak == "ally_atk_to_def" && (au.IsBarrier || au.IsAllAttack || (au.baseAtk + au.bonusAtk) <= 0)) continue;
                            mask[baseAct + t] = true;
                        }
                    }
                    else
                    {
                        // Untargeted / Self / AoE active -> target slot 0 ONLY
                        bool ok = true;
                        if (ak == "revive_board")
                            ok = !V2CardMechanicsEngine.IsSelfReviveBanned(p) && V2CardMechanicsEngine.CanAddMonsterToBoard(p) && p.graveyard != null && p.graveyard.Count > 0;
                        else if (ak == "spawn_token" || ak == "warrior_call")
                            ok = V2CardMechanicsEngine.CanAddMonsterToBoard(p);
                        else if (ak == "def_to_atk")
                        {
                            int req = (v2op != null && v2op.v1 > 0) ? v2op.v1 : 4;
                            ok = !m.IsBarrier && !m.IsAllAttack && m.currentDef > req + 1 && m.bonusAtk < MonsterInstance.MaxPermBonusAtk;
                        }
                        else if (ak == "discard_hand_mana")
                            ok = p.hand != null && p.hand.Count > 0;
                        else if (ak == "discard_hand_2aether")
                            ok = p.hand != null && p.hand.Count > 0 && p.power < V2CardMechanicsEngine.GetPlayerManaCap(p);
                        else if (ak == "dmg_face_aether")
                            ok = p.power > 0;
                        else if (ak == "relocate_self")
                            ok = !m.IsLocked && HasEmptySlot(p);
                        if (ok) mask[baseAct] = true;
                    }
                }
            }

            // 122: Aether Well Extra Draw (2 Mana -> +1 Card, once per turn)
            if (p.CanAetherDraw(out _))
                mask[V3BrainCore.ActionDim - 1] = true;

            return mask;
        }

        private static bool HasEmptySlot(PlayerState p)
        {
            if (p == null || p.slots == null) return false;
            for (int i = 0; i < p.slots.Length; i++)
                if (p.slots[i] != null && !p.slots[i].IsOccupied) return true;
            return false;
        }

        private int FillBoardTokens(PlayerState owner, int baseTokIdx)
        {
            int count = 0;
            if (owner == null || owner.slots == null) return 0;
            for (int sl = 0; sl < V3BrainCore.BoardSlots && sl < owner.slots.Length; sl++)
            {
                var bs = owner.slots[sl];
                if (bs == null || !bs.IsOccupied || bs.currentMonster == null || !bs.currentMonster.IsAlive) continue;
                count++;
                var m = bs.currentMonster;
                int tok = baseTokIdx + sl;
                tokenCardIds[tok] = (m.data != null && m.data.id > 0 && m.data.id < Core.NumCards) ? m.data.id : 0;
                tokenMask[tok] = 1.0f;
                int lo = tok * V3BrainCore.LiveFeatDim;
                int effAtk = m.IsBarrier ? 0 : Math.Max(0, m.baseAtk + m.bonusAtk + m.tempTurnAtk);
                int maxDef = Math.Max(1, m.baseDef + m.permBonusDef + m.leaderDefApplied + m.covDefApplied);
                int maxPer = m.GetMaxUsesPerSkill(owner);
                tokenLive[lo + 0] = 1.0f;
                tokenLive[lo + 1] = effAtk / 35.0f;
                tokenLive[lo + 2] = m.currentDef / 60.0f;
                tokenLive[lo + 3] = maxDef / 60.0f;
                tokenLive[lo + 4] = m.currentDef / (float)maxDef;
                tokenLive[lo + 5] = m.canAttack ? 1.0f : 0.0f;
                tokenLive[lo + 7] = V2NeuralBrain.UnitHasTaunt(m.data, m.silencedTurns, m.covTauntApplied, m.passives) ? 1.0f : 0.0f;
                tokenLive[lo + 8] = m.IsStealthed ? 1.0f : 0.0f;
                tokenLive[lo + 9] = m.IsBarrier ? 1.0f : 0.0f;
                tokenLive[lo + 10] = m.spyParasiteDmg > 0 ? 1.0f : 0.0f;
                tokenLive[lo + 11] = (m.data != null && m.data.id >= 9000) ? 1.0f : 0.0f;
                tokenLive[lo + 12] = m.IsAllAttack ? 1.0f : 0.0f;
                tokenLive[lo + 13] = (m.IsBarrier || m.IsAllAttack) ? 1.0f : 0.0f;
                tokenLive[lo + 15] = m.doubleStrike ? 1.0f : 0.0f;
                tokenLive[lo + 16] = m.doubleSkillOneTurn ? 1.0f : 0.0f;
                tokenLive[lo + 17] = V2CardMechanicsEngine.UnitHasPassiveKind(m, "spell_immune") ? 1.0f : 0.0f;
                tokenLive[lo + 18] = m.statusImmune ? 1.0f : 0.0f;
                tokenLive[lo + 19] = (V2CardMechanicsEngine.UnitHasPassiveKind(m, "undying_1def") && !m.salvationUsed) ? 1.0f : 0.0f;
                tokenLive[lo + 20] = Math.Min(3, m.frozenTurns) / 3.0f;
                tokenLive[lo + 21] = Math.Min(3, m.silencedTurns) / 3.0f;
                tokenLive[lo + 22] = Math.Min(3, m.rootedTurns) / 3.0f;
                tokenLive[lo + 23] = Math.Min(20, m.weakenedAtkFlat) / 20.0f;
                tokenLive[lo + 24] = Math.Min(30, m.burnDmg) / 30.0f;
                tokenLive[lo + 25] = Math.Min(30, m.poisonDmg) / 30.0f;
                tokenLive[lo + 26] = Math.Min(30, m.bleedDmg) / 30.0f;
                tokenLive[lo + 27] = Math.Min(30, m.shiftingCurseDmg) / 30.0f;
                tokenLive[lo + 28] = Math.Min(20, m.spyParasiteDmg) / 20.0f;
                tokenLive[lo + 29] = Math.Min(30, m.bonusReflectFlat) / 30.0f;
                tokenLive[lo + 30] = Math.Min(100, m.bonusReflectPct) / 100.0f;
                tokenLive[lo + 31] = Math.Min(100, m.bonusEvasionPct) / 100.0f;
                tokenLive[lo + 32] = Math.Min(100, m.bonusLeechPct) / 100.0f;
                tokenLive[lo + 33] = m.HasActiveSkillAt(0) ? Math.Max(0, maxPer - m.GetActiveSkillUses(0)) / 2.0f : 0.0f;
                tokenLive[lo + 34] = m.HasActiveSkillAt(1) ? Math.Max(0, maxPer - m.GetActiveSkillUses(1)) / 2.0f : 0.0f;
                tokenLive[lo + 35] = (sl == 2 || sl == 3) ? 1.0f : 0.0f;
            }
            return count;
        }

        private void FillGraveyardTokens(List<CardData> gy, int baseTokIdx, bool includeTopSpell)
        {
            if (gy == null || gy.Count == 0) return;
            int[] tierMon = new int[7];
            int bestSpellId = 0;
            int bestSpellCost = -1;
            for (int i = gy.Count - 1; i >= 0; i--)
            {
                var c = gy[i];
                if (c == null || c.id <= 0 || c.id >= 9000 || c.id >= Core.NumCards) continue;
                if (c.cardType == CardType.Monster)
                {
                    int ti = Math.Max(0, Math.Min(6, c.cost - 1));
                    if (tierMon[ti] == 0) tierMon[ti] = c.id;
                }
                else if (includeTopSpell && c.cardType == CardType.Spell && c.cost > bestSpellCost)
                {
                    bestSpellCost = c.cost;
                    bestSpellId = c.id;
                }
            }
            for (int ti = 0; ti < 7; ti++)
            {
                if (tierMon[ti] > 0)
                {
                    int tok = baseTokIdx + ti;
                    tokenCardIds[tok] = tierMon[ti];
                    tokenMask[tok] = 1.0f;
                    tokenLive[tok * V3BrainCore.LiveFeatDim + 0] = 1.0f;
                    tokenLive[tok * V3BrainCore.LiveFeatDim + 1] = (ti + 1) / 7.0f;
                }
            }
            if (includeTopSpell && bestSpellId > 0)
            {
                int tok = baseTokIdx + 7;
                tokenCardIds[tok] = bestSpellId;
                tokenMask[tok] = 1.0f;
                tokenLive[tok * V3BrainCore.LiveFeatDim + 0] = 1.0f;
                tokenLive[tok * V3BrainCore.LiveFeatDim + 1] = 1.0f;
                tokenLive[tok * V3BrainCore.LiveFeatDim + 2] = 1.0f;
            }
        }
    }
#endif
}
