@echo off
title Arena Lab V3 - Immutable 200 Random-Deck Benchmark (50%% CPU Cap)
pushd "%~dp0"

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V3 - 200 RANDOM-DECK BENCHMARK (100 PURE-CHAOS + 100 DRAFT)
echo  - Evaluates current Champion / Frozen Master across 200 immutable decks
echo  - Strict 50%% CPU thermal cap (cool ^& quiet)
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\benchmark_random_200_v3.py" %*
echo.
pause
popd
