@echo off
title Arena Lab V4 - DeckBuilder V4 vs Baseline Proof Benchmark
pushd "%~dp0"

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V4 - CONTROLLED A/B PROOF: V4 vs BASELINE (FROZEN MASTER V4)
echo  - Saves report to logs/v3_deck_league/v4_vs_baseline_proof.json
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\compare_deck_builder_v4_vs_baseline.py"
echo.
pause
popd
