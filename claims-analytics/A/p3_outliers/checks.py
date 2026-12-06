"""Checks for claims-analytics/A problem 3 (run via: python check.py claims A 3)."""
from pathlib import Path

import numpy as np
import pandas as pd

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module

JUDGEMENTS = {"genuine concern", "explained", "data issue"}


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p3_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "outliers_solution.xlsx" if solutions else pdir / "starter.xlsx"
    rep = Report(f"claims A 3 - Outliers   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p3_student")
    claims = ref.load()

    rep.section("Rules on toy data")
    toy = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 100, np.nan])
    ok, b = call(rep, "iqr_bounds", mod.iqr_bounds, toy.copy())
    if ok:
        eb = ref.iqr_bounds(toy)
        rep.check(close(b[0], eb[0]) and close(b[1], eb[1]), f"iqr_bounds -> ({b[0]}, {b[1]})",
                  f"Expected ({eb[0]}, {eb[1]}). Use s.quantile(0.25) / s.quantile(0.75) (pandas' default "
                  "interpolation, same as Excel's QUARTILE.INC).")
    ok, f = call(rep, "iqr_flags", mod.iqr_flags, toy.copy())
    if ok:
        rep.check(list(pd.Series(f).fillna(False).astype(bool)) == list(ref.iqr_flags(toy)),
                  "iqr_flags flags only the 100 (NaN not flagged)",
                  "Two-sided test; comparisons with NaN must come out False.")
    toy2 = pd.Series(list(np.linspace(0, 1, 40)) + [6.0, np.nan])
    ok, f = call(rep, "zscore_flags", mod.zscore_flags, toy2.copy())
    if ok:
        rep.check(list(pd.Series(f).fillna(False).astype(bool)) == list(ref.zscore_flags(toy2)),
                  "zscore_flags matches |z| > 3 with sample std",
                  "z = (x - mean) / std using pandas .std() (ddof=1); flag |z| > threshold; NaN -> False.")

    rep.section("Rules on the claims data")
    ok, p = call(rep, "prepare", mod.prepare, claims.copy())
    if ok:
        ep = ref.prepare(claims)
        good = all(c in p.columns for c in ("log_incurred", "log_settle"))
        if good:
            good = (np.allclose(p["log_incurred"], ep["log_incurred"], equal_nan=True)
                    and np.allclose(p["log_settle"], ep["log_settle"], equal_nan=True))
        hint = ("log_incurred = ln(incurred) with nil claims set to NaN (ln 0 = -inf would break the stats); "
                "log_settle = ln(1 + settle_days) (np.log1p), NaN where settle_days is blank.")
        if good is False and "log_incurred" in p and np.isinf(p["log_incurred"]).any():
            hint = "You have -inf values: ln(0) for nil claims. Set incurred <= 0 to NaN before the log."
        rep.check(good, "prepare(): log_incurred and log_settle", "" if good else hint)
    for by_line in (True, False):
        lab = "per-line" if by_line else "global"
        ok, fl = call(rep, f"flag_outliers(by_line={by_line})", mod.flag_outliers, claims.copy(), by_line)
        if not ok:
            continue
        ef = ref.flag_outliers(claims, by_line)
        bad = []
        for c in ref.FLAG_COLS:
            if c not in fl.columns or int(fl[c].fillna(False).astype(bool).sum()) != int(ef[c].sum()):
                bad.append(f"{c}: got {int(fl[c].sum()) if c in fl.columns else 'missing'}, expected {int(ef[c].sum())}")
        hint = "\n".join(bad)
        if by_line:
            hint += "\nPer-line: df.groupby('line')['log_incurred'].transform(iqr_flags) applies the rule within each line."
        rep.check(not bad, f"flag_outliers {lab}: counts per rule", hint)

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p3 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)
    basis = str(nc.get("threshold_basis") or "").strip().lower()
    if not rep.check(basis in ("per-line", "global"), f"threshold_basis = '{basis}'",
                     "Type per-line or global (Answers!B3): the brief's ambiguity."):
        basis = "per-line"
    ef = ref.flag_outliers(claims, by_line=(basis == "per-line"))
    exp_list = ref.flagged_list(ef)
    for nm, c in [("n_sev_iqr", "sev_iqr"), ("n_sev_z", "sev_z"), ("n_settle_iqr", "settle_iqr"),
                  ("n_settle_z", "settle_z")]:
        v = nc.get(nm)
        rep.check(close(v, int(ef[c].sum())), f"{nm} = {v}",
                  UNCACHED_HINT if nm in nc.uncached else
                  f"Doesn't match the {basis} rule count. Is BY_LINE in starter.py consistent with threshold_basis?")
    try:
        fl = pd.read_excel(xlsx, sheet_name="Flagged")
    except ValueError:
        rep.check(False, "sheet 'Flagged' present", "Run starter.py to write it.")
        return rep.summary()
    fl.columns = [str(c).strip().lower() for c in fl.columns]
    rep.check(close(nc.get("n_flagged"), len(exp_list)) and len(fl) == len(exp_list),
              f"Flagged sheet has {len(fl)} claims; n_flagged = {nc.get('n_flagged')}",
              f"Expected {len(exp_list)} claims flagged by any rule on a {basis} basis.")
    if "judgement" not in fl.columns:
        rep.check(False, "judgement column present", "Add a 'judgement' column on the Flagged sheet.")
        return rep.summary()
    j = fl["judgement"].astype(str).str.strip().str.lower().replace("nan", "")
    blanks = int((j == "").sum())
    invalid = sorted(set(j[(j != "") & ~j.isin(JUDGEMENTS)]))
    rep.check(blanks == 0, f"every flagged claim judged ({blanks} blank)",
              "Every row needs Genuine concern / Explained / Data issue. 'I looked and it's fine' IS a judgement.")
    rep.check(not invalid, "judgements use the three labels", f"Unrecognised: {invalid}")
    has_reason = "reason" in fl.columns and fl["reason"].astype(str).str.strip().replace("nan", "").ne("").all()
    rep.check(has_reason, "every judgement has a reason", "One short sentence per row in 'reason'.")
    cnt = {k: int((j == k).sum()) for k in JUDGEMENTS}
    rep.check(close(nc.get("n_concern"), cnt["genuine concern"]) and close(nc.get("n_explained"), cnt["explained"])
              and close(nc.get("n_data_issue"), cnt["data issue"]),
              "Answers judgement counts tie to the Flagged sheet",
              UNCACHED_HINT if nc.uncached else "Use COUNTIF on the judgement column.")

    rep.section("Judgement sense-checks")
    fl["claim_id"] = fl["claim_id"].astype(str)
    meta = claims.set_index("claim_id")
    cat = fl["claim_id"].map(meta["cat_event_id"]).fillna("").astype(str).ne("")
    if cat.any():
        share = (j[cat] == "explained").mean()
        rep.check(share >= 0.75, f"cat-event claims mostly 'Explained' ({share:.0%})",
                  "Cat-event claims are unusual for a known reason (the event). Treating them as concerns sends "
                  "the fraud team after hail damage.")
    sus = fl["claim_id"].map(meta["confirmed_fraud"]).fillna(0).astype(int).eq(1) | \
        fl["claim_id"].map(meta["garage_id"]).isin(["G014", "G027"])
    rep.check(sus.any() and (j[sus] == "genuine concern").any(),
              "at least one fraud / high-risk-garage claim judged a concern",
              "Look at garage_id and confirmed_fraud on your flagged rows. Do any garages keep turning up?")
    tiny = fl["claim_id"].map(meta["incurred"]).lt(300)
    if tiny.any():
        share = (j[tiny] == "genuine concern").mean()
        if share > 0.5:
            rep.info(f"{share:.0%} of flagged claims under £300 are 'Genuine concern' - are low-cost outliers "
                     "really a cost problem? (not a fail - defend it in your reason)")
    top = str(nc.get("top_concern_claim") or "").strip()
    row = fl[fl["claim_id"] == top]
    rep.check(len(row) == 1 and j[row.index[0]] == "genuine concern",
              f"top_concern_claim '{top}' is on your list and judged a concern",
              "Pick ONE claim_id from your Flagged sheet that you labelled Genuine concern.")
    rep.check(len(str(nc.get("top_concern_reason") or "")) > 30, "top_concern_reason written",
              "One sentence: why this claim before the others.")
    return rep.summary()
