@echo off
title Arena Lab V2 - Reconnect PC #2 (Drive Y:) Now
setlocal

echo ========================================================================
echo  ARENA LAB V2 - RECONNECTING PC #2 (DRIVE Y:)
echo ========================================================================
echo.

for %%I in ("%~dp0..") do set "BASE_DIR=%%~fI"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0connect_main_to_pc2.ps1" -BaseDir "%BASE_DIR%"
set "ERR=%errorlevel%"

if "%ERR%"=="0" (
    echo [OK] PC #2 connected cleanly on Drive Y:\
    wscript.exe //B "%~dp0Launch_PC2_AutoReconnect_Hidden.vbs"
) else (
    echo [!] Could not reach PC #2 right now.
    echo     Make sure PC #2 is powered on and connected to the same router/LAN.
    echo     The background auto-reconnector will keep retrying every 15 seconds.
    wscript.exe //B "%~dp0Launch_PC2_AutoReconnect_Hidden.vbs"
    pause
)
exit /b %ERR%
