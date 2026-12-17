@echo off
cd /d "D:\deck game\Builds\Game_Windows_Exe"
if exist "DeckOfVeils.exe" (
    start "" "DeckOfVeils.exe" -screen-fullscreen 0 -screen-width 720 -screen-height 324 -mobile-preview
) else (
    start "" "MonsterCardGame.exe" -screen-fullscreen 0 -screen-width 720 -screen-height 324 -mobile-preview
)
