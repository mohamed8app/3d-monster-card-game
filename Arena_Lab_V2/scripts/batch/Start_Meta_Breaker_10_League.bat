@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo ========================================================================
echo   Arena Lab V2 — Meta-Breaker 10 Red-Team Exploit League (Isolated)
echo ========================================================================
if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" "trainer\meta_breaker_league.py" %*
) else (
    python "trainer\meta_breaker_league.py" %*
)
pause
