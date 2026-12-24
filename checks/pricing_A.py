"""Checker for pricing track A (rate indication)."""
from __future__ import annotations

import re
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from checks import reference_pricing_A as R
from checks.common import (Book, Report, as_date, call, close, fmt, import_learner, not_started, open_book,
                           sentences, to_float, word_count)
from checks.pricing_A_spec import (FOLDERS, TREND_HIGH, TREND_LOW, age_tag, cdf_names, ldf_names,
                                   official_inputs, terr_tag)

warnings.filterwarnings("ignore", category=RuntimeWarning)
TRACK = R.ROOT / "pricing" / "A_rate_indication"
Y = R.YEARS


def paths(n: int, solution: bool, xlsx: str | None, py: str | None):
    folder = TRACK / FOLDERS[n]
    base = folder / "solutions" if solution else folder
    x = Path(xlsx) if xlsx else base / ("solution.xlsx" if solution else "starter.xlsx")
    p = Path(py) if py else base / ("solution.py" if solution else "starter.py")
    return folder, x, p


def text_ok(rep: Report, b: Book, nm: str, label: str, min_chars=40, must=None):
    t = b.text(nm)
    ok = len(t) >= min_chars and (must is None or re.search(must, t, re.I))
    rep.check(bool(ok), label,
              f"write 1-2 full sentences in the cell named {nm} (currently {len(t)} chars). "
              "State the assumption AND why; a manager should be able to disagree with it."
              + (f"\nIt should say which option you chose (expected a mention matching /{must}/)." if must else ""))


def hardcode_warn(rep: Report, b: Book, names: list[str]):
    hc = [n for n in names if b.is_hardcoded(n)]
    if hc:
        rep.warn(f"{len(hc)} answer cells are typed numbers, not formulas ({', '.join(hc[:4])}...)",
                 "Outputs should link to Calcs so they update when data or assumptions change.")


# ==========================================================================
# P1
# ==========================================================================
def _alt_inclusive():
    pol = R.policies().copy()
    pol["end_date"] = pol.end_date + pd.Timedelta(days=1)
    return R.earned_by_year(pol)


def check_p1(rep: Report, x: Path, p: Path):
    ref = R.earned_by_year()
    wp = R.written_by_year()
    upr = R.unearned_premium()
    names = [f"{k}_{y}" for k in ("WP", "EE", "EP") for y in Y] + [
        "UPR_2025", "WP_Total", "Tie_Diff", "PY_EP_Total", "PY_Diff", "CFO_Basis", "CFO_Answer_2024", "Assumption_CFO"]
    b = open_book(rep, x, names)
    excel_ep_total = None
    if b:
        alt = None
        rep.section("Written premium by year (SUMIFS on start_date)")
        for y in ([] if not_started(rep, b, [f"WP_{y}" for y in Y], "written premium") else Y):
            v = b.num(f"WP_{y}")
            rep.check(close(v, wp[y], abs_tol=1), f"WP_{y} = {fmt(v)}",
                      f"expected written premium for policies starting in {y}. "
                      f"SUMIFS(premium, start, \">=\"&DATE({y},1,1), start, \"<\"&DATE({y}+1,1,1)).")
        rep.section("Earned exposure / earned premium by calendar year")
        ee_ep = [f"{k}_{y}" for k in ("EE", "EP") for y in Y]
        for y in ([] if not_started(rep, b, ee_ep, "earned exposure / premium") else Y):
            for k, col, tol in (("EE", "earned_exposure", 0.01), ("EP", "earned_premium", 1.0)):
                v = b.num(f"{k}_{y}")
                if close(v, ref.loc[y, col], abs_tol=tol):
                    rep.check(True, f"{k}_{y} = {fmt(v)}")
                    continue
                alt = _alt_inclusive() if alt is None else alt
                if close(v, alt.loc[y, col], abs_tol=tol * 5):
                    h = "matches an INCLUSIVE end date. data/README.md says end_date is exclusive: days = end - start, no +1."
                elif k == "EP" and close(v, wp[y], abs_tol=1):
                    h = "that's written premium. Earned = premium x (days of cover falling in the year) / (term days)."
                elif k == "EE" and v is not None and 0 < v and abs(v - round(v)) < 1e-9:
                    h = "a whole number looks like a policy count. Earned exposure = written_exposure x days-in-year / term days."
                else:
                    h = ("days in year y = MAX(0, MIN(end, DATE(y+1,1,1)) - MAX(start, DATE(y,1,1))); "
                         f"{'exposure' if k == 'EE' else 'premium'} x days / (end - start), summed.")
                rep.check(False, f"{k}_{y} = {fmt(v)}", h)
        rep.section("Tie-outs")
        v = b.num("UPR_2025")
        rep.check(close(v, upr, abs_tol=1), f"UPR_2025 = {fmt(v)}",
                  "unearned = premium x days of cover on/after 1-Jan-2026 / term days.")
        rep.check(close(b.num("WP_Total"), wp.sum(), abs_tol=1), f"WP_Total = {fmt(b.num('WP_Total'))}",
                  "sum of written_premium over all policies.")
        rep.check(close(b.num("Tie_Diff"), 0, abs_tol=1), f"Tie_Diff (WP - EP - UPR) = {fmt(b.num('Tie_Diff'))}",
                  "every pound written is either earned in 2019-2025 or unearned at 31-Dec-2025. "
                  "If this isn't ~0, your earning or UPR logic leaks.")
        excel_ep_total = sum(b.num(f"EP_{y}") or 0 for y in Y)
        rep.check(close(b.num("PY_EP_Total"), ref.earned_premium.sum(), abs_tol=1),
                  f"pandas EP total pasted = {fmt(b.num('PY_EP_Total'))}",
                  "run starter.py and paste its total earned premium into Checks (PY_EP_Total).")
        rep.check(close(b.num("PY_Diff"), 0, abs_tol=1), f"Excel vs pandas difference = {fmt(b.num('PY_Diff'))}",
                  "PY_Diff should be Excel total EP minus the pasted pandas total.")
        rep.section("CFO question (deliberate ambiguity)")
        basis = b.text("CFO_Basis").lower()
        ans_ = b.num("CFO_Answer_2024")
        exp = {"written": wp[2024], "earned": ref.loc[2024, "earned_premium"]}.get(basis)
        rep.check(exp is not None, f"CFO_Basis = {b.text('CFO_Basis') or 'blank'}", "pick Written or Earned.")
        if exp is not None:
            rep.check(close(ans_, exp, abs_tol=1), f"CFO_Answer_2024 = {fmt(ans_)} on a {basis} basis",
                      f"your answer doesn't equal 2024 {basis} premium.")
        text_ok(rep, b, "Assumption_CFO", "assumption stated", must=r"written|earned")
        hardcode_warn(rep, b, [f"EP_{y}" for y in Y] + [f"EE_{y}" for y in Y])

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_p1")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    ok, pol = call(rep, "load_policies()", mod.load_policies)
    if not ok:
        return
    rep.check(isinstance(pol, pd.DataFrame) and len(pol) == len(R.policies()), f"load_policies returns {len(R.policies()):,} rows",
              "return the DataFrame from pd.read_csv.")
    if not rep.check(pd.api.types.is_datetime64_any_dtype(pol["start_date"]) and pd.api.types.is_datetime64_any_dtype(pol["end_date"]),
                     "start_date / end_date parsed as dates", "use parse_dates=[...] in read_csv."):
        return
    ok, e = call(rep, "earned_by_year()", mod.earned_by_year, pol, Y)
    if ok:
        good = isinstance(e, pd.DataFrame) and {"earned_exposure", "earned_premium"} <= set(e.columns)
        if rep.check(good, "earned_by_year returns columns earned_exposure, earned_premium",
                     "return a DataFrame indexed by year with those two columns."):
            bad = [y for y in Y if not (y in e.index and close(e.loc[y, "earned_exposure"], ref.loc[y, "earned_exposure"], abs_tol=0.01)
                                        and close(e.loc[y, "earned_premium"], ref.loc[y, "earned_premium"], abs_tol=1))]
            h = f"wrong for {bad}. Use .clip(lower=0) on the overlap days and divide by (end - start).dt.days."
            if bad:
                alt = _alt_inclusive()
                if all(close(e.loc[y, "earned_premium"], alt.loc[y, "earned_premium"], abs_tol=5) for y in Y if y in e.index):
                    h = "matches an INCLUSIVE end date (+1 day). end_date is exclusive per data/README.md."
                elif any(close(e.loc[y, "earned_premium"], wp[y], abs_tol=1) for y in Y if y in e.index):
                    h = "some years equal WRITTEN premium; earn by days of cover in the year."
            rep.check(not bad, "pandas earned exposure & premium correct for every year", h)
            if b and excel_ep_total is not None and not bad:
                rep.check(close(excel_ep_total, float(e.earned_premium.sum()), abs_tol=1),
                          "Excel and pandas earned premium tie", "fix whichever side disagrees with the reference.")
    ok, w = call(rep, "written_by_year()", mod.written_by_year, pol, Y)
    if ok:
        bad = [y for y in Y if not close(pd.Series(w).get(y), wp[y], abs_tol=1)]
        rep.check(not bad, "pandas written premium by year correct", f"wrong for {bad}. groupby(start_date.dt.year).")
    ok, u = call(rep, "unearned_premium()", mod.unearned_premium, pol, "2025-12-31")
    if ok:
        rep.check(close(u, upr, abs_tol=1), f"pandas UPR = {fmt(to_float(u))}", "premium x remaining days after the as-at date / term days.")


# ==========================================================================
# P2
# ==========================================================================
def check_p2(rep: Report, x: Path):
    names = ["IncludeApproved", "CurrentIndex", "OLEP_Total", "Assumption_Approved"] + \
            [f"{k}_{y}" for k in ("AvgIndex", "OLF", "OLEP") for y in Y]
    b = open_book(rep, x, names)
    if not b:
        return
    sw = b.text("IncludeApproved").upper()[:1]
    rep.section("Switch and assumption")
    if not rep.check(sw in ("Y", "N"), f"IncludeApproved = {b.text('IncludeApproved') or 'blank'}", "set it to Y or N."):
        return
    text_ok(rep, b, "Assumption_Approved", "assumption about the approved 1-Jan-2026 change stated")
    ref = R.on_level(sw == "Y")
    other = R.on_level(sw != "Y")
    ep = R.earned_by_year().earned_premium
    rep.section("Rate level")
    ci = b.num("CurrentIndex")
    h = "cumulative product of (1 + change) over the changes you include, starting at 1.000."
    if close(ci, other.current_index.iloc[0], rel_tol=1e-5):
        h = f"this is the index with IncludeApproved = {'N' if sw == 'Y' else 'Y'}. Does your switch actually drive the calc?"
    rep.check(close(ci, ref.current_index.iloc[0], rel_tol=1e-4), f"CurrentIndex = {fmt(ci, 'fac')}", h)
    rep.section("Parallelogram average rate level and on-level factors by CY")
    if not_started(rep, b, [f"{k}_{y}" for k in ("AvgIndex", "OLF", "OLEP") for y in Y], "average level / OLF / OLEP"):
        return
    for y in Y:
        v = b.num(f"AvgIndex_{y}")
        h = ("average level = sum over rate levels of (share of CY earned at that level) x level. Share earned after a "
             "change at time x (years from 1 Jan): 1-(x+1)^2/2 if -1<x<=0, (1-x)^2/2 if 0<x<1.")
        if close(v, other.loc[y, "avg_index"], rel_tol=1e-4) and not close(v, ref.loc[y, "avg_index"], rel_tol=1e-4):
            h = "matches the OTHER switch setting: check your 'included?' logic."
        rep.check(close(v, ref.loc[y, "avg_index"], rel_tol=0.002), f"AvgIndex_{y} = {fmt(v, 'fac')}", h)
    for y in Y:
        v = b.num(f"OLF_{y}")
        h = "OLF = current rate level / CY average rate level."
        if v and close(1 / v, ref.loc[y, "olf"], rel_tol=0.002):
            h = "upside down: OLF = current / average (should be >= 1 here, since rates have mostly gone up)."
        elif close(v, other.loc[y, "olf"], rel_tol=1e-4):
            h = f"matches IncludeApproved = {'N' if sw == 'Y' else 'Y'}, not your switch setting. Is the current index driven by the switch?"
        rep.check(close(v, ref.loc[y, "olf"], rel_tol=0.002), f"OLF_{y} = {fmt(v, 'fac')}", h)
    for y in Y:
        v = b.num(f"OLEP_{y}")
        h = "on-level EP = earned premium (Inputs) x OLF."
        if close(v, ep[y] * other.loc[y, "olf"], rel_tol=1e-4):
            h = "consistent with the OTHER switch setting; fix the OLFs and this follows."
        rep.check(close(v, ep[y] * ref.loc[y, "olf"], rel_tol=0.002), f"OLEP_{y} = {fmt(v)}", h)
    rep.check(close(b.num("OLEP_Total"), sum(ep[y] * ref.loc[y, "olf"] for y in Y), rel_tol=0.002),
              f"OLEP_Total = {fmt(b.num('OLEP_Total'))}", "sum of the seven OLEP cells.")
    hardcode_warn(rep, b, [f"OLF_{y}" for y in Y])


# ==========================================================================
# P3
# ==========================================================================
def _tri_from_book(b: Book) -> pd.DataFrame:
    ws = b.v["Triangle"]
    vals = [[to_float(ws.cell(5 + i, 2 + j).value) for j in range(7)] for i in range(7)]
    return pd.DataFrame(vals, index=Y, columns=R.AGES, dtype=float)


def check_p3(rep: Report, x: Path, p: Path):
    ref_tri = R.triangle()
    ee = R.earned_by_year().earned_exposure
    names = ([f"ATA_VW_{a}_{b_}" for a, b_ in zip(R.AGES, R.AGES[1:])] + ldf_names() + cdf_names() +
             ["Tail", "Assumption_Tail", "Trend_Fit_All", "Trend_Fit_Recent", "Trend_Selected", "Rationale_Trend"] +
             [f"Ult_{y}" for y in Y])
    b = open_book(rep, x, names)
    if b:
        rep.section("Triangle sheet (pasted from pandas)")
        tri = _tri_from_book(b)
        known = ref_tri.notna()
        if tri.isna().values.all():
            rep.check(False, "triangle pasted into Triangle!B5:H11", "empty: run starter.py and paste the values first; "
                      "everything else in the workbook depends on it.")
            b = None
    if b:
        tri = _tri_from_book(b)
        diff = (tri - ref_tri).abs()[known]
        ok_tri = bool((diff.fillna(np.inf) <= 1).values[known.values].all())
        if not ok_tri:
            cands = {"includes cat claims: filter out rows with a cat_event_id": R.triangle(exclude_cat=False),
                     "this is the PAID triangle; the brief asks for incurred (paid + case)": R.triangle("paid"),
                     "looks incremental; the triangle must be cumulative (each valuation's incurred to date)":
                         ref_tri.diff(axis=1).fillna(ref_tri[[12]].reindex(columns=R.AGES))}
            h = ("cells differ from the expected ex-cat incurred triangle. AY = loss_date year; age = (valuation year - AY + 1) x 12; "
                 "pivot_table(index=AY, columns=age, values='incurred', aggfunc='sum').")
            for msg, c in cands.items():
                if bool(((tri - c).abs()[known].fillna(np.inf) <= 1).values[known.values].all()):
                    h = msg
            bad = [(ay, a) for ay in Y for a in R.AGES if known.loc[ay, a] and not (diff.loc[ay, a] <= 1)]
            h += f"\nfirst mismatch: AY {bad[0][0]} age {bad[0][1]}" if bad else ""
            rep.check(False, "triangle values", h)
        else:
            rep.check(True, "triangle values (49 known cells less the future, all within 1)")
        fut = [(ay, a) for ay in Y for a in R.AGES if not known.loc[ay, a] and not pd.isna(tri.loc[ay, a])]
        if fut:
            rep.warn("future (lower-right) cells are not blank", "zeros/values there will contaminate SUM/AVERAGE-based factors. Clear them.")
        tri = tri.where(known)
        rep.section("Age-to-age factors and selections")
        ind = R.ata_individual(tri)
        vw = R.ata_volume_weighted(tri)
        for j, (a, b_) in enumerate(zip(R.AGES, R.AGES[1:])):
            v = b.num(f"ATA_VW_{a}_{b_}")
            h = f"volume-weighted = SUM(age {b_} col) / SUM(age {a} col) over AYs that have BOTH ages."
            if close(v, float(np.mean(ind[j])), rel_tol=1e-5) and len(ind[j]) > 1:
                h = "that's the simple average of the link ratios, not volume-weighted. " + h
            elif v is not None and abs(v - vw[j]) > 1e-4:
                # common error: including the latest AY in the denominator
                m = tri.iloc[:, j].notna()
                if close(v, tri.iloc[:, j + 1].sum() / tri.iloc[:, j][m].sum(), rel_tol=1e-6):
                    h = "denominator includes the AY on the diagonal, which has no next-age value. " + h
            rep.check(close(v, vw[j], rel_tol=1e-4), f"ATA_VW_{a}_{b_} = {fmt(v, 'fac')}", h)
        ldfs = []
        for j, nm in enumerate(ldf_names()):
            v = b.num(nm)
            ldfs.append(v)
            lo, hi = min(ind[j]) - 0.02, max(ind[j]) + 0.02
            rep.check(v is not None and v >= 0.98 and lo <= v <= hi, f"{nm} selected = {fmt(v, 'fac')}",
                      f"selection should sit within the observed link ratios ({min(ind[j]):.4f} to {max(ind[j]):.4f}) "
                      "unless you can justify otherwise; and >= 0.98 for a book that develops upwards.")
        tail = b.num("Tail")
        rep.check(tail is not None and 1.0 <= tail <= 1.10, f"Tail = {fmt(tail, 'fac')}",
                  "tail beyond 84 months should be between 1.00 and 1.10 for this book.")
        text_ok(rep, b, "Assumption_Tail", "tail assumption stated")
        rep.section("CDFs and ultimates")
        cdf_exp = []
        if None not in ldfs and tail is not None:
            c = tail
            cdf_exp = [0.0] * 7
            for j in range(6, -1, -1):
                cdf_exp[j] = c
                if j:
                    c *= ldfs[j - 1]
            for j, nm in enumerate(cdf_names()):
                v = b.num(nm)
                h = "CDF at age a = product of selected LDFs from a onwards x tail (work right to left)."
                if j == 6 and close(v, 1.0, abs_tol=1e-9) and tail > 1:
                    h = "CDF_84 must include the tail."
                rep.check(close(v, cdf_exp[j], rel_tol=1e-5), f"{nm} = {fmt(v, 'fac')}", h)
            lat = R.latest_diagonal(tri)
            for ay in Y:
                age = 12 * (2025 - ay + 1)
                expv = lat[ay] * cdf_exp[R.AGES.index(age)]
                v = b.num(f"Ult_{ay}")
                h = f"ultimate = latest diagonal (AY {ay} is at age {age}) x CDF at that age."
                if close(v, lat[ay] * cdf_exp[len(R.AGES) - 1 - R.AGES.index(age)], rel_tol=1e-6) and ay != 2022:
                    h = "you've applied the CDFs in reverse order: the OLDEST AY gets the SMALLEST CDF."
                rep.check(close(v, expv, rel_tol=1e-5), f"Ult_{ay} = {fmt(v)}", h)
            tot, reft = sum(b.num(f"Ult_{y}") or 0 for y in Y), R.reference_p3()["cl"].ultimate.sum()
            if abs(tot / reft - 1) > 0.05:
                rep.warn(f"total ultimate {tot:,.0f} is {tot / reft - 1:+.1%} vs the reference selections",
                         "fine if deliberate, but be ready to defend it.")
        rep.section("Loss trend")
        ults = pd.Series({y: b.num(f"Ult_{y}") for y in Y})
        if ults.notna().all() and (ults > 0).all():
            pp = ults / ee
            for nm, s, lab in (("Trend_Fit_All", pp, "2019-2025"), ("Trend_Fit_Recent", pp.loc[2021:2025], "2021-2025")):
                v = b.num(nm)
                e = R.fit_trend(s)
                h = (f"exponential fit on pure premium (ultimate / earned exposure) for AY {lab}: "
                     "=EXP(SLOPE(LN(pp range), year range)) - 1, or LOGEST(pp, years) - 1.")
                lin = np.polyfit(np.array(s.index, float), s.values, 1)[0] / s.mean()
                if close(v, lin, rel_tol=1e-3):
                    h = "looks like a LINEAR trend (slope / mean). Take logs first so the trend is a constant % a year. " + h
                elif close(v, R.fit_trend(ults.loc[s.index]), rel_tol=1e-4):
                    h = "you've trended total ultimate losses; divide by earned exposure first (growth in the book isn't loss trend). " + h
                rep.check(close(v, e, abs_tol=1e-4), f"{nm} = {fmt(v, 'pct')}", h)
        sel = b.num("Trend_Selected")
        rep.check(sel is not None and 0 <= sel <= 0.12, f"Trend_Selected = {fmt(sel, 'pct')}",
                  "enter an annual rate as a decimal or % (e.g. 0.05); a value outside 0-12% needs a very strong case.")
        if sel is not None and close(sel, b.num("Trend_Fit_All"), abs_tol=5e-4):
            rep.warn("selected trend = raw 7-year fit", "What happened in 2020-21? Is that fit telling you about the future?")
        text_ok(rep, b, "Rationale_Trend", "trend rationale written")
        hardcode_warn(rep, b, [f"Ult_{y}" for y in Y] + cdf_names())

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_p3")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    ok, df = call(rep, "load_valuations()", mod.load_valuations)
    if not ok:
        return
    rep.check(len(df) == len(R.valuations()), f"load_valuations keeps all {len(R.valuations()):,} valuation rows",
              "merge claims onto valuations with how='left' (or inner): don't drop or duplicate rows.")
    ok, df = call(rep, "add_development_age()", mod.add_development_age, df)
    if not ok:
        return
    for kw, exp_t, lab in (({"value": "incurred", "exclude_cat": True}, ref_tri, "incurred ex-cat"),
                           ({"value": "paid", "exclude_cat": True}, R.triangle("paid"), "paid ex-cat"),
                           ({"value": "incurred", "exclude_cat": False}, R.triangle(exclude_cat=False), "incurred incl. cat")):
        ok, t = call(rep, f"build_triangle({lab})", mod.build_triangle, df, **kw)
        if ok:
            try:
                t = pd.DataFrame(t).reindex(index=Y, columns=R.AGES).astype(float)
                good = bool(((t - exp_t).abs().fillna(0) <= 1).all().all() and (t.isna() == exp_t.isna()).all().all())
            except Exception:  # noqa: BLE001
                good = False
            h = ("index = accident years 2019-2025, columns = ages 12..84, cumulative sums, NaN in the future. "
                 "Check dev age = (valuation year - AY + 1) x 12 and the cat filter.")
            if not good and kw["exclude_cat"]:
                alt_t = R.triangle(kw["value"], exclude_cat=False)
                if bool(((t - alt_t).abs().fillna(0) <= 1).all().all()):
                    h = "cat claims are still in: exclude_cat=True should drop rows where cat_event_id is not blank (NaN)."
            elif not good and kw["value"] == "paid":
                h = "value='paid' should pivot paid_to_date. " + h
            rep.check(good, f"build_triangle {lab}", h)
    ok, lat = call(rep, "latest_diagonal()", mod.latest_diagonal, ref_tri)
    if ok:
        rep.check(np.allclose(pd.Series(lat).reindex(Y).astype(float), R.latest_diagonal(ref_tri), atol=1),
                  "latest_diagonal", "for each AY, the last non-NaN value in its row.")


# ==========================================================================
# P4
# ==========================================================================
def check_p4(rep: Report, x: Path, memo: Path):
    off = official_inputs()
    a = R.assumptions()
    ays = list(range(2021, 2026))
    exp_names = {"Comm": "commission", "PremTax": "premium_tax", "OtherVar": "other_acquisition_variable",
                 "FixedExp": "general_expense_fixed", "ULAE": "ulae_pct_of_loss", "Profit": "profit_and_contingencies",
                 "CatLoad": "cat_load_pct_of_premium", "RatesInEffect": "rates_in_effect_months",
                 "PolicyTerm": "policy_term_months"}
    names = (list(exp_names) + [f"In_OLEP_{y}" for y in ays] + [f"In_Ult_{y}" for y in ays] +
             ["EffDate", "Assumption_EffDate", "LossTrend_Low", "LossTrend_Base", "LossTrend_High", "Scenario",
              "LossTrend_Used", "ProjLR", "VarExp", "PermissibleLR", "IndChange",
              "IndChange_Low", "IndChange_Base", "IndChange_High"] + [f"TrendPeriod_{y}" for y in ays])
    b = open_book(rep, x, names)
    if b:
        rep.section("Inputs")
        bad = [y for y in ays if not (close(b.num(f"In_OLEP_{y}"), off["olep"][y], abs_tol=1) and close(b.num(f"In_Ult_{y}"), off["ult"][y], abs_tol=1))]
        rep.check(not bad, "official OLEP and ultimates unchanged", f"Inputs changed for AY {bad}; restore them from a fresh starter.")
        for nm, key in ({} if not_started(rep, b, list(exp_names), "expense/profit inputs") else exp_names).items():
            v = b.num(nm)
            h = f"take '{key}' from data/pricing_expense_profit_assumptions.csv."
            if v is not None and close(v / 100, a[key], rel_tol=1e-9) and "months" not in key:
                h = "you've typed a percentage as a whole number (e.g. 12.5 instead of 12.5% / 0.125)."
            rep.check(close(v, a[key], rel_tol=1e-9), f"{nm} = {v}", h)
        eff = as_date(b.get("EffDate"))
        if not rep.check(eff is not None and date(2026, 1, 1) <= eff <= date(2026, 12, 31), f"EffDate = {eff}",
                         "enter a real Excel date in 2026 (the email says rates go live next year)."):
            return
        text_ok(rep, b, "Assumption_EffDate", "effective-date assumption stated")
        rep.check(close(b.num("LossTrend_Low"), TREND_LOW, abs_tol=1e-9) and close(b.num("LossTrend_High"), TREND_HIGH, abs_tol=1e-9),
                  "Low/High trends unchanged (3.5% / 8.0%)", "these are set by the engagement manager.")
        base = b.num("LossTrend_Base")
        rep.check(base is not None and 0 <= base <= 0.12, f"LossTrend_Base = {fmt(base, 'pct')}",
                  "carry your P3 selected trend (or the official one) into Base.")
        scen = b.text("Scenario").title()
        if not rep.check(scen in ("Low", "Base", "High"), f"Scenario = {scen or 'blank'}", "switch must be Low, Base or High."):
            return
        trends = {"Low": TREND_LOW, "Base": base, "High": TREND_HIGH}
        rep.section("Calculation (current scenario)")
        used = b.num("LossTrend_Used")
        rep.check(close(used, trends[scen], abs_tol=1e-9), f"LossTrend_Used = {fmt(used, 'pct')} for {scen}",
                  "LossTrend_Used must be picked by the switch: INDEX(trend list, MATCH(Scenario, scenario list, 0)) or CHOOSE.")
        tp = R.trend_periods(eff)
        for y in ays:
            v = b.num(f"TrendPeriod_{y}")
            h = ("from the average accident date of the experience AY (1 July) to the average accident date of the "
                 "future policy period = effective date + (rates in effect + policy term)/2.")
            if v is not None and close(v, tp[y] - 0.5, abs_tol=0.01):
                h = "you've trended to the average WRITTEN date; losses happen over the policy term, so go another half-term. " + h
            rep.check(close(v, tp[y], abs_tol=0.01), f"TrendPeriod_{y} = {fmt(v, 'fac')} yrs", h)
        if base is None:
            return
        ref = R.indication(off["olep"], off["ult"], trends[scen], eff)
        v = b.num("ProjLR")
        h = "sum(ult x trend factor x (1 + ULAE)) / sum(on-level EP), then + cat load."
        noulae = R.indication(off["olep"], off["ult"], trends[scen], eff, {**a, "ulae_pct_of_loss": 0.0})["proj_lr"]
        if close(v, noulae, abs_tol=0.002):
            h = "ULAE is missing. " + h
        elif close(v, ref["proj_lr"] - a["cat_load_pct_of_premium"], abs_tol=0.002):
            h = "cat load is missing (the ultimates are ex-cat). " + h
        rep.check(close(v, ref["proj_lr"], abs_tol=0.002), f"ProjLR = {fmt(v, 'pct')}", h)
        rep.check(close(b.num("VarExp"), ref["V"], abs_tol=1e-6), f"VarExp = {fmt(b.num('VarExp'), 'pct')}",
                  "commission + premium tax + other variable.")
        rep.check(close(b.num("PermissibleLR"), ref["permissible"], abs_tol=1e-6),
                  f"PermissibleLR = {fmt(b.num('PermissibleLR'), 'pct')}", "1 - variable expenses - profit.")
        v = b.num("IndChange")
        h = "indicated change = (projected loss & LAE ratio + fixed expense ratio) / (1 - V - Q) - 1."
        if v is not None and close(v, (ref["proj_lr"]) / (1 - ref["V"] - ref["Q"] - ref["F"]) - 1, abs_tol=0.002):
            h = "fixed expenses belong in the NUMERATOR (they don't scale with premium). " + h
        rep.check(close(v, ref["ind_change"], abs_tol=0.002), f"IndChange = {fmt(v, 'pct')}", h)
        rep.section("Scenario summary (switch flipped three times)")
        for lab in ("Low", "Base", "High"):
            v = b.num(f"IndChange_{lab}")
            e = R.indication(off["olep"], off["ult"], trends[lab], eff)["ind_change"]
            rep.check(close(v, e, abs_tol=0.002), f"IndChange_{lab} = {fmt(v, 'pct')}",
                      f"set Scenario = {lab}, let it recalc, paste the indicated change as a value here.")
        rep.check(close(b.num("IndChange"), b.num(f"IndChange_{scen}"), abs_tol=0.0005),
                  "headline result agrees with the summary row for the current scenario",
                  "after recording the three scenarios, check the live number still matches its row.")
        hardcode_warn(rep, b, ["ProjLR", "IndChange", "LossTrend_Used"])

    rep.section(f"Memo: {memo.name}")
    if not rep.check(memo.exists(), "memo.md exists", "write the client email in memo.md in this folder."):
        return
    t = memo.read_text(encoding="utf-8", errors="replace")
    body = re.sub(r"^#.*$", "", t, flags=re.M)
    rep.check("<<" not in t and "TODO" not in t, "template placeholders removed", "replace every <<...>> / TODO.")
    wc = word_count(body)
    rep.check(120 <= wc <= 320, f"length {wc} words (target 150-300)", "client emails get read on a phone. Cut or expand.")
    if b and b.num("IndChange_Base") is not None:
        pcts = [float(m) for m in re.findall(r"([+-]?\d+(?:\.\d+)?)\s*%", t)]
        target = b.num("IndChange_Base") * 100
        if not any(abs(abs(p) - abs(target)) <= 0.15 for p in pcts):
            rep.warn(f"memo doesn't quote your Base indication (~{target:.1f}%)", "lead with the number.")
    if not re.search(r"2026", t):
        rep.warn("memo doesn't mention the assumed effective date", "the client needs to know what date the number assumes.")


# ==========================================================================
# P5
# ==========================================================================
def _keys():
    return [("AGE:" + lv, age_tag(lv)) for lv in R.AGE_BANDS] + [("TERR:" + lv, terr_tag(lv)) for lv in R.TERRS]


def check_p5(rep: Report, x: Path, p: Path):
    keys = _keys()
    names = ["YearFrom", "YearTo", "Assumption_Period", "Explanation"] + [f"OW_{t}" for _, t in keys] + [f"GLM_{t}" for _, t in keys]
    b = open_book(rep, x, names)
    yf, yt = 2021, 2025
    if b:
        rep.section("Experience period")
        f_, t_ = b.num("YearFrom"), b.num("YearTo")
        if rep.check(f_ is not None and t_ is not None and 2019 <= f_ <= t_ <= 2025 and f_ == int(f_) and t_ == int(t_),
                     f"YearFrom/YearTo = {f_}/{t_}", "two whole years between 2019 and 2025, From <= To."):
            yf, yt = int(f_), int(t_)
            if yt - yf < 2:
                rep.warn("fewer than 3 policy years", "is that credible for 10 parameters?")
            if yt < 2025:
                rep.warn("most recent year excluded", "fine if justified (e.g. immaturity), but say so.")
        text_ok(rep, b, "Assumption_Period", "period assumption stated")
        md = R.model_data(yf, yt)
        ow, gl = R.one_way(md), R.glm(md)
        rep.section(f"One-way relativities (policy years {yf}-{yt}, base 35-49 / T3)")
        g_all = md.claim_count.sum() / md.exposure.sum()
        for k, t in ([] if not_started(rep, b, [f"OW_{t}" for _, t in keys], "one-way relativities") else keys):
            v = b.num(f"OW_{t}")
            fac = "age_band" if k.startswith("AGE") else "territory"
            grp = md.groupby(fac)[["claim_count", "exposure"]].sum()
            lv = k.split(":")[1]
            h = "relativity = level frequency / BASE level frequency, frequency = claims / exposure (SUMIFS with the year range)."
            if v is not None and close(v, grp.loc[lv, "claim_count"] / grp.loc[lv, "exposure"] / g_all, rel_tol=0.002):
                h = "you've divided by the OVERALL frequency; relativities here are to the base level. " + h
            rep.check(close(v, ow[k], rel_tol=0.002), f"OW_{t} = {fmt(v, 'fac')}", h)
        rep.section("GLM relativities pasted")
        gl_all = R.glm(R.model_data(2019, 2025)) if (yf, yt) != (2019, 2025) else None
        for k, t in ([] if not_started(rep, b, [f"GLM_{t}" for _, t in keys], "GLM relativities") else keys):
            v = b.num(f"GLM_{t}")
            h = "paste exp(coefficient) from your Poisson GLM (base levels = 1), fitted on the SAME years as Inputs."
            if v is not None and gl[k] != 1 and close(v, np.log(gl[k]), rel_tol=0.003):
                h = "that's the raw coefficient (log scale); the relativity is exp(coef). "
            elif gl_all and close(v, gl_all[k], rel_tol=0.003) and not close(v, gl[k], rel_tol=0.003):
                h = "matches a fit on 2019-2025; fit the GLM on the same years as YearFrom/YearTo."
            rep.check(close(v, gl[k], rel_tol=0.003), f"GLM_{t} = {fmt(v, 'fac')}", h)
        rep.section("Explanation")
        s = sentences(b.text("Explanation"))
        rep.check(len(s) == 3, f"explanation has {len(s)} sentences", "exactly three sentences: what differs, why, which to trust.")
        if not re.search(r"correlat|mix|confound|overlap|double.?count|distribution|concentrat|interact|simultaneous|adjust", b.text("Explanation"), re.I):
            rep.warn("explanation doesn't name the mechanism", "what is it about WHO lives WHERE in this book?")

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_p5")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    ok, pc = call(rep, "load_data()", mod.load_data)
    if not ok:
        return
    pol, clm = pc
    ref_md = R.model_data(yf, yt)
    ok, md = call(rep, f"build_model_data({yf}, {yt})", mod.build_model_data, pol, clm, yf, yt)
    if not ok:
        return
    cols = {"age_band", "territory", "exposure", "claim_count"}
    if not rep.check(isinstance(md, pd.DataFrame) and cols <= set(md.columns), "model data has age_band, territory, exposure, claim_count",
                     "one row per policy with those four columns."):
        return
    rep.check(len(md) == len(ref_md), f"{len(ref_md):,} policies in {yf}-{yt}", "filter on the policy start year.")
    rep.check(close(md.exposure.sum(), ref_md.exposure.sum(), abs_tol=0.01), f"total exposure {md.exposure.sum():,.2f}",
              "exposure = written_exposure x days in force up to 31-Dec-2025 / term days (recent policies are only partly earned).")
    rep.check(int(md.claim_count.sum()) == int(ref_md.claim_count.sum()), f"total claims {int(md.claim_count.sum()):,}",
              "count NON-cat claims per policy (claims.cat_event_id is blank) and map onto policies; fillna(0).")
    rep.check(set(md.age_band.astype(str)) == set(R.AGE_BANDS), "age bands labelled 17-24, 25-34, 35-49, 50-64, 65+",
              "pd.cut(driver_age, bins=[0,24,34,49,64,200], labels=[...]).")
    ow, gl = R.one_way(ref_md), R.glm(ref_md)
    ok, o = call(rep, "one_way_relativities()", mod.one_way_relativities, ref_md)
    if ok:
        bad = [k for k, _ in keys if not close((o or {}).get(k), ow[k], rel_tol=0.002)]
        rep.check(not bad, "pandas one-way relativities", f"wrong/missing keys: {bad[:4]}. Keys look like 'AGE:17-24', 'TERR:T1'.")
    ok, res = call(rep, "fit_poisson_glm()", mod.fit_poisson_glm, ref_md)
    if ok:
        ok, g = call(rep, "glm_relativities()", mod.glm_relativities, res)
        if ok:
            bad = [k for k, _ in keys if not close((g or {}).get(k), gl[k], rel_tol=0.003)]
            rep.check(not bad, "GLM relativities", f"wrong/missing: {bad[:4]}. Poisson family, offset=np.log(exposure), "
                      "Treatment('35-49') and Treatment('T3') bases, relativity = exp(coef).")


def _dispatch(rep: Report, n: int, folder: Path, x: Path, p: Path, solution: bool):
    if n == 1:
        check_p1(rep, x, p)
    elif n == 2:
        check_p2(rep, x)
    elif n == 3:
        check_p3(rep, x, p)
    elif n == 4:
        check_p4(rep, x, (folder / "solutions" / "memo.md") if solution else folder / "memo.md")
    elif n == 5:
        check_p5(rep, x, p)
    else:
        raise KeyError(n)


def run(n: int, solution=False, xlsx=None, py=None) -> int:
    folder, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"pricing A / problem {n}: {FOLDERS[n]}{'  [SOLUTION]' if solution else ''}", f"review pricing A {n}")
    _dispatch(rep, n, folder, x, p, solution)
    return rep.summary()


def collect(n: int, solution=False, xlsx=None, py=None) -> Report:
    """Run the checks without printing; play.py reads rep.results."""
    folder, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"pricing A / problem {n}", f"review pricing A {n}", quiet=True)
    _dispatch(rep, n, folder, x, p, solution)
    return rep
