"""
Maintainer script: builds the official simulation CSVs, starter.xlsx and
solutions/solution.xlsx for capital track B, then recalculates them with
LibreOffice so they hold cached values (the checker reads data_only=True).

    python tools/build_capital_B.py              # official CSVs + solutions only (safe)
    python tools/build_capital_B.py --starters   # also overwrite starters (destroys learner work!)
    python tools/build_capital_B.py 4            # just problem 4

Also regenerate the solution outputs (PNGs, sims CSVs) with each solutions/solution.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from build_pricing_A import (ANS_FILL, BOLD, CHK_FILL, FMT_MONEY, FMT_PCT, TITLE, WRAP, ans, dv_list, hdr,  # noqa: E402
                             inp, name, readme, recalc, widths)
from checks import reference_capital_A as RA  # noqa: E402
from checks import reference_capital_B as R  # noqa: E402
from checks.capital_B_spec import (CAT_BASES, FOLDERS, INFL_BASES, OFFICIAL_CAT, OFFICIAL_JOINT,  # noqa: E402
                                   OFFICIAL_MARGINALS, OFFICIAL_PREMIUM, ONE_IN_TEN_BASES, OTHER_TREATMENTS,
                                   PREMIUM_BASES, SENS_ROWS, TRACK)

FMT_PCT1 = "0.0%"
RED = PatternFill("solid", fgColor="F8CBAD")
AMBER = PatternFill("solid", fgColor="FFE699")
GREEN = PatternFill("solid", fgColor="C6EFCE")


def text_ans(ws, ref, value=None, height=60):
    c = ans(ws, ref, value)
    c.alignment = WRAP
    ws.row_dimensions[c.row].height = height
    return c


def range_name(wb, nm, ws, ref):
    a, b = ref.split(":")
    sp = lambda r: "$" + "".join(ch for ch in r if ch.isalpha()) + "$" + "".join(ch for ch in r if ch.isdigit())  # noqa: E731
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{ws.title}'!{sp(a)}:{sp(b)}")


def sol(flag, v):
    return v if flag else None


# ======================================================================
# P1
# ======================================================================
def plan_sheet(wb):
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "2026 business plan and premium risk parameters (data/capital_business_plan_2026.csv)"
    ws["A1"].font = TITLE
    hdr(ws, 3, 1, ["item", "line", "value", "type", "note"])
    df = R.plan_table()
    for k, row in enumerate(df.itertuples(index=False)):
        r = 4 + k
        ws[f"A{r}"], ws[f"B{r}"] = row.item, row.line
        inp(ws, f"C{r}", float(row.value), "#,##0.######")
        ws[f"D{r}"], ws[f"E{r}"] = row.type, row.note
    last = 3 + len(df)
    range_name(wb, "Plan_Item", ws, f"A4:A{last}")
    range_name(wb, "Plan_Line", ws, f"B4:B{last}")
    range_name(wb, "Plan_Value", ws, f"C4:C{last}")
    widths(ws, {"A": 32, "B": 8, "C": 16, "D": 8, "E": 90})
    return ws


def pv(item, line):
    return f'SUMIFS(Plan_Value,Plan_Item,"{item}",Plan_Line,"{line}")'


def build_p1(s: bool) -> openpyxl.Workbook:
    e = R.expected_losses()
    st = R.summarise(R.official_premium()["total"])
    sd0 = R.summarise(R.simulate_premium(R.NSIMS, R.SEED, False)["total"])["sd"]
    wb = openpyxl.Workbook()
    readme(wb.active, "P1: Premium risk, 2026 plan year", [
        "Inputs = the client's 2026 plan and the premium risk parameters (blue). Named ranges Plan_Item / Plan_Line / Plan_Value.",
        "Results: build the expected losses with formulas (SUMIFS on the Inputs table), paste the simulation summary from starter.py,",
        "then the comparison formulas, the capital on the basis you choose, and two pieces of writing.",
        "Save (Ctrl+S) before running:  python check.py capital B 1",
    ])
    wb.active.title = "README"
    plan_sheet(wb)
    ws = wb.create_sheet("Results")
    ws["A1"] = "Larkspur 2026: premium risk (attritional + large, gross, no cat)"
    ws["A1"].font = TITLE
    hdr(ws, 3, 1, ["Expected (formulas)", "GBP"])
    xm, a, c, lam = pv("large_threshold", "TPBI"), pv("large_pareto_alpha", "TPBI"), pv("large_cap", "TPBI"), pv("large_frequency", "TPBI")
    rows = [
        ("E_Attr_OD", "Expected attritional OD", f'={pv("policies", "ALL")}*{pv("claim_frequency", "OD")}*{pv("mean_severity", "OD")}', FMT_MONEY),
        ("E_Attr_TPBI", "Expected attritional TPBI", f'={pv("policies", "ALL")}*{pv("claim_frequency", "TPBI")}*{pv("mean_severity", "TPBI")}', FMT_MONEY),
        ("E_Large", "Expected large (capped Pareto)", f"={lam}*({xm}+{xm}/({a}-1)*(1-({xm}/{c})^({a}-1)))", FMT_MONEY),
        ("E_Total", "Expected total claims", "=SUM(B4:B6)", FMT_MONEY),
        ("GWP_Total", "Gross written premium 2026", f'=SUMIFS(Plan_Value,Plan_Item,"gross_written_premium")', FMT_MONEY),
        ("Expected_LR", "Expected loss ratio (attritional + large)", "=B7/B8", FMT_PCT),
    ]
    for k, (nm, lab, f, fm) in enumerate(rows):
        r = 4 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), fm)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 11, 1, ["Simulation, total claims (paste from Python: seed 2026, 10,000 sims)", "GBP"])
    pasted = [("Prem_Mean", "Mean", st["mean"]), ("Prem_SD", "Standard deviation", st["sd"]),
              ("Prem_P75", "75th percentile", st["p75"]), ("Prem_P90", "90th percentile (1-in-10)", st["p90"]),
              ("Prem_P95", "95th percentile", st["p95"]), ("Prem_P995", "99.5th percentile (1-in-200)", st["p995"]),
              ("Prem_SD_NoParam", "SD with parameter_uncertainty=False", sd0)]
    for k, (nm, lab, v) in enumerate(pasted):
        r = 12 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, v), FMT_MONEY)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 20, 1, ["Comparisons (formulas)", ""])
    comp = [("Prem_CV", "CV (SD / mean)", "=B13/B12", FMT_PCT),
            ("Prem_CV_NoParam", "CV without parameter uncertainty", "=B18/B12", FMT_PCT),
            ("Sim_vs_Expected", "Simulated mean / expected - 1", "=B12/B7-1", FMT_PCT),
            ("LR_P995", "Loss ratio at 1-in-200", "=B17/B8", FMT_PCT)]
    for k, (nm, lab, f, fm) in enumerate(comp):
        r = 21 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), fm)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 26, 1, ["Premium risk capital", ""])
    ws["A27"] = "Basis (dropdown)"
    ans(ws, "B27", sol(s, PREMIUM_BASES[0]))
    dv_list(ws, "B27", PREMIUM_BASES)
    name(wb, "Capital_Basis", ws, "B27")
    ws["A28"] = "Premium left for claims after expenses and cat load"
    ans(ws, "B28", sol(s, f'=B8*(1-{pv("expense_ratio", "ALL")}-{pv("cat_load", "ALL")})'), FMT_MONEY)
    name(wb, "Premium_Available", ws, "B28")
    ws["A29"] = "Premium risk capital (GBP)"
    ans(ws, "B29", sol(s, f'=B17-IF(B27="{PREMIUM_BASES[1]}",B28,B7)'), FMT_MONEY)
    name(wb, "Prem_Capital", ws, "B29")
    ws["A30"] = "as % of GWP"
    ans(ws, "B30", sol(s, "=B29/B8"), FMT_PCT)
    name(wb, "Prem_Capital_PctGWP", ws, "B30")
    ws["A32"] = "Assumption: what premium risk capital is measured against, and why"
    text_ans(ws, "B32", sol(s, (
        "I've measured premium risk capital as the 1-in-200 claims cost minus the EXPECTED claims cost (£2.16m), "
        "because the capital requirement is about unexpected loss: the plan's expected margin is already in the "
        "projected own funds, so netting it off here as well would count it twice. On the premium basis the figure "
        "is £1.54m; the £0.63m gap is the plan margin, which only exists if the plan's premium and expenses come true.")), 105)
    name(wb, "Assumption_Capital", ws, "B32")
    ws["A34"] = "Parameter uncertainty: what it adds and why it doesn't diversify (2 sentences)"
    text_ans(ws, "B34", sol(s, (
        "Process risk alone (known frequency and severity) gives a CV of about 7.8%, and it shrinks as the book "
        "grows because random claims average out over more policies. Parameter uncertainty (not knowing next year's "
        "true claim rate or inflation) hits every claim in the same direction, so it never averages out and lifts "
        "the CV to about 9.4%, the part a regulator cares most about for a growing book.")), 105)
    name(wb, "Explain_ParamUnc", ws, "B34")
    widths(ws, {"A": 52, "B": 100})
    return wb


# ======================================================================
# P2
# ======================================================================
def build_p2(s: bool) -> openpyxl.Workbook:
    ev = R.events()
    sims = R.official_cat()
    ep = R.ep_table(sims)
    hist = R.historical_cat_losses()
    wb = openpyxl.Workbook()
    readme(wb.active, "P2: Catastrophe risk from the event set", [
        "Inputs = the client's event set and plan figures (blue).",
        "Sims: paste cat_sims.csv from starter.py (both columns, 10,000 rows, from A2). Named ranges Sims_Agg and Sims_Occ.",
        "EP: build the AAL, the exceedance table and the cat capital with formulas on the pasted Sims.",
        "Save (Ctrl+S) before running:  python check.py capital B 2",
    ])
    wb.active.title = "README"
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Event set (data/capital_cat_event_set.csv)"
    ws["A1"].font = TITLE
    cols = ["event_id", "peril", "territories", "annual_rate", "mean_loss", "sd_loss", "max_loss"]
    hdr(ws, 3, 1, cols)
    for k, row in enumerate(ev[cols].itertuples(index=False)):
        r = 4 + k
        for j, v in enumerate(row):
            if j >= 3:
                inp(ws, f"{'ABCDEFG'[j]}{r}", float(v), "0.000000" if j == 3 else FMT_MONEY)
            else:
                ws[f"{'ABCDEFG'[j]}{r}"] = v
    last = 3 + len(ev)
    for nm, col in (("Ev_Rate", "D"), ("Ev_Mean", "E"), ("Ev_SD", "F"), ("Ev_Max", "G")):
        range_name(wb, nm, ws, f"{col}4:{col}{last}")
    ws["I3"] = "Plan / balance sheet"
    ws["I3"].font = BOLD
    for k, (nm, lab, v, fm) in enumerate([("Plan_GWP", "GWP 2026", R.gwp(), FMT_MONEY),
                                          ("Cat_Load", "Cat load in premium", R.plan()[("cat_load", "ALL")], FMT_PCT),
                                          ("OwnFunds", "Own funds, 31 Dec 2025", R.own_funds(), FMT_MONEY)]):
        ws[f"I{4 + k}"] = lab
        inp(ws, f"J{4 + k}", v, fm)
        name(wb, nm, ws, f"J{4 + k}")
    widths(ws, {"A": 10, "B": 11, "C": 16, "D": 12, "E": 12, "F": 12, "G": 12, "I": 24, "J": 14})

    ws = wb.create_sheet("Sims")
    ws["A1"], ws["B1"] = "aggregate", "max_event"
    ws["A1"].font = ws["B1"].font = BOLD
    for k in range(R.NSIMS):
        if s:
            ws.cell(2 + k, 1, float(sims["aggregate"].iat[k]))
            ws.cell(2 + k, 2, float(sims["max_event"].iat[k]))
    range_name(wb, "Sims_Agg", ws, f"A2:A{1 + R.NSIMS}")
    range_name(wb, "Sims_Occ", ws, f"B2:B{1 + R.NSIMS}")
    widths(ws, {"A": 14, "B": 14})

    ws = wb.create_sheet("EP")
    ws["A1"] = "Larkspur 2026: catastrophe risk"
    ws["A1"].font = TITLE
    rows = [("AAL_Theory", "AAL from the event set (no simulation)", "=SUMPRODUCT(Ev_Rate,Ev_Mean)", FMT_MONEY),
            ("AAL_Sim", "AAL from the simulations", "=AVERAGE(Sims_Agg)", FMT_MONEY),
            ("AAL_PctGWP", "AAL as % of GWP", "=B3/Plan_GWP", FMT_PCT),
            (None, "Cat load in the premium", "=Cat_Load", FMT_PCT)]
    for k, (nm, lab, f, fm) in enumerate(rows):
        r = 3 + k
        ws[f"A{r}"] = lab
        if nm:
            ans(ws, f"B{r}", sol(s, f), fm)
            name(wb, nm, ws, f"B{r}")
        else:
            ws[f"B{r}"] = f
            ws[f"B{r}"].number_format = fm
    hdr(ws, 8, 1, ["Return period (years)", "Annual exceedance probability", "OEP (largest event)", "AEP (annual total)"])
    for k, rp in enumerate(R.RETURN_PERIODS):
        r = 9 + k
        inp(ws, f"A{r}", rp)
        ws[f"B{r}"] = f"=1/A{r}"
        ws[f"B{r}"].number_format = "0.0%"
        ans(ws, f"C{r}", sol(s, f"=_xlfn.PERCENTILE.INC(Sims_Occ,1-1/A{r})"), FMT_MONEY)
        ans(ws, f"D{r}", sol(s, f"=_xlfn.PERCENTILE.INC(Sims_Agg,1-1/A{r})"), FMT_MONEY)
        name(wb, f"OEP_{rp}", ws, f"C{r}")
        name(wb, f"AEP_{rp}", ws, f"D{r}")
    ws["A17"] = "'1-in-200 cat loss' basis (dropdown)"
    ans(ws, "B17", sol(s, "AEP"))
    dv_list(ws, "B17", CAT_BASES)
    name(wb, "Cat_Basis", ws, "B17")
    for r, nm, lab, f, fm in ((18, "Cat_1in200", "1-in-200 cat loss on that basis", '=IF(B17="OEP",OEP_200,AEP_200)', FMT_MONEY),
                              (19, "Cat_Capital", "Cat risk capital (1-in-200 minus AAL)", "=B18-B3", FMT_MONEY),
                              (20, "Cat_Capital_PctOF", "Cat risk capital as % of own funds", "=B19/OwnFunds", FMT_PCT)):
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), fm)
        name(wb, nm, ws, f"B{r}")
    hdr(ws, 22, 1, ["Historical event (claims.csv)", "Incurred", "Return period as a single event (years)"])
    for r, (ev_id, nm) in zip((23, 24), (("CAT2021-HAIL", "Hist_RP_Hail"), ("CAT2024-FLOOD", "Hist_RP_Flood"))):
        ws[f"A{r}"] = ev_id
        inp(ws, f"B{r}", hist[ev_id], FMT_MONEY)
        ans(ws, f"C{r}", sol(s, f'=COUNT(Sims_Occ)/COUNTIF(Sims_Occ,">="&B{r})'), "0.0")
        name(wb, nm, ws, f"C{r}")
    ws["A26"] = "Assumption: OEP or AEP for 'the 1-in-200 cat loss', and why"
    text_ans(ws, "B26", sol(s, (
        "I've used the AGGREGATE (AEP) 1-in-200, because the capital requirement covers everything that can go wrong "
        "in the next 12 months, and two or three moderate storms in one year cost own funds just as much as one big "
        "one. The occurrence (OEP) figure is about £0.6m lower and is the right number for a per-event reinsurance "
        "limit, not for solvency.")), 90)
    name(wb, "Assumption_Cat", ws, "B26")
    ws["A28"] = "Is the 3% cat load in the premium enough? (1-2 sentences)"
    text_ans(ws, "B28", sol(s, (
        "Roughly: the event set's AAL is £394k, 3.2% of GWP, against a 3.0% load (£370k), so pricing is about £24k a "
        "year light on cat. That's small against the plan margin, but it's the kind of gap that should go back to "
        "the pricing team rather than be absorbed silently.")), 75)
    name(wb, "Comment_CatLoad", ws, "B28")
    widths(ws, {"A": 46, "B": 26, "C": 22, "D": 22})
    ws.column_dimensions["B"].width = 90
    return wb


# ======================================================================
# P3
# ======================================================================
def build_p3(s: bool) -> openpyxl.Workbook:
    st = R.standalone()
    corr = R.corr_matrix()
    vc = R.var_covar_results()
    cs = R.copula_summary(R.official_joint())
    wb = openpyxl.Workbook()
    readme(wb.active, "P3: Aggregation: variance-covariance (Excel) vs Gaussian copula (Python)", [
        "Inputs: official stand-alone 1-in-200 capitals (99.5th percentile of official_marginals.csv), the proposed",
        "correlation matrix (named range Corr) and the other-risks capital. Blue = don't edit.",
        "VarCovar: build with formulas (MMULT). Copula: paste from starter.py (seed 2026, 20,000 sims). SCR: total and writing.",
        "Save (Ctrl+S) before running:  python check.py capital B 3",
    ])
    wb.active.title = "README"
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs (official)"
    ws["A1"].font = TITLE
    hdr(ws, 3, 1, ["Stand-alone 1-in-200 capital (loss over expected)", "GBP", "Source"])
    src = {"reserve": "capital A (Base tail, ultimate view)", "premium": "P1 official", "cat": "P2 official (AEP - AAL)"}
    for k, rk in enumerate(R.RISKS):
        r = 4 + k
        ws[f"A{r}"] = rk
        inp(ws, f"B{r}", st[rk], FMT_MONEY)
        ws[f"C{r}"] = src[rk]
        name(wb, f"SA_{rk.capitalize()}", ws, f"B{r}")
    range_name(wb, "Caps", ws, "B4:B6")
    ws["A8"] = "Proposed correlations (data/capital_correlation_proposal.csv)"
    ws["A8"].font = BOLD
    hdr(ws, 9, 1, [""] + R.RISKS)
    for i, rk in enumerate(R.RISKS):
        ws[f"A{10 + i}"] = rk
        for j in range(3):
            inp(ws, f"{'BCD'[j]}{10 + i}", float(corr[i, j]), "0.00")
    range_name(wb, "Corr", ws, "B10:D12")
    ws["A14"] = "Other risks capital (market, counterparty, operational)"
    inp(ws, "B14", R.other_risks(), FMT_MONEY)
    name(wb, "Other_Risks", ws, "B14")
    widths(ws, {"A": 52, "B": 14, "C": 14, "D": 14})

    ws = wb.create_sheet("VarCovar")
    ws["A1"] = "Variance-covariance aggregation"
    ws["A1"].font = TITLE
    rows = [("VC_Sum", "Sum of stand-alone capitals", "=SUM(Caps)", FMT_MONEY),
            ("VC_Diversified", "Diversified: SQRT(c' R c)", "=SQRT(SUMPRODUCT(MMULT(Corr,Caps)*Caps))", FMT_MONEY),
            ("VC_Benefit", "Diversification benefit (GBP)", "=B3-B4", FMT_MONEY),
            ("VC_Benefit_Pct", "Diversification benefit (% of sum)", "=B5/B3", FMT_PCT),
            ("VC_Independent", "If all correlations were 0", "=SQRT(SUMSQ(Caps))", FMT_MONEY)]
    for k, (nm, lab, f, fm) in enumerate(rows):
        r = 3 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), fm)
        name(wb, nm, ws, f"B{r}")
    widths(ws, {"A": 44, "B": 16})

    ws = wb.create_sheet("Copula")
    ws["A1"] = "Gaussian copula (paste from Python: seed 2026, 20,000 joint sims)"
    ws["A1"].font = TITLE
    paste = [("Cop_SA_Reserve", "Stand-alone 99.5th: reserve", cs["standalone"]["reserve"], FMT_MONEY),
             ("Cop_SA_Premium", "Stand-alone 99.5th: premium", cs["standalone"]["premium"], FMT_MONEY),
             ("Cop_SA_Cat", "Stand-alone 99.5th: cat", cs["standalone"]["cat"], FMT_MONEY),
             ("Cop_Sum", "Sum of stand-alone (formula)", "=SUM(B3:B5)", FMT_MONEY),
             ("Cop_Diversified", "99.5th percentile of the total", cs["diversified"], FMT_MONEY),
             ("Cop_Benefit", "Diversification benefit (formula)", "=B6-B7", FMT_MONEY),
             ("Cop_Benefit_Pct", "Diversification benefit % (formula)", "=B8/B6", FMT_PCT),
             ("Cop_P90", "90th percentile of the total (1-in-10)", cs["p90_total"], FMT_MONEY)]
    for k, (nm, lab, v, fm) in enumerate(paste):
        r = 3 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, v), fm)
        name(wb, nm, ws, f"B{r}")
    ws["A12"] = "Realised Pearson correlation of the simulated losses"
    ws["A12"].font = BOLD
    pr = cs["pearson"]
    for k, (nm, lab, (i, j)) in enumerate([("Cop_Rho_RP", "reserve-premium", (0, 1)), ("Cop_Rho_RC", "reserve-cat", (0, 2)),
                                           ("Cop_Rho_PC", "premium-cat", (1, 2))]):
        r = 13 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, float(pr[i, j])), "0.000")
        name(wb, nm, ws, f"B{r}")
    ws["A17"] = "Copula diversified - var-covar diversified"
    ans(ws, "B17", sol(s, "=B7-VarCovar!B4"), FMT_MONEY)
    name(wb, "Method_Diff", ws, "B17")
    widths(ws, {"A": 46, "B": 16})

    ws = wb.create_sheet("SCR")
    ws["A1"] = "Total SCR and the write-up"
    ws["A1"].font = TITLE
    ws["A3"] = "Other risks (dropdown)"
    ans(ws, "B3", sol(s, OTHER_TREATMENTS[0]))
    dv_list(ws, "B3", OTHER_TREATMENTS)
    name(wb, "Other_Treatment", ws, "B3")
    ws["A4"] = "Assumed correlation, other risks vs insurance (only if aggregating)"
    ans(ws, "B4", sol(s, 0.25), "0.00")
    name(wb, "Other_Rho", ws, "B4")
    ws["A5"] = "Total SCR (copula insurance risk + other risks)"
    ans(ws, "B5", sol(s, f'=IF(B3="{OTHER_TREATMENTS[0]}",Copula!B7+Other_Risks,'
                         f'SQRT(Copula!B7^2+Other_Risks^2+2*B4*Copula!B7*Other_Risks))'), FMT_MONEY)
    name(wb, "SCR_Total", ws, "B5")
    ws["A7"] = "Assumption: how other risks enter the SCR, and why"
    text_ans(ws, "B7", sol(s, (
        "I've added the £0.4m for market, counterparty and operational risk on top with no diversification, because "
        "we haven't modelled those risks or measured how they move with insurance losses, and inventing a correlation "
        "to earn a credit we can't evidence is what a reviewer would challenge first. It overstates the SCR by at most "
        "about £0.3m (the gap to treating them as independent).")), 90)
    name(wb, "Assumption_Other", ws, "B7")
    ws["A9"] = "Why do the two methods give different answers? (3-6 sentences for Ruth)"
    text_ans(ws, "B9", sol(s, (
        "Both start from the same stand-alone capitals and the same correlations, but they use them differently. "
        "The variance-covariance formula is exact only if every risk is normal (symmetric, thin-tailed); it combines "
        "the 1-in-200 figures as if they were standard deviations. The copula keeps each risk's actual shape, and our "
        "premium and cat risks are skewed: most years are mild and a few are very bad, so their worst years rarely "
        "coincide, which gives a bit more diversification (24% vs 22%). The copula's correlations act on ranks of "
        "normal scores, not directly on the losses, so the realised correlation of the simulated losses comes out "
        "slightly lower than the input. Finally, a Gaussian copula has no extra tendency for extremes to happen "
        "together; if bad reserve and bad premium years cluster in a crisis, both methods understate the total.")), 170)
    name(wb, "Explain_Difference", ws, "B9")
    widths(ws, {"A": 60, "B": 100})
    return wb


# ======================================================================
# P4
# ======================================================================
def p4_inputs(wb):
    sc = R.official_scr()
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs (official: capital A, P1-P3)"
    ws["A1"].font = TITLE
    hdr(ws, 2, 1, ["Item", "Value", "Note"])
    ev = R.cat_scenario_event()
    items = [
        ("OF_2025", "Own funds, 31 Dec 2025", R.own_funds(), FMT_MONEY, "balance sheet"),
        ("Plan_Result", "Expected 2026 result (plan, with the model's AAL)", R.plan_result(), FMT_MONEY,
         "GWP x (1 - expense ratio) - expected claims - AAL + investment income"),
        ("OF_Proj", "Projected own funds, 31 Dec 2026", "=B3+B4", FMT_MONEY, "before any stress"),
        ("SCR", "SCR (copula insurance risk + other risks)", sc["scr"], FMT_MONEY, "P3 official; held constant under stress"),
        ("SCR_Insurance", "  of which insurance risk (copula, diversified)", sc["insurance"], FMT_MONEY, ""),
        ("Other_Risks", "  of which other risks", sc["other"], FMT_MONEY, ""),
        ("BE_Reserve", "Claims provision (best estimate, Base tail)", R.be_reserve(), FMT_MONEY, "capital A"),
        ("Paid_Total", "Paid to date, ex-cat", RA.paid_total(), FMT_MONEY, "capital A"),
        ("CL_Reserve_NoTail", "Chain-ladder reserve, no tail", RA.cl_reserve_notail(), FMT_MONEY, "capital A"),
        ("Tail_Base", "Tail factor, Base", R.BASE_TAIL, "0.000", ""),
        ("Tail_High", "Tail factor, High", R.STRESS_TAIL, "0.000", ""),
        ("E_Attritional", "Expected 2026 attritional claims (OD + TPBI)", R.expected_losses()["OD"] + R.expected_losses()["TPBI"], FMT_MONEY, "P1"),
        ("Infl_Shock", "Inflation shock (extra claims inflation)", R.INFL_SHOCK, FMT_PCT, "Scenario 1"),
        ("Res_Strengthen", "TPBI strengthening on AY2024-2025 reserves", R.RES_STRENGTHEN, FMT_PCT, "Scenario 3"),
        ("Cat_Event_ID", "Cat scenario event", ev.event_id, None, f"{ev.peril}, {ev.territories}; largest flood in the event set"),
        ("Cat_Event_Max", "  its maximum modelled loss", float(ev.max_loss), FMT_MONEY, "Scenario 2"),
        ("SR_Limit", "Appetite limit: solvency ratio after a 1-in-10 event", float(R.appetite().loc["solvency_ratio_after_1in10", "limit"]), FMT_PCT, "Red below"),
        ("SR_Trigger", "Early-warning trigger", float(R.appetite().loc["solvency_ratio_after_1in10", "early_warning_trigger"]), FMT_PCT, "Amber below"),
    ]
    for k, (nm, lab, v, fm, note) in enumerate(items):
        r = 3 + k
        ws[f"A{r}"] = lab
        if isinstance(v, str) and v.startswith("="):
            ws[f"B{r}"] = v
            ws[f"B{r}"].number_format = fm
            ws[f"B{r}"].font = BOLD
        else:
            inp(ws, f"B{r}", v, fm)
        ws[f"C{r}"] = note
        name(wb, nm, ws, f"B{r}")
    r0 = 3 + len(items) + 1
    ws[f"A{r0}"] = "Reserve by accident year (Base tail)"
    ws[f"A{r0}"].font = BOLD
    res = R.reserve_by_ay()
    for k, ay in enumerate(R.RA.YEARS):
        r = r0 + 1 + k
        ws[f"A{r}"] = ay
        inp(ws, f"B{r}", float(res[ay]), FMT_MONEY)
        name(wb, f"Res_{ay}", ws, f"B{r}")
    r1 = r0 + 1 + len(R.RA.YEARS) + 1
    ws[f"A{r1}"] = "Expected payout of the claims provision"
    ws[f"A{r1}"].font = BOLD
    hdr(ws, r1 + 1, 1, ["Calendar year", "Years from valuation (t)", "Expected payments"])
    pp = R.payout_pattern()
    for k, (cy, v) in enumerate(pp.items()):
        r = r1 + 2 + k
        ws[f"A{r}"] = f"{cy}+ (tail)" if k == len(pp) - 1 else cy
        inp(ws, f"B{r}", k + 1)
        inp(ws, f"C{r}", float(v), FMT_MONEY)
    range_name(wb, "Payout_T", ws, f"B{r1 + 2}:B{r1 + 1 + len(pp)}")
    range_name(wb, "Payout", ws, f"C{r1 + 2}:C{r1 + 1 + len(pp)}")
    widths(ws, {"A": 52, "B": 16, "C": 60})
    return ws


def build_p4(s: bool) -> openpyxl.Workbook:
    joint = R.official_joint()
    sc = R.scenarios()
    rs = R.reverse_stress()
    wb = openpyxl.Workbook()
    readme(wb.active, "P4: Stress and scenario tests, and a reverse stress test", [
        "Inputs: official figures from capital A and P1-P3 (blue). Joint: the official 20,000 simulated combined losses.",
        "Scenarios: three named scenarios. Reverse: the loss that breaks the appetite, its likelihood, and a two-way grid.",
        "The grid can be a Data Table (Data > What-If Analysis > Data Table) or ordinary formulas: the checker reads values.",
        "Save (Ctrl+S) before running:  python check.py capital B 4",
    ])
    wb.active.title = "README"
    p4_inputs(wb)
    ws = wb.create_sheet("Joint")
    ws["A1"] = "total_loss_over_expected"
    ws["A1"].font = BOLD
    for k, v in enumerate(joint["total"].to_numpy()):
        ws.cell(2 + k, 1, float(v)).number_format = FMT_MONEY
    range_name(wb, "Joint_Total", ws, f"A2:A{1 + len(joint)}")
    ws.column_dimensions["A"].width = 24

    ws = wb.create_sheet("Scenarios")
    ws["A1"] = "Stress and scenario tests (SCR held at its pre-stress level)"
    ws["A1"].font = TITLE
    ws["A3"] = "Inflation shock: how it plays out (dropdown)"
    ans(ws, "B3", sol(s, INFL_BASES[1]))
    dv_list(ws, "B3", INFL_BASES)
    name(wb, "Infl_Basis", ws, "B3")
    hdr(ws, 5, 1, ["Scenario", "Loss to own funds", "Own funds after", "Solvency ratio after", "Appetite RAG",
                   "Return period of a combined loss this size"])
    infl = (f'=IF(B3="{INFL_BASES[0]}",Infl_Shock*(BE_Reserve+E_Attritional),'
            f"SUMPRODUCT(Payout,(1+Infl_Shock)^Payout_T-1)+Infl_Shock*E_Attritional)")
    losses = [("S1", "1. Inflation shock: +5 points claims inflation", infl),
              ("S2", "2. Cat: the largest modelled flood at its maximum loss", "=Cat_Event_Max"),
              ("S3", "3. Reserve deterioration: High tail + 10% on AY2024-25", "=(Paid_Total+CL_Reserve_NoTail)*(Tail_High-Tail_Base)+Res_Strengthen*(Res_2024+Res_2025)")]
    for k, (p, lab, f) in enumerate(losses):
        r = 6 + k
        ws[f"A{r}"] = lab
        cells = {"Loss": (f, FMT_MONEY), "OF": (f"=OF_Proj-B{r}", FMT_MONEY), "SR": (f"=C{r}/SCR", FMT_PCT1),
                 "RAG": (f'=IF(D{r}<SR_Limit,"Red",IF(D{r}<SR_Trigger,"Amber","Green"))', None),
                 "RP": (f'=COUNT(Joint_Total)/COUNTIF(Joint_Total,">="&B{r})', "0.0")}
        for col, key in zip("BCDEF", ("Loss", "OF", "SR", "RAG", "RP")):
            ans(ws, f"{col}{r}", sol(s, cells[key][0]), cells[key][1])
            name(wb, f"{p}_{key}", ws, f"{col}{r}")
    ws["A10"] = "Assumption: how the inflation shock plays out, and why"
    text_ans(ws, "B10", sol(s, (
        "I've treated the shock as 5 points of extra inflation every year until the claims provision is paid "
        "(compounding with the payout pattern), because UK motor inflation has run hot for several years at a time "
        "and TPBI claims take years to settle. A one-off 5% step is the optimistic version: it costs about £0.8m "
        "instead of £1.5m and keeps the ratio Green, which is exactly why I wouldn't show it alone.")), 90)
    name(wb, "Assumption_Inflation", ws, "B10")
    widths(ws, {"A": 56, "B": 18, "C": 18, "D": 16, "E": 12, "F": 22})
    ws.column_dimensions["B"].width = 18

    ws = wb.create_sheet("Reverse")
    ws["A1"] = "Reverse stress test: what breaks the risk appetite?"
    ws["A1"].font = TITLE
    rows = [("RS_Loss", "Loss that takes the ratio to the 150% limit (Goal Seek or formula)", "=OF_Proj-SR_Limit*SCR", FMT_MONEY),
            ("RS_SR", "Solvency ratio after that loss (should be 150%)", "=(OF_Proj-B3)/SCR", FMT_PCT1),
            ("RS_RP", "Return period of a combined loss at least that big (years)", '=COUNT(Joint_Total)/COUNTIF(Joint_Total,">="&B3)', "0.0"),
            ("RS_Reserve_Pct", "...as a reserve deterioration (% of the claims provision)", "=B3/BE_Reserve", FMT_PCT1),
            ("RS_P90", "The 1-in-10 combined loss (90th percentile of Joint)", "=_xlfn.PERCENTILE.INC(Joint_Total,0.9)", FMT_MONEY),
            ("RS_Appetite_Met", "Is the appetite met today? (Yes/No)", '=IF(B7<=B3,"Yes","No")', None)]
    for k, (nm, lab, f, fm) in enumerate(rows):
        r = 3 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), fm)
        name(wb, nm, ws, f"B{r}")
    ws["A10"] = "Two-way grid: solvency ratio after a cat loss (rows) and a reserve deterioration (columns, % of BE)"
    ws["A10"].font = BOLD
    for j, p in enumerate(R.GRID_RES):
        inp(ws, f"{'BCDEFG'[j]}11", p, "0%")
    for i, c in enumerate(R.GRID_CAT):
        r = 12 + i
        inp(ws, f"A{r}", c, FMT_MONEY)
        for j in range(len(R.GRID_RES)):
            col = "BCDEFG"[j]
            ans(ws, f"{col}{r}", sol(s, f"=(OF_Proj-$A{r}-{col}$11*BE_Reserve)/SCR"), "0%")
    range_name(wb, "Grid", ws, "B12:G17")
    if s:
        ws.conditional_formatting.add("B12:G17", FormulaRule(formula=["B12<SR_Limit"], fill=RED))
        ws.conditional_formatting.add("B12:G17", FormulaRule(formula=["B12<SR_Trigger"], fill=AMBER))
    ws["A19"] = "Reverse stress narrative: what plausibly breaks the appetite, how likely, what management could do"
    text_ans(ws, "B19", sol(s, (
        "A combined loss of about £2.0m in 2026 takes the ratio to 150%. Our model puts that at roughly 1-in-8, so the "
        "appetite (no breach at 1-in-10) is NOT met today. No single named scenario breaks it, but realistic pairs do: "
        "persistent inflation plus a moderate flood (~£0.5m), or reserve strengthening of 23% of the provision. "
        "Levers: reinsurance on cat and large TPBI, slower growth, or retaining 2026 profit.")), 110)
    name(wb, "RS_Narrative", ws, "B19")
    widths(ws, {"A": 62, "B": 16, "C": 12, "D": 12, "E": 12, "F": 12, "G": 12})
    _ = (sc, rs)
    return wb


# ======================================================================
# P5
# ======================================================================
def build_p5(s: bool) -> openpyxl.Workbook:
    sc = R.official_scr()
    half = R.official_scr(0.5)
    st = R.standalone()
    corr = R.corr_matrix()
    ap = R.appetite()
    l10 = R.one_in_ten_losses()
    wb = openpyxl.Workbook()
    readme(wb.active, "P5: ORSA dashboard (one page)", [
        "Inputs: official figures (blue). Dashboard: build one printable page for Ruth.",
        "Named yellow cells are what the checker reads. Add a chart and conditional formatting yourself.",
        "Page Layout > Scale to Fit: 1 page wide, 1 page tall. Then 'role-play capital B 5' with Claude.",
        "Save (Ctrl+S) before running:  python check.py capital B 5",
    ])
    wb.active.title = "README"
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs (official)"
    ws["A1"].font = TITLE
    items = [
        ("In_OF", "Own funds, 31 Dec 2025", R.own_funds(), FMT_MONEY),
        ("In_OF_Proj", "Projected own funds, 31 Dec 2026 (before stress)", R.own_funds_projected(), FMT_MONEY),
        ("In_SA_Reserve", "Stand-alone 1-in-200: reserve", st["reserve"], FMT_MONEY),
        ("In_SA_Premium", "Stand-alone 1-in-200: premium", st["premium"], FMT_MONEY),
        ("In_SA_Cat", "Stand-alone 1-in-200: cat (AEP - AAL)", st["cat"], FMT_MONEY),
        ("In_SCR_Ins", "Insurance SCR, copula, proposed correlations", sc["insurance"], FMT_MONEY),
        ("In_Other", "Other risks capital", sc["other"], FMT_MONEY),
        ("In_Loss10_Combined", "1-in-10 loss: combined (copula, proposed)", l10[ONE_IN_TEN_BASES[0]], FMT_MONEY),
        ("In_Loss10_SumSA", "1-in-10 loss: sum of stand-alone 1-in-10s", l10[ONE_IN_TEN_BASES[1]], FMT_MONEY),
        ("In_Loss10_Cat", "1-in-10 loss: largest single cat event (OEP)", l10[ONE_IN_TEN_BASES[2]], FMT_MONEY),
        ("In_SCR_Ins_Half", "Insurance SCR, copula, correlations x 0.5", half["insurance"], FMT_MONEY),
        ("In_Loss10_Half", "1-in-10 combined loss, correlations x 0.5", half["p90_total"], FMT_MONEY),
    ]
    for k, (nm, lab, v, fm) in enumerate(items):
        r = 3 + k
        ws[f"A{r}"] = lab
        inp(ws, f"B{r}", v, fm)
        name(wb, nm, ws, f"B{r}")
    ws["A16"] = "Proposed correlations (reserve, premium, cat)"
    ws["A16"].font = BOLD
    for i in range(3):
        for j in range(3):
            inp(ws, f"{'BCD'[j]}{17 + i}", float(corr[i, j]), "0.00")
    range_name(wb, "In_Corr", ws, "B17:D19")
    range_name(wb, "In_Caps", ws, "B5:B7")
    hdr(ws, 21, 1, ["Risk appetite (data/capital_risk_appetite.csv)", "Limit", "Early-warning trigger", "Direction"])
    for k, (m, nm) in enumerate([("solvency_ratio_after_1in10", "SR10"), ("solvency_ratio_current", "SR"),
                                 ("cat_1in200_pct_own_funds", "Cat")]):
        r = 22 + k
        ws[f"A{r}"] = ap.loc[m, "statement"]
        inp(ws, f"B{r}", float(ap.loc[m, "limit"]), FMT_PCT1)
        inp(ws, f"C{r}", float(ap.loc[m, "early_warning_trigger"]), FMT_PCT1)
        ws[f"D{r}"] = ap.loc[m, "direction"]
        name(wb, f"Lim_{nm}", ws, f"B{r}")
        name(wb, f"Trg_{nm}", ws, f"C{r}")
    ws["A26"] = ap["rag_rule"].iat[0]
    widths(ws, {"A": 70, "B": 14, "C": 20, "D": 10})

    ws = wb.create_sheet("Dashboard")
    ws["A1"] = "Larkspur Motor: ORSA capital dashboard, 2026 plan year"
    ws["A1"].font = Font(bold=True, size=16)
    ws["A2"] = "Internal model: reserve, premium and cat risk (Gaussian copula, proposed correlations) + other risks"
    hdr(ws, 4, 1, ["Headline", "Value", "Appetite", "Status"])
    k_rows = [
        ("Dash_OwnFunds", "Own funds, 31 Dec 2025", "=In_OF", FMT_MONEY, None),
        ("Dash_SCR", "SCR (1-in-200, one year)", "=In_SCR_Ins+In_Other", FMT_MONEY, None),
        ("Dash_SR", "Solvency ratio today", "=B5/B6", FMT_PCT1, ("SR", "min")),
        ("Dash_OF_Proj", "Projected own funds, end-2026", "=In_OF_Proj", FMT_MONEY, None),
        ("Dash_Loss_1in10", "1-in-10 loss (basis below)", None, FMT_MONEY, None),
        ("Dash_SR_1in10", "Solvency ratio after a 1-in-10 event", "=(B8-B9)/B6", FMT_PCT1, ("SR10", "min")),
        ("Dash_Cat_Pct", "Cat 1-in-200 (over AAL) as % of own funds", "=In_SA_Cat/B5", FMT_PCT1, ("Cat", "max")),
    ]
    basis_f = (f'=IF(B21="{ONE_IN_TEN_BASES[1]}",In_Loss10_SumSA,IF(B21="{ONE_IN_TEN_BASES[2]}",In_Loss10_Cat,In_Loss10_Combined))')
    rag_names = {"SR": "Dash_RAG_SR", "SR10": "Dash_RAG_1in10", "Cat": "Dash_RAG_Cat"}
    for k, (nm, lab, f, fm, apx) in enumerate(k_rows):
        r = 5 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f if f else basis_f), fm)
        name(wb, nm, ws, f"B{r}")
        if apx:
            key, d = apx
            ws[f"C{r}"] = sol(s, f'=IF("{d}"="min",">= ","<= ")&TEXT(Lim_{key},"0%")')
            if d == "min":
                rag_f = f'=IF(B{r}<Lim_{key},"Red",IF(B{r}<Trg_{key},"Amber","Green"))'
            else:
                rag_f = f'=IF(B{r}>Lim_{key},"Red",IF(B{r}>Trg_{key},"Amber","Green"))'
            ans(ws, f"D{r}", sol(s, rag_f))
            name(wb, rag_names[key], ws, f"D{r}")
    if s:
        for colour, fill in (("Red", RED), ("Amber", AMBER), ("Green", GREEN)):
            ws.conditional_formatting.add("D5:D11", FormulaRule(formula=[f'D5="{colour}"'], fill=fill))
    ws["A21"] = "'1-in-10 year event' basis (dropdown)"
    ans(ws, "B21", sol(s, ONE_IN_TEN_BASES[0]))
    dv_list(ws, "B21", ONE_IN_TEN_BASES)
    name(wb, "Basis_1in10", ws, "B21")

    hdr(ws, 13, 1, ["Risk breakdown", "GBP"])
    brk = [("Brk_Reserve", "Reserve risk", "=In_SA_Reserve"), ("Brk_Premium", "Premium risk", "=In_SA_Premium"),
           ("Brk_Cat", "Cat risk", "=In_SA_Cat"), ("Brk_Diversification", "Diversification", "=In_SCR_Ins-SUM(B14:B16)"),
           ("Brk_Other", "Other risks", "=In_Other"), ("Brk_SCR", "SCR", "=SUM(B14:B18)")]
    for k, (nm, lab, f) in enumerate(brk):
        r = 14 + k
        ws[f"A{r}"] = lab
        ans(ws, f"B{r}", sol(s, f), FMT_MONEY)
        name(wb, nm, ws, f"B{r}")
    if s:
        ch = BarChart()
        ch.type = "col"
        ch.title = "SCR build-up (GBP)"
        ch.add_data(Reference(ws, min_col=2, min_row=13, max_row=19), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=14, max_row=19))
        ch.legend = None
        ch.height, ch.width = 7, 13
        ws.add_chart(ch, "F4")

    hdr(ws, 23, 1, ["Correlation sensitivity (var-covar, live)", "Corr. multiplier", "SCR", "Solvency ratio", "Status"])
    for k, (lab, mult) in enumerate(SENS_ROWS):
        r = 24 + k
        ws[f"A{r}"] = lab
        inp(ws, f"B{r}", mult, "0.0")
        caps = "In_Caps"
        f = (f"=SQRT(SUMPRODUCT(MMULT(B{r}*In_Corr+(1-B{r})*_xlfn.MUNIT(3),{caps})*{caps}))+In_Other")
        ans(ws, f"C{r}", sol(s, f), FMT_MONEY)
        ans(ws, f"D{r}", sol(s, f"=Dash_OwnFunds/C{r}"), FMT_PCT1)
        ans(ws, f"E{r}", sol(s, f'=IF(D{r}<Lim_SR,"Red",IF(D{r}<Trg_SR,"Amber","Green"))'))
        name(wb, f"Sens_{lab}_SCR", ws, f"C{r}")
        name(wb, f"Sens_{lab}_SR", ws, f"D{r}")
    ws["A27"] = "Copula, correlations x 0.5: ratio after 1-in-10"
    ans(ws, "D27", sol(s, "=(In_OF_Proj-In_Loss10_Half)/(In_SCR_Ins_Half+In_Other)"), FMT_PCT1)
    name(wb, "Half_SR_1in10", ws, "D27")
    ws["A29"] = "Assumption: what '1-in-10 year event' means here"
    text_ans(ws, "B29", sol(s, (
        "I've read 'a 1-in-10 year event' as a 1-in-10 year for the whole company (all risks together, from the "
        "model), because the appetite is about the solvency ratio, which any combination of losses can hit. A single "
        "cat event at 1-in-10 is only £0.4m and would make the test meaningless; the sum of stand-alone 1-in-10s "
        "(£2.8m) is a prudent cross-check.")), 90)
    name(wb, "Assumption_1in10", ws, "B29")
    ws["A31"] = "Message for Ruth (3 bullets, max 80 words)"
    text_ans(ws, "B31", sol(s, (
        "- Solvency ratio today 168%, Green.\n"
        "- After a 1-in-10 year we'd be at 145%, below the 150% limit: RED. The appetite is not met for 2026.\n"
        "- Cat sits at 14% of own funds, Amber, close to the 15% limit. Options: reinsurance, slower growth, retain profit.")), 90)
    name(wb, "Dash_Message", ws, "B31")
    widths(ws, {"A": 46, "B": 18, "C": 16, "D": 14, "E": 10})
    ws.print_area = "A1:M32"
    ws.page_setup.orientation = "landscape"
    if s:
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 1
    return wb


BUILDERS = {1: build_p1, 2: build_p2, 3: build_p3, 4: build_p4, 5: build_p5}


def write_official():
    R.official_premium().to_csv(OFFICIAL_PREMIUM, index=False)
    R.official_cat()[["aggregate", "max_event", "n_events"]].to_csv(OFFICIAL_CAT, index=False)
    R.official_marginals().to_csv(OFFICIAL_MARGINALS, index=False)
    R.official_joint().to_csv(OFFICIAL_JOINT, index=False)
    print("wrote official simulation CSVs in", TRACK)


def main():
    starters = "--starters" in sys.argv
    only = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(BUILDERS)
    write_official()
    for n in only:
        folder = TRACK / FOLDERS[n]
        (folder / "solutions").mkdir(parents=True, exist_ok=True)
        if starters:
            st = folder / "starter.xlsx"
            BUILDERS[n](False).save(st)
            recalc(st)
            print("wrote + recalculated", st)
        sp = folder / "solutions" / "solution.xlsx"
        BUILDERS[n](True).save(sp)
        recalc(sp)
        print("wrote + recalculated", sp)
    _ = np


if __name__ == "__main__":
    main()
