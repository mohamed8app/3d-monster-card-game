@echo off
title Arena Lab V4 - Resume 42-Model Deck League (P3 - Frozen Master Fighter)
pushd "%~dp0..\.."

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\.venv\Scripts\python.exe" set "PY_EXE=%cd%\.venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe" set "PY_EXE=%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V4 - RESUME 42-MODEL DECK LEAGUE (CONTINUES EXISTING DECKS)
echo  - Cryptographically Frozen Master Fighter (RAM + Disk SHA-256)
echo  - Berger Round-Robin H2H + Evolving-30 Telemetry + Unified 40%% Gate
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\deck_league_v3.py" --generations 10 --rounds 2 --candidates 10 --screen-pairs 1 --top-k-confirm 2 --pairs-per-opp 4 %*
set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
