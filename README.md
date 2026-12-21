# 🎴 Deck of Veils — 3D Monster Card Game

A dark-fantasy tactical trading card game built in **Unity 6 (C#)** with a dedicated **Python Reinforcement Learning & Simulation Lab (`Arena_Lab_V2`)**.  
Supports **English (default)** and full **Arabic (`العربية`)** localization across PC (16:9) and Mobile (20:9).

---

## 📁 Project Structure

```text
D:\deck game\
├── UnityGame\                        # Unity 6 project (C# gameplay, UI, scenes, shaders, Resources)
├── Arena_Lab_V2\                     # Python RL training, battle simulator, analytics & benchmarks
├── Builds\                           # Local compiled builds (Windows x64 & Android APK — gitignored)
│   ├── Game_Windows_Exe\             # DeckOfVeils.exe (Windows build)
│   └── Game_Android_Apk\             # DeckOfVeils.apk (Android build)
├── Docs\                             # Style guides, architecture docs, roadmaps, Excel masters & Reports\
│   ├── ART_STYLE_GUIDE.md
│   ├── UI_STYLE_GUIDE.md
│   ├── SFX_STYLE_GUIDE.md
│   ├── COVENANT_VFX_GUIDE.md
│   ├── IMAGE_PROTECTION_AND_GIT_POLICY.md
│   ├── PRODUCTION_RELEASE_NOTES.md
│   ├── Launch_Roadmap_Obsidian\      # Interactive Obsidian roadmap
│   └── Reports\                      # Historical audit & verification reports
├── Tools\                            # Permanent utilities & GUI apps
│   ├── backup_local_assets.ps1       # Incremental lossless LAN backup to PC #2
│   ├── mark_local_folders_red.ps1    # Marks local-only (non-GitHub) folders with red icons
│   ├── Card_Balance_Studio\          # Interactive card balance & duplicate analyzer GUI
│   └── Card_Art_Assistant\           # Card artwork prompt & QA assistant GUI
├── Build_Game.bat                    # One-click Unity Windows x64 build -> Builds\Game_Windows_Exe\
├── Play_Game.bat                     # Launch DeckOfVeils.exe (PC 16:9)
├── Play_Mobile_Preview.bat           # Launch DeckOfVeils.exe in 20:9 mobile preview mode
├── النسخ الاحتياطي.bat               # One-click incremental LAN backup of non-GitHub assets to PC #2
├── فتح_شبكة_المهام.bat               # Open the Launch Roadmap task graph
├── AGENTS.md                         # Engineering, art, VFX, and asset-protection rules
└── README.md                         # Project overview
```

---

## 🚀 Quick Start

1. **Play the Game (PC):** Run `Play_Game.bat` (launches `Builds\Game_Windows_Exe\DeckOfVeils.exe`).
2. **Play Mobile Preview (20:9):** Run `Play_Mobile_Preview.bat`.
3. **Build from Unity:** Run `Build_Game.bat` to compile a fresh Windows x64 build cleanly into `Builds\Game_Windows_Exe\`.
4. **Sync Local-Only Media to PC #2:** Run `النسخ الاحتياطي.bat` to incrementally copy any new/changed local-only assets (`StreamingAssets`, `benchmarks`, `Tools/_backups`) to PC #2 without modifying source images.

---

## 🔒 Asset & Git Policy

- Source code, Unity scenes, UI assets, card databases, and docs are tracked in Git (`origin` via SSH).
- Heavy local media (`UnityGame/Assets/StreamingAssets/**`), build outputs (`Builds/`), Python venvs, and training logs are excluded via `.gitignore` (marked with red folder icons locally) and backed up losslessly to PC #2.
- See [`Docs/IMAGE_PROTECTION_AND_GIT_POLICY.md`](./Docs/IMAGE_PROTECTION_AND_GIT_POLICY.md) and [`AGENTS.md`](./AGENTS.md) for full rules.
