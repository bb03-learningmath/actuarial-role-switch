"""Checker for capital track A (reserve risk)."""
from __future__ import annotations

import re
import tempfile
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from checks import reference_capital_A as R
from checks.capital_A_spec import (CV_BASES, FOLDERS, GOAL_SEEK_TARGET, RESERVE_BASES, TAIL_SCENARIOS, TOL,
                                   TRACK)
from checks.common import Book, Report, call, close, fmt, import_learner, not_started, open_book, sentences, word_count

warnings.filterwarnings("ignore", category=RuntimeWarning)
Y = R.YEARS
COLS = "BCDEFGH"


def paths(n: int, solution: bool, xlsx: str | None, py: str | None):
    folder = TRACK / FOLDERS[n]
    base = folder / "solutions" if solution else folder
    x = Path(xlsx) if xlsx else base / ("solution.xlsx" if solution else "starter.xlsx")
    p = Path(py) if py else base / ("solution.py" if solution else "starter.py")
    return folder, base, x, p


def text_ok(rep: Report, b: Book, nm: str, label: str, min_chars=60, must=None, must_hint=""):
    t = b.text(nm)
    ok = len(t) >= min_chars and (must is None or re.search(must, t, re.I))
    rep.check(bool(ok), label,
              f"write 1-3 full sentences in the cell named {nm} (currently {len(t)} chars). "
              "State the assumption AND why; Sam should be able to disagree with it." + (f"\n{must_hint}" if must_hint else ""))


def hardcode_warn(rep: Report, b: Book, names: list[str]):
    hc = [n for n in names if b.is_hardcoded(n)]
    if hc:
        rep.warn(f"{len(hc)} cells are typed numbers, not formulas ({', '.join(hc[:4])}{'...' if len(hc) > 4 else ''})",
                 "these should be formulas so the exhibit updates when inputs change.")


def as_triangle(obj) -> pd.DataFrame | None:
    """Coerce a learner triangle to AY x age floats (index/columns as ints)."""
    if not isinstance(obj, pd.DataFrame):
        return None
    t = obj.copy()
    try:
        t.index = [int(i) for i in t.index]
        t.columns = [int(float(c)) for c in t.columns]
    except (TypeError, ValueError):
        return None
    return t.astype(float)


def same_tri(a: pd.DataFrame, b: pd.DataFrame, tol=0.01) -> bool:
    if list(a.index) != list(b.index) or list(a.columns) != list(b.columns):
        return False
    na, nb = a.isna().values, b.isna().values
    if not (na == nb).all():
        return False
    return bool(np.all(np.abs(a.values[~na] - b.values[~nb]) <= tol))


def tri_from_sheet(b: Book, sheet: str, top: int) -> pd.DataFrame:
    rows = []
    for i in range(len(Y)):
        row = []
        for j in range(len(R.AGES)):
            v = b.cell(sheet, f"{COLS[j]}{top + i}")
            row.append(float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else np.nan)
        rows.append(row)
    return pd.DataFrame(rows, index=Y, columns=R.AGES)


# ==========================================================================
# P1
# ==========================================================================
def check_p1(rep: Report, x: Path, p: Path):
    ref = R.reference_p1()
    tri_ref, cl_ref = ref["tri"], ref["cl"]
    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_cap_p1")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, df = call(rep, "load_paid_valuations()", mod.load_paid_valuations)
        if ok:
            n_exp = len(R.valuations())
            good = isinstance(df, pd.DataFrame) and len(df) == n_exp and {"loss_date", "cat_event_id"} <= set(df.columns)
            rep.check(good, f"load_paid_valuations(): {len(df) if isinstance(df, pd.DataFrame) else '?'} rows "
                            "with loss_date and cat_event_id",
                      f"expected {n_exp:,} rows (one per row of claim_valuations.csv) and the two claim columns. "
                      "More rows means the merge duplicated something: merge claims' [claim_id, loss_date, cat_event_id] "
                      "on claim_id, how='left'.")
            if good:
                ok, tri = call(rep, "build_paid_triangle(df)", mod.build_paid_triangle, df)
                t = as_triangle(tri) if ok else None
                if ok:
                    if t is not None and same_tri(t, tri_ref):
                        rep.check(True, "paid triangle: 28 known cells match, future cells NaN")
                    else:
                        h = ("doesn't match the ex-cat cumulative paid triangle (index 2019..2025, columns 12..84, "
                             "future cells NaN).")
                        if t is not None:
                            cands = {
                                "includes cat claims: keep only rows where cat_event_id is blank (NaN after read_csv).":
                                    R.triangle("paid", exclude_cat=False),
                                "that's the INCURRED triangle; capital P1 uses paid_to_date.": R.triangle("incurred"),
                            }
                            for msg, c in cands.items():
                                if same_tri(t, c):
                                    h = msg
                            if list(t.columns) == [0, 12, 24, 36, 48, 60, 72]:
                                h = "ages are off by 12: the 31 Dec of the accident year is age 12, so age = (VY - AY + 1) x 12."
                            elif t.shape == tri_ref.shape and (t.fillna(0) == 0).values.sum() > 21:
                                h = "future cells hold 0; they must be NaN or the factors will be wrong (reindex, don't fillna)."
                            elif t.shape == tri_ref.shape and same_tri(t.cumsum(axis=1).where(t.notna()), tri_ref):
                                h = "looks incremental; paid_to_date is already cumulative, so don't diff it."
                        rep.check(False, "paid triangle", h)
        ok, f = call(rep, "ata_factors(official triangle)", mod.ata_factors, tri_ref.copy())
        if ok:
            f = list(np.asarray(f, dtype=float)) if f is not None else []
            good = len(f) == 6 and np.allclose(f, ref["ldfs"], rtol=1e-10)
            h = "6 volume-weighted factors: SUM(next age) / SUM(this age) over the AYs that have BOTH ages."
            if len(f) == 6:
                simple = [float((tri_ref.iloc[:, j + 1] / tri_ref.iloc[:, j]).mean()) for j in range(6)]
                if np.allclose(f, simple, rtol=1e-10):
                    h = "that's the simple average of link ratios; the reserving team uses volume-weighted. " + h
                elif not np.isclose(f[0], ref["ldfs"][0], rtol=1e-6):
                    h = "the denominator probably includes the diagonal AY, which has no next-age value. " + h
            rep.check(good, f"ata_factors: {[round(float(v), 4) for v in f]}", h)
        ok, cl = call(rep, "chain_ladder(official triangle, official LDFs, tail=1.030)", mod.chain_ladder,
                      tri_ref.copy(), list(ref["ldfs"]), 1.030)
        if ok:
            need = {"latest", "cdf", "ultimate", "reserve"}
            if rep.check(isinstance(cl, pd.DataFrame) and need <= set(cl.columns), "chain_ladder returns latest/cdf/ultimate/reserve",
                         "return a DataFrame indexed by AY with those four columns."):
                cl = cl.copy()
                cl.index = [int(i) for i in cl.index]
                d_ult = (cl["ultimate"].reindex(Y) - cl_ref.ultimate).abs().max()
                h = "ultimate = latest x CDF, CDF = product of the LDFs from the AY's age onwards x tail."
                alt = R.chain_ladder(tri_ref, ref["ldfs"], 1.0)
                if (cl["ultimate"].reindex(Y) - alt.ultimate).abs().max() < 0.01:
                    h = "matches the chain ladder WITHOUT the tail: the tail argument must multiply every CDF."
                rep.check(d_ult < 0.01, f"ultimates match to the penny (max diff {d_ult:,.4f})", h)
                d_res = abs(float(cl["reserve"].sum()) - ref["reserve_total"])
                rep.check(d_res < 0.01, f"total reserve {float(cl['reserve'].sum()):,.2f}", "reserve = ultimate - latest paid.")

    names = ([f"PY_Ult_{y}" for y in Y] + [f"PY_Res_{y}" for y in Y] +
             ["Recon_Tri_AbsDiff", "Recon_Ult_AbsDiff", "PY_Res_Total", "Recon_Res_Diff",
              "Client_Tail", "Client_Reserve_Total", "Client_IBNR_Total",
              "Reserve_Basis", "Reserve_Answer", "Assumption_Reserve"])
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Client_CL (the client's file)")
    if not close(b.num("Client_Tail"), R.BOOKED_TAIL, abs_tol=1e-12) or not close(b.num("Client_Reserve_Total"), ref["reserve_total"], abs_tol=0.01):
        rep.warn("Client_CL has been changed (tail or total reserve differs from the reserving team's file)",
                 "you reconcile TO the client's model; you don't edit it. git checkout the starter if needed.")
    else:
        rep.info(f"Client_CL intact: total reserve {ref['reserve_total']:,.2f} at tail {R.BOOKED_TAIL:.3f}")
    rep.section("Recon sheet")
    t = tri_from_sheet(b, "Recon", 5)
    if t.isna().values.all():
        rep.check(False, "Python triangle pasted into Recon!B5:H11", "empty: run starter.py and paste the values.")
    else:
        rep.check(same_tri(t, tri_ref, tol=1), "pasted triangle matches (within GBP 1 per cell, future cells blank)",
                  "compare with Client_CL!B5:H11. A whole column shifted means ages are off; a row too high in 2021/2024 means cat claims are in.")
    if not not_started(rep, b, [f"PY_Ult_{y}" for y in Y], "Python ultimates"):
        bad = [y for y in Y if not close(b.num(f"PY_Ult_{y}"), float(cl_ref.ultimate[y]), abs_tol=1)]
        rep.check(not bad, "PY_Ult_2019..2025 within GBP 1 of the client's ultimates",
                  f"off for AY {', '.join(map(str, bad))}. Did you run chain_ladder with tail=1.030 as in Client_CL!B23?")
        bad = [y for y in Y if not close(b.num(f"PY_Res_{y}"), float(cl_ref.reserve[y]), abs_tol=1)]
        rep.check(not bad, "PY_Res_2019..2025 within GBP 1", f"off for AY {', '.join(map(str, bad))}.")
    for nm, lab in (("Recon_Tri_AbsDiff", "triangle"), ("Recon_Ult_AbsDiff", "ultimates"), ("Recon_Res_Diff", "total reserve")):
        v = b.num(nm)
        rep.check(v is not None and abs(v) < 1 and isinstance(b.raw(nm), str), f"{nm} = {fmt(v)} (formula, |value| < 1)",
                  f"build {nm} as a formula comparing your pasted {lab} with Client_CL "
                  "(e.g. SUMPRODUCT(ABS(range1 - range2)) for a block). A typed 0 proves nothing.")
    rep.section("Reserve basis (deliberate ambiguity)")
    basis = b.text("Reserve_Basis")
    if rep.check(basis in RESERVE_BASES, f"Reserve_Basis = {basis or 'blank'}", f"pick one of: {', '.join(RESERVE_BASES)}."):
        exp = ref["reserve_total"] if basis == "Total outstanding" else ref["ibnr_total"]
        rep.check(close(b.num("Reserve_Answer"), exp, abs_tol=1), f"Reserve_Answer = {fmt(b.num('Reserve_Answer'))} on a {basis.lower()} basis",
                  "total outstanding = ultimate - paid; IBNR = ultimate - incurred (paid + case). Both are in Client_CL.")
        if basis == "IBNR only":
            rep.warn("IBNR-only basis chosen", "reserve risk applies to every pound still to be paid, case reserves included. "
                     "Be ready to defend this to Sam.")
    text_ok(rep, b, "Assumption_Reserve", "assumption stated", must=r"outstanding|IBNR|case",
            must_hint="say which basis and why (mention outstanding / IBNR / case reserves).")


# ==========================================================================
# P2
# ==========================================================================
def check_p2(rep: Report, x: Path, p: Path):
    tri = R.paid_tri()
    f = R.ata_factors(tri)
    mk = R.mack(tri)
    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_cap_p2")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, s2 = call(rep, "sigma2(tri, ldfs)", mod.sigma2, tri.copy(), list(f))
        s2_ok = False
        if ok:
            s2 = np.asarray(s2, dtype=float)
            s2_ok = s2.shape == (6,) and np.allclose(s2, mk["sigma2"], rtol=1e-8)
            h = "sigma2[j] = sum_i C[i,j] (C[i,j+1]/C[i,j] - f[j])^2 / (k - 1), k = AYs with both ages; last one extrapolated."
            if s2.shape == (6,):
                if np.isnan(s2[-1]) or s2[-1] == 0:
                    h = "the 72-84 period has one link ratio, so (k-1)=0: use Mack's extrapolation min(s4^2/s3, s3, s4)."
                elif np.allclose(s2[:5], mk["sigma2"][:5], rtol=1e-8):
                    h = "periods 12-72 are right; the last one should be min(sigma2[4]^2/sigma2[3], sigma2[3], sigma2[4])."
                elif np.allclose(s2[:4], mk["sigma2"][:4] * np.array([5, 4, 3, 2]) / np.array([6, 5, 4, 3]), rtol=1e-6):
                    h = "looks like you divided by k instead of k - 1."
            rep.check(s2_ok, f"sigma2 = {np.round(s2, 2).tolist() if s2.shape == (6,) else s2}", h)
        s2_use = mk["sigma2"].copy()
        ok, se = call(rep, "mack_se_by_ay(tri, ldfs, official sigma2)", mod.mack_se_by_ay, tri.copy(), list(f), s2_use.copy())
        if ok:
            se = pd.Series(np.asarray(se, dtype=float), index=Y) if not isinstance(se, pd.Series) else se.astype(float)
            se.index = [int(i) for i in se.index]
            d = (se.reindex(Y) - mk["se"]).abs().max()
            h = "mse[i] = U[i]^2 x sum over AY i's future periods of s2[j]/f[j]^2 x (1/C_hat[i,j] + 1/S[j]); SE = sqrt."
            # diagnose: missing parameter term
            C_hat = R._projected(tri, f)
            n = 7
            po = []
            for i in range(n):
                js = range(n - 1 - i, n - 1)
                po.append(np.sqrt(C_hat[i, -1] ** 2 * sum(s2_use[j] / f[j] ** 2 / C_hat[i, j] for j in js)))
            if np.allclose(se.reindex(Y).values, po, atol=1):
                h = "that's process error only: add the parameter-error term 1/S[j] inside the bracket."
            rep.check(d < 1, f"SE by AY (max diff {d:,.2f})", h)
        ok, tot = call(rep, "mack_se_total(tri, ldfs, official sigma2)", mod.mack_se_total, tri.copy(), list(f), s2_use.copy())
        if ok:
            h = "add the covariance term: 2 U_i U_k sum_j s2[j]/f[j]^2/S[j] for every pair i < k."
            if close(tot, mk["se_total_indep"], abs_tol=1):
                h = "that's sqrt(sum of squares), which treats the AYs as independent. " + h
            rep.check(close(tot, mk["se_total"], abs_tol=1), f"total SE = {fmt(tot)}", h)

    names = ([f"SE_{y}" for y in Y] + [f"CV_{y}" for y in Y[1:]] +
             ["SE_Total", "CV_Total", "CV_Basis", "SE_SqrtSumSq", "SE_Correlation_Effect", "Assumption_CV", "Explain_Mack"])
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Mack sheet")
    if not not_started(rep, b, [f"SE_{y}" for y in Y] + ["SE_Total"], "Mack SEs"):
        bad = [y for y in Y if not close(b.num(f"SE_{y}"), float(mk["se"][y]), abs_tol=1)]
        rep.check(not bad, "SE_2019..2025 pasted (within GBP 1)", f"off for AY {', '.join(map(str, bad))}: paste from your Python run.")
        rep.check(close(b.num("SE_Total"), mk["se_total"], abs_tol=1), f"SE_Total = {fmt(b.num('SE_Total'))}",
                  "paste mack_se_total().")
    basis = b.text("CV_Basis")
    cl = mk["cl"]
    if rep.check(basis in CV_BASES, f"CV_Basis = {basis or 'blank'}", f"pick one of: {', '.join(CV_BASES)}."):
        den = cl.reserve if basis == "Reserve" else cl.ultimate
        bad = [y for y in Y[1:] if not close(b.num(f"CV_{y}"), float(mk["se"][y] / den[y]), rel_tol=1e-4)]
        rep.check(not bad, f"CV by AY on a {basis.lower()} basis", f"off for AY {', '.join(map(str, bad))}: SE / {basis.lower()}.")
        rep.check(close(b.num("CV_Total"), mk["se_total"] / den.sum(), rel_tol=1e-4), f"CV_Total = {fmt(b.num('CV_Total'), 'pct')}",
                  f"total SE / total {basis.lower()}.")
        if basis == "Ultimate":
            rep.warn("CV on ultimate", "for capital, the uncertainty is in the unpaid part. Ultimate-based CVs make old years look certain.")
    rep.check(close(b.num("SE_SqrtSumSq"), mk["se_total_indep"], abs_tol=1), f"SE_SqrtSumSq = {fmt(b.num('SE_SqrtSumSq'))}",
              "=SQRT(SUMSQ(AY SEs)).")
    v = b.num("SE_Correlation_Effect")
    rep.check(close(v, mk["se_total"] - mk["se_total_indep"], abs_tol=2) and v > 0,
              f"SE_Correlation_Effect = {fmt(v)} (> 0)",
              "total SE minus sqrt(sum of squares). It's positive because all AYs share the same estimated factors.")
    hardcode_warn(rep, b, [f"CV_{y}" for y in Y[1:]] + ["CV_Total", "SE_SqrtSumSq"])
    rep.section("Written parts")
    text_ok(rep, b, "Assumption_CV", "CV basis assumption stated", must=r"reserve|ultimate")
    t = b.text("Explain_Mack")
    ns = len(sentences(t))
    rep.check(ns == 2 and len(t) >= 150, f"Explain_Mack: {ns} sentence(s), {len(t)} chars",
              "exactly two sentences: one on what Mack captures, one on what it doesn't.")
    rep.check(bool(re.search(r"estimat|parameter|process|random|volatil|nois", t, re.I)),
              "says what Mack captures (estimation/parameter and process/random variation)",
              "sentence 1: the SE comes from estimating the factors from limited data AND from random future payments.")
    hits = [k for k, rx in {"tail": r"tail|beyond|after (7|seven)|84", "inflation/trend": r"inflat|trend|change",
                            "model risk": r"model|assumption|wrong", "large/cat": r"large|cat|one-off|unusual"}.items()
            if re.search(rx, t, re.I)]
    rep.check(len(hits) >= 2, f"says what it doesn't capture ({', '.join(hits) or 'nothing found'})",
              "sentence 2: name at least two things outside the triangle, e.g. the tail, inflation changes, model error, a new large loss.")


# ==========================================================================
# P3
# ==========================================================================
def _summary_ok(rep: Report, s: dict, label: str) -> bool:
    ref = R.reference_dist("standard")
    all_ok = True
    for k in ("mean", "sd", "p75", "p95", "p995"):
        v = s.get(k)
        ok = close(v, ref[k], rel_tol=TOL[k])
        all_ok &= ok
        if not ok:
            h = f"expected within {TOL[k]:.1%} of {ref[k]:,.0f} (a 100,000-simulation reference)."
            if v is not None and k != "mean":
                best = min(("no_adjust", "no_process", "with_zeros"),
                           key=lambda vv: abs(R.reference_dist(vv)[k] - v))
                if abs(R.reference_dist(best)[k] - v) < abs(ref[k] - v):
                    h += {"no_adjust": "\nToo narrow, like a run WITHOUT the sqrt(N/(N-p)) adjustment to the residuals.",
                          "no_process": "\nToo narrow, like a run without process variance (the gamma draw on each future payment).",
                          "with_zeros": "\nSlightly narrow, like a run that kept the two zero residuals in the pool."}[best]
            elif k == "mean":
                h += "\nThe mean should be close to the chain-ladder reserve. Project from the PSEUDO triangle's diagonal with f*."
            rep.check(False, f"{label} {k} = {fmt(v)}", h)
        else:
            rep.check(True, f"{label} {k} = {fmt(v)} (within {TOL[k]:.1%} of reference)")
    return all_ok


def check_p3(rep: Report, x: Path, p: Path, base: Path):
    tri = R.paid_tri()
    f = R.ata_factors(tri)
    m_ref = R.fitted_incrementals(tri, f)
    r_ref = R.pearson_residuals(tri, m_ref)
    phi_ref = R.scale_parameter(r_ref)
    pool_ref = np.sort(R.residual_pool(r_ref))
    own = None
    rep.section(f"Python: {p.name} (deterministic parts)")
    mod, err = import_learner(p, "learner_cap_p3")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, m = call(rep, "fitted_incrementals(tri, ldfs)", mod.fitted_incrementals, tri.copy(), list(f))
        if ok:
            t = as_triangle(m)
            h = "work backwards from the latest diagonal (fitted cum = actual there; earlier = later / f), then difference."
            if t is not None and same_tri(t, R.to_incremental(tri), tol=0.01):
                h = "these are the ACTUAL incrementals; the fitted ones come from back-projecting the diagonal."
            rep.check(t is not None and same_tri(t, m_ref, tol=0.01), "fitted incrementals", h)
        ok, r = call(rep, "pearson_residuals(tri, fitted)", mod.pearson_residuals, tri.copy(), m_ref.copy())
        if ok:
            t = as_triangle(r)
            h = "r = (actual incremental - fitted incremental) / sqrt(fitted). Use INCREMENTAL actuals."
            rep.check(t is not None and same_tri(t, r_ref, tol=1e-6), "Pearson residuals", h)
        ok, phi = call(rep, "scale_parameter(resid)", mod.scale_parameter, r_ref.copy())
        if ok:
            h = "phi = sum(r^2) / (N - p) with N = 28 observed cells and p = 2n - 1 = 13."
            if close(phi, phi_ref * 15 / 28, rel_tol=1e-6):
                h = "you divided by N; divide by the degrees of freedom N - p = 15."
            rep.check(close(phi, phi_ref, rel_tol=1e-8), f"phi = {fmt(phi)}", h)
        ok, pool = call(rep, "residual_pool(resid)", mod.residual_pool, r_ref.copy())
        if ok:
            pool = np.sort(np.asarray(pool, dtype=float).ravel())
            h = "observed residuals x sqrt(N/(N-p)), with the two exactly-zero corner residuals removed (26 values)."
            if len(pool) == 28:
                h = "28 values: drop the two residuals that are exactly zero (AY2019 at 84, AY2025 at 12). They're fitted perfectly, not data."
            elif len(pool) == 26 and np.allclose(pool, pool_ref / np.sqrt(28 / 15), rtol=1e-8):
                h = "not scaled: multiply by sqrt(N / (N - p)) = sqrt(28/15) for the degrees of freedom."
            rep.check(len(pool) == 26 and np.allclose(pool, pool_ref, rtol=1e-8), f"residual pool ({len(pool)} values)", h)

        rep.section("Python: simulation")
        sims = None
        t0 = time.time()
        ok, sims = call(rep, f"bootstrap_reserves(tri, {R.OFFICIAL_NSIMS}, seed={R.OFFICIAL_SEED})",
                        mod.bootstrap_reserves, tri.copy(), R.OFFICIAL_NSIMS, R.OFFICIAL_SEED)
        if ok:
            sims = np.asarray(sims, dtype=float).ravel()
            rep.info(f"ran in {time.time() - t0:.1f} s")
            if rep.check(len(sims) == R.OFFICIAL_NSIMS and np.isfinite(sims).all(),
                         f"returns {R.OFFICIAL_NSIMS:,} finite values", f"got {len(sims)}; NaN/inf usually means sqrt of a negative or 0/0."):
                ok1, a = call(rep, "repeat run (seed 2026, 2,000 sims)", mod.bootstrap_reserves, tri.copy(), 2000, R.OFFICIAL_SEED)
                ok2, b2 = call(rep, "repeat run again", mod.bootstrap_reserves, tri.copy(), 2000, R.OFFICIAL_SEED)
                ok3, c = call(rep, "different seed (7)", mod.bootstrap_reserves, tri.copy(), 2000, 7)
                if ok1 and ok2 and ok3:
                    rep.check(np.array_equal(np.asarray(a), np.asarray(b2)), "same seed gives identical results",
                              "create rng = np.random.default_rng(seed) INSIDE bootstrap_reserves and draw everything from it "
                              "(not np.random.* and not a global rng).")
                    rep.check(not np.array_equal(np.asarray(a), np.asarray(c)), "different seed gives different results",
                              "the seed argument isn't being used.")
                ok, s = call(rep, "summarise(sims)", mod.summarise, sims)
                if ok:
                    keys = {"mean", "sd", "p75", "p95", "p995", "max"}
                    if rep.check(isinstance(s, dict) and keys <= set(s), "summarise returns mean/sd/p75/p95/p995/max",
                                 "return a dict with exactly those keys."):
                        mine = R.summarise(sims)
                        bad = [k for k in keys if not close(s[k], mine[k], rel_tol=1e-9)]
                        rep.check(not bad, "summarise agrees with numpy on your own sims",
                                  f"wrong: {', '.join(bad)}. np.percentile(sims, 99.5) (default method), np.std(..., ddof=1).")
                        own = mine
                        _summary_ok(rep, mine, "your")
        ok, out = call(rep, "plot_histogram(sims, tmp.png)", mod.plot_histogram,
                       sims if isinstance(sims, np.ndarray) and len(sims) else R.official_sims(),
                       Path(tempfile.gettempdir()) / "cap_hist_check.png")
        if ok:
            pth = Path(tempfile.gettempdir()) / "cap_hist_check.png"
            rep.check(pth.exists() and pth.stat().st_size > 5000, "histogram saved as a PNG", "save with fig.savefig(path, dpi=150).")
        if not (base / "reserve_histogram.png").exists():
            rep.warn("reserve_histogram.png not in the problem folder", "run starter.py so the histogram is there for the review.")

    names = ["Boot_Mean", "Boot_SD", "Boot_P75", "Boot_P95", "Boot_P995", "Boot_Max", "Boot_vs_CL", "Boot_CV",
             "Mack_CV", "P995_minus_Mean", "WorstCase_Answer", "Assumption_WorstCase", "CL_Reserve", "Mack_SE"]
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Results workbook")
    stat = {"Boot_Mean": "mean", "Boot_SD": "sd", "Boot_P75": "p75", "Boot_P95": "p95", "Boot_P995": "p995", "Boot_Max": "max"}
    if not not_started(rep, b, list(stat), "bootstrap results"):
        if own is not None:
            bad = [nm for nm, k in stat.items() if not close(b.num(nm), own[k], abs_tol=1)]
            rep.check(not bad, "pasted results match your Python run (seed 2026, 10,000 sims)",
                      f"different: {', '.join(bad)}. Re-run starter.py and paste again, or your code has changed since.")
        else:
            _summary_ok(rep, {k: b.num(nm) for nm, k in stat.items()}, "pasted")
    cl, mse = b.num("CL_Reserve"), b.num("Mack_SE")
    mean, sd, p995 = b.num("Boot_Mean"), b.num("Boot_SD"), b.num("Boot_P995")
    if None not in (cl, mean, sd, p995, mse):
        rep.check(close(b.num("Boot_vs_CL"), mean / cl - 1, abs_tol=1e-6), f"Boot_vs_CL = {fmt(b.num('Boot_vs_CL'), 'pct')}", "mean / CL - 1.")
        rep.check(close(b.num("Boot_CV"), sd / mean, abs_tol=1e-6), f"Boot_CV = {fmt(b.num('Boot_CV'), 'pct')}", "SD / mean.")
        rep.check(close(b.num("Mack_CV"), mse / cl, abs_tol=1e-6), f"Mack_CV = {fmt(b.num('Mack_CV'), 'pct')}", "Mack SE / CL reserve.")
        rep.check(close(b.num("P995_minus_Mean"), p995 - mean, abs_tol=1), f"P995_minus_Mean = {fmt(b.num('P995_minus_Mean'))}", "99.5th - mean.")
        if b.num("Boot_CV") and b.num("Mack_CV") and abs(b.num("Boot_CV") / b.num("Mack_CV") - 1) > 0.25:
            rep.warn("bootstrap CV and Mack CV differ by more than 25%",
                     "they're different models but should be in the same ballpark here. Worth a look before Sam asks.")
    hardcode_warn(rep, b, ["Boot_vs_CL", "Boot_CV", "Mack_CV", "P995_minus_Mean"])
    rep.section("Worst case (deliberate ambiguity)")
    wc = b.num("WorstCase_Answer")
    if close(wc, b.num("Boot_P995"), abs_tol=1):
        rep.check(True, f"WorstCase_Answer = 99.5th percentile ({fmt(wc)})")
    elif close(wc, b.num("Boot_Max"), abs_tol=1):
        rep.check(True, f"WorstCase_Answer = maximum simulation ({fmt(wc)})")
        rep.warn("the maximum of 10,000 simulations changes with the seed and the simulation count",
                 "re-run with seed 7 and compare. Would you put that number in a board pack?")
    else:
        rep.check(False, f"WorstCase_Answer = {fmt(wc)}", "link it to one of your statistics (and say which in the assumption).")
    text_ok(rep, b, "Assumption_WorstCase", "assumption stated", must=r"99\.5|1.in.200|percentile|max",
            must_hint="say what you took 'worst case' to mean and why.")


# ==========================================================================
# P4
# ==========================================================================
def check_p4(rep: Report, x: Path):
    live = ["Tail_Used", "BE_Reserve", "P995_Reserve", "RR_Capital", "OwnFunds_Adj", "RR_Pct_OF", "OF_After_Shock"]
    sens = [f"Sens_{s}_{k}" for s in ("Low", "Base", "High") for k in ("BE", "Cap", "OF", "Pct")]
    inputs = ["Tail_Scenario", "Tail_Low", "Tail_Base", "Tail_High", "Tail_Custom", "Paid_Total", "CL_Reserve_NoTail",
              "BS_OwnFunds", "BS_ClaimsProv", "Conf_Level", "Sims"]
    names = live + sens + inputs + ["Check_Live_vs_Table", "GoalSeek_Tail", "Assumption_Horizon"]
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Inputs and simulations")
    ws = b.v["Sims"]
    sims = np.array([c.value for c in ws["A"][1:] if isinstance(c.value, (int, float))], dtype=float)
    off = R.official_sims()
    if len(sims) != len(off) or not np.allclose(np.sort(sims), np.sort(off), rtol=1e-12):
        rep.warn("Sims sheet differs from the official 10,000 simulations", "expected values below are computed from YOUR Sims sheet.")
    tails = {s: b.num(f"Tail_{s}") for s in TAIL_SCENARIOS}
    if any(not close(tails[s], R.TAILS[s], abs_tol=1e-12) for s in ("Low", "Base", "High")):
        rep.warn("tail scenario inputs changed from 1.000 / 1.030 / 1.060", "expected values use the tails in your sheet.")
    paid, clr = b.num("Paid_Total"), b.num("CL_Reserve_NoTail")
    of_b, cp_b = b.num("BS_OwnFunds"), b.num("BS_ClaimsProv")
    conf = b.num("Conf_Level") or 0.995
    q = float(np.percentile(sims, conf * 100))
    rep.info(f"99.5th percentile of Sims (no tail) = {q:,.0f}")

    def expect(t):
        be = (paid + clr) * t - paid
        p995 = (paid + q) * t - paid
        cap = p995 - be
        of = of_b - (be - cp_b)
        return {"Tail_Used": t, "BE_Reserve": be, "P995_Reserve": p995, "RR_Capital": cap, "OwnFunds_Adj": of,
                "RR_Pct_OF": cap / of, "OF_After_Shock": of - cap}

    rep.section("Live exhibit (follows the tail switch)")
    sc = b.text("Tail_Scenario")
    if not rep.check(sc in TAIL_SCENARIOS, f"Tail_Scenario = {sc or 'blank'}", f"one of {', '.join(TAIL_SCENARIOS)}."):
        return
    if sc != "Base":
        rep.warn(f"saved with the switch on {sc}", "set it back to Base before the exhibit goes to Ruth.")
    if not not_started(rep, b, live, "live exhibit"):
        e = expect(tails[sc])
        hints = {
            "Tail_Used": "look the factor up from the scenario table with the switch (INDEX/MATCH or XLOOKUP).",
            "BE_Reserve": "apply the tail to the ULTIMATE: (Paid_Total + CL_Reserve_NoTail) x tail - Paid_Total.",
            "P995_Reserve": "99.5th percentile of Sims (PERCENTILE.INC), turned into an ultimate, x tail, minus paid.",
            "RR_Capital": "1-in-200 reserve - best estimate (the booked chain-ladder basis, with the same tail).",
            "OwnFunds_Adj": "booked own funds - (your best estimate - booked claims provision). Higher reserves, lower own funds.",
            "RR_Pct_OF": "capital / adjusted own funds.",
            "OF_After_Shock": "adjusted own funds - capital.",
        }
        for nm in live:
            v = b.num(nm)
            h = hints[nm]
            if nm == "BE_Reserve" and close(v, clr * tails[sc], rel_tol=1e-9):
                h = "you multiplied the RESERVE by the tail; the tail applies to ultimates (paid + reserve). " + h
            if nm == "P995_Reserve":
                if close(v, (paid + float(np.percentile(sims, 95))) * tails[sc] - paid, rel_tol=1e-9):
                    h = "that's the 95th percentile. " + h
                elif close(v, (paid + float(pd.Series(sims).quantile(0.995, interpolation="higher"))) * tails[sc] - paid, rel_tol=1e-6) \
                        or close(v, (paid + q) * tails[sc] - paid, rel_tol=2e-4):
                    h = "close: PERCENTILE.EXC or rounding gives a slightly different point. The definition uses PERCENTILE.INC. " + h
            if nm == "RR_Capital" and close(v, e["P995_Reserve"] - ((paid + float(np.mean(sims))) * tails[sc] - paid), abs_tol=1):
                h = "you used the bootstrap MEAN as best estimate; Ruth's brief says the BE is the booked chain-ladder basis."
            if nm == "OwnFunds_Adj" and close(v, of_b, abs_tol=1) and abs(e[nm] - of_b) > 1:
                h = "own funds didn't move with the tail. " + h
            tol = 1e-6 if nm in ("Tail_Used", "RR_Pct_OF") else 1
            rep.check(close(v, e[nm], abs_tol=tol), f"{nm} = {fmt(v, 'pct' if nm == 'RR_Pct_OF' else 'num')}", h)
    rep.section("Sensitivity table")
    if not not_started(rep, b, sens, "sensitivity table"):
        for s in ("Low", "Base", "High"):
            e = expect(tails[s])
            got = {k: b.num(f"Sens_{s}_{k}") for k in ("BE", "Cap", "OF", "Pct")}
            ok = (close(got["BE"], e["BE_Reserve"], abs_tol=1) and close(got["Cap"], e["RR_Capital"], abs_tol=1)
                  and close(got["OF"], e["OwnFunds_Adj"], abs_tol=1) and close(got["Pct"], e["RR_Pct_OF"], abs_tol=1e-6))
            h = f"each row must use its own tail ({tails[s]:.3f}), not the live switch."
            if all(close(got[k], b.num({"BE": "BE_Reserve", "Cap": "RR_Capital", "OF": "OwnFunds_Adj", "Pct": "RR_Pct_OF"}[k]),
                         abs_tol=1e-6) for k in got) and s != sc:
                h = "this row just repeats the live cells. " + h
            rep.check(ok, f"{s}: BE {fmt(got['BE'])}, capital {fmt(got['Cap'])}, own funds {fmt(got['OF'])}, "
                          f"{fmt(got['Pct'], 'pct') if got['Pct'] is not None else 'blank'}", h)
        rep.check(close(b.num("Check_Live_vs_Table"), 0, abs_tol=1) and isinstance(b.raw("Check_Live_vs_Table"), str),
                  f"Check_Live_vs_Table = {fmt(b.num('Check_Live_vs_Table'))} (formula, ~0)",
                  "live capital minus the matching sensitivity row: proves the switch and the table agree.")
        hardcode_warn(rep, b, live[1:] + sens)
    rep.section("Goal Seek")
    gs = b.num("GoalSeek_Tail")
    if gs is None:
        rep.check(False, "GoalSeek_Tail", "set the switch to Custom, run Data > What-If Analysis > Goal Seek on the % cell, "
                                          "then type the resulting tail into GoalSeek_Tail.")
    else:
        pct = expect(gs)["RR_Pct_OF"]
        rep.check(abs(pct - GOAL_SEEK_TARGET) < 0.001, f"GoalSeek_Tail = {gs:.4f} gives {pct:.2%} of own funds",
                  f"at the tail you typed, capital is {pct:.2%} of own funds; target {GOAL_SEEK_TARGET:.0%}. "
                  "Did Goal Seek change the Custom tail with the switch on Custom?")
    rep.section("Assumption (deliberate ambiguity)")
    text_ok(rep, b, "Assumption_Horizon", "one-year vs ultimate assumption stated", min_chars=100,
            must=r"(one|1).?year|12 months", must_hint="say how the regulator's one-year horizon relates to what the bootstrap measures.")
    t = b.text("Assumption_Horizon")
    if t and not re.search(r"ultimate|run.?off|until .* settled|lifetime", t, re.I):
        rep.warn("the assumption doesn't say what the bootstrap actually measures", "name the ultimate (run-off) view.")


# ==========================================================================
# P5
# ==========================================================================
JARGON_FAIL = [r"bootstrap", r"\bODP\b", r"\bMack\b", r"\bVaR\b", r"\bLDFs?\b", r"\bCDFs?\b", r"residual",
               r"stochastic", r"Pearson", r"chain[- ]?ladder", r"standard error", r"\bCV\b"]
JARGON_WARN = [r"percentile", r"triangle", r"\bSCR\b", r"\bIBNR\b", r"distribution"]


def _money_mentions(t: str) -> list[float]:
    """Amounts in GBP: '3.1m', '£3.1 million', '3,124,435', '£3.12m'."""
    out = []
    for m in re.finditer(r"£?\s?(\d+(?:\.\d+)?)\s?(m\b|mn\b|million)", t, re.I):
        out.append(float(m.group(1)) * 1e6)
    for m in re.finditer(r"£?\s?(\d{1,3}(?:,\d{3}){2,})", t):
        out.append(float(m.group(1).replace(",", "")))
    return out


def check_p5(rep: Report, note: Path):
    base = R.capital(R.TAILS["Base"])
    rep.section(f"Board note: {note.name}")
    if not rep.check(note.exists(), f"{note.name} exists", "write the note in board_note.md in this folder."):
        return
    raw = note.read_text(encoding="utf-8", errors="replace")
    body = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    text = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith("#"))
    wc = word_count(text)
    if wc < 50:
        rep.check(False, f"length {wc} words", "not written yet: replace the comments with your note.")
        return
    rep.check(200 <= wc <= 500, f"length {wc} words (target 300-450: one page)",
              "one page for a board member. Cut detail, keep the number, the meaning and the gaps.")
    money = _money_mentions(text)
    rep.check(any(abs(v - base["capital"]) <= 0.06e6 for v in money),
              f"quotes the reserve risk capital (~£{base['capital'] / 1e6:.1f}m at the Base tail)",
              "lead with the number, rounded to £0.1m, consistent with your P4 exhibit at the Base tail.")
    rep.check(any(abs(v - base["own_funds"]) <= 0.06e6 for v in money),
              f"quotes own funds (~£{base['own_funds'] / 1e6:.1f}m)", "compare the capital with the resources available.")
    pct = re.findall(r"(\d{1,2}(?:\.\d)?)\s?%", text)
    if not any(abs(float(p_) / 100 - base["pct_of"]) <= 0.006 for p_ in pct):
        rep.warn(f"no share of own funds (~{base['pct_of']:.0%}) found", "a board member will ask 'is that a lot?'.")
    rep.check(bool(re.search(r"1[- ]in[- ]200|one[- ]in[- ]two hundred|200[- ]year|once in 200", text, re.I)),
              "explains the confidence level in plain words (1-in-200)", "say '1-in-200 year' rather than 99.5%.")
    groups = {
        "one-year vs ultimate": r"one[- ]year|12 months|twelve months|ultimate|until .*settled|lifetime",
        "tail / late payments": r"tail|after (7|seven) years|beyond|late[- ]settling|long[- ]tail|older claims",
        "inflation / change in trends": r"inflation|trend|cost of (repairs|claims)|change in",
        "large or catastrophe losses": r"large|catastroph|\bcat\b|flood|hail|one-off",
        "model limits / past patterns": r"past|history|model|assum",
        "other risks": r"other risks|premium risk|market|operational|investment|new business",
    }
    hits = [k for k, rx in groups.items() if re.search(rx, text, re.I)]
    rep.check(len(hits) >= 4, f"what the model leaves out: {len(hits)} of 6 themes ({', '.join(hits)})",
              "cover at least four of: " + "; ".join(groups) + ".")
    bad = [rx.strip(r"\b").replace("\\b", "") for rx in JARGON_FAIL if re.search(rx, text, re.I)]
    rep.check(not bad, "no technical jargon", f"replace or explain: {', '.join(bad)}. A board member hasn't sat SRM.")
    soft = [rx.replace("\\b", "") for rx in JARGON_WARN if re.search(rx, text, re.I)]
    if soft:
        rep.warn(f"borderline terms: {', '.join(soft)}", "fine if explained in the same sentence; otherwise rephrase.")
    rep.info("Written quality is scored against rubric.md in the review.")


# ==========================================================================
def run(n: int, solution=False, xlsx=None, py=None) -> int:
    folder, base, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"capital A / problem {n}: {FOLDERS[n]}{'  [SOLUTION]' if solution else ''}", f"review capital A {n}")
    _dispatch(rep, n, base, x, p)
    return rep.summary()


def collect(n: int, solution=False, xlsx=None, py=None) -> Report:
    """Run the checks without printing; play.py reads rep.results."""
    folder, base, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"capital A / problem {n}", f"review capital A {n}", quiet=True)
    _dispatch(rep, n, base, x, p)
    return rep


def _dispatch(rep: Report, n: int, base: Path, x: Path, p: Path):
    if n == 1:
        check_p1(rep, x, p)
    elif n == 2:
        check_p2(rep, x, p)
    elif n == 3:
        check_p3(rep, x, p, base)
    elif n == 4:
        check_p4(rep, x)
    elif n == 5:
        check_p5(rep, base / "board_note.md")
    else:
        raise KeyError(n)
