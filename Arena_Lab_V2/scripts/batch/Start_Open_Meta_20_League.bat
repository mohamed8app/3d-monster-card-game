@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
if exist "venv\Scripts\pythonw.exe" (
    start "" "venv\Scripts\pythonw.exe" "app\Open_Meta_20_Trainer.py"
) else if exist "venv\Scripts\python.exe" (
    start "" "venv\Scripts\python.exe" "app\Open_Meta_20_Trainer.py"
) else (
    start "" pythonw "app\Open_Meta_20_Trainer.py"
)
