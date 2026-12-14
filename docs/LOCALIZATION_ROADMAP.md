# Deck of Veils — Global Localization Roadmap (20+ Languages)

> **Engine Architecture:** Data-driven JSON localization via `LocalizationManager.cs` (`Resources/Localization/languages.json`, `ui_<code>.json`, `Resources/Data/cards_<code>.json`) + `Tools/localization_tools.py`.  
> **Adding a new language requires ZERO C# code changes** — only a new `ui_<code>.json` (and optional `cards_<code>.json`), a font asset if non-Latin/non-Arabic, and 1 entry in `languages.json`.

---

## 1. Global CCG / TCG Market Research Summary
- **United States & North America (#1 Revenue):** 38%–46% of global CCG/TCG revenue, 96M+ active card game players, strong competitive ladder & tournament culture.
- **Japan (#2 Single Country):** Deepest TCG culture globally (~$2B+ annual domestic card game ecosystem across Yu-Gi-Oh!, Pokémon, Shadowverse, One Piece).
- **China & South Korea (Fastest Growth & Highest Volume):** Simplified Chinese represents **22%–34%** of Steam's active user base; South Korea is a top PvP competitive PC/mobile market.
- **Western Europe (Germany, France, UK, Spain, Italy):** Mature 25–40 demographic with high disposable income and strong affinity for classic dark-fantasy aesthetics.
- **Russia & Eastern Europe (Russia, Poland, Ukraine):** Russian represents ~10% of Steam users with high engagement in PC strategy/deckbuilder games.
- **LATAM & MENA (Brazil, Mexico, Saudi Arabia, Egypt, UAE, Turkey):** High organic virality (YouTube/Twitch/TikTok) and massive underserved demand for full Arabic CCG localization.

---

## 2. Prioritized 20-Language Rollout Plan

### Tier 1 — Core Launch & Highest ROI (~75% of Global Market)
| # | Language | Code | Direction | Recommended Font | Status |
|---|---|---|---|---|---|
| 1 | **English** | `en` | LTR | `Metamorphous-Regular.ttf` | ✅ **Live (Default)** |
| 2 | **Arabic** | `ar` | RTL | `NotoNaskhArabic-Bold.ttf` (`105%`) | ✅ **Live (100% UI + 1,500 Cards)** |
| 3 | **Simplified Chinese** | `zh-CN` | LTR | `NotoSansSC-Bold` | ⏳ Planned (Batch 1) |
| 4 | **Japanese** | `ja` | LTR | `NotoSansJP-Bold` | ⏳ Planned (Batch 1) |
| 5 | **Korean** | `ko` | LTR | `NotoSansKR-Bold` | ⏳ Planned (Batch 1) |
| 6 | **Russian** | `ru` | LTR | `NotoSerif-Bold` (Cyrillic) | ⏳ Planned (Batch 1) |

### Tier 2 — Europe & Latin America Heavyweights (Batch 1 Completion → ~90% Market)
| # | Language | Code | Direction | Recommended Font | Status |
|---|---|---|---|---|---|
| 7 | **Spanish** | `es` | LTR | Latin Extended (`NotoSerif-Bold` / `Metamorphous`) | ⏳ Planned (Batch 1) |
| 8 | **Portuguese (Brazil)** | `pt-BR` | LTR | Latin Extended | ⏳ Planned (Batch 1) |
| 9 | **German** | `de` | LTR | Latin Extended (uses BestFit for longer words) | ⏳ Planned (Batch 1) |
| 10 | **French** | `fr` | LTR | Latin Extended | ⏳ Planned (Batch 1) |
| 11 | **Italian** | `it` | LTR | Latin Extended | ⏳ Planned (Batch 2) |

### Tier 3 — High-Growth Emerging & Mobile Markets (Batch 2)
| # | Language | Code | Direction | Recommended Font | Status |
|---|---|---|---|---|---|
| 12 | **Turkish** | `tr` | LTR | Latin Extended (Turkish glyphs: `ğ ş ı İ`) | ⏳ Planned (Batch 2) |
| 13 | **Traditional Chinese** | `zh-TW` | LTR | `NotoSansTC-Bold` | ⏳ Planned (Batch 2) |
| 14 | **Polish** | `pl` | LTR | Latin Extended | ⏳ Planned (Batch 2) |
| 15 | **Indonesian** | `id` | LTR | Standard Latin (`Metamorphous-Regular`) | ⏳ Planned (Batch 2) |
| 16 | **Thai** | `th` | LTR | `NotoSansThai-Bold` | ⏳ Planned (Batch 2) |

### Tier 4 — Full 20-Language Global Expansion (Batch 2)
| # | Language | Code | Direction | Recommended Font | Status |
|---|---|---|---|---|---|
| 17 | **Vietnamese** | `vi` | LTR | `NotoSerif-Bold` (Vietnamese diacritics) | ⏳ Planned (Batch 2) |
| 18 | **Ukrainian** | `uk` | LTR | `NotoSerif-Bold` (Cyrillic) | ⏳ Planned (Batch 2) |
| 19 | **Hindi** | `hi` | LTR | `NotoSansDevanagari-Bold` | ⏳ Planned (Batch 2) |
| 20 | **Dutch** *(or Persian `fa`)* | `nl` / `fa` | LTR / RTL | Latin / `NotoNaskhArabic-Bold` (RTL) | ⏳ Planned (Batch 2) |

---

## 3. How to Add Any New Language (3-Step Workflow)
1. **Initialize pack template:**
   ```powershell
   python Tools/localization_tools.py init fr "Français"
   ```
   *(Add `--rtl` for RTL languages like Persian `fa`, Urdu `ur`, or Hebrew `he`.)*
2. **Translate generated files:**
   - `UnityGame/Assets/Resources/Localization/ui_<code>.json` (`keys`, `exact`, `terms`)
   - `UnityGame/Assets/Resources/Data/cards_<code>.json` (all 1,500 cards)
3. **Set font in `languages.json` & build:**
   - Ensure the target font `.ttf` is inside `UnityGame/Assets/Resources/Fonts/` and referenced by `fontResource` / `bodyFontResource` in `languages.json`.
   - Any missed runtime string is automatically logged to `Application.persistentDataPath/Localization/missing_<code>.txt`.
