@echo off
title Arena Lab V3 - Sync Latest Code ^& Cards to PC #2 (Checkpoint-Safe)
setlocal

pushd "%~dp0.."
call "%~dp03_Connect_MainPC_To_PC2.bat" --silent
if not exist "Y:\logs" (
    echo ERROR: PC #2 LAN share ^(Y:\^) is not reachable right now.
    echo Make sure PC #2 is powered on and connected to the same LAN.
    popd
    exit /b 1
)

echo Syncing latest Arena Lab V3 code, rules, cards ^& immutable benchmarks to Y:\ ...
echo (Trained checkpoints in Y:\benchmarks\master_fighter_v3* and difficulty_ladder are PROTECTED!)
robocopy "%cd%\data" "Y:\data" /E /R:2 /W:1 >nul
robocopy "%cd%\engine" "Y:\engine" /E /R:2 /W:1 >nul
robocopy "%cd%\trainer" "Y:\trainer" /E /R:2 /W:1 >nul
robocopy "%cd%\benchmarks" "Y:\benchmarks" /E /XD "master_fighter_v3" "master_fighter_v3_frozen" "difficulty_ladder" /R:2 /W:1 >nul
robocopy "%cd%\tests" "Y:\tests" /E /R:2 /W:1 >nul
robocopy "%cd%\LAN_Setup" "Y:\LAN_Setup" /E /R:2 /W:1 >nul
robocopy "%cd%" "Y:\\" *.py *.bat *.txt /R:2 /W:1 >nul
echo [OK] Arena Lab V3 code, rules, cards ^& guide synced safely to PC #2 ^(Y:\^).
popd
exit /b 0
