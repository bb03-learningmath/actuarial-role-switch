"""Builds the Excel workbooks for reinsurance/B (problems 3 and 4 have workbooks)
from data/corvane/output (run data/corvane/generate.py first), and refreshes the solution outputs.

    python tools/build_reinsurance_B.py               # solutions only (safe: never touches starters)
    python tools/build_reinsurance_B.py --starters    # also overwrite starter.xlsx files

What it does:
* runs each solutions/solution.py (P1-P4) so the model plots and CSVs are current
* writes solutions/solution.xlsx for P3 and P4 with formulas, and the simulated values pasted in
  exactly as a student would paste them (100,000 years, seed 2026)
* recalculates the solution workbooks with LibreOffice (if installed) so the formulas carry
  saved values, like a file saved by Excel. check.py reads those (openpyxl, data_only=True).
"""
from __future__ import annotations

import importlib.util
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import openpyxl
import pandas as pd
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRACK = ROOT / "reinsurance" / "B"
sys.path.insert(0, str(TRACK))
from _lib import reference as R  # noqa: E402

FOLDERS = {1: "p1_severity_fit", 2: "p2_layer_simulation", 3: "p3_cat_xol",
           4: "p4_programme_comparison", 5: "p5_recommendation"}

YELLOW = PatternFill("solid", fgColor="FFF2CC")
GREEN = PatternFill("solid", fgColor="E2EFDA")
GREY = PatternFill("solid", fgColor="D9D9D9")
BLUE_FONT = Font(color="0000FF")
BOLD = Font(bold=True)
MONEY = '#,##0;[Red]-#,##0'
PCT = '0.00%'
RATE = '0.000000'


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

    def work(self, ws, ref, value, fmt=None, fill=YELLOW):
        """A cell the student fills: blank + yellow in the starter, formula or pasted value in the solution."""
        c = ws[ref]
        if self.solution:
            c.value = value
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


def header(ws, row, labels, start_col=1):
    for j, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + j, value=lab)
        c.font = BOLD
        c.fill = GREY
        c.alignment = Alignment(wrap_text=True, vertical="top")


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
    ws.cell(row=r + 1, column=1, value="Blue font = hard-coded input from data / quote").font = BLUE_FONT
    ws.cell(row=r + 2, column=1, value="Yellow = your formulas, or values you paste from Python (checked)").fill = YELLOW
    ws.cell(row=r + 3, column=1, value="Green = your stated assumption (check.py grades on that basis)").fill = GREEN
    ws.cell(row=r + 4, column=1, value="Do not move named cells (Formulas > Name Manager). Save before running check.py.")
    ws.column_dimensions["A"].width = 120
    return ws


def load_solution(n):
    p = TRACK / FOLDERS[n] / "solutions" / "solution.py"
    spec = importlib.util.spec_from_file_location(f"sol_{n}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_solution(n):
    p = TRACK / FOLDERS[n] / "solutions" / "solution.py"
    subprocess.run([sys.executable, str(p)], check=True, capture_output=True)


# ------------------------------------------------------------------ P3
P3_SUMMARY = [  # name, label, solution formula (or None = paste from Python), format
    ("P3_TotalRate", "Total annual rate of the event set (events a year)", "=SUM(Ev_Rate)", "0.0000"),
    ("P3_EL_Event", "Expected annual gross cat loss (100%)", "=SUMPRODUCT(Ev_Rate,Ev_Loss)", MONEY),
    ("P3_EL_Occ_Analytic", "Occurrence cover: expected recovery to Corvane, from the event set (no AAL)",
     "=SUMPRODUCT(Ev_Rate,Ev_OccLayer)*RecShare", MONEY),
    ("P3_EL_Occ_Sim", "Occurrence cover: expected recovery, simulated (paste)", None, MONEY),
    ("P3_EL_Agg_Sim", "Aggregate cover: expected recovery, simulated (paste)", None, MONEY),
    ("P3_PAttach_Occ", "Occurrence cover: P(any recovery in a year), simulated (paste)", None, PCT),
    ("P3_PAttach_Agg", "Aggregate cover: P(any recovery in a year), simulated (paste)", None, PCT),
    ("P3_Mult_Occ", "Occurrence cover: premium / expected recovery", "=Prem_Occ/P3_EL_Occ_Sim", "0.00"),
    ("P3_Mult_Agg", "Aggregate cover: premium / expected recovery", "=Prem_Agg/P3_EL_Agg_Sim", "0.00"),
]
P3_RP_COLS = ["return_period", "analytic_gross_oep", "gross_oep", "gross_aep", "net_aep_no_cover",
              "net_aep_occ", "net_aep_agg", "oep_tie_out"]


def build_p3(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Problem 3: catastrophe XoL, occurrence vs aggregate", [
        "Inputs: state your basis (green B3: NET or GROSS) and why (B4). The cover terms are from Halden Re's quote.",
        "Events: the event set. Fill the yellow columns F:J down all 2,000 rows (one formula per column, filled down).",
        "  F covered loss (the event loss on your basis), G occurrence-layer loss, H cumulative rate (largest event first),",
        "  I exceedance probability = 1 - EXP(-H), J return period = 1 / I.",
        "RP: column B = the OEP loss at each return period straight from the event set (a formula on Events).",
        "  Columns C:G: paste the values from sim_rp_table.csv (run starter.py). Column H: tie-out of simulated vs event-set OEP.",
        "Summary: formulas where shown, the simulated values pasted from sim_summary.csv.",
        "Then: python check.py reinsurance B 3",
    ])
    sol = load_solution(3) if solution else None
    # Inputs
    wi = b.sheet("Inputs")
    wi["A1"] = "Inputs and assumption"
    wi["A1"].font = Font(bold=True, size=12)
    wi["A3"] = "Cat cover basis (NET = QS inures, cover on Corvane's 80%; GROSS = on 100%, recoveries shared)"
    c = b.work(wi, "B3", "NET", fill=GREEN)
    dv_list(wi, "B3", ["NET", "GROSS"])
    b.name("CatBasis", wi, "B3")
    wi["A4"] = "Why (one line)"
    b.work(wi, "B4", "Same as the per-risk XoL; Corvane pays all the premium so it should keep all the recoveries.",
           fill=GREEN)
    b.name("CatBasisNote", wi, "B4")
    rows = [("A6", "Quota share cession", "B6", 0.20, PCT, "QS"),
            ("A8", "Occurrence cover: retention (each and every event)", "B8", 3_000_000, MONEY, "Occ_Ret"),
            ("A9", "Occurrence cover: limit", "B9", 8_000_000, MONEY, "Occ_Lim"),
            ("A10", "Occurrence cover: number of reinstatements (@100%)", "B10", 1, "0", "Occ_Reinst"),
            ("A11", "Occurrence cover: deposit premium", "B11", 300_000, MONEY, "Prem_Occ"),
            ("A13", "Aggregate cover: retention (on the year's total)", "B13", 6_000_000, MONEY, "Agg_Ret"),
            ("A14", "Aggregate cover: limit", "B14", 10_000_000, MONEY, "Agg_Lim"),
            ("A15", "Aggregate cover: premium (no reinstatement)", "B15", 220_000, MONEY, "Prem_Agg")]
    for la, lab, ref, val, fmt, nm in rows:
        wi[la] = lab
        put_input(wi, ref, val, fmt)
        b.name(nm, wi, ref)
    for ref, lab, f, fmt, nm in [
            ("B17", "Share of the event loss the cover applies to", '=IF(CatBasis="NET",1-QS,1)', PCT, "CoverShare"),
            ("B18", "Corvane's share of each recovery", '=IF(CatBasis="NET",1,1-QS)', PCT, "RecShare"),
            ("B19", "Occurrence cover: annual aggregate limit", "=Occ_Lim*(1+Occ_Reinst)", MONEY, "Occ_AAL")]:
        wi["A" + ref[1:]] = lab
        b.work(wi, ref, f, fmt)
        b.name(nm, wi, ref)
    widths(wi, {"A": 92, "B": 22})
    # Events
    we = b.sheet("Events")
    ev = R.load_events()
    cols = ["event_id", "peril", "territory", "annual_rate", "event_loss", "covered_loss", "occ_layer_loss",
            "cum_rate", "exceedance_prob", "return_period"]
    header(we, 1, cols)
    n = len(ev)
    for i, r in enumerate(ev.itertuples(index=False), start=2):
        we.cell(row=i, column=1, value=r.event_id)
        we.cell(row=i, column=2, value=r.peril)
        we.cell(row=i, column=3, value=r.territory)
        we.cell(row=i, column=4, value=float(r.annual_rate)).number_format = RATE
        we.cell(row=i, column=5, value=float(r.event_loss)).number_format = MONEY
        b.work(we, f"F{i}", f"=E{i}*CoverShare", MONEY)
        b.work(we, f"G{i}", f"=MIN(Occ_Lim,MAX(0,F{i}-Occ_Ret))", MONEY)
        b.work(we, f"H{i}", f"=SUM($D$2:D{i})", RATE)
        b.work(we, f"I{i}", f"=1-EXP(-H{i})", RATE)
        b.work(we, f"J{i}", f"=1/I{i}", "#,##0.0")
    last = n + 1
    b.name_range("Ev_Rate", we, "D", 2, "D", last)
    b.name_range("Ev_Loss", we, "E", 2, "E", last)
    b.name_range("Ev_OccLayer", we, "G", 2, "G", last)
    b.name_range("Ev_EP", we, "I", 2, "I", last)
    we.freeze_panes = "A2"
    widths(we, {"A": 10, "B": 11, "C": 9, "D": 12, "E": 13, "F": 13, "G": 14, "H": 12, "I": 15, "J": 13})
    # RP
    wr = b.sheet("RP")
    header(wr, 1, P3_RP_COLS)
    if solution:
        ann = sol.annual_cat(*sol.simulate_cat_events(sol.load_events(), sol.N_YEARS,
                                                       np.random.default_rng(sol.SEED)), sol.N_YEARS, sol.BASIS)
        rp = sol.rp_table(ann)
    for i, t in enumerate(R.RETURN_PERIODS, start=2):
        put_input(wr, f"A{i}", t, "0")
        b.work(wr, f"B{i}", f'=INDEX(Ev_Loss,COUNTIF(Ev_EP,"<"&1/A{i})+1)', MONEY)
        for j, col in enumerate(["gross_oep", "gross_aep", "net_aep_no_cover", "net_aep_occ", "net_aep_agg"]):
            letter = "CDEFG"[j]
            b.work(wr, f"{letter}{i}", float(round(rp.loc[i - 2, col], 0)) if solution else None, MONEY)
        b.work(wr, f"H{i}", f"=C{i}/B{i}-1", "0.0%")
    wr["A11"] = "Analytic OEP (B) comes from the event set; C:G are simulated (100,000 years): paste values only."
    widths(wr, {c_: 17 for c_ in "ABCDEFGH"})
    # Summary
    ws = b.sheet("Summary")
    header(ws, 1, ["Answer", "Value", "Named cell"])
    if solution:
        simvals = {"P3_EL_Occ_Sim": ann["occ_rec"].mean(), "P3_EL_Agg_Sim": ann["agg_rec"].mean(),
                   "P3_PAttach_Occ": (ann["occ_rec"] > 0).mean(), "P3_PAttach_Agg": (ann["agg_rec"] > 0).mean()}
    for r, (nm, label, f, fmt) in enumerate(P3_SUMMARY, start=2):
        ws[f"A{r}"] = label
        val = f if f is not None else (float(round(simvals[nm], 4)) if solution else None)
        b.work(ws, f"B{r}", val, fmt)
        ws[f"C{r}"] = nm
        b.name(nm, ws, f"B{r}")
    widths(ws, {"A": 80, "B": 18, "C": 22})
    return b


# ------------------------------------------------------------------ P4
P4_STRUCTS = ["QS only", "Current", "X", "Y"]
P4_PASTE = ["expected_ri_premium", "expected_recoveries", "ceded_margin", "expected_net_result", "std",
            "result_1in200", "shortfall_200", "p_loss"]
P4_CALC = ["margin_per_1_recovered", "volatility", "vol_reduction_vs_qs_only", "margin_per_1m_vol_reduction"]


def build_p4(solution: bool) -> Book:
    b = Book(solution)
    readme(b, "Problem 4: programme comparison, cost of reinsurance vs volatility", [
        "Inputs: your volatility measure (green B3: STD or SHORTFALL_200) and why (B4). Plan assumptions below are given.",
        "Summary: paste summary.csv (from starter.py) into B2:I5 as values. Rows must stay in the order QS only, Current, X, Y.",
        "  Then the yellow formulas in J:M (fill down):",
        "  J margin per £1 of expected recovery = ceded_margin / expected_recoveries (blank for QS only)",
        "  K volatility = std or shortfall_200, picked by VolMeasure (so the switch drives the chart)",
        "  L reduction in volatility vs QS only;   M ceded margin per £1m of volatility removed (blank for QS only)",
        "  B8: which structure is dominated (another one is both cheaper and less volatile)? (dropdown)",
        "Chart: insert an X-Y scatter chart of ceded margin (x, column D) against volatility (y, column K), one labelled",
        "  point per structure, axis titles in £. Insert > Charts > Scatter. Put it on the Summary sheet.",
        "Then: python check.py reinsurance B 4",
    ])
    sol = load_solution(4) if solution else None
    wi = b.sheet("Inputs")
    wi["A1"] = "Inputs and assumption"
    wi["A1"].font = Font(bold=True, size=12)
    wi["A3"] = "Volatility measure for the chart (STD = standard deviation; SHORTFALL_200 = expected - 1-in-200 result)"
    b.work(wi, "B3", "SHORTFALL_200", fill=GREEN)
    dv_list(wi, "B3", ["STD", "SHORTFALL_200"])
    b.name("VolMeasure", wi, "B3")
    wi["A4"] = "Why (one line)"
    b.work(wi, "B4", "The board's question is how bad a bad year gets; std counts good years as risk too.", fill=GREEN)
    b.name("VolMeasureNote", wi, "B4")
    plan = R.load_plan()
    header(wi, 6, ["2026 plan assumption", "Value"])
    for r, (k, v) in enumerate(plan.items(), start=7):
        wi[f"A{r}"] = k
        put_input(wi, f"B{r}", v, PCT if v < 1 else MONEY)
    widths(wi, {"A": 100, "B": 22})
    ws = b.sheet("Summary")
    header(ws, 1, ["structure"] + P4_PASTE + P4_CALC)
    if solution:
        rng = np.random.default_rng(sol.SEED)
        sim = sol.simulate_portfolio(sol.N_YEARS, rng, sol.load_events())
        summ = {k: sol.metrics(sol.net_results(sim, s, sol.load_plan())) for k, s in sol.load_structures().items()}
    for i, name in enumerate(P4_STRUCTS, start=2):
        put_input(ws, f"A{i}", name)
        for j, col in enumerate(P4_PASTE):
            letter = "BCDEFGHI"[j]
            v = float(round(summ[name][col], 4 if col == "p_loss" else 0)) if solution else None
            b.work(ws, f"{letter}{i}", v, '0.0%' if col == "p_loss" else MONEY)
        b.work(ws, f"J{i}", f'=IF(C{i}=0,"",D{i}/C{i})', "0.00")
        b.work(ws, f"K{i}", f'=IF(VolMeasure="STD",F{i},H{i})', MONEY)
        b.work(ws, f"L{i}", f"=$K$2-K{i}", MONEY)
        b.work(ws, f"M{i}", f'=IF(L{i}<=0,"",D{i}/(L{i}/1000000))', MONEY)
    ws["A8"] = "Dominated structure"
    b.work(ws, "B8", "Current")
    dv_list(ws, "B8", P4_STRUCTS + ["None"])
    b.name("P4_Dominated", ws, "B8")
    widths(ws, {"A": 20, **{c_: 15 for c_ in "BCDEFGHIJKLM"}})
    if solution:
        ch = ScatterChart()
        ch.title = "Cost of reinsurance vs volatility"
        ch.style = 13
        ch.x_axis.title = "Ceded margin (GBP)"
        ch.y_axis.title = "Volatility of net result (GBP)"
        for i, name in enumerate(P4_STRUCTS, start=2):     # one series per structure, so the legend labels them
            xs = Reference(ws, min_col=4, min_row=i, max_row=i)
            ys = Reference(ws, min_col=11, min_row=i, max_row=i)
            s = Series(ys, xs, title=name)
            s.marker.symbol = "circle"
            s.marker.size = 9
            s.graphicalProperties.line.noFill = True
            ch.series.append(s)
        ch.x_axis.delete = False
        ch.y_axis.delete = False
        ch.height, ch.width = 8, 16
        ws.add_chart(ch, "B10")
    return b


BUILDERS = {3: build_p3, 4: build_p4}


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
    starters = "--starters" in argv
    for n in (1, 2, 3, 4):
        run_solution(n)
        print(f"ran solution.py for problem {n}")
    for n, build in BUILDERS.items():
        folder = TRACK / FOLDERS[n]
        if starters:
            build(False).save(folder / "starter.xlsx")
            print(f"  wrote {folder.name}/starter.xlsx")
        sol = folder / "solutions" / "solution.xlsx"
        build(True).save(sol)
        recalc(sol)
        print(f"  wrote and recalculated {folder.name}/solutions/solution.xlsx")


if __name__ == "__main__":
    main(sys.argv[1:])
