# -*- coding: utf-8 -*-
"""
المراقب الشامل لمشروع Deck of Veils (فحص دقيق ومباشر من القرص بدون مجاملة)
+ مولّد شبكة Obsidian التفصيلية من تحت لفوق (Bottom-Up) مع شريط تقدم واحد موحّد في القمة.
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
HUB_PATH = os.path.join(ROOT, "Docs", "PROJECT_COMMAND_HUB.md")


def count_real_files(folder: str, exts=None, recursive=False) -> int:
    if not os.path.isdir(folder):
        return 0
    total = 0
    if recursive:
        for _, _, fs in os.walk(folder):
            for fn in fs:
                if fn.endswith(".meta"):
                    continue
                if exts and os.path.splitext(fn)[1].lower() not in exts:
                    continue
                total += 1
    else:
        for fn in os.listdir(folder):
            full = os.path.join(folder, fn)
            if not os.path.isfile(full) or fn.endswith(".meta"):
                continue
            if exts and os.path.splitext(fn)[1].lower() not in exts:
                continue
            total += 1
    return total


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
    s = {}
    sa = os.path.join(ROOT, "UnityGame", "Assets", "StreamingAssets")
    res = os.path.join(ROOT, "UnityGame", "Assets", "Resources")
    IMG = {".jpg", ".jpeg", ".png", ".webp"}
    VID = {".mp4", ".webm"}
    AUD = {".wav", ".ogg", ".mp3"}

    # 1. مراجعة البطاقات اليدوية
    tp_path = os.path.join(ROOT, "Docs", "tuning_progress.json")
    approved_ids = []
    if os.path.exists(tp_path):
        try:
            with open(tp_path, "r", encoding="utf-8") as f:
                tp = json.load(f)
            approved_ids = tp.get("approved_ids") or tp.get("approved") or []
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

    # 3. الذكاء الاصطناعي وأدوات التحقق
    s["v3_brains"] = count_real_files(os.path.join(res, "V3Brains"), {".bytes"})
    s["has_lookahead_v3"] = os.path.exists(os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "V3LookaheadEngine.cs"))
    s["has_combo_scanner"] = len(glob.glob(os.path.join(ROOT, "Arena_Lab_V2", "**", "*combo*scanner*.py"), recursive=True)) > 0 or os.path.exists(os.path.join(ROOT, "Tools", "static_combo_scanner.py"))
    s["has_chaos_fuzzer"] = len(glob.glob(os.path.join(ROOT, "Arena_Lab_V2", "**", "*fuzzer*.py"), recursive=True)) > 0 or os.path.exists(os.path.join(ROOT, "Tools", "chaos_fuzzer.py"))

    # 4. الفن والـ VFX والصوت (المسارات الحقيقية الدقيقة)
    s["monsters_art"] = count_real_files(os.path.join(sa, "CardsArt", "Monsters"), IMG)
    m_dir = os.path.join(sa, "CardsArt", "Monsters")
    s2_cnt = s3_cnt = 0
    if os.path.isdir(m_dir):
        for fn in os.listdir(m_dir):
            fl = fn.lower()
            if fl.endswith(".meta"):
                continue
            if "_s2" in fl or "stage2" in fl or "_evo2" in fl:
                s2_cnt += 1
            elif "_s3" in fl or "stage3" in fl or "_evo3" in fl:
                s3_cnt += 1
    s["evo_s2_s3_art"] = s2_cnt + s3_cnt
    s["spells_art"] = count_real_files(os.path.join(sa, "CardsArt", "Spells"), IMG)
    s["covenants_art"] = count_real_files(os.path.join(sa, "CardsArt", "Covenants"), IMG)
    s["leaders_art"] = count_real_files(os.path.join(sa, "CardsArt", "Leaders"), IMG)
    s["envs_img"] = count_real_files(os.path.join(sa, "Environments"), IMG)
    s["envs_vid"] = count_real_files(os.path.join(sa, "Environments", "Videos"), VID)
    s["covenant_vfx_vid"] = count_real_files(os.path.join(sa, "VFX"), VID)
    s["status_vfx_pngs"] = count_real_files(os.path.join(res, "StatusVFX"), {".png"})
    s["env_audio_files"] = count_real_files(os.path.join(sa, "Audio", "Environments"), AUD)
    s["bgm_files"] = count_real_files(os.path.join(res, "Audio", "BGM"), AUD)
    s["sfx_files"] = count_real_files(os.path.join(res, "Audio", "SFX"), AUD, recursive=True)
    s["replays_files"] = count_real_files(os.path.join(sa, "Replays"))

    # 5. فحص أنظمة Unity C# الفعلية
    s["has_collection_ui"] = grep_scripts(r"class\s+CollectionUIManager|class\s+CollectionScreen")
    s["has_deck_builder_ui"] = grep_scripts(r"class\s+DeckBuilderUIManager|class\s+DeckBuilderScreen")
    s["has_profile_ui"] = grep_scripts(r"class\s+ProfileUIManager|class\s+PlayerProfileUI")
    s["has_victory_mvp_ui"] = grep_scripts(r"MvpCard|ShowMatchRewards|VictoryRewardsPanel")
    s["has_devlab_release_guard"] = grep_scripts(r"#if\s+UNITY_EDITOR\s*\|\|\s*DEVELOPMENT_BUILD[\s\S]{0,400}DEV\s*LAB")
    s["has_tutorial"] = grep_scripts(r"class\s+TutorialManager|class\s+InteractiveTutorial")
    s["has_campaign"] = grep_scripts(r"class\s+CampaignManager|class\s+CampaignMapUI")
    s["has_bot_league"] = grep_scripts(r"class\s+BotLeagueManager")
    s["has_quests"] = grep_scripts(r"class\s+QuestManager|DailyQuest")
    s["has_store_ui"] = grep_scripts(r"class\s+StoreUIManager|class\s+ShopManager|class\s+GemStore")
    s["has_pity_and_dupes"] = grep_scripts(r"DuplicateToGems|ConvertDuplicateToGems") and grep_scripts(r"PityCounter|pity")
    s["has_network_pvp"] = grep_scripts(r"ClientWebSocket|WebSocketSharp|AuthoritativeMatchClient")
    s["has_cloud_auth"] = grep_scripts(r"class\s+AuthManager|class\s+CloudSaveManager")
    s["has_ranked_friends"] = grep_scripts(r"PrivateRoomCode|RankedMatchmaking|EloRating")
    s["has_account_delete"] = grep_scripts(r"DeleteAccount|RequestAccountDeletion")
    s["has_crash_telemetry"] = grep_scripts(r"Crashlytics|TelemetryManager|AnalyticsService")
    s["has_accessibility"] = grep_scripts(r"ReducedMotion|reducedMotion")
    s["has_concede_btn"] = grep_scripts(r"Concede|Surrender|ForfeitMatch")
    s["has_battle_action_log"] = grep_scripts(r"ActionLog|BattleLog|MatchHistoryLog|TurnLog")
    s["has_force_update_maint"] = grep_scripts(r"ForceUpdate|MaintenanceMode|InGameMail|InboxManager")
    s["has_receipt_validation"] = grep_scripts(r"ValidateReceipt|VerifyPurchaseToken|PurchaseVerification")
    s["has_anti_roping"] = grep_scripts(r"AntiRoping|AfkForfeit|ShortenTurnTimer")
    s["has_pad_or_cdn_assets"] = grep_scripts(r"PlayAssetDelivery|Addressables|RemoteAssetDownloader|CdnAssetLoader")
    s["has_2v2_soon_btn"] = grep_scripts(r"2\s*v\s*2.*SOON|2\s*ضد\s*2.*قريباً|BtnMode2v2")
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

    # 7. إعدادات البناء والأمان
    eb_path = os.path.join(ROOT, "UnityGame", "ProjectSettings", "EditorBuildSettings.asset")
    scene_registered = False
    if os.path.exists(eb_path):
        try:
            with open(eb_path, "r", encoding="utf-8", errors="ignore") as f:
                scene_registered = "MainBattleScene.unity" in f.read()
        except Exception:
            pass
    s["scene_registered"] = scene_registered

    ps_path = os.path.join(ROOT, "UnityGame", "ProjectSettings", "ProjectSettings.asset")
    win_il2cpp = False
    pkg_id_clean = False
    target_sdk_val = 0
    keystore_ready = False
    if os.path.exists(ps_path):
        try:
            with open(ps_path, "r", encoding="utf-8", errors="ignore") as f:
                pst = f.read()
            win_il2cpp = bool(re.search(r"Standalone:\s*1\b", pst))
            m_pkg = re.search(r"Android:\s*([A-Za-z0-9_.]+)", pst)
            if m_pkg:
                pkg_val = m_pkg.group(1)
                pkg_id_clean = ("monstercardgame" not in pkg_val.lower()) and ("deckofveils" in pkg_val.lower())
            m_sdk = re.search(r"AndroidTargetSdkVersion:\s*(\d+)", pst)
            if m_sdk:
                target_sdk_val = int(m_sdk.group(1))
            keystore_ready = bool(re.search(r"AndroidUseCustomKeystore:\s*1\b", pst)) and bool(
                re.search(r"androidKeystoreName:\s*\S+", pst)
            )
            app_icon_set = len(re.findall(r"m_Texture:\s*\{fileID:\s*[1-9]\d*", pst)) > 0
        except Exception:
            app_icon_set = False
    else:
        app_icon_set = False
    s["win_il2cpp"] = win_il2cpp
    s["pkg_id_clean"] = pkg_id_clean
    s["android_target_sdk"] = target_sdk_val
    s["android_sdk_ok"] = (target_sdk_val == 0) or (target_sdk_val >= 35)
    s["keystore_ready"] = keystore_ready
    s["app_icon_set"] = app_icon_set
    s["no_hardcoded_dev_paths"] = not grep_scripts(r"D:\\\\deck game|D:/deck game|D:\\deck game")

    bat_ok = True
    for bat in ("Build_Game.bat", "Play_Game.bat", "Play_Mobile_Preview.bat"):
        bp = os.path.join(ROOT, bat)
        if os.path.exists(bp):
            try:
                with open(bp, "r", encoding="utf-8", errors="ignore") as bf:
                    bt = bf.read()
                if "MonsterCardGame.exe" in bt or ("Game_Windows_Exe" in bt and "Builds" not in bt):
                    bat_ok = False
            except OSError:
                pass
    s["bat_scripts_clean"] = bat_ok

    # حجم الأصول الخام (StreamingAssets + Resources)
    raw_bytes = 0
    for base_dir in (sa, res):
        if os.path.isdir(base_dir):
            for r_dir, _, fs in os.walk(base_dir):
                for fn in fs:
                    if not fn.endswith(".meta"):
                        try:
                            raw_bytes += os.path.getsize(os.path.join(r_dir, fn))
                        except OSError:
                            pass
    s["raw_assets_mb"] = int(round(raw_bytes / (1024 * 1024)))
    s["asset_encryption"] = grep_scripts(r"AssetCrypto|EncryptedAssetLoader|DecryptPak|ChaCha20|AesDecrypt")
    s["win_exe_exists"] = os.path.exists(os.path.join(ROOT, "Builds", "Game_Windows_Exe", "DeckOfVeils.exe"))
    s["android_apk_exists"] = os.path.exists(os.path.join(ROOT, "Builds", "Game_Android_Apk", "DeckOfVeils.apk"))
    s["android_aab_exists"] = len(glob.glob(os.path.join(ROOT, "Builds", "**", "*.aab"), recursive=True)) > 0
    s["stale_root_exe_cleaned"] = not os.path.exists(os.path.join(ROOT, "Game_Windows_Exe"))

    # 8. البنود الخارجية
    ext = {}
    if os.path.exists(EXTERNAL_PATH):
        try:
            with open(EXTERNAL_PATH, "r", encoding="utf-8") as f:
                ext = json.load(f)
        except Exception:
            ext = {}
    s["ext"] = ext
    return s


def build_tracks(s: dict):
    ext = s["ext"]
    return [
        {
            "key": "t1",
            "title": "1️⃣ البطاقات والتوازن والذكاء",
            "color": "4",
            "gate": "g1",
            "tasks": [
                (s["total_cards"] >= 1500 and s["tier_mismatches"] == 0, f"قفل قانون تساوي التاير والمانا ({s['total_cards']} بطاقة، أخطاء: {s['tier_mismatches']})", "آلي"),
                (s["approved_cards"] >= 470, f"اعتماد كل البيئات والقادة والعهود والـ 300 سحر ({min(s['approved_cards'], 470)}/470)", "آلي"),
                (s["approved_cards"] >= 950, f"مراجعة نصف الوحوش والحواجز ({s['approved_cards']}/950)", "آلي"),
                (s["approved_cards"] >= 1500, f"إغلاق مراجعة كل الـ 1,500 بطاقة ({s['approved_cards']}/1500)", "آلي"),
                (bool(ext.get("final_league_balance_pass_done")), "جولة التوازن النهائية بالدوري المزدوج (32 مقيد + 20 حر)", "يدوي"),
                (s["has_combo_scanner"], "بناء فاحص الحلقات اللانهائية وكومبو القتل الفوري", "آلي"),
                (s["has_chaos_fuzzer"], "تشغيل اختبار الفوضى لتطابق Python و Unity 100%", "آلي"),
                (s["v3_brains"] >= 12, f"تصدير سلم الذكاء الاصطناعي ({s['v3_brains']} ملف V3B1)", "آلي"),
                (bool(ext.get("ai_stage6_mastery_95_done")), "رفع إتقان الذكاء للبطاقات النهائية (Stage-6 ≥ 95%)", "يدوي"),
                (s["has_lookahead_v3"], "إضافة محرك التفكير للأمام (V3LookaheadEngine)", "آلي"),
                (bool(ext.get("dead_code_cleanup_done")), "تنظيف الكود الميت وتصدير قاعدة البطاقات النهائية", "يدوي"),
            ],
        },
        {
            "key": "t2",
            "title": "2️⃣ الفن والـ VFX والصوتيات",
            "color": "4",
            "gate": "g1",
            "tasks": [
                (s["monsters_art"] >= 1030 and s["covenants_art"] >= 80, f"صور الوحوش ({s['monsters_art']}) والعهود ({s['covenants_art']}) والبيئات ({s['envs_img']})", "آلي"),
                (s["evo_s2_s3_art"] >= 160, f"إكمال صور التطور S2 و S3 للـ 80 وحشاً متطوراً (الحالي: {s['evo_s2_s3_art']}/160)", "آلي"),
                (s["spells_art"] >= 300, f"إكمال/استرجاع صور الـ 300 سحر في StreamingAssets (الحالي: {s['spells_art']}/300)", "آلي"),
                (s["leaders_art"] >= 80, f"إكمال صور القادة الـ 80 (الحالي: {s['leaders_art']}/80)", "آلي"),
                (s["envs_vid"] >= 30, f"فيديوهات البيئات الـ 30 الحية (الحالي: {s['envs_vid']})", "آلي"),
                (bool(ext.get("logo_cardback_rankbadges_done")), "تصميم اللوجو النهائي + ظهر البطاقة + شارات الرتب", "يدوي"),
                (bool(ext.get("campaign_art_and_talismans_done")), "صور فصول الحملات وأيقونات تمائم القادة (Talismans)", "يدوي"),
                (bool(ext.get("spell_vfx_all_10_styles_done")), "إكمال الـ 9 أساليب المتبقية لمؤثرات السحر (36 صورة)", "يدوي"),
                (bool(ext.get("status_vfx_all_29_done")), f"إكمال الـ 19 تأثير حالة المتبقية (ملفات حالية: {s['status_vfx_pngs']})", "يدوي"),
                (s["covenant_vfx_vid"] >= 20, f"فيديوهات دخول أهم 20 عهداً في Unity (الحالي: {s['covenant_vfx_vid']}/20)", "آلي"),
                (s["env_audio_files"] >= 30, f"إكمال أصوات البيئات الـ 30 (الحالي: {s['env_audio_files']}/30)", "آلي"),
                (s["bgm_files"] == 0, f"حسم قرار 0 موسيقى BGM (ملفات BGM حالية: {s['bgm_files']})", "آلي"),
                (bool(ext.get("battle_voice_callouts_done")), f"نداءات المعارك والتطور والفخاخ (SFX حالي: {s['sfx_files']})", "يدوي"),
            ],
        },
        {
            "key": "t3",
            "title": "3️⃣ الواجهة وباني المجموعات والـ UX",
            "color": "3",
            "gate": "g2",
            "tasks": [
                (s["has_collection_ui"], "بناء شاشة المجموعة (1,500 بطاقة + فلاتر وبحث فوري)", "آلي"),
                (s["has_deck_builder_ui"], "بناء باني المجموعات (40 بطاقة / نسختين / منحنى مانا / كود)", "آلي"),
                (s["has_profile_ui"], "بناء شاشة الملف الشخصي (الإحصائيات + الرتب + الإعادات)", "آلي"),
                (s["has_victory_mvp_ui"], "شاشة الفوز والهزيمة (الجواهر + التقدم + بطاقة MVP)", "آلي"),
                (s["has_concede_btn"] and s["has_battle_action_log"], "إضافة زر الاستسلام (Concede) + سجل أحداث المعركة الجانبي (Action Log)", "آلي"),
                (s["has_2v2_soon_btn"], "وضع زر (2 ضد 2 — قريباً SOON) في القائمة الرئيسية", "آلي"),
                (s["has_devlab_release_guard"], "إخفاء أدوات التطوير (DEV LAB) تلقائياً في نسخة الإطلاق", "آلي"),
                (bool(ext.get("mobile_ux_and_rtl_qa_done")), "اختبار القراءة واللمس والعربية على الموبايل 20:9", "يدوي"),
                (s["has_accessibility"], "إضافة خيارات إمكانية الوصول (تقليل الحركة وتكبير الخط)", "آلي"),
            ],
        },
        {
            "key": "t4",
            "title": "4️⃣ التعليم والحملات والاحتفاظ",
            "color": "3",
            "gate": "g2",
            "tasks": [
                (bool(ext.get("starter_core_decks_150_200_done")), "تصميم مجموعات البداية المجانية (150–200 بطاقة متوازنة)", "يدوي"),
                (s["has_tutorial"], "بناء درس تعليمي تفاعلي (3 دقائق: التضحية/6 خانات/تطور/عهد/A-B)", "آلي"),
                (s["has_campaign"], "بناء خريطة حملات القادة والعناصر بتدرج الـ 6 رتب", "آلي"),
                (s["has_bot_league"], "تفعيل دوري الروبوتات (Bot League) وطور المسودة", "آلي"),
                (s["has_quests"], "نظام المهام اليومية والأسبوعية (محرك رجوع اللاعبين)", "آلي"),
                (s["replays_files"] >= 1, f"تجهيز الإعادات المميزة ونظام مشاهدة الإعادات (حالي: {s['replays_files']})", "آلي"),
            ],
        },
        {
            "key": "t5",
            "title": "5️⃣ الاقتصاد العادل والمتجر (0% P2W)",
            "color": "2",
            "gate": "g2",
            "tasks": [
                (bool(ext.get("economy_pricing_sheet_locked")), "جدول أسعار الجواهر (شراء مباشر لكل بطاقة + صناديق أوفر)", "يدوي"),
                (s["has_pity_and_dupes"], "حماية النسخة الثالثة (تحويل لجواهر) + عداد الحظ (Pity Timer)", "آلي"),
                (bool(ext.get("cosmetics_catalog_ready")), "كتالوج السكينات (2.5D متحركة + ساحات حية + ظهور + ثيمات)", "يدوي"),
                (s["has_store_ui"], "بناء شاشة المتجر في Unity بأنيميشن فتح صناديق ممتع", "آلي"),
                (bool(ext.get("payment_gateway_live")), "ربط بوابات الدفع (ويب/كمبيوتر + Google Play Billing)", "خارجي"),
                (s["has_receipt_validation"], "التحقق من إيصالات الشراء على السيرفر (منع تزوير الشراء/الاسترداد)", "آلي"),
            ],
        },
        {
            "key": "t6",
            "title": "6️⃣ السيرفر التنافسي (1 ضد 1) والحسابات",
            "color": "1",
            "gate": "g3",
            "tasks": [
                (s["has_network_pvp"], "بناء السيرفر المرجعي 1 ضد 1 (عزل اليد والـ A/B لمنع الغش)", "آلي"),
                (s["has_cloud_auth"], "نظام الحسابات (ضيف فوري + ربط Google/بريد) والحفظ السحابي", "آلي"),
                (s["has_ranked_friends"], "المطابقة الودية + المصنفة (Ranked + مواسم) + غرف الأصدقاء", "آلي"),
                (s["has_network_pvp"] and s["has_cloud_auth"], "مؤقت الدور + مهلة إعادة الاتصال (60ث) + تحقق الجواهر بالسيرفر", "آلي"),
                (s["has_anti_roping"], "مكافحة تعمد إضاعة الوقت (Anti-Roping / AFK Auto-Forfeit)", "آلي"),
                (s["has_force_update_maint"], "بوابة التحديث الإجباري + وضع الصيانة + صندوق الرسائل (Inbox)", "آلي"),
                (bool(ext.get("admin_liveops_panel_ready")), "لوحة إدارة حية (حظر غشاشين + تعويض جواهر + تفعيل الصيانة)", "خارجي"),
                (bool(ext.get("crossplay_and_crossprogression_qa_done")), "اختبار اللعب والتقدم المشترك بين الكمبيوتر والأندرويد (Cross-Play)", "يدوي"),
                (bool(ext.get("server_load_test_1000_done")), "اختبار ضغط 500–1,000 لاعب متزامن بتكلفة تشغيل منخفضة", "خارجي"),
            ],
        },
        {
            "key": "t7",
            "title": "7️⃣ المنصات والترجمة والأمان والامتثال",
            "color": "5",
            "gate": "g3",
            "tasks": [
                (s["languages_count"] >= 2, f"محرك الترجمة + الإنجليزية والعربية 100% (حالي: {s['languages_count']})", "آلي"),
                (s["languages_count"] >= 8, f"إضافة دفعة الـ 8 لغات العالمية الكبرى (حالي: {s['languages_count']}/8)", "آلي"),
                (s["scene_registered"] and s["stale_root_exe_cleaned"], "تسجيل المشهد في Build Settings + تنظيف مجلد الويندوز القديم", "آلي"),
                (s["bat_scripts_clean"], "تحديث مسارات ملفات التشغيل والبناء الـ 3 في الجذر (.bat)", "آلي"),
                (s["app_icon_set"], "تعيين أيقونة التطبيق الرسمية للويندوز والأندرويد في Unity (بدل المكعب الافتراضي)", "آلي"),
                (s["win_exe_exists"] and s["android_apk_exists"], "بناء عامِل ومحدث للويندوز (.exe) والأندرويد (.apk)", "آلي"),
                (s["pkg_id_clean"], "تغيير Package ID من monstercardgame إلى com.deckofveils.game (قبل أول رفع!)", "آلي"),
                (s["android_sdk_ok"], f"رفع Android Target SDK إلى 35+ (الحالي: {s['android_target_sdk']} — سيُرفض على جوجل بلاي!)", "آلي"),
                (s["keystore_ready"], "إنشاء وضبط مفتاح التوقيع الرسمي (Android Release Keystore) وحفظ نسخة احتياطية", "آلي"),
                (s["no_hardcoded_dev_paths"], "تنظيف مسارات D:\\deck game المكتوبة داخل كود Unity C#", "آلي"),
                (s["has_pad_or_cdn_assets"], f"حل حد الـ 200MB لجوجل بلاي (الحجم الخام: {s['raw_assets_mb']}MB — PAD أو CDN)", "آلي"),
                (bool(ext.get("android_4gb_ram_perf_qa_done")), "اختبار الأداء والذاكرة (FPS/RAM/OOM) على موبايل متوسط 4GB", "يدوي"),
                (bool(ext.get("edge_case_network_and_l10n_qa_done")), "اختبار الانقطاع (Wi-Fi↔4G / تصغير التطبيق) + 0 مفاتيح ترجمة ناقصة", "يدوي"),
                (s["win_il2cpp"], "تحويل بناء الويندوز من Mono إلى IL2CPP لحماية الكود", "آلي"),
                (s["asset_encryption"], "تشفير جميع صور البطاقات وفيديوهات البيئات في الذاكرة", "آلي"),
                (s["has_crash_telemetry"], "دمج نظام تتبع الأعطال والتحليلات (Crashlytics / Telemetry)", "آلي"),
                (s["has_account_delete"], "إضافة زر حذف الحساب داخل اللعبة (شرط إلزامي لجوجل بلاي!)", "آلي"),
                (bool(ext.get("privacy_policy_and_terms_live")), "نشر سياسة الخصوصية وشروط الاستخدام", "خارجي"),
                (bool(ext.get("iarc_age_rating_and_odds_disclosure_done")), "تصنيف العمر (IARC) والإفصاح الشفاف عن نسب الصناديق", "خارجي"),
            ],
        },
        {
            "key": "t8",
            "title": "8️⃣ جوجل بلاي والموقع والسوشيال والإطلاق",
            "color": "6",
            "gate": "g4",
            "tasks": [
                (s["android_aab_exists"], "استخراج حزمة Google Play الموقّعة (.aab)", "آلي"),
                (bool(ext.get("google_play_store_listing_aso_ready")), "تجهيز صفحة جوجل بلاي (أيقونة + لقطات عربي/إنجليزي + ASO)", "خارجي"),
                (bool(ext.get("google_play_closed_test_12_testers_14d")), "اجتياز الاختبار المغلق لجوجل بلاي (12 مختبراً × 14 يوماً)", "خارجي"),
                (bool(ext.get("domain_deckofveils_and_trademark_done")), "حجز deckofveils.com + حجز @deckofveils + فحص العلامة", "خارجي"),
                (bool(ext.get("website_and_download_page_live")), "بناء وإطلاق الموقع الرسمي وصفحة تحميل الويندوز", "خارجي"),
                (bool(ext.get("delta_launcher_live")), "إطلاق برنامج التحديث التلقائي للويندوز (Delta Launcher)", "خارجي"),
                (bool(ext.get("facebook_page_and_content_ready")), "إنشاء وتجهيز صفحة فيسبوك الرسمية وجدول النشر", "خارجي"),
                (bool(ext.get("youtube_channel_and_trailer_ready")), "إنشاء قناة يوتيوب + إنتاج ورفع العرض الدعائي الرسمي (Trailer)", "خارجي"),
                (bool(ext.get("short_videos_reels_10_ready")), "إنتاج 10 فيديوهات قصيرة (Reels/Shorts) للعب والـ VFX", "خارجي"),
                (bool(ext.get("discord_community_ready")), "تجهيز سيرفر Discord للمجتمع والبطولات وتجميع المختبرين", "خارجي"),
                (bool(ext.get("closed_alpha_done")), "الألفا المغلقة (20–50 لاعب: قياس التعليم والأعطال)", "خارجي"),
                (bool(ext.get("open_beta_done")), "البيتا المفتوحة (500–1,000 لاعب: اختبار السيرفر والاقتصاد)", "خارجي"),
                (bool(ext.get("google_play_published")) and bool(ext.get("official_launch_v1")), "🚀 النشر الرسمي على جوجل بلاي والموقع (v1.0)", "خارجي"),
            ],
        },
        {
            "key": "t9",
            "title": "9️⃣ توسعة (2 ضد 2 — SOON / v1.5)",
            "color": "5",
            "gate": "g4",
            "tasks": [
                (s["has_2v2_engine"], "قواعد وساحة الـ 4 لاعبين + توسيع محرك Python و Unity", "آلي"),
                (False, "نظام إشارات الشريك + تدريب ذكاء اصطناعي تعاوني (Co-op AI)", "يدوي"),
                (False, "توسيع السيرفر وطابور 2 ضد 2 + الإطلاق في تحديث v1.5", "خارجي"),
            ],
        },
    ]


GATES = [
    ("g1", "🛡️ بوابة 1: قفل الأساس والمحتوى والفن", ["t1", "t2"]),
    ("g2", "🎮 بوابة 2: اللعبة الكاملة أوفلاين والمتجر", ["t3", "t4", "t5"]),
    ("g3", "🌐 بوابة 3: السيرفر التنافسي والأمان والامتثال", ["t6", "t7"]),
    ("g4", "📣 بوابة 4: جوجل بلاي والموقع والتسويق و 2v2", ["t8", "t9"]),
]


def hex_id(n: int) -> str:
    return f"{n:016x}"


def make_bar(pct: int, width: int = 32) -> str:
    filled = round((pct / 100.0) * width)
    return "█" * filled + "░" * (width - filled)


def compute_focus_priorities(s: dict):
    """يحلل الفحص الفعلي من القرص ويختار أهم 5 أولويات فورية بالترتيب الصحيح مع المحادثة المسؤولة."""
    ext = s.get("ext", {})
    candidates = []

    # 1. إنذارات عاجلة في الأصول والأساس (بوابة 1)
    if s["approved_cards"] < 1500:
        candidates.append((1, "02 -- ستوديو البطاقات", f"إنهاء مراجعة البطاقات ({s['approved_cards']}/1500)"))
    if s["leaders_art"] < 80:
        candidates.append((2, "04 -- الجرافيك والأصول", f"إكمال/استرجاع صور القادة (الحالي: {s['leaders_art']}/80)"))
    if s["monsters_art"] < 1030:
        candidates.append((3, "04 -- الجرافيك والأصول", f"استرجاع/إكمال صور الوحوش الناقصة (الحالي: {s['monsters_art']}/1030)"))
    if s["spells_art"] < 300:
        candidates.append((4, "04 -- الجرافيك والأصول", f"استرجاع/إكمال صور التعاويذ (الحالي: {s['spells_art']}/300)"))
    if s["evo_s2_s3_art"] < 160:
        candidates.append((5, "04 -- الجرافيك والأصول", f"إكمال صور التطور S2 و S3 (الحالي: {s['evo_s2_s3_art']}/160)"))
    if not ext.get("spell_vfx_all_10_styles_done"):
        candidates.append((6, "04 -- الجرافيك والأصول", "إكمال الـ 9 أساليب المتبقية لمؤثرات السحر (36 صورة — أعلى عائد بصري)"))
    if s["env_audio_files"] < 30:
        candidates.append((7, "05 -- الصوتيات والتأثيرات", f"إكمال أصوات البيئات الـ 30 (متبقي {30 - s['env_audio_files']} فقط!)"))
    if s["bgm_files"] > 0:
        candidates.append((8, "05 -- الصوتيات والتأثيرات", f"حسم قرار الموسيقى: يوجد {s['bgm_files']} ملفات BGM مقابل قاعدة 0 BGM"))
    if not ext.get("final_league_balance_pass_done"):
        candidates.append((9, "03 -- الذكاء والتوازن", "إنهاء تدريب MasterFighterV3 + جولة التوازن النهائية (32+20)"))
    if not s["has_combo_scanner"] or not s["has_chaos_fuzzer"]:
        candidates.append((10, "03 -- الذكاء والتوازن", "بناء فاحص الحلقات اللانهائية (Combo Scanner) واختبار الفوضى (Fuzzer)"))

    # 2. بوابة 2: تحويل المحرك للعبة كاملة أوفلاين (تُفتح فور نضوج البطاقات)
    if not s["has_collection_ui"] or not s["has_deck_builder_ui"]:
        candidates.append((15, "06 + 07 (واجهات ومنطق)", "بناء شاشة المجموعة (Collection) وباني المجموعات (Deck Builder)"))
    if not s["has_tutorial"] or not ext.get("starter_core_decks_150_200_done"):
        candidates.append((16, "02 + 06 + 07", "تحديد مجموعات البداية (150–200 بطاقة) وبناء الدرس التعليمي (3 دقائق)"))
    if not s["has_campaign"]:
        candidates.append((17, "02 + 07", "بناء خريطة حملات القادة الـ 80 ووضع الأوفلاين بسلم الـ 6 رتب"))
    if not s["has_store_ui"] or not ext.get("economy_pricing_sheet_locked"):
        candidates.append((18, "08 + 09 (اقتصاد ومتجر)", "تثبيت جدول أسعار الجواهر والصناديق وبناء شاشة المتجر (0% P2W)"))

    # 3. إصلاحات Unity الإلزامية قبل أي رفع لجوجل بلاي
    if not s["pkg_id_clean"] or not s["android_sdk_ok"]:
        candidates.append((20, "07 -- منطق Unity", f"تغيير Package ID إلى com.deckofveils.game + رفع Target SDK إلى 35+ (حالي: {s['android_target_sdk']})"))
    if not s["has_pad_or_cdn_assets"]:
        candidates.append((21, "07 -- منطق Unity", f"حل حد 200MB لجوجل بلاي (الحجم الخام: {s['raw_assets_mb']}MB — PAD أو CDN)"))
    if not s["app_icon_set"] or not s["scene_registered"]:
        candidates.append((22, "04 + 07", "تعيين أيقونة التطبيق الرسمية + تسجيل MainBattleScene في Build Settings"))

    # 4. بوابة 3: السيرفر والأمان
    if not s["has_network_pvp"] or not s["has_cloud_auth"]:
        candidates.append((30, "10 -- السيرفر والبيانات", "بناء السيرفر المرجعي 1v1 فوق battle_engine.py + الحسابات والحفظ السحابي"))
    if not s["win_il2cpp"] or not s["asset_encryption"] or not s["keystore_ready"]:
        candidates.append((31, "11 -- الأمن والحماية", "تحويل الويندوز إلى IL2CPP + تشفير الأصول بالذاكرة + إنشاء Android Keystore"))
    if not s["has_account_delete"]:
        candidates.append((32, "07 + 11", "إضافة زر حذف الحساب داخل اللعبة (شرط إلزامي لجوجل بلاي)"))

    # 5. بوابة 4: الجودة والنشر والتسويق
    if not ext.get("android_4gb_ram_perf_qa_done") or not ext.get("crossplay_and_crossprogression_qa_done"):
        candidates.append((40, "13 -- ضمان الجودة", "اختبار الأداء على موبايل 4GB + اختبار اللعب المشترك (Cross-Play)"))
    if not s["android_aab_exists"] or not ext.get("google_play_closed_test_12_testers_14d"):
        candidates.append((41, "14 -- النشر والتسويق", "استخراج .aab الموقّعة + الاختبار المغلق لجوجل بلاي (12 مختبر × 14 يوم) + الموقع والسوشيال"))

    candidates.sort(key=lambda x: x[0])
    return candidates[:5]


def build_bottom_up_canvas(tracks, focus_items):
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

    COL_W = 365
    COL_GAP = 65
    COL_STEP = COL_W + COL_GAP  # 430px
    TASK_H = 108
    TASK_GAP_Y = 34
    TASK_STEP_Y = TASK_H + TASK_GAP_Y  # 142px

    max_tasks = max(len(t["tasks"]) for t in tracks)
    BASE_Y = max_tasks * TASK_STEP_Y + 260
    GATE_Y = -20
    PEAK_Y = -580

    group_nodes = []
    content_nodes = []

    total_tracks = len(tracks)
    track_x = {}
    track_top_task_id = {}

    total_done = 0
    total_all = 0
    track_summary = []

    for idx, t in enumerate(tracks):
        tkey = t["key"]
        # Right-to-Left ordering
        x = (total_tracks - 1 - idx) * COL_STEP
        track_x[tkey] = x

        t_done = sum(1 for done, _, _ in t["tasks"] if done)
        t_all = len(t["tasks"])
        total_done += t_done
        total_all += t_all
        track_summary.append((t["title"], t_done, t_all))

        col_top_y = BASE_Y - (t_all * TASK_STEP_Y) - 65
        col_bot_y = BASE_Y + 135
        group_nodes.append(
            {
                "id": hex_id(0x1000000000000000 + idx + 1),
                "type": "group",
                "x": x - 22,
                "y": col_top_y,
                "width": COL_W + 44,
                "height": col_bot_y - col_top_y,
                "label": t["title"],
                "color": t["color"],
            }
        )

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

        prev_id = root_id
        for ki, (done, label, src_type) in enumerate(t["tasks"]):
            tid = hex_id(0x3000000000000000 + (idx + 1) * 100 + (ki + 1))
            ty = BASE_Y - (ki + 1) * TASK_STEP_Y
            mark = "x" if done else " "
            badge = "🔍 آلي" if src_type == "آلي" else ("📝 يدوي" if src_type == "يدوي" else "🌍 خارجي")
            content_nodes.append(
                {
                    "id": tid,
                    "type": "text",
                    "x": x,
                    "y": ty,
                    "width": COL_W,
                    "height": TASK_H,
                    "color": "4" if done else t["color"],
                    "text": f"- [{mark}] {label}\n`{badge}`",
                }
            )
            add_edge(prev_id, tid)
            prev_id = tid

        track_top_task_id[tkey] = prev_id

    # 4 Gates above the columns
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
                "width": COL_W + 30,
                "height": 125,
                "color": "4" if gp == 100 else ("3" if gp >= 45 else "1"),
                "text": f"### {gtitle}\nمنجز: **{gd} / {gt}** ({gp}%)",
            }
        )
        for tk in tkeys:
            add_edge(track_top_task_id[tk], gid)

    # ONE Peak Node at the Very Top with ONE Unified Progress Bar + Focus Compass
    overall_pct = int(round((total_done / total_all) * 100)) if total_all else 0
    center_x = ((total_tracks - 1) * COL_STEP) // 2 - 480
    peak_id = hex_id(0x9000000000000001)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    focus_lines = "\n".join(
        f"{i}. **[{owner}]** {desc}" for i, (_, owner, desc) in enumerate(focus_items, 1)
    )
    content_nodes.append(
        {
            "id": peak_id,
            "type": "text",
            "x": center_x,
            "y": PEAK_Y - 190,
            "width": 1360,
            "height": 600,
            "color": "4" if overall_pct == 100 else "6",
            "text": (
                "# 🏆 قمة جاهزية الإنتاج والنشر الكامل — Deck of Veils\n\n"
                f'<progress value="{overall_pct}" max="100" style="width:100%; height:30px;"></progress>\n\n'
                f"## مستوى التقدم الفعلي: `{make_bar(overall_pct, 34)}` **{overall_pct}%** ({total_done} من {total_all} مهمة محققة)\n\n"
                "### 🎯 بوصلة التركيز الآن (أهم 5 مهام بالترتيب):\n"
                f"{focus_lines}\n\n"
                f"> 🔍 **آخر فحص فعلي من القرص:** `{now_str}`  \n"
                "> **التصنيف:** `🔍 آلي` = فحص مباشر من ملفات المشروع | `📝 يدوي` / `🌍 خارجي` = `فحص_خارجي.json`."
            ),
        }
    )
    for gkey, _, _ in GATES:
        add_edge(gate_ids[gkey], peak_id, label="نحو الإطلاق")

    nodes = group_nodes + content_nodes
    return {"nodes": nodes, "edges": edges}, total_done, total_all, overall_pct, track_summary


def write_audit_report(s, total_done, total_all, overall_pct, track_summary, focus_items):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = "\n".join(
        f"| {title} | {d} / {t} | **{int(round((d/t)*100))}%** |"
        for title, d, t in track_summary
    )
    focus_md = "\n".join(
        f"{i}. **[{owner}]** {desc}" for i, (_, owner, desc) in enumerate(focus_items, 1)
    )
    report = f"""# 🔍 تقرير الفحص الدقيق للمشروع (بدون مجاملة)

> **تاريخ الفحص:** `{now_str}`  
> **التقدم الحقيقي المحقق:** **{overall_pct}%** (`{total_done}` من `{total_all}` مهمة)

## 🎯 بوصلة التركيز الآن (ماذا تنجز أولاً؟)
{focus_md}

## ملخص المسارات الـ 9
| المسار | المهام المحققة | النسبة |
|---|---:|---:|
{rows}

## أرقام الفحص المباشر من القرص
- مراجعة البطاقات اليدوية (`tuning_progress.json`): **`{s['approved_cards']} / 1500`**
- أخطاء `Tier == Mana`: **`{s['tier_mismatches']}`**
- صور الوحوش / السحر / العهود / القادة: **`{s['monsters_art']}` / `{s['spells_art']}/300` / `{s['covenants_art']}` / `{s['leaders_art']}/80`**
- فيديوهات البيئات / فيديوهات العهود: **`{s['envs_vid']}` / `{s['covenant_vfx_vid']}`**
- أصوات البيئات / `BGM` / `SFX`: **`{s['env_audio_files']}/30` / `{s['bgm_files']}` / `{s['sfx_files']}`**
- `EditorBuildSettings` مسجّل / تنظيف `Game_Windows_Exe` القديم: **`{s['scene_registered']}` / `{s['stale_root_exe_cleaned']}`**
- `Collection` / `DeckBuilder` / `Profile` / `Tutorial` / `Campaign` / `Quests` / `Store`: **`{s['has_collection_ui']}` / `{s['has_deck_builder_ui']}` / `{s['has_profile_ui']}` / `{s['has_tutorial']}` / `{s['has_campaign']}` / `{s['has_quests']}` / `{s['has_store_ui']}`**
- `Online PvP` / `Cloud Auth` / `Account Delete` / `Crash Telemetry` / `2v2`: **`{s['has_network_pvp']}` / `{s['has_cloud_auth']}` / `{s['has_account_delete']}` / `{s['has_crash_telemetry']}` / `{s['has_2v2_engine']}`**
- Windows `IL2CPP` / تشفير الأصول / حزمة `.aab`: **`{s['win_il2cpp']}` / `{s['asset_encryption']}` / `{s['android_aab_exists']}`**
"""
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)

    # مزامنة لقطة التقدم الحقيقي تلقائياً داخل Docs/PROJECT_COMMAND_HUB.md
    if os.path.exists(HUB_PATH):
        try:
            with open(HUB_PATH, "r", encoding="utf-8") as hf:
                hub_txt = hf.read()
            ui_done = sum(1 for k in ("has_collection_ui", "has_deck_builder_ui", "has_profile_ui", "has_tutorial", "has_campaign", "has_store_ui") if s.get(k))
            ops_done = sum(1 for k in ("has_network_pvp", "has_cloud_auth", "has_account_delete", "win_il2cpp", "asset_encryption", "android_aab_exists") if s.get(k))
            block = (
                "<!--AUTO_METRICS_START-->\n"
                f"> **آخر فحص فعلي:** `{now_str}` | **جاهزية الإطلاق الشاملة:** **`{overall_pct}%`** (`{total_done}` من `{total_all}` مهمة في شبكة Obsidian)\n\n"
                "| المؤشر الفعلي على القرص | القيمة الحالية | الهدف |\n"
                "|---|---:|---:|\n"
                f"| مراجعة البطاقات اليدوية (`tuning_progress.json`) | **`{s['approved_cards']}`** | `1,500` |\n"
                f"| أخطاء قانون `Tier == Mana` | **`{s['tier_mismatches']}`** | `0` |\n"
                f"| صور الوحوش / السحر / العهود / القادة | **`{s['monsters_art']}` / `{s['spells_art']}` / `{s['covenants_art']}` / `{s['leaders_art']}`** | `1,030 / 300 / 80 / 80` |\n"
                f"| صور التطور `S2+S3` للـ 80 وحشاً متطوراً | **`{s['evo_s2_s3_art']}`** | `160` |\n"
                f"| فيديوهات البيئات / فيديوهات العهود في Unity | **`{s['envs_vid']}` / `{s['covenant_vfx_vid']}`** | `30 / 20+` |\n"
                f"| أصوات البيئات / ملفات `BGM` / مؤثرات `SFX` | **`{s['env_audio_files']}` / `{s['bgm_files']}` / `{s['sfx_files']}`** | `30 / 0 (أو معتمد) / موسّع` |\n"
                f"| الشاشات التجارية (`Collection / DeckBuilder / Profile / Tutorial / Campaign / Store`) | **`{ui_done} / 6`** | `6 / 6` |\n"
                f"| الأونلاين والأمان (`Online PvP / Cloud Auth / Account Delete / IL2CPP Win / Asset Crypto / .aab`) | **`{ops_done} / 6`** | `6 / 6` |\n\n"
                "### 🎯 بوصلة التركيز الآن (أهم 5 مهام بالترتيب)\n"
                f"{focus_md}\n"
                "<!--AUTO_METRICS_END-->"
            )
            new_hub = re.sub(r"<!--AUTO_METRICS_START-->.*?<!--AUTO_METRICS_END-->", block, hub_txt, flags=re.S)
            with open(HUB_PATH, "w", encoding="utf-8") as hf:
                hf.write(new_hub)
        except Exception:
            pass


def sync_and_open_in_obsidian(open_now: bool):
    appdata = os.environ.get("APPDATA", "")
    obs_cfg = os.path.join(appdata, "obsidian", "obsidian.json")
    vault_path = None
    if os.path.exists(obs_cfg):
        try:
            with open(obs_cfg, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            vaults = cfg.get("vaults", {})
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
    tracks = build_tracks(scan)
    focus_items = compute_focus_priorities(scan)
    canvas, done, total, pct, summary = build_bottom_up_canvas(tracks, focus_items)

    ids = {n["id"] for n in canvas["nodes"]}
    for e in canvas["edges"]:
        assert e["fromNode"] in ids and e["toNode"] in ids

    with open(CANVAS_PATH, "w", encoding="utf-8") as f:
        json.dump(canvas, f, ensure_ascii=False, indent=2)

    write_audit_report(scan, done, total, pct, summary, focus_items)
    print(f"اكتمل الفحص الدقيق وبناء الشبكة الشاملة: {done}/{total} ({pct}%) | العقد: {len(canvas['nodes'])} | الأسهم: {len(canvas['edges'])}")
    print("\n=== بوصلة التركيز الآن (أهم 5 مهام بالترتيب) ===")
    for i, (_, owner, desc) in enumerate(focus_items, 1):
        print(f"  {i}. [{owner}] {desc}")
    sync_and_open_in_obsidian("--open" in sys.argv)


if __name__ == "__main__":
    main()
