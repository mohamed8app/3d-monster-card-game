@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\backup_local_assets.ps1" %*
if /I not "%~2"=="--nopause" pause
