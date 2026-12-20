@echo off
chcp 65001 >nul
python -c "import os, subprocess, sys; d=r'd:\deck game\Docs\Launch_Roadmap_Obsidian'; sc=[f for f in os.listdir(d) if f.endswith('.py')][0]; sys.exit(subprocess.call([sys.executable, os.path.join(d, sc), '--open']))"
