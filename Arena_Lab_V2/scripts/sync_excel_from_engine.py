# -*- coding: utf-8 -*-
"""
Syncs `D:\deck game\التصنيف الشامل.xlsx` directly from the live game engine databases
(`UnityGame/Assets/Resources/cards_10000.json` & `Arena_Lab_V2/data/cards_v2_2270.json`)
while preserving all existing sheets, styles, and live COUNTIF/COUNTIFS audit formulas.
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
from copy import copy

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT_DIR = r"D:\deck game"
EXCEL_PATH = os.path.join(ROOT_DIR, "Docs", "التصنيف الشامل.xlsx")
BACKUP_DIR = os.path.join(ROOT_DIR, "Arena_Lab_V2", "logs", "excel_backups")
UNITY_DB_PATH = os.path.join(ROOT_DIR, "UnityGame", "Assets", "Resources", "cards_10000.json")
PY_DB_PATH = os.path.join(ROOT_DIR, "Arena_Lab_V2", "data", "cards_v2_2270.json")

ENV_AR_PURE_POSITIVE = {
    1: "ساحة النار الدائمة (1 مانا | وحوش النار فقط): تمنح وحوش النار +3/+6/+10 هجوم (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    2: "ساحة الماء الدائمة (1 مانا | وحوش الماء فقط): تقلل الضرر الوارد على وحوش الماء بمقدار -2/-4/-7 لكل ضربة (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    3: "ساحة الطبيعة الدائمة (1 مانا | وحوش الطبيعة فقط): في بداية دورك تنمو وحوش الطبيعة بمقدار +3/+6/+10 دفاع دائم (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    4: "ساحة الكهرباء الدائمة (1 مانا | وحوش الكهرباء فقط): تقلل تكلفة وحوش الكهرباء في يدك بمقدار -1/-2/-3 مانا (حد أدنى 0، Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    5: "ساحة الجليد الدائمة (1 مانا | وحوش الجليد فقط): تمنح وحوش الجليد +2/+4/+6 هجوم و +2/+4/+6 عكس ضرر قتالي Reflect (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    6: "ساحة الأرض الدائمة (1 مانا | وحوش الأرض فقط): تمنح وحوش الأرض +3/+6/+10 عكس ضرر قتالي Reflect (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    7: "ساحة الظلام الدائمة (1 مانا | وحوش الظلام فقط): عند هجوم وحش الظلام يستعيد +3/+6/+10 دفاع لنفسه (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    8: "ساحة النور الدائمة (1 مانا | وحوش النور فقط): تمنح وحوش النور +2/+4/+6 هجوم و +2/+4/+6 دفاع (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    9: "ساحة الهواء الدائمة (1 مانا | وحوش الهواء فقط): تمنح وحوش الهواء +5%/+10%/+15% مراوغة Evasion (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
    10: "ساحة الصحراء الدائمة (1 مانا | وحوش الرمال فقط): تمنح وحوش الرمال +3%/+6%/+9% مراوغة Evasion و +2/+4/+6 دفاع (Lv1/2/3). لا تؤثر على السحر أو القادة أو العناصر الأخرى.",
}

ELEM_AR = {
    "Fire": "النار",
    "Water": "الماء",
    "Nature": "الطبيعة",
    "Electric": "الكهرباء",
    "Ice": "الجليد",
    "Earth": "الأرض",
    "Dark": "الظلام",
    "Light": "النور",
    "Air": "الهواء",
    "Sand": "الرمال",
    "Desert": "الرمال",
}


def format_v2_ops(v2_ops_json: str, py_card: dict | None) -> str:
    parts = []
    if v2_ops_json:
        try:
            ops = json.loads(v2_ops_json) if isinstance(v2_ops_json, str) else v2_ops_json
            if isinstance(ops, dict):
                for section in ("passives", "actives", "spell", "covenant", "leader", "env"):
                    val = ops.get(section)
                    if not val:
                        continue
                    if isinstance(val, list):
                        kinds = []
                        for item in val:
                            if isinstance(item, dict):
                                k = item.get("kind", "?")
                                extras = []
                                for ek in ("v1", "v2", "cost", "elem", "cnt", "cap", "perm"):
                                    if ek in item and item[ek] not in (0, "", False, None):
                                        extras.append(f"{ek}={item[ek]}")
                                kinds.append(f"{k}({','.join(extras)})" if extras else k)
                        if kinds:
                            parts.append(f"{section[0].upper()}: " + "; ".join(kinds))
                    elif isinstance(val, dict):
                        k = val.get("kind", section)
                        extras = [
                            f"{ek}={val[ek]}"
                            for ek in ("v1", "v2", "elem", "cnt", "cap", "perm")
                            if ek in val and val[ek] not in (0, "", False, None)
                        ]
                        parts.append(f"{section}: {k}({','.join(extras)})" if extras else f"{section}: {k}")
        except Exception:
            pass

    if not parts and py_card:
        p_list = py_card.get("passives") or []
        a_list = py_card.get("actives") or []
        if p_list:
            parts.append("P: " + "; ".join(str(p.get("kind", "?")) for p in p_list if isinstance(p, dict)))
        if a_list:
            parts.append("A: " + "; ".join(f"{a.get('kind','?')}[{a.get('cost',0)}M]" for a in a_list if isinstance(a, dict)))
    return " | ".join(parts) if parts else "—"


def build_live_skills_text(u_card: dict) -> str:
    ctype = (u_card.get("card_type") or "").lower()
    if ctype == "monster":
        lines = []
        for idx, p in enumerate(u_card.get("passives") or [], 1):
            lines.append(f"[P{idx}] {p}")
        for idx, a in enumerate(u_card.get("active_skills") or [], 1):
            lines.append(f"[A{idx}] {a}")
        if lines:
            return "\n".join(lines)
        return u_card.get("description") or "Vanilla Monster (No Skills)"
    return (u_card.get("description") or "").strip() or "—"


def copy_cell_style(src, dst) -> None:
    if src.has_style:
        dst.font = copy(src.font)
        dst.fill = copy(src.fill)
        dst.border = copy(src.border)
        dst.alignment = copy(src.alignment)
        dst.number_format = src.number_format


def main() -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"backup_التصنيف_الشامل_{ts}.xlsx")
    shutil.copy2(EXCEL_PATH, backup_path)
    print(f"Backed up original Excel to: {backup_path}")

    u_raw = json.load(open(UNITY_DB_PATH, "r", encoding="utf-8"))
    u_by_id = {int(c["id"]): c for c in u_raw["cards"]}

    py_raw = json.load(open(PY_DB_PATH, "r", encoding="utf-8"))
    py_cards = py_raw["cards"] if isinstance(py_raw, dict) else py_raw
    py_by_id = {int(c["id"]): c for c in py_cards}

    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb["التصنيف الشامل"]

    # Ensure headers for cols O (15), P (16), Q (17)
    new_headers = {
        15: "الاسم الإنجليزي بالمحرك (Engine Name)",
        16: "المهارات والتفاصيل الفعلية بالمحرك (Live Engine Skills)",
        17: "أكواد التنفيذ بالمحرك (Engine V2 Ops)",
    }
    ref_header = ws.cell(1, 14)
    for col_idx, title in new_headers.items():
        cell = ws.cell(1, col_idx, title)
        copy_cell_style(ref_header, cell)

    updated_stats = 0
    updated_envs = 0
    updated_heralds = 0
    synced_engine_rows = 0

    for r in range(2, ws.max_row + 1):
        raw_id = ws.cell(r, 1).value
        if raw_id is None:
            continue
        cid = int(raw_id)
        u = u_by_id.get(cid)
        py = py_by_id.get(cid)
        if not u:
            continue

        ctype = (u.get("card_type") or "").lower()
        ref_cell = ws.cell(r, 14)

        # Sync Mana (Col 11)
        en_mana = int(u.get("cost", u.get("powerCost", 0)))
        if ws.cell(r, 11).value != en_mana:
            ws.cell(r, 11).value = en_mana
            updated_stats += 1

        if ctype == "monster":
            p_cnt = len(u.get("passives") or [])
            a_cnt = len(u.get("active_skills") or [])
            template_str = f"{p_cnt}P + {a_cnt}A"
            en_atk = 0 if u.get("is_barrier") else int(u.get("atk", 0))
            en_def = int(u.get("def", 0))

            if ws.cell(r, 8).value != template_str:
                ws.cell(r, 8).value = template_str
                updated_stats += 1
            if ws.cell(r, 9).value != p_cnt:
                ws.cell(r, 9).value = p_cnt
                updated_stats += 1
            if ws.cell(r, 10).value != a_cnt:
                ws.cell(r, 10).value = a_cnt
                updated_stats += 1
            if ws.cell(r, 12).value != en_atk:
                ws.cell(r, 12).value = en_atk
                updated_stats += 1
            if ws.cell(r, 13).value != en_def:
                ws.cell(r, 13).value = en_def
                updated_stats += 1

            # Check Domain Herald passive
            has_herald = any("Domain Herald" in str(p) for p in (u.get("passives") or []))
            if has_herald:
                desc_ar = str(ws.cell(r, 14).value or "")
                if "مُبشّر البيئة" not in desc_ar and "Domain Herald" not in desc_ar:
                    elem_ar = ELEM_AR.get(u.get("element", ""), u.get("element", ""))
                    herald_note = f" | [باسف {p_cnt} — مُبشّر البيئة Domain Herald]: عند النزول يفعّل أو يرفع ساحة {elem_ar} بمقدار +1 مستوى (أو يخفض بيئة الخصم -1 مستوى) في كل مرة يدخل فيها الملعب."
                    ws.cell(r, 14).value = desc_ar + herald_note
                    updated_heralds += 1

        elif ctype == "environment" and cid in ENV_AR_PURE_POSITIVE:
            ws.cell(r, 14).value = ENV_AR_PURE_POSITIVE[cid]
            updated_envs += 1

        # Populate Live Engine Truth columns O, P, Q
        c_name = ws.cell(r, 15, u.get("name", ""))
        c_skills = ws.cell(r, 16, build_live_skills_text(u))
        c_ops = ws.cell(r, 17, format_v2_ops(u.get("v2_ops_json", ""), py))
        for dst in (c_name, c_skills, c_ops):
            copy_cell_style(ref_cell, dst)
            dst.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        synced_engine_rows += 1

    # Set clean column widths for O, P, Q
    ws.column_dimensions["O"].width = 30
    ws.column_dimensions["P"].width = 68
    ws.column_dimensions["Q"].width = 44

    # Update 'القوانين' sheet for Pure-Positive 10 Environments + 20 Domain Heralds
    if "القوانين" in wb.sheetnames:
        ws_rules = wb["القوانين"]
        for r in range(2, ws_rules.max_row + 1):
            k = str(ws_rules.cell(r, 1).value or "")
            if "عدم احتكار العناصر والبيئات" in k:
                ws_rules.cell(r, 2).value = (
                    "تتوزع العناصر الـ 10 بالتساوي التام على جميع الأساليب. الساحات الـ 10 دائمة ومشتركة (1 مانا، بدون سحب، مستويات Lv1/Lv2/Lv3 دائمة حتى يُضعفها أو يستبدلها الخصم). "
                    "تُفعَّل البيئات عبر بطاقات البيئات الـ 10 أو عبر وحوش مُبشّري البيئات الـ 20 (Domain Heralds)."
                )
            elif "قانون هوية البيئات" in k:
                ws_rules.cell(r, 1).value = "قانون هوية البيئات النقي (إيجابي 100% للعنصر فقط — بدون عقوبات أو موجات)"
                ws_rules.cell(r, 2).value = (
                    "كل ساحة بيئة (1..10) دائمة ومشتركة وتمنح بفاً إيجابياً نقياً لوحوش عنصرها فقط (Lv1/Lv2/Lv3): "
                    "النار (+3/+6/+10 هجوم) • الماء (-2/-4/-7 ضرر وارد) • الطبيعة (+3/+6/+10 دفاع دائم/دور) • الكهرباء (-1/-2/-3 تكلفة وحوش اليد) • "
                    "الجليد (+2/+4/+6 هجوم و Reflect) • الأرض (+3/+6/+10 Reflect) • الظلام (+3/+6/+10 شفاء دفاع عند الهجوم) • "
                    "النور (+2/+4/+6 هجوم ودفاع) • الهواء (+5%/+10%/+15% مراوغة) • الرمال (+3%/+6%/+9% مراوغة و +2/+4/+6 دفاع). "
                    "صفر تأثير على السحر أو القادة أو العناصر الغريبة، ويوجد 20 وحشاً (Domain Heralds، وحشان لكل عنصر) يفعّلون بيئة عنصرهم تلقائياً عند النزول."
                )

        # Add/update sync metadata row at bottom of القوانين
        sync_label = "آخر مزامنة تلقائية مع محرك اللعبة"
        found_sync_row = None
        for r in range(2, ws_rules.max_row + 1):
            if str(ws_rules.cell(r, 1).value or "") == sync_label:
                found_sync_row = r
                break
        target_r = found_sync_row if found_sync_row else (ws_rules.max_row + 1)
        c1 = ws_rules.cell(target_r, 1, sync_label)
        c2 = ws_rules.cell(
            target_r,
            2,
            f"تمت مزامنة جميع الـ 1,470 بطاقة (الأرقام، قوالب P/A، المهارات الإنجليزية الفعلية، أكواد التنفيذ V2 Ops، الساحات النقية الـ 10، ومُبشّري البيئات الـ 20) مباشرة من محرك اللعبة بتاريخ {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}.",
        )
        copy_cell_style(ws_rules.cell(ws_rules.max_row - 1, 1), c1)
        copy_cell_style(ws_rules.cell(ws_rules.max_row - 1, 2), c2)

    wb.save(EXCEL_PATH)
    print(
        f"DONE! Synced {synced_engine_rows} cards | env_updates={updated_envs} | "
        f"domain_heralds={updated_heralds} | stat/template_updates={updated_stats}"
    )


if __name__ == "__main__":
    main()
