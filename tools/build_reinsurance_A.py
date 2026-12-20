"""Builds starter.xlsx and solutions/solution.xlsx for every problem in
reinsurance/A from data/corvane/output (run data/corvane/generate.py first).

    python tools/build_reinsurance_A.py            # build all
    python tools/build_reinsurance_A.py 3          # build problem 3 only

Solution workbooks are recalculated with LibreOffice (if installed) so that
their formulas carry saved values, exactly like a file saved by Excel. That is
what check.py reads (openpyxl, data_only=True).
"""
from __future__ import annotations

import datetime as dt
import pathlib
import shutil
import subprocess
import sys
import tempfile

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRACK = ROOT / "reinsurance" / "A"
sys.path.insert(0, str(TRACK))
from _lib import reference as R  # noqa: E402

FOLDERS = {1: "p1_as_if_listing", 2: "p2_apply_programme", 3: "p3_reinstatements",
           4: "p4_burning_cost", 5: "p5_retention_options"}

YELLOW = PatternFill("solid", fgColor="FFF2CC")     # your work / answers
GREEN = PatternFill("solid", fgColor="E2EFDA")      # your stated assumption
GREY = PatternFill("solid", fgColor="D9D9D9")       # headers
BLUE_FONT = Font(color="0000FF")                    # hard-coded inputs
BOLD = Font(bold=True)
MONEY = '#,##0;[Red]-#,##0'
MONEY2 = '#,##0.00'
PCT = '0.00%'
DATE = 'yyyy-mm-dd'


# ------------------------------------------------------------------ helpers
class Book:
    def __init__(self, solution: bool):
        self.wb = openpyxl.Workbook()
        self.wb.remove(self.wb.active)
        self.solution = solution

    def sheet(self, title):
        return self.wb.create_sheet(title)

    def name(self, nm, ws, ref):
        if "$" not in ref:
            col = "".join(ch for ch in ref if ch.isalpha())
            row = "".join(ch for ch in ref if ch.isdigit())
            ref = f"${col}${row}"
        self.wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{ws.title}'!{ref}")

    def name_range(self, nm, ws, c1, r1, c2, r2):
        self.wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{ws.title}'!${c1}${r1}:${c2}${r2}")

    def work(self, ws, ref, formula, fmt=None, fill=YELLOW):
        """A cell the student fills: blank+yellow in starter, formula in solution."""
        c = ws[ref]
        if self.solution:
            c.value = formula
        c.fill = fill
        if fmt:
            c.number_format = fmt
        return c

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.wb.save(path)


def put_input(ws, ref, value, fmt=None):
    c = ws[ref]
    c.value = value
    c.font = BLUE_FONT
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, labels, start_col=1, fill=GREY):
    for j, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + j, value=lab)
        c.font = BOLD
        c.fill = fill
        c.alignment = Alignment(wrap_text=True, vertical="top")


def write_frame(ws, df, start_row=1, start_col=1, fmts=None):
    header(ws, start_row, list(df.columns), start_col)
    fmts = fmts or {}
    for i, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for j, v in enumerate(row):
            col = df.columns[j]
            if isinstance(v, pd.Timestamp):
                v = v.to_pydatetime()
            if pd.isna(v) if not isinstance(v, (list, dict)) else False:
                v = None
            c = ws.cell(row=i, column=start_col + j, value=v)
            if col in fmts:
                c.number_format = fmts[col]
            elif isinstance(v, dt.datetime):
                c.number_format = DATE
    return start_row + len(df)


def widths(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


def dv_list(ws, ref, options):
    dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(ref)


def readme(book, title, lines):
    ws = book.sheet("ReadMe")
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=14)
    r = 3
    for ln in lines:
        ws.cell(row=r, column=1, value=ln)
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Colour key").font = BOLD
    ws.cell(row=r + 1, column=1, value="Blue font = hard-coded input from data / programme")
    ws.cell(row=r + 1, column=1).font = BLUE_FONT
    ws.cell(row=r + 2, column=1, value="Yellow = your formulas / answers (named answer cells are checked)").fill = YELLOW
    ws.cell(row=r + 3, column=1, value="Green = your stated assumption (check.py reads it and grades on that basis)").fill = GREEN
    ws.cell(row=r + 4, column=1, value="Do not move named cells (Formulas > Name Manager). Save before running check.py.")
    ws.column_dimensions["A"].width = 110
    return ws


def answers_block(book, ws, start_row, items, col_label="A", col_val="B"):
    """items: (name, label, formula, fmt). Writes label + named yellow cell."""
    header(ws, start_row, ["Answer", "Value", "Named cell"])
    r = start_row + 1
    for nm, label, formula, fmt in items:
        ws[f"{col_label}{r}"] = label
        book.work(ws, f"{col_val}{r}", formula, fmt)
        ws[f"C{r}"] = nm
        book.name(nm, ws, f"{col_val}{r}")
        r += 1
    widths(ws, {"A": 62, "B": 18, "C": 26})
    return r


# ------------------------------------------------------------------ P1
def build_p1(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Reinsurance A / Problem 1 - As-if large-loss listing", [
        "Goal: restate every historical large loss at 2026 cost levels using the claims inflation index.",
        "1. Inputs: state your target quarter (green cell TargetQuarter) - see the brief for why this is a judgement call.",
        "2. Listing: fill the yellow columns M:Q for every row (loss quarter key, index at loss, index at target, trend factor, as-if incurred).",
        "3. Answers: fill the named yellow cells.",
        "4. Cross-check: complete starter.py (pandas) and run  python check.py reinsurance A 1",
        "Index lookups: XLOOKUP or INDEX/MATCH on the named ranges Idx_Quarter / Idx_Value.",
    ])
    ws = b.sheet("Inputs")
    ws["A1"] = "Problem 1 inputs"
    ws["A1"].font = BOLD
    ws["A3"] = "Target cost level: index quarter to trend to (YYYYQn)"
    c = b.work(ws, "B3", "2026Q3", fill=GREEN)
    if solution:
        c.value = "2026Q3"
    dv_list(ws, "B3", ["2026Q1", "2026Q2", "2026Q3", "2026Q4"])
    b.name("TargetQuarter", ws, "B3")
    ws["A4"] = "Valuation date of listing"
    put_input(ws, "B4", dt.datetime(2025, 12, 31), DATE)
    ws["A5"] = "Listing threshold (incurred, all heads, per occurrence)"
    put_input(ws, "B5", 250_000, MONEY)
    b.name("ListingThreshold", ws, "B5")
    ws["A7"] = "Why this target quarter? (one line)"
    b.work(ws, "B7", "Treaty is losses-occurring for calendar 2026: average loss date is mid-year, so 2026Q3 (1 July 2026)", fill=GREEN)
    widths(ws, {"A": 58, "B": 22})

    idx = R.load_index()
    wi = b.sheet("Index")
    last = write_frame(wi, idx[["quarter", "index", "status"]], fmts={"index": "0.00"})
    for r in range(2, last + 1):
        for col in "AB":
            wi[f"{col}{r}"].font = BLUE_FONT
    b.name_range("Idx_Quarter", wi, "A", 2, "A", last)
    b.name_range("Idx_Value", wi, "B", 2, "B", last)
    widths(wi, {"A": 10, "B": 10, "C": 18})

    lst = R.load_listing()
    cols = ["loss_ref", "policy_id", "loss_date", "report_date", "accident_year", "n_claims",
            "tpbi_incurred", "od_incurred", "paid_to_date", "case_reserve", "incurred", "status"]
    wl = b.sheet("Listing")
    n = write_frame(wl, lst[cols], fmts={c: MONEY2 for c in cols[6:11]})
    header(wl, 1, ["loss_quarter", "index_at_loss", "index_at_target", "trend_factor", "as_if_incurred"],
           start_col=13, fill=YELLOW)
    for r in range(2, n + 1):
        b.work(wl, f"M{r}", f'=YEAR(C{r})&"Q"&ROUNDUP(MONTH(C{r})/3,0)')
        b.work(wl, f"N{r}", f"=INDEX(Idx_Value,MATCH(M{r},Idx_Quarter,0))", "0.00")
        b.work(wl, f"O{r}", "=INDEX(Idx_Value,MATCH(TargetQuarter,Idx_Quarter,0))", "0.00")
        b.work(wl, f"P{r}", f"=O{r}/N{r}", "0.0000")
        b.work(wl, f"Q{r}", f"=K{r}*P{r}", MONEY2)
    widths(wl, {"A": 12, "B": 11, "C": 11, "D": 11, "K": 14, "M": 12, "N": 12, "O": 12, "P": 12, "Q": 15})
    wl.freeze_panes = "B2"

    wa = b.sheet("Answers")
    K, Q = f"Listing!$K$2:$K${n}", f"Listing!$Q$2:$Q${n}"
    answers_block(b, wa, 1, [
        ("P1_TargetIndex", "Index value at your target quarter",
         "=INDEX(Idx_Value,MATCH(TargetQuarter,Idx_Quarter,0))", "0.00"),
        ("P1_TotalHistorical", "Total historical incurred of the listing", f"=SUM({K})", MONEY),
        ("P1_TotalAsIf", "Total as-if incurred", f"=SUM({Q})", MONEY),
        ("P1_AvgFactor", "Weighted average trend factor (as-if total / historical total)",
         "=P1_TotalAsIf/P1_TotalHistorical", "0.0000"),
        ("P1_Count_Over_1m_Hist", "Number of losses > 1,000,000 historical", f'=COUNTIFS({K},">1000000")', "0"),
        ("P1_Count_Over_1m_AsIf", "Number of losses > 1,000,000 as-if", f'=COUNTIFS({Q},">1000000")', "0"),
        ("P1_Count_Over_1250k_AsIf", "Number of as-if losses > 1,250,000 (gross that reaches the 1m XoL retention after 20% QS)",
         f'=COUNTIFS({Q},">1250000")', "0"),
        ("P1_LargestAsIf", "Largest as-if loss", f"=MAX({Q})", MONEY),
        ("P1_CompleteAbove", "As-if level above which the listing is complete for every year (250k threshold applied in 2019Q1, trended to target)",
         '=ListingThreshold*P1_TargetIndex/INDEX(Idx_Value,MATCH("2019Q1",Idx_Quarter,0))', MONEY),
    ])
    return b


# ------------------------------------------------------------------ P2
def p2_sample() -> pd.DataFrame:
    c = R.load_claims()
    c["occ"] = c["policy_id"] + "|" + c["loss_date"].dt.strftime("%Y-%m-%d")
    occ_tot = c.groupby("occ")["incurred"].sum().sort_values(ascending=False)
    top = occ_tot.index[:10]
    big = c[c["occ"].isin(top)]
    small = c[(c["incurred"] > 0) & (c["incurred"] < 50_000)].sample(5, random_state=1)
    s = pd.concat([big, small]).sort_values(["loss_date", "policy_id", "claim_id"])
    s = s[["claim_id", "policy_id", "line", "loss_date", "incurred"]].copy()
    tests = pd.DataFrame([
        {"claim_id": "TEST-1", "policy_id": "TEST", "line": "TPBI", "loss_date": pd.Timestamp("2026-01-10"), "incurred": 1_250_000.0},
        {"claim_id": "TEST-2", "policy_id": "TEST", "line": "TPBI", "loss_date": pd.Timestamp("2026-02-10"), "incurred": 6_000_000.0},
        {"claim_id": "TEST-3", "policy_id": "TEST", "line": "TPBI", "loss_date": pd.Timestamp("2026-03-10"), "incurred": 12_500_000.0},
    ])
    return pd.concat([s, tests], ignore_index=True)


def build_p2(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Reinsurance A / Problem 2 - Apply the QS and per-risk XoL", [
        "Goal: split every claim into QS ceded, Layer 1 ceded, Layer 2 ceded and net retained, and prove gross = net + ceded.",
        "Excel: this sample of claims (all claims of the 10 largest occurrences, 5 small claims, 3 boundary TEST rows).",
        "Python: starter.py applies the same logic to ALL claims in data/corvane/output/claims.csv.",
        "1. Inputs: state your basis for applying the XoL (green cell P2_Basis: CLAIM or OCCURRENCE). Read the brief.",
        "2. Sample: fill columns F:O. Use MIN/MAX layer formulas and the named programme cells - no hard-coded 1,000,000s.",
        "3. Answers: totals and the tie-out (must be 0).",
        "Occurrence = same policy_id and loss_date (all claims of each occurrence in the sample are included).",
    ])
    wp = b.sheet("Programme")
    wp["A1"] = "2026 programme (from data/corvane/output/reinsurance/programme_2026.md)"
    wp["A1"].font = BOLD
    rows = [("QS_Share", "Quota share cession", R.QS, PCT, 3),
            ("L1_Ret", "Layer 1 retention (net of QS)", R.L1_RET, MONEY, 5),
            ("L1_Lim", "Layer 1 limit", R.L1_LIM, MONEY, 6),
            ("L2_Ret", "Layer 2 retention (net of QS)", R.L2_RET, MONEY, 8),
            ("L2_Lim", "Layer 2 limit", R.L2_LIM, MONEY, 9)]
    for nm, lab, v, f, r in rows:
        wp[f"A{r}"] = lab
        put_input(wp, f"B{r}", v, f)
        wp[f"C{r}"] = nm
        b.name(nm, wp, f"B{r}")
    wp["A11"] = "QS inures to the benefit of the XoL: layers apply to the 80% the cedant keeps."
    widths(wp, {"A": 40, "B": 16, "C": 12})

    wi = b.sheet("Inputs")
    wi["A3"] = "Basis for applying the XoL: CLAIM or OCCURRENCE"
    c = b.work(wi, "B3", "OCCURRENCE", fill=GREEN)
    if solution:
        c.value = "OCCURRENCE"
    dv_list(wi, "B3", ["CLAIM", "OCCURRENCE"])
    b.name("P2_Basis", wi, "B3")
    wi["A5"] = "Why? (one line)"
    b.work(wi, "B5", "Per-risk XoL responds to each and every Loss; the broker's listing is per occurrence, all heads combined", fill=GREEN)
    widths(wi, {"A": 50, "B": 24})

    ws = b.sheet("Sample")
    s = p2_sample()
    n = write_frame(ws, s, fmts={"incurred": MONEY2})
    header(ws, 1, ["occ_key", "occ_gross", "qs_ceded", "net_of_qs", "layer_base (net)", "share_of_occ",
                   "l1_ceded", "l2_ceded", "net_retained", "check (should be 0)"], start_col=6, fill=YELLOW)
    for r in range(2, n + 1):
        b.work(ws, f"F{r}", f'=B{r}&"|"&TEXT(D{r},"yyyy-mm-dd")')
        b.work(ws, f"G{r}", f"=SUMIFS($E$2:$E${n},$F$2:$F${n},F{r})", MONEY2)
        b.work(ws, f"H{r}", f"=E{r}*QS_Share", MONEY2)
        b.work(ws, f"I{r}", f"=E{r}-H{r}", MONEY2)
        b.work(ws, f"J{r}", f'=IF(P2_Basis="OCCURRENCE",G{r}*(1-QS_Share),I{r})', MONEY2)
        b.work(ws, f"K{r}", f'=IF(P2_Basis="OCCURRENCE",IF(J{r}>0,I{r}/J{r},0),1)', "0.0000")
        b.work(ws, f"L{r}", f"=MIN(L1_Lim,MAX(0,J{r}-L1_Ret))*K{r}", MONEY2)
        b.work(ws, f"M{r}", f"=MIN(L2_Lim,MAX(0,J{r}-L2_Ret))*K{r}", MONEY2)
        b.work(ws, f"N{r}", f"=I{r}-L{r}-M{r}", MONEY2)
        b.work(ws, f"O{r}", f"=E{r}-H{r}-L{r}-M{r}-N{r}", MONEY2)
    widths(ws, {"A": 10, "B": 10, "D": 11, "E": 14, "F": 20, "G": 14, "H": 13, "I": 13, "J": 14,
                "K": 9, "L": 13, "M": 13, "N": 14, "O": 10})
    ws.freeze_panes = "B2"

    wa = b.sheet("Answers")
    rng = lambda col: f"Sample!${col}$2:${col}${n}"  # noqa: E731
    answers_block(b, wa, 1, [
        ("P2_Total_Gross", "Sample total gross incurred", f"=SUM({rng('E')})", MONEY),
        ("P2_Total_QS", "Sample total QS ceded", f"=SUM({rng('H')})", MONEY),
        ("P2_Total_L1", "Sample total Layer 1 ceded", f"=SUM({rng('L')})", MONEY),
        ("P2_Total_L2", "Sample total Layer 2 ceded", f"=SUM({rng('M')})", MONEY),
        ("P2_Total_Net", "Sample total net retained", f"=SUM({rng('N')})", MONEY),
        ("P2_TieOut", "Tie-out: gross - QS - L1 - L2 - net (must be 0)",
         "=P2_Total_Gross-P2_Total_QS-P2_Total_L1-P2_Total_L2-P2_Total_Net", MONEY2),
    ])
    return b


# ------------------------------------------------------------------ P3
def build_p3(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Reinsurance A / Problem 3 - Reinstatements and the annual aggregate limit (Layer 1)", [
        "Goal: for each period (accident years replayed as-if through the 2026 Layer 1, plus the broker's stress scenarios S1-S3)",
        "work out what the reinsurer actually pays (after the AAL) and the reinstatement premium (RIP) the cedant pays back.",
        "1. Layer: fill P3_AAL and state RIP_Basis (green): AMOUNT (pro rata as to amount only) or AMOUNT_TIME (amount and time).",
        "2. Losses: rows are sorted by period then loss date - order matters for aggregate features. Fill E:M.",
        "3. Summary: one row per period. Fill the yellow cells (named per period).",
        "Time factor (if AMOUNT_TIME) = days from loss date to the end of that loss's year / 365.",
        "As-if gross amounts are at 2026Q3 cost level (your manager's version of problem 1).",
    ])
    wl = b.sheet("Layer")
    wl["A1"] = "Layer 1 terms"
    wl["A1"].font = BOLD
    items = [("L_Ret", "Retention (net of QS)", R.L1_RET, MONEY, 3), ("L_Lim", "Limit", R.L1_LIM, MONEY, 4),
             ("QS_Share", "QS cession (inures)", R.QS, PCT, 5), ("Deposit", "Deposit premium (100% of annual premium)", R.DEPOSIT_L1, MONEY, 6),
             ("R1_Rate", "Reinstatement 1 rate", R.REINST_RATES[0], PCT, 8),
             ("R2_Rate", "Reinstatement 2 rate", R.REINST_RATES[1], PCT, 9),
             ("N_Reinst", "Number of reinstatements", len(R.REINST_RATES), "0", 10)]
    for nm, lab, v, f, r in items:
        wl[f"A{r}"] = lab
        put_input(wl, f"B{r}", v, f)
        wl[f"C{r}"] = nm
        b.name(nm, wl, f"B{r}")
    wl["A12"] = "Annual aggregate limit (AAL)"
    b.work(wl, "B12", "=L_Lim*(1+N_Reinst)", MONEY)
    wl["C12"] = "P3_AAL"
    b.name("P3_AAL", wl, "B12")
    wl["A14"] = "RIP basis: AMOUNT or AMOUNT_TIME"
    c = b.work(wl, "B14", "AMOUNT", fill=GREEN)
    if solution:
        c.value = "AMOUNT"
    dv_list(wl, "B14", ["AMOUNT", "AMOUNT_TIME"])
    wl["C14"] = "RIP_Basis"
    b.name("RIP_Basis", wl, "B14")
    wl["A15"] = "Why? (one line)"
    b.work(wl, "B15", "Slip is silent on time; per-risk motor reinstatements are market-standard 'pro rata as to amount only'", fill=GREEN)
    widths(wl, {"A": 42, "B": 18, "C": 12})

    inp = R.p3_inputs()
    ws = b.sheet("Losses")
    n = write_frame(ws, inp, fmts={"as_if_gross": MONEY})
    header(ws, 1, ["net_of_qs", "layer_loss", "cum_before", "cum_after", "recovered (after AAL)",
                   "reinst_1_amount", "reinst_2_amount", "time_factor", "rip"], start_col=5, fill=YELLOW)
    for r in range(2, n + 1):
        b.work(ws, f"E{r}", f"=D{r}*(1-QS_Share)", MONEY)
        b.work(ws, f"F{r}", f"=MIN(L_Lim,MAX(0,E{r}-L_Ret))", MONEY)
        b.work(ws, f"G{r}", f"=SUMIFS($F$1:F{r - 1},$A$1:A{r - 1},A{r})", MONEY)
        b.work(ws, f"H{r}", f"=G{r}+F{r}", MONEY)
        b.work(ws, f"I{r}", f"=MIN(H{r},P3_AAL)-MIN(G{r},P3_AAL)", MONEY)
        b.work(ws, f"J{r}", f"=MAX(0,MIN(H{r},L_Lim)-MAX(G{r},0))", MONEY)
        b.work(ws, f"K{r}", f"=MAX(0,MIN(H{r},2*L_Lim)-MAX(G{r},L_Lim))", MONEY)
        b.work(ws, f"L{r}", f'=IF(RIP_Basis="AMOUNT_TIME",(DATE(YEAR(C{r})+1,1,1)-C{r})/365,1)', "0.0000")
        b.work(ws, f"M{r}", f"=(R1_Rate*J{r}+R2_Rate*K{r})/L_Lim*Deposit*L{r}", MONEY)
    widths(ws, {"A": 8, "B": 11, "C": 11, "D": 13, **{c: 14 for c in "EFGHIJKM"}, "L": 10})
    ws.freeze_panes = "C2"

    wsum = b.sheet("Summary")
    header(wsum, 1, ["period", "layer_loss (before AAL)", "recovered", "unrecovered (AAL)", "reinstatements used", "RIP"])
    rr = lambda col: f"Losses!${col}$2:${col}${n}"  # noqa: E731
    r = 2
    for p in R.PERIODS:
        wsum[f"A{r}"] = p
        b.work(wsum, f"B{r}", f"=SUMIFS({rr('F')},{rr('A')},A{r})", MONEY)
        b.work(wsum, f"C{r}", f"=SUMIFS({rr('I')},{rr('A')},A{r})", MONEY)
        b.work(wsum, f"D{r}", f"=B{r}-C{r}", MONEY)
        b.work(wsum, f"E{r}", f"=MIN(C{r},N_Reinst*L_Lim)/L_Lim", "0.00")
        b.work(wsum, f"F{r}", f"=SUMIFS({rr('M')},{rr('A')},A{r})", MONEY)
        b.name(f"P3_Rec_{p}", wsum, f"C{r}")
        b.name(f"P3_Unrec_{p}", wsum, f"D{r}")
        b.name(f"P3_RIP_{p}", wsum, f"F{r}")
        r += 1
    last_ay = 1 + len(R.YEARS)
    r += 1
    wsum[f"A{r}"] = "History AY2019-AY2025 totals"
    wsum[f"A{r}"].font = BOLD
    for col, nm in [("B", "P3_Hist_LayerLoss"), ("C", "P3_Hist_Recovered"), ("F", "P3_Hist_RIP")]:
        b.work(wsum, f"{col}{r}", f"=SUM({col}2:{col}{last_ay})", MONEY)
        b.name(nm, wsum, f"{col}{r}")
    wsum[f"A{r + 2}"] = "Named cells: P3_Rec_<period>, P3_Unrec_<period>, P3_RIP_<period>, P3_Hist_LayerLoss, P3_Hist_Recovered, P3_Hist_RIP"
    widths(wsum, {"A": 30, "B": 16, "C": 14, "D": 16, "E": 14, "F": 14})
    return b


# ------------------------------------------------------------------ P4
def build_p4(solution: bool, exclude_2020_solution="NO") -> Book:
    b = Book(solution)
    readme(b, "Reinsurance A / Problem 4 - Burning cost price for Layer 1 (2m xs 1m)", [
        "Goal: price Layer 1 by burning cost, load it to a technical premium, and show sensitivity to 2026 claims inflation.",
        "1. Scenario: the inflation switch InflScenario drives the 2026 index quarters (Index!B46:B49) - build that link.",
        "   State your Exclude2020 assumption (green).",
        "2. Listing: as-if to 2026Q3 using the scenario-driven index, net of QS, layer loss.",
        "3. Years: on-level GNPI to 2026 rate level, layer loss by year, develop (LDF), cap at AAL, burning cost.",
        "4. Pricing: technical premium = expected loss x (1 + risk load) / (1 - brokerage - reinsurer expenses).",
        "5. Flip InflScenario to Low / Base / High and paste the three technical premiums as values (P4_TP_*). Leave the switch on Base when you save.",
    ])
    sc = b.sheet("Scenario")
    sc["A1"] = "Scenario switch"
    sc["A1"].font = BOLD
    sc["A3"] = "Inflation scenario for 2026 (Low / Base / High)"
    put_input(sc, "B3", "Base").fill = GREEN
    dv_list(sc, "B3", ["Low", "Base", "High"])
    b.name("InflScenario", sc, "B3")
    header(sc, 5, ["scenario", "annual claims inflation 2026"])
    for i, (k, v) in enumerate(R.load_scenarios().items(), start=6):
        sc[f"A{i}"] = k
        put_input(sc, f"B{i}", v, PCT)
    sc["A10"] = "Selected 2026 inflation rate"
    b.work(sc, "B10", "=INDEX($B$6:$B$8,MATCH(InflScenario,$A$6:$A$8,0))", PCT)
    b.name("Infl_Rate", sc, "B10")
    sc["A12"] = "Exclude 2020 from the experience period? (YES / NO)"
    c = b.work(sc, "B12", exclude_2020_solution, fill=GREEN)
    if solution:
        c.value = exclude_2020_solution
    dv_list(sc, "B12", ["YES", "NO"])
    b.name("Exclude2020", sc, "B12")
    sc["A13"] = "Why? (one line)"
    b.work(sc, "B13", "Large-loss experience is thin; 2020 lockdown cut frequency, not large-loss severity: keep all 7 years and flag it", fill=GREEN)
    widths(sc, {"A": 50, "B": 18})

    idx = R.load_index()
    wi = b.sheet("Index")
    hist = idx[idx["status"] == "Actual"][["quarter", "index", "q", "status"]]
    last = write_frame(wi, hist, fmts={"index": "0.00"})
    for r in range(2, last + 1):
        wi[f"A{r}"].font = wi[f"B{r}"].font = BLUE_FONT
    base_row = last  # 2025Q4
    for q in range(1, 5):
        r = last + q
        wi[f"A{r}"] = f"2026Q{q}"
        wi[f"C{r}"] = q
        wi[f"D{r}"] = "Projected (scenario)"
        b.work(wi, f"B{r}", f"=$B${base_row}*(1+Infl_Rate)^(C{r}/4)", "0.00")
    end = last + 4
    b.name_range("Idx_Quarter", wi, "A", 2, "A", end)
    b.name_range("Idx_Value", wi, "B", 2, "B", end)
    widths(wi, {"A": 10, "B": 10, "C": 5, "D": 20})

    lst = R.load_listing()[["loss_ref", "loss_date", "accident_year", "incurred"]]
    wl = b.sheet("Listing")
    n = write_frame(wl, lst, fmts={"incurred": MONEY2})
    header(wl, 1, ["loss_quarter", "index_at_loss", "as_if_2026Q3", "net_of_qs", "layer_loss"], start_col=5, fill=YELLOW)
    for r in range(2, n + 1):
        b.work(wl, f"E{r}", f'=YEAR(B{r})&"Q"&ROUNDUP(MONTH(B{r})/3,0)')
        b.work(wl, f"F{r}", f"=INDEX(Idx_Value,MATCH(E{r},Idx_Quarter,0))", "0.00")
        b.work(wl, f"G{r}", f'=D{r}*INDEX(Idx_Value,MATCH("2026Q3",Idx_Quarter,0))/F{r}', MONEY)
        b.work(wl, f"H{r}", f"=G{r}*(1-QS_Share)", MONEY)
        b.work(wl, f"I{r}", f"=MIN(L_Lim,MAX(0,H{r}-L_Ret))", MONEY)
    widths(wl, {"A": 12, "B": 11, "C": 8, "D": 14, "E": 11, "F": 11, "G": 14, "H": 14, "I": 14})
    wl.freeze_panes = "B2"

    wp = b.sheet("Pricing")
    wp["A1"] = "Layer 1 pricing inputs"
    wp["A1"].font = BOLD
    gn = R.load_gnpi().set_index("year")
    items = [("L_Ret", "Retention (net of QS)", R.L1_RET, MONEY, 3), ("L_Lim", "Limit", R.L1_LIM, MONEY, 4),
             ("N_Reinst", "Reinstatements", 2, "0", 5), ("QS_Share", "QS cession (inures)", R.QS, PCT, 6),
             ("Brokerage", "Brokerage (% of reinsurance premium)", R.BROKERAGE, PCT, 7),
             ("RI_Expenses", "Reinsurer expenses (% of premium)", R.RI_EXPENSES, PCT, 8),
             ("Risk_Load", "Risk / capital load (% of expected loss)", R.RISK_LOAD, PCT, 9),
             ("GNPI_2026", "2026 plan GNPI (earned, net of QS)", float(gn.loc[2026, "gnpi"]), MONEY, 10),
             ("RL_2026", "2026 rate level index (incl. +5% planned)", float(gn.loc[2026, "rate_level_index"]), "0.000000", 11),
             ("Quoted", "Reinsurer's quoted deposit premium", R.DEPOSIT_L1, MONEY, 12)]
    for nm, lab, v, f, r in items:
        wp[f"A{r}"] = lab
        put_input(wp, f"B{r}", v, f)
        wp[f"C{r}"] = nm
        b.name(nm, wp, f"B{r}")
    wp["A13"] = "Annual aggregate limit"
    b.work(wp, "B13", "=L_Lim*(1+N_Reinst)", MONEY)
    wp["C13"] = "AAL"
    b.name("AAL", wp, "B13")

    wy = b.sheet("Years")
    header(wy, 1, ["accident_year", "gnpi (earned, net QS)", "rate_level_index", "on_level_factor", "on-levelled GNPI",
                   "as-if layer loss", "LDF", "developed", "capped at AAL", "included (1/0)", "burning cost %"])
    ldf = R.load_ldfs()
    for i, y in enumerate(R.YEARS, start=2):
        wy[f"A{i}"] = y
        put_input(wy, f"B{i}", float(gn.loc[y, "gnpi"]), MONEY)
        put_input(wy, f"C{i}", float(gn.loc[y, "rate_level_index"]), "0.000000")
        put_input(wy, f"G{i}", ldf[y], "0.00")
        b.work(wy, f"D{i}", f"=RL_2026/C{i}", "0.0000")
        b.work(wy, f"E{i}", f"=B{i}*D{i}", MONEY)
        b.work(wy, f"F{i}", f"=SUMIFS(Listing!$I$2:$I${n},Listing!$C$2:$C${n},A{i})", MONEY)
        b.work(wy, f"H{i}", f"=F{i}*G{i}", MONEY)
        b.work(wy, f"I{i}", f"=MIN(AAL,H{i})", MONEY)
        b.work(wy, f"J{i}", f'=IF(AND(Exclude2020="YES",A{i}=2020),0,1)', "0")
        b.work(wy, f"K{i}", f"=I{i}/E{i}", PCT)
    ly = 1 + len(R.YEARS)
    widths(wy, {c: 15 for c in "ABCDEFGHIJK"})
    wy[f"A{ly + 2}"] = "Rate changes assumed effective 1 Jan; earned premium of year y treated as written at year y's rate level (simplification)."

    r = answers_block(b, wp, 16, [
        ("P4_BC_Rate", "Burning cost rate (sum capped losses / sum on-levelled GNPI, included years)",
         f"=SUMPRODUCT(Years!I2:I{ly},Years!J2:J{ly})/SUMPRODUCT(Years!E2:E{ly},Years!J2:J{ly})", "0.000%"),
        ("P4_ExpectedLoss", "Expected 2026 layer loss", "=P4_BC_Rate*GNPI_2026", MONEY),
        ("P4_TechPremium", "Technical premium", "=P4_ExpectedLoss*(1+Risk_Load)/(1-Brokerage-RI_Expenses)", MONEY),
        ("P4_RateOnGNPI", "Technical rate on GNPI", "=P4_TechPremium/GNPI_2026", "0.000%"),
        ("P4_ROL", "Rate on line (technical premium / limit)", "=P4_TechPremium/L_Lim", "0.0%"),
        ("P4_QuoteVsTech", "Quoted premium vs technical (quoted / technical - 1)", "=Quoted/P4_TechPremium-1", "0.0%"),
    ])
    wp[f"A{r + 1}"] = "Scenario results - paste values after flipping InflScenario (Paste Special > Values)"
    wp[f"A{r + 1}"].font = BOLD
    pasted = R.p4_answers(exclude_2020_solution == "YES") if solution else {}
    for j, s in enumerate(["Low", "Base", "High"]):
        rr_ = r + 2 + j
        nm = f"P4_TP_{s}"
        wp[f"A{rr_}"] = f"Technical premium - {s} scenario (value)"
        c = b.work(wp, f"B{rr_}", pasted.get(nm), MONEY)
        wp[f"C{rr_}"] = nm
        b.name(nm, wp, f"B{rr_}")
    return b


# ------------------------------------------------------------------ P5
def build_p5(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Reinsurance A / Problem 5 - Layer 1 retention options for the CFO", [
        "Goal: compare three Layer 1 retentions on ceded premium, expected recoveries, net loss ratio and worst-year retained cost.",
        "1. Inputs: state LayerBasis (green): FIXED_TOP (layer top stays at 3m, where Layer 2 attaches) or FIXED_LIMIT (limit stays 2m).",
        "2. Options: limits follow from LayerBasis. Losses: layer loss per option and existing Layer 2.",
        "3. Years: annual layer loss per option, developed and capped (burning cost), and retained large-loss cost (undeveloped, as-if).",
        "4. Options: fill the named answers, then write the CFO page in cfo_summary.md.",
        "Pricing basis agreed after problem 4: Base inflation, all 7 years, same loadings. Net losses are as-if 2026Q3, net of QS.",
    ])
    wi = b.sheet("Inputs")
    gn = R.load_gnpi().set_index("year")
    items = [("GNPI_2026", "2026 plan GNPI (earned, net of QS)", float(gn.loc[2026, "gnpi"]), MONEY, 3),
             ("Plan_LR", "2026 plan gross loss ratio (all claims)", R.P5_PLAN_GROSS_LR, PCT, 4),
             ("QS_Share", "QS cession", R.QS, PCT, 5),
             ("L2_Ret", "Existing Layer 2 retention", R.L2_RET, MONEY, 6),
             ("L2_Lim", "Existing Layer 2 limit", R.L2_LIM, MONEY, 7),
             ("L2_AAL", "Existing Layer 2 AAL", 2 * R.L2_LIM, MONEY, 8),
             ("N_Reinst", "Layer 1 reinstatements (all options)", 2, "0", 9),
             ("Brokerage", "Brokerage", R.BROKERAGE, PCT, 10), ("RI_Expenses", "Reinsurer expenses", R.RI_EXPENSES, PCT, 11),
             ("Risk_Load", "Risk load", R.RISK_LOAD, PCT, 12),
             ("Fixed_Top", "Current Layer 1 top (= Layer 2 attachment)", R.P5_FIXED_TOP, MONEY, 13),
             ("Current_Limit", "Current Layer 1 limit", R.L1_LIM, MONEY, 14)]
    for nm, lab, v, f, r in items:
        wi[f"A{r}"] = lab
        put_input(wi, f"B{r}", v, f)
        wi[f"C{r}"] = nm
        b.name(nm, wi, f"B{r}")
    wi["A16"] = "Layer basis: FIXED_TOP or FIXED_LIMIT"
    c = b.work(wi, "B16", "FIXED_TOP", fill=GREEN)
    if solution:
        c.value = "FIXED_TOP"
    dv_list(wi, "B16", ["FIXED_TOP", "FIXED_LIMIT"])
    wi["C16"] = "LayerBasis"
    b.name("LayerBasis", wi, "B16")
    wi["A17"] = "Why? (one line)"
    b.work(wi, "B17", "Layer 2 attaches at 3m: keeping the top at 3m avoids a gap (750k) or an overlap (1.5m) with Layer 2", fill=GREEN)
    widths(wi, {"A": 46, "B": 18, "C": 14})

    wo = b.sheet("Options")
    header(wo, 1, ["", "Option A", "Option B (current)", "Option C"])
    wo["A2"] = "Retention"
    for col, ret in zip("BCD", R.P5_RETENTIONS):
        put_input(wo, f"{col}2", ret, MONEY)
    keys = [f"{r // 1000}k" for r in R.P5_RETENTIONS]

    net = R.p5_net_losses()
    lst = R.load_listing()
    wl = b.sheet("Losses")
    df = pd.DataFrame({"loss_ref": lst["loss_ref"], "accident_year": lst["accident_year"], "net_as_if": net})
    n = write_frame(wl, df, fmts={"net_as_if": MONEY})
    header(wl, 1, ["L1 option A", "L1 option B", "L1 option C", "Layer 2"], start_col=4, fill=YELLOW)
    for r in range(2, n + 1):
        wl[f"C{r}"].font = BLUE_FONT
        for col, oc in zip("DEF", "BCD"):
            b.work(wl, f"{col}{r}", f"=MIN(Options!${oc}$3,MAX(0,C{r}-Options!${oc}$2))", MONEY)
        b.work(wl, f"G{r}", f"=MIN(L2_Lim,MAX(0,C{r}-L2_Ret))", MONEY)
    widths(wl, {"A": 12, "B": 12, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14})

    wy = b.sheet("Years")
    header(wy, 1, ["accident_year", "on-levelled GNPI", "LDF", "layer A", "layer B", "layer C",
                   "dev+capped A", "dev+capped B", "dev+capped C", "total net large", "Layer 2 (capped)",
                   "retained A", "retained B", "retained C"])
    olf = R.on_level_factors(R.load_gnpi())
    ldf = R.load_ldfs()
    rr = lambda col: f"Losses!${col}$2:${col}${n}"  # noqa: E731
    for i, y in enumerate(R.YEARS, start=2):
        wy[f"A{i}"] = y
        put_input(wy, f"B{i}", round(float(gn.loc[y, "gnpi"]) * olf[y], 2), MONEY)
        put_input(wy, f"C{i}", ldf[y], "0.00")
        for col, lc, oc in zip("DEF", "DEF", "BCD"):
            b.work(wy, f"{col}{i}", f"=SUMIFS({rr(lc)},{rr('B')},$A{i})", MONEY)
        for col, src, oc in zip("GHI", "DEF", "BCD"):
            b.work(wy, f"{col}{i}", f"=MIN(Options!${oc}$4,{src}{i}*$C{i})", MONEY)
        b.work(wy, f"J{i}", f"=SUMIFS({rr('C')},{rr('B')},$A{i})", MONEY)
        b.work(wy, f"K{i}", f"=MIN(L2_AAL,SUMIFS({rr('G')},{rr('B')},$A{i}))", MONEY)
        for col, src, oc in zip("LMN", "DEF", "BCD"):
            b.work(wy, f"{col}{i}", f"=$J{i}-MIN({src}{i},Options!${oc}$4)-$K{i}", MONEY)
    ly = 1 + len(R.YEARS)
    widths(wy, {c: 14 for c in "ABCDEFGHIJKLMN"})

    rows = [("Limit", "P5_Limit", lambda c: f'=IF(LayerBasis="FIXED_TOP",Fixed_Top-{c}2,Current_Limit)', MONEY),
            ("AAL (limit x (1 + reinstatements))", None, lambda c: f"={c}3*(1+N_Reinst)", MONEY),
            ("Burning cost rate", None, lambda c: f"=SUM(Years!{ {'B': 'G', 'C': 'H', 'D': 'I'}[c] }2:{ {'B': 'G', 'C': 'H', 'D': 'I'}[c] }{ly})/SUM(Years!$B$2:$B${ly})", "0.000%"),
            ("Expected recoveries 2026", "P5_Rec", lambda c: f"={c}5*GNPI_2026", MONEY),
            ("Layer 1 premium (technical)", "P5_Prem", lambda c: f"={c}6*(1+Risk_Load)/(1-Brokerage-RI_Expenses)", MONEY),
            ("Net cost of Layer 1 (premium - expected recoveries)", None, lambda c: f"={c}7-{c}6", MONEY),
            ("Net premium (GNPI - Layer 1 premium)", None, lambda c: f"=GNPI_2026-{c}7", MONEY),
            ("Net expected losses (GNPI x plan LR - recoveries)", None, lambda c: f"=GNPI_2026*Plan_LR-{c}6", MONEY),
            ("Net loss ratio", "P5_NetLR", lambda c: f"={c}10/{c}9", "0.00%"),
            ("Worst-year retained large-loss cost (as-if, after L1 option and Layer 2)", "P5_Worst",
             lambda c: f"=MAX(Years!{ {'B': 'L', 'C': 'M', 'D': 'N'}[c] }2:{ {'B': 'L', 'C': 'M', 'D': 'N'}[c] }{ly})", MONEY)]
    for i, (lab, nm, f, fmt) in enumerate(rows, start=3):
        wo[f"A{i}"] = lab
        for col, key in zip("BCD", keys):
            b.work(wo, f"{col}{i}", f(col), fmt)
            if nm:
                b.name(f"{nm}_{key}", wo, f"{col}{i}")
    wo["A15"] = "Named answers: P5_Limit_*, P5_Rec_*, P5_Prem_*, P5_NetLR_*, P5_Worst_*  with * = 750k, 1000k, 1500k"
    widths(wo, {"A": 66, "B": 16, "C": 18, "D": 16})
    return b


BUILDERS = {1: build_p1, 2: build_p2, 3: build_p3, 4: build_p4, 5: build_p5}


def recalc(path: pathlib.Path):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        print(f"  ! LibreOffice not found: {path.name} has formulas but no saved values. Open in Excel and save.")
        return
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([soffice, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", td, str(path)],
                       check=True, capture_output=True)
        shutil.copy(pathlib.Path(td) / path.name, path)


def main(argv):
    which = [int(a) for a in argv] or list(BUILDERS)
    for p in which:
        folder = TRACK / FOLDERS[p]
        BUILDERS[p](False).save(folder / "starter.xlsx")
        sol = folder / "solutions" / "solution.xlsx"
        BUILDERS[p](True).save(sol)
        recalc(sol)
        print(f"built problem {p}: {folder.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
