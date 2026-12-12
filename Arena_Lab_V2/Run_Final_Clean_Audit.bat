@echo off
title Arena Lab V4 - Final Competitive Audit (3 Passes + External Anchor Gauntlet + 95%% CI)
pushd "%~dp0"

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\.venv\Scripts\python.exe" set "PY_EXE=%cd%\.venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V4 - FINAL COMPETITIVE AUDIT (42 SETTLED DECKS)
echo  - Non-destructive: preserves logs_v3_dev and logs_v3_candidates 100%%
echo  - Snapshots prior logs_v3 cleanly to logs_v3_history\
echo  - Default: 3 independent Round-Robin passes (5,166 matches)
echo    + 8 fixed External Anchor decks x 2 seats x 3 passes (2,016 matches)
echo  - Reports exact 95%% Wilson CI margins & card sample adequacy
echo  - Pass e.g. `--audit-passes 5` to tighten CI margins further
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\deck_league_v3.py" --final-clean-audit --audit-passes 3 %*
set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
