@echo off
title Arena Lab V3 - Live Analytics Viewer (PC #2)
pushd "%~dp0"

:: Always validate & auto-heal Drive Y: silently
if exist "%~dp0LAN_Setup\3_Connect_MainPC_To_PC2.bat" (
    call "%~dp0LAN_Setup\3_Connect_MainPC_To_PC2.bat" --silent >nul 2>&1
)

set "PY_EXE="
if exist "%cd%\venv\Scripts\python.exe" set "PY_EXE=%cd%\venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "C:\Arena_Lab_V2_Venv\Scripts\python.exe" set "PY_EXE=C:\Arena_Lab_V2_Venv\Scripts\python.exe"
if "%PY_EXE%"=="" if exist "%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe" set "PY_EXE=%cd%\..\_Project_Archive_And_Offline_Tools\Offline_Tools\venv\Scripts\python.exe"
if "%PY_EXE%"=="" set "PY_EXE=python"

if exist "Y:\benchmarks" (
    "%PY_EXE%" "%cd%\Arena_Analytics.py" --remote Y:\ --auto-refresh --tab v3
) else if exist "Y:\logs" (
    "%PY_EXE%" "%cd%\Arena_Analytics.py" --remote Y:\ --auto-refresh --tab v3
) else (
    "%PY_EXE%" "%cd%\Arena_Analytics.py" --tab v3
)

set "ERR=%errorlevel%"
popd
if not "%ERR%"=="0" pause
exit /b %ERR%
