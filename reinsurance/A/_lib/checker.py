"""Checks for track reinsurance/A. Called by the repo-root check.py:

    python check.py reinsurance A <n>             # checks your starter.xlsx / starter.py
    python check.py reinsurance A <n> --solution  # checks the model solution (sanity test)

Reads SAVED values from Excel (openpyxl, data_only=True): save the workbook in
Excel before running. Imports your Python functions from starter.py.
"""
from __future__ import annotations

import importlib.util
import math
import pathlib
import re
import traceback

import numpy as np
import openpyxl
import pandas as pd

from . import reference as R

TRACK = pathlib.Path(__file__).resolve().parents[1]
FOLDERS = {1: "p1_as_if_listing", 2: "p2_apply_programme", 3: "p3_reinstatements",
           4: "p4_burning_cost", 5: "p5_retention_options"}


# ------------------------------------------------------------------ plumbing
class Report:
    def __init__(self, title):
        self.title, self.n_pass, self.n_fail, self.n_warn = title, 0, 0, 0
        print(f"\n=== {title} ===")

    def section(self, name):
        print(f"\n-- {name}")

    def ok(self, msg):
        self.n_pass += 1
        print(f"  PASS  {msg}")

    def fail(self, msg, hint):
        self.n_fail += 1
        print(f"  FAIL  {msg}\n        hint: {hint}")

    def warn(self, msg):
        self.n_warn += 1
        print(f"  NOTE  {msg}")

    def check(self, cond, msg, hint):
        (self.ok(msg) if cond else self.fail(msg, hint))
        return cond

    def done(self):
        print(f"\n{self.n_pass} passed, {self.n_fail} failed, {self.n_warn} notes.")
        if self.n_fail == 0:
            print("All checks passed. Now ask for a review:  review reinsurance A <n>")
        return 0 if self.n_fail == 0 else 1


def close(a, e, rel=1e-6, abs_=0.5):
    try:
        a = float(a)
    except (TypeError, ValueError):
        return False
    if math.isnan(a):
        return False
    return abs(a - e) <= max(abs_, rel * abs(e))


def fmt(v):
    if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool):
        return f"{v:,.4f}" if abs(v) < 10 else f"{v:,.0f}"
    return repr(v)


class Workbook:
    def __init__(self, path: pathlib.Path):
        self.path = path
        self.v = openpyxl.load_workbook(path, data_only=True)
        self.f = openpyxl.load_workbook(path, data_only=False)

    def _dest(self, name):
        if name not in self.v.defined_names:
            return None
        (sheet, ref), = list(self.v.defined_names[name].destinations)
        return sheet, ref.replace("$", "")

    def named(self, name):
        d = self._dest(name)
        if d is None:
            raise KeyError(name)
        return self.v[d[0]][d[1]].value

    def named_formula(self, name):
        d = self._dest(name)
        return self.f[d[0]][d[1]].value

    def unsaved(self):
        """True if formulas exist but carry no saved values (file never saved by Excel)."""
        for ws in self.f.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        if self.v[ws.title][c.coordinate].value is None:
                            return True
        return False

    def column(self, sheet, header_text):
        ws = self.v[sheet]
        for c in ws[1]:
            if c.value is not None and str(c.value).strip().lower() == header_text.lower():
                return [ws.cell(row=r, column=c.column).value for r in range(2, ws.max_row + 1)]
        raise KeyError(f"{sheet}!{header_text}")

    def column_formulas(self, sheet, header_text):
        ws = self.f[sheet]
        for c in ws[1]:
            if c.value is not None and str(c.value).strip().lower() == header_text.lower():
                return [ws.cell(row=r, column=c.column).value for r in range(2, ws.max_row + 1)]
        raise KeyError(f"{sheet}!{header_text}")


def open_workbook(rep: Report, path: pathlib.Path):
    if not path.exists():
        rep.fail(f"{path.name} not found", f"expected at {path}")
        return None
    try:
        wb = Workbook(path)
    except Exception as e:  # noqa: BLE001
        rep.fail(f"could not open {path.name}: {e}", "Close the file in Excel if it is open, then re-run.")
        return None
    if wb.unsaved():
        rep.warn("some formulas have no saved values - open the workbook in Excel, let it calculate, Save, then re-run.")
    return wb


def load_module(rep: Report, path: pathlib.Path):
    if not path.exists():
        rep.fail(f"{path.name} not found", f"expected at {path}")
        return None
    try:
        spec = importlib.util.spec_from_file_location(f"student_{path.parent.name}_{path.stem}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        from checks.common import forgiving
        return forgiving(mod, path.name)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        rep.fail(f"{path.name} does not import: {type(e).__name__}: {e}",
                 "Run it directly (python " + path.name + ") and fix the first error.")
        return None


def call(rep: Report, label, fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), True
    except NotImplementedError:
        rep.fail(f"{label}: not implemented yet", "Replace the `raise NotImplementedError` with your code.")
    except (Exception, SystemExit) as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)[-1]
        rep.fail(f"{label} raised {type(e).__name__}: {e}", f"line {tb.lineno}: {tb.line}")
    return None, False


def named_check(rep, wb, name, expected, hint, rel=1e-6, abs_=0.5):
    try:
        got = wb.named(name)
    except KeyError:
        rep.fail(f"{name}: named cell missing", "Do not delete or rename named cells (Formulas > Name Manager).")
        return False
    if got is None:
        rep.fail(f"{name} is blank", "Fill the yellow cell (and save).")
        return False
    return rep.check(close(got, expected, rel, abs_), f"{name} = {fmt(got)}",
                     f"expected {fmt(expected)}. {hint}")


def assumption(rep, wb, name, allowed, hint):
    try:
        v = wb.named(name)
    except KeyError:
        rep.fail(f"{name}: named cell missing", "Do not delete or rename named cells.")
        return None
    v = str(v).strip().upper() if v is not None else ""
    if v not in [a.upper() for a in allowed]:
        rep.fail(f"assumption {name} = {v or '(blank)'}", f"Enter one of {allowed}. {hint}")
        return None
    rep.ok(f"assumption {name} = {v} (checks below are graded on this basis)")
    return v


def paths(n, solution):
    folder = TRACK / FOLDERS[n]
    if solution:
        return folder, folder / "solutions" / "solution.xlsx", folder / "solutions" / "solution.py"
    return folder, folder / "starter.xlsx", folder / "starter.py"


def first_mismatch(got, exp, keys, rel=1e-6, abs_=0.5):
    for k, g, e in zip(keys, got, exp):
        if not close(g, e, rel, abs_):
            return k, g, e
    return None


def hardcoded(formulas, numbers=("1000000", "2000000", "3000000", "5000000", "0.8", "0.2")):
    for f in formulas:
        if isinstance(f, str) and f.startswith("="):
            body = re.sub(r'"[^"]*"', "", f)
            for num in numbers:
                if re.search(rf"(?<![\w.$]){re.escape(num)}(?![\w.])", body):
                    return f
    return None


# ------------------------------------------------------------------ P1
def check_1(solution=False):
    rep = Report("reinsurance A / problem 1: as-if large-loss listing")
    folder, xlsx, py = paths(1, solution)
    lst, idx = R.load_listing(), R.load_index()
    m = R.index_map(idx)
    wb = open_workbook(rep, xlsx)
    tq = None
    excel_total = None
    if wb:
        rep.section("Assumption")
        try:
            raw = wb.named("TargetQuarter")
        except KeyError:
            raw = None
        tq = str(raw).strip().upper() if raw else ""
        if tq in m and tq.startswith("2026"):
            rep.ok(f"TargetQuarter = {tq}")
        elif tq in m:
            rep.fail(f"TargetQuarter = {tq}",
                     "The treaty covers losses occurring in 2026, so the cost level should be a 2026 quarter. "
                     "Decide between treaty inception and the average loss date - and say why in Inputs!B7.")
            tq = None
        else:
            rep.fail(f"TargetQuarter = {tq or '(blank)'}", "Enter a quarter like 2026Q1 in the green cell Inputs!B3.")
            tq = None
        note = wb.v["Inputs"]["B7"].value
        rep.check(bool(note and str(note).strip()), "assumption explained (Inputs!B7)",
                  "One line on why you chose that quarter - your manager will ask.")

    if wb and tq:
        exp = R.as_if(lst, idx, tq)
        refs = exp["loss_ref"].tolist()
        rep.section("Listing columns (row by row)")
        try:
            got_ref = wb.column("Listing", "loss_ref")[:len(refs)]
            if got_ref != refs:
                rep.fail("Listing rows have been re-ordered or deleted", "Keep the listing rows as supplied (sort a copy if you need to).")
            got_q = wb.column("Listing", "loss_quarter")[:len(refs)]
            bad = next(((r_, str(g) if g is not None else "", e) for r_, g, e in
                        zip(refs, got_q, exp["loss_quarter"]) if (str(g) if g is not None else "") != e), None)
            if bad is None:
                rep.ok("loss_quarter keys match (YYYYQn from loss_date)")
            else:
                k = refs.index(bad[0]) if bad[0] in refs else 0
                rq = R.quarter_key(lst["report_date"]).tolist()[k]
                hint = ("you used the REPORT date - inflation runs from the loss (accident) date." if str(bad[1]) == rq
                        else "build the key as YEAR(date)&\"Q\"&ROUNDUP(MONTH(date)/3,0) so it matches Index!A exactly (e.g. 2019Q3).")
                rep.fail(f"loss_quarter for {bad[0]} = {bad[1]!r}, expected {bad[2]!r}", hint)
            got_f = wb.column("Listing", "trend_factor")[:len(refs)]
            got_a = wb.column("Listing", "as_if_incurred")[:len(refs)]
            bad = first_mismatch(got_a, exp["as_if_incurred"].tolist(), refs)
            if bad is None:
                rep.ok(f"as_if_incurred matches for all {len(refs)} losses")
            else:
                k = refs.index(bad[0])
                row = exp.iloc[k]
                g = bad[1]
                if close(g, row["incurred"] / row["trend_factor"], 1e-4):
                    hint = "your trend factor is upside down: as-if = incurred x index(target) / index(loss quarter)."
                elif close(g, row["paid_to_date"] * row["trend_factor"], 1e-4):
                    hint = "you trended PAID. Use incurred (paid + case reserve) - open claims matter most for large losses."
                elif close(g, row["incurred"] * m[tq] / m[f"{row['accident_year']}Q1"], 1e-4):
                    hint = "you used the Q1 index of the accident year. Use the index for the loss's own quarter."
                elif got_f[k] is not None and close(got_f[k], row["trend_factor"], 1e-6):
                    hint = "trend factor is right but as_if_incurred isn't: multiply the incurred column (K) by the factor."
                else:
                    hint = "check the index lookup (exact match on the quarter key) and the target index."
                rep.fail(f"as_if_incurred for {bad[0]} = {fmt(g)}, expected {fmt(bad[2])}", hint)
        except KeyError as e:
            rep.fail(f"column header missing: {e}", "Do not rename the yellow column headers in row 1.")

        rep.section("Named answers")
        ans = R.p1_answers(tq)
        hints = {
            "P1_TargetIndex": "Index value for your TargetQuarter (Index sheet).",
            "P1_TotalHistorical": "SUM of the incurred column.",
            "P1_TotalAsIf": "SUM of as_if_incurred.",
            "P1_AvgFactor": "As-if total / historical total (a weighted average, not AVERAGE of the factors).",
            "P1_Count_Over_1m_Hist": "COUNTIFS(incurred, \">1000000\").",
            "P1_Count_Over_1m_AsIf": "COUNTIFS(as_if, \">1000000\").",
            "P1_Count_Over_1250k_AsIf": "1,000,000 / (1 - 20%) = 1,250,000 gross reaches the retention after the QS.",
            "P1_LargestAsIf": "MAX of as_if_incurred.",
            "P1_CompleteAbove": "250,000 x index(target) / index(2019Q1): a 2019 loss just under the threshold was never listed, "
                                "so below this as-if level the early years are incomplete.",
        }
        for k, v in ans.items():
            named_check(rep, wb, k, v, hints[k], rel=1e-6, abs_=0.5 if v > 100 else 1e-6)
        try:
            excel_total = float(wb.named("P1_TotalAsIf"))
        except (KeyError, TypeError, ValueError):
            excel_total = None

    rep.section("Python cross-check (starter.py)")
    mod = load_module(rep, py)
    if mod:
        ptq = getattr(mod, "TARGET_QUARTER", None)
        if tq is not None:
            rep.check(ptq == tq, f"TARGET_QUARTER = {ptq!r} matches Excel", "Use the same assumption in both tools.")
        ptq = ptq or tq or R.TARGET_QUARTER
        test = pd.Series(pd.to_datetime(["2019-01-01", "2019-03-31", "2022-04-01", "2025-12-31"]))
        out, ok = call(rep, "quarter_key", mod.quarter_key, test)
        if ok:
            got = list(pd.Series(out).astype(str))
            rep.check(got == ["2019Q1", "2019Q1", "2022Q2", "2025Q4"], f"quarter_key gives {got}",
                      "Use .dt.year and .dt.quarter, e.g. d.dt.year.astype(str) + 'Q' + d.dt.quarter.astype(str).")
        if ptq in m:
            out, ok = call(rep, "as_if_listing", mod.as_if_listing, lst.copy(), idx.copy(), ptq)
            if ok and isinstance(out, pd.DataFrame) and "as_if_incurred" in out:
                exp = R.as_if(lst, idx, ptq)
                diff = np.nanmax(np.abs(out["as_if_incurred"].to_numpy(float) - exp["as_if_incurred"].to_numpy()))
                rep.check(diff < 0.01 and len(out) == len(exp), f"as_if_listing matches reference (max abs diff {diff:,.4f})",
                          "Merge the index on the quarter key with how='left' and keep row order; check for NaN after the merge.")
                summ, ok2 = call(rep, "summary", mod.summary, out)
                if ok2 and isinstance(summ, dict):
                    t = summ.get("total_as_if")
                    rep.check(close(t, exp["as_if_incurred"].sum(), 1e-9, 0.01), f"summary total_as_if = {fmt(t)}",
                              "Sum the as_if_incurred column.")
                    if excel_total is not None and t is not None:
                        rep.check(abs(float(t) - excel_total) < 1, f"Excel and pandas totals tie (diff {float(t) - excel_total:,.2f})",
                                  "If one tool is right and the other isn't, compare row by row: merge the two outputs on loss_ref.")
            elif ok:
                rep.fail("as_if_listing must return a DataFrame with an 'as_if_incurred' column", "See the docstring.")
    return rep.done()


# ------------------------------------------------------------------ P2
def check_2(solution=False):
    rep = Report("reinsurance A / problem 2: apply the QS and per-risk XoL")
    folder, xlsx, py = paths(2, solution)
    wb = open_workbook(rep, xlsx)
    basis = None
    if wb:
        rep.section("Assumption")
        basis = assumption(rep, wb, "P2_Basis", ["CLAIM", "OCCURRENCE"],
                           "Does the per-risk XoL respond to each claim record or to each Loss (all claims of one accident)?")
        rep.check(bool(wb.v["Inputs"]["B5"].value), "basis explained (Inputs!B5)", "One line: what evidence supports your basis?")
    if wb and basis:
        rep.section("Sample sheet (row by row)")
        try:
            s = pd.DataFrame({"claim_id": wb.column("Sample", "claim_id"), "policy_id": wb.column("Sample", "policy_id"),
                              "loss_date": wb.column("Sample", "loss_date"), "incurred": wb.column("Sample", "incurred")})
            s = s.dropna(subset=["claim_id"])
            s["loss_date"] = pd.to_datetime(s["loss_date"])
            exp = R.apply_programme(s, basis)
            alt = R.apply_programme(s, "CLAIM" if basis == "OCCURRENCE" else "OCCURRENCE")
            ids = s["claim_id"].tolist()
            nrow = len(ids)
            for col, label in [("qs_ceded", "qs_ceded"), ("l1_ceded", "l1_ceded"), ("l2_ceded", "l2_ceded"),
                               ("net_retained", "net_retained")]:
                got = wb.column("Sample", label)[:nrow]
                bad = first_mismatch(got, exp[col].tolist(), ids, abs_=0.5)
                if bad is None:
                    rep.ok(f"{label} correct on all {nrow} rows")
                    continue
                k = ids.index(bad[0])
                g = bad[1]
                gross = s["incurred"].iloc[k]
                r, lim = (R.L1_RET, R.L1_LIM) if col == "l1_ceded" else (R.L2_RET, R.L2_LIM)
                if col in ("l1_ceded", "l2_ceded") and close(g, alt[col].iloc[k]):
                    hint = f"that is the {('CLAIM' if basis == 'OCCURRENCE' else 'OCCURRENCE')} basis answer, but you stated {basis}."
                elif col in ("l1_ceded", "l2_ceded") and close(g, float(R.layer(gross, r, lim))):
                    hint = "you layered the GROSS claim. The QS inures: the XoL applies to the 80% net of QS."
                elif col in ("l1_ceded", "l2_ceded") and close(g, max(0.0, gross * 0.8 - r)):
                    hint = "no limit: wrap in MIN(limit, ...)."
                elif basis == "OCCURRENCE" and col in ("l1_ceded", "l2_ceded"):
                    hint = ("layer the OCCURRENCE total net of QS (SUMIFS on the occurrence key), then give each claim its "
                            "pro-rata share: claim net / occurrence net.")
                else:
                    hint = "MIN(limit, MAX(0, base - retention)), referencing the named cells."
                rep.fail(f"{label} for {bad[0]} = {fmt(g)}, expected {fmt(bad[2])}", hint)
            chk = [c for c in wb.column("Sample", "check (should be 0)")[:nrow]]
            rep.check(all(close(c, 0, 0, 0.01) for c in chk), "row check column is 0 everywhere",
                      "gross - qs - l1 - l2 - net must be 0 on every row.")
            hc = hardcoded(wb.column_formulas("Sample", "l1_ceded") + wb.column_formulas("Sample", "l2_ceded")
                           + wb.column_formulas("Sample", "qs_ceded"))
            rep.check(hc is None, "no hard-coded programme numbers in layer formulas",
                      f"found {hc!r}: reference the named cells (QS_Share, L1_Ret, L1_Lim, ...) so the model "
                      "updates when the broker changes the structure.")
            rep.section("Answers")
            tot = R.p2_totals(exp)
            for k, v in tot.items():
                named_check(rep, wb, k, v, "SUM of the matching Sample column.")
            named_check(rep, wb, "P2_TieOut", 0.0, "Gross - QS - L1 - L2 - net must be exactly 0.", abs_=0.01)
        except KeyError as e:
            rep.fail(f"missing column or name: {e}", "Do not rename headers or named cells.")

    rep.section("Python: all claims (starter.py)")
    mod = load_module(rep, py)
    if mod:
        pb = getattr(mod, "BASIS", None)
        if basis:
            rep.check(pb == basis, f"BASIS = {pb!r} matches Excel", "Use the same basis in both tools.")
        out, ok = call(rep, "layer", mod.layer, pd.Series([0.0, 1_200_000.0, 2_500_000.0, 9_000_000.0]), 1_000_000, 2_000_000)
        if ok:
            rep.check(np.allclose(np.asarray(out, float), [0, 200_000, 1_500_000, 2_000_000]),
                      "layer() on test values", "Series.clip(lower=0, upper=limit) applied to (x - retention).")
        claims = R.load_claims()
        for b in ([pb] if pb in ("CLAIM", "OCCURRENCE") else []) + [x for x in ("CLAIM", "OCCURRENCE") if x != pb]:
            res, ok = call(rep, f"apply_programme(basis={b!r})", mod.apply_programme, claims.copy(), basis=b)
            if not ok:
                break
            exp = R.apply_programme(claims, b)
            try:
                res = res.set_index("claim_id").loc[exp["claim_id"]]
                worst = max(np.nanmax(np.abs(res[c].to_numpy(float) - exp[c].to_numpy())) for c in
                            ["qs_ceded", "l1_ceded", "l2_ceded", "net_retained"])
                rep.check(worst < 0.01, f"basis {b}: every claim matches (max abs diff {worst:,.4f}); "
                          f"L1 total {res['l1_ceded'].sum():,.0f}, L2 total {res['l2_ceded'].sum():,.0f}",
                          "Occurrence key = policy_id + loss_date; groupby(...).transform('sum') keeps one row per claim.")
            except Exception as e:  # noqa: BLE001
                rep.fail(f"basis {b}: output shape problem ({type(e).__name__}: {e})",
                         "Return one row per claim with columns claim_id, gross, qs_ceded, net_of_qs, l1_ceded, l2_ceded, net_retained.")
                continue
            t, ok = call(rep, "tie_out", mod.tie_out, res.reset_index())
            if ok:
                rep.check(t is not None and abs(float(t)) < 0.01, f"basis {b}: tie_out = {fmt(t)}",
                          "Return the largest absolute value of gross - (qs + l1 + l2 + net) across claims.")
    return rep.done()


# ------------------------------------------------------------------ P3
def check_3(solution=False):
    rep = Report("reinsurance A / problem 3: reinstatements and the AAL")
    folder, xlsx, py = paths(3, solution)
    wb = open_workbook(rep, xlsx)
    tb = None
    if wb:
        rep.section("Layer terms and assumption")
        named_check(rep, wb, "P3_AAL", R.L1_AAL, "AAL = limit x (1 + number of reinstatements).")
        basis = assumption(rep, wb, "RIP_Basis", ["AMOUNT", "AMOUNT_TIME"],
                           "The slip says '1st @100%, 2nd @50%' and nothing about time.")
        rep.check(bool(wb.v["Layer"]["B15"].value), "basis explained (Layer!B15)", "One line on why.")
        tb = None if basis is None else basis == "AMOUNT_TIME"
    if wb and tb is not None:
        inp = R.p3_inputs()
        det, per = R.aggregate_layer(inp, time_basis=tb)
        refs = det["loss_ref"].tolist()
        n = len(refs)
        rel = 5e-3 if tb else 1e-6
        rep.section("Losses sheet (row by row)")
        try:
            for col, hdr in [("layer_loss", "layer_loss"), ("cum_before", "cum_before"),
                             ("recovered", "recovered (after AAL)"), ("rip", "rip")]:
                got = wb.column("Losses", hdr)[:n]
                bad = first_mismatch(got, det[col].tolist(), refs, rel=rel if col == "rip" else 1e-6)
                if bad is None:
                    rep.ok(f"{hdr} correct on all {n} rows")
                    continue
                k = refs.index(bad[0])
                row = det.iloc[k]
                g = bad[1]
                if col == "cum_before":
                    tot_before = det["layer_loss"].iloc[:k].sum()
                    hint = ("you are accumulating across periods - reset each period: SUMIFS of layer_loss on rows ABOVE "
                            "with the same period." if close(g, tot_before) else
                            "cum_before = layer losses of EARLIER rows in the same period (exclude the current row).")
                elif col == "recovered":
                    hint = ("the AAL bites: recovered = MIN(cum_after, AAL) - MIN(cum_before, AAL)." if close(g, row["layer_loss"])
                            else "recovered = MIN(cum_after, AAL) - MIN(cum_before, AAL).")
                elif col == "rip":
                    flat = R.DEPOSIT_L1 * (row["reinst_1"] + row["reinst_2"]) / R.L1_LIM * row["time_factor"]
                    if close(g, flat, rel):
                        hint = "both reinstatements charged at 100%: the 2nd is at 50%."
                    elif close(g, R.DEPOSIT_L1 * row["recovered"] / R.L1_LIM * row["time_factor"], rel):
                        hint = ("RIP is paid only on amounts that are REINSTATED (the first 2 x limit of recoveries), "
                                "at the rate of the reinstatement band each amount falls into - not on every recovery.")
                    elif tb and close(g, row["rip"] / row["time_factor"], rel):
                        hint = "you chose AMOUNT_TIME but did not apply the time factor."
                    else:
                        hint = ("split each loss's recovery into band 1 (0 to 1 x limit of cumulative recoveries) and band 2 "
                                "(1x to 2x limit); RIP = rate x deposit x band amount / limit (x time factor if AMOUNT_TIME).")
                else:
                    hint = "MIN(L_Lim, MAX(0, net_of_qs - L_Ret)) on the as-if gross x (1 - QS)."
                rep.fail(f"{hdr} for {bad[0]} = {fmt(g)}, expected {fmt(bad[2])}", hint)
        except KeyError as e:
            rep.fail(f"missing column: {e}", "Do not rename headers.")
        rep.section("Summary by period (named cells)")
        ans = R.p3_answers(tb)
        for k, v in ans.items():
            if k == "P3_AAL":
                continue
            if k.startswith("P3_Unrec") and v == 0 and "S2" not in k:
                continue
            h = ("S2 exhausts the AAL: total recoveries cannot exceed 6m." if "S2" in k else
                 "S3 is a single December loss: under AMOUNT_TIME its RIP is tiny." if "S3" in k else
                 "SUMIFS the Losses sheet on period.")
            named_check(rep, wb, k, v, h, rel=rel if "RIP" in k else 1e-6)

    rep.section("Python (starter.py)")
    mod = load_module(rep, py)
    if mod:
        pt = getattr(mod, "TIME_BASIS", None)
        if tb is not None:
            rep.check(pt == tb, f"TIME_BASIS = {pt!r} matches Excel RIP_Basis", "Use the same assumption in both tools.")
        for t in (False, True):
            out, ok = call(rep, f"aggregate_layer(time_basis={t})", mod.aggregate_layer, R.p3_inputs(),
                           R.L1_RET, R.L1_LIM, list(R.REINST_RATES), R.DEPOSIT_L1, t)
            if not ok:
                break
            _, per = R.aggregate_layer(R.p3_inputs(), time_basis=t)
            try:
                out = out.reindex(per.index)
                worst = max(np.nanmax(np.abs(out[c].to_numpy(float) - per[c].to_numpy())) for c in
                            ["layer_loss", "recovered", "unrecovered", "rip"])
                rep.check(worst < (2_000 if t else 1), f"time_basis={t}: every period matches (max abs diff {worst:,.2f})",
                          "groupby('period')['layer_loss'].cumsum() gives cum_after; cum_before = cum_after - layer_loss.")
            except Exception as e:  # noqa: BLE001
                rep.fail(f"time_basis={t}: output shape problem ({e})",
                         "Return a DataFrame indexed by period with columns layer_loss, recovered, unrecovered, rip.")
    return rep.done()


# ------------------------------------------------------------------ P4
def check_4(solution=False):
    rep = Report("reinsurance A / problem 4: burning cost price for Layer 1")
    folder, xlsx, _ = paths(4, solution)
    wb = open_workbook(rep, xlsx)
    if not wb:
        return rep.done()
    rep.section("Switches")
    scen = assumption(rep, wb, "InflScenario", ["Low", "Base", "High"], "Use the dropdown.")
    scen = {"LOW": "Low", "BASE": "Base", "HIGH": "High"}.get(scen or "", None)
    if scen and scen != "Base":
        rep.warn(f"switch saved on {scen}: checks use {scen}, but leave it on Base when you send the file.")
    ex = assumption(rep, wb, "Exclude2020", ["YES", "NO"], "Is lockdown-year 2020 representative of LARGE-loss experience?")
    rep.check(bool(wb.v["Scenario"]["B13"].value), "assumption explained (Scenario!B13)", "One line on why.")
    if not scen or not ex:
        return rep.done()
    excl = ex == "YES"
    rate = R.load_scenarios()[scen]

    rep.section("Scenario wiring")
    m = R.index_map(R.load_index(), rate)
    ws_f, ws_v = wb.f["Index"], wb.v["Index"]
    rows = {ws_v[f"A{r}"].value: r for r in range(2, ws_v.max_row + 1)}
    wired, vals_ok = True, True
    for q in range(1, 5):
        key = f"2026Q{q}"
        r = rows.get(key)
        if r is None:
            wired = False
            continue
        f = ws_f[f"B{r}"].value
        if not (isinstance(f, str) and f.startswith("=")):
            wired = False
        if not close(ws_v[f"B{r}"].value, m[key], 1e-6, 0.005):
            vals_ok = False
    rep.check(wired, "2026 index quarters are formulas (not typed numbers)",
              "Index!B46:B49 should be =2025Q4 index x (1 + Infl_Rate)^(q/4), so flipping the switch re-prices everything.")
    rep.check(vals_ok, f"2026 index values match the {scen} scenario",
              "Infl_Rate = INDEX(rates, MATCH(InflScenario, names, 0)); quarter q of 2026 = index(2025Q4) x (1+rate)^(q/4).")
    named_check(rep, wb, "Infl_Rate", rate, "Look up the selected scenario's rate.", abs_=1e-9)

    rep.section("Years table")
    res = R.burning_cost(scenario=scen, exclude_2020=excl)
    t = res["table"]
    wy = wb.v["Years"]
    for col, letter, h in [("olf", "D", "on-level factor = 2026 rate level / year rate level (2026 includes the planned +5%)."),
                           ("layer_loss", "F", "SUMIFS of the Listing layer_loss by accident year; check the as-if uses 2026Q3."),
                           ("capped", "I", "developed = layer loss x LDF, then MIN(AAL, developed) - develop first, then cap.")]:
        bad = [(y, wy[f"{letter}{i}"].value, t.loc[y, col]) for i, y in enumerate(R.YEARS, start=2)
               if not close(wy[f"{letter}{i}"].value, t.loc[y, col], 1e-6, 0.5 if col != "olf" else 1e-6)]
        rep.check(not bad, f"{col} correct for all years", (f"{bad[0][0]}: got {fmt(bad[0][1])}, expected {fmt(bad[0][2])}. " + h) if bad else "")
    inc = [wy[f"J{i}"].value for i, _ in enumerate(R.YEARS, start=2)]
    rep.check(inc == t["included"].tolist(), "included flags follow Exclude2020", "IF(AND(Exclude2020=\"YES\", year=2020), 0, 1).")

    rep.section("Pricing answers")
    ans = R.p4_answers(excl, scenario=scen)
    hints = {"P4_BC_Rate": "Exposure-weighted: SUM(capped x included) / SUM(on-levelled GNPI x included) - not an average of yearly rates.",
             "P4_ExpectedLoss": "Burning cost rate x 2026 GNPI.",
             "P4_TechPremium": "Expected loss x (1 + risk load) / (1 - brokerage - reinsurer expenses). Brokerage and expenses are % of PREMIUM.",
             "P4_RateOnGNPI": "Technical premium / 2026 GNPI.", "P4_ROL": "Technical premium / limit (2m).",
             "P4_QuoteVsTech": "Quoted / technical - 1 (negative = quote is cheaper than technical)."}
    for k in hints:
        named_check(rep, wb, k, ans[k], hints[k], abs_=0.5 if abs(ans[k]) > 10 else 1e-7)
    rep.section("Scenario table (pasted values)")
    vals = {}
    for s in ["Low", "Base", "High"]:
        k = f"P4_TP_{s}"
        named_check(rep, wb, k, ans[k], f"Set InflScenario to {s}, copy P4_TechPremium, Paste Special > Values here.")
        try:
            vals[s] = wb.named(k)
            f = wb.named_formula(k)
            if isinstance(f, str) and f.startswith("="):
                rep.fail(f"{k} is a formula ({f})", "Paste as a VALUE - a link would just repeat whichever scenario is live.")
        except KeyError:
            pass
    if len(vals) == 3 and all(isinstance(v, (int, float)) for v in vals.values()):
        spread = (vals["High"] - vals["Low"]) / vals["Base"] if vals["Base"] else 0
        rep.check(vals["Low"] < vals["Base"] < vals["High"], f"premium rises with inflation (High-Low spread {spread:.1%} of Base)",
                  "If the three are equal the switch isn't wired through to the as-if losses.")
    return rep.done()


# ------------------------------------------------------------------ P5
def check_5(solution=False):
    rep = Report("reinsurance A / problem 5: retention options")
    folder, xlsx, _ = paths(5, solution)
    wb = open_workbook(rep, xlsx)
    if wb:
        rep.section("Assumption")
        basis = assumption(rep, wb, "LayerBasis", ["FIXED_TOP", "FIXED_LIMIT"],
                           "When the retention moves, does the layer top stay at 3m or does the 2m limit stay?")
        rep.check(bool(wb.v["Inputs"]["B17"].value), "assumption explained (Inputs!B17)", "One line on why.")
        if basis:
            rep.section("Options")
            ans = R.p5_answers(basis)
            hints = {"Limit": "FIXED_TOP: limit = 3m - retention. FIXED_LIMIT: 2m.",
                     "Rec": "Expected recoveries = burning cost rate (developed, AAL-capped, / on-levelled GNPI) x 2026 GNPI.",
                     "Prem": "Same loadings as problem 4: E x (1 + risk load) / (1 - brokerage - expenses).",
                     "NetLR": "(GNPI x plan LR - recoveries) / (GNPI - Layer 1 premium). Both numerator and denominator are net of QS.",
                     "Worst": "Max over accident years of: total net large losses - MIN(option layer loss, AAL) - Layer 2 (capped). As-if, undeveloped."}
            for k, v in ans.items():
                kind = k.split("_")[1]
                named_check(rep, wb, k, v, hints[kind], abs_=0.5 if abs(v) > 10 else 1e-7)
            if basis == "FIXED_LIMIT":
                rep.warn("FIXED_LIMIT: 2m xs 750k stops at 2.75m (gap to Layer 2 at 3m) and 2m xs 1.5m overlaps Layer 2 "
                         "(3m-3.5m). If you keep this basis, say so in the CFO note.")
    rep.section("CFO summary (cfo_summary.md)")
    md = folder / ("solutions/cfo_summary.md" if solution else "cfo_summary.md")
    if not md.exists():
        rep.fail("cfo_summary.md not found", "Write the one-page note in the problem folder.")
    else:
        text = md.read_text(encoding="utf-8", errors="replace")
        words = len(re.findall(r"\b\w+\b", text))
        rep.check("TODO" not in text, "no TODO placeholders left", "Replace every TODO in the template.")
        rep.check(150 <= words <= 550, f"length {words} words (one page = 150-550)",
                  "A CFO page is short: recommendation first, then 3-5 numbers, then caveats.")
        rep.check(all(s in text for s in ["750", "1.5"]), "mentions all three options",
                  "Name each retention option (750k, 1m, 1.5m) with its numbers.")
        rep.warn("Quality of the written note is graded with rubric.md - ask: review reinsurance A 5")
    return rep.done()


CHECKS = {1: check_1, 2: check_2, 3: check_3, 4: check_4, 5: check_5}


def run(n: int, solution: bool = False) -> int:
    R.ensure_data()
    return CHECKS[n](solution)
