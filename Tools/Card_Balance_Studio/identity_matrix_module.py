#!/usr/bin/env python3
"""
Card Identity & Combat Matrix Module (Read-Only Audit Mode) — V3 Constitution
Clean dark-themed structured tables for Card_Balance_Studio.py:
  1. Elemental Doctrines (10 Elements — concise table + 6 structured detail cards)
  2. Tribal Doctrines (10 Tribes — concise table + 5 structured detail cards)
  3. Combat Role Profiles & Tier×Role Power Budget (separate Min/Med/Avg/Max columns + role filter)
  4. Live 1,500-Card Catalog Identity Audit (separate columns per metric + live filter)
Strictly Read-Only: inspects engine cards without mutating any JSON or card data.
"""
from __future__ import annotations

import json
import statistics
import tkinter as tk
from collections import Counter, defaultdict
from tkinter import ttk
from typing import Any

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Sand"]
ELEM_AR = {
    "Fire": "النار", "Water": "الماء", "Earth": "الأرض", "Air": "الهواء", "Electric": "الكهرباء",
    "Ice": "الجليد", "Nature": "الطبيعة", "Light": "الضوء", "Dark": "الظلام", "Sand": "الرمل",
}
TRIBES_ORDER = [
    ("Warriors", "المحاربون"),
    ("Mages", "السحرة"),
    ("Demons", "الشياطين"),
    ("Undead", "الموتى الأحياء"),
    ("Celestials", "السماويون"),
    ("Giants", "العمالقة"),
    ("Insects", "الحشرات"),
    ("Beasts", "الوحوش البرية"),
    ("Abyssals", "كائنات الأعماق"),
    ("Hybrids", "الهجناء"),
]
TRIBE_AR = dict(TRIBES_ORDER)
ROLES_ORDER = [
    ("Attacker", "مهاجم"),
    ("Defender", "مدافع"),
    ("Assassin", "مغتال"),
    ("Support", "دعم"),
    ("Disruptor", "معطّل"),
    ("Barrier", "حاجز"),
]
ROLE_AR = dict(ROLES_ORDER)

# ==============================================================================
# 1. ELEMENTAL DOCTRINES V3 (short table tags + full 5-field detail cards)
# ==============================================================================
ELEMENTAL_DOCTRINES: list[dict[str, str]] = [
    {
        "key": "Fire", "ar": "النار", "title": "التدمير والتصعيد",
        "sig_short": "كسر الحواجز • انفجار الاشتباك • تصعيد الضغط",
        "forbid_short": "ممنوع: صفقات الشياطين / استنساخ Pyro",
        "arena_short": "مستقر (+ATK متصاعد)",
        "core": "التحطيم القتالي والتصعيد السريع لكسر دفاعات الخصم وحواجزه قبل استقراره.",
        "sig": "تحطيم الحواجز والدفاعات، انفجارات الضرر عند الاشتباك أو الموت، تصعيد الضغط القتالي والحرق الموضعي.",
        "syn": "استمرار الهجوم، تحطيم حاجز أو إلحاق ضرر متتالٍ في نفس الدور، وجود وحدات نارية متصاعدة.",
        "forbid": "لا تحتكر صفقات دفع الصحة الإرادية (للشياطين) ولا تتحول لنسخة سحرية بحتة من أسلوب Pyro.",
        "counter": "إبطاء الإيقاع بالتجميد، الشفاء المستمر، امتصاص الصدمات، وكسر زخمها المبكر.",
        "arena": "الواقع: +ATK متصاعد للوحوش النارية | القيد: مقبول للمراقبة (لا يُغني عن هوية التحطيم بدون البيئة).",
    },
    {
        "key": "Ice", "ar": "الجليد", "title": "السيطرة وتجميد الإيقاع",
        "sig_short": "تجميد • خفض الهجوم • تعطيل المبادرة",
        "forbid_short": "ممنوع: عكس الضرر (للأرض) / جذور الطبيعة",
        "arena_short": "يحتاج مراجعة (إزالة عكس الضرر)",
        "core": "إبطاء الخصم وكسر توقيت قراراته وحرمانه من تنفيذ خطته كما يريد.",
        "sig": "التجميد (Freeze)، خفض الهجوم (Weaken)، تعطيل المبادرة، وفرض عقوبات عند هجوم الخصم.",
        "syn": "استهداف وحدات مجمّدة أو مضعّفة، صمود وحدات الجليد دون فقدان التشكيل.",
        "forbid": "لا يستخدم عكس الضرر كهوية رئيسية (للأرض)، ولا ينافس الطبيعة في جذور النمو.",
        "counter": "التطهير (Cleanse)، الحصانة من الحالات، والضغط بالسحر المباشر الذي لا يعتمد على الهجوم القتالي.",
        "arena": "الواقع: عكس ضرر +4/+8/+12% + تبطيء | القيد: فصل عكس الضرر عن هوية الجليد وتوجيه البيئة نحو الإبطاء.",
    },
    {
        "key": "Water", "ar": "الماء", "title": "التكيّف وامتصاص الصدمات",
        "sig_short": "إعادة لليد (Bounce) • امتصاص • استعادة موارد",
        "forbid_short": "ممنوع: ابتلاع الأعماق / ثبات الأرض",
        "arena_short": "مراقبة (-4/-8/-12 ضد الضربات المتعددة)",
        "core": "امتصاص اندفاع الخصم وتشتيت تشكيلته بإعادة الوحدات وتحويل هجماته لتفوق في الموارد.",
        "sig": "إعادة الوحدات والبطاقات لليد (Bounce)، امتصاص وتخفيف الصدمات، استعادة التوازن والموارد/الحياة.",
        "syn": "تلقّي صدمات دون موت، تنفيذ إعادة لليد، تدوير البطاقات والموارد.",
        "forbid": "لا يبتلع الوحدات خارج الملعب بعقد Swallow (للأعماق)، ولا يبني قلاعاً ثابتة كالأرض.",
        "counter": "الضرر الدوري (DoT) الذي يتجاوز تخفيف الضربات، الضربات الفردية الضخمة، والضغط على حجم اليد.",
        "arena": "الواقع: تقليل الضرر غير الدوري -4/-8/-12 (حد أدنى 1) | القيد المقترح: اختبار الضربات المتعددة (وسقف نسبي 50% إن تطرف).",
    },
    {
        "key": "Earth", "ar": "الأرض", "title": "التحصين والثبات المكاني",
        "sig_short": "حماية الجيران • استفزاز • عكس ضرر • دفاع->ضرر",
        "forbid_short": "ممنوع: مرونة الماء / كتلة العمالقة المنفردة",
        "arena_short": "مستقر (عكس +6–18% + دفاع)",
        "core": "بناء خط دفاع راسخ يحمي الجيران ويسيطر على مناطق الملعب ويحوّل الصمود لقوة.",
        "sig": "الدروع وحماية الوحدات المجاورة، الاستفزاز (Taunt)، عكس الضرر الموضعي، وتحويل الدفاع إلى ضرر قتالي.",
        "syn": "وجود وحدات أرضية متجاورة أو حواجز صامدة، الحفاظ على مواقع ثابتة دون حركة.",
        "forbid": "لا تستنسخ امتصاص الماء المرن، ولا تحتكر سحق الحواجز والكتلة الفردية (للعمالقة).",
        "counter": "تآكل الدفاع الأقصى (Corrode)، اختراق/تجاوز الحواجز، الصمت، وتفكيك التمركز.",
        "arena": "الواقع: عكس ضرر +6/+12/+18% + دفاع إضافي | القيد: منضبط ومتوافق مع عقيدة التحصين.",
    },
    {
        "key": "Air", "ar": "الهواء", "title": "الحركة والمبادرة",
        "sig_short": "تبديل الخانات • سرعة/مبادرة • تجاوز حواجز • مراوغة",
        "forbid_short": "ممنوع: تآكل الرمل / مراوغة بلا سقف",
        "arena_short": "سقف مراوغة مقترح (<= 50%)",
        "core": "أصعب عنصر يمكن الإمساك بوحداته — المبادرة السريعة وتغيير المواقع وتجاوز الخطوط.",
        "sig": "التنقل وتبديل الخانات (Swap)، المبادرة والهجوم السريع (Haste/Double Strike)، تجاوز الحواجز، مراوغة بسقف.",
        "syn": "تبديل الخانة، المبادرة بالهجوم أولاً، استغلال الخانات الفارغة والمكشوفة.",
        "forbid": "لا يحتكر التآكل أو الإعماء (للرمل)، ولا تُترك مراوغته تتراكم بلا سقف عشوائياً.",
        "counter": "السحر والمهارات المباشرة (لا تخضع للمراوغة)، الضرر الجماعي (AoE)، وتقييد الحركة (Root).",
        "arena": "الواقع: مراوغة +6/+12/+18% | القيد المقترح: تثبيت سقف عالمي للمراوغة (<= 50%) لمنع العشوائية.",
    },
    {
        "key": "Electric", "ar": "الكهرباء", "title": "الشحن والانفجار المتسلسل",
        "sig_short": "سلاسل ضرر • تراكم شحنات • ضربات متتابعة",
        "forbid_short": "ممنوع: استدعاءات مجانية 0 مانا بلا سقف",
        "arena_short": "⚠️ يحتاج سقف (حد أدنى 1 مانا / وحشان)",
        "core": "مراكمة الشحنات عبر أفعال متتابعة ثم تفريغ طاقة متسلسلة في لحظة حاسمة.",
        "sig": "سلاسل الضرر (Chain/Splash)، تراكم الشحنات، الضربات المتتابعة السريعة، وتفريغ الطاقة المجمّعة.",
        "syn": "تنفيذ عدة أفعال/ضربات في نفس الدور، وجود وحدات كهربائية مشحونة معاً.",
        "forbid": "لا تتحول لمصنع مانا مجانية بلا سقف يكسر اقتصاد اللعبة.",
        "counter": "تقليل الضرر المسطح ضد الضربات المتعددة، ضرائب اللعب المتكرر (Overplay Tax)، واستنزاف اليد.",
        "arena": "الواقع: خصم -1/-2/-3 مانا لكل وحش كهرباء حتى 0 | القيد المقترح: حد أدنى 1 مانا + أول وحشين كهرباء/دور.",
    },
    {
        "key": "Nature", "ar": "الطبيعة", "title": "النمو والتجدد المشروط",
        "sig_short": "نمو بسقف • تجدد • جذور حامية • صمود طويل",
        "forbid_short": "ممنوع: احتكار السموم (Viper) / نمو بلا سقف",
        "arena_short": "⚠️ يحتاج سقف (+12/+24/+36 لكل وحدة)",
        "core": "البقاء والتكيّف مع طول المعركة عبر نمو مشروط بسقف وتجدد مستمر وجذور تحمي النمو.",
        "sig": "نمو الوحدات بشروط وسقف واضح، التجدد (Regenerate)، الجذور الدفاعية المرتبطة بالنمو، والتصاعد المتدرج.",
        "syn": "بقاء الوحدة حية عبر الأدوار، تحقق شروط النمو (تجدد، حماية، طول المعركة).",
        "forbid": "لا تحتكر الأمراض والسموم (لـViper)، ولا التكاثر العددي (لـHive والحشرات)، ولا نمواً دائماً بلا سقف.",
        "counter": "الإعدام (Execute)، إزالة التعزيزات (Dispel)، الصمت، والضغط المبكر قبل نضج النمو.",
        "arena": "الواقع: +4/+8/+12 دفاع دائم لكل وحش طبيعة بلا سقف | القيد المقترح: سقف تراكمي (+12/+24/+36) أو أضعف حليفين/دور.",
    },
    {
        "key": "Sand", "ar": "الرمل", "title": "التآكل التدريجي وحرمان الخصم",
        "sig_short": "تآكل الدفاع الأقصى • إعماء • قفل خانات",
        "forbid_short": "ممنوع: مراوغة الهواء / دفاع الأرض الخام",
        "arena_short": "مراجعة (توجيه البيئة نحو التآكل)",
        "core": "استنزاف بطيء لا يرحم — كلما طالت المواجهة يفقد الخصم دفاعه الأقصى ودقته ومزاياه وسيطرته.",
        "sig": "تآكل الدفاع الأقصى (Corrode)، إفساد الدقة (Blind)، قفل/تضييق الخانات، وتجريد الخصم من مزاياه تدريجياً.",
        "syn": "استمرار المعركة عبر جولات متتالية، وجود أهداف متآكلة الدفاع أو خانات مغلقة.",
        "forbid": "لا يأخذ مراوغة الهواء ولا دفاع الأرض الخام ولا يتحول لعنصر تعطيل شامل (محوره التآكل والحرمان).",
        "counter": "التطهير، الضغط السريع المباشر على القائد، وإنهاء المعركة قبل تراكم التآكل.",
        "arena": "الواقع: مراوغة +5–15% + دفاع +3–9 | القيد المقترح: سقف مراوغة <=50% وتوجيه ميزة الرمل نحو التآكل.",
    },
    {
        "key": "Light", "ar": "الضوء", "title": "الحماية والتطهير والإنقاذ",
        "sig_short": "تطهير • حماية من الموت • إنقاذ قبل السقوط",
        "forbid_short": "ممنوع: إحياء الموتى بعد الموت / ATK-DEF خام",
        "arena_short": "مستقر (+4/+8/+12 هجوم ودفاع)",
        "core": "منع انهيار المجموعة وإعادة الوحدات من حافة السقوط قبل موتها وتنقيتها من الفساد.",
        "sig": "التطهير (Cleanse)، الحماية من الموت (Undying)، الإنقاذ قبل السقوط، والتجديد الوقائي.",
        "syn": "إنقاذ وحدة من ضرر قاتل، تطهير حالات سلبية، الحفاظ على سلامة الحلفاء.",
        "forbid": "لا يُختزل في زيادة ATK/DEF خام، ولا يبعث الموتى بعد الموت (للموتى الأحياء)، ولا يستنسخ تناغم السماويين.",
        "counter": "منع الشفاء (Anti-Heal)، الصمت قبل تفعيل الإنقاذ، والتفكيك الفردي المتتابع.",
        "arena": "الواقع: +4/+8/+12 هجوم + دفاع | القيد: البيئة ترفع القوة لكن هوية الوحوش تبقى الحماية والتطهير والإنقاذ.",
    },
    {
        "key": "Dark", "ar": "الظلام", "title": "الامتصاص واللعنات واستثمار الألم",
        "sig_short": "امتصاص حياة/دفاع • لعنات • تحويل الألم لمكسب",
        "forbid_short": "ممنوع: بعث الموتى / صفقات الشياطين الإرادية",
        "arena_short": "مستقر (+5/+10/+15 دفاع عند الهجوم)",
        "core": "استنزاف الخصم عبر اللعنات وامتصاص القوة وتحويل الخسائر والألم إلى مكاسب فورية.",
        "sig": "امتصاص الدفاع/الحياة (Drain/Siphon)، اللعنات (Curse/Weaken/Silence)، وتحويل ضرر الحليف أو الخصم لمكسب.",
        "syn": "وجود أعداء ملعونين أو مصابين، تلقّي ألم/ضرر وتحويله لاستنزاف مضاد.",
        "forbid": "منفصل عن بعث المقبرة (للموتى الأحياء)، ومنفصل عن صفقات الثمن الإرادي (للشياطين).",
        "counter": "التطهير ضد اللعنات، الصمود السريع ضد الاستنزاف، ومنع الامتصاص بالحواجز أو التجميد.",
        "arena": "الواقع: +5/+10/+15 دفاع عند الهجوم لغير الحواجز | القيد: منضبط ومتوافق مع هوية الامتصاص.",
    },
]

# ==============================================================================
# 2. TRIBAL DOCTRINES V3 (short table tags + full 5-field detail cards)
# ==============================================================================
TRIBAL_DOCTRINES: list[dict[str, str]] = [
    {
        "key": "Warriors", "ar": "المحاربون", "title": "التشكيل والانضباط القتالي",
        "sig_short": "هجمات منسقة • حماية متبادلة • مكافآت التشكيل",
        "forbid_short": "ممنوع: التكاثر (حشرات) / تعقب الفريسة (وحوش)",
        "counter_short": "تفكيك التشكيل والإبعاد",
        "core": "قوة التنظيم والتشكيل والانضباط القتالي في الصف الأمامي.",
        "sig": "الهجمات المنسّقة، الحماية المتبادلة، مكافآت التشكيل والمواقع المتجاورة، والردود المضادة المنظمة.",
        "syn": "وجود محاربين آخرين في مواقع تشكيل متساندة (تلاصق، منتصف/أطراف، تغطية متبادلة).",
        "forbid": "لا يعتمدون على القوة الخام المنفردة، ولا التكاثر العددي (للحشرات)، ولا تعقّب الفريسة المصابة (للوحوش).",
        "counter": "تفكيك التشكيل، الإبعاد/تبديل الخانات، وتعطيل الوحدات التي تربط الصف.",
    },
    {
        "key": "Mages", "ar": "السحرة", "title": "التفاعل المتسلسل للقدرات",
        "sig_short": "تهيئة ووسم هدف • تضخيم مهارة تالية • تحويل أثر",
        "forbid_short": "ممنوع: حصرهم في المانا (Arcane) / ضعف بدني إجباري",
        "counter_short": "الصمت وقفل المهارات",
        "core": "كل ساحر يهيّئ ويكبّر ويحوّل أثر قدرات السحرة الآخرين في سلسلة تكتيكية.",
        "sig": "تهيئة الأهداف بوسوم/شحنات يستغلها ساحر آخر، تقوية المهارات المتتابعة، وتحويل طبيعة أثر مهارة تالية.",
        "syn": "تفعيل مهارة ساحر آخر في نفس الدور، وجود هدف موسوم/مهيّأ، أو وجود 2+ سحرة.",
        "forbid": "لا يُحصرون في خصم المانا وسحب البطاقات (للأسلوب Arcane) ولا يُفرض عليهم ضعف بدني إلزامي.",
        "counter": "الصمت (Silence)، قفل المهارات، وكسر السلسلة بالتخلص من الساحر المهيّئ أولاً.",
    },
    {
        "key": "Demons", "ar": "الشياطين", "title": "الصفقات والثمن الإرادي",
        "sig_short": "دفع صحة قائد • تضحية بحليف • تحويل قيد لقوة",
        "forbid_short": "ممنوع: لعنات الظلام / تدمير النار بلا ثمن",
        "counter_short": "إنهاء القائد بعد الصفقة",
        "core": "اختيار دفع ثمن مؤلم عن قصد مقابل طفرة قوة استثنائية أو كسر قواعد التاير.",
        "sig": "التضحية الإرادية بحليف شيطاني، دفع صحة القائد، قبول قيد مؤقت مقابل قوة هائلة، وتحويل القيود لمكاسب.",
        "syn": "تنفيذ تضحية أو دفع صحة/قيد في الدور، وجود شياطين تستفيد من الصفقات المدفوعة.",
        "forbid": "منفصلة عن استنزاف ولعنات الظلام، ومنفصلة عن تدمير النار غير المشروط.",
        "counter": "استغلال انخفاض صحة قائد الخصم أو نقص وحداته بعد الصفقة وإنهائه بهجمة مرتدة.",
    },
    {
        "key": "Undead", "ar": "الموتى الأحياء", "title": "استمرار الوجود بعد السقوط",
        "sig_short": "نَفَس أخير • بعث مشروط/مؤقت • قوة المقبرة",
        "forbid_short": "ممنوع: امتصاص الظلام / إنقاذ الضوء قبل الموت",
        "counter_short": "الإبعاد والصمت قبل الموت",
        "core": "الموت ليس نهاية الوحدة بل بداية مرحلة جديدة من استغلالها عبر المقبرة والبعث المشروط.",
        "sig": "تأثيرات اللحظات الأخيرة (Last Breath)، بعث مشروط (إحصائيات مخفضة أو عمر مؤقت أو شرط)، وقوة من المقبرة.",
        "syn": "موت حلفاء موتى أحياء، تراكم وحدات العشيرة في المقبرة، تتابع تأثيرات الموت.",
        "forbid": "منفصلة عن امتصاص ولعنات الظلام، ومنفصلة عن إنقاذ الضوء قبل الموت.",
        "counter": "الإبعاد لليد أو المجموعة (Bounce/Banish)، الصمت قبل الموت، وحرمان المقبرة.",
    },
    {
        "key": "Celestials", "ar": "السماويون", "title": "التناغم الجماعي والارتقاء",
        "sig_short": "هالات مترابطة • فتح طور ارتقاء (2+/3+) • سلاسل",
        "forbid_short": "ممنوع: اختزالها في الشفاء والتطهير (الضوء/Alpha)",
        "counter_short": "كسر حلقة التناغم بإزالة سريعة",
        "core": "جيش متناغم يرتقي لمستويات أعلى كلما اجتمع أفراده وترابطت هالاتهم معاً.",
        "sig": "هالات مرتبطة بوجود السماويين، فتح طور ارتقاء أعلى عند وجود 2+ أو 3+ سماويين، ورفع قدرات بعضهم البعض.",
        "syn": "تواجد عدة سماويين أحياء معاً للحفاظ على سلسلة التناغم (سقوط أحدهم يكسر الطور الأعلى).",
        "forbid": "لا تُختزل في الشفاء والتطهير (هوية عنصر الضوء وأسلوب Alpha).",
        "counter": "استهداف حلقة الربط لإسقاط التناغم، الإزالة الفردية السريعة، وعزل الوحدات.",
    },
    {
        "key": "Giants", "ar": "العمالقة", "title": "الكتلة والهيمنة الساحقة",
        "sig_short": "ثبات ضد الإزاحة • سحق الحواجز • دعم العمالقة",
        "forbid_short": "ممنوع: الدفاع السلبي فقط / منع عملاق سريع",
        "counter_short": "الإعدام وتآكل الدفاع والسرعة",
        "core": "حضور ثقيل ومهيب يفرض سيطرته على الملعب ويسحق الدفاعات ويدعم بقية العمالقة.",
        "sig": "الثبات ومقاومة الإزاحة (Anchor)، سحق الحواجز، تحويل الحجم/الدفاع لقوة، ومكافآت وجود عمالقة آخرين.",
        "syn": "وجود عملاق آخر أو وحدة ثقيلة، صدام مباشر مع الحواجز أو تحمل ضربات ضخمة.",
        "forbid": "لا تُختزل في دفاع أرضي سلبي، ولا يُمنع وجود عملاق سريع أو داعم حسب دوره القتالي.",
        "counter": "الاستغلال المبكر لقلة عددهم، الإعدام، تآكل الدفاع الأقصى، والانتشار الواسع.",
    },
    {
        "key": "Insects", "ar": "الحشرات", "title": "تكامل وظائف المستعمرة",
        "sig_short": "توزيع أدوار المستعمرة • جيران متكاملون • سرب بسقف",
        "forbid_short": "ممنوع: التشكيل القتالي (محاربون) / كسر الخانات الست",
        "counter_short": "الضرر الجماعي وقفل الخانات",
        "core": "مستعمرة متكاملة الوظائف يتوزع فيها الكشّاف والجندي والملكة ليكمّل كل دور الآخر ضمن سقف الخانات الست.",
        "sig": "مكافآت تكامل الأدوار بين الحشرات، تعزيز الجيران بناءً على وظائفهم، استدعاء محكوم بسقف، والاستفادة من سقوط المستعمرة.",
        "syn": "وجود حشرات بأدوار مكملة أو تجمع مستعمرة (مع احترام سقف الخانات الـ6 ومنع التكاثر اللانهائي).",
        "forbid": "منفصلة عن التشكيل والانضباط للمحاربين، ولا تتحول لاستنساخ أعمى لأسلوب Hive أو نمو الطبيعة.",
        "counter": "الضرر الجماعي (AoE)، قفل الخانات، وإزالة الحشرة المحورية (الملكة/المنسّقة) أولاً.",
    },
    {
        "key": "Beasts", "ar": "الوحوش البرية", "title": "الغريزة والافتراس",
        "sig_short": "تعقب المصاب • إنهاء فريسة واحدة • انتقام غريزي",
        "forbid_short": "ممنوع: التشكيل المنظم (محاربون)",
        "counter_short": "الحواجز والشفاء والتجميد",
        "core": "صيد غريزي يركّز على الفريسة المصابة والمكشوفة وينهيها ثم ينتقم لسقوط أفراد القطيع.",
        "sig": "تعقّب الأهداف المصابة، التركيز على فريسة واحدة لإنهائها، مكافآت الافتراس عند القتل، والانتقام الغريزي.",
        "syn": "وجود عدو مصاب أو مكشوف بلا حماية، قتل هدف، أو سقوط وحش حليف.",
        "forbid": "منفصلة عن التشكيل المنظم للمحاربين (المحارب يتشكّل ليحمي الصف، والوحش يتعقب ليفترس الفريسة).",
        "counter": "الحواجز والاستفزاز لحماية الوحدات المصابة، شفاء الأهداف قبل افتراسها، والتجميد.",
    },
    {
        "key": "Abyssals", "ar": "كائنات الأعماق", "title": "التشويه والابتلاع المحدد",
        "sig_short": "ابتلاع مؤقت (دور واحد) • تشويه خصائص وحالات",
        "forbid_short": "ممنوع: صندوق لكل غريب / Bounce الماء / سرقة Mirage",
        "counter_short": "الحصانة وإنهاء مصدر الابتلاع",
        "core": "محور محدّد من آليتين فقط: الابتلاع المؤقت (Phase-Out/Swallow) والتشويه (Distortion).",
        "sig": "1) الابتلاع المؤقت: إخراج وحدة لدور واحد بلا استهداف/ضرر وعودتها لأول خانة فارغة وإلا لليد بأثر مشروط بلا حلقات. 2) التشويه: قلب خصائص أو تحويل حالة.",
        "syn": "وجود وحدة مبتلَعة/مشوّهة أو عودتها للملعب، تآزر وحدات الأعماق عند حدوث تشويه.",
        "forbid": "ليست صندوقاً لكل مهارة غريبة — لا تسرق Bounce من الماء ولا سرقة/نسخ اليد من Mirage.",
        "counter": "الحصانة من الحالات، إنهاء مصدر الابتلاع، والضغط المباشر السريع.",
    },
    {
        "key": "Hybrids", "ar": "الهجناء", "title": "التآزر المُشغَّل بالتنوّع",
        "sig_short": "تآزر الهجناء عند 2+ عناصر/أدوار • تبديل وضع",
        "forbid_short": "ممنوع: تفوّق على المتخصص / خليط عشوائي بلا تآزر",
        "counter_short": "إسقاط وحدة التنوّع وإيقاع أحادي",
        "core": "منظومة هجينة متماسكة يتقوّى أفرادها ببعضهم البعض كلما تحقّق تنوّع في العناصر أو الأدوار بساحتك.",
        "sig": "مكافآت تآزر بين الهجناء تُفعَّل عند وجود 2+ عناصر أو أدوار مختلفة في الساحة، وتبديل وضع قتالي حسب حالة المعركة.",
        "syn": "وجود هجناء آخرين + تنوّع عنصري أو وظيفي (التنوّع هو المفتاح، والهجناء هم المستفيدون).",
        "forbid": "لا يصبحون أقوى من المتخصص في تخصصه، ولا تتحول مجموعتهم لمجرد خليط عشوائي بلا تآزر هجين.",
        "counter": "فرض إيقاع أحادي شديد، إسقاط الوحدة التي تكمل شرط التنوّع، وتفكيك الترابط.",
    },
]

# ==============================================================================
# 3. COMBAT ROLE PROFILES & POWER BUDGET
# ==============================================================================
COMBAT_ROLE_PROFILES: list[dict[str, str]] = [
    {"key": "Attacker",  "ar": "مهاجم",  "atk": "مرتفع",      "def": "متوسط",       "skill": "متوسطة (ضغط مباشر)",      "rule": "هجوم عالٍ = مهارة مباشرة بلا تعطيل ثقيل مجاني"},
    {"key": "Defender",  "ar": "مدافع",  "atk": "متوسط",      "def": "مرتفع",       "skill": "منخفضة–متوسطة (حماية)",   "rule": "دفاع عالٍ = ضرر محدود أو مشروط بالصمود"},
    {"key": "Assassin",  "ar": "مغتال",  "atk": "مرتفع جداً", "def": "منخفض (هش)",  "skill": "مرتفعة بشروط/مخاطرة",     "rule": "قوة فتك عالية مقابل هشاشة جسدية واضحة"},
    {"key": "Support",   "ar": "دعم",    "atk": "منخفض",      "def": "متوسط",       "skill": "مرتفعة وظيفياً (تآزر)",  "rule": "إحصائيات جسدية أضعف مقابل تضخيم قيمة الحلفاء"},
    {"key": "Disruptor", "ar": "معطّل",  "atk": "منخفض–متوسط","def": "متوسط",       "skill": "مرتفعة تكتيكياً (تعطيل)", "rule": "تعطيل قوي مقابل إحصائيات قتالية أقل"},
    {"key": "Barrier",   "ar": "حاجز",   "atk": "0 (ثابت)",   "def": "مرتفع جداً",  "skill": "باسف فريد + ردع/حماية",   "rule": "لا يهاجم أبداً ولا يكسب هجوماً ولا تخفياً"},
]

_V3_OVERLAP_CHECKS = [
    ("تجميد (الجليد)", ("freeze", "frozen"), {"Ice"}),
    ("عكس ضرر (الأرض)", ("reflect",), {"Earth", "Nature", "Light"}),
    ("إعماء (الرمل)", ("blind",), {"Sand", "Light", "Dark"}),
    ("تآكل دفاع أقصى (الرمل)", ("corrode",), {"Sand", "Dark", "Nature"}),
    ("حرق (النار)", ("burn",), {"Fire", "Light"}),
]


def _extract_ops_text(c: dict[str, Any]) -> str:
    """Inspect real engine ops (not negated text like 'Immune to Freeze') to avoid false positives."""
    parts: list[str] = []
    if c.get("v2_ops_json"):
        try:
            v2o = json.loads(str(c["v2_ops_json"]))
            for p in (v2o.get("passives") or []):
                if isinstance(p, dict) and not str(p.get("kind", "")).startswith("immune"):
                    parts.append(str(p.get("kind", "")) + " " + str(p.get("fx", "")))
            for a in (v2o.get("actives") or []):
                if isinstance(a, dict):
                    parts.append(str(a.get("kind", "")) + " " + str(a.get("fx", "")))
            return " ".join(parts).lower()
        except Exception:
            pass
    for p in (c.get("passives") or []):
        if isinstance(p, dict) and not str(p.get("kind", "")).startswith("immune"):
            parts.append(str(p.get("kind", "")) + " " + str(p.get("fx", "")))
    for a in (c.get("actives") or []):
        if isinstance(a, dict):
            parts.append(str(a.get("kind", "")) + " " + str(a.get("fx", "")))
    return " ".join(parts).lower()


def _is_ab_card(c: dict[str, Any]) -> bool:
    for a in (c.get("actives") or []):
        if isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance_"):
            return True
    return "arm_stance_" in str(c.get("v2_ops_json") or "")


def _is_evolving(c: dict[str, Any]) -> bool:
    if c.get("is_evolving") or c.get("evo_cond"):
        return True
    v2 = str(c.get("v2_ops_json") or "")
    return '"is_evolving": true' in v2 or '"evo_stages"' in v2


def compute_catalog_identity_audit(cards: list[dict[str, Any]]) -> dict[str, Any]:
    """Read-only statistical & identity audit across all 1,500 cards."""
    elem_stats: dict[str, dict[str, Any]] = {}
    tribe_stats: dict[str, dict[str, Any]] = {}
    role_tier_atks: dict[tuple[str, int], list[int]] = defaultdict(list)
    role_tier_defs: dict[tuple[str, int], list[int]] = defaultdict(list)
    role_tier_cards: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)

    axis_counts = Counter()
    outliers: list[dict[str, Any]] = []
    mons_by_el: dict[str, list[dict[str, Any]]] = defaultdict(list)
    mons_by_tr: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for c in cards:
        ctype = str(c.get("type") or c.get("card_type") or "").lower()
        el = str(c.get("element_name") or c.get("element") or "")
        tr = str(c.get("tribe_name") or c.get("tribe") or "")
        role = str(c.get("role_name") or c.get("role") or "")
        raw_t = c.get("tier_num")
        if raw_t is None:
            raw_t = c.get("tier")
        try:
            tier = int(raw_t or 0)
        except (ValueError, TypeError):
            tier = 0
        is_bar = bool(c.get("is_barrier")) or role == "Barrier"
        if is_bar:
            role = "Barrier"

        if ctype == "spell":
            axis_counts["playstyle_spells"] += 1
        elif ctype == "covenant":
            axis_counts["playstyle_covenants"] += 1
        elif ctype == "leader":
            axis_counts["leaders"] += 1
            if tr in TRIBE_AR:
                mons_by_tr[tr].append(c)
        elif ctype == "environment":
            axis_counts["environments"] += 1
        elif ctype == "monster":
            if _is_ab_card(c):
                axis_counts["playstyle_ab"] += 1
            elif _is_evolving(c):
                axis_counts["pending_evolving"] += 1
            elif is_bar:
                axis_counts["pending_barriers"] += 1
            else:
                axis_counts["pending_regular"] += 1

            if el in ELEM_AR:
                mons_by_el[el].append(c)
            if tr in TRIBE_AR and not is_bar:
                mons_by_tr[tr].append(c)
            if role in ROLE_AR and 1 <= tier <= 7:
                atk = int(c.get("atk") or 0)
                deff = int(c.get("def") or 0)
                role_tier_atks[(role, tier)].append(atk)
                role_tier_defs[(role, tier)].append(deff)
                role_tier_cards[(role, tier)].append(c)

            if el in ELEM_AR and not _is_ab_card(c):
                low = _extract_ops_text(c)
                for eff_lbl, kws, allowed in _V3_OVERLAP_CHECKS:
                    if el not in allowed and any(kw in low for kw in kws):
                        outliers.append({
                            "id": int(c.get("id", 0)),
                            "name": str(c.get("name", "")),
                            "kind": "تداخل عنصري",
                            "el": ELEM_AR.get(el, el),
                            "tr": TRIBE_AR.get(tr, "حاجز" if is_bar else tr),
                            "role": ROLE_AR.get(role, role),
                            "tier": f"T{tier}",
                            "stats": f"{int(c.get('atk') or 0)} / {int(c.get('def') or 0)}",
                            "note": f"تستخدم «{eff_lbl}» رغم أن عنصرها [{ELEM_AR[el]}]",
                        })

    for el in ELEMENTS_ORDER:
        lst = mons_by_el[el]
        non_bar = [c for c in lst if not (bool(c.get("is_barrier")) or str(c.get("role_name") or c.get("role") or "") == "Barrier")]
        bars = [c for c in lst if bool(c.get("is_barrier")) or str(c.get("role_name") or c.get("role") or "") == "Barrier"]
        evos = [c for c in non_bar if _is_evolving(c)]
        abs_c = [c for c in lst if _is_ab_card(c)]
        rcnt = Counter(str(c.get("role_name") or c.get("role") or "") for c in non_bar)
        atks = [int(c.get("atk") or 0) for c in non_bar]
        defs = [int(c.get("def") or 0) for c in non_bar]
        el_ov = sum(1 for o in outliers if o["kind"] == "تداخل عنصري" and o["el"] == ELEM_AR[el])
        elem_stats[el] = {
            "total": len(lst), "reg": len(non_bar) - len(evos), "evo": len(evos), "bar": len(bars), "ab": len(abs_c),
            "r_att": rcnt["Attacker"], "r_def": rcnt["Defender"], "r_ass": rcnt["Assassin"],
            "r_sup": rcnt["Support"], "r_dis": rcnt["Disruptor"],
            "atk_avg": f"{sum(atks)/len(atks):.1f}" if atks else "—",
            "atk_range": f"{min(atks)}–{max(atks)}" if atks else "—",
            "def_avg": f"{sum(defs)/len(defs):.1f}" if defs else "—",
            "def_range": f"{min(defs)}–{max(defs)}" if defs else "—",
            "overlaps": el_ov,
        }

    for tr, _ in TRIBES_ORDER:
        lst = mons_by_tr[tr]
        mons = [c for c in lst if str(c.get("type") or c.get("card_type") or "").lower() == "monster"]
        ldrs = [c for c in lst if str(c.get("type") or c.get("card_type") or "").lower() == "leader"]
        evos = [c for c in mons if _is_evolving(c)]
        abs_c = [c for c in mons if _is_ab_card(c)]
        rcnt = Counter(str(c.get("role_name") or c.get("role") or "") for c in mons)
        atks = [int(c.get("atk") or 0) for c in mons]
        defs = [int(c.get("def") or 0) for c in mons]
        vfs = len({str(c.get("visual_family") or "") for c in ldrs if c.get("visual_family")}) or len(ldrs)
        tribe_stats[tr] = {
            "total": len(mons), "reg": len(mons) - len(evos), "evo": len(evos), "ldr": len(ldrs), "vfs": vfs, "ab": len(abs_c),
            "r_att": rcnt["Attacker"], "r_def": rcnt["Defender"], "r_ass": rcnt["Assassin"],
            "r_sup": rcnt["Support"], "r_dis": rcnt["Disruptor"],
            "atk_avg": f"{sum(atks)/len(atks):.1f}" if atks else "—",
            "atk_range": f"{min(atks)}–{max(atks)}" if atks else "—",
            "def_avg": f"{sum(defs)/len(defs):.1f}" if defs else "—",
            "def_range": f"{min(defs)}–{max(defs)}" if defs else "—",
        }

    role_tier_rows: list[dict[str, Any]] = []
    for rk, rar in ROLES_ORDER:
        for t in range(1, 8):
            atks = role_tier_atks[(rk, t)]
            defs = role_tier_defs[(rk, t)]
            if not atks and not defs:
                continue
            med_a = int(round(statistics.median(atks))) if atks else 0
            med_d = int(round(statistics.median(defs))) if defs else 0
            med_sum = max(1.0, float(med_a + med_d))
            out_cnt = 0
            for c in role_tier_cards[(rk, t)]:
                ca = int(c.get("atk") or 0)
                cd = int(c.get("def") or 0)
                ratio = (ca + cd) / med_sum
                if ratio >= 1.45 or ratio <= 0.55:
                    out_cnt += 1
                    el = str(c.get("element_name") or c.get("element") or "")
                    tr = str(c.get("tribe_name") or c.get("tribe") or "")
                    outliers.append({
                        "id": int(c.get("id", 0)),
                        "name": str(c.get("name", "")),
                        "kind": "شذوذ إحصائي",
                        "el": ELEM_AR.get(el, el),
                        "tr": TRIBE_AR.get(tr, "حاجز" if rk == "Barrier" else tr),
                        "role": rar,
                        "tier": f"T{t}",
                        "stats": f"{ca} / {cd}",
                        "note": f"المجموع {ca+cd} مقابل وسيط الدور/التاير {int(round(med_sum))} ({int(round(ratio*100))}%)",
                    })
            role_tier_rows.append({
                "role_en": rk, "role_ar": rar, "tier": t,
                "count": len(role_tier_cards[(rk, t)]),
                "atk_min": min(atks), "atk_med": med_a, "atk_avg": f"{sum(atks)/len(atks):.1f}", "atk_max": max(atks),
                "def_min": min(defs), "def_med": med_d, "def_avg": f"{sum(defs)/len(defs):.1f}", "def_max": max(defs),
                "budget_med": int(round(med_a + med_d)),
                "outliers": out_cnt,
            })

    outliers.sort(key=lambda x: (0 if x["kind"] == "شذوذ إحصائي" else 1, x["id"]))
    return {
        "axis_counts": axis_counts,
        "elem_stats": elem_stats,
        "tribe_stats": tribe_stats,
        "role_tier_rows": role_tier_rows,
        "outliers": outliers,
    }


# ==============================================================================
# 4. CLEAN DARK-THEMED ORGANIZED TKINTER TABLES & DETAIL CARDS
# ==============================================================================
class IdentityMatrixPanel:
    """Self-contained Read-Only Audit tab with clean dark-theme tables & structured detail cards."""

    def __init__(self, parent: tk.Widget, bg_dark: str, bg_panel: str, border_subtle: str, gold: str) -> None:
        self.bg_dark = bg_dark
        self.bg_panel = bg_panel
        self.border = border_subtle
        self.gold = gold
        self.audit: dict[str, Any] = {}
        self.active_sub = "elements"
        self.active_role_filter = "ALL"
        self.active_outlier_filter = "ALL"

        # Configure unified Dark-Theme Treeview style matching Card_Balance_Studio
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Matrix.Treeview",
            background="#0F172A",
            foreground="#F1F5F9",
            fieldbackground="#0F172A",
            rowheight=32,
            font=("Segoe UI", 10),
            bordercolor=border_subtle,
            borderwidth=1,
        )
        style.configure(
            "Matrix.Treeview.Heading",
            background="#1E293B",
            foreground=gold,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(6, 7),
        )
        style.map(
            "Matrix.Treeview",
            background=[("selected", "#1D4ED8")],
            foreground=[("selected", "#FFFFFF")],
        )

        self.frame = tk.Frame(parent, bg=bg_dark)

        # Outer Vertical Scrollable Canvas so the entire tab scrolls smoothly down!
        scroll_wrap = tk.Frame(self.frame, bg=bg_dark)
        scroll_wrap.pack(fill=tk.BOTH, expand=True)
        self.scroll_canvas = tk.Canvas(scroll_wrap, bg=bg_dark, highlightthickness=0, bd=0)
        main_vsb = ttk.Scrollbar(scroll_wrap, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=main_vsb.set)
        main_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.inner_frame = tk.Frame(self.scroll_canvas, bg=bg_dark)
        self._canvas_win = self.scroll_canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        self.inner_frame.bind(
            "<Configure>",
            lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")),
        )
        self.scroll_canvas.bind(
            "<Configure>",
            lambda e: self.scroll_canvas.itemconfig(self._canvas_win, width=e.width),
        )

        # Top KPI Summary Strip (4 clean KPI boxes)
        kpi_bar = tk.Frame(self.inner_frame, bg=bg_dark)
        kpi_bar.pack(fill=tk.X, padx=12, pady=(4, 6))
        self.kpi_cards: dict[str, tk.Label] = {}
        for k_id, k_title, k_bg, k_fg in [
            ("mode",  "وضع التاب",               "#1E293B", gold),
            ("ps",    "محور الأساليب (مكتمل)",   "#064E3B", "#6EE7B7"),
            ("et",    "محور العناصر والعشائر",   "#1E3A8A", "#93C5FD"),
            ("flags", "ملاحظات التدقيق اليدوي",  "#450A0A", "#FCA5A5"),
        ]:
            box = tk.Frame(kpi_bar, bg=k_bg, highlightbackground=border_subtle, highlightthickness=1)
            box.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=3)
            tk.Label(box, text=f"\u200f{k_title}", bg=k_bg, fg="#CBD5E1", font=("Segoe UI", 8, "bold"), anchor="e").pack(fill=tk.X, padx=10, pady=(4, 0))
            val = tk.Label(box, text="—", bg=k_bg, fg=k_fg, font=("Segoe UI", 10, "bold"), anchor="e")
            val.pack(fill=tk.X, padx=10, pady=(0, 5))
            self.kpi_cards[k_id] = val
        self.kpi_cards["mode"].config(text="\u200f🔒 قراءة وتدقيق فقط — دستور V3")

        # 4 Sub-Tab Buttons (RTL)
        sub_bar = tk.Frame(self.inner_frame, bg=bg_dark)
        sub_bar.pack(fill=tk.X, padx=12, pady=(0, 6))
        self.sub_btns: dict[str, tk.Button] = {}
        self.sub_frames: dict[str, tk.Frame] = {}
        for sk, slbl in [
            ("elements", "1. جدول عقائد العناصر (10)"),
            ("tribes",   "2. جدول عقائد العشائر (10)"),
            ("roles",    "3. جدول الأدوار وميزانية القوة"),
            ("audit",    "4. جداول تدقيق الـ1,500 بطاقة"),
        ]:
            b = tk.Button(
                sub_bar, text=f"\u200f{slbl}", command=lambda k=sk: self.select_sub(k),
                bg=bg_panel, fg="#E2E8F0", font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT, bd=0, padx=16, pady=8, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=3)
            self.sub_btns[sk] = b

        self.sub_container = tk.Frame(self.inner_frame, bg=bg_dark)
        self.sub_container.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 14))

        self._build_elements_sub()
        self._build_tribes_sub()
        self._build_roles_sub()
        self._build_audit_sub()
        self.select_sub("elements")

    def _mk_tree(self, parent: tk.Widget, cols: list[tuple[str, str, int, str, bool]], height: int = 10) -> ttk.Treeview:
        wrap = tk.Frame(parent, bg=self.bg_dark, highlightbackground=self.border, highlightthickness=1)
        wrap.pack(fill=tk.BOTH, expand=True)
        col_ids = [c[0] for c in cols]
        tree = ttk.Treeview(wrap, columns=col_ids, show="headings", style="Matrix.Treeview", height=height)
        for cid, heading, w, anch, st in cols:
            tree.heading(cid, text=f"\u200f{heading}")
            tree.column(cid, width=w, minwidth=max(45, w - 20), anchor=anch, stretch=st)
        tree.tag_configure("even", background="#0F172A", foreground="#F1F5F9")
        tree.tag_configure("odd",  background="#142033", foreground="#F1F5F9")
        tree.tag_configure("warn", background="#3B1219", foreground="#FECACA")
        tree.tag_configure("ok",   background="#0B2E26", foreground="#A7F3D0")
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.LEFT, fill=tk.Y)
        tree.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        return tree

    def _mk_structured_cards(self, parent: tk.Widget, fields: list[tuple[str, str, str]]) -> tuple[tk.Label, dict[str, tk.Label]]:
        """Creates a clean 2-row × 3-column grid of structured RTL cards (no cramped wall of text!)."""
        outer = tk.Frame(parent, bg=self.bg_panel, highlightbackground=self.gold, highlightthickness=1)
        outer.pack(fill=tk.X, pady=(8, 0))
        hdr = tk.Label(outer, text="", bg="#1E293B", fg=self.gold, font=("Segoe UI", 11, "bold"), anchor="e", padx=14, pady=6)
        hdr.pack(fill=tk.X)
        grid = tk.Frame(outer, bg=self.bg_panel)
        grid.pack(fill=tk.X, padx=8, pady=8)
        n_cols = 3
        for c_i in range(n_cols):
            grid.columnconfigure(c_i, weight=1, uniform="cardcol")
        lbls: dict[str, tk.Label] = {}
        for idx, (fkey, ftitle, accent) in enumerate(fields):
            r = idx // n_cols
            c = (n_cols - 1) - (idx % n_cols)  # RTL column placement
            card = tk.Frame(grid, bg="#0B1220", highlightbackground=self.border, highlightthickness=1)
            card.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)
            tk.Label(card, text=f"\u200f{ftitle}", bg="#172033", fg=accent, font=("Segoe UI", 9, "bold"), anchor="e", padx=10, pady=4).pack(fill=tk.X)
            v = tk.Label(card, text="", bg="#0B1220", fg="#F1F5F9", font=("Segoe UI", 9), anchor="ne", justify=tk.RIGHT, wraplength=390, padx=10, pady=6)
            v.pack(fill=tk.BOTH, expand=True)
            lbls[fkey] = v
        return hdr, lbls

    # --- SUB-TAB 1: ELEMENTAL DOCTRINES ---
    def _build_elements_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        cols = [
            ("arena",  "حالة البيئة والقيد", 220, "e", True),
            ("forbid", "التداخل الممنوع", 250, "e", True),
            ("sig",    "الآليات المميزة (مختصر)", 290, "e", True),
            ("title",  "العقيدة القتالية", 170, "center", False),
            ("ar",     "العنصر", 90, "center", False),
        ]
        self.el_tree = self._mk_tree(fr, cols, height=10)
        for idx, d in enumerate(ELEMENTAL_DOCTRINES):
            tag = "warn" if "⚠️" in d["arena_short"] else ("even" if idx % 2 == 0 else "odd")
            self.el_tree.insert("", tk.END, iid=str(idx), values=(d["arena_short"], d["forbid_short"], d["sig_short"], d["title"], d["ar"]), tags=(tag,))

        self.el_hdr, self.el_cards = self._mk_structured_cards(fr, [
            ("core",    "1. الهوية الأساسية (Core Identity)", "#38BDF8"),
            ("sig",     "2. الآليات المميزة (Signature Mechanics)", "#FBBF24"),
            ("syn",     "3. شروط التآزر (Synergy Conditions)", "#34D399"),
            ("forbid",  "4. التداخل الممنوع (Forbidden Overlap)", "#FB7185"),
            ("counter", "5. طرق المواجهة (Counterplay)", "#C084FC"),
            ("arena",   "6. البيئة والقيد الهندسي (Arena Guardrail)", "#FDBA74"),
        ])
        self.el_tree.bind("<<TreeviewSelect>>", self._on_el_select)
        self.el_tree.selection_set("0")
        self._show_el_detail(0)
        self.sub_frames["elements"] = fr

    def _on_el_select(self, _evt=None) -> None:
        sel = self.el_tree.selection()
        if sel:
            self._show_el_detail(int(sel[0]))

    def _show_el_detail(self, idx: int) -> None:
        d = ELEMENTAL_DOCTRINES[idx]
        self.el_hdr.config(text=f"\u200fعنصر {d['ar']} ({d['key']}) — {d['title']}")
        for k, lbl in self.el_cards.items():
            lbl.config(text=f"\u200f{d[k]}")

    # --- SUB-TAB 2: TRIBAL DOCTRINES ---
    def _build_tribes_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        cols = [
            ("counter", "طريقة المواجهة", 200, "e", True),
            ("forbid",  "التداخل الممنوع", 260, "e", True),
            ("sig",     "الآليات الجماعية (مختصر)", 300, "e", True),
            ("title",   "فلسفة الترابط", 175, "center", False),
            ("ar",      "العشيرة", 115, "center", False),
        ]
        self.tr_tree = self._mk_tree(fr, cols, height=10)
        for idx, d in enumerate(TRIBAL_DOCTRINES):
            tag = "even" if idx % 2 == 0 else "odd"
            self.tr_tree.insert("", tk.END, iid=str(idx), values=(d["counter_short"], d["forbid_short"], d["sig_short"], d["title"], d["ar"]), tags=(tag,))

        self.tr_hdr, self.tr_cards = self._mk_structured_cards(fr, [
            ("core",    "1. الهوية الأساسية (Core Identity)", "#38BDF8"),
            ("sig",     "2. الآليات الجماعية (Signature Mechanics)", "#FBBF24"),
            ("syn",     "3. شروط التآزر (Synergy Conditions)", "#34D399"),
            ("forbid",  "4. التداخل الممنوع (Forbidden Overlap)", "#FB7185"),
            ("counter", "5. طرق المواجهة (Counterplay)", "#C084FC"),
            ("note",    "6. قاعدة الإحصائيات", "#94A3B8"),
        ])
        self.tr_tree.bind("<<TreeviewSelect>>", self._on_tr_select)
        self.tr_tree.selection_set("0")
        self._show_tr_detail(0)
        self.sub_frames["tribes"] = fr

    def _on_tr_select(self, _evt=None) -> None:
        sel = self.tr_tree.selection()
        if sel:
            self._show_tr_detail(int(sel[0]))

    def _show_tr_detail(self, idx: int) -> None:
        d = TRIBAL_DOCTRINES[idx]
        self.tr_hdr.config(text=f"\u200fعشيرة {d['ar']} ({d['key']}) — {d['title']}")
        for k, lbl in self.tr_cards.items():
            if k == "note":
                lbl.config(text="\u200fالإحصائيات (ATK/DEF) لا تتبع العشيرة؛ يحددها الدور القتالي والتاير فقط (يُسمح بساحر قتالي أو محارب داعم أو عملاق سريع).")
            else:
                lbl.config(text=f"\u200f{d[k]}")

    # --- SUB-TAB 3: COMBAT ROLES & POWER BUDGET ---
    def _build_roles_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        tk.Label(
            fr, text="\u200fالجدول (أ): ملفات الأدوار القتالية الستة وميزانية القوة",
            bg=self.bg_dark, fg=self.gold, font=("Segoe UI", 10, "bold"), anchor="e",
        ).pack(fill=tk.X, pady=(0, 4))
        top_box = tk.Frame(fr, bg=self.bg_dark)
        top_box.pack(fill=tk.X)
        self.role_prof_tree = self._mk_tree(top_box, [
            ("rule",  "القاعدة الحاكمة لميزانية القوة", 340, "e", True),
            ("skill", "ميزانية المهارة", 190, "center", False),
            ("def",   "ملف DEF", 115, "center", False),
            ("atk",   "ملف ATK", 115, "center", False),
            ("ar",    "الدور القتالي", 110, "center", False),
        ], height=6)
        for idx, p in enumerate(COMBAT_ROLE_PROFILES):
            self.role_prof_tree.insert("", tk.END, values=(p["rule"], p["skill"], p["def"], p["atk"], p["ar"]), tags=("even" if idx % 2 == 0 else "odd",))

        # Filter bar for Role × Tier live table
        flt = tk.Frame(fr, bg=self.bg_dark)
        flt.pack(fill=tk.X, pady=(10, 4))
        tk.Label(flt, text="\u200fالجدول (ب): توزيع المحرك الفعلي (دور × تاير) — فلتر الدور:", bg=self.bg_dark, fg="#93C5FD", font=("Segoe UI", 10, "bold")).pack(side=tk.RIGHT, padx=(0, 8))
        self.role_flt_btns: dict[str, tk.Button] = {}
        for rk, rlbl in [("ALL", "الكل")] + list(ROLES_ORDER):
            b = tk.Button(
                flt, text=f"\u200f{rlbl}", command=lambda k=rk: self._set_role_filter(k),
                bg=self.bg_panel, fg="#CBD5E1", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=3, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=2)
            self.role_flt_btns[rk] = b

        bot_box = tk.Frame(fr, bg=self.bg_dark)
        bot_box.pack(fill=tk.BOTH, expand=True)
        self.role_tier_tree = self._mk_tree(bot_box, [
            ("out",   "شذوذ",    75, "center", False),
            ("bmed",  "وسيط المجموع", 95, "center", False),
            ("dmax",  "أعلى DEF", 78, "center", False),
            ("davg",  "متوسط DEF", 82, "center", False),
            ("dmed",  "وسيط DEF", 78, "center", False),
            ("dmin",  "أدنى DEF", 78, "center", False),
            ("amax",  "أعلى ATK", 78, "center", False),
            ("aavg",  "متوسط ATK", 82, "center", False),
            ("amed",  "وسيط ATK", 78, "center", False),
            ("amin",  "أدنى ATK", 78, "center", False),
            ("cnt",   "العدد",    65, "center", False),
            ("tier",  "التاير",   60, "center", False),
            ("role",  "الدور",    90, "center", True),
        ], height=11)
        self._style_role_flt()
        self.sub_frames["roles"] = fr

    def _set_role_filter(self, rk: str) -> None:
        self.active_role_filter = rk
        self._style_role_flt()
        self._render_role_tier_rows()

    def _style_role_flt(self) -> None:
        for k, b in self.role_flt_btns.items():
            sel = (k == self.active_role_filter)
            b.config(bg="#2563EB" if sel else self.bg_panel, fg="#FFFFFF" if sel else "#CBD5E1")

    def _render_role_tier_rows(self) -> None:
        self.role_tier_tree.delete(*self.role_tier_tree.get_children())
        rows = self.audit.get("role_tier_rows") or []
        idx = 0
        for r in rows:
            if self.active_role_filter != "ALL" and r["role_en"] != self.active_role_filter:
                continue
            tag = "warn" if r["outliers"] > 0 else ("even" if idx % 2 == 0 else "odd")
            self.role_tier_tree.insert("", tk.END, values=(
                f"{r['outliers']} ⚠️" if r["outliers"] > 0 else "0 ✅",
                r["budget_med"],
                r["def_max"], r["def_avg"], r["def_med"], r["def_min"],
                r["atk_max"], r["atk_avg"], r["atk_med"], r["atk_min"],
                r["count"], f"T{r['tier']}", r["role_ar"],
            ), tags=(tag,))
            idx += 1

    # --- SUB-TAB 4: 1,500-CARD CATALOG AUDIT ---
    def _build_audit_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        sw = tk.Frame(fr, bg=self.bg_dark)
        sw.pack(fill=tk.X, pady=(0, 6))
        self.audit_view_btns: dict[str, tk.Button] = {}
        self.audit_view_frames: dict[str, tk.Frame] = {}
        for vk, vlbl in [
            ("by_elem",  "جدول العناصر (10)"),
            ("by_tribe", "جدول العشائر (10)"),
            ("outliers", "جدول الرصد اليدوي (شذوذ وتداخل)"),
        ]:
            b = tk.Button(
                sw, text=f"\u200f{vlbl}", command=lambda k=vk: self._select_audit_view(k),
                bg=self.bg_panel, fg="#CBD5E1", font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT, padx=14, pady=6, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=3)
            self.audit_view_btns[vk] = b

        self.audit_body = tk.Frame(fr, bg=self.bg_dark)
        self.audit_body.pack(fill=tk.BOTH, expand=True)

        # Table A: Elements (10) — Clean individual columns!
        fe = tk.Frame(self.audit_body, bg=self.bg_dark)
        self.aud_el_tree = self._mk_tree(fe, [
            ("ov",    "تداخل عنصري", 95, "center", False),
            ("drng",  "نطاق DEF",    85, "center", False),
            ("davg",  "متوسط DEF",   85, "center", False),
            ("arng",  "نطاق ATK",    85, "center", False),
            ("aavg",  "متوسط ATK",   85, "center", False),
            ("r_dis", "معطّل",       55, "center", False),
            ("r_sup", "دعم",         55, "center", False),
            ("r_ass", "مغتال",       55, "center", False),
            ("r_def", "مدافع",       55, "center", False),
            ("r_att", "مهاجم",       55, "center", False),
            ("ab",    "A/B",         50, "center", False),
            ("bar",   "حواجز",       55, "center", False),
            ("evo",   "متطورة",      60, "center", False),
            ("reg",   "عادية",       55, "center", False),
            ("el",    "العنصر",      85, "center", True),
        ], height=12)
        self.audit_view_frames["by_elem"] = fe

        # Table B: Tribes (10) — Clean individual columns!
        ft = tk.Frame(self.audit_body, bg=self.bg_dark)
        self.aud_tr_tree = self._mk_tree(ft, [
            ("drng",  "نطاق DEF",    85, "center", False),
            ("davg",  "متوسط DEF",   85, "center", False),
            ("arng",  "نطاق ATK",    85, "center", False),
            ("aavg",  "متوسط ATK",   85, "center", False),
            ("r_dis", "معطّل",       55, "center", False),
            ("r_sup", "دعم",         55, "center", False),
            ("r_ass", "مغتال",       55, "center", False),
            ("r_def", "مدافع",       55, "center", False),
            ("r_att", "مهاجم",       55, "center", False),
            ("vfs",   "فصائل",       55, "center", False),
            ("ldr",   "قادة",        50, "center", False),
            ("ab",    "A/B",         50, "center", False),
            ("evo",   "متطورة",      60, "center", False),
            ("reg",   "عادية",       55, "center", False),
            ("tr",    "العشيرة",     110, "center", True),
        ], height=12)
        self.audit_view_frames["by_tribe"] = ft

        # Table C: Outliers & Identity Overlaps (with live kind filter)
        fo = tk.Frame(self.audit_body, bg=self.bg_dark)
        of_bar = tk.Frame(fo, bg=self.bg_dark)
        of_bar.pack(fill=tk.X, pady=(0, 5))
        tk.Label(of_bar, text="\u200fتصفية الرصد:", bg=self.bg_dark, fg="#94A3B8", font=("Segoe UI", 9, "bold")).pack(side=tk.RIGHT, padx=(0, 8))
        self.out_flt_btns: dict[str, tk.Button] = {}
        for ok_k, ok_lbl in [("ALL", "الكل"), ("شذوذ إحصائي", "شذوذ إحصائي فقط"), ("تداخل عنصري", "تداخل عنصري فقط")]:
            b = tk.Button(
                of_bar, text=f"\u200f{ok_lbl}", command=lambda k=ok_k: self._set_outlier_filter(k),
                bg=self.bg_panel, fg="#CBD5E1", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=3, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=2)
            self.out_flt_btns[ok_k] = b

        self.aud_out_tree = self._mk_tree(fo, [
            ("note",  "سبب الملاحظة (للمراجعة اليدوية)", 360, "e", True),
            ("stats", "ATK / DEF", 90, "center", False),
            ("tier",  "التاير",    60, "center", False),
            ("role",  "الدور",     75, "center", False),
            ("tr",    "العشيرة",   100, "center", False),
            ("el",    "العنصر",    75, "center", False),
            ("kind",  "نوع الرصد", 110, "center", False),
            ("name",  "البطاقة",   185, "e", False),
            ("id",    "ID",        60, "center", False),
        ], height=15)
        self._style_out_flt()
        self.audit_view_frames["outliers"] = fo

        self._select_audit_view("by_elem")
        self.sub_frames["audit"] = fr

    def _set_outlier_filter(self, kind: str) -> None:
        self.active_outlier_filter = kind
        self._style_out_flt()
        self._render_outliers()

    def _style_out_flt(self) -> None:
        for k, b in self.out_flt_btns.items():
            sel = (k == self.active_outlier_filter)
            b.config(bg="#2563EB" if sel else self.bg_panel, fg="#FFFFFF" if sel else "#CBD5E1")

    def _render_outliers(self) -> None:
        self.aud_out_tree.delete(*self.aud_out_tree.get_children())
        idx = 0
        for o in (self.audit.get("outliers") or []):
            if self.active_outlier_filter != "ALL" and o["kind"] != self.active_outlier_filter:
                continue
            tag = "warn" if o["kind"] == "شذوذ إحصائي" else ("even" if idx % 2 == 0 else "odd")
            self.aud_out_tree.insert("", tk.END, values=(
                o["note"], o["stats"], o["tier"], o["role"], o["tr"], o["el"], o["kind"], o["name"], f"#{o['id']}",
            ), tags=(tag,))
            idx += 1

    def select_sub(self, key: str) -> None:
        self.active_sub = key
        for fr in self.sub_frames.values():
            fr.pack_forget()
        self.sub_frames[key].pack(fill=tk.BOTH, expand=True)
        for k, b in self.sub_btns.items():
            sel = (k == key)
            b.config(
                bg="#1E293B" if sel else self.bg_panel,
                fg=self.gold if sel else "#CBD5E1",
                highlightthickness=2 if sel else 1,
                highlightbackground=self.gold if sel else self.border,
            )
        self.scroll_canvas.yview_moveto(0.0)
        self.inner_frame.update_idletasks()
        self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))

    def _select_audit_view(self, key: str) -> None:
        for fr in self.audit_view_frames.values():
            fr.pack_forget()
        self.audit_view_frames[key].pack(fill=tk.BOTH, expand=True)
        for k, b in self.audit_view_btns.items():
            sel = (k == key)
            b.config(bg="#0E4A3D" if sel else self.bg_panel, fg="#6EE7B7" if sel else "#CBD5E1")

    def refresh(self, cards: list[dict[str, Any]]) -> None:
        self.audit = compute_catalog_identity_audit(cards)
        ac = self.audit["axis_counts"]
        ps_tot = ac["playstyle_spells"] + ac["playstyle_covenants"] + ac["playstyle_ab"] + ac["leaders"]
        et_tot = ac["pending_evolving"] + ac["pending_regular"] + ac["pending_barriers"]
        n_stat = sum(1 for o in self.audit["outliers"] if o["kind"] == "شذوذ إحصائي")
        n_ov = sum(1 for o in self.audit["outliers"] if o["kind"] == "تداخل عنصري")

        self.kpi_cards["ps"].config(text=f"\u200f{ps_tot} بطاقة (300 سحر + 80 عهد + 100 A/B + 80 قائد)")
        self.kpi_cards["et"].config(text=f"\u200f{et_tot} بطاقة (80 متطورة + 730 عادية + 120 حاجز)")
        self.kpi_cards["flags"].config(text=f"\u200f{n_stat} شذوذ إحصائي  |  {n_ov} تداخل عنصري")

        self._render_role_tier_rows()

        self.aud_el_tree.delete(*self.aud_el_tree.get_children())
        for idx, el in enumerate(ELEMENTS_ORDER):
            s = self.audit["elem_stats"][el]
            tag = "warn" if s["overlaps"] >= 15 else ("even" if idx % 2 == 0 else "odd")
            self.aud_el_tree.insert("", tk.END, values=(
                f"{s['overlaps']} ⚠️" if s["overlaps"] > 0 else "0 ✅",
                s["def_range"], s["def_avg"], s["atk_range"], s["atk_avg"],
                s["r_dis"], s["r_sup"], s["r_ass"], s["r_def"], s["r_att"],
                s["ab"], s["bar"], s["evo"], s["reg"], ELEM_AR[el],
            ), tags=(tag,))

        self.aud_tr_tree.delete(*self.aud_tr_tree.get_children())
        for idx, (tr, tar) in enumerate(TRIBES_ORDER):
            s = self.audit["tribe_stats"][tr]
            self.aud_tr_tree.insert("", tk.END, values=(
                s["def_range"], s["def_avg"], s["atk_range"], s["atk_avg"],
                s["r_dis"], s["r_sup"], s["r_ass"], s["r_def"], s["r_att"],
                s["vfs"], s["ldr"], s["ab"], s["evo"], s["reg"], tar,
            ), tags=("even" if idx % 2 == 0 else "odd",))

        self._render_outliers()
        self.audit_view_btns["outliers"].config(text=f"\u200fجدول الرصد اليدوي ({n_stat + n_ov})")
