#!/usr/bin/env python3
"""
Card Identity & Combat Matrix Module (Read-Only Audit Mode) — V3 Constitution
Permanent helper for Card_Balance_Studio.py:
  1. Elemental Doctrines (10 Elements × 5 mandatory fields + Arena Guardrails)
  2. Tribal Doctrines (10 Tribes × 5 mandatory fields)
  3. Combat Role Profiles & Tier×Role Power Budget (ATK/DEF Min/Med/Avg/Max)
  4. Live 1,500-Card Catalog Identity Audit (Elements / Tribes / Statistical & Identity Outliers)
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
# 1. ELEMENTAL DOCTRINES V3 (10 Elements × 5 Mandatory Fields + Arena Guardrail)
# ==============================================================================
ELEMENTAL_DOCTRINES: list[dict[str, str]] = [
    {
        "key": "Fire", "ar": "النار", "title": "التدمير والتصعيد",
        "core": "التحطيم القتالي والتصعيد السريع لكسر دفاعات الخصم وحواجزه قبل استقراره.",
        "sig": "تحطيم الحواجز والدفاعات، انفجارات الضرر عند الاشتباك أو الموت، تصعيد الضغط القتالي والحرق الموضعي.",
        "syn": "استمرار الهجوم، تحطيم حاجز أو إلحاق ضرر متتالٍ في نفس الدور، وجود وحدات نارية متصاعدة.",
        "forbid": "لا تحتكر صفقات دفع الصحة الإرادية (للشياطين) ولا تتحول لنسخة سحرية بحتة من أسلوب Pyro.",
        "counter": "إبطاء الإيقاع بالتجميد، الشفاء المستمر، امتصاص الصدمات، وكسر زخمها المبكر.",
        "arena": "الواقع: +ATK متصاعد للوحوش النارية | القيد: مقبول للمراقبة (لا يُغني عن هوية التحطيم بدون البيئة).",
    },
    {
        "key": "Ice", "ar": "الجليد", "title": "السيطرة وتجميد الإيقاع",
        "core": "إبطاء الخصم وكسر توقيت قراراته وحرمانه من تنفيذ خطته كما يريد.",
        "sig": "التجميد (Freeze)، خفض الهجوم (Weaken)، تعطيل المبادرة، وفرض عقوبات عند هجوم الخصم.",
        "syn": "استهداف وحدات مجمّدة أو مضعّفة، صمود وحدات الجليد دون فقدان التشكيل.",
        "forbid": "لا يستخدم عكس الضرر كهوية رئيسية (للأرض)، ولا ينافس الطبيعة في جذور النمو.",
        "counter": "التطهير (Cleanse)، الحصانة من الحالات، والضغط بالسحر المباشر الذي لا يعتمد على الهجوم القتالي.",
        "arena": "الواقع: عكس ضرر +4/+8/+12% + تبطيء | القيد: فصل عكس الضرر عن هوية الجليد ومراجعة البيئة نحو الإبطاء.",
    },
    {
        "key": "Water", "ar": "الماء", "title": "التكيّف وامتصاص الصدمات",
        "core": "امتصاص اندفاع الخصم وتشتيت تشكيلته بإعادة الوحدات وتحويل هجماته لتفوق في الموارد.",
        "sig": "إعادة الوحدات والبطاقات لليد (Bounce)، امتصاص وتخفيف الصدمات، استعادة التوازن والموارد/الحياة.",
        "syn": "تلقّي صدمات دون موت، تنفيذ إعادة لليد، تدوير البطاقات والموارد.",
        "forbid": "لا يبتلع الوحدات خارج الملعب بعقد Swallow (للأعماق)، ولا يبني قلاعاً ثابتة كالأرض.",
        "counter": "الضرر الدوري (DoT) الذي يتجاوز تخفيف الضربات، الضربات الفردية الضخمة، والضغط على حجم اليد.",
        "arena": "الواقع: تقليل الضرر غير الدوري -4/-8/-12 (حد أدنى 1) | القيد المقترح: اختبار الضربات المتعددة (وسقف نسبي 50% إن تطرف).",
    },
    {
        "key": "Earth", "ar": "الأرض", "title": "التحصين والثبات المكاني",
        "core": "بناء خط دفاع راسخ يحمي الجيران ويسيطر على مناطق الملعب ويحوّل الصمود لقوة.",
        "sig": "الدروع وحماية الوحدات المجاورة، الاستفزاز (Taunt)، عكس الضرر الموضعي، وتحويل الدفاع إلى ضرر قتالي.",
        "syn": "وجود وحدات أرضية متجاورة أو حواجز صامدة، الحفاظ على مواقع ثابتة دون حركة.",
        "forbid": "لا تستنسخ امتصاص الماء المرن، ولا تحتكر سحق الحواجز والكتلة الفردية (للعمالقة).",
        "counter": "تآكل الدفاع الأقصى (Corrode)، اختراق/تجاوز الحواجز، الصمت، وتفكيك التمركز.",
        "arena": "الواقع: عكس ضرر +6/+12/+18% + دفاع إضافي | القيد: منضبط ومتوافق مع عقيدة التحصين.",
    },
    {
        "key": "Air", "ar": "الهواء", "title": "الحركة والمبادرة",
        "core": "أصعب عنصر يمكن الإمساك بوحداته — المبادرة السريعة وتغيير المواقع وتجاوز الخطوط.",
        "sig": "التنقل وتبديل الخانات (Swap)، المبادرة والهجوم السريع (Haste/Double Strike)، تجاوز الحواجز، مراوغة بسقف.",
        "syn": "تبديل الخانة، المبادرة بالهجوم أولاً، استغلال الخانات الفارغة والمكشوفة.",
        "forbid": "لا يحتكر التآكل أو الإعماء (للرمل)، ولا تُترك مراوغته تتراكم بلا سقف عشوائياً.",
        "counter": "السحر والمهارات المباشرة (لا تخضع للمراوغة)، الضرر الجماعي (AoE)، وتقييد الحركة (Root).",
        "arena": "الواقع: مراوغة +6/+12/+18% | القيد المقترح: تثبيت سقف عالمي للمراوغة (<= 50%) لمنع العشوائية.",
    },
    {
        "key": "Electric", "ar": "الكهرباء", "title": "الشحن والانفجار المتسلسل",
        "core": "مراكمة الشحنات عبر أفعال متتابعة ثم تفريغ طاقة متسلسلة في لحظة حاسمة.",
        "sig": "سلاسل الضرر (Chain/Splash)، تراكم الشحنات، الضربات المتتابعة السريعة، وتفريغ الطاقة المجمّعة.",
        "syn": "تنفيذ عدة أفعال/ضربات في نفس الدور، وجود وحدات كهربائية مشحونة معاً.",
        "forbid": "لا تتحول لمصنع مانا مجانية بلا سقف يكسر اقتصاد اللعبة.",
        "counter": "تقليل الضرر المسطح ضد الضربات المتعددة، ضرائب اللعب المتكرر (Overplay Tax)، واستنزاف اليد.",
        "arena": "الواقع: خصم -1/-2/-3 مانا لكل وحش كهرباء حتى 0 | القيد المقترح: حد أدنى 1 مانا + أول وحشين كهرباء/دور.",
    },
    {
        "key": "Nature", "ar": "الطبيعة", "title": "النمو والتجدد المشروط",
        "core": "البقاء والتكيّف مع طول المعركة عبر نمو مشروط بسقف وتجدد مستمر وجذور تحمي النمو.",
        "sig": "نمو الوحدات بشروط وسقف واضح، التجدد (Regenerate)، الجذور الدفاعية المرتبطة بالنمو، والتصاعد المتدرج.",
        "syn": "بقاء الوحدة حية عبر الأدوار، تحقق شروط النمو (تجدد، حماية، طول المعركة).",
        "forbid": "لا تحتكر الأمراض والسموم (لـViper)، ولا التكاثر العددي (لـHive والحشرات)، ولا نمواً دائماً بلا سقف.",
        "counter": "الإعدام (Execute)، إزالة التعزيزات (Dispel)، الصمت، والضغط المبكر قبل نضج النمو.",
        "arena": "الواقع: +4/+8/+12 دفاع دائم لكل وحش طبيعة بلا سقف | القيد المقترح: سقف تراكمي (+12/+24/+36) أو أضعف حليفين/دور.",
    },
    {
        "key": "Sand", "ar": "الرمل", "title": "التآكل التدريجي وحرمان الخصم",
        "core": "استنزاف بطيء لا يرحم — كلما طالت المواجهة يفقد الخصم دفاعه الأقصى ودقته ومزاياه وسيطرته.",
        "sig": "تآكل الدفاع الأقصى (Corrode)، إفساد الدقة (Blind)، قفل/تضييق الخانات، وتجريد الخصم من مزاياه تدريجياً.",
        "syn": "استمرار المعركة عبر جولات متتالية، وجود أهداف متآكلة الدفاع أو خانات مغلقة.",
        "forbid": "لا يأخذ مراوغة الهواء ولا دفاع الأرض الخام ولا يتحول لعنصر تعطيل شامل (محوره التآكل والحرمان).",
        "counter": "التطهير، الضغط السريع المباشر على القائد، وإنهاء المعركة قبل تراكم التآكل.",
        "arena": "الواقع: مراوغة +5–15% + دفاع +3–9 | القيد المقترح: سقف مراوغة <=50% وتوجيه ميزة الرمل نحو التآكل.",
    },
    {
        "key": "Light", "ar": "الضوء", "title": "الحماية والتطهير والإنقاذ",
        "core": "منع انهيار المجموعة وإعادة الوحدات من حافة السقوط قبل موتها وتنقيتها من الفساد.",
        "sig": "التطهير (Cleanse)، الحماية من الموت (Undying)، الإنقاذ قبل السقوط، والتجديد الوقائي.",
        "syn": "إنقاذ وحدة من ضرر قاتل، تطهير حالات سلبية، الحفاظ على سلامة الحلفاء.",
        "forbid": "لا يُختزل في زيادة ATK/DEF خام، ولا يبعث الموتى بعد الموت (للموتى الأحياء)، ولا يستنسخ تناغم السماويين.",
        "counter": "منع الشفاء (Anti-Heal)، الصمت قبل تفعيل الإنقاذ، والتفكيك الفردي المتتابع.",
        "arena": "الواقع: +4/+8/+12 هجوم + دفاع | القيد: البيئة ترفع القوة لكن هوية الوحوش تبقى الحماية والتطهير والإنقاذ.",
    },
    {
        "key": "Dark", "ar": "الظلام", "title": "الامتصاص واللعنات واستثمار الألم",
        "core": "استنزاف الخصم عبر اللعنات وامتصاص القوة وتحويل الخسائر والألم إلى مكاسب فورية.",
        "sig": "امتصاص الدفاع/الحياة (Drain/Siphon)، اللعنات (Curse/Weaken/Silence)، وتحويل ضرر الحليف أو الخصم لمكسب.",
        "syn": "وجود أعداء ملعونين أو مصابين، تلقّي ألم/ضرر وتحويله لاستنزاف مضاد.",
        "forbid": "منفصل عن بعث المقبرة (للموتى الأحياء)، ومنفصل عن صفقات الثمن الإرادي (للشياطين).",
        "counter": "التطهير ضد اللعنات، الصمود السريع ضد الاستنزاف، ومنع الامتصاص بالحواجز أو التجميد.",
        "arena": "الواقع: +5/+10/+15 دفاع عند الهجوم لغير الحواجز | القيد: منضبط ومتوافق مع هوية الامتصاص.",
    },
]

# ==============================================================================
# 2. TRIBAL DOCTRINES V3 (10 Tribes × 5 Mandatory Fields)
# ==============================================================================
TRIBAL_DOCTRINES: list[dict[str, str]] = [
    {
        "key": "Warriors", "ar": "المحاربون", "title": "التشكيل والانضباط القتالي",
        "core": "قوة التنظيم والتشكيل والانضباط القتالي في الصف الأمامي.",
        "sig": "الهجمات المنسّقة، الحماية المتبادلة، مكافآت التشكيل والمواقع المتجاورة، والردود المضادة المنظمة.",
        "syn": "وجود محاربين آخرين في مواقع تشكيل متساندة (تلاصق، منتصف/أطراف، تغطية متبادلة).",
        "forbid": "لا يعتمدون على القوة الخام المنفردة، ولا التكاثر العددي (للحشرات)، ولا تعقّب الفريسة المصابة (للوحوش).",
        "counter": "تفكيك التشكيل، الإبعاد/تبديل الخانات، وتعطيل الوحدات التي تربط الصف.",
    },
    {
        "key": "Mages", "ar": "السحرة", "title": "التفاعل المتسلسل للقدرات",
        "core": "كل ساحر يهيّئ ويكبّر ويحوّل أثر قدرات السحرة الآخرين في سلسلة تكتيكية.",
        "sig": "تهيئة الأهداف بوسوم/شحنات يستغلها ساحر آخر، تقوية المهارات المتتابعة، وتحويل طبيعة أثر مهارة تالية.",
        "syn": "تفعيل مهارة ساحر آخر في نفس الدور، وجود هدف موسوم/مهيّأ، أو وجود 2+ سحرة.",
        "forbid": "لا يُحصرون في خصم المانا وسحب البطاقات (للأسلوب Arcane) ولا يُفرض عليهم ضعف بدني إلزامي.",
        "counter": "الصمت (Silence)، قفل المهارات، وكسر السلسلة بالتخلص من الساحر المهيّئ أولاً.",
    },
    {
        "key": "Demons", "ar": "الشياطين", "title": "الصفقات والثمن الإرادي",
        "core": "اختيار دفع ثمن مؤلم عن قصد مقابل طفرة قوة استثنائية أو كسر قواعد التاير.",
        "sig": "التضحية الإرادية بحليف شيطاني، دفع صحة القائد، قبول قيد مؤقت مقابل قوة هائلة، وتحويل القيود لمكاسب.",
        "syn": "تنفيذ تضحية أو دفع صحة/قيد في الدور، وجود شياطين تستفيد من الصفقات المدفوعة.",
        "forbid": "منفصلة عن استنزاف ولعنات الظلام، ومنفصلة عن تدمير النار غير المشروط.",
        "counter": "استغلال انخفاض صحة قائد الخصم أو نقص وحداته بعد الصفقة وإنهائه بهجمة مرتدة.",
    },
    {
        "key": "Undead", "ar": "الموتى الأحياء", "title": "استمرار الوجود بعد السقوط",
        "core": "الموت ليس نهاية الوحدة بل بداية مرحلة جديدة من استغلالها عبر المقبرة والبعث المشروط.",
        "sig": "تأثيرات اللحظات الأخيرة (Last Breath)، بعث مشروط (إحصائيات مخفضة أو عمر مؤقت أو شرط)، وقوة من المقبرة.",
        "syn": "موت حلفاء موتى أحياء، تراكم وحدات العشيرة في المقبرة، تتابع تأثيرات الموت.",
        "forbid": "منفصلة عن امتصاص ولعنات الظلام، ومنفصلة عن إنقاذ الضوء قبل الموت.",
        "counter": "الإبعاد لليد أو المجموعة (Bounce/Banish)، الصمت قبل الموت، وحرمان المقبرة.",
    },
    {
        "key": "Celestials", "ar": "السماويون", "title": "التناغم الجماعي والارتقاء",
        "core": "جيش متناغم يرتقي لمستويات أعلى كلما اجتمع أفراده وترابطت هالاتهم معاً.",
        "sig": "هالات مرتبطة بوجود السماويين، فتح طور ارتقاء أعلى عند وجود 2+ أو 3+ سماويين، ورفع قدرات بعضهم البعض.",
        "syn": "تواجد عدة سماويين أحياء معاً للحفاظ على سلسلة التناغم (سقوط أحدهم يكسر الطور الأعلى).",
        "forbid": "لا تُختزل في الشفاء والتطهير (هوية عنصر الضوء وأسلوب Alpha).",
        "counter": "استهداف حلقة الربط لإسقاط التناغم، الإزالة الفردية السريعة، وعزل الوحدات.",
    },
    {
        "key": "Giants", "ar": "العمالقة", "title": "الكتلة والهيمنة الساحقة",
        "core": "حضور ثقيل ومهيب يفرض سيطرته على الملعب ويسحق الدفاعات ويدعم بقية العمالقة.",
        "sig": "الثبات ومقاومة الإزاحة (Anchor)، سحق الحواجز، تحويل الحجم/الدفاع لقوة، ومكافآت وجود عمالقة آخرين.",
        "syn": "وجود عملاق آخر أو وحدة ثقيلة، صدام مباشر مع الحواجز أو تحمل ضربات ضخمة.",
        "forbid": "لا تُختزل في دفاع أرضي سلبي، ولا يُمنع وجود عملاق سريع أو داعم حسب دوره القتالي.",
        "counter": "الاستغلال المبكر لقلة عددهم، الإعدام، تآكل الدفاع الأقصى، والانتشار الواسع.",
    },
    {
        "key": "Insects", "ar": "الحشرات", "title": "تكامل وظائف المستعمرة",
        "core": "مستعمرة متكاملة الوظائف يتوزع فيها الكشّاف والجندي والملكة ليكمّل كل دور الآخر ضمن سقف الخانات الست.",
        "sig": "مكافآت تكامل الأدوار بين الحشرات، تعزيز الجيران بناءً على وظائفهم، استدعاء محكوم بسقف، والاستفادة من سقوط المستعمرة.",
        "syn": "وجود حشرات بأدوار مكملة أو تجمع مستعمرة (مع احترام سقف الخانات الـ6 ومنع التكاثر اللانهائي).",
        "forbid": "منفصلة عن التشكيل والانضباط للمحاربين، ولا تتحول لاستنساخ أعمى لأسلوب Hive أو نمو الطبيعة.",
        "counter": "الضرر الجماعي (AoE)، قفل الخانات، وإزالة الحشرة المحورية (الملكة/المنسّقة) أولاً.",
    },
    {
        "key": "Beasts", "ar": "الوحوش البرية", "title": "الغريزة والافتراس",
        "core": "صيد غريزي يركّز على الفريسة المصابة والمكشوفة وينهيها ثم ينتقم لسقوط أفراد القطيع.",
        "sig": "تعقّب الأهداف المصابة، التركيز على فريسة واحدة لإنهائها، مكافآت الافتراس عند القتل، والانتقام الغريزي.",
        "syn": "وجود عدو مصاب أو مكشوف بلا حماية، قتل هدف، أو سقوط وحش حليف.",
        "forbid": "منفصلة عن التشكيل المنظم للمحاربين (المحارب يتشكّل ليحمي الصف، والوحش يتعقب ليفترس الفريسة).",
        "counter": "الحواجز والاستفزاز لحماية الوحدات المصابة، شفاء الأهداف قبل افتراسها، والتجميد.",
    },
    {
        "key": "Abyssals", "ar": "كائنات الأعماق", "title": "التشويه والابتلاع المحدد",
        "core": "محور محدّد من آليتين فقط: الابتلاع المؤقت (Phase-Out/Swallow) والتشويه (Distortion).",
        "sig": "1) الابتلاع المؤقت: إخراج وحدة لدور واحد بلا استهداف/ضرر وعودتها لأول خانة فارغة وإلا لليد بأثر مشروط بلا حلقات. 2) التشويه: قلب خصائص أو تحويل حالة.",
        "syn": "وجود وحدة مبتلَعة/مشوّهة أو عودتها للملعب، تآزر وحدات الأعماق عند حدوث تشويه.",
        "forbid": "ليست صندوقاً لكل مهارة غريبة — لا تسرق Bounce من الماء ولا سرقة/نسخ اليد من Mirage.",
        "counter": "الحصانة من الحالات، إنهاء مصدر الابتلاع، والضغط المباشر السريع.",
    },
    {
        "key": "Hybrids", "ar": "الهجناء", "title": "التآزر المُشغَّل بالتنوّع",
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

# V3 Element-Identity Overlap Audit Rules (Read-Only Warning Scanner)
_V3_OVERLAP_CHECKS = [
    ("تجميد (الجليد)", ("freeze", "frozen"), {"Ice"}),
    ("عكس ضرر (الأرض)", ("reflect",), {"Earth", "Nature", "Light"}),
    ("إعماء (الرمل)", ("blind",), {"Sand", "Light", "Dark"}),
    ("تآكل دفاع أقصى (الرمل)", ("corrode",), {"Sand", "Dark", "Nature"}),
    ("حرق (النار)", ("burn",), {"Fire", "Light"}),
]


def _fmt_dist(vals: list[int]) -> str:
    if not vals:
        return "—"
    mn = min(vals)
    md = int(round(statistics.median(vals)))
    av = sum(vals) / len(vals)
    mx = max(vals)
    return f"{mn} / {md} / {av:.1f} / {mx}"


def _extract_ops_text(c: dict[str, Any]) -> str:
    parts = [str(c.get("desc") or c.get("description") or "")]
    for p in (c.get("passives") or []):
        if isinstance(p, dict):
            parts.append(str(p.get("kind", "")) + " " + str(p.get("fx", "")))
        else:
            parts.append(str(p))
    for a in (c.get("actives") or []):
        if isinstance(a, dict):
            parts.append(str(a.get("kind", "")) + " " + str(a.get("fx", "")))
        else:
            parts.append(str(a))
    if c.get("v2_ops_json"):
        parts.append(str(c.get("v2_ops_json")))
    return " ".join(parts).lower()


def _is_ab_card(c: dict[str, Any]) -> bool:
    for a in (c.get("actives") or []):
        if isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance_"):
            return True
    v2 = str(c.get("v2_ops_json") or "")
    return "arm_stance_" in v2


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
        tier = int(c.get("tier") or c.get("tier_num") or 0)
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

            # Check V3 element overlap warnings on non-A/B monsters/barriers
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
                            "stats": f"{int(c.get('atk') or 0)}/{int(c.get('def') or 0)}",
                            "note": f"تستخدم «{eff_lbl}» رغم أن عنصرها [{ELEM_AR[el]}]",
                        })

    # Per-Element summary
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
            "total": len(lst),
            "reg": len(non_bar) - len(evos),
            "evo": len(evos),
            "bar": len(bars),
            "ab": len(abs_c),
            "roles": f"م:{rcnt['Attacker']} د:{rcnt['Defender']} غ:{rcnt['Assassin']} ع:{rcnt['Support']} ط:{rcnt['Disruptor']}",
            "atk_dist": _fmt_dist(atks),
            "def_dist": _fmt_dist(defs),
            "overlaps": el_ov,
        }

    # Per-Tribe summary
    for tr, _ in TRIBES_ORDER:
        lst = mons_by_tr[tr]
        mons = [c for c in lst if str(c.get("type") or c.get("card_type") or "").lower() == "monster"]
        ldrs = [c for c in lst if str(c.get("type") or c.get("card_type") or "").lower() == "leader"]
        evos = [c for c in mons if _is_evolving(c)]
        abs_c = [c for c in mons if _is_ab_card(c)]
        rcnt = Counter(str(c.get("role_name") or c.get("role") or "") for c in mons)
        atks = [int(c.get("atk") or 0) for c in mons]
        defs = [int(c.get("def") or 0) for c in mons]
        vfs = len({str(c.get("visual_family") or "") for c in ldrs if c.get("visual_family")})
        tribe_stats[tr] = {
            "total": len(mons),
            "reg": len(mons) - len(evos),
            "evo": len(evos),
            "ldr": len(ldrs),
            "vfs": vfs,
            "ab": len(abs_c),
            "roles": f"م:{rcnt['Attacker']} د:{rcnt['Defender']} غ:{rcnt['Assassin']} ع:{rcnt['Support']} ط:{rcnt['Disruptor']}",
            "atk_dist": _fmt_dist(atks),
            "def_dist": _fmt_dist(defs),
        }

    # Per-Role × Tier power budget + statistical outlier detection (> ±45% from Role-Tier median total)
    role_tier_rows: list[dict[str, Any]] = []
    for rk, rar in ROLES_ORDER:
        for t in range(1, 8):
            atks = role_tier_atks[(rk, t)]
            defs = role_tier_defs[(rk, t)]
            if not atks and not defs:
                continue
            med_a = statistics.median(atks) if atks else 0
            med_d = statistics.median(defs) if defs else 0
            med_sum = max(1.0, med_a + med_d)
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
                        "stats": f"{ca}/{cd}",
                        "note": f"المجموع {ca+cd} مقابل وسيط الدور/التاير {int(round(med_sum))} ({int(round(ratio*100))}%)",
                    })
            role_tier_rows.append({
                "role_en": rk, "role_ar": rar, "tier": t,
                "count": len(role_tier_cards[(rk, t)]),
                "atk_dist": _fmt_dist(atks),
                "def_dist": _fmt_dist(defs),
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
# 4. TKINTER UI BUILDER (4 INTERCONNECTED READ-ONLY AUDIT SUB-TABS)
# ==============================================================================
class IdentityMatrixPanel:
    """Self-contained Read-Only Audit tab controller for Card_Balance_Studio."""

    def __init__(self, parent: tk.Widget, bg_dark: str, bg_panel: str, border_subtle: str, gold: str) -> None:
        self.bg_dark = bg_dark
        self.bg_panel = bg_panel
        self.border = border_subtle
        self.gold = gold
        self.audit: dict[str, Any] = {}
        self.active_sub = "elements"

        self.frame = tk.Frame(parent, bg=bg_dark)

        # Top Read-Only Banner + Axis Summary Strip
        banner = tk.Frame(self.frame, bg="#0F172A", highlightbackground=border_subtle, highlightthickness=1)
        banner.pack(fill=tk.X, padx=12, pady=(4, 6))
        tk.Label(
            banner,
            text="\u200f🔒 وضع التحليل والتدقيق فقط (Read-Only Audit) — دستور العقائد V3 | لا يوجد أي تعديل تلقائي على البطاقات",
            bg="#0F172A", fg=gold, font=("Segoe UI", 10, "bold"), anchor="e", padx=12, pady=6,
        ).pack(side=tk.RIGHT)
        self.summary_lbl = tk.Label(
            banner, text="", bg="#0F172A", fg="#93C5FD", font=("Segoe UI", 9, "bold"), anchor="w", padx=12, pady=6,
        )
        self.summary_lbl.pack(side=tk.LEFT)

        # 4 Sub-Tab Buttons (RTL)
        sub_bar = tk.Frame(self.frame, bg=bg_dark)
        sub_bar.pack(fill=tk.X, padx=12, pady=(0, 6))
        self.sub_btns: dict[str, tk.Button] = {}
        self.sub_frames: dict[str, tk.Frame] = {}
        sub_defs = [
            ("elements", "1. عقائد العناصر (10)"),
            ("tribes",   "2. عقائد العشائر (10)"),
            ("roles",    "3. الأدوار وميزانية القوة (6 × T1–T7)"),
            ("audit",    "4. تدقيق هوية الكتالوج (1,500 بطاقة)"),
        ]
        for sk, slbl in sub_defs:
            b = tk.Button(
                sub_bar, text=f"\u200f{slbl}", command=lambda k=sk: self.select_sub(k),
                bg=bg_panel, fg="#E2E8F0", font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT, bd=0, padx=14, pady=7, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=3)
            self.sub_btns[sk] = b

        self.sub_container = tk.Frame(self.frame, bg=bg_dark)
        self.sub_container.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        self._build_elements_sub()
        self._build_tribes_sub()
        self._build_roles_sub()
        self._build_audit_sub()
        self.select_sub("elements")

    def _mk_tree(self, parent: tk.Widget, cols: list[tuple[str, str, int, str]], height: int = 11) -> ttk.Treeview:
        wrap = tk.Frame(parent, bg=self.bg_dark, highlightbackground=self.border, highlightthickness=1)
        wrap.pack(fill=tk.BOTH, expand=True)
        col_ids = [c[0] for c in cols]
        tree = ttk.Treeview(wrap, columns=col_ids, show="headings", height=height)
        for cid, heading, w, anch in cols:
            tree.heading(cid, text=f"\u200f{heading}")
            tree.column(cid, width=w, anchor=anch, stretch=True)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.LEFT, fill=tk.Y)
        tree.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        return tree

    def _mk_detail_box(self, parent: tk.Widget, title: str, height: int = 9) -> tk.Text:
        box = tk.Frame(parent, bg=self.bg_panel, highlightbackground=self.border, highlightthickness=1)
        box.pack(fill=tk.X, pady=(8, 0))
        tk.Label(box, text=f"\u200f{title}", bg="#1E293B", fg=self.gold, font=("Segoe UI", 9, "bold"), anchor="e", padx=10, pady=4).pack(fill=tk.X)
        tw = tk.Frame(box, bg=self.bg_dark)
        tw.pack(fill=tk.BOTH, expand=True)
        txt = tk.Text(
            tw, height=height, bg=self.bg_dark, fg="#F8FAFC", font=("Segoe UI", 10),
            wrap=tk.WORD, relief=tk.FLAT, padx=14, pady=8, state=tk.DISABLED,
        )
        vsb = tk.Scrollbar(tw, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.LEFT, fill=tk.Y)
        txt.tag_configure("hdr", justify="right", foreground=self.gold, font=("Segoe UI", 11, "bold"))
        txt.tag_configure("k", justify="right", foreground="#38BDF8", font=("Segoe UI", 10, "bold"))
        txt.tag_configure("warn", justify="right", foreground="#FB7185", font=("Segoe UI", 10, "bold"))
        txt.tag_configure("ok", justify="right", foreground="#34D399", font=("Segoe UI", 10, "bold"))
        txt.tag_configure("v", justify="right", foreground="#F8FAFC", font=("Segoe UI", 10))
        txt.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        return txt

    def _build_elements_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        cols = [
            ("arena",   "حالة البيئة والقيد الهندسي", 290, "e"),
            ("forbid",  "التداخل الممنوع (Forbidden Overlap)", 240, "e"),
            ("sig",     "الآليات المميزة", 250, "e"),
            ("title",   "العقيدة القتالية", 150, "e"),
            ("ar",      "العنصر", 85, "center"),
        ]
        self.el_tree = self._mk_tree(fr, cols, height=10)
        for idx, d in enumerate(ELEMENTAL_DOCTRINES):
            self.el_tree.insert("", tk.END, iid=str(idx), values=(d["arena"], d["forbid"], d["sig"], d["title"], d["ar"]))
        self.el_detail = self._mk_detail_box(fr, "📜 بطاقة عقيدة العنصر الكاملة (اضغط على أي عنصر لعرض الحقول الخمسة + قيد البيئة)", height=8)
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
        t = self.el_detail
        t.configure(state=tk.NORMAL)
        t.delete("1.0", tk.END)
        t.insert(tk.END, f"\u200fعنصر {d['ar']} ({d['key']}) — {d['title']}\n", "hdr")
        t.insert(tk.END, f"\u200f• الهوية الأساسية (Core Identity): ", "k"); t.insert(tk.END, f"\u200f{d['core']}\n", "v")
        t.insert(tk.END, f"\u200f• الآليات المميزة (Signature Mechanics): ", "k"); t.insert(tk.END, f"\u200f{d['sig']}\n", "v")
        t.insert(tk.END, f"\u200f• شروط التآزر (Synergy Conditions): ", "ok"); t.insert(tk.END, f"\u200f{d['syn']}\n", "v")
        t.insert(tk.END, f"\u200f• التداخل الممنوع (Forbidden Overlap): ", "warn"); t.insert(tk.END, f"\u200f{d['forbid']}\n", "v")
        t.insert(tk.END, f"\u200f• طرق المواجهة (Counterplay): ", "k"); t.insert(tk.END, f"\u200f{d['counter']}\n", "v")
        t.insert(tk.END, f"\u200f• البيئة والقيد الهندسي المقترح: ", "warn"); t.insert(tk.END, f"\u200f{d['arena']}\n", "v")
        t.configure(state=tk.DISABLED)

    def _build_tribes_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        cols = [
            ("counter", "طرق المواجهة (Counterplay)", 230, "e"),
            ("forbid",  "التداخل الممنوع (Forbidden Overlap)", 240, "e"),
            ("sig",     "الآليات الجماعية المميزة", 280, "e"),
            ("title",   "فلسفة الترابط", 155, "e"),
            ("ar",      "العشيرة", 105, "center"),
        ]
        self.tr_tree = self._mk_tree(fr, cols, height=10)
        for idx, d in enumerate(TRIBAL_DOCTRINES):
            self.tr_tree.insert("", tk.END, iid=str(idx), values=(d["counter"], d["forbid"], d["sig"], d["title"], d["ar"]))
        self.tr_detail = self._mk_detail_box(fr, "📜 بطاقة عقيدة العشيرة الكاملة (اضغط على أي عشيرة لعرض الحقول الخمسة)", height=8)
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
        t = self.tr_detail
        t.configure(state=tk.NORMAL)
        t.delete("1.0", tk.END)
        t.insert(tk.END, f"\u200fعشيرة {d['ar']} ({d['key']}) — {d['title']}\n", "hdr")
        t.insert(tk.END, f"\u200f• الهوية الأساسية (Core Identity): ", "k"); t.insert(tk.END, f"\u200f{d['core']}\n", "v")
        t.insert(tk.END, f"\u200f• الآليات الجماعية المميزة (Signature Mechanics): ", "k"); t.insert(tk.END, f"\u200f{d['sig']}\n", "v")
        t.insert(tk.END, f"\u200f• شروط التآزر (Synergy Conditions): ", "ok"); t.insert(tk.END, f"\u200f{d['syn']}\n", "v")
        t.insert(tk.END, f"\u200f• التداخل الممنوع (Forbidden Overlap): ", "warn"); t.insert(tk.END, f"\u200f{d['forbid']}\n", "v")
        t.insert(tk.END, f"\u200f• طرق المواجهة (Counterplay): ", "k"); t.insert(tk.END, f"\u200f{d['counter']}\n", "v")
        t.configure(state=tk.DISABLED)

    def _build_roles_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        tk.Label(
            fr, text="\u200fملفات الأدوار القتالية الستة (الإحصائيات مرتبطة بالدور والتاير فقط — وليس بالعشيرة)",
            bg=self.bg_dark, fg=self.gold, font=("Segoe UI", 10, "bold"), anchor="e",
        ).pack(fill=tk.X, pady=(0, 4))
        top_box = tk.Frame(fr, bg=self.bg_dark)
        top_box.pack(fill=tk.X)
        r_cols = [
            ("rule",  "القاعدة الحاكمة لميزانية القوة", 310, "e"),
            ("skill", "ميزانية المهارة", 180, "center"),
            ("def",   "ملف الدفاع", 110, "center"),
            ("atk",   "ملف الهجوم", 110, "center"),
            ("ar",    "الدور القتالي", 110, "center"),
        ]
        self.role_prof_tree = self._mk_tree(top_box, r_cols, height=6)
        for p in COMBAT_ROLE_PROFILES:
            self.role_prof_tree.insert("", tk.END, values=(p["rule"], p["skill"], p["def"], p["atk"], p["ar"]))

        tk.Label(
            fr, text="\u200fالتوزيع الإحصائي الفعلي من المحرك لكل (دور × تاير) — الصيغة: الأدنى / الوسيط / المتوسط / الأعلى",
            bg=self.bg_dark, fg="#93C5FD", font=("Segoe UI", 10, "bold"), anchor="e",
        ).pack(fill=tk.X, pady=(10, 4))
        bot_box = tk.Frame(fr, bg=self.bg_dark)
        bot_box.pack(fill=tk.BOTH, expand=True)
        rt_cols = [
            ("out",    "شذوذ إحصائي (>±45%)", 130, "center"),
            ("bmed",   "وسيط المجموع (ATK+DEF)", 140, "center"),
            ("defd",   "توزيع DEF (Min/Med/Avg/Max)", 210, "center"),
            ("atkd",   "توزيع ATK (Min/Med/Avg/Max)", 210, "center"),
            ("cnt",    "عدد البطاقات", 90, "center"),
            ("tier",   "التاير", 65, "center"),
            ("role",   "الدور", 95, "center"),
        ]
        self.role_tier_tree = self._mk_tree(bot_box, rt_cols, height=13)
        self.sub_frames["roles"] = fr

    def _build_audit_sub(self) -> None:
        fr = tk.Frame(self.sub_container, bg=self.bg_dark)
        # Sub-view switch inside Audit tab
        sw = tk.Frame(fr, bg=self.bg_dark)
        sw.pack(fill=tk.X, pady=(0, 6))
        self.audit_view_btns: dict[str, tk.Button] = {}
        self.audit_view_frames: dict[str, tk.Frame] = {}
        for vk, vlbl in [
            ("by_elem", "تدقيق العناصر (10)"),
            ("by_tribe", "تدقيق العشائر (10)"),
            ("outliers", "التعارضات والشذوذ الإحصائي"),
        ]:
            b = tk.Button(
                sw, text=f"\u200f{vlbl}", command=lambda k=vk: self._select_audit_view(k),
                bg=self.bg_panel, fg="#CBD5E1", font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT, padx=12, pady=5, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, padx=3)
            self.audit_view_btns[vk] = b

        self.audit_body = tk.Frame(fr, bg=self.bg_dark)
        self.audit_body.pack(fill=tk.BOTH, expand=True)

        # View A: By Element
        fe = tk.Frame(self.audit_body, bg=self.bg_dark)
        self.aud_el_tree = self._mk_tree(fe, [
            ("ov",    "تداخل عنصري", 95, "center"),
            ("defd",  "DEF (Min/Med/Avg/Max)", 195, "center"),
            ("atkd",  "ATK (Min/Med/Avg/Max)", 195, "center"),
            ("roles", "توزيع الأدوار (م/د/غ/ع/ط)", 200, "center"),
            ("ab",    "A/B", 55, "center"),
            ("bar",   "حواجز", 60, "center"),
            ("evo",   "متطورة", 65, "center"),
            ("reg",   "عادية", 60, "center"),
            ("el",    "العنصر", 85, "center"),
        ], height=12)
        self.audit_view_frames["by_elem"] = fe

        # View B: By Tribe
        ft = tk.Frame(self.audit_body, bg=self.bg_dark)
        self.aud_tr_tree = self._mk_tree(ft, [
            ("defd",  "DEF (Min/Med/Avg/Max)", 195, "center"),
            ("atkd",  "ATK (Min/Med/Avg/Max)", 195, "center"),
            ("roles", "توزيع الأدوار (م/د/غ/ع/ط)", 210, "center"),
            ("vfs",   "فصائل بصرية", 85, "center"),
            ("ldr",   "قادة", 55, "center"),
            ("ab",    "A/B", 55, "center"),
            ("evo",   "متطورة", 65, "center"),
            ("reg",   "عادية", 60, "center"),
            ("tr",    "العشيرة", 110, "center"),
        ], height=12)
        self.audit_view_frames["by_tribe"] = ft

        # View C: Outliers & Identity Overlaps
        fo = tk.Frame(self.audit_body, bg=self.bg_dark)
        self.aud_out_tree = self._mk_tree(fo, [
            ("note",  "سبب الملاحظة (للمراجعة اليدوية)", 340, "e"),
            ("stats", "ATK/DEF", 85, "center"),
            ("tier",  "التاير", 55, "center"),
            ("role",  "الدور", 80, "center"),
            ("tr",    "العشيرة", 95, "center"),
            ("el",    "العنصر", 75, "center"),
            ("kind",  "نوع الرصد", 105, "center"),
            ("name",  "البطاقة", 180, "e"),
            ("id",    "ID", 55, "center"),
        ], height=16)
        self.audit_view_frames["outliers"] = fo

        self._select_audit_view("by_elem")
        self.sub_frames["audit"] = fr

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
        n_out = len(self.audit["outliers"])
        self.summary_lbl.config(
            text=(
                f"\u200fمحور الأساليب المكتمل: {ps_tot} (300 سحر + 80 عهد + 100 A/B + 80 قائد)  |  "
                f"محور العناصر/العشائر القادم: {et_tot} (80 متطورة + 730 عادية + 120 حاجز)  |  "
                f"ملاحظات الرصد: {n_out}"
            )
        )

        # Refresh Role × Tier table
        self.role_tier_tree.delete(*self.role_tier_tree.get_children())
        for r in self.audit["role_tier_rows"]:
            self.role_tier_tree.insert("", tk.END, values=(
                f"{r['outliers']} ⚠️" if r["outliers"] > 0 else "0 ✅",
                r["budget_med"], r["def_dist"], r["atk_dist"], r["count"], f"T{r['tier']}", r["role_ar"],
            ))

        # Refresh Element audit table
        self.aud_el_tree.delete(*self.aud_el_tree.get_children())
        for el in ELEMENTS_ORDER:
            s = self.audit["elem_stats"][el]
            self.aud_el_tree.insert("", tk.END, values=(
                f"{s['overlaps']} ⚠️" if s["overlaps"] > 0 else "0 ✅",
                s["def_dist"], s["atk_dist"], s["roles"], s["ab"], s["bar"], s["evo"], s["reg"], ELEM_AR[el],
            ))

        # Refresh Tribe audit table
        self.aud_tr_tree.delete(*self.aud_tr_tree.get_children())
        for tr, tar in TRIBES_ORDER:
            s = self.audit["tribe_stats"][tr]
            self.aud_tr_tree.insert("", tk.END, values=(
                s["def_dist"], s["atk_dist"], s["roles"], s["vfs"], s["ldr"], s["ab"], s["evo"], s["reg"], tar,
            ))

        # Refresh Outliers table
        self.aud_out_tree.delete(*self.aud_out_tree.get_children())
        for o in self.audit["outliers"]:
            self.aud_out_tree.insert("", tk.END, values=(
                o["note"], o["stats"], o["tier"], o["role"], o["tr"], o["el"], o["kind"], o["name"], f"#{o['id']}",
            ))
        self.audit_view_btns["outliers"].config(text=f"\u200fالتعارضات والشذوذ الإحصائي ({n_out})")
