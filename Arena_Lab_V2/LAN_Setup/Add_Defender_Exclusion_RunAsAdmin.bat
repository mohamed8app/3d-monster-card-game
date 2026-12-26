@echo off
title Add Arena_Lab_V2 to Windows Defender Exclusions
setlocal

for %%I in ("%~dp0..") do set "TARGET_DIR=%%~fI"

net session >nul 2>&1
if not "%errorlevel%"=="0" (
    echo [!] Please right-click this file and choose "Run as administrator".
    pause
    exit /b 1
)

echo Adding Windows Defender exclusion for: %TARGET_DIR%
powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-MpPreference -ExclusionPath '%TARGET_DIR%'"
if "%errorlevel%"=="0" (
    echo.
    echo [OK] Added "%TARGET_DIR%" to Windows Defender Exclusions!
) else (
    echo.
    echo [!] Failed to add exclusion. You can add it manually in Windows Security -> Exclusions.
)
echo.
pause
