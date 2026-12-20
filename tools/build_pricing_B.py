"""
Maintainer script: builds starter.xlsx and solutions/solution.xlsx for pricing
track B, the shared inputs (official_relativities.csv, 04_dislocation/book.csv),
and recalculates the solution workbooks with LibreOffice so they hold cached values.

    python tools/build_pricing_B.py            # inputs + solutions only (safe)
    python tools/build_pricing_B.py --starters # also overwrite starter.xlsx files (destroys learner work!)
    python tools/build_pricing_B.py 3          # just problem 3
"""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from build_pricing_A import (BOLD, CHK_FILL, FMT_FACTOR, FMT_MONEY, FMT_MONEY2, FMT_PCT, WRAP,  # noqa: E402
                             ans, dv_list, hdr, inp, name, readme, recalc, widths)
from checks import reference_pricing_B as R  # noqa: E402
from checks.pricing_B_spec import AGE_TAGS, BUCKET_LABELS, FOLDERS, TERR_TAGS  # noqa: E402

TRACK = R.TRACK


def text_cell(wb, ws, ref, nm, merge_to, height, value=None):
    ans(ws, ref, value)
    ws.merge_cells(f"{ref}:{merge_to}{ref[1:]}")
    ws[ref].alignment = WRAP
    ws.row_dimensions[int(ref[1:])].height = height
    name(wb, nm, ws, ref)


# ======================================================================
# shared inputs
# ======================================================================
def write_inputs():
    R.official_table().to_csv(R.OFFICIAL_CSV, index=False)
    R.official_rels.cache_clear()
    R.book.cache_clear()
    b = R.book()
    out = b[["policy_id", "driver_age", "age_band", "territory", "vehicle_group", "ncd_group", "mileage_band",
             "payment_frequency"]].copy()
    out["current_premium"] = b.current_premium.round(6)
    out["new_relativity"] = b.new_relativity.round(9)
    out.to_csv(TRACK / FOLDERS[4] / "book.csv", index=False)
    print("wrote", R.OFFICIAL_CSV.relative_to(ROOT), "and", (TRACK / FOLDERS[4] / "book.csv").relative_to(ROOT))


# ======================================================================
# P1: decision log + summary
# ======================================================================
SOL_P1 = {
    "Decision_AgeBands": (
        "Five bands: 17-24, 25-34, 35-49, 50-64, 65+. Frequency by single year of age is flat within each and "
        "steps at 25, 35, 50 and 65; splitting 17-24 into 17-20/21-24 gave overlapping CIs and halves the "
        "credibility of our most important cell. 35-49 is the base (largest exposure). 65+ is kept separate although "
        "p = 0.74 against 35-49: frequency rises after 65 in the one-way and it is a separately rated segment today."),
    "Decision_FreqFactors": (
        "Age band, territory, NCD (0 / 1 / 2-4 / 5+), mileage band (<=5k, 5-10k, 10-15k, 15k+) and payment "
        "frequency, plus policy year as a control that is NOT carried into the plan. NCD 2, 3 and 4 were "
        "out of order with overlapping CIs, so grouped. Vehicle group dropped from frequency (all p > 0.6)."),
    "Decision_SevFactors": (
        "OD severity: vehicle group plus accident year (control). TPBI severity tested on vehicle group, "
        "age and territory: nothing significant on ~550 claims, so flat. VG plan relativity = OD share x "
        "OD severity relativity + (1 - OD share), because VG only moves the OD part of the cost."),
    "Decision_LargeLoss": (
        "Capped each claim at GBP 100k (17 claims affected, 2 over GBP 250k) and will load the excess back "
        "as a flat percentage, so the relativities are not driven by where two or three big injury claims "
        "happened to land. Uncapped, one claim moves a whole territory."),
    "Decision_Excluded": (
        "Gender: predictive (M about 1.12) but illegal to use in UK pricing since the 2012 EU gender ruling, "
        "retained in UK law; excluded and not used as a proxy. Vehicle age: no effect (p ~ 0.5). Payment "
        "frequency kept although p ~ 0.09: monthly payers are a known higher-risk group, but flag for review."),
}


def build_p1(sol: bool):
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P1: Frequency and severity GLMs: decision log", [
        "Most of P1 is in starter.py. This workbook is the decision log Priya will read and the client will keep.",
        "Decisions: one or two sentences per decision, each with the EVIDENCE (p-value, CI, A/E, exposure).",
        "Summary: paste the control totals and OD share that starter.py prints (values, not formulas).",
        "Relativities: paste your final relativity table from starter.py (free format; not checked).",
        "Save, then:  python check.py pricing B 1",
    ])
    d = wb.create_sheet("Decisions")
    hdr(d, 1, 1, ["Decision", "What you chose, and the evidence"])
    rows = [("Age banding", "Decision_AgeBands"), ("Frequency factors", "Decision_FreqFactors"),
            ("Severity factors", "Decision_SevFactors"), ("Large losses (Daniel's steer)", "Decision_LargeLoss"),
            ("Fields NOT used, and why", "Decision_Excluded")]
    for i, (lab, nm) in enumerate(rows):
        r = 2 + i
        d.cell(r, 1, lab).font = BOLD
        d.cell(r, 1).alignment = WRAP
        text_cell(wb, d, f"B{r}", nm, "H", 95, SOL_P1[nm] if sol else None)
    widths(d, {"A": 24, "B": 20, "C": 20, "D": 20, "E": 20, "F": 20, "G": 20, "H": 20})

    s = wb.create_sheet("Summary")
    hdr(s, 1, 1, ["Item", "Value", "Note"])
    fd, sd = R.freq_data(), R.sev_data(R.OFFICIAL_CAP)
    items = [("Large-loss cap per claim (GBP)", "LargeCap", R.OFFICIAL_CAP, FMT_MONEY, "must equal LARGE_CAP in starter.py"),
             ("Frequency data: total exposure (car-years)", "Freq_Exposure", round(fd.exposure.sum(), 4), "#,##0.00", ""),
             ("Frequency data: total non-cat claims", "Freq_Claims", int(fd.claim_count.sum()), "#,##0", ""),
             ("Severity data: OD claims", "Sev_OD_Claims", int((sd.line == "OD").sum()), "#,##0", ""),
             ("OD share of capped losses", "OD_Share", round(R.od_share(sd), 6), "0.0000", "used to combine VG severity")]
    for i, (lab, nm, v, f, note) in enumerate(items):
        r = 2 + i
        s.cell(r, 1, lab)
        if nm == "LargeCap":
            inp(s, f"B{r}", v if sol else None, f)
        else:
            ans(s, f"B{r}", v if sol else None, f)
        name(wb, nm, s, f"B{r}")
        s.cell(r, 3, note)
    widths(s, {"A": 44, "B": 16, "C": 34})

    rel = wb.create_sheet("Relativities")
    rel["A1"] = "Paste your final plan relativities here (factor, level, frequency, severity, combined)."
    rel["A1"].font = BOLD
    hdr(rel, 3, 1, ["Factor", "Level", "Frequency rel", "OD severity rel", "Plan relativity"])
    if sol:
        fr, sr, share = R.official_fits()
        rf, rs = R.relativities(fr), R.relativities(sr)
        r = 4
        for pf, (col, levels, _) in R.PLAN_FACTORS.items():
            for lv in levels:
                rel.cell(r, 1, pf)
                rel.cell(r, 2, lv)
                rel.cell(r, 3, round(rf.get(col, {}).get(lv, 1.0), 4)).number_format = FMT_FACTOR
                rel.cell(r, 4, round(rs.get(col, {}).get(lv, 1.0), 4)).number_format = FMT_FACTOR
                rel.cell(r, 5, round(R.official_relativities_exact()[pf][lv], 4)).number_format = FMT_FACTOR
                r += 1
    widths(rel, {"A": 20, "B": 14, "C": 14, "D": 16, "E": 16})
    return wb


# ======================================================================
# P2: validation summary (values pasted from Python)
# ======================================================================
SOL_P2_SCOPE = ("All AY2026 (renewals of 2025 business as well as new 2026 business): it is out-of-time, which is "
                "what matters for a plan going live in 2027, and it doubles the claims (590 vs 280). The 2025-written "
                "policies were in training, but their 2026 claims were not.")
SOL_P2_CONCLUSION = (
    "The new plan ranks risk well on 2026 data it never saw: actual loss cost rises from 0.41x to 1.59x average "
    "across quintiles. In the double lift the current plan is almost flat (0.93 to 1.14) while actual runs 0.59 "
    "to 1.77, so the new plan is clearly better where the two disagree. Caveats: 590 claims, 12-month "
    "development, and 17-24 runs below expected (A/E 0.88), so the young-driver relativity may be a little high.")


def build_p2(sol: bool):
    scope = R.SCOPES[0]
    h = R.holdout_frame(scope)
    lift, dl = R.lift(scope), R.double_lift(scope)
    ae_a, ae_t = R.ae_by(scope, "age_band"), R.ae_by(scope, "territory")
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P2: Holdout validation (AY2026)", [
        "Python does the work (starter.py writes lift.png, double_lift.png, ae_age.png next to it).",
        "Paste the numbers it prints into Results as VALUES (Ctrl+Alt+V > Values), then insert the PNGs here if you like.",
        "Quintiles = 5 buckets of equal exposure. Lift/double-lift values are relative to the holdout average (1.00 = average).",
        "Inputs: choose the holdout scope (dropdown) and say why. Results: write the conclusion for Daniel and Sofia.",
        "Save, then:  python check.py pricing B 2",
    ])
    i = wb.create_sheet("Inputs")
    i["A3"] = "Holdout scope"
    inp(i, "B3", scope if sol else None)
    dv_list(i, "B3", R.SCOPES)
    name(wb, "Holdout_Scope", i, "B3")
    i["A4"] = "Why (1-2 sentences)"
    text_cell(wb, i, "B4", "Assumption_Scope", "G", 75, SOL_P2_SCOPE if sol else None)
    i["A6"], i["B6"] = "Large-loss cap (official)", R.OFFICIAL_CAP
    i["B6"].number_format = FMT_MONEY
    widths(i, {"A": 26, "B": 20})

    s = wb.create_sheet("Results")
    s["A1"] = "Holdout control totals"
    s["A1"].font = BOLD
    for k, (lab, nm, v, f) in enumerate([("Exposure earned in 2026", "Holdout_Exposure", h.exposure.sum(), "#,##0.00"),
                                         ("Non-cat claims (AY2026)", "Holdout_Claims", int(h.claim_count.sum()), "#,##0"),
                                         ("Capped incurred (GBP)", "Holdout_Loss", h.capped_loss.sum(), FMT_MONEY2)]):
        s.cell(2 + k, 1, lab)
        ans(s, f"B{2 + k}", round(float(v), 4) if sol else None, f)
        name(wb, nm, s, f"B{2 + k}")

    s["A7"] = "Lift chart (sorted by new-plan prediction)"
    s["A7"].font = BOLD
    hdr(s, 8, 1, ["Quintile", "Actual", "New plan"])
    s["A16"] = "Double lift (sorted by new / current)"
    s["A16"].font = BOLD
    hdr(s, 17, 1, ["Quintile", "Actual", "New plan", "Current plan"])
    for q in range(1, 6):
        r1, r2 = 8 + q, 17 + q
        s.cell(r1, 1, q)
        s.cell(r2, 1, q)
        for col, nm, v in (("B", "Lift_Actual", lift.capped_loss), ("C", "Lift_Pred", lift.pred_new_loss)):
            ans(s, f"{col}{r1}", round(float(v[q]), 6) if sol else None, "0.000")
            name(wb, f"{nm}_Q{q}", s, f"{col}{r1}")
        for col, nm, v in (("B", "DL_Actual", dl.capped_loss), ("C", "DL_New", dl.pred_new_loss),
                           ("D", "DL_Cur", dl.pred_current_loss)):
            ans(s, f"{col}{r2}", round(float(v[q]), 6) if sol else None, "0.000")
            name(wb, f"{nm}_Q{q}", s, f"{col}{r2}")
    s["E8"], s["F8"] = "Spread Q5/Q1 (actual)", "=IF(B9=0,\"\",B13/B9)"
    s["F8"].number_format = "0.00"

    s["H7"] = "Actual / expected (new plan), by factor"
    s["H7"].font = BOLD
    hdr(s, 8, 8, ["Age band", "A/E"])
    hdr(s, 8, 11, ["Territory", "A/E"])
    for k, b in enumerate(R.AGE_BANDS):
        s.cell(9 + k, 8, b)
        ans(s, f"I{9 + k}", round(float(ae_a[b]), 6) if sol else None, "0.000")
        name(wb, f"AE_{AGE_TAGS[b]}", s, f"I{9 + k}")
    for k, t in enumerate(R.TERRS):
        s.cell(9 + k, 11, t)
        ans(s, f"L{9 + k}", round(float(ae_t[t]), 6) if sol else None, "0.000")
        name(wb, f"AE_{TERR_TAGS[t]}", s, f"L{9 + k}")

    s["A25"] = "Conclusion for Daniel and Sofia (3-5 sentences): does the new plan beat the current one, and what are the caveats?"
    s["A25"].font = BOLD
    text_cell(wb, s, "A26", "Conclusion", "L", 120, SOL_P2_CONCLUSION if sol else None)
    widths(s, {"A": 24, "B": 12, "C": 12, "D": 13, "E": 20, "H": 11, "I": 9, "K": 11, "L": 9})
    return wb


# ======================================================================
# P3: Excel rater
# ======================================================================
SOL_P3_BOOK = ("Excluded the 396 policies that cancelled in 2026: they won't be on the renewal book in July 2027, "
               "so including them overstates the premium the +6% is measured on (GBP 12.87m vs 13.78m target). "
               "The base rate barely moves either way.")


def build_p3(sol: bool):
    plan = R.rating_plan()
    off = R.official_table()
    bk = R.book_all()
    n = len(bk)
    last = n + 1
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P3: Excel rater for the new plan", [
        "Sheets: Inputs, CurrentPlan, NewPlan (official relativities), Book (2026-written policies), Rater (test policy), Outputs.",
        "1) Rate every Book policy under the CURRENT plan and the NEW plan (helper columns to the right of column H).",
        "2) Solve the new base rate so total new premium = target (Goal Seek, or algebra). Rebalance_Check should be 0.",
        "3) Rate the test policy in Rater; paste the Python figure from starter.py; Tie_Diff should be 0.00.",
        "Save, then:  python check.py pricing B 3",
    ])
    # ---- Inputs
    i = wb.create_sheet("Inputs")
    hdr(i, 1, 1, ["Item", "Value", "Note"])
    i["A2"] = "Target overall change"
    inp(i, "B2", R.TARGET_CHANGE, FMT_PCT)
    name(wb, "Target_Change", i, "B2")
    i["C2"] = "Committee decision, on current-plan premium"
    i["A3"] = "Current base rate"
    ans(i, "B3", "=CurrentPlan!E2" if sol else None, FMT_MONEY2)
    name(wb, "Current_Base", i, "B3")
    i["C3"] = "link it to CurrentPlan, don't type it"
    i["A4"] = "Rebalancing book"
    inp(i, "B4", R.OFFICIAL_BOOK_BASIS if sol else None)
    dv_list(i, "B4", R.BOOK_BASES)
    name(wb, "Book_Basis", i, "B4")
    i["A5"] = "Why (1-2 sentences)"
    text_cell(wb, i, "B5", "Assumption_Book", "F", 70, SOL_P3_BOOK if sol else None)
    i["A7"] = "Test policy"
    i["A7"].font = BOLD
    tp = R.TEST_POLICY
    for k, (lab, key) in enumerate([("Driver age", "driver_age"), ("Territory", "territory"),
                                    ("Vehicle group", "vehicle_group"), ("NCD years", "ncd_years"),
                                    ("Annual mileage", "annual_mileage"), ("Payment frequency", "payment_frequency")]):
        i.cell(8 + k, 1, lab)
        inp(i, f"B{8 + k}", tp[key])
    widths(i, {"A": 24, "B": 18, "C": 40})

    # ---- CurrentPlan
    c = wb.create_sheet("CurrentPlan")
    hdr(c, 1, 1, ["factor", "level", "low", "high", "value"])
    for r, row in enumerate(plan.itertuples(index=False), start=2):
        c.cell(r, 1, row.factor)
        c.cell(r, 2, str(row.level))
        if row.factor in ("AGE_BAND", "VEHICLE_GROUP"):
            c.cell(r, 3, int(row.low))
            c.cell(r, 4, int(row.high))
        inp(c, f"E{r}", float(row.value), FMT_FACTOR if row.factor != "BASE" else FMT_MONEY2)
    c["G1"] = "Rows: BASE 2, AGE_BAND 3-7, TERRITORY 8-12, VEHICLE_GROUP 13-17"
    widths(c, {"A": 16, "B": 10})

    # ---- NewPlan
    p = wb.create_sheet("NewPlan")
    hdr(p, 1, 1, ["factor", "level", "low", "high", "relativity"])
    rows = {}
    for r, row in enumerate(off.itertuples(index=False), start=2):
        p.cell(r, 1, row.factor)
        p.cell(r, 2, str(row.level))
        if row.low != "":
            p.cell(r, 3, int(row.low))
            p.cell(r, 4, int(row.high))
        inp(p, f"E{r}", float(row.relativity), "0.000")
        rows.setdefault(row.factor, []).append(r)
    blocks = {f: (min(v), max(v)) for f, v in rows.items()}
    p["G1"] = "Rows: " + ", ".join(f"{f} {a}-{b}" for f, (a, b) in blocks.items())
    p["G2"] = "Banded factors: a value belongs to the row where low <= value <= high (lows are sorted ascending)."
    widths(p, {"A": 20, "B": 13})

    def nrange(f, col):
        a, b = blocks[f]
        return f"NewPlan!${col}${a}:${col}${b}"

    def new_lookup(f, ref, approx):
        return f"INDEX({nrange(f, 'E')},MATCH({ref},{nrange(f, 'C' if approx else 'B')},{1 if approx else 0}))"

    def cur_lookup(f, ref):
        a, b = {"AGE_BAND": (3, 7), "TERRITORY": (8, 12), "VEHICLE_GROUP": (13, 17)}[f]
        col, mt = {"AGE_BAND": ("C", 1), "TERRITORY": ("B", 0), "VEHICLE_GROUP": ("C", 0)}[f]
        return f"INDEX(CurrentPlan!$E${a}:$E${b},MATCH({ref},CurrentPlan!${col}${a}:${col}${b},{mt}))"

    # ---- Book
    d = wb.create_sheet("Book")
    cols = ["policy_id", "driver_age", "territory", "vehicle_group", "ncd_years", "annual_mileage",
            "payment_frequency", "cancelled"]
    hdr(d, 1, 1, cols)
    for r, row in enumerate(bk.itertuples(index=False), start=2):
        d.cell(r, 1, row.policy_id)
        d.cell(r, 2, int(row.driver_age))
        d.cell(r, 3, row.territory)
        d.cell(r, 4, int(row.vehicle_group))
        d.cell(r, 5, int(row.ncd_years))
        d.cell(r, 6, int(row.annual_mileage))
        d.cell(r, 7, row.payment_frequency)
        d.cell(r, 8, row.cancelled)
    d.freeze_panes = "B2"
    if sol:
        hdr(d, 1, 9, ["in_book", "cur_age", "cur_terr", "cur_vg", "current_premium", "new_age", "new_terr",
                      "new_vg", "new_ncd", "new_mileage", "new_pay", "new_relativity", "new_premium"])
        for r in range(2, last + 1):
            d[f"I{r}"] = f'=IF(OR(Book_Basis="{R.BOOK_BASES[1]}",H{r}="N"),1,0)'
            d[f"J{r}"] = "=" + cur_lookup("AGE_BAND", f"B{r}")
            d[f"K{r}"] = "=" + cur_lookup("TERRITORY", f"C{r}")
            d[f"L{r}"] = "=" + cur_lookup("VEHICLE_GROUP", f"D{r}")
            d[f"M{r}"] = f"=Current_Base*J{r}*K{r}*L{r}"
            d[f"N{r}"] = "=" + new_lookup("AGE_BAND", f"B{r}", True)
            d[f"O{r}"] = "=" + new_lookup("TERRITORY", f"C{r}", False)
            d[f"P{r}"] = "=" + new_lookup("VEHICLE_GROUP", f"D{r}", True)
            d[f"Q{r}"] = "=" + new_lookup("NCD_GROUP", f"E{r}", True)
            d[f"R{r}"] = "=" + new_lookup("MILEAGE_BAND", f"F{r}", True)
            d[f"S{r}"] = "=" + new_lookup("PAYMENT_FREQUENCY", f"G{r}", False)
            d[f"T{r}"] = f"=PRODUCT(N{r}:S{r})"
            d[f"U{r}"] = f"=New_Base*T{r}"
            d[f"M{r}"].number_format = FMT_MONEY2
            d[f"U{r}"].number_format = FMT_MONEY2
    widths(d, {"A": 10, "G": 12, "M": 13, "T": 13, "U": 13})

    # ---- Outputs
    o = wb.create_sheet("Outputs")
    hdr(o, 1, 1, ["Item", "Value", "Note"])
    rng = lambda L: f"Book!${L}$2:${L}${last}"  # noqa: E731
    outs = [("Total current-plan premium (book)", "Total_Current", f"=SUMPRODUCT({rng('I')},{rng('M')})", FMT_MONEY2, ""),
            ("Target total premium", "Target_Premium", "=Total_Current*(1+Target_Change)", FMT_MONEY2, ""),
            ("New base rate", "New_Base", f"=Target_Premium/SUMPRODUCT({rng('I')},{rng('T')})", "#,##0.0000",
             "Goal Seek or algebra"),
            ("Total new-plan premium (book)", "Total_New", f"=SUMPRODUCT({rng('I')},{rng('U')})", FMT_MONEY2, ""),
            ("Rebalance check (should be 0)", "Rebalance_Check", "=ROUND(Total_New-Target_Premium,2)", FMT_MONEY2, "")]
    for k, (lab, nm, f, fm, note) in enumerate(outs):
        r = 2 + k
        o.cell(r, 1, lab)
        ans(o, f"B{r}", f if sol else None, fm)
        name(wb, nm, o, f"B{r}")
        o.cell(r, 3, note)
    o["B6"].fill = CHK_FILL
    widths(o, {"A": 36, "B": 18, "C": 24})

    # ---- Rater
    t = wb.create_sheet("Rater")
    t["A1"] = "Test policy (inputs on Inputs!B8:B13)"
    t["A1"].font = BOLD
    hdr(t, 3, 1, ["Factor", "Value", "Current rel", "New rel"])
    spec = [("Driver age", "Inputs!B8", "AGE_BAND", "AGE_BAND", True),
            ("Territory", "Inputs!B9", "TERRITORY", "TERRITORY", False),
            ("Vehicle group", "Inputs!B10", "VEHICLE_GROUP", "VEHICLE_GROUP", True),
            ("NCD years", "Inputs!B11", None, "NCD_GROUP", True),
            ("Annual mileage", "Inputs!B12", None, "MILEAGE_BAND", True),
            ("Payment frequency", "Inputs!B13", None, "PAYMENT_FREQUENCY", False)]
    for k, (lab, ref, cf, nf, approx) in enumerate(spec):
        r = 4 + k
        t.cell(r, 1, lab)
        t.cell(r, 2, f"={ref}")
        if sol:
            t.cell(r, 3, ("=" + cur_lookup(cf, ref)) if cf else 1)
            t.cell(r, 4, "=" + new_lookup(nf, ref, approx))
        t.cell(r, 3).number_format = "0.000"
        t.cell(r, 4).number_format = "0.000"
    res = [("Current-plan premium", "Test_Current", "=Current_Base*PRODUCT(C4:C9)", FMT_MONEY2),
           ("New-plan premium", "Test_New", "=New_Base*PRODUCT(D4:D9)", FMT_MONEY2),
           ("Change", "Test_Change", "=Test_New/Test_Current-1", FMT_PCT),
           ("Python new-plan premium (paste value)", "Python_Test_New", round(R.rate_one(R.TEST_POLICY), 4), FMT_MONEY2),
           ("Tie-out: Excel - Python (should be 0.00)", "Tie_Diff", "=ROUND(Test_New-Python_Test_New,2)", FMT_MONEY2)]
    for k, (lab, nm, f, fm) in enumerate(res):
        r = 11 + k
        t.cell(r, 1, lab)
        if nm == "Python_Test_New":
            inp(t, f"B{r}", f if sol else None, fm)
        else:
            ans(t, f"B{r}", f if sol else None, fm)
        name(wb, nm, t, f"B{r}")
    t["B15"].fill = CHK_FILL
    widths(t, {"A": 40, "B": 16, "C": 13, "D": 13})
    return wb


# ======================================================================
# P4: dislocation
# ======================================================================
SOL_P4_FUNDING = ("Cap increases at +25% and floor decreases at -15% for this renewal, then re-solve the base rate "
                  "(Goal Seek) so capped premium still hits the +6% target. Left unfunded, the cap leaves us 2.3% short "
                  "of the committee's number. The floor pays for part of it and the uncapped policies the rest "
                  "(base +4.1%). Capped customers reach the full new rate over the next one or two renewals.")


def build_p4(sol: bool):
    bk = R.book()
    n = len(bk)
    last = n + 1
    base_off = R.rebalanced_base()
    base_final = R.solve_capped_base(R.OFFICIAL_CAP_UP, R.OFFICIAL_CAP_DOWN)
    wb = openpyxl.Workbook()
    rd = wb.active
    rd.title = "README"
    readme(rd, "P4: Dislocation and capping", [
        "Book = the renewal book (2026-written, not cancelled) with current-plan premium and new-plan relativity (from P3).",
        "1) New premium and % change per policy (uncapped, official base rate on Inputs).",
        "2) Summary: distribution, buckets, change by age band.",
        "3) Capping: choose Cap_Up / Cap_Down, apply them using Base_Final, decide whether to re-solve Base_Final (Goal Seek).",
        "4) Cap sensitivity: capping cost for caps of 10%..30% (a Data Table is the neat way; see hints).",
        "Save, then:  python check.py pricing B 4",
    ])
    i = wb.create_sheet("Inputs")
    hdr(i, 1, 1, ["Item", "Value", "Note"])
    i["A2"] = "New base rate (official, from P3)"
    inp(i, "B2", round(base_off, 6), "#,##0.0000")
    name(wb, "New_Base_Official", i, "B2")
    i["A3"] = "Target total premium (official)"
    inp(i, "B3", round(R.target_premium(), 2), FMT_MONEY2)
    name(wb, "Target_Premium", i, "B3")
    i["A5"] = "Cap on increases (e.g. 20%)"
    inp(i, "B5", R.OFFICIAL_CAP_UP if sol else None, FMT_PCT)
    name(wb, "Cap_Up", i, "B5")
    i["A6"] = "Floor on decreases (e.g. -15%; -100% = no floor)"
    inp(i, "B6", R.OFFICIAL_CAP_DOWN if sol else None, FMT_PCT)
    name(wb, "Cap_Down", i, "B6")
    i["A7"] = "Base rate used with the cap"
    inp(i, "B7", round(base_final, 4) if sol else None, "#,##0.0000")
    name(wb, "Base_Final", i, "B7")
    i["C7"] = "= New_Base_Official if you don't re-solve; Goal Seek it if you do"
    i["A8"] = "Funding the cap: your decision and why"
    text_cell(wb, i, "B8", "Assumption_Funding", "G", 90, SOL_P4_FUNDING if sol else None)
    widths(i, {"A": 40, "B": 16, "C": 22})

    d = wb.create_sheet("Book")
    hdr(d, 1, 1, ["policy_id", "age_band", "territory", "current_premium", "new_relativity"])
    for r, row in enumerate(bk.itertuples(index=False), start=2):
        d.cell(r, 1, row.policy_id)
        d.cell(r, 2, row.age_band)
        d.cell(r, 3, row.territory)
        d.cell(r, 4, round(float(row.current_premium), 6)).number_format = FMT_MONEY2
        d.cell(r, 5, round(float(row.new_relativity), 9)).number_format = "0.0000"
    d.freeze_panes = "B2"
    if sol:
        hdr(d, 1, 6, ["new_premium", "change", "capped_premium", "hits_cap"])
        for r in range(2, last + 1):
            d[f"F{r}"] = f"=New_Base_Official*E{r}"
            d[f"G{r}"] = f"=F{r}/D{r}-1"
            d[f"H{r}"] = f"=MIN(MAX(Base_Final*E{r},D{r}*(1+Cap_Down)),D{r}*(1+Cap_Up))"
            d[f"I{r}"] = f"=IF(Base_Final*E{r}>D{r}*(1+Cap_Up),1,0)"
            d[f"F{r}"].number_format = FMT_MONEY2
            d[f"G{r}"].number_format = FMT_PCT
            d[f"H{r}"].number_format = FMT_MONEY2
    widths(d, {"A": 10, "D": 15, "E": 14, "F": 13, "H": 15})

    rg = lambda L: f"Book!${L}$2:${L}${last}"  # noqa: E731
    s = wb.create_sheet("Summary")
    s["A1"] = "Dislocation summary (uncapped, official base)"
    s["A1"].font = BOLD
    stats = [("Median change", "Disl_Median", f"=MEDIAN({rg('G')})"),
             ("Share of policies up more than 20%", "Disl_Pct_Over20", f'=COUNTIF({rg("G")},">0.2")/COUNT({rg("G")})'),
             ("Share of policies down more than 10%", "Disl_Pct_Under10", f'=COUNTIF({rg("G")},"<-0.1")/COUNT({rg("G")})'),
             ("Largest increase", "Disl_Max", f"=MAX({rg('G')})")]
    for k, (lab, nm, f) in enumerate(stats):
        s.cell(2 + k, 1, lab)
        ans(s, f"B{2 + k}", f if sol else None, FMT_PCT)
        name(wb, nm, s, f"B{2 + k}")
    s["A7"] = "Distribution (number of policies)"
    s["A7"].font = BOLD
    hdr(s, 8, 1, ["Change", "Lower", "Upper", "Policies"])
    e = R.DISL_EDGES
    bounds = [(None, e[0])] + list(zip(e[:-1], e[1:])) + [(e[-1], None)]
    for k, (lab, (lo, hi)) in enumerate(zip(BUCKET_LABELS, bounds)):
        r = 9 + k
        s.cell(r, 1, lab)
        if lo is not None:
            s.cell(r, 2, lo).number_format = "0%"
        if hi is not None:
            s.cell(r, 3, hi).number_format = "0%"
        if sol:
            crit = []
            if lo is not None:
                crit.append(f'{rg("G")},">="&B{r}')
            if hi is not None:
                crit.append(f'{rg("G")},"<"&C{r}')
            s.cell(r, 4, f"=COUNTIFS({','.join(crit)})")
        ans(s, f"D{r}", None if not sol else s.cell(r, 4).value, "#,##0")
        name(wb, f"Bucket_{k + 1}", s, f"D{r}")
    s["A16"] = "Total (should equal policies in Book)"
    s["D16"] = "=SUM(D9:D15)"
    s["D16"].fill = CHK_FILL

    s["F1"] = "By age band"
    s["F1"].font = BOLD
    hdr(s, 2, 6, ["Age band", "Average change", "Share up > 20%"])
    for k, b in enumerate(R.AGE_BANDS):
        r = 3 + k
        s.cell(r, 6, b)
        ans(s, f"G{r}", f"=SUMIFS({rg('F')},{rg('B')},F{r})/SUMIFS({rg('D')},{rg('B')},F{r})-1" if sol else None, FMT_PCT)
        ans(s, f"H{r}", f'=COUNTIFS({rg("B")},F{r},{rg("G")},">0.2")/COUNTIF({rg("B")},F{r})' if sol else None, FMT_PCT)
        name(wb, f"AvgChange_{AGE_TAGS[b]}", s, f"G{r}")
        name(wb, f"PctOver20_{AGE_TAGS[b]}", s, f"H{r}")

    s["F10"] = "Capping (uses Cap_Up, Cap_Down, Base_Final)"
    s["F10"].font = BOLD
    caps = [("Total capped premium", "Total_Capped", f"=SUM({rg('H')})", FMT_MONEY2),
            ("Policies held at the cap", "N_Capped", f"=SUM({rg('I')})", "#,##0"),
            ("Capped total vs target (0% = on target)", "Shortfall", "=Total_Capped/Target_Premium-1", "0.000%")]
    for k, (lab, nm, f, fm) in enumerate(caps):
        r = 11 + k
        s.cell(r, 6, lab)
        ans(s, f"G{r}", f if sol else None, fm)
        name(wb, nm, s, f"G{r}")

    s["F16"] = "Cap sensitivity: premium given up, % of target (official base, no floor, no re-solve)"
    s["F16"].font = BOLD
    hdr(s, 17, 6, ["Cap on increases", "Capping cost"])
    for k, cp in enumerate(R.CAP_SENS):
        r = 18 + k
        s.cell(r, 6, cp).number_format = "0%"
        f = (f"=SUMPRODUCT(({rg('F')}>{rg('D')}*(1+F{r}))*({rg('F')}-{rg('D')}*(1+F{r})))/Target_Premium")
        ans(s, f"G{r}", f if sol else None, "0.00%")
        name(wb, f"CapSens_{int(round(cp * 100))}", s, f"G{r}")
    widths(s, {"A": 36, "B": 10, "C": 10, "D": 10, "F": 40, "G": 16, "H": 16})
    return wb


BUILDERS = {1: build_p1, 2: build_p2, 3: build_p3, 4: build_p4}


def main():
    starters = "--starters" in sys.argv
    only = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(BUILDERS)
    write_inputs()
    for n in only:
        if n not in BUILDERS:
            continue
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
