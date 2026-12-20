"""
MAINTAINER SCRIPT - builds every starter.xlsx and solution workbook for claims-analytics/B.
(Students don't need this. It needs LibreOffice to cache formula values in the solutions.)

Order of the full rebuild (repo root):
    python data/harbourline/generate_fraud_referral.py
    python claims-analytics/B/shared/build_features.py
    python claims-analytics/B/shared/build_scores.py
    python claims-analytics/B/p3_boosting/solutions/solution.py      (importance chart)
    python claims-analytics/B/_build/build_workbooks.py             (add --starters to overwrite starters)
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

B = Path(__file__).resolve().parents[1]
REPO = B.parents[1]
SHARED = B / "shared"
DATA = REPO / "data" / "harbourline"

HEAD_FILL = PatternFill("solid", fgColor="1F3864")
HEAD_FONT = Font(bold=True, color="FFFFFF")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")   # yellow = you fill this in
TITLE_FONT = Font(bold=True, size=14, color="1F3864")
BOLD = Font(bold=True)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p1 = load_mod(B / "p1_features" / "solutions" / "solution.py", "p1_sol")
p2 = load_mod(B / "p2_logistic" / "solutions" / "solution.py", "p2_sol")
p3 = load_mod(B / "p3_boosting" / "solutions" / "solution.py", "p3_sol")
p4 = load_mod(B / "p4_threshold" / "solutions" / "solution.py", "p4_sol")


# ---------------------------------------------------------------- helpers
def write_df(ws, df, widths=None, start_row=1):
    for j, col in enumerate(df.columns, start=1):
        c = ws.cell(start_row, j, col)
        c.fill, c.font = HEAD_FILL, HEAD_FONT
    for i, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for j, v in enumerate(row, start=1):
            if isinstance(v, float) and pd.isna(v):
                v = None
            elif hasattr(v, "item"):
                v = v.item()
            ws.cell(i, j, v)
    for j, col in enumerate(df.columns, start=1):
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(col, max(11, len(str(col)) + 2))
    ws.freeze_panes = ws.cell(start_row + 1, 1)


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


def inp(ws, cell, value=None, fmt=None, wrap=False):
    ws[cell] = value
    ws[cell].fill = INPUT_FILL
    ws[cell].border = BOX
    if fmt:
        ws[cell].number_format = fmt
    if wrap:
        ws[cell].alignment = WRAP


def answer_rows(wb, ws, rows, solution, start=3, col_w=(52, 18)):
    """rows: (name, label, solution_value, fmt, kind) ; kind in num/text/long/head/blank."""
    ws.column_dimensions["A"].width = col_w[0]
    ws.column_dimensions["B"].width = col_w[1]
    r = start
    pos = {}
    for nm, text, val, fmt, kind in rows:
        if kind == "head":
            label(ws, f"A{r}", text, True)
            ws[f"A{r}"].font = Font(bold=True, color="1F3864", size=12)
        elif kind == "blank":
            pass
        else:
            label(ws, f"A{r}", text)
            ws[f"A{r}"].alignment = WRAP
            inp(ws, f"B{r}", val if solution else None, fmt, wrap=(kind == "long"))
            if kind == "long":
                ws.merge_cells(f"B{r}:H{r}")
                ws.row_dimensions[r].height = 60
            name(wb, nm, f"{ws.title}!$B${r}")
            pos[nm] = f"B{r}"
        r += 1
    return pos


def add_list(wb, ws_name, cell_range, values, target_ws, target_cell):
    lists = wb["Lists"] if "Lists" in wb.sheetnames else wb.create_sheet("Lists")
    col = lists.max_column + 1 if lists["A1"].value is not None else 1
    for i, v in enumerate(values, start=1):
        lists.cell(i, col, v)
    letter = get_column_letter(col)
    dv = DataValidation(type="list", formula1=f"=Lists!${letter}$1:${letter}${len(values)}", allow_blank=True)
    target_ws.add_data_validation(dv)
    dv.add(target_cell)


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


DECISIONS = ["Used", "Used to derive", "Target", "Excluded - leakage", "Excluded - fairness", "Excluded - other"]


# ---------------------------------------------------------------- P1
def build_p1(solution):
    claims = p1.load()
    pop = p1.modelling_population(claims, include_cat=False)
    feats = p1.add_features(pop, claims)
    y = feats["confirmed_fraud"]
    early = feats["early_tenure"] == 1
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P1 - Fraud features: FeatureLog and Answers",
        "FeatureLog: one row per raw column (track A's claims_clean.csv + fnol_estimate). Choose a decision from the",
        "dropdown and write a one-line reason. 'Excluded - leakage' = not known when the claim is reported, or shaped",
        "by the investigation itself. 'Excluded - fairness' = a protected characteristic or a proxy for one.",
        "Answers: fill from your starter.py output (typing the numbers is fine; formulas are fine too).",
        "population_basis must match INCLUDE_CAT in starter.py.",
        "Save in Excel (Ctrl+S), close, then from the repo root: python check.py claims B 1",
    ])
    ws = wb.create_sheet("FeatureLog")
    log = pd.DataFrame(p1.FEATURE_LOG, columns=["column", "decision", "reason"])
    if not solution:
        log["decision"], log["reason"] = None, None
    write_df(ws, log, widths={"column": 24, "decision": 22, "reason": 100})
    for r in range(2, len(log) + 2):
        for c in ("B", "C"):
            ws[f"{c}{r}"].fill = INPUT_FILL
            ws[f"{c}{r}"].border = BOX
    wb.create_sheet("Lists")
    lists = wb["Lists"]
    for i, d in enumerate(DECISIONS, start=1):
        lists.cell(i, 1, d)
    dv = DataValidation(type="list", formula1=f"=Lists!$A$1:$A${len(DECISIONS)}", allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"B2:B{len(log) + 1}")

    ws = wb.create_sheet("Answers")
    ws["A1"] = "P1 Answers"
    ws["A1"].font = TITLE_FONT
    rows = [
        (None, "Population", None, None, "head"),
        ("population_basis", "population_basis: exclude cat / include cat (the brief's ambiguity)",
         p1.POPULATION_BASIS, None, "text"),
        ("population_reason", "Why (one or two sentences)",
         "Cat claims are handled through the surge process and none has ever been confirmed fraud, so keeping them "
         "would only teach the model 'hail is honest' and inflate AUC. The model scores non-cat claims.", None, "long"),
        ("n_model_rows", "Rows in your modelling population", len(feats), "#,##0", "num"),
        ("n_fraud", "Confirmed frauds in it", int(y.sum()), "#,##0", "num"),
        ("fraud_rate", "Fraud rate", float(y.mean()), "0.00%", "num"),
        ("n_open_excluded", "Open claims excluded", int((claims["status"] == "Open").sum()), "#,##0", "num"),
        ("n_cat_excluded", "Closed cat-event claims excluded (0 if you included them)",
         int(((claims["status"] == "Closed") & claims["cat_event_id"].notna()).sum()), "#,##0", "num"),
        (None, "", None, None, "blank"),
        (None, "One sanity check on a feature", None, None, "head"),
        ("fraud_rate_early", "Fraud rate where early_tenure = 1", float(y[early].mean()), "0.00%", "num"),
        ("fraud_rate_not_early", "Fraud rate where early_tenure = 0", float(y[~early].mean()), "0.00%", "num"),
        ("garage_leak_note", "Why is garage_claims_train counted on 2019-2023 claims only?",
         "The test period is 2024-25. Counting those claims into a garage feature puts information from the "
         "future (and from the test set) into training, so test performance would be overstated.", None, "long"),
    ]
    pos = answer_rows(wb, ws, rows, solution)
    add_list(wb, "Answers", None, ["exclude cat", "include cat"], ws, pos["population_basis"])
    wb.active = wb.sheetnames.index("FeatureLog")
    return wb


# ---------------------------------------------------------------- P2
def cm_grid(wb, ws, top, prefix, vals, solution, title):
    label(ws, f"D{top}", title, True)
    label(ws, f"E{top + 1}", "Predicted fraud", True)
    label(ws, f"F{top + 1}", "Predicted honest", True)
    label(ws, f"D{top + 2}", "Actual fraud", True)
    label(ws, f"D{top + 3}", "Actual honest", True)
    for cell, key in ((f"E{top + 2}", "tp"), (f"F{top + 2}", "fn"), (f"E{top + 3}", "fp"), (f"F{top + 3}", "tn")):
        inp(ws, cell, vals[f"{key}_{prefix}"] if solution else None, "#,##0")
        name(wb, f"{key}_{prefix}", f"Answers!${cell[0]}${cell[1:]}")


def build_p2(solution):
    a = p2.answers()
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P2 - Logistic regression baseline: Answers",
        "Run starter.py, then copy its printed results into the yellow cells (typing numbers is fine).",
        "cm_threshold is your choice (the brief's ambiguity) and must equal CM_THRESHOLD in starter.py.",
        "Save in Excel (Ctrl+S), close, then from the repo root: python check.py claims B 2",
    ])
    ws = wb.create_sheet("Answers")
    ws["A1"] = "P2 Answers (test set = claims reported 2024-25)"
    ws["A1"].font = TITLE_FONT
    rows = [
        (None, "Split and ranking", None, None, "head"),
        ("n_train", "Training claims", a["n_train"], "#,##0", "num"),
        ("n_test", "Test claims", a["n_test"], "#,##0", "num"),
        ("n_fraud_test", "Confirmed frauds in test", a["n_fraud_test"], "#,##0", "num"),
        ("auc_lr", "Test AUC", a["auc_lr"], "0.000", "num"),
        (None, "", None, None, "blank"),
        (None, "At the default threshold 0.5", None, None, "head"),
        ("accuracy_50", "Accuracy at 0.5", a["accuracy_50"], "0.00%", "num"),
        ("recall_50", "Recall at 0.5", a["recall_50"], "0.00%", "num"),
        ("accuracy_all_honest", "Accuracy of 'call every claim honest'", a["accuracy_all_honest"], "0.00%", "num"),
        (None, "", None, None, "blank"),
        (None, "At your threshold", None, None, "head"),
        ("cm_threshold", "cm_threshold (your choice)", a["cm_threshold"], "0.000", "num"),
        ("precision_t", "Precision", a["precision_t"], "0.00%", "num"),
        ("recall_t", "Recall", a["recall_t"], "0.00%", "num"),
        ("accuracy_t", "Accuracy", a["accuracy_t"], "0.00%", "num"),
        (None, "", None, None, "blank"),
        ("why_accuracy", "Why is accuracy misleading here? (for Daniel, 2-3 sentences)",
         "Only 2.3% of test claims are fraud, so a model that calls every claim honest is 97.7% accurate and catches "
         "nothing - which is exactly what the logistic model does at 0.5. What matters is how many frauds we catch "
         "(recall) and how many referrals turn out to be fraud (precision), at a threshold we choose.", None, "long"),
        ("threshold_reason", "Why that threshold?",
         "0.05 is about twice the base rate: it refers ~14% of claims and catches ~46% of frauds at ~8% precision. "
         "It is a placeholder until P4 sets the threshold on cost and capacity.", None, "long"),
    ]
    answer_rows(wb, ws, rows, solution)
    cm_grid(wb, ws, 3, "50", a, solution, "Confusion matrix at 0.5")
    cm_grid(wb, ws, 15, "t", a, solution, "Confusion matrix at cm_threshold")
    for c in "DEF":
        ws.column_dimensions[c].width = 17
    wb.active = wb.sheetnames.index("Answers")
    return wb


# ---------------------------------------------------------------- P3
def build_p3(solution):
    ans, lt_lr, lt_gb, imp = p3.answers()
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P3 - Gradient boosting vs logistic: Answers",
        "starter.py writes the Lift_LR, Lift_GBM and Importance sheets into this workbook (it overwrites those three",
        "sheets each run and keeps Answers). Then fill the yellow cells.",
        "importance_method must match IMPORTANCE_METHOD in starter.py.",
        "Save in Excel (Ctrl+S), close, then from the repo root: python check.py claims B 3",
    ])
    ws = wb.create_sheet("Answers")
    ws["A1"] = "P3 Answers (test set = claims reported 2024-25)"
    ws["A1"].font = TITLE_FONT
    rows = [
        (None, "Model comparison", None, None, "head"),
        ("auc_lr", "AUC - logistic", ans["auc_lr"], "0.000", "num"),
        ("auc_gbm", "AUC - gradient boosting", ans["auc_gbm"], "0.000", "num"),
        ("top_decile_lr", "Top-decile capture - logistic", ans["top_decile_lr"], "0.0%", "num"),
        ("top_decile_gbm", "Top-decile capture - gradient boosting", ans["top_decile_gbm"], "0.0%", "num"),
        ("lift_d1_lr", "Decile 1 lift - logistic", ans["lift_d1_lr"], "0.00", "num"),
        ("lift_d1_gbm", "Decile 1 lift - gradient boosting", ans["lift_d1_gbm"], "0.00", "num"),
        (None, "", None, None, "blank"),
        (None, "What drives it", None, None, "head"),
        ("importance_method", "importance_method: permutation / builtin (the brief's ambiguity)",
         ans["importance_method"], None, "text"),
        ("top_feature", "Most important feature", ans["top_feature"], None, "text"),
        ("garage_comment", "What does the top feature tell you, and what worries you about it?",
         "The model mostly recognises two garages (G014, G027) by their claim volume - a real network signal the "
         "logistic model cannot use because the effect is not monotonic in volume. Worry: every customer of those "
         "garages gets a high score, honest or not, and the feature is really an identity code that will break if "
         "volumes change or the garages are removed from the panel.", None, "long"),
        (None, "", None, None, "blank"),
        (None, "Recommendation", None, None, "head"),
        ("recommended_model", "recommended_model: LR / GBM", "GBM", None, "text"),
        ("recommendation_reason", "Why (2-3 sentences)",
         "GBM captures 68% of test frauds in its top 10% against 37% for logistic (AUC 0.88 vs 0.76), on the same "
         "features. That gap is worth the extra explanation effort, provided each referral comes with its top "
         "reasons and the garage effect is reviewed with the SIU. Caveat: 41 test frauds, so the numbers are noisy.",
         None, "long"),
    ]
    pos = answer_rows(wb, ws, rows, solution)
    add_list(wb, "Answers", None, ["permutation", "builtin"], ws, pos["importance_method"])
    add_list(wb, "Answers", None, ["LR", "GBM"], ws, pos["recommended_model"])
    if solution:
        write_df(wb.create_sheet("Lift_LR"), lt_lr)
        write_df(wb.create_sheet("Lift_GBM"), lt_gb)
        write_df(wb.create_sheet("Importance"), imp, widths={"feature": 24})
    wb.active = wb.sheetnames.index("Answers")
    return wb


# ---------------------------------------------------------------- P4
P4_ASSUMPTIONS = [
    ("cost_per_referral", "investigation_cost_per_referral", "£#,##0"),
    ("saving_per_fraud", "avg_saving_per_confirmed_fraud", "£#,##0"),
    ("success_rate", "investigation_success_rate", "0%"),
    ("siu_capacity", "siu_capacity_referrals_per_year", "#,##0"),
    ("extra_days", "extra_days_to_settle_honest_referral", "#,##0"),
    ("delay_cost", "honest_delay_cost_per_referral", "£#,##0"),
]
P4_OUT = [
    ("referrals", "Referrals (test period)", "#,##0"),
    ("frauds_referred", "Confirmed frauds among referrals", "#,##0"),
    ("fraud_caught", "Fraud caught (x success rate)", "#,##0.0"),
    ("hit_rate", "Hit rate (frauds referred / referrals)", "0.0%"),
    ("invest_cost", "Investigation cost", "£#,##0"),
    ("savings", "Savings from fraud caught", "£#,##0"),
    ("delay_cost", "Honest-customer delay cost (if switched on)", "£#,##0"),
    ("net_savings", "Net savings (test period)", "£#,##0"),
    ("referrals_per_year", "Referrals per year", "#,##0"),
    ("net_savings_per_year", "Net savings per year", "£#,##0"),
]


def build_p4(solution):
    scores = p4.load_scores()
    a = p4.load_assumptions()
    rules = p4.load_rules()
    raw_a = pd.read_csv(DATA / "fraud_referral_assumptions.csv")
    n = len(scores)
    wb = openpyxl.Workbook()
    readme_sheet(wb, [
        "P4 - Referral threshold calculator",
        "Data: the 2024-25 test claims with both models' scores (lr_score, gbm_score) and the fields the client's rules use.",
        "1. Data!K (manual_referral): 1 if ANY of the client's rules R1-R4 fires (Rules sheet), else 0. Use the named",
        "   rule thresholds, not typed numbers.",
        "2. Data!L (score): the score of the model chosen in model_choice.",
        "3. Calculator: fill every yellow output with a formula driven by model_choice, threshold and include_delay_cost.",
        "   A claim is referred if score >= threshold.",
        "4. Sweep: net savings for each threshold in the list (a Data Table is the neat way - see hints - but plain",
        "   formulas are fine).",
        "Save in Excel (Ctrl+S), close, then from the repo root: python check.py claims B 4",
    ])
    # --- Data
    ws = wb.create_sheet("Data")
    d = scores.copy()
    d["manual_referral"] = None
    d["score"] = None
    write_df(ws, d, widths={"claim_id": 11, "report_date": 12})
    for c in ("K1", "L1"):
        ws[c].fill = INPUT_FILL
        ws[c].font = BOLD
    if solution:
        for r in range(2, n + 2):
            ws[f"K{r}"] = (f'=IF(OR(D{r}>=r1_threshold,E{r}<=r2_threshold,F{r}>r3_threshold,'
                           f'AND(C{r}="OD",G{r}>r4_threshold)),1,0)')
            ws[f"L{r}"] = f'=IF(model_choice="GBM",J{r},I{r})'
    last = n + 1
    # --- Rules
    ws = wb.create_sheet("Rules")
    write_df(ws, rules, widths={"description": 52})
    for i, rid in enumerate(["R1", "R2", "R3", "R4"], start=2):
        name(wb, f"{rid.lower()}_threshold", f"Rules!$E${i}")
    # --- Assumptions
    ws = wb.create_sheet("Assumptions")
    write_df(ws, raw_a, widths={"item": 38, "basis": 110})
    for i, (nm, item, fmt) in enumerate(P4_ASSUMPTIONS):
        r = int(raw_a.index[raw_a["item"] == item][0]) + 2
        ws[f"B{r}"].number_format = fmt
        name(wb, nm, f"Assumptions!$B${r}")
    r = len(raw_a) + 3
    label(ws, f"A{r}", "years_in_test (claims reported 2024-01-01 to 2025-12-31)", True)
    ws[f"B{r}"] = p4.YEARS_IN_TEST
    name(wb, "years_in_test", f"Assumptions!$B${r}")

    # --- Calculator
    ws = wb.create_sheet("Calculator")
    ws["A1"] = "Fraud referral calculator - Harbourline Motor (test period 2024-25)"
    ws["A1"].font = TITLE_FONT
    ws.column_dimensions["A"].width = 46
    for c in "BCDEFG":
        ws.column_dimensions[c].width = 16
    label(ws, "A3", "model_choice (GBM / LR)", True)
    inp(ws, "B3", p4.MODEL_CHOICE if solution else "GBM")
    label(ws, "A4", "threshold (refer if score >= threshold)", True)
    inp(ws, "B4", p4.THRESHOLD if solution else 0.10, "0.000")
    label(ws, "A5", "include_delay_cost (Yes / No) - the brief's ambiguity", True)
    inp(ws, "B5", p4.INCLUDE_DELAY_COST if solution else None)
    name(wb, "model_choice", "Calculator!$B$3")
    name(wb, "threshold", "Calculator!$B$4")
    name(wb, "include_delay_cost", "Calculator!$B$5")
    wb.create_sheet("Lists")
    lists = wb["Lists"]
    for i, v in enumerate(["GBM", "LR"], start=1):
        lists.cell(i, 1, v)
    for i, v in enumerate(["Yes", "No"], start=1):
        lists.cell(i, 2, v)
    for f, cell in (("=Lists!$A$1:$A$2", "B3"), ("=Lists!$B$1:$B$2", "B5")):
        dv = DataValidation(type="list", formula1=f, allow_blank=False)
        ws.add_data_validation(dv)
        dv.add(cell)

    label(ws, "B7", "Model", True)
    label(ws, "C7", "Manual rules", True)
    label(ws, "D7", "Model - manual", True)
    inc = 'IF(include_delay_cost="Yes",1,0)'
    sel = 'Data!$L$2:$L${0},">="&threshold'.format(last)
    fr = f"Data!$H$2:$H${last},1"
    man = f"Data!$K$2:$K${last},1"
    mf = {
        "referrals": (f"=COUNTIFS({sel})", f"=COUNTIFS({man})"),
        "frauds_referred": (f"=COUNTIFS({sel},{fr})", f"=COUNTIFS({man},{fr})"),
        "fraud_caught": ("=B9*success_rate", "=C9*success_rate"),
        "hit_rate": ("=IFERROR(B9/B8,0)", "=IFERROR(C9/C8,0)"),
        "invest_cost": ("=B8*cost_per_referral", "=C8*cost_per_referral"),
        "savings": ("=B10*saving_per_fraud", "=C10*saving_per_fraud"),
        "delay_cost": (f"=(B8-B9)*delay_cost*{inc}", f"=(C8-C9)*delay_cost*{inc}"),
        "net_savings": ("=B13-B12-B14", "=C13-C12-C14"),
        "referrals_per_year": ("=B8/years_in_test", "=C8/years_in_test"),
        "net_savings_per_year": ("=B15/years_in_test", "=C15/years_in_test"),
    }
    for i, (key, text, fmt) in enumerate(P4_OUT, start=8):
        label(ws, f"A{i}", text)
        inp(ws, f"B{i}", mf[key][0] if solution else None, fmt)
        inp(ws, f"C{i}", mf[key][1] if solution else None, fmt)
        ws[f"D{i}"] = f"=IF(OR(B{i}=\"\",C{i}=\"\"),\"\",B{i}-C{i})"
        ws[f"D{i}"].number_format = fmt
        name(wb, f"model_{key}", f"Calculator!$B${i}")
        name(wb, f"manual_{key}", f"Calculator!$C${i}")
    label(ws, "A19", "SIU capacity (referrals per year)")
    ws["B19"] = "=siu_capacity"
    label(ws, "A20", "Break-even hit rate (a referral pays for itself above this)")
    inp(ws, "B20", f"=(cost_per_referral+delay_cost*{inc})/(saving_per_fraud*success_rate+delay_cost*{inc})"
        if solution else None, "0.0%")
    name(wb, "breakeven_hit_rate", "Calculator!$B$20")

    # sweep
    top = 23
    label(ws, f"A{top - 1}", "Threshold sweep for the chosen model (respects include_delay_cost)", True)
    for j, h in enumerate(["threshold", "referrals", "frauds_referred", "net_savings"]):
        c = ws.cell(top, 1 + j, h)
        c.fill, c.font = HEAD_FILL, HEAD_FONT
    th = p4.SWEEP_THRESHOLDS
    for k, t in enumerate(th):
        r = top + 1 + k
        ws[f"A{r}"] = t
        ws[f"A{r}"].number_format = "0.00"
        rf = f'COUNTIFS(Data!$L$2:$L${last},">="&A{r})'
        ff = f'COUNTIFS(Data!$L$2:$L${last},">="&A{r},Data!$H$2:$H${last},1)'
        inp(ws, f"B{r}", f"={rf}" if solution else None, "#,##0")
        inp(ws, f"C{r}", f"={ff}" if solution else None, "#,##0")
        inp(ws, f"D{r}", (f"=C{r}*success_rate*saving_per_fraud-B{r}*cost_per_referral"
                          f"-(B{r}-C{r})*delay_cost*{inc}") if solution else None, "£#,##0")
    r0, r1 = top + 1, top + len(th)
    name(wb, "sweep_thresholds", f"Calculator!$A${r0}:$A${r1}")
    name(wb, "sweep_referrals", f"Calculator!$B${r0}:$B${r1}")
    name(wb, "sweep_net", f"Calculator!$D${r0}:$D${r1}")

    r = r1 + 2
    label(ws, f"A{r}", "Your recommendation", True)
    ws[f"A{r}"].font = Font(bold=True, color="1F3864", size=12)
    label(ws, f"A{r + 1}", "recommended_threshold")
    inp(ws, f"B{r + 1}", p4.THRESHOLD if solution else None, "0.000")
    name(wb, "recommended_threshold", f"Calculator!$B${r + 1}")
    texts = [
        ("threshold_reason", "Why that threshold (2-3 sentences)",
         "0.08 maximises net savings on the test period (about £57k over two years with the delay cost on), refers "
         "~63 claims a year at a ~21% hit rate, twice the break-even. The curve is flat from 0.06 to 0.15, so the "
         "exact cut matters less than staying in that band; it was chosen on the test set, so expect a little less live."),
        ("capacity_comment", "SIU capacity: how do the model and the manual rules compare?",
         "The manual rules refer ~179 claims a year against capacity of 120, at a 6.7% hit rate (below break-even), "
         "so the SIU is overloaded and loses money on the average referral. The model at 0.08 needs ~63 a year, "
         "freeing roughly half the team's time."),
    ]
    for i, (nm, text, val) in enumerate(texts, start=r + 2):
        label(ws, f"A{i}", text)
        ws[f"A{i}"].alignment = WRAP
        inp(ws, f"B{i}", val if solution else None, wrap=True)
        ws.merge_cells(f"B{i}:G{i}")
        ws.row_dimensions[i].height = 75
        name(wb, nm, f"Calculator!$B${i}")
    wb.active = wb.sheetnames.index("Calculator")
    return wb


TARGETS = {
    1: ("p1_features", "solution.xlsx", build_p1),
    2: ("p2_logistic", "solution.xlsx", build_p2),
    3: ("p3_boosting", "solution.xlsx", build_p3),
    4: ("p4_threshold", "threshold_solution.xlsx", build_p4),
}


def main():
    starters = "--starters" in sys.argv
    for n, (folder, sol_name, fn) in TARGETS.items():
        pdir = B / folder
        out = pdir / "solutions" / sol_name
        fn(True).save(out)
        recalc(out)
        print(f"P{n}: wrote {out.relative_to(REPO)}")
        if starters:
            st = pdir / "starter.xlsx"
            fn(False).save(st)
            print(f"P{n}: wrote {st.relative_to(REPO)}")


if __name__ == "__main__":
    main()
