"""
Maintainer script: builds starter.xlsx and solutions/solution.xlsx for pricing
track A, then recalculates the solutions with LibreOffice so they hold cached
values (the checker reads with openpyxl data_only=True).

    python tools/build_pricing_A.py            # solutions only (safe)
    python tools/build_pricing_A.py --starters # also overwrite starters (destroys learner work!)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checks import reference_pricing_A as R  # noqa: E402
from checks.pricing_A_spec import (  # noqa: E402
    FOLDERS, OFFICIAL_TREND, OFFICIAL_EFF_DATE, TREND_LOW, TREND_HIGH, official_inputs,
    ldf_names, cdf_names, age_tag, terr_tag)

TRACK = ROOT / "pricing" / "A_rate_indication"
YEARS = R.YEARS

# ------------------------------------------------------------------ styles
BLUE = Font(color="0000FF")
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
HDR_FILL = PatternFill("solid", fgColor="D9D9D9")
INPUT_FILL = PatternFill("solid", fgColor="DDEBF7")
ANS_FILL = PatternFill("solid", fgColor="FFF2CC")
CHK_FILL = PatternFill("solid", fgColor="E2EFDA")
THIN = Side(style="thin", color="999999")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
FMT_MONEY = "#,##0"
FMT_MONEY2 = "#,##0.00"
FMT_EXPO = "#,##0.00"
FMT_FACTOR = "0.0000"
FMT_PCT = "0.00%"
FMT_DATE = "yyyy-mm-dd"


def hdr(ws, row, col, labels):
    for i, lab in enumerate(labels):
        c = ws.cell(row, col + i, lab)
        c.font = BOLD
        c.fill = HDR_FILL
        c.border = BOX


def inp(ws, ref, value=None, fmt=None):
    c = ws[ref]
    if value is not None:
        c.value = value
    c.font = BLUE
    c.fill = INPUT_FILL
    c.border = BOX
    if fmt:
        c.number_format = fmt
    return c


def ans(ws, ref, value=None, fmt=None):
    c = ws[ref]
    if value is not None:
        c.value = value
    c.fill = ANS_FILL
    c.border = BOX
    if fmt:
        c.number_format = fmt
    return c


def name(wb, nm, ws, ref):
    col = "".join(ch for ch in ref if ch.isalpha())
    row = "".join(ch for ch in ref if ch.isdigit())
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{ws.title}'!${col}${row}")


def widths(ws, w):
    for col, width in w.items():
        ws.column_dimensions[col].width = width


def readme(ws, title, lines):
    ws["A1"] = title
    ws["A1"].font = TITLE
    r = 3
    for line in lines:
        ws.cell(r, 1, line)
        r += 1
    r += 1
    ws.cell(r, 1, "Colour key").font = BOLD
    for i, (fill, txt) in enumerate([(INPUT_FILL, "Input / hard-coded data (blue text)"),
                                     (ANS_FILL, "Named answer cell: the checker reads these"),
                                     (CHK_FILL, "Check cell: should show 0 / TRUE")]):
        ws.cell(r + 1 + i, 1).fill = fill
        ws.cell(r + 1 + i, 2, txt)
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 60


def dv_list(ws, ref, options):
    dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(ws[ref])


# ======================================================================
# PROBLEM 1: earned exposure and earned premium
# ======================================================================
def build_p1(sol: bool) -> openpyxl.Workbook:
    pol = R.policies()
    n = len(pol)
    last = n + 1
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P1: Earned exposure & earned premium, CY2019-2025", [
        "Layout: README, Inputs, Data, Calcs, Checks, Outputs.",
        "Data = data/policies.csv pasted as values (rows 2 to %d). Add helper columns to the right of column I." % last,
        "Build the calc in Calcs, link Outputs to Calcs (no typed numbers on Outputs).",
        "Run starter.py (pandas) and paste its total earned premium into Checks!C8.",
        "Save (Ctrl+S) before running:  python check.py pricing A 1",
    ])

    ws = wb.create_sheet("Inputs")
    hdr(ws, 1, 1, ["Item", "Value", "Note"])
    ws["A2"] = "Valuation date"
    inp(ws, "B2", R.CUTOFF.date(), FMT_DATE)
    ws["C2"] = "Extract date (inclusive)"
    ws["A3"] = "First year"
    inp(ws, "B3", 2019)
    ws["A4"] = "Last year"
    inp(ws, "B4", 2025)
    ws["A5"] = "Day after valuation"
    ws["B5"] = "=B2+1"
    ws["B5"].number_format = FMT_DATE
    ws["C5"] = "UPR = premium for cover on/after this date"
    widths(ws, {"A": 22, "B": 14, "C": 44})

    d = wb.create_sheet("Data")
    cols = ["policy_id", "start_date", "end_date", "written_exposure", "driver_age", "territory",
            "vehicle_group", "written_premium", "cancelled"]
    hdr(d, 1, 1, cols)
    for i, r in enumerate(pol.itertuples(index=False), start=2):
        d.cell(i, 1, r.policy_id)
        d.cell(i, 2, r.start_date.date()).number_format = FMT_DATE
        d.cell(i, 3, r.end_date.date()).number_format = FMT_DATE
        d.cell(i, 4, float(r.written_exposure))
        d.cell(i, 5, int(r.driver_age))
        d.cell(i, 6, r.territory)
        d.cell(i, 7, int(r.vehicle_group))
        d.cell(i, 8, float(r.written_premium))
        d.cell(i, 9, r.cancelled)
    d.freeze_panes = "B2"
    widths(d, {"A": 10, "B": 11, "C": 11, "D": 9, "H": 11})
    if sol:
        d["J1"] = "term_days"
        for k, y in enumerate(YEARS):
            d.cell(1, 11 + k, y)  # numeric year headers K1:Q1
        d["R1"] = "unearned_days"
        hdr(d, 1, 10, [d.cell(1, c).value for c in range(10, 19)])
        for i in range(2, last + 1):
            d[f"J{i}"] = f"=C{i}-B{i}"
            for k in range(7):
                col = get_column_letter(11 + k)
                d[f"{col}{i}"] = f"=MAX(0,MIN($C{i},DATE({col}$1+1,1,1))-MAX($B{i},DATE({col}$1,1,1)))"
            d[f"R{i}"] = f"=MAX(0,$C{i}-MAX($B{i},Inputs!$B$5))"

    c = wb.create_sheet("Calcs")
    c["A1"] = "Calendar-year written, earned and unearned"
    c["A1"].font = BOLD
    hdr(c, 3, 1, ["Year", "Written premium", "Earned exposure", "Earned premium"])
    for k, y in enumerate(YEARS):
        r = 4 + k
        c.cell(r, 1, y)
        if sol:
            col = get_column_letter(11 + k)
            rng = lambda L: f"Data!${L}$2:${L}${last}"  # noqa: E731
            c.cell(r, 2, f'=SUMIFS({rng("H")},{rng("B")},">="&DATE(A{r},1,1),{rng("B")},"<"&DATE(A{r}+1,1,1))')
            c.cell(r, 3, f"=SUMPRODUCT({rng('D')},Data!{col}$2:{col}${last}/{rng('J')})")
            c.cell(r, 4, f"=SUMPRODUCT({rng('H')},Data!{col}$2:{col}${last}/{rng('J')})")
    c["A11"] = "Total"
    c["A11"].font = BOLD
    c["A13"] = "Unearned premium at valuation date"
    if sol:
        for col in "BCD":
            c[f"{col}11"] = f"=SUM({col}4:{col}10)"
        c["D13"] = f"=SUMPRODUCT(Data!$H$2:$H${last},Data!$R$2:$R${last}/Data!$J$2:$J${last})"
    for r in range(4, 12):
        c[f"B{r}"].number_format = FMT_MONEY
        c[f"C{r}"].number_format = FMT_EXPO
        c[f"D{r}"].number_format = FMT_MONEY
    c["D13"].number_format = FMT_MONEY
    widths(c, {"A": 34, "B": 16, "C": 16, "D": 16})

    k_ = wb.create_sheet("Checks")
    k_["A1"] = "Tie-outs"
    k_["A1"].font = BOLD
    hdr(k_, 3, 1, ["Check", "", "Value"])
    k_["A4"], k_["A5"], k_["A6"] = "Total written premium (Data)", "Earned 2019-2025 + UPR", "Difference (should be 0)"
    k_["A8"], k_["A9"] = "pandas total earned premium (paste)", "Excel - pandas (should be 0)"
    inp(k_, "C8", None, FMT_MONEY2)
    ans(k_, "C6", None, FMT_MONEY2)
    ans(k_, "C9", None, FMT_MONEY2)
    name(wb, "Tie_Diff", k_, "C6")
    name(wb, "PY_EP_Total", k_, "C8")
    name(wb, "PY_Diff", k_, "C9")
    if sol:
        k_["C4"] = f"=SUM(Data!H2:H{last})"
        k_["C5"] = "=Calcs!D11+Calcs!D13"
        k_["C6"] = "=ROUND(C4-C5,2)"
        k_["C8"] = round(float(R.earned_by_year().earned_premium.sum()), 2)
        k_["C9"] = "=ROUND(Calcs!D11-C8,2)"
    for r in (4, 5):
        k_[f"C{r}"].number_format = FMT_MONEY2
    widths(k_, {"A": 36, "C": 16})

    o = wb.create_sheet("Outputs")
    o["A1"] = "Outputs: link these to Calcs (no typed numbers)"
    o["A1"].font = BOLD
    hdr(o, 3, 1, ["Year", "Written premium", "Earned exposure", "Earned premium"])
    for k, y in enumerate(YEARS):
        r = 4 + k
        o.cell(r, 1, y)
        for col, pre, fmt in (("B", "WP", FMT_MONEY), ("C", "EE", FMT_EXPO), ("D", "EP", FMT_MONEY)):
            ans(o, f"{col}{r}", f"=Calcs!{col}{r}" if sol else None, fmt)
            name(wb, f"{pre}_{y}", o, f"{col}{r}")
    o["A12"] = "Unearned premium 31-Dec-2025"
    ans(o, "D12", "=Calcs!D13" if sol else None, FMT_MONEY)
    name(wb, "UPR_2025", o, "D12")
    o["A13"] = "Total written premium"
    ans(o, "D13", "=Checks!C4" if sol else None, FMT_MONEY)
    name(wb, "WP_Total", o, "D13")

    o["A16"] = "CFO question: \"What was our 2024 premium?\""
    o["A16"].font = BOLD
    o["A17"] = "Basis you answered on"
    inp(o, "D17", "Written" if sol else None)
    dv_list(o, "D17", ["Written", "Earned"])
    name(wb, "CFO_Basis", o, "D17")
    o["A18"] = "Your answer"
    ans(o, "D18", None, FMT_MONEY)
    if sol:
        o["D18"] = '=IF(D17="Written",B9,D9)'
    name(wb, "CFO_Answer_2024", o, "D18")
    o["A19"] = "Assumption you are making (1-2 sentences)"
    ans(o, "D19")
    o["D19"].alignment = WRAP
    name(wb, "Assumption_CFO", o, "D19")
    if sol:
        o["D19"] = ("A CFO asking for 'our 2024 premium' usually means written premium (the GWP figure in "
                    "the accounts), so I've answered with 2024 written premium and shown 2024 earned premium "
                    "alongside for the loss-ratio work.")
    o.row_dimensions[19].height = 60
    widths(o, {"A": 40, "B": 16, "C": 16, "D": 40})
    return wb


# ======================================================================
# PROBLEM 2: on-levelling with the parallelogram method
# ======================================================================
def build_p2(sol: bool) -> openpyxl.Workbook:
    ep = R.earned_by_year().earned_premium
    rc = R.rate_changes()
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P2: On-level earned premium (parallelogram method)", [
        "Inputs!B5:B11 hold the official CY earned premium from P1 (do not change).",
        "Paste data/rate_changes.csv into Inputs!A15 (effective date, % change, status), one change per row.",
        "Set the switch Inputs!B3 (IncludeApproved) and state your reasoning on Outputs.",
        "Build the parallelogram areas in Calcs; link Outputs to Calcs.",
        "Assume: annual policies, uniform writing through the year, changes apply to policies written on/after the date.",
        "Save, then:  python check.py pricing A 2",
    ])
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs"
    ws["A1"].font = BOLD
    ws["A3"] = "Include approved-but-not-yet-effective changes? (Y/N)"
    inp(ws, "B3", "Y" if sol else None)
    dv_list(ws, "B3", ["Y", "N"])
    name(wb, "IncludeApproved", ws, "B3")
    hdr(ws, 4, 1, ["Calendar year", "Earned premium (P1 official)"])
    for k, y in enumerate(YEARS):
        ws.cell(5 + k, 1, y)
        inp(ws, f"B{5 + k}", round(float(ep[y]), 2), FMT_MONEY)
    hdr(ws, 14, 1, ["Effective date", "% change", "Status", "Included? (1/0)", "Rate level index", "Effective (decimal year)"])
    ws["A15"] = "(base)"
    ws["E15"] = 1.0 if sol else None
    if sol:
        for i, r in enumerate(rc.itertuples(index=False)):
            row = 16 + i
            inp(ws, f"A{row}", r.effective_date.date(), FMT_DATE)
            inp(ws, f"B{row}", float(r.pct_change), "0.0%")
            inp(ws, f"C{row}", r.status)
            ws[f"D{row}"] = f'=IF(OR(C{row}="implemented",$B$3="Y"),1,0)'
            ws[f"E{row}"] = f"=E{row - 1}*(1+B{row}*D{row})"
            ws[f"E{row}"].number_format = FMT_FACTOR
            ws[f"F{row}"] = f"=YEAR(A{row})+(MONTH(A{row})-1)/12+(DAY(A{row})-1)/365"
            ws[f"F{row}"].number_format = "0.000"
    widths(ws, {"A": 50, "B": 26, "C": 26, "D": 16, "E": 16, "F": 22})

    c = wb.create_sheet("Calcs")
    c["A1"] = "Parallelogram: share of each CY's earned exposure written at/after each change"
    c["A1"].font = BOLD
    c["A2"] = "Area after time x (years from 1 Jan of the CY): 1 if x<=-1; 1-(x+1)^2/2 if -1<x<=0; (1-x)^2/2 if 0<x<1; 0 if x>=1"
    nchg = len(rc)
    if sol:
        c["A4"], c["A5"], c["A6"] = "Change #", "Effective (decimal yr)", "Step in rate level"
        for k in range(nchg):
            col = get_column_letter(2 + k)
            c[f"{col}4"] = k + 1
            c[f"{col}5"] = f"=Inputs!F{16 + k}"
            c[f"{col}6"] = f"=Inputs!E{16 + k}-Inputs!E{15 + k}"
            c[f"{col}6"].number_format = FMT_FACTOR
        hdr(c, 8, 1, ["Calendar year"] + [f"Area after #{k + 1}" for k in range(nchg)] + ["Average rate level", "On-level factor"])
        endc = get_column_letter(1 + nchg)
        avgc, olfc = get_column_letter(2 + nchg), get_column_letter(3 + nchg)
        for j, y in enumerate(YEARS):
            r = 9 + j
            c[f"A{r}"] = y
            for k in range(nchg):
                col = get_column_letter(2 + k)
                x = f"({col}$5-$A{r})"
                c[f"{col}{r}"] = f"=IF({x}<=-1,1,IF({x}<=0,1-({x}+1)^2/2,IF({x}<1,(1-{x})^2/2,0)))"
                c[f"{col}{r}"].number_format = FMT_FACTOR
            c[f"{avgc}{r}"] = f"=1+SUMPRODUCT(B{r}:{endc}{r},$B$6:${endc}$6)"
            c[f"{olfc}{r}"] = f"=Outputs!$B$3/{avgc}{r}"
            c[f"{avgc}{r}"].number_format = FMT_FACTOR
            c[f"{olfc}{r}"].number_format = FMT_FACTOR
    widths(c, {"A": 22})

    o = wb.create_sheet("Outputs")
    o["A1"] = "Outputs"
    o["A1"].font = BOLD
    o["A3"] = "Current rate level index"
    ans(o, "B3", f"=Inputs!E{15 + nchg}" if sol else None, FMT_FACTOR)
    name(wb, "CurrentIndex", o, "B3")
    hdr(o, 5, 1, ["Calendar year", "Average rate level", "On-level factor", "Earned premium", "On-level earned premium"])
    avgc, olfc = get_column_letter(2 + nchg), get_column_letter(3 + nchg)
    for j, y in enumerate(YEARS):
        r = 6 + j
        o[f"A{r}"] = y
        ans(o, f"B{r}", f"=Calcs!{avgc}{9 + j}" if sol else None, FMT_FACTOR)
        ans(o, f"C{r}", f"=Calcs!{olfc}{9 + j}" if sol else None, FMT_FACTOR)
        o[f"D{r}"] = f"=Inputs!B{5 + j}"
        o[f"D{r}"].number_format = FMT_MONEY
        ans(o, f"E{r}", f"=D{r}*C{r}" if sol else None, FMT_MONEY)
        name(wb, f"AvgIndex_{y}", o, f"B{r}")
        name(wb, f"OLF_{y}", o, f"C{r}")
        name(wb, f"OLEP_{y}", o, f"E{r}")
    o["A14"] = "Total"
    o["D14"] = "=SUM(D6:D12)"
    o["D14"].number_format = FMT_MONEY
    ans(o, "E14", "=SUM(E6:E12)" if sol else None, FMT_MONEY)
    name(wb, "OLEP_Total", o, "E14")
    o["A16"] = "Assumption: approved 1-Jan-2026 change (1-2 sentences)"
    ans(o, "B16")
    o.merge_cells("B16:E16")
    o["B16"].alignment = WRAP
    o.row_dimensions[16].height = 75
    name(wb, "Assumption_Approved", o, "B16")
    if sol:
        o["B16"] = ("Included the approved +2.5% effective 1-Jan-2026: the new rates will go live after it, so the "
                    "indication must be measured against the rate level that will actually be in force then; "
                    "excluding it would overstate the required change by about 2.5%.")
    widths(o, {"A": 34, "B": 18, "C": 16, "D": 16, "E": 22})
    return wb


# ======================================================================
# PROBLEM 3: triangle, development, trend
# ======================================================================
def build_p3(sol: bool) -> openpyxl.Workbook:
    ee = R.earned_by_year().earned_exposure
    ref = R.reference_p3()
    tri = ref["tri"]
    ages = R.AGES
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P3: Ultimate losses by accident year (ex-cat, incurred chain ladder) + loss trend", [
        "1) Finish starter.py, build the ex-cat INCURRED triangle with pandas, paste values into Triangle!B5:H11.",
        "2) Development: individual age-to-age factors, averages, your selections, tail, CDFs.",
        "3) Ultimates by AY = latest diagonal x CDF.",
        "4) Trend: pure premium = ultimate / earned exposure; fit exponential trends; select one.",
        "Save, then:  python check.py pricing A 3",
    ])
    t = wb.create_sheet("Triangle")
    t["A1"] = "Cumulative incurred (paid + case), ex-cat, as at 31-Dec-2025. Paste VALUES from pandas into B5:H11."
    t["A1"].font = BOLD
    t["A3"] = "AY \\ age (months)"
    hdr(t, 4, 1, ["Accident year"] + ages)
    for i, ay in enumerate(YEARS):
        t.cell(5 + i, 1, ay).font = BOLD
        for j, a in enumerate(ages):
            cell = t.cell(5 + i, 2 + j)
            cell.number_format = FMT_MONEY
            if 2025 - ay + 1 > j:
                cell.fill = INPUT_FILL
                if sol:
                    cell.value = round(float(tri.loc[ay, a]), 2)
                    cell.font = BLUE
    widths(t, {get_column_letter(i): 14 for i in range(1, 9)})

    dv = wb.create_sheet("Development")
    dv["A1"] = "Age-to-age factors"
    dv["A1"].font = BOLD
    periods = [f"{ages[j]}-{ages[j + 1]}" for j in range(6)]
    hdr(dv, 3, 1, ["Accident year"] + periods)
    for i, ay in enumerate(YEARS[:-1]):
        r = 4 + i
        dv.cell(r, 1, ay)
        for j in range(6):
            if 2025 - ay + 1 > j + 1:
                cell = dv.cell(r, 2 + j)
                cell.number_format = FMT_FACTOR
                if sol:
                    a, b = get_column_letter(2 + j), get_column_letter(3 + j)
                    cell.value = f"=Triangle!{b}{5 + i}/Triangle!{a}{5 + i}"
    labels = [("Volume-weighted, all years", "ATA_VW"), ("Simple average, all years", None),
              ("Volume-weighted, latest 3", None), ("Selected LDF", "LDF")]
    for k, (lab, pre) in enumerate(labels):
        r = 11 + k
        dv.cell(r, 1, lab).font = BOLD
        for j in range(6):
            col = get_column_letter(2 + j)
            a, b = get_column_letter(2 + j), get_column_letter(3 + j)
            nrows = 6 - j  # AYs with a factor in this column
            tri_a = f"Triangle!{a}5:{a}{4 + nrows}"
            tri_b = f"Triangle!{b}5:{b}{4 + nrows}"
            if pre == "ATA_VW":
                ans(dv, f"{col}{r}", f"=SUM({tri_b})/SUM({tri_a})" if sol else None, FMT_FACTOR)
                name(wb, f"ATA_VW_{ages[j]}_{ages[j + 1]}", dv, f"{col}{r}")
            elif pre == "LDF":
                ans(dv, f"{col}{r}", f"={col}11" if sol else None, FMT_FACTOR)
                name(wb, ldf_names()[j], dv, f"{col}{r}")
            elif lab.startswith("Simple") and sol:
                dv[f"{col}{r}"] = f"=AVERAGE({col}4:{col}{3 + nrows})"
                dv[f"{col}{r}"].number_format = FMT_FACTOR
            elif sol:
                lo = max(5, 5 + nrows - 3)
                dv[f"{col}{r}"] = f"=SUM(Triangle!{b}{lo}:{b}{4 + nrows})/SUM(Triangle!{a}{lo}:{a}{4 + nrows})"
                dv[f"{col}{r}"].number_format = FMT_FACTOR
    dv["A16"] = "Tail factor (84 to ultimate)"
    dv["A16"].font = BOLD
    ans(dv, "B16", R.REF_TAIL if sol else None, FMT_FACTOR)
    dv["B16"].font = BLUE
    name(wb, "Tail", dv, "B16")
    dv["A17"] = "Tail assumption (1-2 sentences)"
    ans(dv, "B17")
    dv.merge_cells("B17:G17")
    dv["B17"].alignment = WRAP
    dv.row_dimensions[17].height = 60
    name(wb, "Assumption_Tail", dv, "B17")
    if sol:
        dv["B17"] = ("Selected 1.02: the 60-84 factors are still ~1.005-1.007 a year and TPBI (about half of incurred) "
                     "settles over 5-9 years, so roughly 2% further development is plausible. To be confirmed with the "
                     "reserving team's tail study.")
    hdr(dv, 19, 1, ["Age (months)"] + ages)
    dv["A20"] = "CDF to ultimate"
    dv["A20"].font = BOLD
    for j in range(7):
        col = get_column_letter(2 + j)
        if sol:
            dv[f"{col}20"] = "=Tail" if j == 6 else f"={get_column_letter(2 + j)}14*{get_column_letter(3 + j)}20"
        ans(dv, f"{col}20", None, FMT_FACTOR)
        name(wb, cdf_names()[j], dv, f"{col}20")
    widths(dv, {"A": 30, **{get_column_letter(i): 12 for i in range(2, 9)}})

    u = wb.create_sheet("Ultimates")
    hdr(u, 3, 1, ["Accident year", "Age (months)", "Latest incurred", "CDF", "Ultimate", "IBNR", "Earned exposure (P1)", "Pure premium", "LN(pure premium)"])
    for i, ay in enumerate(YEARS):
        r = 4 + i
        u[f"A{r}"] = ay
        inp(u, f"G{r}", round(float(ee[ay]), 4), FMT_EXPO)
        if sol:
            u[f"B{r}"] = f"=(2025-A{r}+1)*12"
            u[f"C{r}"] = f"=INDEX(Triangle!B{5 + i}:H{5 + i},1,B{r}/12)"
            u[f"D{r}"] = f"=INDEX(Development!$B$20:$H$20,1,MATCH(B{r},Development!$B$19:$H$19,0))"
            u[f"F{r}"] = f"=E{r}-C{r}"
            u[f"H{r}"] = f"=E{r}/G{r}"
            u[f"I{r}"] = f"=LN(H{r})"
        ans(u, f"E{r}", f"=C{r}*D{r}" if sol else None, FMT_MONEY)
        name(wb, f"Ult_{ay}", u, f"E{r}")
        for col, fmt in (("C", FMT_MONEY), ("D", FMT_FACTOR), ("F", FMT_MONEY), ("H", FMT_MONEY2), ("I", "0.0000")):
            u[f"{col}{r}"].number_format = fmt
    u["A1"] = "Ultimate losses (ex-cat) and pure premium"
    u["A1"].font = BOLD
    u["A12"] = "Total"
    if sol:
        for col in "CEF":
            u[f"{col}12"] = f"=SUM({col}4:{col}10)"
            u[f"{col}12"].number_format = FMT_MONEY
    u["A14"] = "Loss trend (annual, exponential fit on pure premium)"
    u["A14"].font = BOLD
    u["A15"] = "Fitted: AY 2019-2025"
    ans(u, "C15", "=EXP(SLOPE(I4:I10,A4:A10))-1" if sol else None, FMT_PCT)
    name(wb, "Trend_Fit_All", u, "C15")
    u["A16"] = "Fitted: AY 2021-2025"
    ans(u, "C16", "=EXP(SLOPE(I6:I10,A6:A10))-1" if sol else None, FMT_PCT)
    name(wb, "Trend_Fit_Recent", u, "C16")
    u["A17"] = "SELECTED annual loss trend"
    inp(u, "C17", OFFICIAL_TREND if sol else None, FMT_PCT)
    u["C17"].fill = ANS_FILL
    name(wb, "Trend_Selected", u, "C17")
    u["A18"] = "Trend rationale (1-3 sentences)"
    ans(u, "C18")
    u.merge_cells("C18:I18")
    u["C18"].alignment = WRAP
    u.row_dimensions[18].height = 75
    name(wb, "Rationale_Trend", u, "C18")
    if sol:
        u["C18"] = ("The 7-year fit (~13%) runs from the COVID-depressed 2020-21 years and is not credible. The "
                    "2021-25 fit (~8%) is inflated by the 2022 large loss and by heavily-developed AY2025. I selected "
                    "5.5%, consistent with the claims team's ~6-7% repair/BI severity inflation less ~1% p.a. frequency decline.")
    widths(u, {"A": 26, "B": 12, "C": 16, "D": 10, "E": 16, "F": 14, "G": 18, "H": 14, "I": 16})
    return wb


# ======================================================================
# PROBLEM 4: indication
# ======================================================================
def build_p4(sol: bool) -> openpyxl.Workbook:
    off = official_inputs()
    a = R.assumptions()
    ays = list(range(2021, 2026))
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P4: Overall rate indication, loss ratio method", [
        "Inputs: official on-level EP (P2) and ex-cat ultimates (P3) are pre-filled; do not change them.",
        "Fill the expense/profit block from data/pricing_expense_profit_assumptions.csv.",
        "Choose a proposed effective date (state the assumption) and the Base trend.",
        "The Scenario switch (Low/Base/High) must drive the whole calc.",
        "Flip the switch three times and paste each result as a VALUE into the scenario summary on Outputs.",
        "Write memo.md (in this folder). Save, then:  python check.py pricing A 4",
    ])
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs"
    ws["A1"].font = BOLD
    hdr(ws, 3, 1, ["Accident year", "On-level earned premium (P2)", "Ultimate loss ex-cat (P3)"])
    for i, ay in enumerate(ays):
        r = 4 + i
        ws[f"A{r}"] = ay
        inp(ws, f"B{r}", round(off["olep"][ay], 2), FMT_MONEY)
        inp(ws, f"C{r}", round(off["ult"][ay], 2), FMT_MONEY)
        name(wb, f"In_OLEP_{ay}", ws, f"B{r}")
        name(wb, f"In_Ult_{ay}", ws, f"C{r}")
    hdr(ws, 11, 1, ["Expense / profit assumption", "Value", "Source"])
    items = [("Commission", "Comm", "commission"), ("Premium tax", "PremTax", "premium_tax"),
             ("Other variable acquisition", "OtherVar", "other_acquisition_variable"),
             ("Fixed expense ratio", "FixedExp", "general_expense_fixed"),
             ("ULAE (% of loss)", "ULAE", "ulae_pct_of_loss"),
             ("Profit & contingencies", "Profit", "profit_and_contingencies"),
             ("Cat load (% of premium)", "CatLoad", "cat_load_pct_of_premium"),
             ("Rates in effect (months)", "RatesInEffect", "rates_in_effect_months"),
             ("Policy term (months)", "PolicyTerm", "policy_term_months")]
    for i, (lab, nm, key) in enumerate(items):
        r = 12 + i
        ws[f"A{r}"] = lab
        is_months = "months" in lab
        inp(ws, f"B{r}", (a[key] if sol else None), "0" if is_months else FMT_PCT)
        ws[f"C{r}"] = "data/pricing_expense_profit_assumptions.csv"
        name(wb, nm, ws, f"B{r}")
    ws["A23"] = "Proposed effective date"
    ws["A23"].font = BOLD
    inp(ws, "B23", OFFICIAL_EFF_DATE if sol else None, FMT_DATE)
    name(wb, "EffDate", ws, "B23")
    ws["A24"] = "Effective-date assumption"
    ans(ws, "B24")
    ws.merge_cells("B24:E24")
    ws["B24"].alignment = WRAP
    ws.row_dimensions[24].height = 60
    name(wb, "Assumption_EffDate", ws, "B24")
    if sol:
        ws["B24"] = ("Assumed 1-Apr-2026: the email says 'early next year' and a filing plus IT build typically "
                     "needs ~2 months after the 28-Jan sign-off; 1-Jan-2026 has already passed. Each quarter of "
                     "delay adds ~1.3 points to the indication.")
    hdr(ws, 26, 1, ["Trend scenario", "Annual loss trend"])
    for i, (lab, v) in enumerate([("Low", TREND_LOW), ("Base", OFFICIAL_TREND if sol else None), ("High", TREND_HIGH)]):
        r = 27 + i
        ws[f"A{r}"] = lab
        inp(ws, f"B{r}", v, FMT_PCT)
        name(wb, f"LossTrend_{lab}", ws, f"B{r}")
    ws["A31"] = "SCENARIO SWITCH"
    ws["A31"].font = BOLD
    inp(ws, "B31", "Base" if sol else None)
    ws["B31"].fill = ANS_FILL
    dv_list(ws, "B31", ["Low", "Base", "High"])
    name(wb, "Scenario", ws, "B31")
    widths(ws, {"A": 34, "B": 30, "C": 44})

    c = wb.create_sheet("Calcs")
    c["A1"] = "Loss ratio method"
    c["A1"].font = BOLD
    c["A3"] = "Loss trend used"
    ans(c, "B3", '=INDEX(Inputs!B27:B29,MATCH(Scenario,Inputs!A27:A29,0))' if sol else None, FMT_PCT)
    name(wb, "LossTrend_Used", c, "B3")
    c["A4"] = "Eff. date (decimal year)"
    c["A5"] = "Avg accident date, future period"
    if sol:
        c["B4"] = "=YEAR(EffDate)+(EffDate-DATE(YEAR(EffDate),1,1))/365.25"
        c["B5"] = "=B4+(RatesInEffect+PolicyTerm)/24"
        c["C5"] = "= eff date + (rates-in-effect + term)/2, in years"
    c["B4"].number_format = c["B5"].number_format = "0.000"
    hdr(c, 7, 1, ["Accident year", "Avg accident date", "Trend period (yrs)", "Trend factor", "Ultimate ex-cat", "Trended ult x (1+ULAE)", "On-level EP"])
    for i, ay in enumerate(ays):
        r = 8 + i
        c[f"A{r}"] = ay
        if sol:
            c[f"B{r}"] = f"=A{r}+0.5"
            c[f"D{r}"] = f"=(1+$B$3)^C{r}"
            c[f"E{r}"] = f"=Inputs!C{4 + i}"
            c[f"F{r}"] = f"=E{r}*D{r}*(1+ULAE)"
            c[f"G{r}"] = f"=Inputs!B{4 + i}"
        ans(c, f"C{r}", f"=$B$5-B{r}" if sol else None, "0.000")
        name(wb, f"TrendPeriod_{ay}", c, f"C{r}")
        for col, fmt in (("B", "0.000"), ("D", FMT_FACTOR), ("E", FMT_MONEY), ("F", FMT_MONEY), ("G", FMT_MONEY)):
            c[f"{col}{r}"].number_format = fmt
    c["A13"] = "Total"
    if sol:
        for col in "EFG":
            c[f"{col}13"] = f"=SUM({col}8:{col}12)"
            c[f"{col}13"].number_format = FMT_MONEY
    rows = [("Projected loss & LAE ratio ex-cat", None, "=F13/G13"),
            ("Cat load", None, "=CatLoad"),
            ("Projected loss & LAE ratio incl. cat", "ProjLR", "=B15+B16"),
            ("Variable expense ratio", "VarExp", "=Comm+PremTax+OtherVar"),
            ("Fixed expense ratio", None, "=FixedExp"),
            ("Permissible loss ratio (1 - V - Q)", "PermissibleLR", "=1-B18-Profit"),
            ("INDICATED RATE CHANGE", "IndChange", "=(B17+B19)/B20-1")]
    for i, (lab, nm, f) in enumerate(rows):
        r = 15 + i
        c[f"A{r}"] = lab
        if nm:
            ans(c, f"B{r}", f if sol else None, FMT_PCT)
            name(wb, nm, c, f"B{r}")
        else:
            c[f"B{r}"] = f if sol else None
            c[f"B{r}"].number_format = FMT_PCT
    c["A21"].font = BOLD
    widths(c, {"A": 38, "B": 18, "C": 18, "D": 14, "E": 16, "F": 22, "G": 16})

    o = wb.create_sheet("Outputs")
    o["A1"] = "Outputs"
    o["A1"].font = BOLD
    o["A3"] = "Indicated change, current scenario"
    o["B3"] = "=IndChange" if sol else None
    o["B3"].number_format = FMT_PCT
    o["C3"] = "=Scenario" if sol else None
    hdr(o, 5, 1, ["Scenario summary (paste VALUES)", "Loss trend", "Indicated change"])
    for i, lab in enumerate(["Low", "Base", "High"]):
        r = 6 + i
        o[f"A{r}"] = lab
        o[f"B{r}"] = f"=LossTrend_{lab}"
        o[f"B{r}"].number_format = FMT_PCT
        val = None
        if sol:
            trend = {"Low": TREND_LOW, "Base": OFFICIAL_TREND, "High": TREND_HIGH}[lab]
            val = round(R.indication(off["olep"], off["ult"], trend, OFFICIAL_EFF_DATE)["ind_change"], 6)
        inp(o, f"C{r}", val, FMT_PCT)
        o[f"C{r}"].fill = ANS_FILL
        name(wb, f"IndChange_{lab}", o, f"C{r}")
    o["A10"] = "Check: current scenario matches summary"
    o["A10"].fill = CHK_FILL
    if sol:
        o["B10"] = "=ABS(IndChange-INDEX(C6:C8,MATCH(Scenario,A6:A8,0)))<0.0005"
    widths(o, {"A": 38, "B": 14, "C": 18})
    return wb


# ======================================================================
# PROBLEM 5: one-way vs GLM
# ======================================================================
def build_p5(sol: bool) -> openpyxl.Workbook:
    md = R.model_data(2019, 2025).merge(R.policies()[["policy_id", "start_date"]], on="policy_id")
    md["policy_year"] = md.start_date.dt.year
    agg = md.groupby(["policy_year", "age_band", "territory"])[["exposure", "claim_count"]].sum().reset_index()
    yf, yt = 2021, 2025
    glm_ref = R.glm(R.model_data(yf, yt))
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P5: One-way relativities vs a Poisson GLM", [
        "Data: exposure (earned to 31-Dec-2025) and non-cat claim counts by policy year x age band x territory.",
        "Choose the experience period (Inputs) and say why.",
        "Calcs: one-way frequency relativities to the base levels (age 35-49, territory T3) using SUMIFS.",
        "GLM sheet: paste the relativities from your statsmodels fit (starter.py), same years.",
        "Outputs: 3-sentence explanation of why one-way and GLM differ.",
        "Save, then:  python check.py pricing A 5",
    ])
    ws = wb.create_sheet("Inputs")
    ws["A3"], ws["A4"] = "Experience period: first policy year", "Experience period: last policy year"
    inp(ws, "B3", yf if sol else None)
    inp(ws, "B4", yt if sol else None)
    name(wb, "YearFrom", ws, "B3")
    name(wb, "YearTo", ws, "B4")
    ws["A5"] = "Why this period (1-2 sentences)"
    ans(ws, "B5")
    ws.merge_cells("B5:F5")
    ws["B5"].alignment = WRAP
    ws.row_dimensions[5].height = 60
    name(wb, "Assumption_Period", ws, "B5")
    if sol:
        ws["B5"] = ("Used policy years 2021-2025: recent enough to reflect the current book, still ~22,000 "
                    "car-years, and it drops 2019-20 when lockdowns cut frequency unevenly across territories.")
    ws["A7"], ws["B7"] = "Base age band", R.BASE_AGE
    ws["A8"], ws["B8"] = "Base territory", R.BASE_TERR
    widths(ws, {"A": 38, "B": 14})

    d = wb.create_sheet("Data")
    hdr(d, 1, 1, ["policy_year", "age_band", "territory", "exposure", "claim_count"])
    for i, r in enumerate(agg.itertuples(index=False), start=2):
        d.cell(i, 1, int(r.policy_year))
        d.cell(i, 2, r.age_band)
        d.cell(i, 3, r.territory)
        d.cell(i, 4, round(float(r.exposure), 6)).number_format = FMT_EXPO
        d.cell(i, 5, int(r.claim_count))
    last = len(agg) + 1
    widths(d, {"A": 12, "B": 10, "C": 10, "D": 12, "E": 12})

    c = wb.create_sheet("Calcs")
    c["A1"] = "One-way frequency relativities"
    c["A1"].font = BOLD
    o = wb.create_sheet("GLM")
    o["A1"] = "Paste GLM relativities from Python (exp(coef)), base levels = 1"
    o["A1"].font = BOLD
    out = wb.create_sheet("Outputs")
    out["A1"] = "Outputs"
    out["A1"].font = BOLD
    hdr(c, 3, 1, ["Level", "Claims", "Exposure", "Frequency", "Relativity to base"])
    hdr(o, 3, 1, ["Level", "GLM relativity"])
    hdr(out, 3, 1, ["Factor", "Level", "One-way", "GLM", "One-way / GLM"])
    levels = [("age_band", "B", lv, age_tag(lv)) for lv in R.AGE_BANDS] + \
             [("territory", "C", lv, terr_tag(lv)) for lv in R.TERRS]
    base_row = {}
    for i, (fac, col, lv, tag) in enumerate(levels):
        r = 4 + i
        if lv in (R.BASE_AGE, R.BASE_TERR):
            base_row[fac] = r
    for i, (fac, col, lv, tag) in enumerate(levels):
        r = 4 + i
        c[f"A{r}"] = lv
        o[f"A{r}"] = lv
        out[f"A{r}"] = "Age band" if fac == "age_band" else "Territory"
        out[f"B{r}"] = lv
        if sol:
            crit = f'Data!$A$2:$A${last},">="&YearFrom,Data!$A$2:$A${last},"<="&YearTo,Data!${col}$2:${col}${last},A{r}'
            c[f"B{r}"] = f"=SUMIFS(Data!$E$2:$E${last},{crit})"
            c[f"C{r}"] = f"=SUMIFS(Data!$D$2:$D${last},{crit})"
            c[f"D{r}"] = f"=B{r}/C{r}"
            c[f"E{r}"] = f"=D{r}/D${base_row[fac]}"
            key = ("AGE:" if fac == "age_band" else "TERR:") + lv
            o[f"B{r}"] = round(glm_ref[key], 6)
            o[f"B{r}"].font = BLUE
            out[f"E{r}"] = f"=C{r}/D{r}"
        c[f"C{r}"].number_format = FMT_EXPO
        c[f"D{r}"].number_format = "0.0000"
        c[f"E{r}"].number_format = FMT_FACTOR
        o[f"B{r}"].fill = INPUT_FILL
        out[f"E{r}"].number_format = "0.000"
        ans(out, f"C{r}", f"=Calcs!E{r}" if sol else None, FMT_FACTOR)
        ans(out, f"D{r}", f"=GLM!B{r}" if sol else None, FMT_FACTOR)
        name(wb, f"OW_{tag}", out, f"C{r}")
        name(wb, f"GLM_{tag}", out, f"D{r}")
    out["A16"] = "Why do they differ? (exactly 3 sentences)"
    out["A16"].font = BOLD
    ans(out, "A17")
    out.merge_cells("A17:F17")
    out["A17"].alignment = WRAP
    out.row_dimensions[17].height = 110
    name(wb, "Explanation", out, "A17")
    if sol:
        out["A17"] = ("Young drivers are concentrated in the urban territory T1, so age and territory are correlated "
                      "in this book. A one-way analysis of territory therefore picks up part of the young-driver effect "
                      "(and vice versa), overstating T1 and 17-24 and understating the rural territories. The GLM "
                      "estimates both factors at the same time, so each relativity is measured holding the other "
                      "factor's mix constant and the double counting disappears.")
    widths(c, {"A": 12, "B": 10, "C": 14, "D": 12, "E": 16})
    widths(o, {"A": 12, "B": 16})
    widths(out, {"A": 12, "B": 10, "C": 12, "D": 12, "E": 14, "F": 30})
    return wb


BUILDERS = {1: build_p1, 2: build_p2, 3: build_p3, 4: build_p4, 5: build_p5}


def recalc(path: Path):
    """Open in LibreOffice headless and re-save so cached values exist."""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", td, str(path)],
                       check=True, capture_output=True, timeout=900)
        shutil.copy(Path(td) / path.name, path)


def main():
    starters = "--starters" in sys.argv
    only = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(BUILDERS)
    for n in only:
        folder = TRACK / FOLDERS[n]
        (folder / "solutions").mkdir(parents=True, exist_ok=True)
        if starters:
            BUILDERS[n](False).save(folder / "starter.xlsx")
            print("wrote", folder / "starter.xlsx")
        sp = folder / "solutions" / "solution.xlsx"
        BUILDERS[n](True).save(sp)
        recalc(sp)
        print("wrote + recalculated", sp)


if __name__ == "__main__":
    main()
