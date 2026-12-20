"""
Maintainer script: builds the official triangle CSV, starter.xlsx and
solutions/solution.xlsx for capital track A, then recalculates the solutions
with LibreOffice so they hold cached values (the checker reads data_only=True).

    python tools/build_capital_A.py              # official CSV + solutions only (safe)
    python tools/build_capital_A.py --starters   # also overwrite starters (destroys learner work!)
    python tools/build_capital_A.py 4            # just problem 4

Also regenerate the P3 solution outputs (histogram, sims CSV) with
    cd capital/A_reserve_risk/03_bootstrap/solutions && python solution.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from build_pricing_A import (ANS_FILL, BOLD, BOX, CHK_FILL, FMT_FACTOR, FMT_MONEY, FMT_MONEY2, FMT_PCT,  # noqa: E402
                             TITLE, WRAP, ans, dv_list, hdr, inp, name, readme, recalc, widths)
from checks import reference_capital_A as R  # noqa: E402
from checks.capital_A_spec import (CV_BASES, FOLDERS, GOAL_SEEK_TARGET, OFFICIAL_TRIANGLE,  # noqa: E402
                                   RESERVE_BASES, TAIL_SCENARIOS, TRACK)

Y = R.YEARS
AGES = R.AGES
COLS = "BCDEFGH"


def text_ans(ws, ref, value=None, height=60):
    c = ans(ws, ref, value)
    c.alignment = WRAP
    ws.row_dimensions[c.row].height = height
    return c


def put_triangle(ws, top_row, tri, as_input=True):
    """Ages in row top_row-1 (B..H), AYs in column A, values from top_row."""
    hdr(ws, top_row - 1, 1, ["AY"] + [f"{a}" for a in AGES])
    for i, ay in enumerate(Y):
        ws.cell(top_row + i, 1, ay).font = BOLD
        for j in range(len(AGES)):
            v = None if tri is None else tri.iloc[i, j]
            ref = f"{COLS[j]}{top_row + i}"
            if v is not None and v == v:  # not NaN
                if as_input:
                    inp(ws, ref, float(v), FMT_MONEY2)
                else:
                    ws[ref] = float(v)
                    ws[ref].number_format = FMT_MONEY2
            else:
                ws[ref].border = BOX


# ======================================================================
# P1
# ======================================================================
def build_p1(sol: bool) -> openpyxl.Workbook:
    p1 = R.reference_p1()
    tri, cl, inc = p1["tri"], p1["cl"], p1["incurred"]
    wb = openpyxl.Workbook()
    readme(wb.active, "P1: Paid chain ladder, Python vs the reserving team's Excel", [
        "Client_CL = Larkspur reserving team's Q4-2025 paid chain ladder (ex-cat). Treat it as the client's file: don't edit it.",
        "Your job: build the same numbers in pandas (starter.py) and prove they match to the pound.",
        "Recon: paste your Python triangle (B5:H11) and your ultimates and reserves (B16:C22), then build the difference cells.",
        "Answer: the reserve basis question from the brief.",
        "Save (Ctrl+S) before running:  python check.py capital A 1",
    ])
    wb.active.title = "README"

    # ---------------- Client_CL (the client's model, fully built)
    ws = wb.create_sheet("Client_CL")
    ws["A1"] = "Larkspur Motor: paid chain ladder, ex-cat, as at 31 Dec 2025 (Reserving team, K. Watanabe)"
    ws["A1"].font = TITLE
    ws["A2"] = "Cumulative paid, GBP. Source: claim_valuations, cat events excluded (reserved separately; fully paid)."
    put_triangle(ws, 5, tri)
    ws["A13"] = "Link ratios"
    ws["A13"].font = BOLD
    hdr(ws, 13, 2, [f"{a}-{b}" for a, b in zip(AGES, AGES[1:])])
    for i in range(len(Y) - 1):
        r = 14 + i
        ws.cell(r, 1, Y[i]).font = BOLD
        for j in range(len(AGES) - 1):
            a, b = COLS[j], COLS[j + 1]
            ws[f"{a}{r}"] = f'=IF({b}{5 + i}="","",{b}{5 + i}/{a}{5 + i})'
            ws[f"{a}{r}"].number_format = FMT_FACTOR
    ws["A21"] = "Vol-wtd LDF"
    ws["A21"].font = BOLD
    for j in range(len(AGES) - 1):
        a, b = COLS[j], COLS[j + 1]
        last = 5 + (len(Y) - 2 - j)
        ws[f"{a}21"] = f"=SUM({b}5:{b}{last})/SUM({a}5:{a}{last})"
        ws[f"{a}21"].number_format = FMT_FACTOR
    ws["A23"] = "Tail (84-ult)"
    ws["A23"].font = BOLD
    inp(ws, "B23", R.BOOKED_TAIL, FMT_FACTOR)
    name(wb, "Client_Tail", ws, "B23")
    ws["C23"] = "Provisional; tail study due March 2026"
    ws["A25"] = "CDF to ult"
    ws["A25"].font = BOLD
    hdr(ws, 24, 2, [f"{a}" for a in AGES])
    ws["H25"] = "=B23"
    for j in range(len(AGES) - 2, -1, -1):
        ws[f"{COLS[j]}25"] = f"={COLS[j]}21*{COLS[j + 1]}25"
    for j in range(len(AGES)):
        ws[f"{COLS[j]}25"].number_format = FMT_FACTOR
    hdr(ws, 27, 1, ["AY", "Paid to date", "CDF", "Ultimate", "Reserve (ult - paid)", "Incurred to date", "IBNR (ult - incurred)"])
    for i, ay in enumerate(Y):
        r = 28 + i
        ws.cell(r, 1, ay).font = BOLD
        ws[f"B{r}"] = f"=INDEX($B{5 + i}:$H{5 + i},1,COUNT($B{5 + i}:$H{5 + i}))"
        ws[f"C{r}"] = f"=INDEX($B$25:$H$25,1,COUNT($B{5 + i}:$H{5 + i}))"
        ws[f"D{r}"] = f"=B{r}*C{r}"
        ws[f"E{r}"] = f"=D{r}-B{r}"
        inp(ws, f"F{r}", float(inc[ay]), FMT_MONEY2)
        ws[f"G{r}"] = f"=D{r}-F{r}"
        for c in "BDEG":
            ws[f"{c}{r}"].number_format = FMT_MONEY2
        ws[f"C{r}"].number_format = FMT_FACTOR
    ws["A35"] = "Total"
    ws["A35"].font = BOLD
    for c in "BDEFG":
        ws[f"{c}35"] = f"=SUM({c}28:{c}34)"
        ws[f"{c}35"].number_format = FMT_MONEY2
        ws[f"{c}35"].font = BOLD
    name(wb, "Client_Reserve_Total", ws, "E35")
    name(wb, "Client_IBNR_Total", ws, "G35")
    name(wb, "Client_Ult_Total", ws, "D35")
    widths(ws, {"A": 14, **{c: 16 for c in "BCDEFGH"}})

    # ---------------- Recon (learner)
    ws = wb.create_sheet("Recon")
    ws["A1"] = "Reconciliation: Python vs Client_CL"
    ws["A1"].font = TITLE
    ws["A2"] = "Paste your pandas triangle into B5:H11 (values). Leave future cells blank."
    put_triangle(ws, 5, tri if sol else None, as_input=False)
    for i in range(len(Y)):
        for j in range(len(AGES)):
            ws[f"{COLS[j]}{5 + i}"].fill = ANS_FILL
    ws["A14"] = "Paste your chain_ladder() ultimates and reserves (tail 1.030) into B16:C22."
    hdr(ws, 15, 1, ["AY", "Python ultimate", "Python reserve", "Client ultimate", "Ult diff"])
    for i, ay in enumerate(Y):
        r = 16 + i
        ws.cell(r, 1, ay).font = BOLD
        ans(ws, f"B{r}", float(cl.ultimate[ay]) if sol else None, FMT_MONEY2)
        ans(ws, f"C{r}", float(cl.reserve[ay]) if sol else None, FMT_MONEY2)
        name(wb, f"PY_Ult_{ay}", ws, f"B{r}")
        name(wb, f"PY_Res_{ay}", ws, f"C{r}")
        ws[f"D{r}"] = f"=Client_CL!D{28 + i}"
        ws[f"D{r}"].number_format = FMT_MONEY2
        if sol:
            ws[f"E{r}"] = f"=B{r}-D{r}"
        ws[f"E{r}"].number_format = FMT_MONEY2
    hdr(ws, 25, 1, ["Check", "Value", "Should be"])
    checks = [
        ("Recon_Tri_AbsDiff", "Sum of |Python - Client| over the triangle", "=SUMPRODUCT(ABS(B5:H11-Client_CL!B5:H11))"),
        ("Recon_Ult_AbsDiff", "Sum of |ultimate differences|", "=SUMPRODUCT(ABS(B16:B22-D16:D22))"),
        ("PY_Res_Total", "Python total reserve", "=SUM(C16:C22)"),
        ("Recon_Res_Diff", "Python total reserve - Client_Reserve_Total", "=PY_Res_Total-Client_Reserve_Total"),
    ]
    for k, (nm, lab, f) in enumerate(checks):
        r = 26 + k
        ws[f"A{r}"] = lab
        c = ans(ws, f"B{r}", f if sol else None, FMT_MONEY2)
        if nm != "PY_Res_Total":
            c.fill = CHK_FILL
            ws[f"C{r}"] = "< 1"
        name(wb, nm, ws, f"B{r}")
    widths(ws, {"A": 46, **{c: 16 for c in "BCDEFGH"}})

    # ---------------- Answer
    ws = wb.create_sheet("Answer")
    ws["A1"] = "Sam's question: 'what's the reserve we're holding capital against?'"
    ws["A1"].font = TITLE
    ws["A3"] = "Basis (dropdown)"
    ans(ws, "B3", "Total outstanding" if sol else None)
    dv_list(ws, "B3", RESERVE_BASES)
    name(wb, "Reserve_Basis", ws, "B3")
    ws["A4"] = "Reserve on that basis (GBP)"
    ans(ws, "B4", "=IF(B3=\"IBNR only\",Client_IBNR_Total,PY_Res_Total)" if sol else None, FMT_MONEY)
    name(wb, "Reserve_Answer", ws, "B4")
    ws["A6"] = "Assumption: which basis and why (1-3 sentences)"
    text_ans(ws, "B6", (
        "I've taken 'the reserve' as total outstanding (paid chain-ladder ultimate minus paid, £8.56m), "
        "because capital has to cover the risk on every pound still to be paid, including the £8.2m of case "
        "reserves already set; IBNR alone (£0.32m) would treat case reserves as certain. "
        "IBNR is shown in Client_CL if Ruth wants the split.") if sol else None, 90)
    name(wb, "Assumption_Reserve", ws, "B6")
    widths(ws, {"A": 44, "B": 90})
    return wb


# ======================================================================
# P2
# ======================================================================
def build_p2(sol: bool) -> openpyxl.Workbook:
    tri = R.paid_tri()
    mk = R.mack(tri)
    cl = mk["cl"]
    wb = openpyxl.Workbook()
    readme(wb.active, "P2: Mack standard error, paid chain ladder (no tail)", [
        "Inputs = official chain ladder WITHOUT tail (blue). Mack runs on the 84-month triangle only.",
        "Run starter.py, paste the SE by AY into Mack!D5:D11 and the total SE into Mack!D12.",
        "Build the CV cells on the basis you choose, and the square-root-of-sum-of-squares comparison.",
        "Write the 2-sentence explanation in Mack!B20.",
        "Save (Ctrl+S) before running:  python check.py capital A 2",
    ])
    wb.active.title = "README"
    ws = wb.create_sheet("Inputs")
    hdr(ws, 1, 1, ["AY", "Paid to date", "Ultimate (no tail)", "Reserve (no tail)"])
    for i, ay in enumerate(Y):
        r = 2 + i
        ws.cell(r, 1, ay).font = BOLD
        inp(ws, f"B{r}", float(cl.latest[ay]), FMT_MONEY)
        inp(ws, f"C{r}", float(cl.ultimate[ay]), FMT_MONEY)
        inp(ws, f"D{r}", float(cl.reserve[ay]), FMT_MONEY)
    ws["A9"] = "Total"
    for c in "BCD":
        ws[f"{c}9"] = f"=SUM({c}2:{c}8)"
        ws[f"{c}9"].number_format = FMT_MONEY
    widths(ws, {"A": 10, "B": 18, "C": 18, "D": 18})

    ws = wb.create_sheet("Mack")
    ws["A1"] = "Mack standard error of the reserve"
    ws["A1"].font = TITLE
    ws["A2"] = "CV basis (dropdown)"
    ans(ws, "B2", "Reserve" if sol else None)
    dv_list(ws, "B2", CV_BASES)
    name(wb, "CV_Basis", ws, "B2")
    hdr(ws, 4, 1, ["AY", "Reserve", "Ultimate", "Mack SE (paste)", "CV"])
    for i, ay in enumerate(Y):
        r = 5 + i
        ws.cell(r, 1, ay).font = BOLD
        ws[f"B{r}"] = f"=Inputs!D{2 + i}"
        ws[f"C{r}"] = f"=Inputs!C{2 + i}"
        ans(ws, f"D{r}", float(mk["se"][ay]) if sol else None, FMT_MONEY)
        name(wb, f"SE_{ay}", ws, f"D{r}")
        if ay > Y[0]:
            ans(ws, f"E{r}", f'=D{r}/IF($B$2="Ultimate",C{r},B{r})' if sol else None, FMT_PCT)
            name(wb, f"CV_{ay}", ws, f"E{r}")
        else:
            ws[f"E{r}"] = "n/a (fully developed)"
        for c in "BC":
            ws[f"{c}{r}"].number_format = FMT_MONEY
    ws["A12"] = "Total"
    ws["A12"].font = BOLD
    ws["B12"] = "=SUM(B5:B11)"
    ws["C12"] = "=SUM(C5:C11)"
    ans(ws, "D12", mk["se_total"] if sol else None, FMT_MONEY)
    name(wb, "SE_Total", ws, "D12")
    ans(ws, "E12", '=D12/IF($B$2="Ultimate",C12,B12)' if sol else None, FMT_PCT)
    name(wb, "CV_Total", ws, "E12")
    for c in "BC":
        ws[f"{c}12"].number_format = FMT_MONEY
    ws["A14"] = "SQRT(sum of squares of AY SEs)"
    ans(ws, "D14", "=SQRT(SUMSQ(D5:D11))" if sol else None, FMT_MONEY)
    name(wb, "SE_SqrtSumSq", ws, "D14")
    ws["A15"] = "Total SE minus that"
    ans(ws, "D15", "=D12-D14" if sol else None, FMT_MONEY)
    name(wb, "SE_Correlation_Effect", ws, "D15")
    ws["A17"] = "Assumption: CV basis and why"
    text_ans(ws, "B17", (
        "CV is SE divided by the reserve, because the uncertainty sits entirely in the unpaid part; "
        "dividing by the ultimate would make old, nearly settled years look almost certain only because "
        "their paid-to-date is large.") if sol else None, 75)
    name(wb, "Assumption_CV", ws, "B17")
    ws["A20"] = "What Mack does and doesn't capture (exactly 2 sentences)"
    text_ans(ws, "B20", (
        "Mack measures how far the chain-ladder reserve could be from the truth because the development "
        "factors are estimated from only seven years of noisy data (parameter error) and because future payments "
        "are random (process error), assuming the chain ladder is the right model. It does not capture anything "
        "the triangle hasn't seen: development beyond 84 months (the tail), a change in claims inflation or "
        "settlement speed, a future large loss, or the chance that the chain ladder itself is the wrong model.")
        if sol else None, 120)
    name(wb, "Explain_Mack", ws, "B20")
    widths(ws, {"A": 34, "B": 18, "C": 18, "D": 18, "E": 12})
    ws.column_dimensions["B"].width = 18
    return wb


# ======================================================================
# P3
# ======================================================================
def build_p3(sol: bool) -> openpyxl.Workbook:
    s = R.summarise(R.official_sims())
    wb = openpyxl.Workbook()
    readme(wb.active, "P3: ODP bootstrap results", [
        "Run starter.py (seed 2026, 10,000 simulations) and paste summarise() into Results (yellow).",
        "Inputs are the official chain-ladder reserve and Mack SE (no tail) for comparison.",
        "Answer the 'worst case' question and state your assumption.",
        "Save (Ctrl+S) before running:  python check.py capital A 3",
    ])
    wb.active.title = "README"
    ws = wb.create_sheet("Results")
    ws["A1"] = "Total paid reserve, ex-cat, no tail: ODP bootstrap"
    ws["A1"].font = TITLE
    ws["A3"] = "Chain-ladder reserve (no tail)"
    inp(ws, "B3", R.cl_reserve_notail(), FMT_MONEY)
    name(wb, "CL_Reserve", ws, "B3")
    ws["A4"] = "Mack SE, total (P2 official)"
    inp(ws, "B4", R.mack(R.paid_tri())["se_total"], FMT_MONEY)
    name(wb, "Mack_SE", ws, "B4")
    ws["A5"] = "Seed / simulations"
    inp(ws, "B5", R.OFFICIAL_SEED)
    inp(ws, "C5", R.OFFICIAL_NSIMS)
    hdr(ws, 7, 1, ["Statistic (paste from Python)", "Value"])
    for k, (nm, lab, key) in enumerate([("Boot_Mean", "Mean", "mean"), ("Boot_SD", "Standard deviation", "sd"),
                                        ("Boot_P75", "75th percentile", "p75"), ("Boot_P95", "95th percentile", "p95"),
                                        ("Boot_P995", "99.5th percentile", "p995"), ("Boot_Max", "Maximum", "max")]):
        r = 8 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", s[key] if sol else None, FMT_MONEY)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 15, 1, ["Comparison (formulas)", "Value"])
    for k, (nm, lab, f, fm) in enumerate([
            ("Boot_vs_CL", "Bootstrap mean / chain-ladder reserve - 1", "=B8/B3-1", FMT_PCT),
            ("Boot_CV", "Bootstrap CV (SD / mean)", "=B9/B8", FMT_PCT),
            ("Mack_CV", "Mack CV (SE / CL reserve)", "=B4/B3", FMT_PCT),
            ("P995_minus_Mean", "99.5th percentile - mean", "=B12-B8", FMT_MONEY)]):
        r = 16 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", f if sol else None, fm)
        name(wb, nm, ws, f"B{r}")
    ws["A21"] = "Ruth's 'worst case' (GBP)"
    ans(ws, "B21", "=B12" if sol else None, FMT_MONEY)
    name(wb, "WorstCase_Answer", ws, "B21")
    ws["A22"] = "Assumption: what 'worst case' means here"
    text_ans(ws, "B22", (
        "I've read 'worst case' as the 99.5th percentile (a 1-in-200 outcome), because that is the "
        "confidence level in the regulatory definition and it is stable from run to run. The single "
        "largest simulation depends on which seed we use and on how many simulations we run, so it isn't "
        "a number to put in front of a board.") if sol else None, 90)
    name(wb, "Assumption_WorstCase", ws, "B22")
    widths(ws, {"A": 44, "B": 90, "C": 12})
    return wb


# ======================================================================
# P4
# ======================================================================
def build_p4(sol: bool) -> openpyxl.Workbook:
    sims = R.official_sims()
    bs = R.balance_sheet()
    req = R.requirement()
    wb = openpyxl.Workbook()
    readme(wb.active, "P4: Reserve risk capital exhibit", [
        "Inputs: balance sheet, regulatory definition, official paid/CL figures and the tail scenarios (blue).",
        "Sims: the official 10,000 simulated reserves from P3 (no tail). Don't edit.",
        "Build Calcs however you like; the yellow cells on Exhibit are what the checker reads.",
        "Tail switch: Inputs!B20. Leave it on Base when you save. Goal Seek answer: Exhibit!B27.",
        "Save (Ctrl+S) before running:  python check.py capital A 4",
    ])
    wb.active.title = "README"

    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs"
    ws["A1"].font = TITLE
    hdr(ws, 2, 1, ["Balance sheet item, 31 Dec 2025", "GBP"])
    df = R.pd.read_csv(R.DATA / "capital_balance_sheet.csv")
    for k, row in enumerate(df.itertuples(index=False)):
        r = 3 + k
        ws[f"A{r}"] = row.item
        if row.category in ("asset", "liability"):
            inp(ws, f"B{r}", float(row.amount), FMT_MONEY)
        else:
            ws[f"A{r}"].font = BOLD
            ws[f"B{r}"].font = BOLD
            ws[f"B{r}"].number_format = FMT_MONEY
        items = list(df.item)
        if row.item == "total_assets":
            ws[f"B{r}"] = f"=SUM(B3:B{r - 1})"
        elif row.item == "total_liabilities":
            ws[f"B{r}"] = f"=SUM(B{3 + items.index('claims_provision')}:B{r - 1})"
        elif row.item == "own_funds":
            ws[f"B{r}"] = f"=B{3 + items.index('total_assets')}-B{3 + items.index('total_liabilities')}"
        if row.item in ("claims_provision", "own_funds"):
            name(wb, {"claims_provision": "BS_ClaimsProv", "own_funds": "BS_OwnFunds"}[row.item], ws, f"B{r}")
    r0 = 3 + len(df) + 1                                                        # 16
    ws[f"A{r0}"] = "Paid to date, ex-cat (sum of latest diagonal)"
    inp(ws, f"B{r0}", R.paid_total(), FMT_MONEY2)
    name(wb, "Paid_Total", ws, f"B{r0}")
    ws[f"A{r0 + 1}"] = "Chain-ladder reserve, no tail"
    inp(ws, f"B{r0 + 1}", R.cl_reserve_notail(), FMT_MONEY2)
    name(wb, "CL_Reserve_NoTail", ws, f"B{r0 + 1}")
    ws[f"A{r0 + 2}"] = "Confidence level (regulatory)"
    inp(ws, f"B{r0 + 2}", float(req["confidence_level"]), "0.0%")
    name(wb, "Conf_Level", ws, f"B{r0 + 2}")
    # tail switch
    ws["A20"] = "Tail scenario (dropdown)"
    ws["A20"].font = BOLD
    c = inp(ws, "B20", "Base")
    dv_list(ws, "B20", TAIL_SCENARIOS)
    name(wb, "Tail_Scenario", ws, "B20")
    hdr(ws, 21, 1, ["Scenario", "Tail factor", "Note"])
    notes = {"Low": "No development after 84 months", "Base": "Booked (reserving team, provisional)",
             "High": "Upper end of Kenji's range", "Custom": "Free input: use this for Goal Seek"}
    for k, sc in enumerate(TAIL_SCENARIOS):
        r = 22 + k
        ws[f"A{r}"] = sc
        inp(ws, f"B{r}", R.TAILS.get(sc, R.BOOKED_TAIL), FMT_FACTOR)
        ws[f"C{r}"] = notes[sc]
        name(wb, f"Tail_{sc}", ws, f"B{r}")
    ws["A27"] = "Regulatory definition"
    ws["A27"].font = BOLD
    ws["A28"] = req["definition"]
    ws["A29"] = "Reserve risk (simplified): " + req["reserve_risk_simplified"]
    ws["A30"] = ("Simulated reserves exclude the tail. With tail t applied to ultimates: "
                 "reserve with tail = (paid + reserve) x t - paid.")
    widths(ws, {"A": 48, "B": 18, "C": 40})

    ws = wb.create_sheet("Sims")
    ws["A1"] = "reserve_no_tail"
    ws["A1"].font = BOLD
    for k, v in enumerate(sims):
        ws.cell(2 + k, 1, float(v)).number_format = FMT_MONEY
    wb.defined_names["Sims"] = openpyxl.workbook.defined_name.DefinedName(
        "Sims", attr_text=f"'Sims'!$A$2:$A${1 + len(sims)}")
    ws.column_dimensions["A"].width = 18

    wc = wb.create_sheet("Calcs")
    wc["A1"] = "Calcs: your working (optional layout)"
    wc["A1"].font = TITLE
    if sol:
        rows = [
            ("Tail used", "=INDEX(Inputs!B22:B25,MATCH(Tail_Scenario,Inputs!A22:A25,0))", FMT_FACTOR),
            ("99.5th percentile, no tail", "=_xlfn.PERCENTILE.INC(Sims,Conf_Level)", FMT_MONEY),
            ("Mean, no tail (for reference)", "=AVERAGE(Sims)", FMT_MONEY),
            ("Ultimate at 99.5%, no tail", "=Paid_Total+B4", FMT_MONEY),
            ("Ultimate at BE, no tail", "=Paid_Total+CL_Reserve_NoTail", FMT_MONEY),
        ]
        for k, (lab, f, fm) in enumerate(rows):
            wc[f"A{3 + k}"] = lab
            wc[f"B{3 + k}"] = f
            wc[f"B{3 + k}"].number_format = fm
    widths(wc, {"A": 40, "B": 18})

    ws = wb.create_sheet("Exhibit")
    ws["A1"] = "Larkspur Motor: reserve risk capital at 31 Dec 2025 (paid, ex-cat)"
    ws["A1"].font = TITLE
    ws["A2"] = "=\"Tail scenario: \"&Tail_Scenario"
    live = [
        ("Tail_Used", "Tail factor used", "=Calcs!B3", FMT_FACTOR),
        ("BE_Reserve", "Best estimate reserve (chain ladder, with tail)", "=Calcs!B7*B4-Paid_Total", FMT_MONEY),
        ("P995_Reserve", "1-in-200 reserve (99.5th percentile, with tail)", "=Calcs!B6*B4-Paid_Total", FMT_MONEY),
        ("RR_Capital", "Reserve risk capital (99.5th - best estimate)", "=B6-B5", FMT_MONEY),
        ("OwnFunds_Adj", "Own funds (booked, adjusted to this best estimate)", "=BS_OwnFunds-(B5-BS_ClaimsProv)", FMT_MONEY),
        ("RR_Pct_OF", "Reserve risk capital as % of own funds", "=B7/B8", FMT_PCT),
        ("OF_After_Shock", "Own funds left after a 1-in-200 reserve shock", "=B8-B7", FMT_MONEY),
    ]
    hdr(ws, 3, 1, ["Live (follows the switch)", "GBP"])
    for k, (nm, lab, f, fm) in enumerate(live):
        r = 4 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", f if sol else None, fm)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 13, 1, ["Sensitivity (each row uses its own tail)", "Tail", "Best estimate", "Capital", "Own funds", "% of own funds"])
    for k, sc in enumerate(["Low", "Base", "High"]):
        r = 14 + k
        ws[f"A{r}"] = sc
        ws[f"B{r}"] = f"=Tail_{sc}"
        ws[f"B{r}"].number_format = FMT_FACTOR
        f = {"BE": f"=Calcs!$B$7*B{r}-Paid_Total", "Cap": f"=(Calcs!$B$6-Calcs!$B$7)*B{r}",
             "OF": f"=BS_OwnFunds-(C{r}-BS_ClaimsProv)", "Pct": f"=D{r}/E{r}"}
        for col, key, fm in (("C", "BE", FMT_MONEY), ("D", "Cap", FMT_MONEY), ("E", "OF", FMT_MONEY), ("F", "Pct", FMT_PCT)):
            ans(ws, f"{col}{r}", f[key] if sol else None, fm)
            name(wb, f"Sens_{sc}_{key}", ws, f"{col}{r}")
    ws["A18"] = "Check: live capital - matching sensitivity row (0 unless Custom)"
    c = ans(ws, "B18", "=IFERROR(B7-INDEX(D14:D16,MATCH(Tail_Scenario,A14:A16,0)),0)" if sol else None, FMT_MONEY2)
    c.fill = CHK_FILL
    name(wb, "Check_Live_vs_Table", ws, "B18")
    ws["A20"] = "Context: other risks' capital, client's last return (not part of this exhibit's maths)"
    inp(ws, "B20", float(req["scr_excl_reserve_risk"]), FMT_MONEY)
    ws["A26"] = f"Goal Seek: tail factor at which reserve risk capital = {GOAL_SEEK_TARGET:.0%} of own funds"
    ws["A26"].font = BOLD
    ws["A27"] = "Tail factor (typed result of Goal Seek)"
    ans(ws, "B27", round(R.goal_seek_tail(GOAL_SEEK_TARGET), 6) if sol else None, FMT_FACTOR)
    name(wb, "GoalSeek_Tail", ws, "B27")
    ws["A29"] = "Assumption: one-year definition vs what the bootstrap measures"
    text_ans(ws, "B29", (
        "The regulatory definition is a one-year view (how much our estimate could worsen over the next 12 months), "
        "but the bootstrap gives the ultimate view (how far total payments could run over the best estimate until every "
        "claim is settled). I've used the ultimate figure as a stand-in. It is prudent, because a one-year view only "
        "counts the part of the deterioration that would be recognised in 2026, typically 60-80% of the ultimate "
        "figure for a book like this. A one-year (actuary-in-the-box) re-run would refine it.") if sol else None, 120)
    name(wb, "Assumption_Horizon", ws, "B29")
    widths(ws, {"A": 58, "B": 18, "C": 16, "D": 16, "E": 16, "F": 14})
    return wb


BUILDERS = {1: build_p1, 2: build_p2, 3: build_p3, 4: build_p4}


def main():
    starters = "--starters" in sys.argv
    only = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(BUILDERS)
    R.paid_tri().to_csv(OFFICIAL_TRIANGLE)
    print("wrote", OFFICIAL_TRIANGLE)
    for n in only:
        folder = TRACK / FOLDERS[n]
        (folder / "solutions").mkdir(parents=True, exist_ok=True)
        if starters:
            st = folder / "starter.xlsx"
            BUILDERS[n](False).save(st)
            recalc(st)  # the client's formulas (Client_CL, balance sheet totals) need cached values
            print("wrote + recalculated", st)
        sp = folder / "solutions" / "solution.xlsx"
        BUILDERS[n](True).save(sp)
        recalc(sp)
        print("wrote + recalculated", sp)


if __name__ == "__main__":
    main()
