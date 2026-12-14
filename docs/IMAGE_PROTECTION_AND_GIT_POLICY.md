# Image Protection & GitHub Repository Policy

## 1. Absolute Source Image Protection Rule (NON-NEGOTIABLE)
* **NEVER** compress, resize, downscale, re-encode, convert, or overwrite any original image in the project (`UnityGame/Assets/StreamingAssets/**`, `UnityGame/Assets/Resources/**`, or any root art folder) under **ANY** circumstances — not even for mobile/Android APK size optimization.
* **NEVER** permanently apply low-resolution Android/mobile texture overrides (`maxTextureSize: 512/1024`, `ASTC_8x8`, `compressionQuality: 35`) to `.meta` files of permanent assets in `UnityGame/Assets/Resources/`.
* **Build Script Rule (`BattleSceneBuilder.cs`):** Any mobile/Android build compression MUST run exclusively on temporary staged copies that are deleted in `finally` after the build finishes, leaving all original images and `.meta` files 100% untouched.

## 2. GitHub Repository Structure (Tracked vs Local-Only)

### Tracked & Pushed to GitHub (Source of Truth)
* **Root:** `.gitignore`, `AGENTS.md`, `README.md`, `Build_Game.bat`, `Play_Game.bat`
* **Unity Game:** `UnityGame/Assets/Scripts/`, `UnityGame/Assets/Editor/`, `UnityGame/Assets/Scenes/`, `UnityGame/Assets/Resources/`, `UnityGame/ProjectSettings/`, `UnityGame/Packages/`, `UnityGame/Install_Android_Modules.bat`
* **Arena Lab V2:** `app/`, `engine/`, `trainer/`, `tabs/`, `scripts/`, `tests/`, `docs/`, `LAN_Setup/`, `data/cards_v2_2270.json`, `requirements.txt`, `README.md`
* **Tools & Docs:** `Tools/`, `Card_Art_Assistant/`, `Docs/`

### Ignored / Local-Only (`.gitignore` — NEVER Pushed to GitHub)
* **Unity Caches & IDE:** `UnityGame/Library/`, `UnityGame/.utmp/`, `UnityGame/Logs/`, `UnityGame/UserSettings/`, `UnityGame/.vs/`, `*.csproj`, `*.slnx`, `*.iml`
* **Heavy Media & Backups:** `UnityGame/Assets/StreamingAssets/`, `Art_Backup/` (keep manual/cloud backups externally)
* **Build Outputs:** `Builds/` (`Game_Windows_Exe/`, `Game_Android_Apk/`, `_AndroidBuildCache/`), `*.exe`, `*.apk`, `*.aab` (distribute via GitHub Releases, not Git commits)
* **Python / Training Artifacts:** `Arena_Lab_V2/venv/`, `benchmarks/`, `logs*`, `saved_models*`, `Replays/`, `_backups/`, `data/_backups_v42/`, `__pycache__/`, `*.pt`, `*.pth`, `*.lnk`
