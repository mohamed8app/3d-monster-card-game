#!/usr/bin/env python3
"""
Deck of Veils — Global Localization Manager & Build Tool (17+ Languages)
Permanent utility in Tools/localization_tools.py.

Commands:
  python Tools/localization_tools.py fonts              Download & verify all required static fonts
  python Tools/localization_tools.py sync-ar            Re-sync cards_ar.json with latest cards_10000.json
  python Tools/localization_tools.py build-ui           Generate ui_<code>.json for all 15 new languages
  python Tools/localization_tools.py build-cards [code] Generate cards_<code>.json (all 15 or specific code)
  python Tools/localization_tools.py register           Write all 17 languages to languages.json
  python Tools/localization_tools.py build-all          Run fonts + sync-ar + build-ui + build-cards + register + verify
  python Tools/localization_tools.py verify             Strict audit of all registered languages & fonts
  python Tools/localization_tools.py init <code> "<NativeName>" [--rtl]  Initialize a new language pack
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

ROOT = Path(r"d:\deck game")
RES_DIR = ROOT / "UnityGame" / "Assets" / "Resources"
LOC_DIR = RES_DIR / "Localization"
DATA_DIR = RES_DIR / "Data"
FONTS_DIR = RES_DIR / "Fonts"
CARDS_MASTER = RES_DIR / "cards_10000.json"
LANGUAGES_MANIFEST = LOC_DIR / "languages.json"
UI_EN_PATH = LOC_DIR / "ui_en.json"
UI_AR_PATH = LOC_DIR / "ui_ar.json"
CARDS_AR_PATH = DATA_DIR / "cards_ar.json"

FONT_DOWNLOADS = {
    "NotoSerif-Bold.ttf": "https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts/NotoSerif/hinted/ttf/NotoSerif-Bold.ttf",
    "NotoSansThai-Bold.ttf": "https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts/NotoSansThai/hinted/ttf/NotoSansThai-Bold.ttf",
    "NotoSansJP-Bold.otf": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/Japanese/NotoSansCJKjp-Bold.otf",
    "NotoSansSC-Bold.otf": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Bold.otf",
    "NotoSansTC-Bold.otf": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Bold.otf",
    "NotoSansKR-Bold.otf": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/Korean/NotoSansCJKkr-Bold.otf",
}

# All 17 languages: English + Arabic + 15 Global Rollout Languages
LANGUAGE_SPECS = [
    {
        "code": "en", "tl": "en", "nameEn": "English", "nativeName": "English",
        "langLabel": "LANGUAGE: ENGLISH", "isRtl": False,
        "fontResource": "Fonts/Metamorphous-Regular", "bodyFontResource": "",
        "fontScale": 1.0, "uiFile": "Localization/ui_en", "cardsFile": ""
    },
    {
        "code": "ar", "tl": "ar", "nameEn": "Arabic", "nativeName": "العربية",
        "langLabel": "اللغة: العربية", "isRtl": True,
        "fontResource": "Fonts/NotoNaskhArabic-Bold", "bodyFontResource": "Fonts/NotoNaskhArabic-Bold",
        "fontScale": 1.05, "uiFile": "Localization/ui_ar", "cardsFile": "Data/cards_ar"
    },
    {
        "code": "zh-CN", "tl": "zh-CN", "nameEn": "Simplified Chinese", "nativeName": "简体中文",
        "langLabel": "语言: 简体中文", "isRtl": False,
        "fontResource": "Fonts/NotoSansSC-Bold", "bodyFontResource": "Fonts/NotoSansSC-Bold",
        "fontScale": 1.0, "uiFile": "Localization/ui_zh-CN", "cardsFile": "Data/cards_zh-CN"
    },
    {
        "code": "zh-TW", "tl": "zh-TW", "nameEn": "Traditional Chinese", "nativeName": "繁體中文",
        "langLabel": "語言: 繁體中文", "isRtl": False,
        "fontResource": "Fonts/NotoSansTC-Bold", "bodyFontResource": "Fonts/NotoSansTC-Bold",
        "fontScale": 1.0, "uiFile": "Localization/ui_zh-TW", "cardsFile": "Data/cards_zh-TW"
    },
    {
        "code": "ja", "tl": "ja", "nameEn": "Japanese", "nativeName": "日本語",
        "langLabel": "言語: 日本語", "isRtl": False,
        "fontResource": "Fonts/NotoSansJP-Bold", "bodyFontResource": "Fonts/NotoSansJP-Bold",
        "fontScale": 1.0, "uiFile": "Localization/ui_ja", "cardsFile": "Data/cards_ja"
    },
    {
        "code": "ko", "tl": "ko", "nameEn": "Korean", "nativeName": "한국어",
        "langLabel": "언어: 한국어", "isRtl": False,
        "fontResource": "Fonts/NotoSansKR-Bold", "bodyFontResource": "Fonts/NotoSansKR-Bold",
        "fontScale": 1.0, "uiFile": "Localization/ui_ko", "cardsFile": "Data/cards_ko"
    },
    {
        "code": "ru", "tl": "ru", "nameEn": "Russian", "nativeName": "Русский",
        "langLabel": "ЯЗЫК: РУССКИЙ", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.96, "uiFile": "Localization/ui_ru", "cardsFile": "Data/cards_ru"
    },
    {
        "code": "es", "tl": "es", "nameEn": "Spanish", "nativeName": "Español",
        "langLabel": "IDIOMA: ESPAÑOL", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_es", "cardsFile": "Data/cards_es"
    },
    {
        "code": "pt-BR", "tl": "pt", "nameEn": "Portuguese (Brazil)", "nativeName": "Português (BR)",
        "langLabel": "IDIOMA: PORTUGUÊS", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_pt-BR", "cardsFile": "Data/cards_pt-BR"
    },
    {
        "code": "de", "tl": "de", "nameEn": "German", "nativeName": "Deutsch",
        "langLabel": "SPRACHE: DEUTSCH", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.95, "uiFile": "Localization/ui_de", "cardsFile": "Data/cards_de"
    },
    {
        "code": "fr", "tl": "fr", "nameEn": "French", "nativeName": "Français",
        "langLabel": "LANGUE : FRANÇAIS", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.96, "uiFile": "Localization/ui_fr", "cardsFile": "Data/cards_fr"
    },
    {
        "code": "it", "tl": "it", "nameEn": "Italian", "nativeName": "Italiano",
        "langLabel": "LINGUA: ITALIANO", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_it", "cardsFile": "Data/cards_it"
    },
    {
        "code": "tr", "tl": "tr", "nameEn": "Turkish", "nativeName": "Türkçe",
        "langLabel": "DİL: TÜRKÇE", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_tr", "cardsFile": "Data/cards_tr"
    },
    {
        "code": "pl", "tl": "pl", "nameEn": "Polish", "nativeName": "Polski",
        "langLabel": "JĘZYK: POLSKI", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.96, "uiFile": "Localization/ui_pl", "cardsFile": "Data/cards_pl"
    },
    {
        "code": "id", "tl": "id", "nameEn": "Indonesian", "nativeName": "Bahasa Indonesia",
        "langLabel": "BAHASA: INDONESIA", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_id", "cardsFile": "Data/cards_id"
    },
    {
        "code": "th", "tl": "th", "nameEn": "Thai", "nativeName": "ไทย",
        "langLabel": "ภาษา: ไทย", "isRtl": False,
        "fontResource": "Fonts/NotoSansThai-Bold", "bodyFontResource": "Fonts/NotoSansThai-Bold",
        "fontScale": 1.02, "uiFile": "Localization/ui_th", "cardsFile": "Data/cards_th"
    },
    {
        "code": "vi", "tl": "vi", "nameEn": "Vietnamese", "nativeName": "Tiếng Việt",
        "langLabel": "NGÔN NGỮ: TIẾNG VIỆT", "isRtl": False,
        "fontResource": "Fonts/NotoSerif-Bold", "bodyFontResource": "Fonts/NotoSerif-Bold",
        "fontScale": 0.98, "uiFile": "Localization/ui_vi", "cardsFile": "Data/cards_vi"
    },
]

NEW_15_SPECS = [s for s in LANGUAGE_SPECS if s["code"] not in ("en", "ar")]

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})


def card_en_hash(en_name: str, en_desc: str) -> str:
    return hashlib.md5(f"{en_name}\n{en_desc}".encode("utf-8")).hexdigest()[:10]


def _pre_mt_normalize_en(text: str) -> str:
    """Expand ambiguous TCG abbreviations before MT so '2T' is never '2 tons' and '1/T' is never '1 damage/turn'."""
    if not text:
        return text
    s = text
    # Order matters: (1/T) MUST run before (\d+)/T!
    s = re.sub(r"\(1/T\)", "(once per turn)", s)
    s = re.sub(r"\(1/Match\)", "(once per match)", s)
    s = re.sub(r"\((\d+)/T,\s*(\d+)T\)", r"(\1 damage per turn for \2 turns)", s)
    s = re.sub(r"\((\d+)/T\)", r"(\1 damage per turn)", s)
    s = re.sub(r"\bmax\s+(\d+)T\b", r"max \1 turns", s, flags=re.IGNORECASE)
    s = re.sub(r"\(1T\)", "(1 turn)", s)
    s = re.sub(r"\((\d+)T\)", r"(\1 turns)", s)
    s = re.sub(r"\+1T\s+on\b", "by +1 turn for", s, flags=re.IGNORECASE)
    s = re.sub(r"\+1T\b", "by +1 turn", s)
    s = re.sub(r"\btemp ATK\b", "temporary ATK", s)
    s = re.sub(r"\btemp DEF\b", "temporary DEF", s)
    s = re.sub(r"\bDMG\b", "damage", s)
    s = re.sub(r"\s*\|\|\s*", "\n", s)
    return s


def _post_mt_polish(text: str, code: str) -> str:
    """Professional TCG glossary & concise formatting polish per language."""
    if not text:
        return text
    s = text.strip()
    if code == "ar":
        # Normalize Arabic TCG headers & terms cleanly
        s = re.sub(r"\bPassives?\s*:", "القدرات الكامنة:", s, flags=re.IGNORECASE)
        s = re.sub(r"\bActives?\s*:", "المهارة النشطة:", s, flags=re.IGNORECASE)
        s = re.sub(r"\bTurn Start\s*:", "بداية الدور:", s, flags=re.IGNORECASE)
        s = re.sub(r"\bTurn End\s*:", "نهاية الدور:", s, flags=re.IGNORECASE)
        s = re.sub(r"(?:السلبيات|السلبي|القدرات السلبية|سلبي)\s*:", "القدرات الكامنة:", s)
        s = re.sub(r"(?:نشط|نشطة|المهارات النشطة|الفعالة)\s*:", "المهارة النشطة:", s)
        s = re.sub(r"(?:الموقف|الوضع)\s*(?:الخفي|المخفي)\s*(?:أ|A)\s*:", "الموقف المخفي أ:", s)
        s = re.sub(r"(?:الموقف|الوضع)\s*(?:الخفي|المخفي)\s*(?:ب|B)\s*:", "الموقف المخفي ب:", s)
        s = re.sub(r"\(مرة واحدة في الدور\)|\(مرة واحدة لكل دور\)|\(مرة واحدة في كل دور\)", "(1/دور)", s)
        s = re.sub(r"\(مرة واحدة في المباراة\)|\(مرة واحدة لكل مباراة\)", "(1/مباراة)", s)
        s = re.sub(r"\(دور واحد\)|\(دورة واحدة\)|\(1 دور\)|\(لمدة دور واحد\)", "(1د)", s)
        s = re.sub(r"\(دوران\)|\(دورين\)|\(دورتين\)|\(2 دور\)|\(2 أدوار\)|\(لمدة دورين\)", "(2د)", s)
        s = re.sub(r"\((\d+)\s*(?:أدوار|دور|دورات)\)", r"(\1د)", s)
        s = re.sub(r"\bقائد العدو\b", "قائد الخصم", s)
        s = re.sub(r"\bتلف\b", "ضرر", s)
        s = re.sub(r"\bالتلف\b", "الضرر", s)
        s = re.sub(r"\bحاجز غير\b", "غير حاجز", s)
        s = re.sub(r"\s{2,}", " ", s)
    else:
        s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def _protect_placeholders(text: str) -> Tuple[str, List[Tuple[str, str]]]:
    """Protect format placeholders like {0}, {1}, {2} from being mangled by MT."""
    tokens = []
    def repl(m):
        idx = len(tokens)
        key = f"ZXQPH{idx}QXZ"
        tokens.append((key, m.group(0)))
        return key
    out = re.sub(r"\{\d+\}", repl, text)
    return out, tokens


def _restore_placeholders(text: str, tokens: List[Tuple[str, str]]) -> str:
    for key, orig in tokens:
        text = re.sub(re.escape(key), orig, text, flags=re.IGNORECASE)
    return text


def _extract_t_item(item) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, list) and item:
        return str(item[0]).strip()
    return ""


def translate_single(text: str, tl: str, retries: int = 5) -> str:
    if not text or not text.strip():
        return text
    protected, tokens = _protect_placeholders(text)
    for attempt in range(retries):
        try:
            r = requests.post(
                "https://clients5.google.com/translate_a/t",
                params={"client": "dict-chrome-ex", "sl": "en", "tl": tl},
                data=[("q", protected)],
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                timeout=20,
            )
            if r.status_code == 200:
                arr = r.json()
                if isinstance(arr, list) and arr:
                    return _restore_placeholders(_extract_t_item(arr[0]), tokens)
            if r.status_code == 429:
                time.sleep(2.5 * (attempt + 1))
                continue
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    return text


def translate_batch(texts: List[str], tl: str, max_chars: int = 4200, max_items: int = 24) -> List[str]:
    """Native multi-q POST batch translation via clients5 (exact 1-to-1 JSON array, zero delimiter bugs)."""
    if not texts:
        return []
    results = list(texts)
    chunks: List[List[int]] = []
    cur: List[int] = []
    cur_len = 0
    for i, t in enumerate(texts):
        if not t or not t.strip():
            continue
        t_len = len(t)
        if cur and (cur_len + t_len > max_chars or len(cur) >= max_items):
            chunks.append(cur)
            cur = []
            cur_len = 0
        cur.append(i)
        cur_len += t_len
    if cur:
        chunks.append(cur)

    for chunk in chunks:
        q_pairs = []
        tokens_list = []
        for idx in chunk:
            prot, toks = _protect_placeholders(texts[idx])
            q_pairs.append(("q", prot))
            tokens_list.append(toks)

        ok = False
        for attempt in range(5):
            try:
                r = requests.post(
                    "https://clients5.google.com/translate_a/t",
                    params={"client": "dict-chrome-ex", "sl": "en", "tl": tl},
                    data=q_pairs,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                    timeout=25,
                )
                if r.status_code == 200:
                    arr = r.json()
                    if isinstance(arr, list) and len(arr) == len(chunk):
                        all_non_empty = True
                        for pos, idx in enumerate(chunk):
                            val = _restore_placeholders(_extract_t_item(arr[pos]), tokens_list[pos])
                            if not val.strip():
                                all_non_empty = False
                                break
                            results[idx] = val
                        if all_non_empty:
                            ok = True
                            break
                elif r.status_code == 429:
                    time.sleep(3.0 * (attempt + 1))
                else:
                    time.sleep(1.0 * (attempt + 1))
            except Exception:
                time.sleep(1.2 * (attempt + 1))

        if not ok:
            for idx in chunk:
                results[idx] = translate_single(texts[idx], tl)
        time.sleep(0.15)

    return results


def cmd_fonts() -> None:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    for fname, url in FONT_DOWNLOADS.items():
        dst = FONTS_DIR / fname
        if dst.exists() and dst.stat().st_size > 10000:
            print(f"  [OK] {fname} already exists ({dst.stat().st_size:,} bytes)")
            continue
        print(f"  [DL] Downloading {fname} ...")
        r = _SESSION.get(url, timeout=120, stream=True)
        r.raise_for_status()
        tmp = dst.with_suffix(dst.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=131072):
                if chunk:
                    f.write(chunk)
        tmp.replace(dst)
        print(f"  [DONE] {fname} ({dst.stat().st_size:,} bytes)")


def cmd_sync_ar() -> None:
    """Re-sync cards_ar.json for any card whose English name OR description changed (via en_hash)."""
    with open(CARDS_MASTER, "r", encoding="utf-8") as f:
        en_cards = json.load(f)["cards"]
    ar_map: Dict[int, dict] = {}
    if CARDS_AR_PATH.exists():
        with open(CARDS_AR_PATH, "r", encoding="utf-8") as f:
            for c in json.load(f).get("cards", []):
                ar_map[c["id"]] = c

    to_update = []
    for c in en_cards:
        cid = c["id"]
        en_name = c.get("name") or ""
        en_desc = c.get("description") or ""
        h = card_en_hash(en_name, en_desc)
        existing = ar_map.get(cid)
        needs_sync = (
            existing is None
            or existing.get("en_hash") != h
            or existing.get("en", "") != en_name
            or not (existing.get("name") or "").strip()
            or not (existing.get("desc") or "").strip()
        )
        if needs_sync:
            to_update.append((cid, en_name, en_desc, h))

    print(f"[sync-ar] {len(to_update)} cards need Arabic re-sync out of {len(en_cards)}")
    batch_size = 150
    for start in range(0, len(to_update), batch_size):
        sl = to_update[start:start + batch_size]
        names_ar = translate_batch([x[1] for x in sl], "ar")
        descs_ar = translate_batch([_pre_mt_normalize_en(x[2]) for x in sl], "ar")
        for i, (cid, en_name, _, h) in enumerate(sl):
            ar_map[cid] = {
                "id": cid,
                "en": en_name,
                "en_hash": h,
                "name": _post_mt_polish(names_ar[i], "ar"),
                "desc": _post_mt_polish(descs_ar[i], "ar"),
            }
        ordered = [ar_map[c["id"]] for c in en_cards if c["id"] in ar_map]
        with open(CARDS_AR_PATH, "w", encoding="utf-8") as f:
            json.dump({"cards": ordered}, f, ensure_ascii=False, indent=2)
        print(f"    [ar] progress: {min(start + batch_size, len(to_update))}/{len(to_update)}")

    ordered = [ar_map[c["id"]] for c in en_cards]
    with open(CARDS_AR_PATH, "w", encoding="utf-8") as f:
        json.dump({"cards": ordered}, f, ensure_ascii=False, indent=2)
    print(f"[sync-ar] Saved {len(ordered)} synced Arabic cards to {CARDS_AR_PATH}")


def build_ui_for_lang(spec: dict, ui_en: dict, ar_exact_keys: List[str], ar_term_keys: List[str]) -> None:
    code = spec["code"]
    tl = spec["tl"]
    out_path = LOC_DIR / f"ui_{code}.json"

    existing_keys: Dict[str, str] = {}
    existing_exact: Dict[str, str] = {}
    existing_terms: Dict[str, str] = {}
    if out_path.exists():
        try:
            old = json.load(open(out_path, "r", encoding="utf-8"))
            existing_keys = {x["k"]: x["v"] for x in old.get("keys", []) if x.get("v")}
            existing_exact = {x["k"]: x["v"] for x in old.get("exact", []) if x.get("v")}
            existing_terms = {x["k"]: x["v"] for x in old.get("terms", []) if x.get("v")}
        except Exception:
            pass

    # 1. Translate missing UI keys
    en_key_items = ui_en.get("keys", [])
    missing_k_idx = []
    missing_k_vals = []
    for i, item in enumerate(en_key_items):
        k = item["k"]
        if k == "LANG_LABEL":
            existing_keys[k] = spec["langLabel"]
            continue
        if k not in existing_keys:
            missing_k_idx.append(k)
            missing_k_vals.append(item["v"])
    if missing_k_vals:
        tr_vals = translate_batch(missing_k_vals, tl)
        for k, v in zip(missing_k_idx, tr_vals):
            existing_keys[k] = v

    # 2. Translate missing exact phrases (from ui_ar's curated list of runtime HUD phrases)
    missing_ex = [k for k in ar_exact_keys if k not in existing_exact]
    if missing_ex:
        tr_ex = translate_batch(missing_ex, tl)
        for k, v in zip(missing_ex, tr_ex):
            existing_exact[k] = v

    # 3. Translate missing dynamic terms
    missing_tm = [k for k in ar_term_keys if k not in existing_terms]
    if missing_tm:
        tr_tm = translate_batch(missing_tm, tl)
        for k, v in zip(missing_tm, tr_tm):
            existing_terms[k] = v

    pack = {
        "code": code,
        "keys": [{"k": item["k"], "v": existing_keys.get(item["k"], item["v"])} for item in en_key_items],
        "exact": [{"k": k, "v": existing_exact[k]} for k in ar_exact_keys if k in existing_exact],
        "terms": [{"k": k, "v": existing_terms[k]} for k in ar_term_keys if k in existing_terms],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2)
    print(f"  [UI] {code:6s}: keys={len(pack['keys'])} exact={len(pack['exact'])} terms={len(pack['terms'])}")


def cmd_build_ui(target_codes: Optional[List[str]] = None) -> None:
    with open(UI_EN_PATH, "r", encoding="utf-8") as f:
        ui_en = json.load(f)
    with open(UI_AR_PATH, "r", encoding="utf-8") as f:
        ui_ar = json.load(f)
    ar_exact_keys = [x["k"] for x in ui_ar.get("exact", []) if x.get("k")]
    ar_term_keys = [x["k"] for x in ui_ar.get("terms", []) if x.get("k")]

    specs = [s for s in NEW_15_SPECS if not target_codes or s["code"] in target_codes]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(build_ui_for_lang, s, ui_en, ar_exact_keys, ar_term_keys) for s in specs]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()


def build_cards_for_lang(spec: dict, en_cards: List[dict]) -> None:
    code = spec["code"]
    tl = spec["tl"]
    out_path = DATA_DIR / f"cards_{code}.json"
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    existing_map: Dict[int, dict] = {}
    if out_path.exists():
        try:
            old = json.load(open(out_path, "r", encoding="utf-8"))
            for item in old.get("cards", []):
                if item.get("name") and item.get("desc"):
                    existing_map[item["id"]] = item
        except Exception:
            pass

    pending = []
    for c in en_cards:
        cid = c["id"]
        en_name = c.get("name") or ""
        en_desc = c.get("description") or ""
        h = card_en_hash(en_name, en_desc)
        ex = existing_map.get(cid)
        if ex is None or ex.get("en_hash") != h or ex.get("en", "") != en_name:
            pending.append((cid, en_name, en_desc, h))

    if not pending:
        print(f"  [CARDS] {code:6s}: already 100% up-to-date ({len(existing_map)}/1500)")
        return

    print(f"  [CARDS] {code:6s}: translating {len(pending)} cards...")
    batch_size = 150
    for start in range(0, len(pending), batch_size):
        slice_items = pending[start:start + batch_size]
        names_tr = translate_batch([x[1] for x in slice_items], tl)
        descs_tr = translate_batch([_pre_mt_normalize_en(x[2]) for x in slice_items], tl)
        for i, (cid, en_name, _, h) in enumerate(slice_items):
            existing_map[cid] = {
                "id": cid,
                "en": en_name,
                "en_hash": h,
                "name": _post_mt_polish(names_tr[i], code),
                "desc": _post_mt_polish(descs_tr[i], code),
            }
        # Checkpoint save
        ordered = [existing_map[c["id"]] for c in en_cards if c["id"] in existing_map]
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"cards": ordered}, f, ensure_ascii=False, indent=2)
        print(f"    [{code}] progress: {min(start + batch_size, len(pending))}/{len(pending)}")

    ordered = [existing_map[c["id"]] for c in en_cards]
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"cards": ordered}, f, ensure_ascii=False, indent=2)
    print(f"  [DONE]  {code:6s}: {len(ordered)}/1500 cards saved!")


def cmd_build_cards(target_codes: Optional[List[str]] = None) -> None:
    with open(CARDS_MASTER, "r", encoding="utf-8") as f:
        en_cards = json.load(f)["cards"]
    specs = [s for s in NEW_15_SPECS if not target_codes or s["code"] in target_codes]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(build_cards_for_lang, s, en_cards) for s in specs]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()


def cmd_register() -> None:
    manifest = {
        "defaultLanguage": "en",
        "languages": [
            {
                "code": s["code"],
                "nameEn": s["nameEn"],
                "nativeName": s["nativeName"],
                "isRtl": s["isRtl"],
                "fontResource": s["fontResource"],
                "bodyFontResource": s["bodyFontResource"],
                "fontScale": s["fontScale"],
                "uiFile": s["uiFile"],
                "cardsFile": s["cardsFile"],
            }
            for s in LANGUAGE_SPECS
        ],
    }
    with open(LANGUAGES_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"[register] Wrote {len(manifest['languages'])} languages to {LANGUAGES_MANIFEST}")


def cmd_verify() -> int:
    with open(LANGUAGES_MANIFEST, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(UI_EN_PATH, "r", encoding="utf-8") as f:
        ui_en = json.load(f)
    with open(CARDS_MASTER, "r", encoding="utf-8") as f:
        en_cards = json.load(f)["cards"]

    en_keys = {x["k"]: x["v"] for x in ui_en["keys"]}
    en_card_meta = {c["id"]: (c["name"], card_en_hash(c.get("name") or "", c.get("description") or "")) for c in en_cards}
    errors = 0

    print(f"\n=== VERIFYING {len(manifest['languages'])} LANGUAGES ===")
    for lang in manifest["languages"]:
        code = lang["code"]
        lang_errs = []

        # Check fonts
        for ffield in ("fontResource", "bodyFontResource"):
            fp = lang.get(ffield) or ""
            if fp:
                found = any((RES_DIR / (fp + ext)).exists() for ext in (".ttf", ".otf"))
                if not found:
                    lang_errs.append(f"Missing font: {fp}")

        # Check UI file
        ui_path = RES_DIR / (lang["uiFile"] + ".json")
        if not ui_path.exists():
            lang_errs.append(f"Missing UI file: {ui_path}")
        else:
            ui_data = json.load(open(ui_path, "r", encoding="utf-8"))
            kmap = {x["k"]: x["v"] for x in ui_data.get("keys", [])}
            missing_k = set(en_keys) - set(kmap)
            if missing_k:
                lang_errs.append(f"Missing {len(missing_k)} UI keys")
            # Check {0} placeholder parity
            for k, en_v in en_keys.items():
                if "{0}" in en_v and "{0}" not in (kmap.get(k) or ""):
                    lang_errs.append(f"Lost {{0}} placeholder in key {k}")

        # Check cards file
        cf = lang.get("cardsFile") or ""
        if cf:
            cpath = RES_DIR / (cf + ".json")
            if not cpath.exists():
                lang_errs.append(f"Missing cards file: {cpath}")
            else:
                cdata = json.load(open(cpath, "r", encoding="utf-8"))
                cmap = {c["id"]: c for c in cdata.get("cards", [])}
                if len(cmap) != len(en_card_meta):
                    lang_errs.append(f"Card count {len(cmap)} != {len(en_card_meta)}")
                empty_n = sum(1 for c in cmap.values() if not (c.get("name") or "").strip())
                empty_d = sum(1 for c in cmap.values() if not (c.get("desc") or "").strip())
                en_mismatch = sum(1 for cid, (ename, _) in en_card_meta.items() if cid in cmap and cmap[cid].get("en") != ename)
                hash_mismatch = sum(1 for cid, (_, eh) in en_card_meta.items() if cid in cmap and cmap[cid].get("en_hash") != eh)
                if empty_n or empty_d or en_mismatch or hash_mismatch:
                    lang_errs.append(f"empty_name={empty_n}, empty_desc={empty_d}, en_mismatch={en_mismatch}, hash_mismatch={hash_mismatch}")

        status = "OK" if not lang_errs else "FAIL: " + "; ".join(lang_errs)
        if lang_errs:
            errors += len(lang_errs)
        print(f"  {code:6s} ({lang['nameEn']:20s}): {status}")

    print(f"=== VERIFY COMPLETE | TOTAL ERRORS: {errors} ===")
    return 1 if errors else 0


def cmd_init(code: str, native_name: str, is_rtl: bool) -> None:
    with open(UI_EN_PATH, "r", encoding="utf-8") as f:
        ui_en = json.load(f)
    out_ui = LOC_DIR / f"ui_{code}.json"
    if not out_ui.exists():
        with open(out_ui, "w", encoding="utf-8") as f:
            json.dump({"code": code, "keys": ui_en["keys"], "exact": [], "terms": []}, f, ensure_ascii=False, indent=2)
    print(f"[init] Created template {out_ui} (isRtl={is_rtl}, nativeName={native_name})")


def cmd_audit_ar() -> None:
    """Comprehensive 4-layer audit of EVERY English/Latin string that can appear in Arabic mode."""
    from collections import Counter

    print("=== 1. ENGLISH LEAKS IN cards_ar.json (1,500 cards) ===")
    with open(CARDS_AR_PATH, "r", encoding="utf-8") as f:
        ar_cards = json.load(f)["cards"]

    word_counts = Counter()
    word_examples = {}
    cards_with_en_name = []
    cards_with_en_desc = []
    # Ignore pure single-letter stance/tier/Roman markers like A, B, S2, S3, T1, T7, I, II, III
    ignore_tokens = {"A", "B", "S1", "S2", "S3", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "I", "II", "III", "1v1", "2v2"}

    for c in ar_cards:
        cid = c["id"]
        nm = c.get("name") or ""
        ds = c.get("desc") or ""
        nm_hits = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9'\-]*", nm) if w not in ignore_tokens]
        ds_hits = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9'\-]*", ds) if w not in ignore_tokens]
        if nm_hits:
            cards_with_en_name.append((cid, nm, nm_hits))
        if ds_hits:
            cards_with_en_desc.append((cid, nm, ds_hits))
        for w in nm_hits + ds_hits:
            word_counts[w] += 1
            if w not in word_examples:
                word_examples[w] = f"#{cid} ({nm[:35]})"

    print(f"  Cards with English in NAME: {len(cards_with_en_name)} / {len(ar_cards)}")
    print(f"  Cards with English in DESC: {len(cards_with_en_desc)} / {len(ar_cards)}")
    print("  Top 40 leaked English words in cards_ar.json:")
    for w, cnt in word_counts.most_common(40):
        print(f"    {cnt:4d}x  {w:22s} | ex: {word_examples[w]}")

    print("\n=== 2. ENGLISH LEAKS IN ui_ar.json ===")
    with open(UI_AR_PATH, "r", encoding="utf-8") as f:
        ui_ar = json.load(f)
    ui_leaks = []
    for sec in ("keys", "exact", "terms"):
        for item in ui_ar.get(sec, []):
            v = item.get("v") or ""
            hits = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9'\-]*", v) if w not in ignore_tokens]
            if hits:
                ui_leaks.append((sec, item.get("k", ""), v, hits))
    print(f"  ui_ar entries containing English words: {len(ui_leaks)}")
    for sec, k, v, hits in ui_leaks[:25]:
        print(f"    [{sec}] {k} -> {v}  ({hits})")

    print("\n=== 3. HARDCODED ENGLISH UI STRINGS IN C# SCRIPTS NOT IN ui_ar.json ===")
    ar_exact_set = {x["k"].strip().lower() for x in ui_ar.get("exact", []) if x.get("k")}
    ar_key_vals_en = set()
    with open(UI_EN_PATH, "r", encoding="utf-8") as f:
        for x in json.load(f).get("keys", []):
            ar_key_vals_en.add((x.get("v") or "").strip().lower())
    ar_terms_low = [x["k"].strip().lower() for x in ui_ar.get("terms", []) if x.get("k")]

    scripts_dir = ROOT / "UnityGame" / "Assets" / "Scripts" / "UI"
    uncovered = []
    seen_str = set()
    ui_assign_re = re.compile(
        r'(?:\.text\s*=\s*\$?"([^"\n]{3,90})"|CreateText\([^,]+,\s*"[^"]+",\s*\$?"([^"\n]{3,90})"|CreateMenuPlaqueButton\([^,]+,\s*"[^"]+",\s*\$?"([^"\n]{3,90})")'
    )
    for cs in sorted(scripts_dir.rglob("*.cs")):
        text = cs.read_text(encoding="utf-8", errors="ignore")
        for ln_no, line in enumerate(text.splitlines(), 1):
            if "LocalizationManager." in line or "Debug.Log" in line:
                continue
            for m in ui_assign_re.finditer(line):
                val = next((g for g in m.groups() if g), "").strip()
                clean = re.sub(r"<[^>]+>", "", val).strip()
                if not re.search(r"[A-Za-z]{3,}", clean):
                    continue
                if clean.lower() in ar_exact_set or clean.lower() in ar_key_vals_en:
                    continue
                # Skip pure format placeholders or code-like tokens
                if clean.startswith("{") and clean.endswith("}"):
                    continue
                if any(tok in clean for tok in ("Fonts/", "Assets/", "StreamingAssets/", ".png", ".json")):
                    continue
                if clean.lower() in seen_str:
                    continue
                seen_str.add(clean.lower())
                uncovered.append((cs.name, ln_no, clean))

    print(f"  Potentially uncovered hardcoded C# UI strings: {len(uncovered)}")
    for fn, ln, val in uncovered[:50]:
        print(f"    {fn}:{ln} -> {val}")

    print("\n=== 4. UNITY RUNTIME LOGGED MISSING STRINGS (missing_ar.txt) ===")
    locallow = Path(os.path.expandvars(r"%USERPROFILE%\AppData\LocalLow"))
    found_logs = list(locallow.rglob("missing_ar.txt")) if locallow.exists() else []
    if not found_logs:
        print("  No runtime missing_ar.txt found in AppData\\LocalLow yet.")
    else:
        for lp in found_logs:
            lines = [x.strip() for x in lp.read_text(encoding="utf-8", errors="ignore").splitlines() if x.strip()]
            print(f"  Found {lp} ({len(lines)} logged missing strings):")
            for s in lines[:40]:
                print(f"    • {s}")


def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Deck of Veils Localization Tools")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fonts")
    sub.add_parser("sync-ar")
    p_ui = sub.add_parser("build-ui")
    p_ui.add_argument("codes", nargs="*")
    p_cards = sub.add_parser("build-cards")
    p_cards.add_argument("codes", nargs="*")
    sub.add_parser("register")
    sub.add_parser("verify")
    sub.add_parser("audit-ar")
    sub.add_parser("build-all")
    p_init = sub.add_parser("init")
    p_init.add_argument("code")
    p_init.add_argument("native_name")
    p_init.add_argument("--rtl", action="store_true")

    args = parser.parse_args()
    if args.cmd == "fonts":
        cmd_fonts()
    elif args.cmd == "sync-ar":
        cmd_sync_ar()
    elif args.cmd == "build-ui":
        cmd_build_ui(args.codes or None)
    elif args.cmd == "build-cards":
        cmd_build_cards(args.codes or None)
    elif args.cmd == "register":
        cmd_register()
    elif args.cmd == "verify":
        sys.exit(cmd_verify())
    elif args.cmd == "audit-ar":
        cmd_audit_ar()
    elif args.cmd == "build-all":
        cmd_fonts()
        cmd_sync_ar()
        cmd_build_ui()
        cmd_build_cards()
        cmd_register()
        sys.exit(cmd_verify())
    elif args.cmd == "init":
        cmd_init(args.code, args.native_name, args.rtl)


if __name__ == "__main__":
    main()
