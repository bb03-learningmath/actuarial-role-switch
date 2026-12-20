"""Checker for capital track B (internal model and stress testing)."""
from __future__ import annotations

import re
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from checks import reference_capital_A as RA
from checks import reference_capital_B as R
from checks.capital_B_spec import (CAT_BASES, CHECK_N, FOLDERS, INFL_BASES, ONE_IN_TEN_BASES, OTHER_TREATMENTS,
                                   PREMIUM_BASES, SENS_ROWS, TOL_CAT, TOL_COP, TOL_PREM, TOL_RHO, TRACK)
from checks.common import Book, Report, call, close, fmt, import_learner, not_started, open_book

warnings.filterwarnings("ignore", category=RuntimeWarning)
LOOSE = 3.3   # pasted official-size runs (10k / 20k) are ~sqrt(10) noisier than the checker's re-run


def paths(n: int, solution: bool, xlsx: str | None, py: str | None):
    folder = TRACK / FOLDERS[n]
    base = folder / "solutions" if solution else folder
    x = Path(xlsx) if xlsx else base / ("solution.xlsx" if solution else "starter.xlsx")
    p = Path(py) if py else base / ("solution.py" if solution else "starter.py")
    return folder, base, x, p


def text_ok(rep: Report, b: Book, nm: str, label: str, min_chars=80, must=None, must_hint=""):
    t = b.text(nm)
    ok = len(t) >= min_chars and (must is None or re.search(must, t, re.I))
    rep.check(bool(ok), label,
              f"write full sentences in the cell named {nm} (currently {len(t)} chars). "
              "State the assumption AND why; Sam should be able to disagree with it." + (f"\n{must_hint}" if must_hint else ""))
    return t


def hardcode_warn(rep: Report, b: Book, names: list[str]):
    hc = [n for n in names if b.is_hardcoded(n)]
    if hc:
        rep.warn(f"{len(hc)} cells are typed numbers, not formulas ({', '.join(hc[:4])}{'...' if len(hc) > 4 else ''})",
                 "these should be formulas so the workbook updates when the inputs change.")


def num_check(rep, b, nm, expected, hint, tol=1.0, kind="num"):
    v = b.num(nm)
    return rep.check(close(v, expected, abs_tol=tol), f"{nm} = {fmt(v, kind)}", hint)


def rel_check(rep, label, v, ref, tol, hint=""):
    ok = v is not None and ref is not None and abs(v / ref - 1) <= tol
    rep.check(ok, f"{label} = {fmt(v)} (reference {ref:,.0f}, tolerance {tol:.1%})" if ok or v is None else
              f"{label} = {fmt(v)}", None if ok else f"expected within {tol:.1%} of {ref:,.0f} (large reference run). {hint}")
    return ok


def rag_text(v, lim, trg, direction="min"):
    if direction == "min":
        return "Red" if v < lim else ("Amber" if v < trg else "Green")
    return "Red" if v > lim else ("Amber" if v > trg else "Green")


def seed_checks(rep, fn, *args):
    ok1, a = call(rep, "repeat run (seed 2026)", fn, *args, 2026)
    ok2, b2 = call(rep, "repeat run again", fn, *args, 2026)
    ok3, c = call(rep, "different seed (7)", fn, *args, 7)
    if ok1 and ok2 and ok3:
        rep.check(np.array_equal(np.asarray(a), np.asarray(b2)), "same seed gives identical results",
                  "create rng = np.random.default_rng(seed) INSIDE the function and draw everything from it "
                  "(not np.random.* and not a global rng).")
        rep.check(not np.array_equal(np.asarray(a), np.asarray(c)), "different seed gives different results",
                  "the seed argument isn't being used.")


# ==========================================================================
# P1 premium risk
# ==========================================================================
def check_p1(rep: Report, x: Path, p: Path):
    plan = R.plan()
    e_ref = R.expected_losses()
    own = own0 = None
    rep.section(f"Python: {p.name} (deterministic parts)")
    mod, err = import_learner(p, "learner_capB_p1")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, mp = call(rep, "lognormal_params(5200, 0.9)", mod.lognormal_params, 5200.0, 0.9)
        if ok:
            ref = R.lognormal_params(5200.0, 0.9)
            good = isinstance(mp, (tuple, list)) and len(mp) == 2 and np.allclose(mp, ref, rtol=1e-9)
            h = "sigma^2 = ln(1 + cv^2); mu = ln(mean) - sigma^2 / 2."
            if isinstance(mp, (tuple, list)) and len(mp) == 2 and np.isclose(mp[1], 0.9):
                h = "sigma is NOT the CV: sigma^2 = ln(1 + cv^2). " + h
            elif isinstance(mp, (tuple, list)) and len(mp) == 2 and np.isclose(mp[0], np.log(5200)):
                h = "mu = ln(mean) would give a mean that's too high: subtract sigma^2 / 2. " + h
            rep.check(good, f"lognormal_params = {tuple(round(float(v), 4) for v in mp) if isinstance(mp, (tuple, list)) else mp}", h)
        ok, cm = call(rep, "capped_pareto_mean(250000, 2.2, 1250000)", mod.capped_pareto_mean, 250_000.0, 2.2, 1_250_000.0)
        if ok:
            ref = R.capped_pareto_mean(250_000.0, 2.2, 1_250_000.0)
            h = "E[min(X, cap)] = xm + integral from xm to cap of (xm/x)^alpha dx."
            if close(cm, 250_000 * 2.2 / 1.2, rel_tol=1e-6):
                h = "that's the UNCAPPED Pareto mean; the cap removes everything above 1.25m. " + h
            rep.check(close(cm, ref, rel_tol=1e-9), f"capped Pareto mean = {fmt(cm)}", h)
        ok, e = call(rep, "expected_losses(plan)", mod.expected_losses, dict(plan))
        if ok:
            good = isinstance(e, dict) and all(close(e.get(k), e_ref[k], abs_tol=0.5) for k in e_ref)
            rep.check(good, f"expected losses: total {fmt(e.get('total') if isinstance(e, dict) else None)}",
                      "keys OD, TPBI, large, total. Attritional = policies x claim_frequency x mean_severity; "
                      "large = large_frequency x capped Pareto mean.")

        rep.section("Python: simulation")
        ok, sims = call(rep, f"simulate_premium_losses(plan, {R.NSIMS}, seed={R.SEED})", mod.simulate_premium_losses,
                        dict(plan), R.NSIMS, R.SEED)
        if ok:
            cols = ["attritional_OD", "attritional_TPBI", "large", "total"]
            if rep.check(isinstance(sims, pd.DataFrame) and set(cols) <= set(sims.columns) and len(sims) == R.NSIMS
                         and np.isfinite(sims[cols].to_numpy()).all(),
                         f"returns {R.NSIMS:,} rows with {', '.join(cols)}", "a DataFrame, one row per year, those columns."):
                rep.check(np.allclose(sims[cols[:3]].sum(axis=1), sims["total"]), "total = attritional_OD + attritional_TPBI + large",
                          "total should be the row sum of the three parts.")
                seed_checks(rep, lambda pl, n, sd: mod.simulate_premium_losses(pl, n, sd)["total"].to_numpy(), dict(plan), 2000)
                ok, s = call(rep, "summarise(total)", mod.summarise, sims["total"].to_numpy())
                if ok:
                    keys = {"mean", "sd", "p75", "p90", "p95", "p995"}
                    if rep.check(isinstance(s, dict) and keys <= set(s), "summarise returns mean/sd/p75/p90/p95/p995",
                                 "return a dict with those keys."):
                        mine = R.summarise(sims["total"])
                        bad = [k for k in keys if not close(s[k], mine[k], rel_tol=1e-9)]
                        rep.check(not bad, "summarise agrees with numpy on your own sims",
                                  f"wrong: {', '.join(bad)}. np.percentile(x, 99.5) (default method), np.std(x, ddof=1).")
                        own = mine
                n = CHECK_N["premium"]
                ok, big = call(rep, f"re-run with {n:,} sims (seed 11) for the distribution check", mod.simulate_premium_losses,
                               dict(plan), n, 11)
                if ok:
                    ref = R.reference_premium(True)
                    sb = R.summarise(big["total"])
                    for part, k_exp in (("attritional_OD", "OD"), ("attritional_TPBI", "TPBI"), ("large", "large")):
                        m = float(big[part].mean())
                        tol = 0.004 if part != "large" else 0.04
                        h = ""
                        if part == "large" and close(m, e_ref["large"] - plan[("large_frequency", "TPBI")] * 250_000, rel_tol=0.05):
                            h = ("about £87k low = large_frequency x threshold: numpy's rng.pareto is a Pareto II (Lomax) "
                                 "starting at 0. Use threshold x (1 + rng.pareto(alpha)).")
                        elif part != "large" and m > e_ref[k_exp] * 1.05:
                            h = "too high: did you pass the mean and CV straight into rng.lognormal? It wants mu and sigma."
                        rep.check(abs(m / e_ref[k_exp] - 1) <= tol, f"mean {part} {fmt(m)} vs expected {fmt(e_ref[k_exp])}",
                                  h or f"should be within {tol:.1%} of expected_losses().")
                    mean_ok = abs(sb["mean"] / ref["mean"] - 1) <= TOL_PREM["mean"]
                    for k in ("mean", "sd", "p95", "p995"):
                        h = ""
                        if not mean_ok and k != "mean":
                            h = "fix the mean first: the spread can't be judged while the level is off."
                        elif k in ("sd", "p995") and sb[k] < ref[k] * (1 - TOL_PREM[k]):
                            r0 = R.reference_premium(False)
                            if abs(sb[k] / r0[k] - 1) < TOL_PREM[k] * 1.5:
                                h = ("too narrow, like a run WITHOUT parameter uncertainty: one frequency and one severity "
                                     "multiplier per YEAR, applied to every claim in that year (np.repeat).")
                            else:
                                h = "too narrow. Is the multiplier per year (shared by its claims) rather than per claim?"
                        rel_check(rep, f"total {k} ({n:,} sims)", sb[k], ref[k], TOL_PREM[k], h)
                ok, b0 = call(rep, "parameter_uncertainty=False run", mod.simulate_premium_losses, dict(plan), n, 12, False)
                if ok:
                    s0 = R.summarise(b0["total"])
                    rel_check(rep, "total sd without parameter uncertainty", s0["sd"], R.reference_premium(False)["sd"],
                              TOL_PREM["sd"], "with parameter_uncertainty=False both multipliers are exactly 1.")
                ok, b0 = call(rep, "parameter_uncertainty=False at the official seed", mod.simulate_premium_losses,
                              dict(plan), R.NSIMS, R.SEED, False)
                if ok:
                    own0 = R.summarise(b0["total"])["sd"]

    names = ["E_Attr_OD", "E_Attr_TPBI", "E_Large", "E_Total", "GWP_Total", "Expected_LR", "Prem_Mean", "Prem_SD",
             "Prem_P75", "Prem_P90", "Prem_P95", "Prem_P995", "Prem_SD_NoParam", "Prem_CV", "Prem_CV_NoParam",
             "Sim_vs_Expected", "LR_P995", "Capital_Basis", "Premium_Available", "Prem_Capital", "Prem_Capital_PctGWP",
             "Assumption_Capital", "Explain_ParamUnc"]
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Results: expected losses (formulas)")
    gwp = R.gwp()
    if not not_started(rep, b, ["E_Attr_OD", "E_Attr_TPBI", "E_Large", "E_Total", "GWP_Total"], "expected losses"):
        num_check(rep, b, "E_Attr_OD", e_ref["OD"], "policies x OD frequency x OD mean severity (SUMIFS on the Inputs table).")
        num_check(rep, b, "E_Attr_TPBI", e_ref["TPBI"], "policies x TPBI frequency x TPBI mean severity.")
        num_check(rep, b, "E_Large", e_ref["large"], "large_frequency x the CAPPED Pareto mean (same formula as Python).")
        num_check(rep, b, "E_Total", e_ref["total"], "sum of the three.")
        num_check(rep, b, "GWP_Total", gwp, "OD + TPBI gross written premium.")
        num_check(rep, b, "Expected_LR", e_ref["total"] / gwp, "E_Total / GWP_Total.", 1e-6, "pct")
        hardcode_warn(rep, b, ["E_Attr_OD", "E_Attr_TPBI", "E_Large", "E_Total", "GWP_Total"])
    rep.section("Results: simulation summary")
    stat = {"Prem_Mean": "mean", "Prem_SD": "sd", "Prem_P75": "p75", "Prem_P90": "p90", "Prem_P95": "p95", "Prem_P995": "p995"}
    if not not_started(rep, b, list(stat), "pasted simulation results"):
        if own is not None:
            bad = [nm for nm, k in stat.items() if not close(b.num(nm), own[k], abs_tol=1)]
            rep.check(not bad, "pasted results match your Python run (seed 2026, 10,000 sims)",
                      f"different: {', '.join(bad)}. Re-run starter.py and paste again.")
        else:
            ref = R.reference_premium(True)
            for nm, k in stat.items():
                rel_check(rep, nm, b.num(nm), ref[k], TOL_PREM[k] * LOOSE)
        v0 = b.num("Prem_SD_NoParam")
        if own0 is not None:
            rep.check(close(v0, own0, abs_tol=1), f"Prem_SD_NoParam = {fmt(v0)} matches your run",
                      "SD of simulate_premium_losses(plan, 10000, 2026, parameter_uncertainty=False)['total'].")
        else:
            rel_check(rep, "Prem_SD_NoParam", v0, R.reference_premium(False)["sd"], TOL_PREM["sd"] * LOOSE)
    mean, sd, p995, sd0 = b.num("Prem_Mean"), b.num("Prem_SD"), b.num("Prem_P995"), b.num("Prem_SD_NoParam")
    et, g = b.num("E_Total"), b.num("GWP_Total")
    if None not in (mean, sd, p995, sd0, et, g):
        num_check(rep, b, "Prem_CV", sd / mean, "Prem_SD / Prem_Mean.", 1e-4, "pct")
        num_check(rep, b, "Prem_CV_NoParam", sd0 / mean, "Prem_SD_NoParam / Prem_Mean.", 2e-3, "pct")
        num_check(rep, b, "Sim_vs_Expected", mean / et - 1, "Prem_Mean / E_Total - 1. Should be within a fraction of a percent.", 1e-6, "pct")
        num_check(rep, b, "LR_P995", p995 / g, "Prem_P995 / GWP_Total.", 1e-6, "pct")
        rep.section("Premium risk capital (deliberate ambiguity)")
        basis = b.text("Capital_Basis")
        if rep.check(basis in PREMIUM_BASES, f"Capital_Basis = {basis or 'blank'}", f"one of: {', '.join(PREMIUM_BASES)}."):
            avail = g * (1 - R.plan()[("expense_ratio", "ALL")] - R.plan()[("cat_load", "ALL")])
            num_check(rep, b, "Premium_Available", avail, "GWP x (1 - expense_ratio - cat_load).")
            exp_cap = p995 - (et if basis == PREMIUM_BASES[0] else avail)
            h = ("1-in-200 claims minus the expected claims." if basis == PREMIUM_BASES[0]
                 else "1-in-200 claims minus the premium left after expenses and the cat load.")
            num_check(rep, b, "Prem_Capital", exp_cap, h + " It should follow the dropdown.")
            num_check(rep, b, "Prem_Capital_PctGWP", exp_cap / g, "capital / GWP.", 1e-6, "pct")
        hardcode_warn(rep, b, ["Prem_CV", "Prem_CV_NoParam", "Sim_vs_Expected", "LR_P995", "Premium_Available", "Prem_Capital"])
    text_ok(rep, b, "Assumption_Capital", "assumption stated", must=r"expect|premium|margin|plan",
            must_hint="say what the capital is measured against (expected claims or premium) and why.")
    t = text_ok(rep, b, "Explain_ParamUnc", "parameter uncertainty explained", must=r"param|frequency|inflation|average|diversif",
                must_hint="say what parameter uncertainty adds and why it doesn't average out over more policies.")
    if t and not re.search(r"\d", t):
        rep.warn("no numbers in the parameter uncertainty explanation", "quote the two CVs: Sam likes a claim with its evidence.")


# ==========================================================================
# P2 cat
# ==========================================================================
def check_p2(rep: Report, x: Path, p: Path):
    ev = R.events()
    own = None
    rep.section(f"Python: {p.name} (deterministic parts)")
    mod, err = import_learner(p, "learner_capB_p2")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, ab = call(rep, "beta_params(mean, sd, max_loss) on the event set", mod.beta_params,
                      ev.mean_loss.to_numpy(), ev.sd_loss.to_numpy(), ev.max_loss.to_numpy())
        if ok:
            ra, rb = R.beta_params(ev.mean_loss, ev.sd_loss, ev.max_loss)
            good = isinstance(ab, (tuple, list)) and len(ab) == 2 and np.allclose(ab[0], ra) and np.allclose(ab[1], rb)
            rep.check(good, "beta parameters for all 48 events",
                      "work on the damage ratio: m = mean/max, v = (sd/max)^2, c = m(1-m)/v - 1, a = m c, b = (1-m) c.")
        ok, a = call(rep, "aal(events)", mod.aal, ev.copy())
        if ok:
            rep.check(close(a, R.aal(), abs_tol=0.5), f"AAL = {fmt(a)}", "sum over events of annual_rate x mean_loss.")
        rep.section("Python: simulation")
        ok, sims = call(rep, f"simulate_cat(events, {R.NSIMS}, seed={R.SEED})", mod.simulate_cat, ev.copy(), R.NSIMS, R.SEED)
        if ok:
            if rep.check(isinstance(sims, pd.DataFrame) and {"aggregate", "max_event"} <= set(sims.columns) and len(sims) == R.NSIMS,
                         f"returns {R.NSIMS:,} rows with aggregate and max_event", "one row per simulated year."):
                own = sims
                rep.check(bool((sims["max_event"] <= sims["aggregate"] + 1e-6).all()), "max_event <= aggregate in every year",
                          "the largest event can't exceed the year's total.")
                rep.check(bool((sims["max_event"] >= 0).all() and (sims["max_event"] == 0).sum() > 0),
                          "years with no events have max_event = 0", "start the per-year maximum at 0 (np.zeros + np.maximum.at).")
                seed_checks(rep, lambda e, n, sd: mod.simulate_cat(e, n, sd)["aggregate"].to_numpy(), ev.copy(), 2000)
                ok, ept = call(rep, "ep_table(sims)", mod.ep_table, sims)
                if ok:
                    mine = R.ep_table(sims)
                    good = (isinstance(ept, pd.DataFrame) and {"OEP", "AEP"} <= set(ept.columns)
                            and all(rp in ept.index for rp in R.RETURN_PERIODS)
                            and np.allclose(ept.loc[R.RETURN_PERIODS, ["OEP", "AEP"]].to_numpy(dtype=float), mine.to_numpy()))
                    h = "index = return periods, columns OEP and AEP; the 1-in-RP loss is the (1 - 1/RP) percentile."
                    if isinstance(ept, pd.DataFrame) and {"OEP", "AEP"} <= set(ept.columns) and 200 in ept.index and \
                            close(ept.loc[200, "OEP"], float(np.percentile(sims["max_event"], 0.5)), rel_tol=1e-6):
                        h = "you took the 1/RP percentile (a GOOD year); a 1-in-200 loss is the 99.5th percentile. " + h
                    rep.check(good, "ep_table matches np.percentile on your sims", h)
                n = CHECK_N["cat"]
                ok, big = call(rep, f"re-run with {n:,} sims (seed 11)", mod.simulate_cat, ev.copy(), n, 11)
                if ok:
                    ref = R.reference_cat()
                    ep = R.ep_table(big)
                    rel_check(rep, "simulated AAL", float(big["aggregate"].mean()), ref["mean"], TOL_CAT["mean"],
                              "frequency or event choice is off: total count ~ Poisson(sum of rates); event k with p = rate_k / sum.")
                    for k in ("OEP_10", "OEP_100", "OEP_200", "AEP_10", "AEP_100", "AEP_200"):
                        kind, rp = k.split("_")
                        v = float(ep.loc[int(rp), kind])
                        h = ""
                        if int(rp) >= 100 and v < ref[k] * 0.85:
                            h = ("much too low in the tail: is each occurrence's loss random (max_loss x Beta(a, b)) "
                                 "rather than just the event's mean loss?")
                        rel_check(rep, f"{k} ({n:,} sims)", v, ref[k], TOL_CAT[k], h)

    names = ["AAL_Theory", "AAL_Sim", "AAL_PctGWP", "Cat_Basis", "Cat_1in200", "Cat_Capital", "Cat_Capital_PctOF",
             "Hist_RP_Hail", "Hist_RP_Flood", "Assumption_Cat", "Comment_CatLoad", "Sims_Agg", "Sims_Occ"] + \
            [f"{k}_{rp}" for k in ("OEP", "AEP") for rp in R.RETURN_PERIODS]
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("Sims sheet (pasted)")
    ws = b.v["Sims"]
    agg = np.array([r[0] for r in ws.iter_rows(min_row=2, max_row=R.NSIMS + 1, min_col=1, max_col=2, values_only=True)], dtype=object)
    occ = np.array([r[1] for r in ws.iter_rows(min_row=2, max_row=R.NSIMS + 1, min_col=1, max_col=2, values_only=True)], dtype=object)
    okn = all(isinstance(v, (int, float)) for v in agg) and all(isinstance(v, (int, float)) for v in occ)
    if not rep.check(okn, "10,000 numbers in each of Sims!A2:A10001 and B2:B10001",
                     "paste cat_sims.csv (aggregate, max_event) from starter.py at A2, values only, no header row."):
        return
    agg, occ = agg.astype(float), occ.astype(float)
    if own is not None:
        rep.check(np.allclose(np.sort(agg), np.sort(own["aggregate"]), atol=0.01)
                  and np.allclose(np.sort(occ), np.sort(own["max_event"]), atol=0.01),
                  "pasted sims match your Python run (seed 2026)", "re-run starter.py and paste again (both columns, in that order).")
    else:
        rel_check(rep, "pasted AAL", float(agg.mean()), R.reference_cat()["mean"], TOL_CAT["mean"] * LOOSE)
    rep.section("EP sheet")
    num_check(rep, b, "AAL_Theory", R.aal(), "SUMPRODUCT of annual_rate and mean_loss over the event set.")
    num_check(rep, b, "AAL_Sim", float(agg.mean()), "AVERAGE of the pasted aggregate column.")
    num_check(rep, b, "AAL_PctGWP", R.aal() / R.gwp(), "AAL_Theory / GWP.", 1e-6, "pct")
    if not not_started(rep, b, [f"OEP_{rp}" for rp in R.RETURN_PERIODS], "EP table"):
        bad = []
        for kind, arr in (("OEP", occ), ("AEP", agg)):
            for rp in R.RETURN_PERIODS:
                if not close(b.num(f"{kind}_{rp}"), float(np.percentile(arr, 100 * (1 - 1 / rp))), abs_tol=1):
                    bad.append(f"{kind}_{rp}")
        h = "PERCENTILE.INC(Sims_Occ or Sims_Agg, 1 - 1/RP). OEP uses the largest event, AEP the annual total."
        if bad and close(b.num("OEP_200"), float(np.percentile(agg, 99.5)), abs_tol=1):
            h = "OEP and AEP are swapped: OEP = largest single event (Sims_Occ). " + h
        rep.check(not bad, "OEP and AEP match the pasted sims at every return period", f"wrong: {', '.join(bad[:6])}. {h}")
        hardcode_warn(rep, b, [f"{k}_{rp}" for k in ("OEP", "AEP") for rp in (10, 200)])
    rep.section("Cat capital (deliberate ambiguity)")
    basis = b.text("Cat_Basis")
    if rep.check(basis in CAT_BASES, f"Cat_Basis = {basis or 'blank'}", "AEP or OEP."):
        q = float(np.percentile(occ if basis == "OEP" else agg, 99.5))
        num_check(rep, b, "Cat_1in200", q, f"the 1-in-200 {basis}, following the dropdown.")
        h = "1-in-200 minus the AAL from the event set (the AAL is already in the plan's expected result)."
        if close(b.num("Cat_Capital"), q, abs_tol=1):
            h = "you haven't taken off the AAL: the expected cat cost is in the plan, so capital covers the excess. " + h
        num_check(rep, b, "Cat_Capital", q - R.aal(), h)
        num_check(rep, b, "Cat_Capital_PctOF", (q - R.aal()) / R.own_funds(), "Cat_Capital / own funds.", 1e-6, "pct")
        if basis == "OEP":
            rep.warn("OEP chosen", "the capital requirement covers the whole year. Be ready to say why one event is the right measure.")
    hist = R.historical_cat_losses()
    for nm, ev_id in (("Hist_RP_Hail", "CAT2021-HAIL"), ("Hist_RP_Flood", "CAT2024-FLOOD")):
        k = int((occ >= hist[ev_id]).sum())
        num_check(rep, b, nm, len(occ) / k if k else 0, "COUNT(Sims_Occ) / COUNTIF(Sims_Occ, \">=\" & loss): "
                  "how often a SINGLE event at least that big happens.", 0.05)
    text_ok(rep, b, "Assumption_Cat", "OEP/AEP assumption stated", must=r"aggregate|occurrence|AEP|OEP|single|year",
            must_hint="say which you used and why it fits a one-year capital requirement.")
    text_ok(rep, b, "Comment_CatLoad", "cat load comment", min_chars=60, must=r"\d", must_hint="compare the AAL with the 3% load, in numbers.")


# ==========================================================================
# P3 aggregation
# ==========================================================================
def check_p3(rep: Report, x: Path, p: Path):
    marg = R.official_marginals()
    corr = R.corr_matrix()
    st = R.standalone()
    own = None
    rep.section(f"Python: {p.name}")
    mod, err = import_learner(p, "learner_capB_p3")
    if rep.check(mod is not None, f"{p.name} imports", err):
        ok, c = call(rep, "load_correlation()", mod.load_correlation)
        if ok:
            rep.check(isinstance(c, np.ndarray) and c.shape == (3, 3) and np.allclose(c, corr),
                      "correlation matrix 3x3, order reserve/premium/cat, symmetric, ones on the diagonal",
                      "fill both [i, j] and [j, i] from each row of the CSV; the diagonal is 1.")
        ok, v = call(rep, "var_covar(capitals, corr)", mod.var_covar, [st[k] for k in R.RISKS], corr.copy())
        if ok:
            ref = R.var_covar([st[k] for k in R.RISKS], corr)
            h = "sqrt(c @ R @ c)."
            if close(v, ref ** 2, rel_tol=1e-6):
                h = "you forgot the square root. " + h
            rep.check(close(v, ref, rel_tol=1e-9), f"var_covar = {fmt(v)}", h)
        ok, j = call(rep, f"gaussian_copula(marginals, corr, {R.NSIMS_COPULA}, seed={R.SEED})", mod.gaussian_copula,
                     marg.copy(), corr.copy(), R.NSIMS_COPULA, R.SEED)
        if ok:
            cols = R.RISKS + ["total"]
            if rep.check(isinstance(j, pd.DataFrame) and set(cols) <= set(j.columns) and len(j) == R.NSIMS_COPULA,
                         f"returns {R.NSIMS_COPULA:,} rows with reserve, premium, cat, total", "a DataFrame with those columns."):
                rep.check(np.allclose(j[R.RISKS].sum(axis=1), j["total"]), "total = sum of the three", "")
                seed_checks(rep, lambda m, cc, n, sd: mod.gaussian_copula(m, cc, n, sd)["total"].to_numpy(), marg.copy(), corr.copy(), 2000)
                ok, s = call(rep, "summarise_joint(joint)", mod.summarise_joint, j)
                if ok:
                    mine = R.copula_summary(j)
                    keys = ["sum_standalone", "diversified", "benefit", "benefit_pct", "p90_total"]
                    good = isinstance(s, dict) and all(close(s.get(k), mine[k], rel_tol=1e-9) for k in keys)
                    rep.check(good, "summarise_joint agrees with numpy on your joint sims",
                              "standalone = 99.5th of each column; diversified = 99.5th of total; benefit = sum - diversified.")
                    own = (mine, j)
                n = CHECK_N["copula"]
                ok, big = call(rep, f"re-run with {n:,} sims (seed 11)", mod.gaussian_copula, marg.copy(), corr.copy(), n, 11)
                if ok:
                    ref = R.reference_joint()
                    sb = R.copula_summary(big)
                    for k in ("sum_standalone", "diversified", "p90_total"):
                        h = ""
                        if k == "diversified" and abs(sb[k] / R.reference_joint(0.0)["diversified"] - 1) < 0.02:
                            h = "matches INDEPENDENT risks: the correlation isn't reaching the normals (z @ L.T with L = cholesky(corr))."
                        elif k == "sum_standalone":
                            h = "each column should reproduce its marginal: np.quantile(marginal, u) with u = norm.cdf(z)."
                        rel_check(rep, f"{k} ({n:,} sims)", sb[k], ref[k], TOL_COP[k], h)
                    pr = sb["pearson"]
                    bad = [f"{a}-{b2}" for (a, b2), (i, k2) in zip((("reserve", "premium"), ("reserve", "cat"), ("premium", "cat")),
                                                                ((0, 1), (0, 2), (1, 2)))
                           if abs(pr[i, k2] - ref["pearson"][i, k2]) > TOL_RHO]
                    rep.check(not bad, "realised correlations of the simulated losses look right",
                              f"off for {', '.join(bad)}. Check the Cholesky step: corr = L @ L.T and z = normals @ L.T.")

    names = ["SA_Reserve", "SA_Premium", "SA_Cat", "Corr", "Other_Risks", "VC_Sum", "VC_Diversified", "VC_Benefit",
             "VC_Benefit_Pct", "VC_Independent", "Cop_SA_Reserve", "Cop_SA_Premium", "Cop_SA_Cat", "Cop_Sum",
             "Cop_Diversified", "Cop_Benefit", "Cop_Benefit_Pct", "Cop_P90", "Cop_Rho_RP", "Cop_Rho_RC", "Cop_Rho_PC",
             "Method_Diff", "Other_Treatment", "Other_Rho", "SCR_Total", "Assumption_Other", "Explain_Difference"]
    b = open_book(rep, x, names)
    if not b:
        return
    rep.section("VarCovar (formulas)")
    caps = [b.num("SA_Reserve"), b.num("SA_Premium"), b.num("SA_Cat")]
    if any(not close(c, st[k], abs_tol=1) for c, k in zip(caps, R.RISKS)):
        rep.warn("stand-alone inputs changed", "expected values use the inputs in your sheet.")
    cm = np.array([[b.cell("Inputs", f"{c}{r}") for c in "BCD"] for r in (10, 11, 12)], dtype=float)
    if not not_started(rep, b, ["VC_Sum", "VC_Diversified", "VC_Benefit", "VC_Benefit_Pct", "VC_Independent"], "var-covar"):
        vc = R.var_covar(caps, cm)
        num_check(rep, b, "VC_Sum", sum(caps), "sum of the three stand-alone capitals.")
        h = "SQRT of c' R c: e.g. SQRT(SUMPRODUCT(MMULT(Corr, Caps) * Caps)) with Caps the vertical range of capitals."
        if close(b.num("VC_Diversified"), sum(caps), abs_tol=1):
            h = "that's the undiversified sum (all correlations = 1). " + h
        elif close(b.num("VC_Diversified"), float(np.sqrt(np.sum(np.square(caps)))), abs_tol=1):
            h = "that's the independent case (all correlations = 0). " + h
        num_check(rep, b, "VC_Diversified", vc, h)
        num_check(rep, b, "VC_Benefit", sum(caps) - vc, "sum - diversified.")
        num_check(rep, b, "VC_Benefit_Pct", 1 - vc / sum(caps), "benefit / sum of stand-alone.", 1e-6, "pct")
        num_check(rep, b, "VC_Independent", float(np.sqrt(np.sum(np.square(caps)))), "SQRT(SUMSQ(Caps)).")
        hardcode_warn(rep, b, ["VC_Sum", "VC_Diversified", "VC_Benefit", "VC_Benefit_Pct"])
    rep.section("Copula (pasted)")
    paste = {"Cop_SA_Reserve": "reserve", "Cop_SA_Premium": "premium", "Cop_SA_Cat": "cat"}
    if not not_started(rep, b, list(paste) + ["Cop_Diversified", "Cop_P90"], "copula results"):
        if own is not None:
            mine, j = own
            vals = {**{nm: mine["standalone"][k] for nm, k in paste.items()}, "Cop_Diversified": mine["diversified"],
                    "Cop_P90": mine["p90_total"]}
            bad = [nm for nm, v in vals.items() if not close(b.num(nm), v, abs_tol=1)]
            rep.check(not bad, "pasted results match your Python run (seed 2026, 20,000 sims)", f"different: {', '.join(bad)}.")
            pr = j[R.RISKS].corr().to_numpy()
            bad = [nm for nm, (i, k) in (("Cop_Rho_RP", (0, 1)), ("Cop_Rho_RC", (0, 2)), ("Cop_Rho_PC", (1, 2)))
                   if not close(b.num(nm), pr[i, k], abs_tol=0.001)]
            rep.check(not bad, "realised correlations match your run", f"different: {', '.join(bad)}. joint[RISKS].corr().")
        else:
            ref = R.reference_joint()
            rel_check(rep, "Cop_Diversified", b.num("Cop_Diversified"), ref["diversified"], TOL_COP["diversified"] * LOOSE)
            rel_check(rep, "Cop_P90", b.num("Cop_P90"), ref["p90_total"], TOL_COP["p90_total"] * LOOSE)
        s3 = sum(b.num(nm) or 0 for nm in paste)
        d = b.num("Cop_Diversified")
        num_check(rep, b, "Cop_Sum", s3, "sum of the three copula stand-alone figures.")
        if d is not None:
            num_check(rep, b, "Cop_Benefit", s3 - d, "Cop_Sum - Cop_Diversified.")
            num_check(rep, b, "Cop_Benefit_Pct", (s3 - d) / s3, "benefit / Cop_Sum.", 1e-6, "pct")
            vcd = b.num("VC_Diversified")
            if vcd is not None:
                num_check(rep, b, "Method_Diff", d - vcd, "Cop_Diversified - VC_Diversified.")
    rep.section("SCR (deliberate ambiguity)")
    tr = b.text("Other_Treatment")
    d, o = b.num("Cop_Diversified"), b.num("Other_Risks")
    if rep.check(tr in OTHER_TREATMENTS, f"Other_Treatment = {tr or 'blank'}", f"one of: {', '.join(OTHER_TREATMENTS)}.") and None not in (d, o):
        if tr == OTHER_TREATMENTS[0]:
            num_check(rep, b, "SCR_Total", d + o, "copula diversified + other risks.")
        else:
            rho = b.num("Other_Rho")
            if rep.check(rho is not None and -1 <= rho <= 1, f"Other_Rho = {rho}", "type the correlation you assume (0 to 1)."):
                num_check(rep, b, "SCR_Total", float(np.sqrt(d * d + o * o + 2 * rho * d * o)),
                          "SQRT(d^2 + o^2 + 2 rho d o) with d = copula diversified, o = other risks.")
                rep.warn("you've taken a diversification credit for other risks",
                         "be ready to say where that correlation comes from: Sam will ask.")
    text_ok(rep, b, "Assumption_Other", "other-risks assumption stated", must=r"other|market|operational|counterparty|add",
            must_hint="say how the £0.4m enters and why.")
    t = text_ok(rep, b, "Explain_Difference", "explanation of the difference", min_chars=250,
                must=r"normal|elliptical|symmetric|skew|tail|shape",
                must_hint="the core point: var-covar is exact only for normal (symmetric) risks; the copula keeps each risk's real shape.")
    hits = [k for k, rx in {"normality / shape": r"normal|elliptic|symmetric|skew|shape",
                            "tail dependence": r"tail depend|extreme.*together|together.*extreme|crisis|cluster|tail",
                            "what the correlation acts on": r"rank|normal score|realis|linear|pearson|spearman",
                            "direction / size of the gap": r"\d"}.items() if re.search(rx, t or "", re.I)]
    if t and len(hits) < 3:
        rep.warn(f"explanation covers {len(hits)} of 4 points ({', '.join(hits)})",
                 "think about: shape of the risks, tail dependence, what the correlation acts on, and which way the gap goes.")


# ==========================================================================
# P4 stress tests
# ==========================================================================
def check_p4(rep: Report, x: Path):
    names = ["OF_2025", "Plan_Result", "OF_Proj", "SCR", "BE_Reserve", "Paid_Total", "CL_Reserve_NoTail", "Tail_Base",
             "Tail_High", "E_Attritional", "Infl_Shock", "Res_Strengthen", "Cat_Event_Max", "SR_Limit", "SR_Trigger",
             "Res_2024", "Res_2025", "Payout", "Payout_T", "Joint_Total", "Infl_Basis", "Assumption_Inflation",
             "RS_Loss", "RS_SR", "RS_RP", "RS_Reserve_Pct", "RS_P90", "RS_Appetite_Met", "Grid", "RS_Narrative"] + \
            [f"S{i}_{k}" for i in (1, 2, 3) for k in ("Loss", "OF", "SR", "RAG", "RP")]
    b = open_book(rep, x, names)
    if not b:
        return
    g = {nm: b.num(nm) for nm in ["OF_Proj", "SCR", "BE_Reserve", "Paid_Total", "CL_Reserve_NoTail", "Tail_Base", "Tail_High",
                                  "E_Attritional", "Infl_Shock", "Res_Strengthen", "Cat_Event_Max", "SR_Limit", "SR_Trigger",
                                  "Res_2024", "Res_2025"]}
    if not close(g["OF_Proj"], R.own_funds_projected(), abs_tol=1) or not close(g["SCR"], R.official_scr()["scr"], abs_tol=1):
        rep.warn("official inputs changed", "expected values below use the inputs in your sheet.")
    joint = np.array([c.value for c in b.v["Joint"]["A"][1:] if isinstance(c.value, (int, float))], dtype=float)
    pay = R.payout_pattern().to_numpy()
    t = np.arange(1, len(pay) + 1)

    def rp_of(loss):
        k = int((joint >= loss).sum())
        return len(joint) / k if k else None

    rep.section("Scenarios")
    basis = b.text("Infl_Basis")
    rep.check(basis in INFL_BASES, f"Infl_Basis = {basis or 'blank'}", f"one of: {', '.join(INFL_BASES)}.")
    level = g["Infl_Shock"] * (g["BE_Reserve"] + g["E_Attritional"])
    persist = float((pay * ((1 + g["Infl_Shock"]) ** t - 1)).sum()) + g["Infl_Shock"] * g["E_Attritional"]
    exp = {
        "S1": persist if basis == INFL_BASES[1] else level,
        "S2": g["Cat_Event_Max"],
        "S3": (g["Paid_Total"] + g["CL_Reserve_NoTail"]) * (g["Tail_High"] - g["Tail_Base"]) + g["Res_Strengthen"] * (g["Res_2024"] + g["Res_2025"]),
    }
    hints = {
        "S1": ("one-off: 5% x (claims provision + 2026 attritional claims). Compounding: each future payment x ((1.05)^t - 1), "
               "summed over the payout table, plus 5% of 2026 attritional claims."),
        "S2": "the scenario event's maximum modelled loss.",
        "S3": "(paid + no-tail reserve) x (High tail - Base tail) [the tail acts on ultimates] + 10% x (AY2024 + AY2025 reserves).",
    }
    if not not_started(rep, b, ["S1_Loss", "S2_Loss", "S3_Loss"], "scenario losses"):
        for sc in ("S1", "S2", "S3"):
            h = hints[sc]
            v = b.num(f"{sc}_Loss")
            if sc == "S3" and close(v, g["BE_Reserve"] * (g["Tail_High"] / g["Tail_Base"] - 1) + g["Res_Strengthen"] * (g["Res_2024"] + g["Res_2025"]), rel_tol=1e-6):
                h = "you scaled the RESERVE by the tail ratio; the tail multiplies ultimates (paid + reserve). " + h
            if sc == "S1" and basis == INFL_BASES[1] and close(v, persist - g["Infl_Shock"] * g["E_Attritional"], abs_tol=1):
                h = "you've left out the 2026 claims: they're hit by the same inflation. " + h
            num_check(rep, b, f"{sc}_Loss", exp[sc], h)
            of = g["OF_Proj"] - exp[sc]
            sr = of / g["SCR"]
            num_check(rep, b, f"{sc}_OF", of, "projected own funds (end-2026) minus the loss.")
            hh = "own funds after / SCR (SCR held at its pre-stress level)."
            if close(b.num(f"{sc}_SR"), (R.own_funds() - exp[sc]) / g["SCR"], abs_tol=1e-4):
                hh = "you started from 31 Dec 2025 own funds; the stress happens during 2026, so start from OF_Proj. " + hh
            num_check(rep, b, f"{sc}_SR", sr, hh, 1e-4, "pct")
            want = rag_text(sr, g["SR_Limit"], g["SR_Trigger"])
            got = b.text(f"{sc}_RAG")
            rep.check(got == want and isinstance(b.raw(f"{sc}_RAG"), str) and str(b.raw(f"{sc}_RAG")).startswith("="),
                      f"{sc}_RAG = {got or 'blank'}",
                      f"should be {want}: a formula using SR_Limit (Red below) and SR_Trigger (Amber below).")
            r_ = rp_of(exp[sc])
            if r_:
                num_check(rep, b, f"{sc}_RP", r_, "COUNT(Joint_Total) / COUNTIF(Joint_Total, \">=\" & loss).", 0.05)
        hardcode_warn(rep, b, [f"S{i}_{k}" for i in (1, 2, 3) for k in ("Loss", "OF", "SR")])
    t_ = text_ok(rep, b, "Assumption_Inflation", "inflation assumption stated", must=r"one.?off|persist|compound|every year|step|run.?off",
                 must_hint="say whether the 5 points hit once or every year until the claims are paid, and why.")
    if t_ and not re.search(r"\d", t_):
        rep.warn("no numbers in the inflation assumption", "say what the other reading would cost.")

    rep.section("Reverse stress test")
    rs = g["OF_Proj"] - g["SR_Limit"] * g["SCR"]
    v = b.num("RS_Loss")
    rep.check(close(v, rs, abs_tol=100), f"RS_Loss = {fmt(v)}",
              "the loss L with (OF_Proj - L) / SCR = 150%. Goal Seek RS_SR to 1.5 by changing RS_Loss, or solve it.")
    if v is not None:
        num_check(rep, b, "RS_SR", (g["OF_Proj"] - v) / g["SCR"], "(OF_Proj - RS_Loss) / SCR.", 1e-4, "pct")
        r_ = rp_of(v)
        if r_:
            num_check(rep, b, "RS_RP", r_, "COUNT(Joint_Total) / COUNTIF(Joint_Total, \">=\" & RS_Loss).", 0.05)
        num_check(rep, b, "RS_Reserve_Pct", v / g["BE_Reserve"], "RS_Loss / claims provision.", 1e-4, "pct")
    p90 = float(np.percentile(joint, 90))
    num_check(rep, b, "RS_P90", p90, "PERCENTILE.INC(Joint_Total, 0.9).")
    want = "Yes" if p90 <= rs else "No"
    rep.check(b.text("RS_Appetite_Met").lower() == want.lower(), f"RS_Appetite_Met = {b.text('RS_Appetite_Met') or 'blank'}",
              "compare the 1-in-10 loss with the breaking loss: is the appetite met?")
    ws = b.v["Reverse"]
    grid = np.array([[c.value for c in row] for row in ws["B12:G17"]], dtype=object)
    if all(v_ is None for v_ in grid.ravel()):
        rep.check(False, "grid: all 36 cells blank", "not started yet. Data > What-If Analysis > Data Table, or direct formulas.")
    else:
        cats = [ws[f"A{12 + i}"].value for i in range(6)]
        pcts = [ws[f"{c}11"].value for c in "BCDEFG"]
        exp_g = np.array([[(g["OF_Proj"] - c - p_ * g["BE_Reserve"]) / g["SCR"] for p_ in pcts] for c in cats])
        okg = all(isinstance(v_, (int, float)) for v_ in grid.ravel()) and np.allclose(grid.astype(float), exp_g, atol=1e-4)
        rep.check(okg, "grid values: solvency ratio after each cat loss / reserve deterioration pair",
                  "(OF_Proj - cat loss - pct x BE_Reserve) / SCR. If you used a Data Table, check the row and column input cells.")
    cf = b.f["Reverse"].conditional_formatting
    if not list(cf):
        rep.warn("no conditional formatting on the grid", "shade the cells below 150% (and 170%) so the breaking frontier is visible.")
    t_ = text_ok(rep, b, "RS_Narrative", "reverse stress narrative", min_chars=200,
                 must=r"\d", must_hint="say what breaks it, how likely (return period), and what management could do.")
    hits = [k for k, rx in {"size": r"£|\bm\b|million", "likelihood": r"1.in.|return period|every \d+|likel|probab",
                            "combination": r"plus|combin|together|and a|pair", "action": r"reinsur|capital|growth|dividend|retain|action|lever"}.items()
            if re.search(rx, t_ or "", re.I)]
    if t_ and len(hits) < 4:
        rep.warn(f"narrative covers {len(hits)} of 4 elements ({', '.join(hits)})", "size, likelihood, a plausible combination, management actions.")


# ==========================================================================
# P5 dashboard
# ==========================================================================
def has_chart(path: Path, sheet_title: str) -> bool:
    try:
        with zipfile.ZipFile(path) as z:
            return any(n.startswith("xl/charts/chart") for n in z.namelist())
    except zipfile.BadZipFile:
        return False


def check_p5(rep: Report, x: Path):
    names = ["Dash_OwnFunds", "Dash_SCR", "Dash_SR", "Dash_OF_Proj", "Dash_Loss_1in10", "Dash_SR_1in10", "Dash_Cat_Pct",
             "Dash_RAG_SR", "Dash_RAG_1in10", "Dash_RAG_Cat", "Basis_1in10", "Brk_Reserve", "Brk_Premium", "Brk_Cat",
             "Brk_Diversification", "Brk_Other", "Brk_SCR", "Half_SR_1in10", "Assumption_1in10", "Dash_Message"] + \
            [f"Sens_{lab}_{k}" for lab, _ in SENS_ROWS for k in ("SCR", "SR")]
    b = open_book(rep, x, names)
    if not b:
        return
    of, ofp = R.own_funds(), R.own_funds_projected()
    sc = R.official_scr()
    scr = sc["scr"]
    st = R.standalone()
    rep.section("Headline numbers")
    if not_started(rep, b, ["Dash_OwnFunds", "Dash_SCR", "Dash_SR", "Dash_SR_1in10"], "dashboard"):
        return
    num_check(rep, b, "Dash_OwnFunds", of, "own funds at 31 Dec 2025.")
    h = "copula insurance SCR + other risks (the official internal-model aggregation)."
    if close(b.num("Dash_SCR"), R.var_covar_results()["diversified"] + R.other_risks(), abs_tol=1):
        h = "that's the var-covar SCR; the headline is the internal model (copula). " + h
    elif close(b.num("Dash_SCR"), sc["insurance"], abs_tol=1):
        h = "other risks are missing. " + h
    num_check(rep, b, "Dash_SCR", scr, h)
    num_check(rep, b, "Dash_SR", of / scr, "own funds / SCR.", 1e-4, "pct")
    num_check(rep, b, "Dash_OF_Proj", ofp, "projected own funds at end-2026, before any stress.")
    basis = b.text("Basis_1in10")
    if rep.check(basis in ONE_IN_TEN_BASES, f"Basis_1in10 = {basis or 'blank'}", f"one of: {'; '.join(ONE_IN_TEN_BASES)}."):
        d = R.dashboard(basis=basis)
        num_check(rep, b, "Dash_Loss_1in10", d["loss_1in10"], "the 1-in-10 loss on the basis in the dropdown (from Inputs).")
        hh = "(projected own funds - 1-in-10 loss) / SCR."
        if close(b.num("Dash_SR_1in10"), (of - d["loss_1in10"]) / scr, abs_tol=1e-4):
            hh = "start from PROJECTED end-2026 own funds: the event happens during the plan year. " + hh
        num_check(rep, b, "Dash_SR_1in10", d["sr_1in10"], hh, 1e-4, "pct")
        if basis == ONE_IN_TEN_BASES[2]:
            rep.warn("1-in-10 read as a single cat event", "a £0.4m test can't threaten a 150% limit. Is that what the board meant?")
    num_check(rep, b, "Dash_Cat_Pct", st["cat"] / of, "cat stand-alone 1-in-200 (over AAL) / own funds.", 1e-4, "pct")
    rep.section("Appetite RAG (formulas)")
    for nm, val_nm, metric in (("Dash_RAG_SR", "Dash_SR", "solvency_ratio_current"),
                               ("Dash_RAG_1in10", "Dash_SR_1in10", "solvency_ratio_after_1in10"),
                               ("Dash_RAG_Cat", "Dash_Cat_Pct", "cat_1in200_pct_own_funds")):
        v = b.num(val_nm)
        want = R.rag(v, metric) if v is not None else None
        raw = b.raw(nm)
        rep.check(b.text(nm) == want and isinstance(raw, str) and raw.startswith("="), f"{nm} = {b.text(nm) or 'blank'}",
                  f"should be {want}, as a formula on the appetite limits and triggers in Inputs (watch the direction for cat: lower is better).")
    rep.section("Risk breakdown")
    exp_b = {"Brk_Reserve": st["reserve"], "Brk_Premium": st["premium"], "Brk_Cat": st["cat"],
             "Brk_Diversification": sc["insurance"] - sum(st.values()), "Brk_Other": sc["other"], "Brk_SCR": scr}
    bad = [k for k, v in exp_b.items() if not close(b.num(k), v, abs_tol=1)]
    h = "stand-alone capitals, then diversification as a NEGATIVE number (copula SCR - sum), other risks, and the SCR."
    if "Brk_Diversification" in bad and close(b.num("Brk_Diversification"), -exp_b["Brk_Diversification"], abs_tol=1):
        h = "diversification should be negative so the bars add up to the SCR. " + h
    rep.check(not bad, "breakdown adds up: stand-alone + diversification + other = SCR", f"wrong: {', '.join(bad)}. {h}")
    rep.section("Correlation sensitivity (var-covar)")
    for lab, mult in SENS_ROWS:
        vc = R.var_covar([st[k] for k in R.RISKS], R.corr_matrix(mult)) + R.other_risks()
        num_check(rep, b, f"Sens_{lab}_SCR", vc, f"var-covar with every correlation x {mult}, plus other risks.")
        num_check(rep, b, f"Sens_{lab}_SR", of / vc, "own funds / that SCR.", 1e-4, "pct")
    half = R.official_scr(0.5)
    num_check(rep, b, "Half_SR_1in10", (ofp - half["p90_total"]) / half["scr"],
              "(projected own funds - 1-in-10 loss at half correlations) / (copula SCR at half + other).", 1e-4, "pct")
    rep.section("One page, colour and a chart")
    ws = b.f["Dashboard"]
    rep.check(has_chart(x, "Dashboard"), "a chart is in the workbook",
              "add a chart of the risk breakdown (Insert > Charts). A waterfall or a column chart both work.")
    rep.check(len(list(ws.conditional_formatting)) > 0, "conditional formatting on the Dashboard",
              "colour the RAG cells: Home > Conditional Formatting > New Rule > 'Format only cells that contain' text Red / Amber / Green.")
    fit = bool(ws.sheet_properties.pageSetUpPr and ws.sheet_properties.pageSetUpPr.fitToPage)
    one = fit and (ws.page_setup.fitToHeight in (1, "1")) and (ws.page_setup.fitToWidth in (1, "1"))
    rep.check(one, "prints on one page", "Page Layout > Scale to Fit: Width 1 page, Height 1 page. Check with Ctrl+P.")
    rep.section("Writing")
    text_ok(rep, b, "Assumption_1in10", "1-in-10 assumption stated", must=r"combined|all risks|stand.?alone|single|cat|whole",
            must_hint="say what you've taken 'a 1-in-10 year event' to mean and why.")
    t = text_ok(rep, b, "Dash_Message", "message for Ruth", min_chars=80, must=r"\d")
    if t:
        from checks.common import word_count
        wc = word_count(t)
        if wc > 90:
            rep.warn(f"message is {wc} words", "Ruth asked for three bullets she can read in ten seconds.")
        if not re.search(r"red|breach|below|not met", t, re.I) and R.dashboard(basis=basis if basis in ONE_IN_TEN_BASES else ONE_IN_TEN_BASES[0])["rag_1in10"] == "Red":
            rep.warn("the message doesn't say the 1-in-10 test is breached", "that's the one thing Ruth must not learn from someone else.")
    rep.info("Now try:  role-play capital B 5  (Ruth will challenge the correlations).")


# ==========================================================================
def run(n: int, solution=False, xlsx=None, py=None) -> int:
    folder, base, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"capital B / problem {n}: {FOLDERS[n]}{'  [SOLUTION]' if solution else ''}", f"review capital B {n}")
    _dispatch(rep, n, x, p)
    return rep.summary()


def collect(n: int, solution=False, xlsx=None, py=None) -> Report:
    """Run the checks without printing; play.py reads rep.results."""
    folder, base, x, p = paths(n, solution, xlsx, py)
    rep = Report(f"capital B / problem {n}", f"review capital B {n}", quiet=True)
    _dispatch(rep, n, x, p)
    return rep


def _dispatch(rep: Report, n: int, x, p):
    if n == 1:
        check_p1(rep, x, p)
    elif n == 2:
        check_p2(rep, x, p)
    elif n == 3:
        check_p3(rep, x, p)
    elif n == 4:
        check_p4(rep, x)
    elif n == 5:
        check_p5(rep, x)
    else:
        raise KeyError(n)
    _ = RA
