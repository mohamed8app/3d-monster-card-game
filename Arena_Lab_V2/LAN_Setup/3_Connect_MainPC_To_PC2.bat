@echo off
title Arena Lab V2 - Connect Main PC to PC #2 D: Drive Share (Drive Y:)
setlocal

set "PS_ARGS="
if /i "%~1"=="--silent" set "PS_ARGS=-Silent"

for %%I in ("%~dp0..") do set "BASE_DIR=%%~fI"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0connect_main_to_pc2.ps1" %PS_ARGS% -BaseDir "%BASE_DIR%"
set "ERR=%errorlevel%"

if not "%ERR%"=="0" if /i not "%~1"=="--silent" pause
exit /b %ERR%
