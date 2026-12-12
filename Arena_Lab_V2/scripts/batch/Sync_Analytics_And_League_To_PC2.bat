@echo off
title Arena Lab V4 - Safe Code Sync to PC #2 (Y:\) + Final Clean Audit
pushd "%~dp0"

echo ========================================================================
echo  SAFE CODE SYNC TO PC #2 (Y:\) - CODE ONLY (NEVER TOUCHES LOGS/DECKS!)
echo  IMPORTANT: Make sure the 42-Deck League on PC #2 has FINISHED (or been
echo  stopped) BEFORE pressing any key, so running workers are not disturbed!
echo ========================================================================
echo.
if not exist "Y:\trainer\deck_league_v3.py" (
    echo [ERROR] PC #2 share Y:\ is not accessible! Please reconnect Y:\ first.
    pause
    exit /b 1
)
pause

echo Copying updated engine, trainer, and analytics Python files to Y:\ ...
copy /Y "Arena_Analytics.py" "Y:\Arena_Analytics.py" >nul
copy /Y "arabic_glossary.py" "Y:\arabic_glossary.py" >nul
copy /Y "Run_Final_Clean_Audit.bat" "Y:\Run_Final_Clean_Audit.bat" >nul
for %%F in (*_tab.py) do copy /Y "%%F" "Y:\%%F" >nul
copy /Y "engine\card_model.py" "Y:\engine\card_model.py" >nul
copy /Y "engine\battle_engine.py" "Y:\engine\battle_engine.py" >nul
copy /Y "engine\deck_synergy_net.py" "Y:\engine\deck_synergy_net.py" >nul
copy /Y "engine\deck_builder_v3.py" "Y:\engine\deck_builder_v3.py" >nul
copy /Y "engine\v3_probe_runner.py" "Y:\engine\v3_probe_runner.py" >nul
copy /Y "pc2_headless_worker.py" "Y:\pc2_headless_worker.py" >nul
copy /Y "trainer\stats_store.py" "Y:\trainer\stats_store.py" >nul
copy /Y "trainer\deck_league_v3.py" "Y:\trainer\deck_league_v3.py" >nul

echo.
echo [OK] All fixed Analytics, Telemetry, and Round-Robin League files synced to Y:\!
echo      Your 42 evolved decks and logs on PC #2 were NOT modified.
echo.
echo Next step on PC #2:
echo   Double-click Y:\Run_Final_Clean_Audit.bat (~4 min) to archive the mixed
echo   training logs and produce a 100%% pure 861-pair (1,722-match) Final Audit!
echo.
pause
popd
