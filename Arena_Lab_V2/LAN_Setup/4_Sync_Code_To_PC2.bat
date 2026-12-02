@echo off
title Arena Lab V2 - Sync Latest Code ^& 40-Card Rules to PC #2
setlocal

pushd "%~dp0.."
call "%~dp03_Connect_MainPC_To_PC2.bat" --silent
if not exist "Y:\logs" (
    echo ERROR: PC #2 LAN share ^(Y:\^) is not reachable right now.
    echo Make sure PC #2 is powered on and connected to the same LAN.
    popd
    exit /b 1
)

echo Syncing latest Arena_Lab_V2 code, rules, cards ^& benchmarks to Y:\ ...
robocopy "%cd%\data" "Y:\data" /E /R:2 /W:1 >nul
robocopy "%cd%\engine" "Y:\engine" /E /R:2 /W:1 >nul
robocopy "%cd%\trainer" "Y:\trainer" /E /R:2 /W:1 >nul
robocopy "%cd%\benchmarks" "Y:\benchmarks" /E /R:2 /W:1 >nul
robocopy "%cd%\tests" "Y:\tests" /E /R:2 /W:1 >nul
robocopy "%cd%\LAN_Setup" "Y:\LAN_Setup" /E /R:2 /W:1 >nul
robocopy "%cd%" "Y:\\" *.py *.bat /R:2 /W:1 >nul
echo [OK] Code, 40-card rules, and card data synced to PC #2 ^(Y:\^).
popd
exit /b 0
