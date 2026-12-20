"""
MAINTAINER SCRIPT - builds every starter.xlsx and solution workbook for claims-analytics/A.
(Students don't need this. It needs LibreOffice to cache formula values in the solutions.)

    python claims-analytics/A/_build/build_workbooks.py

Order of the full rebuild:
    python data/harbourline/generate_data.py
    python data/harbourline/generate_claims_ops.py
    python claims-analytics/A/shared/build_clean.py
    python claims-analytics/A/p1_data_quality/solutions/solution.py
    python claims-analytics/A/_build/build_workbooks.py
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula

A = Path(__file__).resolve().parents[1]
SHARED = A / "shared"

HEAD_FILL = PatternFill("solid", fgColor="1F3864")
HEAD_FONT = Font(bold=True, color="FFFFFF")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")   # yellow = you fill this in
CALC_FILL = PatternFill("solid", fgColor="E2EFDA")
TITLE_FONT = Font(bold=True, size=14, color="1F3864")
BOLD = Font(bold=True)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def clean_claims():
    return pd.read_csv(SHARED / "claims_clean.csv", keep_default_na=False,
                       na_values={"settle_days": [""], "prior_claims": [""], "driver_age": [""]})


# ---------------------------------------------------------------- helpers
def write_df(ws, df, date_cols=(), widths=None):
    ws.append(list(df.columns))
    for c in ws[1]:
        c.fill, c.font = HEAD_FILL, HEAD_FONT
    for row in df.itertuples(index=False):
        vals = []
        for v in row:
            if isinstance(v, float) and pd.isna(v):
                vals.append(None)
            elif hasattr(v, "item"):
                vals.append(v.item())
            else:
                vals.append(v)
        ws.append(vals)
    for i, col in enumerate(df.columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(col, max(11, len(col) + 2))
        if col in date_cols:
            for cell in ws.iter_cols(min_col=i, max_col=i, min_row=2):
                for c in cell:
                    c.number_format = "yyyy-mm-dd"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def name(wb, nm, ref):
    wb.defined_names[nm] = DefinedName(nm, attr_text=ref)


def readme_sheet(wb, lines):
    ws = wb.active
    ws.title = "README"
    ws["A1"] = lines[0]
    ws["A1"].font = TITLE_FONT
    for i, line in enumerate(lines[1:], start=3):
        ws.cell(i, 1, line)
    ws.column_dimensions["A"].width = 120
    return ws


def label(ws, cell, text, bold=False):
    ws[cell] = text
    if bold:
        ws[cell].font = BOLD


def inp(ws, cell, value=None, fmt=None):
    ws[cell] = value
    ws[cell].fill = INPUT_FILL
    ws[cell].border = BOX
    if fmt:
        ws[cell].number_format = fmt


def recalc(path):
    """Open+save through LibreOffice so formula results are cached (data_only readers)."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        print(f"  !! LibreOffice not found - {path.name} has no cached values")
        return
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([soffice, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", td, str(path)],
                       check=True, capture_output=True, timeout=600)
        shutil.copy(Path(td) / path.name, path)


# ---------------------------------------------------------------- P2
P2_SEGS = [
    ("age", "By age band (policy main driver)", "age_band", ["17-24", "25-34", "35-49", "50-64", "65+"]),
    ("terr", "By territory", "territory", ["T1", "T2", "T3", "T4", "T5", "T6"]),
    ("vg", "By vehicle group", "vehicle_group", ["VG1", "VG2", "VG3", "VG4", "VG5"]),
    ("chan", "By notification channel", "notification_channel",
     ["Phone", "Web", "App", "Broker", "Email", "Unknown"]),
]
P2_CLAIM_COLS = ["claim_id", "line", "accident_year", "age_band", "territory", "vehicle_group",
                 "notification_channel", "paid", "incurred", "large_loss_flag", "cat_event_id"]
P2_CLAIM_LETTER = {"age_band": "D", "territory": "E", "vehicle_group": "F", "notification_channel": "G"}
P2_EXPO_COLS = ["policy_id", "age_band", "territory", "vehicle_group", "earned_exposure", "written_premium"]
P2_EXPO_LETTER = {"age_band": "B", "territory": "C", "vehicle_group": "D"}


def build_p2(solution):
    claims = clean_claims()
    expo = pd.read_csv(SHARED / "exposure_clean.csv")
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P2 - Frequency and severity by segment",
        "Claims: one row per claim (cleaned). Exposure: one row per policy term with earned exposure (policy-years).",
        "1. Build PivotTables (Insert > PivotTable) on Claims and Exposure for each segment - put them on new sheets.",
        "2. Fill the yellow cells on Answers. Link to your pivots (GETPIVOTDATA) or use COUNTIFS/SUMIFS - your choice.",
        "3. sev_basis: type incurred or paid. Make your severity cells switch on it (IF on the named cell).",
        "4. Paste your pandas totals into the two 'pandas' cells; the tie-out differences should be 0.",
        "5. Save (Ctrl+S) in Excel before running: python check.py claims A 2",
        "Yellow = input/answer cell (named range - don't move or rename).",
    ])
    write_df(wb.create_sheet("Claims"), claims[P2_CLAIM_COLS])
    write_df(wb.create_sheet("Exposure"), expo[P2_EXPO_COLS])
    ws = wb.create_sheet("Answers")
    wb.active = wb.sheetnames.index("Answers")
    ws.column_dimensions["A"].width = 44
    for col in "BCDE":
        ws.column_dimensions[col].width = 17
    label(ws, "A1", "Harbourline - frequency & severity by segment (all accident years 2019-2025, both lines)", True)
    ws["A1"].font = TITLE_FONT
    label(ws, "A2", "Severity basis (type: incurred or paid)", True)
    inp(ws, "B2", "incurred" if solution else None)
    name(wb, "sev_basis", "Answers!$B$2")
    dv = DataValidation(type="list", formula1='"incurred,paid"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("B2")

    row = 4
    for key, title, col, values in P2_SEGS:
        label(ws, f"A{row}", title, True)
        hdr = ["Segment", "Claims", "Earned exposure", "Frequency", "Severity (£)"]
        for j, h in enumerate(hdr):
            c = ws.cell(row + 1, j + 1, h)
            c.fill, c.font = HEAD_FILL, HEAD_FONT
        r0 = row + 2
        for i, v in enumerate(values):
            r = r0 + i
            ws.cell(r, 1, v)
            for colnum, fmt in zip(range(2, 6), ["#,##0", "#,##0.0", "0.0000", "#,##0"]):
                inp(ws, f"{get_column_letter(colnum)}{r}", None, fmt)
            if solution:
                cl = P2_CLAIM_LETTER[col]
                ws[f"B{r}"] = f"=COUNTIFS(Claims!${cl}:${cl},$A{r})"
                if col in P2_EXPO_LETTER:
                    el = P2_EXPO_LETTER[col]
                    ws[f"C{r}"] = f"=SUMIFS(Exposure!$E:$E,Exposure!${el}:${el},$A{r})"
                    ws[f"D{r}"] = f"=B{r}/C{r}"
                else:
                    ws[f"C{r}"] = "n/a"
                    ws[f"D{r}"] = "n/a"
                ws[f"E{r}"] = (f'=IF(sev_basis="paid",SUMIFS(Claims!$H:$H,Claims!${cl}:${cl},$A{r}),'
                               f'SUMIFS(Claims!$I:$I,Claims!${cl}:${cl},$A{r}))/B{r}')
        r1 = r0 + len(values) - 1
        name(wb, f"{key}_count", f"Answers!$B${r0}:$B${r1}")
        name(wb, f"{key}_expo", f"Answers!$C${r0}:$C${r1}")
        name(wb, f"{key}_freq", f"Answers!$D${r0}:$D${r1}")
        name(wb, f"{key}_sev", f"Answers!$E${r0}:$E${r1}")
        row = r1 + 2

    label(ws, f"A{row}", "Totals and tie-out", True)
    items = [
        ("tot_count", "Total claims (Excel)", "=COUNTA(Claims!A:A)-1", "#,##0"),
        ("tot_expo", "Total earned exposure (Excel)", "=SUM(Exposure!E:E)", "#,##0.0"),
        ("tot_freq", "Overall frequency", None, "0.0000"),
        ("tot_sev", "Overall severity on your basis (£)", None, "#,##0"),
        ("pd_count", "pandas: total claims (paste value)", None, "#,##0"),
        ("pd_amount", "pandas: total £ on your basis (paste value)", None, "#,##0.00"),
        ("tie_count_diff", "Tie-out difference: claims (Excel - pandas)", None, "#,##0"),
        ("tie_amount_diff", "Tie-out difference: £ (Excel - pandas)", None, "#,##0.00"),
    ]
    r = row + 1
    addr = {}
    for nm, lab, _, _ in items:
        addr[nm] = f"B{r}"
        r += 1
    r = row + 1
    for nm, lab, f, fmt in items:
        ws.cell(r, 1, lab)
        inp(ws, f"B{r}", None, fmt)
        name(wb, nm, f"Answers!$B${r}")
        if solution:
            sol = {
                "tot_count": f,
                "tot_expo": f,
                "tot_freq": f"={addr['tot_count']}/{addr['tot_expo']}",
                "tot_sev": f'=IF(sev_basis="paid",SUM(Claims!H:H),SUM(Claims!I:I))/{addr["tot_count"]}',
                "pd_count": len(claims),
                "pd_amount": round(float(claims["incurred"].sum()), 2),
                "tie_count_diff": f"={addr['tot_count']}-{addr['pd_count']}",
                "tie_amount_diff": f'=IF(sev_basis="paid",SUM(Claims!H:H),SUM(Claims!I:I))-{addr["pd_amount"]}',
            }[nm]
            ws[f"B{r}"] = sol
        r += 1
    r += 1
    label(ws, f"A{r}", "Assumption (severity basis and why, one or two sentences):", True)
    inp(ws, f"B{r}")
    ws.merge_cells(f"B{r}:E{r + 2}")
    ws[f"B{r}"].alignment = Alignment(wrap_text=True, vertical="top")
    name(wb, "assumption", f"Answers!$B${r}")
    if solution:
        ws[f"B{r}"] = ("Severity on INCURRED (paid + case reserve): open claims - mostly recent TPBI - "
                       "would look artificially cheap on paid. Frequency by channel is not computed: "
                       "channel is a claim attribute, there is no exposure by channel.")
        note = wb.create_sheet("PivotTable_note")
        note["A1"] = ("Model answer uses COUNTIFS/SUMIFS so it can be generated by code. Your version should "
                      "ALSO have PivotTables (one per segment) - the checker looks for them in your file.")
    return wb


# ---------------------------------------------------------------- P3
P3_ANSWERS = [
    ("threshold_basis", "Thresholds computed (type: per-line or global)"),
    ("n_sev_iqr", "Claims flagged: severity, IQR rule"),
    ("n_sev_z", "Claims flagged: severity, z-score rule"),
    ("n_settle_iqr", "Claims flagged: settlement time, IQR rule"),
    ("n_settle_z", "Claims flagged: settlement time, z-score rule"),
    ("n_flagged", "Claims flagged by ANY rule (rows on Flagged sheet)"),
    ("n_concern", "Judged 'Genuine concern'"),
    ("n_explained", "Judged 'Explained'"),
    ("n_data_issue", "Judged 'Data issue'"),
    ("top_concern_claim", "The ONE claim you'd escalate first (claim_id)"),
    ("top_concern_reason", "Why that one (one sentence)"),
]


def build_p3(solution):
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P3 - Outlier detection: flagged claims and judgement",
        "1. Finish starter.py and run it: it writes the 'Flagged' sheet into THIS file (other sheets kept).",
        "2. On Flagged, fill 'judgement' for every row with exactly one of: Genuine concern / Explained / Data issue,",
        "   and a one-sentence 'reason'. (Re-running starter.py overwrites the Flagged sheet - copy judgements out first.)",
        "3. Fill the yellow cells on Answers - COUNTIF on the Flagged sheet columns works well.",
        "4. Save in Excel (Ctrl+S), close, then: python check.py claims A 3",
    ])
    p3 = load_mod(A / "p3_outliers" / "solutions" / "solution.py", "p3sol")
    fl = wb.create_sheet("Flagged")
    if solution:
        t = p3.build_flagged_table(p3.load())
        t["loss_date"] = t["loss_date"].dt.date
        write_df(fl, t, date_cols=("loss_date",), widths={"reason": 80})
    else:
        write_df(fl, pd.DataFrame(columns=p3.FLAGGED_COLS + ["judgement", "reason"]))
    ws = wb.create_sheet("Answers")
    wb.active = wb.sheetnames.index("Answers")
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 70
    label(ws, "A1", "Harbourline - outlier review", True)
    ws["A1"].font = TITLE_FONT
    formulas = {
        "threshold_basis": "per-line",
        "n_sev_iqr": "=COUNTIF(Flagged!K:K,TRUE)",
        "n_sev_z": "=COUNTIF(Flagged!L:L,TRUE)",
        "n_settle_iqr": "=COUNTIF(Flagged!M:M,TRUE)",
        "n_settle_z": "=COUNTIF(Flagged!N:N,TRUE)",
        "n_flagged": "=COUNTA(Flagged!A:A)-1",
        "n_concern": '=COUNTIF(Flagged!P:P,"Genuine concern")',
        "n_explained": '=COUNTIF(Flagged!P:P,"Explained")',
        "n_data_issue": '=COUNTIF(Flagged!P:P,"Data issue")',
        "top_concern_claim": "C0002603",
        "top_concern_reason": ("£58k own-damage repair at G014 - 18x the median OD claim, at the garage with the "
                               "highest fraud and reopen rates, and fraud was later confirmed: the pattern to "
                               "catch earlier."),
    }
    for i, (nm, lab) in enumerate(P3_ANSWERS, start=3):
        ws.cell(i, 1, lab)
        inp(ws, f"B{i}", formulas[nm] if solution else None)
        name(wb, nm, f"Answers!$B${i}")
    dv = DataValidation(type="list", formula1='"per-line,global"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("B3")
    return wb


# ---------------------------------------------------------------- P4
P4_ANSWERS = [
    ("settle_basis", "How you treated OPEN claims in time-to-settle (one sentence)"),
    ("min_volume", "Minimum claims before a handler/garage is ranked"),
    ("median_settle_od", "Median days report -> settlement, OD"),
    ("median_settle_tpbi", "Median days report -> settlement, TPBI"),
    ("reopen_rate_overall", "Reopen rate, all closed claims"),
    ("slowest_handler", "Slowest handler (like-for-like, reliable volume)"),
    ("slowest_handler_median", "...their median days to settle"),
    ("highest_reopen_garage", "Garage with the highest reopen rate (reliable volume)"),
    ("highest_reopen_garage_rate", "...its reopen rate"),
    ("chart_title", "Your chart's title (the message, not the axes)"),
]


def build_p4(solution):
    claims = clean_claims()
    cols = ["claim_id", "line", "status", "handler_id", "garage_id", "report_delay_days",
            "settle_days", "reopened", "confirmed_fraud", "incurred"]
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P4 - Claim lifecycle by handler and garage",
        "Claims: cleaned claims. settle_days is blank for open claims and for claims whose settlement date was unusable.",
        "Fill the yellow Answers cells (paste from pandas, PivotTables, or formulas). New tool - see hints.md:",
        "   MEDIAN(IF((range=\"OD\")*(settle<>\"\"), settle)) gives a conditional median in Microsoft 365.",
        "Your chart: lifecycle_chart.png from starter.py, OR an Excel chart in this workbook - either is accepted.",
        "Save in Excel (Ctrl+S), close, then: python check.py claims A 4",
    ])
    write_df(wb.create_sheet("Claims"), claims[cols])
    n = len(claims) + 1
    ws = wb.create_sheet("Answers")
    wb.active = wb.sheetnames.index("Answers")
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 60
    label(ws, "A1", "Harbourline - claim lifecycle", True)
    ws["A1"].font = TITLE_FONT
    B, D, E, G, H, C = (f"Claims!$B$2:$B${n}", f"Claims!$D$2:$D${n}", f"Claims!$E$2:$E${n}",
                        f"Claims!$G$2:$G${n}", f"Claims!$H$2:$H${n}", f"Claims!$C$2:$C${n}")
    p4 = load_mod(A / "p4_lifecycle" / "solutions" / "solution.py", "p4sol")
    hl = p4.headline(p4.load())
    sol = {
        "settle_basis": ("Closed claims with a valid settlement date only; open claims are censored, so I show "
                         "open share alongside rather than guess their final duration."),
        "min_volume": p4.MIN_CLAIMS,
        "median_settle_od": f'=MEDIAN(IF(({B}="OD")*({G}<>""),{G}))',
        "median_settle_tpbi": f'=MEDIAN(IF(({B}="TPBI")*({G}<>""),{G}))',
        "reopen_rate_overall": f'=SUMIFS({H},{C},"Closed")/COUNTIFS({C},"Closed")',
        "slowest_handler": hl["slowest_handler"],
        "slowest_handler_median": f'=MEDIAN(IF(({B}="OD")*({D}=B8)*({G}<>""),{G}))',
        "highest_reopen_garage": hl["highest_reopen_garage"],
        "highest_reopen_garage_rate": f'=SUMIFS({H},{E},B10,{C},"Closed")/COUNTIFS({E},B10,{C},"Closed")',
        "chart_title": "H07 takes 1.9x as long to settle own-damage claims as peers - and 3x as many reopen",
    }
    fmts = {"reopen_rate_overall": "0.0%", "highest_reopen_garage_rate": "0.0%",
            "median_settle_od": "0", "median_settle_tpbi": "0", "slowest_handler_median": "0"}
    for i, (nm, lab) in enumerate(P4_ANSWERS, start=3):
        ws.cell(i, 1, lab)
        v = sol[nm] if solution else None
        if isinstance(v, str) and v.startswith("=MEDIAN"):
            v = ArrayFormula(f"B{i}", v)
        inp(ws, f"B{i}", v, fmts.get(nm))
        name(wb, nm, f"Answers!$B${i}")
    assert ws["B8"].value in (None, hl["slowest_handler"]) and P4_ANSWERS[5][0] == "slowest_handler"
    if solution:
        r = 15
        label(ws, f"A{r}", "OD handler table (formulas)", True)
        for j, h in enumerate(["Handler", "OD claims", "Median settle days", "Reopen rate"]):
            c = ws.cell(r + 1, j + 1, h)
            c.fill, c.font = HEAD_FILL, HEAD_FONT
        for i, hid in enumerate([f"H{k:02d}" for k in range(1, 10)]):
            rr = r + 2 + i
            ws.cell(rr, 1, hid)
            ws.cell(rr, 2, f'=COUNTIFS({B},"OD",{D},A{rr})')
            ws.cell(rr, 3).value = ArrayFormula(
                f"C{rr}", f'=IFERROR(MEDIAN(IF(({B}="OD")*({D}=A{rr})*({G}<>""),{G})),"")')
            ws.cell(rr, 4, f'=IFERROR(SUMIFS({H},{B},"OD",{D},A{rr},{C},"Closed")'
                           f'/COUNTIFS({B},"OD",{D},A{rr},{C},"Closed"),"")').number_format = "0.0%"
        ws.cell(r + 12, 1, "H03 joined Oct-2025: below min volume, and its few closed claims are the quick "
                           "ones (censoring) - shown, not ranked.")
    return wb


# ---------------------------------------------------------------- P5
P5_KPIS = [
    ("kpi_claims", "Claims in month", "#,##0"),
    ("kpi_claims_prev_year", "Same month last year", "#,##0"),
    ("kpi_incurred", "Incurred (£)", "£#,##0"),
    ("kpi_avg_cost", "Average cost per claim (£)", "£#,##0"),
    ("kpi_frequency", "Frequency (annualised, claims per policy-year)", "0.000"),
    ("kpi_large", "Large losses (>£100k)", "#,##0"),
    ("kpi_tpbi_share", "TPBI share of claims", "0.0%"),
    ("kpi_settled", "Claims settled in month", "#,##0"),
    ("kpi_avg_settle_days", "Average days to settle (claims settled in month)", "0.0"),
    ("kpi_fraud", "Confirmed fraud (claims in month)", "#,##0"),
]


def build_p5(solution):
    claims = clean_claims()
    expo = pd.read_csv(SHARED / "exposure_monthly.csv")
    cols = ["claim_id", "line", "report_month", "accident_month", "settle_month", "incurred", "paid",
            "large_loss_flag", "confirmed_fraud", "settle_days", "status", "handler_id"]
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P5 - Monthly claims MI pack (one printed page)",
        "Data: cleaned claims with month keys as TEXT 'YYYY-MM'. Exposure: earned policy-years by calendar month.",
        "Dashboard: choose the month from the dropdown (keep the cell formatted as Text - typing 2025-12 into a",
        "General cell turns it into a date and every COUNTIFS returns 0).",
        "Fill every yellow cell with a FORMULA driven by sel_month and month_basis, so next month is one click.",
        "Add at least one chart of the 12-month trend. Page Layout: fit the Dashboard to 1 page.",
        "Save in Excel (Ctrl+S), close, then: python check.py claims A 5",
    ])
    write_df(wb.create_sheet("Data"), claims[cols])
    write_df(wb.create_sheet("Exposure"), expo)
    lists = wb.create_sheet("Lists")
    lists["A1"] = "month"
    for i, m in enumerate(expo["month"], start=2):
        lists.cell(i, 1, m).number_format = "@"
    lists["B1"] = "basis"
    lists["B2"], lists["B3"] = "reporting", "accident"
    last = len(expo) + 1

    ws = wb.create_sheet("Dashboard")
    wb.active = wb.sheetnames.index("Dashboard")
    ws.column_dimensions["A"].width = 46
    for col in "BCDEFGH":
        ws.column_dimensions[col].width = 14
    ws["A1"] = "Harbourline Motor - Claims MI"
    ws["A1"].font = Font(bold=True, size=16, color="1F3864")
    label(ws, "A3", "Month (YYYY-MM)", True)
    inp(ws, "B3", "2025-12" if solution else None, "@")
    label(ws, "A4", "Month basis (reporting / accident)", True)
    inp(ws, "B4", "reporting" if solution else None)
    name(wb, "sel_month", "Dashboard!$B$3")
    name(wb, "month_basis", "Dashboard!$B$4")
    dv = DataValidation(type="list", formula1=f"=Lists!$A$2:$A${last}", allow_blank=False)
    dv2 = DataValidation(type="list", formula1="=Lists!$B$2:$B$3", allow_blank=False)
    ws.add_data_validation(dv)
    ws.add_data_validation(dv2)
    dv.add("B3")
    dv2.add("B4")
    label(ws, "D3", "Same month last year:")
    inp(ws, "E3", '=TEXT(EDATE(DATEVALUE(sel_month&"-01"),-12),"yyyy-mm")' if solution else None, "@")
    name(wb, "prev_month", "Dashboard!$E$3")

    cnt = 'IF(month_basis="accident",COUNTIFS(Data!$D:$D,{m}),COUNTIFS(Data!$C:$C,{m}))'
    sm = 'IF(month_basis="accident",SUMIFS(Data!{c}:{c},Data!$D:$D,{m}),SUMIFS(Data!{c}:{c},Data!$C:$C,{m}))'
    cnt2 = ('IF(month_basis="accident",COUNTIFS(Data!$D:$D,{m},Data!$B:$B,"TPBI"),'
            'COUNTIFS(Data!$C:$C,{m},Data!$B:$B,"TPBI"))')
    f = {
        "kpi_claims": "=" + cnt.format(m="sel_month"),
        "kpi_claims_prev_year": "=" + cnt.format(m="prev_month"),
        "kpi_incurred": "=" + sm.format(c="$F", m="sel_month"),
        "kpi_avg_cost": "=IFERROR(B8/B6,0)",
        "kpi_frequency": "=IFERROR(B6/SUMIFS(Exposure!$B:$B,Exposure!$A:$A,sel_month),0)",
        "kpi_large": "=" + sm.format(c="$H", m="sel_month"),
        "kpi_tpbi_share": "=IFERROR(" + cnt2.format(m="sel_month") + "/B6,0)",
        "kpi_settled": "=COUNTIFS(Data!$E:$E,sel_month)",
        "kpi_avg_settle_days": "=IFERROR(AVERAGEIFS(Data!$J:$J,Data!$E:$E,sel_month),0)",
        "kpi_fraud": "=" + sm.format(c="$I", m="sel_month"),
    }
    for i, (nm, lab, fmt) in enumerate(P5_KPIS, start=6):
        ws.cell(i, 1, lab)
        inp(ws, f"B{i}", f[nm] if solution else None, fmt)
        name(wb, nm, f"Dashboard!$B${i}")
    assert ws["A6"].value == "Claims in month" and ws["A8"].value.startswith("Incurred")

    r0 = 18
    label(ws, f"A{r0 - 1}", "12-month trend (ending in the selected month)", True)
    for j, h in enumerate(["Month", "Claims", "Average cost (£)"]):
        c = ws.cell(r0, j + 1, h)
        c.fill, c.font = HEAD_FILL, HEAD_FONT
    for k in range(12):
        r = r0 + 1 + k
        inp(ws, f"A{r}", f'=TEXT(EDATE(DATEVALUE(sel_month&"-01"),{k - 11}),"yyyy-mm")' if solution else None, "@")
        inp(ws, f"B{r}", ("=" + cnt.format(m=f"$A{r}")) if solution else None, "#,##0")
        inp(ws, f"C{r}", f"=IFERROR({sm.format(c='$F', m=f'$A{r}')}/B{r},0)" if solution else None, "£#,##0")
    r1 = r0 + 12
    name(wb, "trend_months", f"Dashboard!$A${r0 + 1}:$A${r1}")
    name(wb, "trend_claims", f"Dashboard!$B${r0 + 1}:$B${r1}")
    name(wb, "trend_avg_cost", f"Dashboard!$C${r0 + 1}:$C${r1}")

    if solution:
        cats = Reference(ws, min_col=1, min_row=r0 + 1, max_row=r1)
        ch1 = BarChart()
        ch1.title = "Claims per month"
        ch1.add_data(Reference(ws, min_col=2, min_row=r0, max_row=r1), titles_from_data=True)
        ch1.set_categories(cats)
        ch1.legend = None
        ch1.height, ch1.width = 6.5, 12
        ws.add_chart(ch1, "D5")
        ch2 = LineChart()
        ch2.title = "Average cost per claim (£)"
        ch2.add_data(Reference(ws, min_col=3, min_row=r0, max_row=r1), titles_from_data=True)
        ch2.set_categories(cats)
        ch2.legend = None
        ch2.height, ch2.width = 6.5, 12
        ws.add_chart(ch2, "D19")
        ws["A32"] = "Basis: reporting month (workload arriving). Settlement KPIs use settlement month."
        ws["A32"].font = Font(italic=True, size=9, color="666666")

    ws.print_area = "A1:H33"
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    return wb


# ---------------------------------------------------------------- main
def main():
    builds = [
        ("p2_freq_sev", build_p2, "freq_sev_solution.xlsx"),
        ("p3_outliers", build_p3, "outliers_solution.xlsx"),
        ("p4_lifecycle", build_p4, "lifecycle_solution.xlsx"),
        ("p5_mi_pack", build_p5, "mi_pack_solution.xlsx"),
    ]
    only = set(sys.argv[1:])
    for folder, fn, sol_name in builds:
        if only and folder not in only:
            continue
        d = A / folder
        fn(False).save(d / "starter.xlsx")
        sol = d / "solutions" / sol_name
        fn(True).save(sol)
        recalc(sol)
        print(f"built {folder}/starter.xlsx and solutions/{sol_name}")


if __name__ == "__main__":
    main()
