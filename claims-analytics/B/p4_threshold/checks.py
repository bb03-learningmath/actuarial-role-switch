"""Checks for claims-analytics/B problem 4 (run via: python check.py claims B 4)."""
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from checklib import UNCACHED_HINT, NamedCells, Report, load_module, near, num

KEYS = ["referrals", "frauds_referred", "fraud_caught", "hit_rate", "invest_cost", "savings", "delay_cost",
        "net_savings", "referrals_per_year", "net_savings_per_year"]
TOL = {"hit_rate": 0.0005, "referrals": 0.01, "frauds_referred": 0.01, "fraud_caught": 0.01,
       "referrals_per_year": 0.01}

KEY_HINTS = {
    "referrals": "COUNTIFS on the score column with \">=\"&threshold.",
    "frauds_referred": "Same COUNTIFS plus confirmed_fraud = 1.",
    "fraud_caught": "Frauds referred x investigation success rate (the SIU doesn't confirm every fraud it sees).",
    "hit_rate": "Frauds referred / referrals (0 if nothing is referred: IFERROR).",
    "invest_cost": "Every referral costs an investigation, fraud or not.",
    "savings": "Fraud CAUGHT (not referred) x average saving per confirmed fraud.",
    "delay_cost": "Honest referrals (referrals - frauds referred) x delay cost, only when include_delay_cost = Yes.",
    "net_savings": "Savings - investigation cost - delay cost.",
    "referrals_per_year": "Test period is two years: divide by years_in_test.",
    "net_savings_per_year": "Net savings / years_in_test.",
}


def _col(ws, header):
    for c in ws[1]:
        if str(c.value or "").strip().lower() == header:
            return [ws.cell(r, c.column).value for r in range(2, ws.max_row + 1)]
    return None


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p4_ref")
    xlsx = pdir / "solutions" / "threshold_solution.xlsx" if solutions else pdir / "starter.xlsx"
    rep = Report(f"claims B 4 - Threshold calculator   [{'SOLUTIONS' if solutions else 'your work'}]")
    scores, a = ref.load_scores(), ref.load_assumptions()

    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p4 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)

    rep.section("Inputs")
    model = str(nc.get("model_choice") or "").strip().upper()
    rep.check(model in ("GBM", "LR"), f"model_choice = '{model}'", "Pick GBM or LR from the dropdown.")
    model = model if model in ("GBM", "LR") else "GBM"
    thr = num(nc.get("threshold"))
    rep.check(thr is not None and 0 < thr < 1, f"threshold = {nc.get('threshold')}", "A score between 0 and 1.")
    thr = thr if thr is not None else 0.10
    inc = str(nc.get("include_delay_cost") or "").strip().capitalize()
    rep.check(inc in ("Yes", "No"), f"include_delay_cost = '{inc}'",
              "Yes or No: the brief's ambiguity. Decide whether an honest customer's delay is a cost to the business.")
    inc = inc if inc in ("Yes", "No") else "No"

    rep.section("Data sheet: per-claim columns")
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb["Data"] if "Data" in wb.sheetnames else None
    if ws is None:
        rep.check(False, "Data sheet present", "Keep the Data sheet from the starter.")
        return rep.summary()
    exp_manual = ref.manual_flag(scores).to_numpy()
    man = _col(ws, "manual_referral")
    if man is None or all(v is None for v in man):
        rep.check(False, "manual_referral filled",
                  "Column K: 1 if ANY of R1-R4 fires, else 0, for every row. If you already filled it, save in "
                  "Excel (Ctrl+S) so the values are cached.")
    else:
        got = np.array([num(v) if num(v) is not None else -1 for v in man[:len(scores)]])
        bad = int((got != exp_manual).sum())
        hint = ""
        if bad:
            ids = scores["claim_id"].to_numpy()[got != exp_manual][:5]
            hint = (f"{bad} rows differ (e.g. {', '.join(ids)}). Check each rule's direction against the Rules sheet: "
                    ">= 2 prior claims, <= 30 days since inception, > 60 days late, and R4 applies to OD only. "
                    "Use OR(...) across the four rules and the named thresholds r1_threshold..r4_threshold.")
            if (got == -1).sum() == bad:
                hint = UNCACHED_HINT
        rep.check(bad == 0, f"manual_referral matches the client's rules ({int((got == 1).sum())} referred)", hint)
    sc = _col(ws, "score")
    exp_sc = scores[ref.score_col(model)].to_numpy()
    if sc is None or all(v is None for v in sc):
        rep.check(False, "score column filled", "Column L: the chosen model's score, =IF(model_choice=\"GBM\", J2, I2).")
    else:
        got = np.array([num(v) if num(v) is not None else np.nan for v in sc[:len(scores)]])
        good = np.allclose(got, exp_sc, atol=1e-9, equal_nan=False)
        rep.check(good, f"score column follows model_choice ({model})",
                  "Column L should switch between lr_score and gbm_score with model_choice."
                  if not np.isnan(got).any() else UNCACHED_HINT)

    rep.section("Calculator outputs (recomputed with your inputs)")
    em = ref.model_economics(scores, a, model, thr, inc)
    ee = ref.manual_economics(scores, a, inc)
    for side, exp in (("model", em), ("manual", ee)):
        failed = False
        for k in KEYS:
            nm = f"{side}_{k}"
            got = nc.get(nm)
            tol = TOL.get(k, max(0.5, abs(exp[k]) * 0.001))
            hint = UNCACHED_HINT if nm in nc.uncached else "Blank." if got is None else KEY_HINTS[k]
            if side == "manual" and k in ("referrals", "frauds_referred"):
                hint = "COUNTIFS on manual_referral = 1 (plus confirmed_fraud = 1 for frauds). Check column K first."
            if failed and got is not None:
                hint = "May just follow from a FAIL above in this column: fix that first. Otherwise: " + hint
            if k == "delay_cost" and got is not None and inc == "No" and num(got) not in (None, 0):
                hint = "include_delay_cost is No, so this should be 0."
            if k == "savings" and near(got, exp["frauds_referred"] * a["avg_saving_per_confirmed_fraud"], 1):
                hint = "You valued every REFERRED fraud. Only the share the SIU confirms is saved: x success rate."
            failed |= not rep.check(near(got, exp[k], tol), f"{nm} = {got}", hint)
    be = ref.breakeven_hit_rate(a, inc)
    rep.check(near(nc.get("breakeven_hit_rate"), be, 0.0005), f"breakeven_hit_rate = {nc.get('breakeven_hit_rate')}",
              "A referral pays when hit x success x saving >= cost (+ (1 - hit) x delay cost if switched on). "
              "Solve for the hit rate.")

    rep.section("Threshold sweep")
    ths = nc.get("sweep_thresholds", as_list=True) or []
    ths = [num(t) for t in ths]
    if any(t is None for t in ths) or not ths:
        rep.check(False, "sweep_thresholds present", "Keep the threshold list in the sweep table.")
    else:
        es = ref.sweep(scores, a, model, inc, thresholds=ths)
        for nm, col in (("sweep_referrals", "referrals"), ("sweep_net", "net_savings")):
            got = nc.get(nm, as_list=True) or []
            bad = [f"{t:.2f}" for t, g, e in zip(ths, got, es[col]) if not near(g, e, max(0.5, abs(e) * 0.001))]
            rep.check(len(got) == len(ths) and not bad, f"{nm} ({len(ths)} thresholds)",
                      UNCACHED_HINT if nm in nc.uncached else
                      f"Wrong at thresholds {bad[:6]}. Each row should equal the calculator's {col} with that "
                      "threshold, for the chosen model and delay switch. A Data Table does this for you (hints).")

    rep.section("Recommendation")
    rt = num(nc.get("recommended_threshold"))
    if rep.check(rt is not None and 0 < rt < 1, f"recommended_threshold = {nc.get('recommended_threshold')}",
                 "Your recommended score cut-off."):
        er = ref.model_economics(scores, a, model, rt, inc)
        best = ref.sweep(scores, a, model, inc)["net_savings"].max()
        rep.check(er["net_savings"] > 0, "recommended threshold makes money on the test period",
                  "At that threshold the referrals cost more than they save. Look at your sweep.")
        rep.check(er["referrals_per_year"] <= a["siu_capacity_referrals_per_year"],
                  "recommended threshold fits SIU capacity",
                  "It needs more referrals a year than the SIU can investigate. Either raise the threshold or say "
                  "how capacity will be found.")
        if er["net_savings"] < 0.75 * best:
            rep.info("Your threshold earns well below the sweep's best. Fine if deliberate (capacity, customer "
                     "impact): say why in threshold_reason.")
    tr = str(nc.get("threshold_reason") or "")
    rep.check(len(tr) > 80, "threshold_reason written",
              "2-3 sentences: the net savings, referrals a year, hit rate vs break-even, and how sure you are.")
    cc = str(nc.get("capacity_comment") or "")
    rep.check(len(cc) > 60 and ("capacity" in cc.lower() or "120" in cc), "capacity_comment compares with SIU capacity",
              "How many referrals a year do the manual rules and your threshold need, against the SIU's capacity?")
    return rep.summary()
