# -*- coding: utf-8 -*-
"""
Exports a complete permanent Baseline Snapshot of ALL 22 Arena Analytics Tabs
for BOTH leagues (Dev42 on Y:\\logs_v3_dev AND Open Meta 20 on logs_open_meta)
BEFORE resetting match logs for V4.3 clean testing!

Outputs:
  1. d:\\deck game\\Docs\\تقرير_التحليلات_المرجعي_قبل_V43.xlsx (Excel workbook with Summary + all 22 tabs for both leagues)
  2. d:\\deck game\\Docs\\Baseline_Pre_V43\\ (Markdown + JSON + CSV reports via export_full_analytics_report)
"""

import os
import re
import sys
import tkinter as tk
from tkinter import ttk
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

LAB_ROOT = r"d:\deck game\Arena_Lab_V2"
if LAB_ROOT not in sys.path:
    sys.path.insert(0, LAB_ROOT)

from app.Arena_Analytics import ArenaAnalyticsApp
from tabs.arabic_glossary import export_full_analytics_report

OUT_XLSX = r"d:\deck game\Docs\تقرير_التحليلات_المرجعي_قبل_V43.xlsx"
OUT_DIR = r"d:\deck game\Docs\Baseline_Pre_V43"
os.makedirs(OUT_DIR, exist_ok=True)


def strip_bidi(s: str) -> str:
    if not isinstance(s, str):
        return str(s) if s is not None else ""
    # Strip invisible bidi formatting chars if present so Excel renders crisp RTL Arabic natively
    return re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", s).strip()


def collect_tab_widgets(widget):
    """Recursively collects headline Label texts and Treeview tables from a tab frame."""
    labels = []
    trees = []

    def walk(w):
        if isinstance(w, ttk.Treeview):
            cols = list(w["columns"])
            headings = [strip_bidi(w.heading(c, "text")) or str(c) for c in cols]
            rows = []
            for iid in w.get_children():
                vals = [strip_bidi(v) for v in w.item(iid, "values")]
                if any(vals):
                    rows.append(vals)
            if rows or headings:
                trees.append((headings, rows))
        elif isinstance(w, (tk.Label, ttk.Label)):
            try:
                txt = strip_bidi(w.cget("text"))
                if txt and len(txt) >= 3 and any(ch in txt for ch in ("/100", "%", "مباراة", "ديك", "نقطة", "🟢", "🟡", "🔴", "AAA", "AA", "Score", "WR", "ELO")):
                    if txt not in labels:
                        labels.append(txt)
            except Exception:
                pass
        for child in w.winfo_children():
            walk(child)

    walk(widget)
    return labels, trees


def capture_league(app: ArenaAnalyticsApp, league_name: str, logs_dir: str, models_dir: str):
    print(f"\n=== Capturing ALL 22 Tabs for: {league_name} ({logs_dir}) ===")
    app.store.set_source(logs_dir=logs_dir, saved_models_dir=models_dir, read_only=True)
    app.refresh_all(force_all=True)
    app.root.update_idletasks()

    # Export official MD/JSON/CSV bundle into Baseline_Pre_V43/
    sub_dir = os.path.join(OUT_DIR, league_name.replace(" ", "_"))
    os.makedirs(sub_dir, exist_ok=True)
    try:
        md_p, js_p, cs_p, _ = export_full_analytics_report(app, sub_dir)
        print(f"  [Official Export] Saved MD/JSON/CSV -> {sub_dir}")
    except Exception as e:
        print(f"  [WARN] Official export partial: {e}")

    tab_results = []
    tab_ids = app.nb.tabs()
    for idx, tid in enumerate(tab_ids, 1):
        tab_title = strip_bidi(app.nb.tab(tid, "text"))
        frame = app.root.nametowidget(tid)
        # Select tab so lazy widgets update cleanly
        try:
            app.nb.select(tid)
            app.root.update_idletasks()
        except Exception:
            pass
        labels, trees = collect_tab_widgets(frame)
        # Find main X/100 score if present
        score_str = "—"
        for lb in labels:
            m = re.search(r"(\d+(?:\.\d+)?\s*/\s*100[^\n|]*)", lb)
            if m:
                score_str = m.group(1).strip()
                break
        total_rows = sum(len(r) for _, r in trees)
        print(f"  Tab {idx:2d}: {tab_title:28s} | Score: {score_str:20s} | Tables: {len(trees)} ({total_rows} rows)")
        tab_results.append({
            "idx": idx,
            "title": tab_title,
            "score": score_str,
            "labels": labels[:12],
            "trees": trees,
        })
    return tab_results


def safe_sheet_name(raw: str, used: set) -> str:
    clean = re.sub(r"[\[\]:*?/\\]", "", raw).strip()
    if len(clean) > 31:
        clean = clean[:31].strip()
    base = clean or "Sheet"
    name = base
    n = 2
    while name in used:
        suf = f"_{n}"
        name = base[: 31 - len(suf)] + suf
        n += 1
    used.add(name)
    return name


def write_excel(dev42_res, open20_res):
    wb = openpyxl.Workbook()
    ws_sum = wb.active
    ws_sum.title = "ملخص الـ 22 تاب (مرجعي)"
    ws_sum.sheet_view.rightToLeft = True

    hfill = PatternFill("solid", fgColor="1F3864")
    hfont = Font(name="Cairo", size=11, bold=True, color="FFFFFF")
    sec_fill = PatternFill("solid", fgColor="D9E1F2")
    sec_font = Font(name="Cairo", size=11, bold=True, color="1F3864")
    thin = Side(style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws_sum.append(["#", "اسم التاب في شاشة التحليلات", "نتيجة دوري الـ 42 (294k مباراة)", "نتيجة الدوري الحر الـ 20 (3k مباراة)", "أبرز المؤشرات (Dev42)", "أبرز المؤشرات (Open Meta 20)"])
    for ci in range(1, 7):
        c = ws_sum.cell(1, ci)
        c.fill = hfill
        c.font = hfont
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws_sum.row_dimensions[1].height = 28

    for d_tab, o_tab in zip(dev42_res, open20_res):
        ws_sum.append([
            d_tab["idx"],
            d_tab["title"],
            d_tab["score"],
            o_tab["score"],
            " | ".join(d_tab["labels"][:3])[:220],
            " | ".join(o_tab["labels"][:3])[:220],
        ])
        ri = ws_sum.max_row
        for ci in range(1, 7):
            c = ws_sum.cell(ri, ci)
            c.font = Font(name="Cairo", size=10, bold=(ci in (1, 2, 3, 4)))
            c.alignment = Alignment(horizontal="center" if ci in (1, 3, 4) else "right", vertical="center", wrap_text=True)
            c.border = border
        ws_sum.row_dimensions[ri].height = 30

    for ci, w in enumerate([6, 28, 22, 22, 48, 48], 1):
        ws_sum.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = w
    ws_sum.freeze_panes = "A2"

    # Individual sheet per tab (1..22) containing BOTH Dev42 and Open Meta 20 full tables!
    used_names = {ws_sum.title}
    for d_tab, o_tab in zip(dev42_res, open20_res):
        sname = safe_sheet_name(d_tab["title"], used_names)
        ws = wb.create_sheet(sname)
        ws.sheet_view.rightToLeft = True

        for lg_label, tab_data in [("🏆 دوري الـ 42 (Dev42 — 294,696 مباراة)", d_tab), ("🌍 الدوري الحر الـ 20 (Open Meta 20 — 3,000 مباراة)", o_tab)]:
            ws.append([lg_label, f"النتيجة: {tab_data['score']}"])
            r_sec = ws.max_row
            for ci in (1, 2):
                cell = ws.cell(r_sec, ci)
                cell.fill = sec_fill
                cell.font = sec_font
            ws.row_dimensions[r_sec].height = 24

            if tab_data["labels"]:
                ws.append(["المؤشرات العلوية (KPIs):", " | ".join(tab_data["labels"][:6])[:400]])
                ws.cell(ws.max_row, 1).font = Font(name="Cairo", size=9, bold=True)
                ws.cell(ws.max_row, 2).font = Font(name="Cairo", size=9)

            for t_idx, (headings, rows) in enumerate(tab_data["trees"], 1):
                if headings:
                    ws.append(headings)
                    rh = ws.max_row
                    for ci in range(1, len(headings) + 1):
                        c = ws.cell(rh, ci)
                        c.fill = hfill
                        c.font = Font(name="Cairo", size=10, bold=True, color="FFFFFF")
                        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                        c.border = border
                    ws.row_dimensions[rh].height = 24
                # Cap huge 1,500-row tables at 300 top rows so Excel stays snappy; full JSON/CSV is in Baseline_Pre_V43/
                for row in rows[:300]:
                    ws.append(row)
                    rr = ws.max_row
                    for ci in range(1, len(row) + 1):
                        c = ws.cell(rr, ci)
                        c.font = Font(name="Cairo", size=9)
                        c.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)
                        c.border = border
                ws.append([])
            ws.append([])

        # Clean column widths
        for ci in range(1, min(ws.max_column + 1, 14)):
            ws.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = 24 if ci <= 6 else 18

    wb.save(OUT_XLSX)
    print(f"\n[SAVED] Complete 22-Tab Baseline Report -> {OUT_XLSX} ({len(wb.sheetnames)} sheets)")


def main():
    root = tk.Tk()
    root.withdraw()
    app = ArenaAnalyticsApp(root)
    dev42_res = capture_league(app, "Dev42_Pre_V43", r"Y:\logs_v3_dev", r"Y:\saved_models_v3_decks")
    open20_res = capture_league(app, "OpenMeta20_Pre_V43", r"d:\deck game\Arena_Lab_V2\logs_open_meta", r"d:\deck game\Arena_Lab_V2\saved_models_open_meta")
    write_excel(dev42_res, open20_res)
    root.destroy()


if __name__ == "__main__":
    main()
