# -*- coding: utf-8 -*-
"""
مراقب تطور مشروع Deck of Veils التلقائي (فحص فعلي من القرص بدون مجاملة)
+ مولّد شبكة Obsidian من تحت لفوق مع شريط تقدم واحد موحّد في القمة.

كيف يعمل؟
1. يفحص ملفات المشروع الحقيقية على القرص (UnityGame, Arena_Lab_V2, Docs, Builds).
2. يقرأ البنود الخارجية (جوجل بلاي، الموقع، فيسبوك، يوتيوب...) من ملف (فحص_خارجي.json).
3. يبني/يحدّث (شبكة_الإنتاج_والإطلاق.canvas) من أسفل لأعلى (Bottom-Up) وصولاً إلى قمة الإطلاق وشريط التقدم الواحد.
4. يولّد تقرير مراقبة نصي صريح (تقرير_المراقبة_التلقائي.md) بالأرقام الحقيقية من القرص.
"""
import glob
import json
import os
import re
import shutil
import sys
import urllib.parse
from datetime import datetime

DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(DIR, "..", ".."))
CANVAS_PATH = os.path.join(DIR, "شبكة_الإنتاج_والإطلاق.canvas")
EXTERNAL_PATH = os.path.join(DIR, "فحص_خارجي.json")
REPORT_PATH = os.path.join(DIR, "تقرير_المراقبة_التلقائي.md")


def count_media(folder: str, exts) -> int:
    if not os.path.isdir(folder):
        return 0
    return sum(
        1
        for fn in os.listdir(folder)
        if os.path.splitext(fn)[1].lower() in exts
    )


def grep_scripts(pattern: str) -> bool:
    scripts_dir = os.path.join(ROOT, "UnityGame", "Assets", "Scripts")
    if not os.path.isdir(scripts_dir):
        return False
    rx = re.compile(pattern, re.I)
    for r, _, files in os.walk(scripts_dir):
        for fn in files:
            if not fn.endswith(".cs"):
                continue
            try:
                with open(os.path.join(r, fn), "r", encoding="utf-8", errors="ignore") as f:
                    if rx.search(f.read()):
                        return True
            except OSError:
                pass
    return False


def scan_real_project() -> dict:
    """يفحص المشروع فعلياً من القرص ويعيد حقائق رقمية مجردة."""
    s = {}

    # 1. مراجعة البطاقات اليدوية (tuning_progress.json)
    tp_path = os.path.join(ROOT, "Docs", "tuning_progress.json")
    approved_ids = []
    if os.path.exists(tp_path):
        try:
            with open(tp_path, "r", encoding="utf-8") as f:
                tp = json.load(f)
            approved_ids = tp.get("approved_ids", []) or tp.get("approved", [])
            if isinstance(approved_ids, dict):
                approved_ids = list(approved_ids.keys())
        except Exception:
            approved_ids = []
    s["approved_cards"] = len(approved_ids)

    # 2. قاعدة البطاقات وتطابق Tier == Mana
    cards_db = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
    total_cards = 0
    tier_mismatches = -1
    if os.path.exists(cards_db):
        try:
            with open(cards_db, "r", encoding="utf-8") as f:
                raw = json.load(f)
            cards_list = raw.get("cards", raw) if isinstance(raw, dict) else raw
            total_cards = len(cards_list)
            tier_mismatches = 0
            for c in cards_list:
                ctype_raw = c.get("cardType", c.get("card_type", c.get("type", "")))
                if ctype_raw in (2, 3, "Environment", "Leader", "environment", "leader"):
                    continue
                t = c.get("tier_num", c.get("tier"))
                m = c.get("mana_cost", c.get("mana"))
                if t is not None and m is not None and int(t) != int(m):
                    tier_mismatches += 1
        except Exception:
            pass
    s["total_cards"] = total_cards
    s["tier_mismatches"] = tier_mismatches

    # 3. الذكاء الاصطناعي
    v3_brains = count_media(os.path.join(ROOT, "UnityGame", "Assets", "Resources", "V3Brains"), {".bytes"})
    s["v3_brains"] = v3_brains
    s["has_lookahead_v3"] = os.path.exists(os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "V3LookaheadEngine.cs"))
    s["has_combo_scanner"] = len(glob.glob(os.path.join(ROOT, "Arena_Lab_V2", "**", "*combo*scanner*.py"), recursive=True)) > 0 or os.path.exists(os.path.join(ROOT, "Tools", "static_combo_scanner.py"))
    s["has_chaos_fuzzer"] = len(glob.glob(os.path.join(ROOT, "Arena_Lab_V2", "**", "*fuzzer*.py"), recursive=True)) > 0 or os.path.exists(os.path.join(ROOT, "Tools", "chaos_fuzzer.py"))

    # 4. الفن والـ VFX والصوت (بدون ملفات .meta)
    sa = os.path.join(ROOT, "UnityGame", "Assets", "StreamingAssets")
    res = os.path.join(ROOT, "UnityGame", "Assets", "Resources")
    IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
    s["monsters_art"] = count_media(os.path.join(sa, "CardsArt", "Monsters"), IMG_EXTS)
    s["spells_art"] = count_media(os.path.join(sa, "CardsArt", "Spells"), IMG_EXTS)
    s["covenants_art"] = count_media(os.path.join(sa, "CardsArt", "Covenants"), IMG_EXTS)
    s["leaders_art"] = count_media(os.path.join(sa, "CardsArt", "Leaders"), IMG_EXTS)
    s["envs_videos"] = count_media(os.path.join(sa, "Environments", "Videos"), {".mp4", ".webm"})
    s["covenant_vfx_videos"] = count_media(os.path.join(sa, "VFX"), {".mp4", ".webm"})
    s["status_vfx_pngs"] = count_media(os.path.join(res, "StatusVFX"), {".png"})
    s["bgm_files"] = len([
        p for p in glob.glob(os.path.join(res, "Audio", "*bgm*.*"))
        if not p.lower().endswith(".meta")
    ])

    # فحص عدد أساليب Spell VFX المعتمدة
    s["spell_vfx_styles_done"] = 1  # Pyro معتمد حالياً
    spell_vfx_dir = os.path.join(res, "SpellVFX")
    if os.path.isdir(spell_vfx_dir):
        pngs = len([p for p in glob.glob(os.path.join(spell_vfx_dir, "**", "*.png"), recursive=True)])
        if pngs >= 40:
            s["spell_vfx_styles_done"] = 10

    # 5. كود الأنظمة الحقيقية في Unity C#
    s["has_deck_builder_ui"] = os.path.exists(os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "UI", "DeckBuilderUIManager.cs")) or grep_scripts(r"class\s+DeckBuilder")
    s["has_collection_ui"] = os.path.exists(os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "UI", "CollectionUIManager.cs")) or grep_scripts(r"class\s+CollectionUI")
    s["has_tutorial"] = grep_scripts(r"class\s+TutorialManager|InteractiveTutorial")
    s["has_campaign"] = grep_scripts(r"class\s+CampaignManager|CampaignMapUI")
    s["has_store_ui"] = grep_scripts(r"class\s+StoreUIManager|ShopManager|GemStore")
    s["has_network_pvp"] = grep_scripts(r"ClientWebSocket|WebSocketSharp|NetworkManager|AuthoritativeMatchClient")
    s["has_cloud_auth"] = grep_scripts(r"AuthManager|CloudSaveManager|GoogleSignIn")
    s["has_2v2_engine"] = grep_scripts(r"TagTeam2v2|FourPlayerBoard|Is2v2Mode")

    # 6. الترجمة
    langs_path = os.path.join(res, "Localization", "languages.json")
    lang_count = 0
    if os.path.exists(langs_path):
        try:
            with open(langs_path, "r", encoding="utf-8") as f:
                ld = json.load(f)
            lang_count = len(ld.get("languages", ld)) if isinstance(ld, (dict, list)) else 0
        except Exception:
            pass
    s["languages_count"] = lang_count

    # 7. البناء والأمان
    s["win_exe_exists"] = os.path.exists(os.path.join(ROOT, "Builds", "Game_Windows_Exe", "DeckOfVeils.exe"))
    s["android_apk_exists"] = os.path.exists(os.path.join(ROOT, "Builds", "Game_Android_Apk", "DeckOfVeils.apk"))
    s["android_aab_exists"] = len(glob.glob(os.path.join(ROOT, "Builds", "**", "*.aab"), recursive=True)) > 0
    s["stale_root_exe_cleaned"] = not os.path.exists(os.path.join(ROOT, "Game_Windows_Exe"))

    ps_path = os.path.join(ROOT, "UnityGame", "ProjectSettings", "ProjectSettings.asset")
    win_il2cpp = False
    if os.path.exists(ps_path):
        try:
            with open(ps_path, "r", encoding="utf-8", errors="ignore") as f:
                ps_txt = f.read()
            if re.search(r"Standalone:\s*1\b", ps_txt):
                win_il2cpp = True
        except Exception:
            pass
    s["win_il2cpp"] = win_il2cpp
    s["asset_encryption"] = grep_scripts(r"AssetCrypto|EncryptedAssetLoader|DecryptPak|ChaCha20|AesDecrypt")

    # 8. البنود الخارجية (فحص_خارجي.json)
    ext = {}
    if os.path.exists(EXTERNAL_PATH):
        try:
            with open(EXTERNAL_PATH, "r", encoding="utf-8") as f:
                ext = json.load(f)
        except Exception:
            ext = {}
    s["ext"] = ext
    return s


def build_tracks_from_scan(s: dict):
    ext = s["ext"]
    return [
        {
            "key": "t1",
            "title": "1️⃣ البطاقات والتوازن والذكاء",
            "color": "4",
            "gate": "g1",
            "tasks": [
                (s["total_cards"] >= 1500 and s["tier_mismatches"] == 0, f"قفل تساوي التاير والمانا ({s['total_cards']} بطاقة، أخطاء: {s['tier_mismatches']})", "آلي"),
                (s["approved_cards"] >= 470, f"مراجعة واعتماد كل التعاويذ (الحالي: {min(s['approved_cards'], 470)}/470)", "آلي"),
                (s["approved_cards"] >= 1500, f"مراجعة واعتماد كل الـ 1,500 بطاقة (الحالي: {s['approved_cards']}/1500)", "آلي"),
                (s["has_combo_scanner"], "بناء فاحص الحلقات اللانهائية وكومبو القتل الفوري", "آلي"),
                (s["has_chaos_fuzzer"], "تشغيل اختبار الفوضى لتطابق Python و Unity 100%", "آلي"),
                (s["v3_brains"] >= 12, f"تدريب وتصدير سلم الذكاء الاصطناعي ({s['v3_brains']} ملف)", "آلي"),
                (s["has_lookahead_v3"], "إضافة محرك التفكير للأمام (V3LookaheadEngine)", "آلي"),
            ],
        },
        {
            "key": "t2",
            "title": "2️⃣ الفن والمؤثرات والصوت",
            "color": "4",
            "gate": "g1",
            "tasks": [
                (s["monsters_art"] >= 1030 and s["spells_art"] >= 300, f"صور الوحوش ({s['monsters_art']}) والسحر ({s['spells_art']}) والعهود ({s['covenants_art']})", "آلي"),
                (s["leaders_art"] >= 80, f"إكمال صور القادة الـ 80 (الحالي: {s['leaders_art']}/80)", "آلي"),
                (s["envs_videos"] >= 30, f"فيديوهات البيئات الـ 30 الحية (الحالي: {s['envs_videos']})", "آلي"),
                (s["spell_vfx_styles_done"] >= 10, f"مؤثرات السحر للـ 10 أساليب (الحالي: {s['spell_vfx_styles_done']}/10)", "آلي"),
                (s["status_vfx_pngs"] >= 80, f"إكمال الـ 29 تأثير حالة (ملفات حالية: {s['status_vfx_pngs']})", "آلي"),
                (s["covenant_vfx_videos"] >= 20, f"فيديوهات دخول العهود في Unity (الحالي: {s['covenant_vfx_videos']}/20)", "آلي"),
                (s["bgm_files"] == 0, f"حسم قرار 0 موسيقى BGM (ملفات BGM حالية: {s['bgm_files']})", "آلي"),
            ],
        },
        {
            "key": "t3",
            "title": "3️⃣ الواجهة وباني المجموعات",
            "color": "3",
            "gate": "g2",
            "tasks": [
                (s["has_collection_ui"], "بناء شاشة تصفح الـ 1,500 بطاقة (Collection UI)", "آلي"),
                (s["has_deck_builder_ui"], "بناء باني المجموعات (Deck Builder: 40 بطاقة / نسختين)", "آلي"),
                (s["has_tutorial"], "بناء درس تعليمي تفاعلي (3 دقائق) + مجموعة بداية مجانية", "آلي"),
                (s["has_campaign"], "بناء خريطة حملات القادة الـ 80 بسلم الـ 6 مستويات", "آلي"),
            ],
        },
        {
            "key": "t4",
            "title": "4️⃣ الاقتصاد العادل والمتجر",
            "color": "2",
            "gate": "g2",
            "tasks": [
                (s["has_store_ui"], "بناء شاشة المتجر (جواهر + شراء مباشر + صناديق + سكينات)", "آلي"),
                (s["has_store_ui"] and s["has_cloud_auth"], "حماية النسخة الثالثة + عداد الحظ (Pity) + التحقق بالسيرفر", "آلي"),
                (bool(ext.get("payment_gateway_live")), "ربط بوابات الدفع (ويب/كمبيوتر + Google Play Billing)", "خارجي"),
            ],
        },
        {
            "key": "t5",
            "title": "5️⃣ الأونلاين (1 ضد 1) و (2 ضد 2)",
            "color": "1",
            "gate": "g3",
            "tasks": [
                (s["has_network_pvp"], "بناء السيرفر المرجعي 1 ضد 1 (إخفاء اليد والـ A/B)", "آلي"),
                (s["has_cloud_auth"], "حسابات اللاعبين (ضيف + Google/بريد) والحفظ السحابي", "آلي"),
                (s["has_network_pvp"] and s["has_cloud_auth"], "المطابقة الودية + المصنفة (Ranked) + غرف الأصدقاء", "آلي"),
                (s["has_2v2_engine"], "توسيع المحرك والساحة والسيرفر لدعم طور (2 ضد 2)", "آلي"),
            ],
        },
        {
            "key": "t6",
            "title": "6️⃣ المنصات والترجمة والأمان",
            "color": "5",
            "gate": "g3",
            "tasks": [
                (s["languages_count"] >= 2, f"محرك الترجمة + العربية والإنجليزية (اللغات: {s['languages_count']})", "آلي"),
                (s["languages_count"] >= 8, f"إضافة اللغات العالمية الكبرى (الحالي: {s['languages_count']}/8)", "آلي"),
                (s["win_exe_exists"] and s["android_apk_exists"], "بناء عامِل للويندوز (.exe) والأندرويد (.apk)", "آلي"),
                (s["stale_root_exe_cleaned"], "تنظيف مجلد الويندوز القديم غير المكتمل في الجذر", "آلي"),
                (s["win_il2cpp"], "تحويل بناء الويندوز من Mono إلى IL2CPP", "آلي"),
                (s["asset_encryption"], "تشفير صور البطاقات وفيديوهات البيئات بالذاكرة", "آلي"),
            ],
        },
        {
            "key": "t7",
            "title": "7️⃣ جوجل بلاي والموقع والانتشار",
            "color": "6",
            "gate": "g4",
            "tasks": [
                (s["android_aab_exists"], "تجهيز حزمة Google Play الموقّعة (.aab)", "آلي"),
                (bool(ext.get("google_play_console_ready")), "تجهيز صفحة جوجل بلاي + سياسة الخصوصية + لقطات الشاشة", "خارجي"),
                (bool(ext.get("google_play_closed_test_passed")), "اجتياز الاختبار المغلق لجوجل بلاي (12 مختبراً / 14 يوماً)", "خارجي"),
                (bool(ext.get("domain_deckofveils_registered")) and bool(ext.get("website_live")), "حجز deckofveils.com + إطلاق الموقع الرسمي وصفحة التحميل", "خارجي"),
                (bool(ext.get("delta_launcher_live")), "إطلاق برنامج التحديث التلقائي للويندوز (Delta Launcher)", "خارجي"),
                (bool(ext.get("facebook_page_ready")), "إنشاء وتجهيز صفحة فيسبوك الرسمية ومحتوى الإطلاق", "خارجي"),
                (bool(ext.get("youtube_channel_and_trailer_ready")), "إنشاء قناة يوتيوب + رفع العرض الدعائي وفيديوهات اللعب", "خارجي"),
                (bool(ext.get("discord_community_ready")), "تجهيز سيرفر Discord للمجتمع والبطولات والدعم", "خارجي"),
                (bool(ext.get("google_play_published")) and bool(ext.get("official_launch_v1")), "الرفع الرسمي على جوجل بلاي والموقع وإطلاق v1.0", "خارجي"),
            ],
        },
    ]


GATES = [
    ("g1", "🛡️ بوابة 1: اكتمال الأساس والمحتوى", ["t1", "t2"]),
    ("g2", "🎮 بوابة 2: تجربة اللاعب والمتجر", ["t3", "t4"]),
    ("g3", "🌐 بوابة 3: الأونلاين والأمان والمنصات", ["t5", "t6"]),
    ("g4", "📣 بوابة 4: النشر وجوجل بلاي والتسويق", ["t7"]),
]


def hex_id(n: int) -> str:
    return f"{n:016x}"


def make_bar(pct: int, width: int = 28) -> str:
    filled = round((pct / 100.0) * width)
    return "█" * filled + "░" * (width - filled)


def build_bottom_up_canvas(tracks):
    """
    يبني الشبكة من تحت لفوق (Bottom-Up):
    - أسفل (Y كبير): جذور المسارات الـ 7 -> تصعد منها مربعات المهام المستقلة للأعلى.
    - وسط أعلى: بوابات التحقق الـ 4 (تجمع المسارات).
    - القمة (أعلى شيء): عقدة واحدة (🏆 جاهزية الإطلاق + شريط التقدم الواحد الموحّد).
    """
    nodes = []
    edges = []
    edge_seq = 1

    def add_edge(src, dst, label=None):
        nonlocal edge_seq
        e = {
            "id": hex_id(0xE100000000000000 + edge_seq),
            "fromNode": src,
            "fromSide": "top",
            "toNode": dst,
            "toSide": "bottom",
        }
        if label:
            e["label"] = label
        edges.append(e)
        edge_seq += 1

    COL_W = 360
    COL_GAP = 70
    COL_STEP = COL_W + COL_GAP  # 430px per track column
    TASK_H = 105
    TASK_GAP_Y = 38
    TASK_STEP_Y = TASK_H + TASK_GAP_Y  # 143px climbing upward

    max_tasks = max(len(t["tasks"]) for t in tracks)
    BASE_Y = max_tasks * TASK_STEP_Y + 260  # bottom baseline for track roots
    GATE_Y = -20
    PEAK_Y = -560

    group_nodes = []
    content_nodes = []

    # Arrange 7 tracks Right-to-Left along X so Arabic reads naturally
    total_tracks = len(tracks)
    track_x = {}
    track_top_task_id = {}

    total_done = 0
    total_all = 0
    track_summary = []

    for idx, t in enumerate(tracks):
        tkey = t["key"]
        # Rightmost = track 0, Leftmost = track 6
        x = (total_tracks - 1 - idx) * COL_STEP
        track_x[tkey] = x

        t_done = sum(1 for done, _, _ in t["tasks"] if done)
        t_all = len(t["tasks"])
        total_done += t_done
        total_all += t_all
        track_summary.append((t["title"], t_done, t_all))

        # Group box wrapping this vertical column
        col_top_y = BASE_Y - (t_all * TASK_STEP_Y) - 65
        col_bot_y = BASE_Y + 135
        group_nodes.append(
            {
                "id": hex_id(0x1000000000000000 + idx + 1),
                "type": "group",
                "x": x - 25,
                "y": col_top_y,
                "width": COL_W + 50,
                "height": col_bot_y - col_top_y,
                "label": t["title"],
                "color": t["color"],
            }
        )

        # Root Node at Bottom
        root_id = hex_id(0x2000000000000000 + idx + 1)
        content_nodes.append(
            {
                "id": root_id,
                "type": "text",
                "x": x,
                "y": BASE_Y,
                "width": COL_W,
                "height": 100,
                "color": t["color"],
                "text": f"### {t['title']}\nنقطة البداية ({t_done} من {t_all} منجز)",
            }
        )

        # Climb upward task by task (each task in its own independent box)
        prev_id = root_id
        for ki, (done, label, src_type) in enumerate(t["tasks"]):
            tid = hex_id(0x3000000000000000 + (idx + 1) * 100 + (ki + 1))
            ty = BASE_Y - (ki + 1) * TASK_STEP_Y
            mark = "x" if done else " "
            badge = "🔍" if src_type == "آلي" else "🌍"
            content_nodes.append(
                {
                    "id": tid,
                    "type": "text",
                    "x": x,
                    "y": ty,
                    "width": COL_W,
                    "height": TASK_H,
                    "color": "4" if done else t["color"],
                    "text": f"- [{mark}] {label}\n`{badge} {src_type}`",
                }
            )
            add_edge(prev_id, tid)
            prev_id = tid

        track_top_task_id[tkey] = prev_id

    # 4 Milestone Gates above the columns
    gate_ids = {}
    for gi, (gkey, gtitle, tkeys) in enumerate(GATES):
        gid = hex_id(0x4000000000000000 + gi + 1)
        gate_ids[gkey] = gid
        gx = sum(track_x[tk] for tk in tkeys) // len(tkeys)
        gd = sum(sum(1 for d, _, _ in t["tasks"] if d) for t in tracks if t["key"] in tkeys)
        gt = sum(len(t["tasks"]) for t in tracks if t["key"] in tkeys)
        gp = int(round((gd / gt) * 100)) if gt else 0
        content_nodes.append(
            {
                "id": gid,
                "type": "text",
                "x": gx,
                "y": GATE_Y,
                "width": COL_W,
                "height": 120,
                "color": "4" if gp == 100 else ("3" if gp >= 45 else "1"),
                "text": f"### {gtitle}\nمنجز: **{gd} / {gt}** ({gp}%)",
            }
        )
        for tk in tkeys:
            add_edge(track_top_task_id[tk], gid)

    # ONE Peak Node at the Very Top with ONE Unified Progress Bar
    overall_pct = int(round((total_done / total_all) * 100)) if total_all else 0
    center_x = ((total_tracks - 1) * COL_STEP) // 2 - 420
    peak_id = hex_id(0x9000000000000001)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    content_nodes.append(
        {
            "id": peak_id,
            "type": "text",
            "x": center_x,
            "y": PEAK_Y,
            "width": 1200,
            "height": 390,
            "color": "4" if overall_pct == 100 else "6",
            "text": (
                "# 🏆 قمة جاهزية الإطلاق والنشر الكامل — Deck of Veils\n\n"
                f'<progress value="{overall_pct}" max="100" style="width:100%; height:28px;"></progress>\n\n'
                f"## مستوى التقدم الفعلي: `{make_bar(overall_pct, 32)}` **{overall_pct}%** ({total_done} من {total_all} مهمة محققة)\n\n"
                f"> 🔍 **آخر فحص فعلي من ملفات المشروع:** `{now_str}`  \n"
                "> **آلية التحقق:** المهام الموسومة بـ `🔍 آلي` تُفحص تلقائياً من الكود والصور وملفات Unity بدون تدخل يدوي؛ "
                "والمهام الموسومة بـ `🌍 خارجي` (جوجل بلاي، الموقع، فيسبوك، يوتيوب) تُحدّث من ملف `فحص_خارجي.json` عند تنفيذها."
            ),
        }
    )
    for gkey, _, _ in GATES:
        add_edge(gate_ids[gkey], peak_id, label="نحو الإطلاق")

    nodes = group_nodes + content_nodes
    return {"nodes": nodes, "edges": edges}, total_done, total_all, overall_pct, track_summary


def write_audit_report(s, total_done, total_all, overall_pct, track_summary):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = "\n".join(
        f"| {title} | {d} / {t} | **{int(round((d/t)*100))}%** |"
        for title, d, t in track_summary
    )
    report = f"""# 🔍 تقرير المراقبة التلقائي (فحص فعلي من القرص)

> **تاريخ الفحص:** `{now_str}`  
> **التقدم الحقيقي المحقق:** **{overall_pct}%** (`{total_done}` من `{total_all}` مهمة)

## ملخص المسارات الـ 7
| المسار | المهام المحققة | النسبة |
|---|---:|---:|
{rows}

## أرقام الفحص المباشر من ملفات المشروع
- البطاقات المعتمدة يدوياً (`tuning_progress.json`): **`{s['approved_cards']} / 1500`**
- أخطاء `Tier == Mana`: **`{s['tier_mismatches']}`**
- صور الوحوش / السحر / العهود / القادة: **`{s['monsters_art']}` / `{s['spells_art']}` / `{s['covenants_art']}` / `{s['leaders_art']}/80`**
- فيديوهات البيئات / فيديوهات العهود في Unity: **`{s['envs_videos']}` / `{s['covenant_vfx_videos']}`**
- ملفات `BGM` المتبقية: **`{s['bgm_files']}`**
- وجود `DeckBuilder` / `Collection` / `Tutorial` / `Campaign` / `Store`: **`{s['has_deck_builder_ui']}` / `{s['has_collection_ui']}` / `{s['has_tutorial']}` / `{s['has_campaign']}` / `{s['has_store_ui']}`**
- وجود كود `Online PvP` / `Cloud Auth` / `2v2`: **`{s['has_network_pvp']}` / `{s['has_cloud_auth']}` / `{s['has_2v2_engine']}`**
- Windows `IL2CPP` / تشفير الأصول / حزمة `.aab`: **`{s['win_il2cpp']}` / `{s['asset_encryption']}` / `{s['android_aab_exists']}`**
"""
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)


def sync_and_open_in_obsidian(open_now: bool):
    """ينسخ الكانفاس للـ Vault النشط في Obsidian ويفتحه مباشرة بالـ URI الصحيح."""
    appdata = os.environ.get("APPDATA", "")
    obs_cfg = os.path.join(appdata, "obsidian", "obsidian.json")
    vault_path = None
    if os.path.exists(obs_cfg):
        try:
            with open(obs_cfg, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            vaults = cfg.get("vaults", {})
            # يفضل الـ Vault المفتوح حالياً أو الأحدث
            open_v = [v for v in vaults.values() if v.get("open")]
            chosen = open_v[0] if open_v else (max(vaults.values(), key=lambda x: x.get("ts", 0)) if vaults else None)
            if chosen and os.path.isdir(chosen.get("path", "")):
                vault_path = chosen["path"]
        except Exception:
            vault_path = None

    if vault_path:
        target_name = "شبكة_إطلاق_Deck_of_Veils.canvas"
        target_file = os.path.join(vault_path, target_name)
        shutil.copy2(CANVAS_PATH, target_file)
        if open_now:
            vault_name = os.path.basename(vault_path)
            uri = (
                "obsidian://open?vault="
                + urllib.parse.quote(vault_name)
                + "&file="
                + urllib.parse.quote(target_name)
            )
            os.startfile(uri)
            print("تم فتح الشبكة داخل Obsidian Vault:", vault_name)
    elif open_now:
        os.startfile(CANVAS_PATH)


def main():
    scan = scan_real_project()
    tracks = build_tracks_from_scan(scan)
    canvas, done, total, pct, summary = build_bottom_up_canvas(tracks)

    # التحقق من سلامة كل الأسهم
    ids = {n["id"] for n in canvas["nodes"]}
    for e in canvas["edges"]:
        assert e["fromNode"] in ids and e["toNode"] in ids

    with open(CANVAS_PATH, "w", encoding="utf-8") as f:
        json.dump(canvas, f, ensure_ascii=False, indent=2)

    write_audit_report(scan, done, total, pct, summary)
    print(f"اكتمل الفحص الفعلي وبناء الشبكة (من تحت لفوق): {done}/{total} ({pct}%) | العقد: {len(canvas['nodes'])} | الأسهم: {len(canvas['edges'])}")
    sync_and_open_in_obsidian("--open" in sys.argv)


if __name__ == "__main__":
    main()
