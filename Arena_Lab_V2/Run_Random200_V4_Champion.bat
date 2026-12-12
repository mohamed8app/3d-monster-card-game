@echo off
title Arena Lab V4 - 200 Random-Deck Benchmark (Latest Champion)
pushd "%~dp0"

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V4 - 200 RANDOM-DECK BENCHMARK (LATEST CHAMPION)
echo  - Evaluates benchmarks/master_fighter_v3/champion.pt
echo  - Saves to logs/v3_master/random_200_v4_benchmark.json
echo  - Gentle 2-worker mode (safe alongside active training)
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\benchmark_random_200_v3.py" --ckpt benchmarks/master_fighter_v3/champion.pt --workers 2 --out logs/v3_master/random_200_v4_benchmark.json
echo.
pause
popd
