@echo off
title Arena Lab V4 - 42-Model Deck League (Clean Gen 0 -> Gen 10 + Final Clean Audit)
pushd "%~dp0..\.."

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\.venv\Scripts\python.exe" set "PY_EXE=%cd%\.venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V4 - 42-MODEL GENERATIONAL DECK LEAGUE (CLEAN GEN 0 -> 10)
echo  - Frozen Master Fighter V4 (RAM + Disk SHA-256 verified, 1,500 cards)
echo  - Auto-Archives old decks/logs on start (Zero stale pollution!)
echo  - Berger Round-Robin H2H Schedule (861/861 pairs) + Evolving-30 Telemetry
echo  - Unified 40%% Convergence Gate (Min Gen 3, Competitive vs Weak Cap)
echo  - AUTO-RUNS Final Clean 100%% Round-Robin Audit (1,722 matches) at end!
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\deck_league_v3.py" --generations 10 --rounds 2 --candidates 10 --screen-pairs 1 --top-k-confirm 2 --pairs-per-opp 4 --fresh-start %*
set "ERR=%errorlevel%"
if not "%ERR%"=="0" (
    echo.
    echo [WARN] Deck League exited with code %ERR% - skipping automatic final audit.
    popd
    pause
    exit /b %ERR%
)

echo.
echo ========================================================================
echo  STAGE 2: RUNNING FINAL COMPETITIVE AUDIT (3 PASSES + 8 EXTERNAL ANCHORS)
echo  - Preserves logs_v3_dev and logs_v3_candidates 100%% intact
echo  - Produces post-settlement balance numbers + real 95%% Wilson CI!
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\deck_league_v3.py" --final-clean-audit --audit-passes 3
set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
