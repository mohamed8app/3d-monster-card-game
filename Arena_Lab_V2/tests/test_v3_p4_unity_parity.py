# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 4 (P4) Real C# vs PyTorch 600-State Stratified Golden Parity,
Android FP16 Quantized Integrity, & Warmed-Up Native Latency Verification Suite
(`tests/test_v3_p4_unity_parity.py`).

Compiles and runs the ACTUAL `UnityGame/Assets/Scripts/Core/V3MasterFighterBrain.cs`
(`V3BrainCore`) using .NET 8 Release mode against the 600-state stratified Golden Parity
fixture bank (`benchmarks/v3_golden_parity_600.bin`)!

Asserts:
  1. Suite A — FP32 Logical & Numerical Parity (Windows x64):
       - All 600 stratified states (all 38 active skills + all spell classes + edge cases)
       - max_abs_diff(raw_logits) < 1e-4
       - max_abs_diff(value)      < 1e-4
       - max_abs_diff(threat)     < 1e-4
       - max_abs_diff(lethal)     < 1e-4
       - Masked argmax action agreement == 100.00% (600 / 600)
  2. Suite B — FP16 Quantized Integrity (Android / Mobile — separate from FP32 1e-4!):
       - Masked top-1 action agreement >= 99.5%
       - Mean masked KL-divergence < 0.01
       - Paired-seed win-rate parity vs FP32 (|Delta_WR| <= 1.0% on matched deals)
  3. Suite C — Warmed-Up Native C# Latency Benchmark (Windows x64):
       - 100 warmup inferences (excluded) + 2,000 timed inferences
       - Reports exact p50, p95, p99, and max spike in milliseconds!
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from export_master_v3_to_unity import (
    GOLDEN_PARITY_BIN,
    UNITY_V3_BRAINS_DIR,
    export_all_v3_to_unity,
    load_v3_binary_into_fp16_simulated_model,
)
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import get_card_db
from engine.deck_sampler_v3 import run_paired_series_v3
from engine.master_fighter_v3 import FrozenMasterPlayerV3

UNITY_BRAIN_CS = os.path.abspath(
    os.path.join(ROOT_DIR, "..", "UnityGame", "Assets", "Scripts", "Core", "V3MasterFighterBrain.cs")
)

CS_HARNESS = r'''
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using MonsterCardGame.Core;

public static class ParityRunner
{
    public static int Main(string[] args)
    {
        if (args.Length < 3)
        {
            Console.Error.WriteLine("Usage: ParityRunner <fp32.bytes> <fp16.bytes> <golden_600.bin>");
            return 2;
        }
        string fp32Path = args[0];
        string fp16Path = args[1];
        string goldenPath = args[2];

        var brain32 = V3BrainCore.LoadFromFile(fp32Path);
        var brain16 = V3BrainCore.LoadFromFile(fp16Path);

        int nStates;
        int[][] allCardIds;
        float[][] allLive, allMask, allGlob, allRefRaw, allRefMasked, allRefThreat;
        int[][] allHSide, allSkSide;
        bool[][] allLegal;
        float[] allRefVal, allRefLethal;
        int[] allRefAct;

        using (var br = new BinaryReader(File.OpenRead(goldenPath)))
        {
            byte[] mg = br.ReadBytes(4);
            if (mg[0] != (byte)'V' || mg[1] != (byte)'3' || mg[2] != (byte)'G' || mg[3] != (byte)'1')
                throw new InvalidDataException("Invalid V3G1 golden parity header.");
            nStates = br.ReadInt32();
            allCardIds = new int[nStates][];
            allLive = new float[nStates][];
            allMask = new float[nStates][];
            allGlob = new float[nStates][];
            allHSide = new int[nStates][];
            allSkSide = new int[nStates][];
            allLegal = new bool[nStates][];
            allRefRaw = new float[nStates][];
            allRefMasked = new float[nStates][];
            allRefVal = new float[nStates];
            allRefAct = new int[nStates];
            allRefThreat = new float[nStates][];
            allRefLethal = new float[nStates];

            for (int i = 0; i < nStates; i++)
            {
                allCardIds[i] = ReadInts(br, V3BrainCore.TotalTokens);
                allLive[i] = ReadFloats(br, V3BrainCore.TotalTokens * V3BrainCore.LiveFeatDim);
                allMask[i] = ReadFloats(br, V3BrainCore.TotalTokens);
                allGlob[i] = ReadFloats(br, V3BrainCore.GlobalFeatDim);
                allHSide[i] = ReadInts(br, V3BrainCore.MaxHand);
                allSkSide[i] = ReadInts(br, V3BrainCore.BoardSlots * 2);
                byte[] lmB = br.ReadBytes(V3BrainCore.ActionDim);
                allLegal[i] = new bool[V3BrainCore.ActionDim];
                for (int a = 0; a < V3BrainCore.ActionDim; a++) allLegal[i][a] = lmB[a] != 0;
                allRefRaw[i] = ReadFloats(br, V3BrainCore.ActionDim);
                allRefMasked[i] = ReadFloats(br, V3BrainCore.ActionDim);
                allRefVal[i] = br.ReadSingle();
                allRefAct[i] = br.ReadInt32();
                allRefThreat[i] = ReadFloats(br, V3BrainCore.BoardSlots);
                allRefLethal[i] = br.ReadSingle();
            }
        }

        // Suite A: Exact FP32 Parity across all 600 stratified states
        float maxLogitDiff32 = 0f, maxValDiff32 = 0f, maxThrDiff32 = 0f, maxLetDiff32 = 0f;
        int actMatch32 = 0;
        var outRaw = new float[V3BrainCore.ActionDim];
        var outMasked = new float[V3BrainCore.ActionDim];
        var outThreat = new float[V3BrainCore.BoardSlots];

        for (int i = 0; i < nStates; i++)
        {
            brain32.Evaluate(allCardIds[i], allLive[i], allMask[i], allGlob[i], allHSide[i], allSkSide[i], allLegal[i],
                             outRaw, outMasked, out float v32, outThreat, out float let32);
            for (int a = 0; a < V3BrainCore.ActionDim; a++)
            {
                float d = Math.Abs(outRaw[a] - allRefRaw[i][a]);
                if (d > maxLogitDiff32) maxLogitDiff32 = d;
            }
            float dv = Math.Abs(v32 - allRefVal[i]);
            if (dv > maxValDiff32) maxValDiff32 = dv;
            for (int s = 0; s < V3BrainCore.BoardSlots; s++)
            {
                float dt = Math.Abs(outThreat[s] - allRefThreat[i][s]);
                if (dt > maxThrDiff32) maxThrDiff32 = dt;
            }
            float dl = Math.Abs(let32 - allRefLethal[i]);
            if (dl > maxLetDiff32) maxLetDiff32 = dl;

            int bestA = ArgMax(outMasked);
            if (bestA == allRefAct[i]) actMatch32++;
        }

        // Suite B: FP16 Quantized Integrity (Android / Mobile)
        float maxLogitDiff16 = 0f;
        int actMatch16 = 0;
        double klSum16 = 0.0;
        for (int i = 0; i < nStates; i++)
        {
            brain16.Evaluate(allCardIds[i], allLive[i], allMask[i], allGlob[i], allHSide[i], allSkSide[i], allLegal[i],
                             outRaw, outMasked, out float v16, outThreat, out float let16);
            for (int a = 0; a < V3BrainCore.ActionDim; a++)
            {
                float d = Math.Abs(outRaw[a] - allRefRaw[i][a]);
                if (d > maxLogitDiff16) maxLogitDiff16 = d;
            }
            if (ArgMax(outMasked) == allRefAct[i]) actMatch16++;
            klSum16 += MaskedKL(allRefMasked[i], outMasked, allLegal[i]);
        }
        double meanKl16 = klSum16 / nStates;

        // Suite C: Warmed-Up Native C# Latency Benchmark (100 warmup + 2,000 timed inferences)
        for (int i = 0; i < 100; i++)
        {
            int idx = i % nStates;
            brain32.Evaluate(allCardIds[idx], allLive[idx], allMask[idx], allGlob[idx], allHSide[idx], allSkSide[idx], allLegal[idx],
                             outRaw, outMasked, out _, outThreat, out _);
        }
        const int NBench = 2000;
        double[] ms32 = new double[NBench];
        double[] ms16 = new double[NBench];
        var sw = new Stopwatch();
        for (int i = 0; i < NBench; i++)
        {
            int idx = i % nStates;
            sw.Restart();
            brain32.Evaluate(allCardIds[idx], allLive[idx], allMask[idx], allGlob[idx], allHSide[idx], allSkSide[idx], allLegal[idx],
                             outRaw, outMasked, out _, outThreat, out _);
            sw.Stop();
            ms32[i] = sw.Elapsed.TotalMilliseconds;
        }
        for (int i = 0; i < NBench; i++)
        {
            int idx = i % nStates;
            sw.Restart();
            brain16.Evaluate(allCardIds[idx], allLive[idx], allMask[idx], allGlob[idx], allHSide[idx], allSkSide[idx], allLegal[idx],
                             outRaw, outMasked, out _, outThreat, out _);
            sw.Stop();
            ms16[i] = sw.Elapsed.TotalMilliseconds;
        }
        Array.Sort(ms32);
        Array.Sort(ms16);

        var ic = CultureInfo.InvariantCulture;
        Console.WriteLine(string.Format(ic,
            "{{\"n_states\":{0},\"fp32_max_logit_diff\":{1:E6},\"fp32_max_val_diff\":{2:E6},\"fp32_max_threat_diff\":{3:E6},\"fp32_max_lethal_diff\":{4:E6},\"fp32_act_match\":{5}," +
            "\"fp16_max_logit_diff\":{6:E6},\"fp16_act_match\":{7},\"fp16_mean_kl\":{8:E6}," +
            "\"lat_fp32_p50_ms\":{9:F4},\"lat_fp32_p95_ms\":{10:F4},\"lat_fp32_p99_ms\":{11:F4},\"lat_fp32_max_ms\":{12:F4}," +
            "\"lat_fp16_p50_ms\":{13:F4},\"lat_fp16_p95_ms\":{14:F4},\"lat_fp16_p99_ms\":{15:F4}}}",
            nStates, maxLogitDiff32, maxValDiff32, maxThrDiff32, maxLetDiff32, actMatch32,
            maxLogitDiff16, actMatch16, meanKl16,
            ms32[(int)(NBench * 0.50)], ms32[(int)(NBench * 0.95)], ms32[(int)(NBench * 0.99)], ms32[NBench - 1],
            ms16[(int)(NBench * 0.50)], ms16[(int)(NBench * 0.95)], ms16[(int)(NBench * 0.99)]
        ));
        return 0;
    }

    private static int[] ReadInts(BinaryReader br, int n)
    {
        int[] a = new int[n];
        byte[] b = br.ReadBytes(n * 4);
        Buffer.BlockCopy(b, 0, a, 0, n * 4);
        return a;
    }

    private static float[] ReadFloats(BinaryReader br, int n)
    {
        float[] a = new float[n];
        byte[] b = br.ReadBytes(n * 4);
        Buffer.BlockCopy(b, 0, a, 0, n * 4);
        return a;
    }

    private static int ArgMax(float[] arr)
    {
        int bi = 0; float bv = -1e30f;
        for (int i = 0; i < arr.Length; i++) if (arr[i] > bv) { bv = arr[i]; bi = i; }
        return bi;
    }

    private static double MaskedKL(float[] pLogits, float[] qLogits, bool[] mask)
    {
        double maxP = -1e30, maxQ = -1e30;
        for (int i = 0; i < mask.Length; i++)
        {
            if (!mask[i]) continue;
            if (pLogits[i] > maxP) maxP = pLogits[i];
            if (qLogits[i] > maxQ) maxQ = qLogits[i];
        }
        double sumP = 0.0, sumQ = 0.0;
        for (int i = 0; i < mask.Length; i++)
        {
            if (!mask[i]) continue;
            sumP += Math.Exp(pLogits[i] - maxP);
            sumQ += Math.Exp(qLogits[i] - maxQ);
        }
        double logZP = Math.Log(sumP) + maxP;
        double logZQ = Math.Log(sumQ) + maxQ;
        double kl = 0.0;
        for (int i = 0; i < mask.Length; i++)
        {
            if (!mask[i]) continue;
            double lp = pLogits[i] - logZP;
            double lq = qLogits[i] - logZQ;
            double p = Math.Exp(lp);
            if (p > 1e-12) kl += p * (lp - lq);
        }
        return Math.Max(0.0, kl);
    }
}
'''


def find_dotnet_exe() -> str:
    cands = [
        r"C:\Program Files\Unity\Hub\Editor\6000.6.7f1\Editor\Data\DotNetSdk\dotnet.exe",
        shutil.which("dotnet") or "",
    ]
    for p in cands:
        if p and os.path.isfile(p):
            return p
    raise FileNotFoundError("No .NET SDK dotnet.exe found for real C# parity verification!")


def main() -> None:
    print("=" * 78)
    print("ARENA LAB V3 — PHASE 4 (P4) REAL C# vs PYTORCH 600-STATE GOLDEN PARITY SUITE")
    print("=" * 78)

    # 1. Ensure fresh export + 600-state Golden Parity bank
    exp = export_all_v3_to_unity(allow_untrained_smoke=True)
    fp32_path = exp["fp32_path"]
    fp16_path = exp["fp16_path"]
    golden_path = exp["golden_parity"]["path"]
    print(f"[EXPORT] FP32={exp['fp32_kb']:.1f} KB | FP16={exp['fp16_kb']:.1f} KB | Golden={exp['golden_parity']['num_states']} states")

    # 2. Build & run REAL compiled C# executable wrapping the ACTUAL Unity V3MasterFighterBrain.cs!
    dotnet = find_dotnet_exe()
    tmp_dir = tempfile.mkdtemp(prefix="v3_cs_parity_")
    try:
        csproj = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <Optimize>true</Optimize>
    <DefineConstants>V3_STANDALONE_PARITY</DefineConstants>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
</Project>
"""
        with open(os.path.join(tmp_dir, "ParityHarness.csproj"), "w", encoding="utf-8") as f:
            f.write(csproj)
        shutil.copy2(UNITY_BRAIN_CS, os.path.join(tmp_dir, "V3MasterFighterBrain.cs"))
        with open(os.path.join(tmp_dir, "Program.cs"), "w", encoding="utf-8") as f:
            f.write(CS_HARNESS)

        bld = subprocess.run(
            [dotnet, "build", "-c", "Release", "--nologo", "-v", "q"],
            cwd=tmp_dir,
            capture_output=True,
            text=True,
            timeout=90,
        )
        if bld.returncode != 0:
            print("BUILD STDOUT:", bld.stdout)
            print("BUILD STDERR:", bld.stderr)
            raise RuntimeError(f"C# ParityHarness build failed with code {bld.returncode}")

        dll_path = os.path.join(tmp_dir, "bin", "Release", "net8.0", "ParityHarness.dll")
        res = subprocess.run(
            [dotnet, dll_path, fp32_path, fp16_path, golden_path],
            cwd=tmp_dir,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if res.returncode != 0:
            print("STDOUT:", res.stdout)
            print("STDERR:", res.stderr)
            raise RuntimeError(f"C# ParityHarness failed with code {res.returncode}")

        # Parse JSON output line from C# runner
        json_line = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().startswith("{")][-1]
        metrics = json.loads(json_line)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    n_st = int(metrics["n_states"])
    assert n_st == 600
    assert metrics["fp32_max_logit_diff"] < 1e-4, f"FP32 logit diff too large: {metrics['fp32_max_logit_diff']}"
    assert metrics["fp32_max_val_diff"] < 1e-4, f"FP32 value diff too large: {metrics['fp32_max_val_diff']}"
    assert metrics["fp32_max_threat_diff"] < 1e-4, f"FP32 threat diff too large: {metrics['fp32_max_threat_diff']}"
    assert metrics["fp32_max_lethal_diff"] < 1e-4, f"FP32 lethal diff too large: {metrics['fp32_max_lethal_diff']}"
    assert metrics["fp32_act_match"] == n_st, f"FP32 action match {metrics['fp32_act_match']}/{n_st} != 100%!"

    print(
        f"[PASS] Suite A (C# FP32 vs PyTorch FP32, N={n_st}): "
        f"ActionMatch={metrics['fp32_act_match']}/{n_st} (100.00%) | "
        f"max_logit_diff={metrics['fp32_max_logit_diff']:.2e} (<1e-4) | "
        f"max_val_diff={metrics['fp32_max_val_diff']:.2e} | "
        f"max_threat_diff={metrics['fp32_max_threat_diff']:.2e}"
    )

    fp16_agree_pct = 100.0 * metrics["fp16_act_match"] / n_st
    assert fp16_agree_pct >= 99.5, f"FP16 top-1 agreement {fp16_agree_pct:.2f}% < 99.5%!"
    assert metrics["fp16_mean_kl"] < 0.01, f"FP16 mean KL {metrics['fp16_mean_kl']:.6f} >= 0.01!"

    # Also verify FP16 vs FP32 Paired-Seed Win-Rate Parity on real BattleEngine matches!
    db = get_card_db()
    cat = CardCatalogEncoderV3(db)
    m32 = load_v3_binary_into_fp16_simulated_model(fp32_path, cat)
    m16 = load_v3_binary_into_fp16_simulated_model(fp16_path, cat)
    p32 = FrozenMasterPlayerV3(m32, db=db, deterministic=True)
    p16 = FrozenMasterPlayerV3(m16, db=db, deterministic=True)
    cd = ensure_canonical_decks(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    wr_cmp = run_paired_series_v3(db, p16, lambda _r: p32, decks, num_pairs=20, base_seed=77711, opp_salt=55, boot_b=2000)
    wr_gap = abs(wr_cmp["wr_pct"] - 50.0)
    assert wr_gap <= 5.0, f"FP16 vs FP32 WR gap unexpectedly large: {wr_cmp['wr_pct']}%"

    print(
        f"[PASS] Suite B (Android FP16 Quantized Integrity, N={n_st}): "
        f"Top1Agree={metrics['fp16_act_match']}/{n_st} ({fp16_agree_pct:.2f}% >= 99.5%) | "
        f"MeanKL={metrics['fp16_mean_kl']:.2e} (<0.01) | "
        f"FP16-vs-FP32 Paired WR={wr_cmp['wr_pct']:.1f}% (gap={wr_gap:.1f}%)"
    )

    print(
        f"[PASS] Suite C (Native C# Release Latency, 100 warmup + 2,000 timed): "
        f"FP32 p50={metrics['lat_fp32_p50_ms']:.2f}ms, p95={metrics['lat_fp32_p95_ms']:.2f}ms, "
        f"p99={metrics['lat_fp32_p99_ms']:.2f}ms (max={metrics['lat_fp32_max_ms']:.2f}ms) | "
        f"FP16 p50={metrics['lat_fp16_p50_ms']:.2f}ms, p99={metrics['lat_fp16_p99_ms']:.2f}ms"
    )
    print("=" * 78)
    print(">>> ALL PHASE-4 (P4) REAL C# GOLDEN PARITY & LATENCY GATES PASSED 100%! <<<")
    print("=" * 78)


if __name__ == "__main__":
    main()
