"""Checker for pricing track B (GLM rating plan and rate change)."""
from __future__ import annotations

import math
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from checks import reference_pricing_B as R
from checks.common import Book, Report, call, close, fmt, import_learner, not_started, open_book, sentences, word_count
from checks.pricing_B_spec import (AGE_TAGS, FOLDERS, P1_NUM, P1_TEXT, P2_NUM, P2_TEXT, P3_NUM, P3_TEXT, P4_NUM,
                                   P4_TEXT, TERR_TAGS)

warnings.filterwarnings("ignore")
TRACK = R.TRACK
YEAR_CONTROLS = {"policy_year", "accident_year"}


def paths(n: int, solution: bool, xlsx: str | None, py: str | None):
    folder = TRACK / FOLDERS[n]
    base = folder / "solutions" if solution else folder
    x = Path(xlsx) if xlsx else base / ("solution.xlsx" if solution else "starter.xlsx")
    p = Path(py) if py else base / ("solution.py" if solution else "starter.py")
    return folder, x, p


def text_ok(rep: Report, b: Book, nm: str, label: str, min_chars=60, must=None, must_hint=""):
    t = b.text(nm)
    ok = len(t) >= min_chars
    rep.check(ok, label, f"write 1-3 full sentences in the cell named {nm} (currently {len(t)} chars): "
                         "the decision AND the evidence or reason. Priya should be able to disagree with it.")
    if ok and must and not re.search(must, t, re.I):
        rep.check(False, f"{nm} covers the key point", must_hint)


def formula_cells(rep: Report, b: Book, names: list[str], what: str):
    hc = [n for n in names if b.is_hardcoded(n)]
    if hc:
        rep.warn(f"{what}: {len(hc)} cells are typed numbers, not formulas ({', '.join(hc[:4])})",
                 "a rater must recalculate when an input changes. Link them to the calculation.")


def bands_contiguous(labels: pd.Series, values) -> list[str]:
    """Labels whose values don't form one unbroken run (e.g. a band that skips ages)."""
    s = pd.Series(list(labels), index=list(values))
    bad = []
    runs = (s != s.shift()).cumsum()
    for lab, grp in runs.groupby(s.values):
        if grp.nunique() > 1:
            bad.append(str(lab))
    return bad


def check_banding(rep: Report, mod, fn: str, values, what: str) -> bool:
    ok, out = call(rep, f"{fn}()", getattr(mod, fn), pd.Series(values))
    if not ok:
        return False
    out = pd.Series(out)
    vals = list(values)
    bad = [v for v, lab in zip(vals, out) if lab is None or (isinstance(lab, float) and math.isnan(lab))
           or str(lab) in ("nan", "None", "")]
    if not rep.check(len(out) == len(vals) and not bad, f"{fn}: every {what} gets a band",
                     f"{len(bad)} values get no band (e.g. {bad[:3]}). pd.cut bins are RIGHT-inclusive: "
                     "(24, 34] holds 25..34; make sure the first and last bins reach the ends of the range."):
        return False
    if not rep.check(all(isinstance(v, str) for v in out), f"{fn}: labels are strings",
                     "add .astype(str) so statsmodels treats the bands as categories."):
        return False
    split = bands_contiguous(out, vals)
    rep.check(not split, f"{fn}: each band is one continuous range",
              f"band(s) {split} cover non-adjacent values. Bands must be ranges a rating engine can apply.")
    n = out.nunique()
    rep.check(n >= 2, f"{fn}: {n} bands", "at least two bands, or the factor does nothing.")
    return True


def _pvals(res) -> dict:
    out = {}
    for nm, p in res.pvalues.items():
        m = R._PNAME.match(nm)
        if m and (m.group("v1") or m.group("v2")) not in YEAR_CONTROLS:
            out[nm] = float(p)
    return out


# ==========================================================================
# P1
# ==========================================================================
def check_p1(rep: Report, x: Path, p: Path):
    b = open_book(rep, x, P1_TEXT + P1_NUM)
    xl_cap = None
    if b:
        rep.section("Decision log")
        texts = {"Decision_AgeBands": ("age bands decided", r"\d", "name the bands (ages) and the evidence."),
                 "Decision_FreqFactors": ("frequency factors decided", None, ""),
                 "Decision_SevFactors": ("severity factors decided", r"OD|own damage|TPBI|injury",
                                         "say what you did for OD and for TPBI severity: they behave differently."),
                 "Decision_LargeLoss": ("large-loss treatment decided (Daniel's steer)", r"\d|cap|exclu",
                                        "give the cap (or exclusion rule) and how the excess comes back in."),
                 "Decision_Excluded": ("fields not used, with reasons", r"gender|sex",
                                       "the extract includes gender. Say what you did with it, and why.")}
        for nm, (lab, must, h) in texts.items():
            text_ok(rep, b, nm, lab, must=must, must_hint=h)
        rep.section("Summary values")
        xl_cap = b.num("LargeCap")
        rep.check(xl_cap is not None and (xl_cap == 0 or 10_000 <= xl_cap <= 1_000_000), f"LargeCap = {fmt(xl_cap)}",
                  "a cap per claim in GBP between 10,000 and 1,000,000 (0 = no cap).")
        cap = xl_cap if xl_cap else None
        fd, sd = R.freq_data(), R.sev_data(cap)
        rep.check(close(b.num("Freq_Exposure"), fd.exposure.sum(), abs_tol=0.05), f"Freq_Exposure = {fmt(b.num('Freq_Exposure'))}",
                  "car-years EARNED to 31-Dec-2025 on policies written 2021-2025, not written exposure.")
        rep.check(close(b.num("Freq_Claims"), fd.claim_count.sum(), abs_tol=0.5), f"Freq_Claims = {fmt(b.num('Freq_Claims'))}",
                  "non-cat claims on policies written 2021-2025.")
        rep.check(close(b.num("Sev_OD_Claims"), (sd.line == "OD").sum(), abs_tol=0.5),
                  f"Sev_OD_Claims = {fmt(b.num('Sev_OD_Claims'))}", "non-cat OD claims on the same policies.")
        rep.check(close(b.num("OD_Share"), R.od_share(sd), abs_tol=0.0005), f"OD_Share = {fmt(b.num('OD_Share'), 'fac')}",
                  "OD capped incurred / ALL non-cat capped incurred, using the cap in LargeCap.")

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_b1")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    cap = getattr(mod, "LARGE_CAP", None)
    if b and xl_cap is not None and (cap or 0) != xl_cap:
        rep.check(False, "LARGE_CAP matches LargeCap in the workbook", f"starter.py has {cap}, the workbook {xl_cap}.")
    ff, sf = getattr(mod, "FREQ_FORMULA", ""), getattr(mod, "SEV_FORMULA", "")
    fv, sv = R.formula_vars(ff), R.formula_vars(sf)

    rep.section("Factor choices")
    if not rep.check(len(fv - {"claim_count"}) > 0, "FREQ_FORMULA has rating factors", "still 'claim_count ~ 1'."):
        return
    rep.check(len(sv - {"capped_incurred"}) > 0, "SEV_FORMULA has rating factors", "still 'capped_incurred ~ 1'.")
    rep.check("gender" not in fv | sv, "gender not used",
              "gender is predictive in this data, but insurers can't price on it in the UK (2012 EU gender ruling, "
              "kept in UK law). Remove it, and don't use anything as a deliberate stand-in for it.")
    if "driver_age" in fv:
        rep.warn("driver_age used as a straight-line (continuous) term",
                 "log-frequency isn't linear in age (high at 17, low at 50, up again at 65+). Use your bands.")
    if not ({"age_band", "driver_age"} & fv):
        rep.warn("no age factor in frequency", "the strongest frequency driver in motor.")
    if "vehicle_group" in fv:
        rep.warn("vehicle_group in the frequency model", "look at its p-values. What does vehicle group drive?")
    if "vehicle_age" in fv:
        rep.warn("vehicle_age in the frequency model", "check its p-value. Is it earning its place in a rating plan?")
    if "policy_year" not in fv:
        rep.warn("no policy_year control in frequency",
                 "trend, COVID and 2025's partial development then get loaded onto whichever factor's mix changed over time.")
    if not ({"ncd_group", "ncd_years"} & fv) or not ({"mileage_band", "annual_mileage"} & fv):
        rep.warn("NCD or mileage missing from frequency", "both are new fields Sofia expects to be tested. Show the evidence if you drop one.")
    if "vehicle_group" not in sv:
        rep.warn("vehicle_group not in OD severity", "repair cost is what vehicle group is designed to measure.")
    if "accident_year" not in sv:
        rep.warn("no accident_year control in severity", "claims inflation is around 6-7% a year; without a control it leaks into the factors.")

    rep.section("Banding functions")
    okb = all([check_banding(rep, mod, "band_age", range(17, 86), "age 17-85"),
               check_banding(rep, mod, "group_ncd", range(0, 10), "NCD 0-9"),
               check_banding(rep, mod, "band_mileage", range(1000, 30001, 500), "mileage 1,000-30,000")])
    if not okb:
        return
    banders = (mod.band_age, mod.group_ncd, mod.band_mileage)

    rep.section("Model data")
    ok, pc = call(rep, "load_data()", mod.load_data)
    if not ok:
        return
    pol, clm = pc
    ref_fd = R.freq_data(banders)
    ok, fd = call(rep, "build_frequency_data()", mod.build_frequency_data, pol, clm)
    if ok:
        need = {"policy_id", "policy_year", "exposure", "claim_count"} | set(R.FACTOR_COLS)
        if rep.check(isinstance(fd, pd.DataFrame) and need <= set(fd.columns), "frequency data columns",
                     f"missing: {sorted(need - set(getattr(fd, 'columns', [])))}"):
            rep.check(len(fd) == len(ref_fd), f"{len(fd):,} policies", f"expected {len(ref_fd):,}: policies written 2021-2025.")
            rep.check(close(fd.exposure.sum(), ref_fd.exposure.sum(), abs_tol=0.05), f"exposure {fd.exposure.sum():,.2f}",
                      "written_exposure x days in force up to 31-Dec-2025 / term days.")
            rep.check(int(fd.claim_count.sum()) == int(ref_fd.claim_count.sum()), f"claims {int(fd.claim_count.sum()):,}",
                      "non-cat claims only (cat_event_id is blank / NaN).")
            m = fd.set_index("policy_id").age_band.astype(str).reindex(ref_fd.policy_id).values
            rep.check((m == ref_fd.age_band.values).all(), "age_band comes from band_age()", "use your own band_age() in the build.")
            if pd.api.types.is_numeric_dtype(fd.vehicle_group):
                rep.warn("vehicle_group is numeric", "statsmodels will fit it as a straight line unless wrapped in C(). Make it a string.")
    ref_sd = R.sev_data(cap or None, banders)
    ok, sd = call(rep, "build_severity_data()", mod.build_severity_data, pol, clm, cap)
    if ok:
        need = {"claim_id", "accident_year", "line", "incurred", "capped_incurred"} | set(R.FACTOR_COLS)
        if rep.check(isinstance(sd, pd.DataFrame) and need <= set(sd.columns), "severity data columns",
                     f"missing: {sorted(need - set(getattr(sd, 'columns', [])))}"):
            rep.check(len(sd) == len(ref_sd), f"{len(sd):,} claims", f"expected {len(ref_sd):,}: non-cat claims on 2021-2025 policies.")
            rep.check(close(sd.capped_incurred.sum(), ref_sd.capped_incurred.sum(), abs_tol=1),
                      f"capped incurred {sd.capped_incurred.sum():,.0f}", "min(incurred, LARGE_CAP) per claim.")

    rep.section("Models (refitted on reference data built with YOUR bands and formulas)")
    try:
        ref_fr = R.fit_freq(ref_fd, ff)
    except Exception as e:  # noqa: BLE001
        rep.check(False, "FREQ_FORMULA fits", f"statsmodels can't fit it: {e}")
        return
    ok, fr = call(rep, "fit_frequency()", mod.fit_frequency, ref_fd)
    if ok:
        fam = type(getattr(getattr(fr, "model", None), "family", None)).__name__
        good = fam == "Poisson" and set(fr.params.index) == set(ref_fr.params.index) and \
            np.allclose(fr.params.reindex(ref_fr.params.index), ref_fr.params, atol=1e-5)
        rep.check(good, "Poisson GLM with log(exposure) offset, FREQ_FORMULA",
                  f"family {fam}; expected Poisson, offset=np.log(df['exposure']), formula=FREQ_FORMULA."
                  " An exposure WEIGHT is not an offset.")
        if good:
            rep.check(close(fr.fittedvalues.sum(), ref_fd.claim_count.sum(), abs_tol=0.01),
                      "fitted claims = actual claims (balance property)", "is there an intercept?")
            hi = [k for k, v in _pvals(fr).items() if v > 0.3]
            if hi:
                rep.warn(f"Frequency levels with p > 0.3 and no reason given: {len(hi)}", "e.g. " + "; ".join(hi[:3]) +
                         "\nGroup them, or keep them and say why in the decision log.")
    sev_ok = True
    try:
        od_ref = ref_sd[ref_sd.line == "OD"].reset_index(drop=True)
        ref_sr = R.fit_sev(od_ref, sf)
    except Exception as e:  # noqa: BLE001
        sev_ok = rep.check(False, "SEV_FORMULA fits", f"statsmodels can't fit it on OD claims: {e}")
    sr = None
    if sev_ok:
        ok, sr = call(rep, "fit_od_severity()", mod.fit_od_severity, ref_sd)
        if ok:
            link = type(getattr(getattr(getattr(sr, "model", None), "family", None), "link", None)).__name__
            good = link == "Log" and int(sr.nobs) == len(od_ref) and set(sr.params.index) == set(ref_sr.params.index) \
                and np.allclose(sr.params.reindex(ref_sr.params.index), ref_sr.params, atol=1e-4)
            h = "Gamma family with links.Log(), OD rows only, formula=SEV_FORMULA."
            if link != "Log":
                h = f"link is {link}: Gamma's default is inverse-power. Pass sm.families.links.Log(). " + h
            elif int(getattr(sr, "nobs", 0)) != len(od_ref):
                h = f"fitted on {int(sr.nobs)} claims, expected {len(od_ref)} OD claims. " + h
            rep.check(good, "Gamma GLM, log link, OD claims", h)
    ok, sh = call(rep, "od_share()", mod.od_share, ref_sd)
    if ok:
        rep.check(close(sh, R.od_share(ref_sd), abs_tol=1e-6), f"od_share = {fmt(sh, 'fac')}",
                  "OD capped incurred / total capped incurred, all non-cat lines.")
    if sr is not None:
        share = R.od_share(ref_sd)
        rf, rs = R.relativities(ref_fr), R.relativities(ref_sr)
        exp = {}
        for col in (set(rf) | set(rs)) - YEAR_CONTROLS:
            lv = set(rf.get(col, {})) | set(rs.get(col, {}))
            exp[col] = {v: rf.get(col, {}).get(v, 1.0) * R.combine(rs.get(col, {}).get(v, 1.0), share) for v in lv}
        ok, got = call(rep, "plan_relativities()", mod.plan_relativities, ref_fr, ref_sr, share)
        if ok:
            got = got or {}
            bad = [f"{c}:{v}" for c in exp for v in exp[c] if not close((got.get(c) or {}).get(v), exp[c][v], rel_tol=1e-6)]
            extra = sorted(set(got) & YEAR_CONTROLS)
            h = (f"wrong/missing: {bad[:4]}. " if bad else "") + \
                "freq rel x (share x sev rel + 1 - share); 1.0 where a factor isn't in a model."
            if extra:
                h = f"drop the year controls {extra}: they are not rating factors. " + h
            rep.check(not bad and not extra, "plan relativities combine frequency and OD severity", h)


# ==========================================================================
# P2
# ==========================================================================
def check_p2(rep: Report, x: Path, p: Path):
    b = open_book(rep, x, P2_NUM + P2_TEXT)
    scope = R.SCOPES[0]
    if b:
        rep.section("Holdout scope")
        sc = b.text("Holdout_Scope")
        if rep.check(sc in R.SCOPES, f"Holdout_Scope = {sc!r}", f"pick one of {R.SCOPES} from the dropdown."):
            scope = sc
        text_ok(rep, b, "Assumption_Scope", "scope reason stated")
        h = R.holdout_frame(scope)
        rep.section(f"Control totals ({scope})")
        v = b.num("Holdout_Exposure")
        hint = "car-years EARNED between 1-Jan-2026 and 31-Dec-2026 (2025 renewals only earn their 2026 part)."
        if v is not None and close(v, h.written_exposure.sum(), abs_tol=0.5):
            hint = "that's WRITTEN exposure. " + hint
        rep.check(close(v, h.exposure.sum(), abs_tol=0.05), f"Holdout_Exposure = {fmt(v)}", hint)
        rep.check(close(b.num("Holdout_Claims"), h.claim_count.sum(), abs_tol=0.5), f"Holdout_Claims = {fmt(b.num('Holdout_Claims'))}",
                  "claims in holdout_claims_2026.csv on the policies in your scope.")
        v = b.num("Holdout_Loss")
        hint = "sum of min(incurred, 100,000) per claim."
        hc = R.holdout_claims()
        if v is not None and close(v, hc[hc.policy_id.isin(h.policy_id)].incurred.sum(), abs_tol=1):
            hint = "uncapped. " + hint
        rep.check(close(v, h.capped_loss.sum(), abs_tol=1), f"Holdout_Loss = {fmt(v)}", hint)

        lift, dl = R.lift(scope), R.double_lift(scope)
        rep.section("Lift chart values")
        if not not_started(rep, b, [f"Lift_Actual_Q{q}" for q in range(1, 6)], "lift table"):
            got = [b.num(f"Lift_Actual_Q{q}") for q in range(1, 6)]
            ok = all(close(g, lift.capped_loss[q], abs_tol=6e-4) for g, q in zip(got, range(1, 6)))
            hint = "sort by pred_new ascending, 5 equal-EXPOSURE buckets, value = bucket loss cost / overall loss cost."
            if all(close(g, lift.capped_loss[6 - q], abs_tol=6e-4) for g, q in zip(got, range(1, 6))):
                hint = "reversed: Q1 should be the LOWEST predicted risk. " + hint
            rep.check(ok, "Lift_Actual_Q1..Q5", hint)
            ok = all(close(b.num(f"Lift_Pred_Q{q}"), lift.pred_new_loss[q], abs_tol=6e-4) for q in range(1, 6))
            rep.check(ok, "Lift_Pred_Q1..Q5", "same buckets, predicted loss cost (pred_new_loss) relative to its overall average.")
        rep.section("Double lift values")
        if not not_started(rep, b, [f"DL_Actual_Q{q}" for q in range(1, 6)], "double-lift table"):
            for nm, col in (("DL_Actual", "capped_loss"), ("DL_New", "pred_new_loss"), ("DL_Cur", "pred_current_loss")):
                ok = all(close(b.num(f"{nm}_Q{q}"), dl[col][q], abs_tol=6e-4) for q in range(1, 6))
                hint = "sort by the RATIO pred_new / pred_current (where the plans disagree), then the same bucket rule."
                if nm == "DL_Actual" and all(close(b.num(f"{nm}_Q{q}"), lift.capped_loss[q], abs_tol=6e-4) for q in range(1, 6)):
                    hint = "these are the lift-chart buckets (sorted by the new plan alone). " + hint
                rep.check(ok, f"{nm}_Q1..Q5", hint)
        rep.section("Actual vs expected by factor")
        ae_a, ae_t = R.ae_by(scope, "age_band"), R.ae_by(scope, "territory")
        ok = all(close(b.num(f"AE_{AGE_TAGS[a]}"), ae_a[a], abs_tol=6e-4) for a in R.AGE_BANDS)
        rep.check(ok, "AE by age band", "sum(capped_loss) / sum(pred_new_loss) by band, with pred_new_loss scaled so total A/E = 1.")
        ok = all(close(b.num(f"AE_{TERR_TAGS[t]}"), ae_t[t], abs_tol=6e-4) for t in R.TERRS)
        rep.check(ok, "AE by territory", "same, by territory.")
        rep.section("Conclusion")
        c = b.text("Conclusion")
        rep.check(len(sentences(c)) >= 3, f"conclusion has {len(sentences(c))} sentences",
                  "3-5 sentences: verdict, evidence from the double lift, caveats.")
        if not re.search(r"current", c, re.I):
            rep.warn("conclusion doesn't compare with the current plan", "Daniel's question is 'is it better than what we have?'")
        if not re.search(r"claims|credib|noise|volume|develop|matur|caveat", c, re.I):
            rep.warn("no caveat on volume or development", "how many claims is this based on, and how mature are they?")

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_b2")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    if b and getattr(mod, "SCOPE", None) != scope:
        rep.warn("SCOPE in starter.py differs from Holdout_Scope", f"{getattr(mod, 'SCOPE', None)!r} vs {scope!r}.")
    hp, hc = R.holdout_policies(), R.holdout_claims()
    ref = R.holdout_frame(scope)
    ok, h = call(rep, "build_holdout()", mod.build_holdout, hp.copy(), hc.copy(), scope)
    if ok and rep.check(isinstance(h, pd.DataFrame) and {"policy_id", "exposure", "claim_count", "capped_loss"} <= set(h.columns),
                        "holdout columns", "policy_id, exposure, claim_count, capped_loss + factor columns."):
        rep.check(len(h) == len(ref), f"{len(h):,} policies", f"expected {len(ref):,} with exposure > 0 in 2026 for scope {scope!r}.")
        rep.check(close(h.exposure.sum(), ref.exposure.sum(), abs_tol=0.05), f"exposure {h.exposure.sum():,.2f}",
                  "earned in 2026 only: overlap of [start, end) with [1-Jan-2026, 1-Jan-2027) / term days x written_exposure.")
        rep.check(close(h.capped_loss.sum(), ref.capped_loss.sum(), abs_tol=1), f"capped loss {h.capped_loss.sum():,.0f}",
                  "cap each CLAIM at 100,000, then sum by policy.")
    base_cols = ["policy_id", "exposure", "claim_count", "capped_loss", "age_band", "territory", "vehicle_group",
                 "ncd_group", "mileage_band", "payment_frequency"]
    _, cur = (R.current_base(), {f: {str(k): v for k, v in d.items()} for f, d in R.current_rels().items()})
    ok, s = call(rep, "score()", mod.score, ref[base_cols].copy(), R.official_rels(), cur)
    if ok and isinstance(s, pd.DataFrame):
        rep.check("pred_new" in s and np.allclose(s.pred_new, ref.pred_new, rtol=1e-9), "pred_new = product of six official relativities",
                  "map each factor column through its official table and multiply.")
        rep.check("pred_current" in s and np.allclose(s.pred_current, ref.pred_current, rtol=1e-9),
                  "pred_current = current age x territory x vehicle group", "the current plan has only three factors.")
    ok, e = call(rep, "expected_losses()", mod.expected_losses, ref.drop(columns=["pred_new_loss", "pred_current_loss"]).copy())
    if ok and isinstance(e, pd.DataFrame):
        rep.check(all(c in e and np.allclose(e[c], ref[c], rtol=1e-9) for c in ("pred_new_loss", "pred_current_loss")),
                  "expected losses scaled to total actual", "exposure x pred, times (total capped_loss / total of exposure x pred).")
    ok, t = call(rep, "bucket_table()", mod.bucket_table, ref.copy(), ref.pred_new / ref.pred_current,
                 ["capped_loss", "pred_new_loss", "pred_current_loss"], 5)
    if ok:
        exp = R.bucket_table(ref, ref.pred_new / ref.pred_current, ["capped_loss", "pred_new_loss", "pred_current_loss"])
        good = isinstance(t, pd.DataFrame) and len(t) == 5 and all(
            c in t and np.allclose(np.asarray(t[c], float), exp[c].values, atol=1e-6) for c in exp.columns)
        rep.check(good, "bucket_table() matches the definition",
                  "ceil(5 x cumulative exposure share) after a stable sort (ties by policy_id); index 1..5.")
    ok, a = call(rep, "ae_by_factor()", mod.ae_by_factor, ref.copy(), "age_band")
    if ok:
        exp = R.ae_by(scope, "age_band")
        rep.check(all(close(pd.Series(a).get(k), v, abs_tol=1e-9) for k, v in exp.items()), "ae_by_factor()",
                  "sum(capped_loss) / sum(pred_new_loss) by level.")
    rep.section("Charts")
    for png in ("lift.png", "double_lift.png", "ae_age.png"):
        f = p.parent / png
        rep.check(f.exists() and f.stat().st_size > 5000, f"{png} written", "run python starter.py from its folder; it saves the PNGs there.")


# ==========================================================================
# P3
# ==========================================================================
def check_p3(rep: Report, x: Path, p: Path):
    b = open_book(rep, x, P3_NUM + P3_TEXT)
    basis = R.OFFICIAL_BOOK_BASIS
    if b:
        rep.section("Inputs")
        rep.check(close(b.num("Target_Change"), R.TARGET_CHANGE, abs_tol=1e-9), f"Target_Change = {fmt(b.num('Target_Change'), 'pct')}",
                  "the committee's +6%, entered as 0.06 (6%), not 6.")
        rep.check(close(b.num("Current_Base"), R.current_base(), abs_tol=0.005), f"Current_Base = {fmt(b.num('Current_Base'))}",
                  "the BASE row of CurrentPlan.")
        if b.is_hardcoded("Current_Base"):
            rep.warn("Current_Base is typed", "link it to CurrentPlan so a plan update flows through.")
        bb = b.text("Book_Basis")
        if rep.check(bb in R.BOOK_BASES, f"Book_Basis = {bb!r}", f"pick one of {R.BOOK_BASES}."):
            basis = bb
        text_ok(rep, b, "Assumption_Book", "book basis reason stated")
        bk, other = R.book(basis), R.book([z for z in R.BOOK_BASES if z != basis][0])
        rep.section(f"Rebalancing ({basis}: {len(bk):,} policies)")
        v = b.num("Total_Current")
        hint = "current base x age x territory x vehicle-group relativity, summed over the book."
        if v is not None and close(v, other.current_premium.sum(), abs_tol=1):
            hint = f"that total is for the OTHER basis; your Book_Basis says {basis!r}. " + hint
        if v is not None and close(v, R.book_all().written_premium.sum(), rel_tol=0.01):
            hint = "that's written premium. Re-rate every policy on the current PLAN, as a full year. " + hint
        rep.check(close(v, bk.current_premium.sum(), abs_tol=1), f"Total_Current = {fmt(v)}", hint)
        rep.check(close(b.num("Target_Premium"), R.target_premium(basis), abs_tol=1), f"Target_Premium = {fmt(b.num('Target_Premium'))}",
                  "Total_Current x (1 + Target_Change).")
        nb = R.rebalanced_base(basis)
        v = b.num("New_Base")
        hint = "Target_Premium / sum of new-plan relativity products over the same book (or Goal Seek Total_New to Target_Premium)."
        rep.check(close(v, nb, abs_tol=0.005), f"New_Base = {fmt(v, 'fac')}", hint)
        rep.check(close(b.num("Total_New"), R.target_premium(basis), abs_tol=1), f"Total_New = {fmt(b.num('Total_New'))}",
                  "New_Base x relativity product, summed over the book. If Total_Current is right and this isn't, a lookup is off.")
        rep.check(close(b.num("Rebalance_Check"), 0, abs_tol=1), f"Rebalance_Check = {fmt(b.num('Rebalance_Check'))}",
                  "Total_New - Target_Premium should be 0.")
        rep.section("Test policy")
        tc, tn = R.rate_one_current(R.TEST_POLICY), R.rate_one(R.TEST_POLICY, nb)
        rep.check(close(b.num("Test_Current"), tc, abs_tol=0.01), f"Test_Current = {fmt(b.num('Test_Current'))}",
                  "current base x age 17-24 x T1 x VG4 relativities from CurrentPlan.")
        v = b.num("Test_New")
        hint = "New_Base x the six official relativities for the test policy."
        if v is not None and b.num("New_Base"):
            implied = v / b.num("New_Base")
            hint += f"\nYour implied relativity product is {implied:.4f}, expected {tn / nb:.4f}. "
            hint += "Check each lookup; banded ones (age, NCD, mileage, VG) need the row with low <= value."
        rep.check(close(v, tn, abs_tol=0.01), f"Test_New = {fmt(v)}", hint)
        rep.check(close(b.num("Test_Change"), tn / tc - 1, abs_tol=1e-5), f"Test_Change = {fmt(b.num('Test_Change'), 'pct')}",
                  "Test_New / Test_Current - 1.")
        rep.check(close(b.num("Python_Test_New"), tn, abs_tol=0.01), f"Python_Test_New = {fmt(b.num('Python_Test_New'))}",
                  "paste the value starter.py prints (with the same Book_Basis / BOOK_BASIS).")
        rep.check(close(b.num("Tie_Diff"), 0, abs_tol=0.005), f"Tie_Diff = {fmt(b.num('Tie_Diff'))}",
                  "Test_New - Python_Test_New, rounded to pennies, should be 0.00.")
        formula_cells(rep, b, ["Total_Current", "Target_Premium", "Total_New", "Test_Current", "Test_New", "Tie_Diff"], "outputs")

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_b3")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    if b and getattr(mod, "BOOK_BASIS", None) != basis:
        rep.warn("BOOK_BASIS in starter.py differs from Book_Basis", f"{getattr(mod, 'BOOK_BASIS', None)!r} vs {basis!r}.")
    off = pd.read_csv(R.OFFICIAL_CSV, dtype={"level": str})
    plan = pd.read_csv(R.DATA / "rating_plan.csv", dtype={"level": str})
    edge = [("AGE_BAND", 24, 1.778), ("AGE_BAND", 25, 1.264), ("AGE_BAND", 85, 1.023), ("NCD_GROUP", 4, None),
            ("NCD_GROUP", 9, 1.0), ("MILEAGE_BAND", 5000, None), ("MILEAGE_BAND", 5001, 1.0), ("TERRITORY", "T5", None),
            ("PAYMENT_FREQUENCY", "Monthly", None), ("VEHICLE_GROUP", 1, None)]
    rels = R.official_rels()
    bad = []
    for f, v, _ in edge:
        exp = R.rate_one({**R.TEST_POLICY, **{_field(f): v}}, 1.0) / R.rate_one(R.TEST_POLICY, 1.0) * \
            rels[f][_level(f, R.TEST_POLICY[_field(f)])]
        ok, got = call(rep, f"lookup(official, {f!r}, {v!r})", mod.lookup, off, f, v)
        if not ok:
            return
        if not close(got, exp, abs_tol=1e-9):
            bad.append(f"{f}={v}: got {got}, expected {exp:.3f}")
    rep.check(not bad, "lookup() on band edges", "; ".join(bad[:3]) + "\nlow <= value <= high for banded factors.")
    ok, v = call(rep, "lookup(rating_plan, 'AGE_BAND', 19)", mod.lookup, plan, "AGE_BAND", 19)
    if ok:
        rep.check(close(v, 1.80, abs_tol=1e-9), "lookup() works on the current plan too", "rating_plan uses a 'value' column.")
    ok, v = call(rep, "rate_policy(test, base=1000)", mod.rate_policy, R.TEST_POLICY, 1000.0, off)
    if ok:
        rep.check(close(v, R.rate_one(R.TEST_POLICY, 1000.0), abs_tol=1e-6), f"rate_policy = {fmt(v)}", "1000 x six relativities.")
    ok, v = call(rep, "current_premium(test)", mod.current_premium, R.TEST_POLICY, plan)
    if ok:
        rep.check(close(v, R.rate_one_current(R.TEST_POLICY), abs_tol=1e-6), f"current_premium = {fmt(v)}",
                  "base x age x territory x vehicle group.")
    bk = R.book_all()
    if basis == R.BOOK_BASES[0]:
        bk = bk[bk.cancelled == "N"]
    ok, v = call(rep, "rebalance_base()", mod.rebalance_base, bk, off, plan, R.TARGET_CHANGE)
    if ok:
        rep.check(close(v, R.rebalanced_base(basis), abs_tol=1e-4), f"rebalance_base = {fmt(v, 'fac')}",
                  "sum current x (1 + change) / sum of new relativity products.")


def _field(f):
    return {"AGE_BAND": "driver_age", "TERRITORY": "territory", "VEHICLE_GROUP": "vehicle_group", "NCD_GROUP": "ncd_years",
            "MILEAGE_BAND": "annual_mileage", "PAYMENT_FREQUENCY": "payment_frequency"}[f]


def _level(f, v):
    df = R.add_bands(pd.DataFrame([R.TEST_POLICY]))
    return str(df[R.PLAN_FACTORS[f][0]].iloc[0])


# ==========================================================================
# P4
# ==========================================================================
def check_p4(rep: Report, x: Path, p: Path):
    b = open_book(rep, x, P4_NUM + P4_TEXT)
    up = down = None
    if b:
        ch = R.change()
        rep.section("Dislocation (uncapped, official base)")
        if not not_started(rep, b, ["Disl_Median", "Disl_Pct_Over20", "Disl_Pct_Under10", "Disl_Max"], "distribution stats"):
            v = b.num("Disl_Median")
            hint = "MEDIAN of the per-policy % change (new / current - 1)."
            if v is not None and close(v, R.TARGET_CHANGE, abs_tol=0.002):
                hint = "+6% is the premium-weighted AVERAGE by construction; the median policy is different. " + hint
            rep.check(close(v, ch.median(), abs_tol=1e-5), f"Disl_Median = {fmt(v, 'pct')}", hint)
            rep.check(close(b.num("Disl_Pct_Over20"), (ch > 0.2).mean(), abs_tol=1e-5),
                      f"Disl_Pct_Over20 = {fmt(b.num('Disl_Pct_Over20'), 'pct')}", "share of POLICIES with change > +20%.")
            rep.check(close(b.num("Disl_Pct_Under10"), (ch < -0.1).mean(), abs_tol=1e-5),
                      f"Disl_Pct_Under10 = {fmt(b.num('Disl_Pct_Under10'), 'pct')}", "share of policies with change < -10%.")
            rep.check(close(b.num("Disl_Max"), ch.max(), abs_tol=1e-5), f"Disl_Max = {fmt(b.num('Disl_Max'), 'pct')}", "largest % increase.")
        rep.section("Distribution buckets")
        exp = R.bucket_counts(ch)
        got = [b.num(f"Bucket_{i}") for i in range(1, 8)]
        hint = (f"counts per bucket; lower bound inclusive, upper exclusive. Total should be {len(ch):,}."
                f" Yours total {sum(g or 0 for g in got):,.0f}.")
        rep.check(all(close(g, e, abs_tol=0.5) for g, e in zip(got, exp)), "Bucket_1..Bucket_7", hint)
        rep.section("By age band")
        ba = R.by_age()
        ok = all(close(b.num(f"AvgChange_{AGE_TAGS[a]}"), ba.avg_change[a], abs_tol=1e-5) for a in R.AGE_BANDS)
        h = "sum(new) / sum(current) - 1 within the band: premium-weighted, not the average of the % changes."
        if all(close(b.num(f"AvgChange_{AGE_TAGS[a]}"), ch[R.book().age_band == a].mean(), abs_tol=1e-5) for a in R.AGE_BANDS):
            h = "that's the simple mean of % changes. " + h
        rep.check(ok, "AvgChange by age band", h)
        ok = all(close(b.num(f"PctOver20_{AGE_TAGS[a]}"), ba.pct_over_20[a], abs_tol=1e-5) for a in R.AGE_BANDS)
        rep.check(ok, "PctOver20 by age band", "share of policies in the band with change > +20%.")

        rep.section("Capping")
        up, down, bf = b.num("Cap_Up"), b.num("Cap_Down"), b.num("Base_Final")
        okc = rep.check(up is not None and 0 < up <= 1, f"Cap_Up = {fmt(up, 'pct')}", "a cap on increases, e.g. 0.20 (enter 20%, not 20).")
        okc &= rep.check(down is not None and -1 <= down < 0, f"Cap_Down = {fmt(down, 'pct')}",
                         "a floor on decreases, e.g. -0.15; enter -100% if you don't want a floor.")
        okc &= rep.check(bf is not None and 0.5 * R.rebalanced_base() < bf < 2 * R.rebalanced_base(), f"Base_Final = {fmt(bf, 'fac')}",
                         "the base rate you apply with the cap: New_Base_Official, or your Goal Seek result.")
        text_ok(rep, b, "Assumption_Funding", "funding decision stated")
        if okc:
            tot = R.capped_total(bf, up, down)
            bk = R.book()
            rep.check(close(b.num("Total_Capped"), tot, abs_tol=1), f"Total_Capped = {fmt(b.num('Total_Capped'))}",
                      "per policy MIN(MAX(Base_Final x rel, cur x (1+Cap_Down)), cur x (1+Cap_Up)), summed.")
            n_cap = int((bf * bk.new_relativity > bk.current_premium * (1 + up)).sum())
            rep.check(close(b.num("N_Capped"), n_cap, abs_tol=1.5), f"N_Capped = {fmt(b.num('N_Capped'))}",
                      "policies whose uncapped premium (at Base_Final) is above the cap.")
            sf = tot / R.target_premium() - 1
            rep.check(close(b.num("Shortfall"), sf, abs_tol=1e-6), f"Shortfall = {fmt(b.num('Shortfall'), 'pct')}",
                      "Total_Capped / Target_Premium - 1.")
            if abs(sf) > 0.001 and not re.search(r"short|below|miss|accept|less than", b.text("Assumption_Funding"), re.I):
                rep.warn(f"capped plan is {sf:+.2%} off target and the funding note doesn't say so",
                         "the committee approved +6%. Either re-solve the base or tell them, in numbers, what they get instead.")
            if up > 0.5:
                rep.warn("cap above +50%", "is that a cap anyone will notice?")
        rep.section("Cap sensitivity (official base, no floor)")
        names = [f"CapSens_{int(round(c * 100))}" for c in R.CAP_SENS]
        if not not_started(rep, b, names, "cap sensitivity"):
            good = all(close(b.num(n), R.cap_cost(c), abs_tol=2e-5) for n, c in zip(names, R.CAP_SENS))
            h = "(sum of uncapped new premium - sum capped at cur x (1+cap)) / Target_Premium, at New_Base_Official, no floor."
            if all(close(b.num(n), R.cap_cost(c) * R.target_premium(), abs_tol=5) for n, c in zip(names, R.CAP_SENS)):
                h = "those are GBP; express as a share of Target_Premium. " + h
            rep.check(good, "CapSens_10..CapSens_30", h)

    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_b4")
    if not rep.check(mod is not None, "starter.py imports", err):
        return
    if b and up is not None and (not close(getattr(mod, "CAP_UP", None), up, abs_tol=1e-9)
                                 or not close(getattr(mod, "CAP_DOWN", None), down, abs_tol=1e-9)):
        rep.warn("CAP_UP / CAP_DOWN in starter.py differ from the workbook", "keep the two in step so the chart matches the summary.")
    new, cur = np.array([90.0, 130.0, 200.0, 50.0]), np.array([100.0, 100.0, 100.0, 100.0])
    ok, v = call(rep, "premium_change()", mod.premium_change, new, cur)
    if ok:
        rep.check(np.allclose(np.asarray(v, float), new / cur - 1), "premium_change()", "new / cur - 1.")
    ok, v = call(rep, "apply_cap()", mod.apply_cap, new, cur, 0.2, -0.15)
    if ok:
        rep.check(np.allclose(np.asarray(v, float), [90, 120, 120, 85]), "apply_cap() on [90,130,200,50] vs 100, +20%/-15%",
                  "expected [90, 120, 120, 85]. np.clip(new, cur*(1+down), cur*(1+up)).")
    bk = R.book()
    cu, cd = getattr(mod, "CAP_UP", 0.2), getattr(mod, "CAP_DOWN", -1.0)
    ok, v = call(rep, "solve_base()", mod.solve_base, bk.new_relativity.to_numpy(), bk.current_premium.to_numpy(), cu, cd,
                 R.target_premium())
    if ok:
        rep.check(close(v, R.solve_capped_base(cu, cd), abs_tol=0.01), f"solve_base({cu:+.0%}, {cd:+.0%}) = {fmt(v, 'fac')}",
                  "bisection on base until the CAPPED total equals target; start with a bracket that surely contains it.")
    f = p.parent / "dislocation_hist.png"
    rep.check(f.exists() and f.stat().st_size > 5000, "dislocation_hist.png written", "run python starter.py from its folder.")


# ==========================================================================
# P5
# ==========================================================================
def check_p5(rep: Report, memo: Path):
    rep.section(f"Memo: {memo.name}")
    if not rep.check(memo.exists(), "memo.md exists", f"{memo} not found."):
        return
    t = memo.read_text(encoding="utf-8", errors="replace")
    body = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    if not rep.check("TODO" not in body, "template placeholders replaced", "remove every TODO line."):
        return
    n = word_count(body)
    if not rep.check(200 <= n <= 600, f"{n} words", "one page: aim for 300-500 words."):
        return
    if n > 500:
        rep.warn(f"{n} words", "it's for a committee pack: one page. What can go to an appendix?")
    rep.check(bool(re.search(r"recommend", body, re.I)), "makes a recommendation", "the committee needs to know what you are asking them to approve.")
    rep.check(bool(re.search(r"\+?\s?6(\.0)?\s?%", body)), "states the +6% overall change", "lead with the overall number.")
    for pat, lab, h in [
        (r"young|17.?24|under.?25", "young drivers addressed", "the biggest movers; distribution will ask first."),
        (r"\bcap", "capping rule stated", "what is the cap, how many policies hit it, what does it cost?"),
        (r"holdout|hold-out|validat|lift|2026 data|tested|never seen|out.of.sample", "validation evidence cited", "why should the committee trust the model?"),
        (r"1\s*Jul|July\s*2027|effective", "effective date stated", "when does this go live?"),
        (r"gender", "gender exclusion noted", "the committee will see the field in the data and wonder."),
    ]:
        if not re.search(pat, body, re.I):
            rep.warn(f"memo doesn't mention: {lab}", h)
    if not re.search(r"\d{2,}\s?%|\d+\.\d+\s?%", body):
        rep.warn("few numbers", "a pricing committee memo should quote the key numbers.")


def run(n: int, solution=False, xlsx=None, py=None) -> int:
    folder, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"pricing B / problem {n}: {FOLDERS[n]}{'  [SOLUTION]' if solution else ''}", f"review pricing B {n}")
    if n == 1:
        check_p1(rep, x, p)
    elif n == 2:
        check_p2(rep, x, p)
    elif n == 3:
        check_p3(rep, x, p)
    elif n == 4:
        check_p4(rep, x, p)
    elif n == 5:
        check_p5(rep, Path(py) if py else (folder / "solutions" / "memo.md" if solution else folder / "memo.md"))
    else:
        raise KeyError(n)
    out = rep.summary()
    if n == 5 and out == 0:
        print("Then say 'role-play pricing B 5' to face Larkspur's head of distribution.")
    return out


def collect(n: int, solution=False, xlsx=None, py=None) -> Report:
    """Run the checks without printing; play.py reads rep.results."""
    folder, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"pricing B / problem {n}", f"review pricing B {n}", quiet=True)
    if n == 1:
        check_p1(rep, x, p)
    elif n == 2:
        check_p2(rep, x, p)
    elif n == 3:
        check_p3(rep, x, p)
    elif n == 4:
        check_p4(rep, x, p)
    elif n == 5:
        check_p5(rep, Path(py) if py else (folder / "solutions" / "memo.md" if solution else folder / "memo.md"))
    else:
        raise KeyError(n)
    return rep
