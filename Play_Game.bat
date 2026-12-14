@echo off
cd /d "D:\deck game\Builds\Game_Windows_Exe"
if exist "DeckOfVeils.exe" (
    start "" "DeckOfVeils.exe"
) else (
    start "" "MonsterCardGame.exe"
)
