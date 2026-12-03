@echo off
title Arena Lab V3 - 42-Model Deck League (P3 - Frozen Master Fighter)
pushd "%~dp0"

set "PY_EXE="
if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe" set "PY_EXE=%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

echo ========================================================================
echo  ARENA LAB V3 - 42-MODEL GENERATIONAL DECK LEAGUE (P3)
echo  - Cryptographically Frozen Master Fighter (RAM + Disk SHA-256)
echo  - Full-Field + Hall of Fame ^| Pure Behavioral Styles + Free-10 Disjoint
echo ========================================================================
echo.
"%PY_EXE%" -u "%cd%\trainer\deck_league_v3.py" --generations 5 --rounds 2 --allow-champion-fallback
set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
