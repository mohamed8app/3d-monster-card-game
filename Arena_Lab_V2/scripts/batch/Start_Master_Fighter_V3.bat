@echo off
title Arena Lab V3 - Master Fighter (P2) CLI Trainer
pushd "%~dp0..\.."

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe" set "PY_EXE=%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V3 - MASTER FIGHTER (P2) APEX TRAINING LAUNCHER
echo  - 123 Explicit-Target Actions ^| Smoothed PFSP ^| Auto-Resume
echo  - 400-Pair Promotion Gate ^| 6-Tier Ladder (incl. Apex Mythic 85%%+)
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\master_trainer_v3.py" --cycles 150 --games-per-cycle 128 --promo-pairs 400 --continue-after-graduation --no-apex-stop
set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
