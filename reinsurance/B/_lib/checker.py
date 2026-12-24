"""Checks for track reinsurance/B. Called by the repo-root check.py:

    python check.py reinsurance B <n>             # checks your starter.py / starter.xlsx / reply
    python check.py reinsurance B <n> --solution  # checks the model solution (sanity test)

How simulations are checked
* Deterministic pieces (fits, layer arithmetic, return-period tables on a given input) must match exactly.
* Your simulation functions are called with the checker's own seed and inputs. A simulated statistic
  passes if it is within about 4 simulation standard errors of a high-precision reference. A correct
  method passes whatever order you draw your random numbers in; a wrong one fails by much more than that.
* Values pasted into Excel are checked the same way (they should come from 100,000 years).
Excel values are read from SAVED files (openpyxl, data_only=True): save in Excel first.
"""
from __future__ import annotations

import functools
import importlib.util
import math
import pathlib
import re
import tempfile
import traceback

import numpy as np
import openpyxl
import pandas as pd

from . import reference as R

TRACK = pathlib.Path(__file__).resolve().parents[1]
FOLDERS = {1: "p1_severity_fit", 2: "p2_layer_simulation", 3: "p3_cat_xol",
           4: "p4_programme_comparison", 5: "p5_recommendation"}
N_STUDENT = R.N_CHECK            # years the student simulates (and the checker asks for)
N_REF = 1_000_000                # years in the reference simulations
Z = 4.0                          # tolerance in standard errors


# ------------------------------------------------------------------ plumbing
class Report:
    def __init__(self, title, n):
        self.title, self.n, self.n_pass, self.n_fail, self.n_warn = title, n, 0, 0, 0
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
        return bool(cond)

    def done(self):
        print(f"\n{self.n_pass} passed, {self.n_fail} failed, {self.n_warn} notes.")
        if self.n_fail == 0:
            print(f"All checks passed. Now ask for a review:  review reinsurance B {self.n}")
        return 0 if self.n_fail == 0 else 1


def num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def close(a, e, rel=1e-6, abs_=0.5):
    a = num(a)
    return a is not None and abs(a - e) <= max(abs_, rel * abs(e))


def fmt(v):
    v2 = num(v)
    if v2 is None:
        return repr(v)
    return f"{v2:,.4f}" if abs(v2) < 10 else f"{v2:,.0f}"


class Workbook:
    def __init__(self, path):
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
        """True if most formulas carry no saved value (file never saved by Excel). A few formulas may
        legitimately return "" (saved as empty), so only a majority counts."""
        n_f = n_empty = 0
        for ws in self.f.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        n_f += 1
                        n_empty += self.v[ws.title][c.coordinate].value is None
        return n_f > 0 and n_empty > n_f / 2

    def n_charts(self):
        return sum(len(ws._charts) for ws in self.f.worksheets)


def open_workbook(rep, path):
    if not path.exists():
        rep.fail(f"{path.name} not found", f"expected at {path}")
        return None
    try:
        wb = Workbook(path)
    except Exception as e:  # noqa: BLE001
        rep.fail(f"could not open {path.name}: {e}", "Close the file in Excel if it is open, then re-run.")
        return None
    if wb.unsaved():
        rep.warn("some formulas have no saved values: open the workbook in Excel, let it calculate, Save, re-run.")
    return wb


def load_module(rep, path):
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
                 f"Run it directly (python {path.name}) and fix the first error.")
        return None


def call(rep, label, fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), True
    except NotImplementedError:
        rep.fail(f"{label}: not implemented yet", "Replace the `raise NotImplementedError` with your code.")
    except (Exception, SystemExit) as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)[-1]
        rep.fail(f"{label} raised {type(e).__name__}: {e}", f"line {tb.lineno}: {tb.line}")
    return None, False


def named_value(rep, wb, name):
    try:
        v = wb.named(name)
    except KeyError:
        rep.fail(f"{name}: named cell missing", "Do not delete or rename named cells (Formulas > Name Manager).")
        return None, False
    if v is None or (isinstance(v, str) and not v.strip()):
        rep.fail(f"{name} is blank", "Fill the yellow cell (and save).")
        return None, False
    return v, True


def named_check(rep, wb, name, expected, hint, rel=1e-6, abs_=0.5):
    v, ok = named_value(rep, wb, name)
    if not ok:
        return False
    return rep.check(close(v, expected, rel, abs_), f"{name} = {fmt(v)}", f"expected {fmt(expected)}. {hint}")


def assumption_xl(rep, wb, name, allowed, hint):
    v, ok = named_value(rep, wb, name)
    if not ok:
        return None
    v = str(v).strip().upper()
    if v not in [a.upper() for a in allowed]:
        rep.fail(f"assumption {name} = {v or '(blank)'}", f"Choose one of {allowed}. {hint}")
        return None
    rep.ok(f"assumption {name} = {v} (graded on this basis)")
    return v


def paths(n, solution):
    folder = TRACK / FOLDERS[n]
    base = folder / "solutions" if solution else folder
    return folder, base / ("solution.xlsx" if solution else "starter.xlsx"), base / ("solution.py" if solution else "starter.py")


def check_reply(rep, folder, solution, name="reply.md", min_words=60, max_words=450, must=()):
    md = folder / ("solutions/" + name if solution else name)
    rep.section(f"Written reply ({name})")
    if not md.exists():
        rep.fail(f"{name} not found", "Write your reply in the problem folder.")
        return None
    text = md.read_text(encoding="utf-8", errors="replace")
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    words = len(re.findall(r"\b\w+\b", body))
    rep.check("TODO" not in body, "no TODO placeholders left", f"Replace every TODO in {name}.")
    rep.check(min_words <= words <= max_words, f"length {words} words ({min_words}-{max_words})",
              "Managers read short replies: the numbers, your judgement, one caveat.")
    for pattern, what, hint in must:
        rep.check(re.search(pattern, without_template(body), flags=re.I), f"mentions {what}", hint)
    rep.warn(f"the quality of the writing is graded with rubric.md: ask  review reinsurance B {rep.n}")
    return body


def without_template(body):
    """Drop unfinished template paragraphs (they contain TODO) and headings, so the template's own
    wording can't satisfy a content check."""
    paras = re.split(r"\n\s*\n", body)
    keep = [p for p in paras if "TODO" not in p]
    return "\n\n".join(ln for ln in "\n".join(keep).splitlines() if not ln.lstrip().startswith("#"))


# --------------------------------------------------------------- tolerances
def mean_tol(sample, n=N_STUDENT):
    return Z * np.std(sample) / math.sqrt(n) + Z * np.std(sample) / math.sqrt(len(sample))


def mean_ok(got, sample, n=N_STUDENT, slack=1.0):
    g = num(got)
    return g is not None and abs(g - np.mean(sample)) <= mean_tol(sample, n) + slack


def prob_ok(got, p, n=N_STUDENT, slack=1e-4):
    g = num(got)
    return g is not None and abs(g - p) <= Z * math.sqrt(max(p * (1 - p), 1e-9) / n) + slack


def quantile_band(sample, p, n=N_STUDENT):
    se = math.sqrt(p * (1 - p) / n)
    return (float(np.quantile(sample, max(0.0, p - Z * se))), float(np.quantile(sample, min(1.0, p + Z * se))))


def quantile_ok(got, sample, p, n=N_STUDENT, slack=1.0):
    g = num(got)
    lo, hi = quantile_band(sample, p, n)
    return g is not None and lo - slack - 1e-6 * abs(lo) <= g <= hi + slack + 1e-6 * abs(hi)


def std_ok(got, sample, n=N_STUDENT):
    g = num(got)
    s = np.std(sample)
    se = math.sqrt(np.var((sample - sample.mean()) ** 2) / n) / (2 * s)
    return g is not None and abs(g - s) <= Z * se + 0.002 * s


# ------------------------------------------------------------------ P1
def check_1(solution=False):
    rep = Report("reinsurance B / problem 1: severity fit above a threshold", 1)
    folder, _, py = paths(1, solution)
    mod = load_module(rep, py)
    x = R.as_if_listing()["as_if"].to_numpy()
    comp = R.complete_above()
    if mod:
        rep.section("Assumptions")
        u = num(getattr(mod, "THRESHOLD", None))
        if u is None:
            rep.fail("THRESHOLD is not set", "Set THRESHOLD at the top of starter.py to the number you fit above.")
        elif u < comp:
            rep.fail(f"THRESHOLD = {u:,.0f} is below where the listing is complete",
                     f"£250k nominal at 2019Q1 is about £{comp:,.0f} in 2026Q3 money. Below that, early years are "
                     "missing losses (they were under £250k when they happened), so the fit is biased.")
            u = None
        else:
            n_above = int((x > u).sum())
            rep.ok(f"THRESHOLD = {u:,.0f} (complete above {comp:,.0f}); {n_above} losses above it")
            if n_above < 20:
                rep.warn(f"only {n_above} losses above your threshold: is that enough to fit two parameters?")
        model = str(getattr(mod, "CHOSEN_MODEL", "") or "").strip().upper()
        rep.check(model in ("PARETO", "LOGNORMAL"), f"CHOSEN_MODEL = {model or '(blank)'}",
                  'Set CHOSEN_MODEL to "PARETO" or "LOGNORMAL" and explain it in reply.md.')
        rep.section("Fits")
        test_us = [v for v in (u, 450_000) if v is not None]
        for tu in dict.fromkeys(test_us):
            ref = R.p1_answers(tu)
            a, ok = call(rep, f"fit_pareto(x, {tu:,.0f})", mod.fit_pareto, x, tu)
            if ok:
                if close(a, ref["alpha"], rel=1e-3, abs_=0):
                    rep.ok(f"fit_pareto at {tu:,.0f}: alpha = {a:.4f}")
                else:
                    bad_all = R.fit_pareto(x, R.LISTING_THRESHOLD)
                    hint = ("Use only the losses strictly above u, with scale fixed at u: "
                            "stats.pareto.fit(y, floc=0, fscale=u). Closed form: n / sum(log(y/u)).")
                    if close(a, bad_all, rel=1e-3, abs_=0):
                        hint = "That is the fit with u = 250,000: filter to x > u first, and use u as the scale."
                    rep.fail(f"fit_pareto at {tu:,.0f}: alpha = {fmt(a)}, expected {ref['alpha']:.4f}", hint)
            ln, ok = call(rep, f"fit_lognormal(x, {tu:,.0f})", mod.fit_lognormal, x, tu)
            if ok:
                try:
                    mu, s = (float(v) for v in ln)
                except Exception:  # noqa: BLE001
                    rep.fail("fit_lognormal should return (mu, sigma)", "return np.log(scale), s")
                    continue
                if close(mu, ref["mu"], rel=1e-3, abs_=0) and close(s, ref["sigma"], rel=1e-3, abs_=0):
                    rep.ok(f"fit_lognormal at {tu:,.0f}: mu = {mu:.4f}, sigma = {s:.4f}")
                else:
                    ly = np.log(x[x > tu])
                    hint = "Fit the EXCESS y = x - u (losses above u only), with floc=0; mu = log(scale), sigma = s."
                    if close(mu, ly.mean(), rel=1e-3, abs_=0):
                        hint = "You fitted log(x). The model here is for the excess over the threshold: fit x - u."
                    elif close(s, ref["mu"], rel=1e-3, abs_=0) or close(mu, ref["sigma"], rel=1e-3, abs_=0):
                        hint = "mu and sigma are swapped: return (mu, sigma)."
                    rep.fail(f"fit_lognormal at {tu:,.0f}: ({fmt(mu)}, {fmt(s)}), expected "
                             f"({ref['mu']:.4f}, {ref['sigma']:.4f})", hint)
        rep.section("Goodness of fit")
        grid = [500_000, 1_000_000, 1_500_000, 9_000_000]
        me, ok = call(rep, "mean_excess", mod.mean_excess, x, grid)
        if ok:
            exp_me = R.mean_excess(x, grid)
            me = np.asarray(me, float)
            good = me.shape == exp_me.shape and np.allclose(me[:3], exp_me[:3], rtol=1e-6) and np.isnan(me[3])
            rep.check(good, "mean_excess at 0.5m / 1m / 1.5m (and NaN above the largest loss)",
                      f"expected {np.round(exp_me[:3], 0)}. e(d) = mean of (x - d) over x > d only, not over all x.")
        if u is not None:
            ref = R.p1_answers(u)
            res, ok = call(rep, "compare", mod.compare, x, u, ref["alpha"], ref["mu"], ref["sigma"])
            if ok:
                n = ref["n_above"]
                exp = {"n": n, "loglik_pareto": ref["loglik_pareto"], "loglik_lognormal": ref["loglik_lognormal"],
                       "aic_pareto": 2 - 2 * ref["loglik_pareto"], "aic_lognormal": 4 - 2 * ref["loglik_lognormal"],
                       "observed_above": ref["tail"]["observed"], "pareto_above": ref["tail"]["pareto"],
                       "lognormal_above": ref["tail"]["lognormal"]}
                hints = {"aic_pareto": "AIC = 2k - 2 log L with k = 1 for the Pareto (alpha only: u is fixed).",
                         "aic_lognormal": "k = 2 for the lognormal (mu and sigma).",
                         "loglik_lognormal": "logpdf of the EXCESS (x - u), with scale = exp(mu).",
                         "lognormal_above": "n x stats.lognorm.sf(level - u, sigma, scale=exp(mu)).",
                         "pareto_above": "n x (u / level) ** alpha."}
                bad = [k for k, v in exp.items() if not (isinstance(res, dict) and close(res.get(k), v, rel=1e-4, abs_=1e-6))]
                if bad:
                    k = bad[0]
                    got = res.get(k) if isinstance(res, dict) else res
                    rep.fail(f"compare(): {k} = {fmt(got)}, expected {fmt(exp[k])}",
                             hints.get(k, "Check the definitions in the docstring."))
                else:
                    rep.ok(f"compare(): log-likelihoods, AIC (Pareto {exp['aic_pareto']:,.1f} vs lognormal "
                           f"{exp['aic_lognormal']:,.1f}) and the tail counts")
            with tempfile.TemporaryDirectory() as td:
                import matplotlib
                matplotlib.use("Agg")
                out, ok = call(rep, "make_plots", mod.make_plots, x, u, ref["alpha"], ref["mu"], ref["sigma"], td)
                if ok:
                    names = {pathlib.Path(p).name for p in (out or [])}
                    files = {p.name for p in pathlib.Path(td).glob("*.png") if p.stat().st_size > 2000}
                    want = {"qq_pareto.png", "qq_lognormal.png", "mean_excess.png"}
                    rep.check(want <= files and want <= names, "three plots saved (QQ Pareto, QQ lognormal, mean excess)",
                              f"expected {sorted(want)} in outdir and their paths returned; got {sorted(files)}")
            plots = (folder / "solutions" / "plots") if solution else (folder / "plots")
            if not list(plots.glob("*.png")):
                rep.warn(f"no plots in {plots.relative_to(TRACK.parents[1])} yet: run starter.py and look at them.")
    check_reply(rep, folder, solution, must=[(r"alpha|α", "the Pareto alpha", "Quote the fitted alpha."),
                                             (r"\b(pareto|lognormal)\b", "your choice", "Say which curve you choose.")])
    return rep.done()


# ------------------------------------------------------------------ P2
@functools.lru_cache(maxsize=None)
def ref_layer(lam, alpha, u, ret, lim, aal, qs=R.QS):
    return R.simulate_layer_annual(lam, alpha, u, ret, lim, aal, N_REF, np.random.default_rng(7), qs=qs)


def check_2(solution=False):
    rep = Report("reinsurance B / problem 2: frequency-severity simulation of Layer 1", 2)
    folder, _, py = paths(2, solution)
    mod = load_module(rep, py)
    if mod:
        rep.section("Assumption")
        ex = getattr(mod, "EXCLUDE_2025", None)
        if not isinstance(ex, (bool, np.bool_)):
            rep.fail(f"EXCLUDE_2025 = {ex!r}", "Set EXCLUDE_2025 = True or False at the top of starter.py.")
            ex = None
        else:
            rep.ok(f"EXCLUDE_2025 = {ex} (graded on this basis)")
        rep.section("Frequency")
        a_if = R.as_if_listing()
        vy = R.vehicle_years()
        for e in ([bool(ex)] if ex is not None else []) + ([not ex] if ex is not None else [True, False]):
            lam, ok = call(rep, f"frequency(exclude_2025={e})", mod.frequency, a_if, vy, R.U_MGR, e)
            if ok:
                exp = R.frequency(R.U_MGR, e)
                hint = ("(losses > u in the years used) / (vehicle-years in the same years) x 2026 vehicle-years. "
                        "Strictly above u.")
                if close(lam, R.frequency(R.U_MGR, not e), rel=1e-9, abs_=0):
                    hint = "That is the other choice: check how exclude_2025 drops 2025 from BOTH the counts and the exposure."
                elif close(lam, ((a_if["as_if"] > R.U_MGR).sum() / 7), rel=1e-9, abs_=0):
                    hint = "That is a simple average count a year: weight by exposure and scale to 2026 vehicle-years."
                rep.check(close(lam, exp, rel=1e-9, abs_=1e-9), f"lambda = {fmt(lam)}", f"expected {exp:.4f}. {hint}")
        rep.section("summarise() on a known array")
        arr = np.array([0.0, 0.0, 100.0, 300.0, 0.0, 1000.0, 50.0, 0.0, 0.0, 2000.0])
        s, ok = call(rep, "summarise", mod.summarise, arr)
        if ok:
            exp = {"mean": arr.mean(), "std": arr.std(ddof=1), "p_attach": 0.5, "q99": np.quantile(arr, 0.99)}
            bad = [k for k in exp if not (isinstance(s, dict) and close(s.get(k), exp[k], rel=1e-9, abs_=1e-9))]
            rep.check(not bad, "summarise: mean, std (ddof=1), p_attach, q99",
                      f"{bad[0] if bad else ''}: expected {exp.get(bad[0]) if bad else ''}. "
                      "std uses ddof=1; p_attach = share of years with a recovery > 0; q99 = np.quantile(a, 0.99).")
        rep.section("Simulation (checker's seed, 100,000 years, compared with a 1,000,000-year reference)")
        cases = [("Layer 1, manager's lambda", R.LAMBDA_MGR, R.ALPHA_MGR, R.U_MGR, R.L1_RET, R.L1_LIM, R.L1_AAL),
                 ("Layer 2 (5m xs 3m)", R.LAMBDA_MGR, R.ALPHA_MGR, R.U_MGR, R.L2_RET, R.L2_LIM, 10_000_000),
                 ("busy year test, AAL binds", 40.0, 1.6, 450_000, 1_000_000, 2_000_000, 6_000_000)]
        out1 = None
        for label, lam, al, uu, ret, lim, aal in cases:
            got, ok = call(rep, f"simulate_layer_annual [{label}]", mod.simulate_layer_annual,
                           lam, al, uu, ret, lim, aal, N_STUDENT, np.random.default_rng(12345))
            if not ok:
                break
            got = np.asarray(got, float)
            if got.shape != (N_STUDENT,):
                rep.fail(f"[{label}] returned shape {got.shape}", f"Return one value per year: shape ({N_STUDENT},).")
                break
            if out1 is None:
                out1 = got
            ref = ref_layer(lam, al, uu, ret, lim, aal)
            if mean_ok(got.mean(), ref):
                rep.ok(f"[{label}] mean {got.mean():,.0f} (reference {ref.mean():,.0f} ± {mean_tol(ref):,.0f})")
            else:
                hint = "Check each step against the docstring."
                diag = {"QS not applied: the layer acts on 80% of each loss":
                        ref_layer(lam, al, uu, ret, lim, aal, qs=0.0),
                        "AAL not applied: cap each YEAR's total at the AAL (not each loss)":
                        ref_layer(lam, al, uu, ret, lim, 1e18)}
                for msg, alt in diag.items():
                    if abs(alt.mean() - ref.mean()) > 3 * mean_tol(ref) and mean_ok(got.mean(), alt):
                        hint = msg
                lomax = R.simulate_layer_annual(lam, al, uu, ret + uu * (1 - R.QS), lim, aal, 400_000,
                                                np.random.default_rng(3))
                if abs(lomax.mean() - ref.mean()) > 3 * mean_tol(ref) and mean_ok(got.mean(), lomax):
                    hint = ("Your severities look shifted down by u: rng.pareto(alpha) is the Lomax. "
                            "Use u * (1 + rng.pareto(alpha)) or u * U ** (-1 / alpha).")
                rep.fail(f"[{label}] mean {got.mean():,.0f}, reference {ref.mean():,.0f} ± {mean_tol(ref):,.0f}", hint)
            p_ref = (ref > 0).mean()
            rep.check(prob_ok((got > 0).mean(), p_ref), f"[{label}] P(attach) {(got > 0).mean():.4f}",
                      f"reference {p_ref:.4f}. The layer attaches when 80% of a loss exceeds the retention.")
            rep.check(std_ok(got.std(), ref), f"[{label}] standard deviation {got.std():,.0f}",
                      f"reference {ref.std():,.0f}. Is each loss drawn independently, and the count Poisson?")
            if label.startswith("busy"):
                rep.check(got.max() <= aal + 1e-6, f"[{label}] no year above the AAL", "Cap each year's total at the AAL.")
        if out1 is not None:
            again, ok = call(rep, "simulate_layer_annual (same seed again)", mod.simulate_layer_annual,
                             R.LAMBDA_MGR, R.ALPHA_MGR, R.U_MGR, R.L1_RET, R.L1_LIM, R.L1_AAL, N_STUDENT,
                             np.random.default_rng(12345))
            if ok:
                rep.check(np.array_equal(np.asarray(again, float), out1), "reproducible: same seed, same answer",
                          "Use only the rng passed in (no np.random.seed, no default_rng() inside the function).")
    check_reply(rep, folder, solution, must=[(r"1\.0\d?\s*m|1,0\d\d,\d{3}|1\.02|burning", "the burning cost",
                                              "Compare with January's burning cost (£1.02m)."),
                                             (r"2025", "your 2025 decision", "Say whether 2025 is in the frequency.")])
    return rep.done()


# ------------------------------------------------------------------ P3
@functools.lru_cache(maxsize=None)
def ref_cat(basis):
    ev = R.load_events()
    y, g = R.simulate_cat_events(ev, N_REF, np.random.default_rng(7))
    return R.cat_annual(y, g, N_REF, basis)


def tiny_cat():
    year = np.array([0, 0, 1, 2, 2, 2, 4])
    gross = np.array([5e6, 9e6, 2e6, 6e6, 7e6, 8e6, 20e6])
    return year, gross, 6


def check_3(solution=False):
    rep = Report("reinsurance B / problem 3: cat XoL, occurrence vs aggregate", 3)
    folder, xlsx, py = paths(3, solution)
    wb = open_workbook(rep, xlsx)
    mod = load_module(rep, py)
    basis = None
    ev = R.load_events()
    if wb:
        rep.section("Assumption")
        basis = assumption_xl(rep, wb, "CatBasis", ["NET", "GROSS"],
                              "Does the 3m retention apply to 100% of the event loss, or to Corvane's 80% after the QS?")
        note, _ = named_value(rep, wb, "CatBasisNote")
        if note:
            rep.ok("basis explained (Inputs!B4)")
    if mod and basis:
        pb = str(getattr(mod, "BASIS", "") or "").strip().upper()
        rep.check(pb == basis, f"starter.py BASIS = {pb or '(blank)'} matches Excel",
                  f'Set BASIS = "{basis}" in starter.py (the same as Inputs!B3), then re-run it and re-paste.')
    if wb and basis:
        cover, rec = R.cat_shares(basis)
        rep.section("Inputs")
        named_check(rep, wb, "CoverShare", cover, 'NET: 1 - QS (the cover sees 80% of the event). GROSS: 1.', abs_=1e-9)
        named_check(rep, wb, "RecShare", rec, "NET: Corvane keeps 100% of recoveries. GROSS: 80% (shared with the QS).",
                    abs_=1e-9)
        named_check(rep, wb, "Occ_AAL", 16_000_000, "limit x (1 + number of reinstatements)")
        rep.section("Event set (Events sheet)")
        wsv, wsf = wb.v["Events"], wb.f["Events"]
        s = ev.sort_values("event_loss", ascending=False, kind="stable")
        cum = s["annual_rate"].cumsum().to_numpy()
        lay = R.layer(cover * ev["event_loss"].to_numpy(), 3_000_000, 8_000_000)
        probe = [2, 3, 11, 101, 1001, len(ev) + 1]
        cols = {"F": ("covered_loss", lambda i: cover * ev["event_loss"].iloc[i], "=E2*CoverShare"),
                "G": ("occ_layer_loss", lambda i: lay[i], "=MIN(Occ_Lim,MAX(0,F2-Occ_Ret))"),
                "H": ("cum_rate", lambda i: cum[i], "running total of the rate, largest event first: =SUM($D$2:D2)"),
                "I": ("exceedance_prob", lambda i: 1 - math.exp(-cum[i]), "=1-EXP(-H2): Poisson, P(at least one event this big)"),
                "J": ("return_period", lambda i: 1 / (1 - math.exp(-cum[i])), "=1/I2")}
        for col, (label, f, hint) in cols.items():
            vals = [wsv[f"{col}{r}"].value for r in probe]
            exp = [f(r - 2) for r in probe]
            bad = [(r, v, e) for r, v, e in zip(probe, vals, exp) if not close(v, e, rel=1e-6, abs_=1e-6)]
            if bad:
                r, v, e = bad[0]
                rep.fail(f"Events!{col}{r} ({label}) = {fmt(v)}, expected {fmt(e)}", f"{hint}, filled down all rows.")
            else:
                rep.ok(f"Events column {col} ({label}) correct down to row {probe[-1]}")
        fcells = [wsf[f"F{r}"].value for r in probe]
        if any(isinstance(v, str) and re.search(r"\*\s*0\.8|0\.8\s*\*", v) for v in fcells):
            rep.fail("Events!F has 0.8 typed into the formula", "Point at CoverShare so the basis switch drives it.")
        rep.section("Return periods (RP sheet)")
        oep = R.analytic_oep(ev)
        ref = ref_cat(basis)
        wr = wb.v["RP"]
        rows = {int(num(wr[f"A{i}"].value) or 0): i for i in range(2, 10)}
        bad = [(t, wr[f"B{rows[t]}"].value) for t in R.RETURN_PERIODS if not close(wr[f"B{rows[t]}"].value, oep[t])]
        if bad:
            t, v = bad[0]
            rep.fail(f"RP: analytic OEP at {t} years = {fmt(v)}, expected {oep[t]:,.0f}",
                     "The largest event loss whose exceedance probability is at least 1/T: "
                     "e.g. INDEX(Ev_Loss, COUNTIF(Ev_EP, \"<\"&1/T) + 1), or XLOOKUP(1/T, Ev_EP, Ev_Loss, , 1).")
        else:
            rep.ok("RP column B: OEP from the event set at all 8 return periods")
        src = {"C": ("gross_oep", "gross_max"), "D": ("gross_aep", "gross_agg"), "E": ("net_aep_no_cover", "net_before"),
               "F": ("net_aep_occ", "net_occ"), "G": ("net_aep_agg", "net_agg")}
        hint_col = {"gross_oep": "the (1 - 1/T) quantile of each year's LARGEST event",
                    "gross_aep": "the (1 - 1/T) quantile of each year's TOTAL",
                    "net_aep_no_cover": "80% of the gross annual total",
                    "net_aep_occ": "net after the occurrence cover: per-event layer, annual AAL 16m",
                    "net_aep_agg": "net after the aggregate cover: one layer on the annual covered total"}
        for col, (label, ann_col) in src.items():
            misses = [t for t in R.RETURN_PERIODS
                      if not quantile_ok(wr[f"{col}{rows[t]}"].value, ref[ann_col].to_numpy(), 1 - 1 / t)]
            if misses:
                t = misses[0]
                lo, hi = quantile_band(ref[ann_col].to_numpy(), 1 - 1 / t)
                rep.fail(f"RP {col} ({label}) at {t} years = {fmt(wr[f'{col}{rows[t]}'].value)}, "
                         f"expected about {lo:,.0f} to {hi:,.0f}",
                         f"Paste from sim_rp_table.csv (100,000 years). It should be {hint_col[label]}.")
            else:
                rep.ok(f"RP column {col} ({label}) within simulation error at all return periods")
        ties = [num(wr[f"H{rows[t]}"].value) for t in R.RETURN_PERIODS]
        exp_t = [(num(wr[f"C{rows[t]}"].value) or 0) / oep[t] - 1 for t in R.RETURN_PERIODS]
        rep.check(all(close(a, e, abs_=1e-6) for a, e in zip(ties, exp_t)), "RP column H: tie-out of simulated vs analytic OEP",
                  "=C2/B2-1, filled down. Within a few % up to 1-in-50; noisier in the tail. Do you know why?")
        rep.section("Summary")
        named_check(rep, wb, "P3_TotalRate", float(ev["annual_rate"].sum()), "=SUM(Ev_Rate)", abs_=1e-9)
        named_check(rep, wb, "P3_EL_Event", float((ev["annual_rate"] * ev["event_loss"]).sum()),
                    "SUMPRODUCT of rate and gross event loss.")
        el_occ = float((ev["annual_rate"] * lay).sum()) * rec
        named_check(rep, wb, "P3_EL_Occ_Analytic", el_occ,
                    "SUMPRODUCT(rate, occurrence layer loss) x RecShare. (This ignores the AAL: does that matter?)")
        for nm, col, kind in [("P3_EL_Occ_Sim", "occ_rec", "mean"), ("P3_EL_Agg_Sim", "agg_rec", "mean"),
                              ("P3_PAttach_Occ", "occ_rec", "p"), ("P3_PAttach_Agg", "agg_rec", "p")]:
            v, ok = named_value(rep, wb, nm)
            if not ok:
                continue
            a = ref[col].to_numpy()
            good = mean_ok(v, a) if kind == "mean" else prob_ok(v, (a > 0).mean())
            target = a.mean() if kind == "mean" else (a > 0).mean()
            rep.check(good, f"{nm} = {fmt(v)}", f"reference {fmt(target)}. Paste from sim_summary.csv (100,000 years).")
        for nm, prem, el in [("P3_Mult_Occ", 300_000, "P3_EL_Occ_Sim"), ("P3_Mult_Agg", 220_000, "P3_EL_Agg_Sim")]:
            elv = num(wb.named(el)) if el in wb.v.defined_names else None
            if elv:
                named_check(rep, wb, nm, prem / elv, "premium / simulated expected recovery", abs_=1e-6)
    if mod:
        rep.section("Python functions")
        year, gross, n = tiny_cat()
        for b in ("NET", "GROSS"):
            exp = R.cat_annual(year, gross, n, b)
            got, ok = call(rep, f"annual_cat on a 6-year test input ({b})", mod.annual_cat, year, gross, n, b)
            if not ok:
                break
            cols = list(exp.columns)
            if not isinstance(got, pd.DataFrame) or any(c not in got.columns for c in cols) or len(got) != n:
                rep.fail(f"annual_cat ({b}) should return {n} rows with columns {cols}", "See the docstring.")
                break
            bad = [c for c in cols if not np.allclose(got[c].to_numpy(float), exp[c].to_numpy(), rtol=1e-9, atol=1e-6)]
            hint = {"gross_max": "np.maximum.at(out, year, gross) on an array of zeros.",
                    "occ_rec": "layer each EVENT, sum by year, cap at the AAL (16m), then x Corvane's share of recoveries.",
                    "agg_rec": "add the covered losses up by year FIRST, then apply one 10m xs 6m layer, then x share.",
                    "net_before": "80% of gross_agg in both bases."}
            rep.check(not bad, f"annual_cat ({b}): exact on the test input",
                      f"column {bad[0] if bad else ''} differs. {hint.get(bad[0], '') if bad else ''} "
                      f"Expected {exp[bad[0]].round(0).tolist() if bad else ''}")
        got_rp, ok = call(rep, "rp_table on a known input", mod.rp_table, R.cat_annual(year, gross, n, "NET"), [2, 5])
        if ok:
            exp = R.rp_table(R.cat_annual(year, gross, n, "NET"), [2, 5])
            good = isinstance(got_rp, pd.DataFrame) and all(
                c in got_rp.columns and np.allclose(got_rp[c].to_numpy(float), exp[c].to_numpy()) for c in exp.columns)
            rep.check(good, "rp_table: (1 - 1/T) quantiles, right columns",
                      "np.quantile(annual[col], 1 - 1/T) for each column; one row per return period.")
        sim, ok = call(rep, "simulate_cat_events (checker's seed)", mod.simulate_cat_events, ev, N_STUDENT,
                       np.random.default_rng(12345))
        if ok:
            try:
                y, g = (np.asarray(a_) for a_ in sim)
            except Exception:  # noqa: BLE001
                rep.fail("simulate_cat_events should return (year, gross)", "Return two arrays.")
            else:
                ref = ref_cat("NET")
                counts = np.bincount(y.astype(int), minlength=N_STUDENT) if len(y) else np.zeros(N_STUDENT)
                rate = float(ev["annual_rate"].sum())
                rep.check(abs(counts.mean() - rate) <= Z * math.sqrt(rate / N_STUDENT),
                          f"events a year: {counts.mean():.4f} (total rate {rate:.4f})",
                          "Number of events in a year ~ Poisson(sum of annual rates).")
                tot = np.bincount(y.astype(int), weights=g, minlength=N_STUDENT)
                rep.check(mean_ok(tot.mean(), ref["gross_agg"].to_numpy()),
                          f"mean annual gross cat loss {tot.mean():,.0f} (event set: {(ev['annual_rate'] * ev['event_loss']).sum():,.0f})",
                          "Pick events with probability rate_i / total rate: rng.choice(n, size=k, p=rate/rate.sum()).")
    check_reply(rep, folder, solution, min_words=60, max_words=400,
                must=[(r"1[- ]in[- ]\d+|return period", "return periods", "Quote the key return periods."),
                      (r"occurrence", "the occurrence cover", "Compare the occurrence cover..."),
                      (r"aggregate", "the aggregate cover", "...with the aggregate cover.")])
    return rep.done()


# ------------------------------------------------------------------ P4
@functools.lru_cache(maxsize=None)
def ref_p4():
    rng = np.random.default_rng(7)
    sim = R.simulate_portfolio(N_REF, rng)
    plan = R.load_plan()
    return {name: R.net_results(sim, s, plan) for name, s in R.structures().items()}


def tiny_sim():
    return {"n": 4,
            "large_year": np.array([0, 0, 0, 1, 2, 2, 3]),
            "large": np.array([2.0e6, 3.5e6, 12e6, 500e3, 4.5e6, 9e6, 1.4e6]),
            "cat_year": np.array([0, 1, 1, 3]),
            "cat": np.array([6e6, 9e6, 4e6, 22e6])}


def check_4(solution=False):
    rep = Report("reinsurance B / problem 4: programme comparison", 4)
    folder, xlsx, py = paths(4, solution)
    wb = open_workbook(rep, xlsx)
    mod = load_module(rep, py)
    measure = None
    structs = R.structures()
    plan = R.load_plan()
    if wb:
        rep.section("Assumption")
        measure = assumption_xl(rep, wb, "VolMeasure", ["STD", "SHORTFALL_200"],
                                "Which measure of volatility matters to Corvane's board, and why?")
        note, _ = named_value(rep, wb, "VolMeasureNote")
        if note:
            rep.ok("measure explained (Inputs!B4)")
    if mod and measure:
        pm = str(getattr(mod, "VOL_MEASURE", "") or "").strip().upper()
        rep.check(pm == measure, f"starter.py VOL_MEASURE = {pm or '(blank)'} matches Excel",
                  f'Set VOL_MEASURE = "{measure}" in starter.py.')
    if mod:
        rep.section("Python functions on a 4-year test input (exact)")
        ts = tiny_sim()
        net = (1 - R.QS) * ts["large"]
        for ret, lim, rein, dep in [(1e6, 2e6, (1.0, 0.5), 1.35e6), (1e6, 7e6, (1.0, 1.0), 1.6e6), (3e6, 5e6, (0.0,), 4.5e5)]:
            exp = R.xol_cover(ts["large_year"], net, 4, ret, lim, rein, dep)
            got, ok = call(rep, f"xol_cover {lim / 1e6:.0f}m xs {ret / 1e6:.0f}m", mod.xol_cover,
                           ts["large_year"], net, 4, ret, lim, rein, dep)
            if not ok:
                break
            try:
                g_rec, g_rip = (np.asarray(a_, float) for a_ in got)
                good_rec = np.allclose(g_rec, exp[0], atol=1e-6)
                good_rip = np.allclose(g_rip, exp[1], atol=1e-6)
            except Exception:  # noqa: BLE001
                good_rec = good_rip = False
            rep.check(good_rec, f"xol_cover {lim / 1e6:.0f}m xs {ret / 1e6:.0f}m: recoveries {np.round(exp[0], 0).tolist()}",
                      "Layer each loss, sum by year, then cap at limit x (1 + number of reinstatements).")
            rep.check(good_rip, f"xol_cover {lim / 1e6:.0f}m xs {ret / 1e6:.0f}m: reinstatement premium {np.round(exp[1], 0).tolist()}",
                      "For reinstatement j: rate_j x deposit x (part of the year's layer total between (j-1) x limit "
                      "and j x limit) / limit. A free reinstatement (rate 0) costs nothing.")
        for name, s in structs.items():
            exp = R.net_results(ts, s, plan)
            got, ok = call(rep, f"net_results [{name}]", mod.net_results, ts, s, plan)
            if not ok:
                break
            if not isinstance(got, pd.DataFrame) or any(c not in got.columns for c in exp.columns):
                rep.fail(f"net_results [{name}] should return columns {list(exp.columns)}", "See the docstring.")
                break
            bad = [c for c in exp.columns if not np.allclose(got[c].to_numpy(float), exp[c].to_numpy(), atol=1e-3)]
            hint = {"net_result": "Premium kept + QS commission - expenses - attritional x 80% - 80% of large and cat "
                                  "+ recoveries - XoL premiums. Is the attritional also net of the QS?",
                    "recoveries": "Per-risk layers on each large loss x 80%; occurrence cat on each event x 80%; "
                                  "aggregate cat on the year's total x 80%.",
                    "ri_premium": "Deposit premiums of every XoL, plus reinstatement premiums (none on the aggregate)."}
            rep.check(not bad, f"net_results [{name}] exact",
                      f"column {bad[0] if bad else ''}: expected {exp[bad[0]].round(0).tolist() if bad else ''}. "
                      f"{hint.get(bad[0], '') if bad else ''}")
        df = pd.DataFrame({"recoveries": [0, 1e6, 0, 3e6], "ri_premium": [1e6, 1.5e6, 1e6, 2e6],
                           "net_result": [2e6, -1e6, 3e6, -5e6]})
        got, ok = call(rep, "metrics on a known input", mod.metrics, df)
        if ok:
            exp = R.metrics(df)
            bad = [k for k in exp if not (isinstance(got, dict) and close(got.get(k), exp[k], rel=1e-9, abs_=1e-6))]
            rep.check(not bad, "metrics: all eight values",
                      f"{bad[0] if bad else ''} expected {fmt(exp[bad[0]]) if bad else ''}. "
                      "result_1in200 = np.quantile(net_result, 0.005); shortfall_200 = mean - that; std with ddof=1.")
        rep.section("simulate_portfolio (checker's seed, 100,000 years)")
        sim, ok = call(rep, "simulate_portfolio", mod.simulate_portfolio, N_STUDENT, np.random.default_rng(12345),
                       R.load_events())
        if ok:
            keys = {"n", "large_year", "large", "cat_year", "cat"}
            if not isinstance(sim, dict) or not keys <= set(sim):
                rep.fail("simulate_portfolio should return a dict", f"keys {sorted(keys)}")
            else:
                n_large = np.bincount(np.asarray(sim["large_year"], int), minlength=N_STUDENT)
                rep.check(abs(n_large.mean() - R.LAMBDA_MGR) <= Z * math.sqrt(R.LAMBDA_MGR / N_STUDENT),
                          f"large losses a year {n_large.mean():.3f} (lambda {R.LAMBDA_MGR})", "Poisson(LAMBDA) a year.")
                lg = np.asarray(sim["large"], float)
                rep.check(lg.min() >= R.U_MGR * (1 - 1e-9) and abs(np.median(lg) - R.U_MGR * 2 ** (1 / R.ALPHA_MGR))
                          < 0.02 * R.U_MGR, f"large-loss severities: min {lg.min():,.0f}, median {np.median(lg):,.0f}",
                          "Pareto above U: X = U * U01 ** (-1/ALPHA). Median should be U x 2^(1/ALPHA) ≈ 616k.")
                ev = R.load_events()
                cat_tot = np.bincount(np.asarray(sim["cat_year"], int), weights=np.asarray(sim["cat"], float),
                                      minlength=N_STUDENT)
                ref = ref_cat("NET")["gross_agg"].to_numpy()
                rep.check(mean_ok(cat_tot.mean(), ref), f"mean annual gross cat {cat_tot.mean():,.0f} "
                          f"(event set {(ev['annual_rate'] * ev['event_loss']).sum():,.0f})", "As in problem 3.")
        if measure:
            with tempfile.TemporaryDirectory() as td:
                import matplotlib
                matplotlib.use("Agg")
                summ = pd.DataFrame({k: R.metrics(v) for k, v in ref_p4().items()}).T
                p = pathlib.Path(td) / "f.png"
                _, ok = call(rep, "plot_frontier", mod.plot_frontier, summ, measure, p)
                if ok:
                    rep.check(p.exists() and p.stat().st_size > 2000, "plot_frontier writes a PNG", "fig.savefig(path)")
    if wb and measure:
        rep.section("Summary sheet (pasted from 100,000 simulated years)")
        ref = ref_p4()
        wsv = wb.v["Summary"]
        hdr = {str(c.value).strip().lower(): c.column for c in wsv[1] if c.value}
        rows = {str(wsv.cell(row=r, column=1).value).strip(): r for r in range(2, 6)}
        if set(rows) != set(R.structures()):
            rep.fail(f"Summary!A2:A5 = {list(rows)}", "Keep the structure names in A2:A5: QS only, Current, X, Y.")
        else:
            def cell(name, col):
                return wsv.cell(row=rows[name], column=hdr[col]).value
            tests = {"expected_ri_premium": lambda d: mean_ok(d[0], d[1]["ri_premium"].to_numpy()),
                     "expected_recoveries": lambda d: mean_ok(d[0], d[1]["recoveries"].to_numpy()),
                     "ceded_margin": lambda d: mean_ok(d[0], (d[1]["ri_premium"] - d[1]["recoveries"]).to_numpy()),
                     "expected_net_result": lambda d: mean_ok(d[0], d[1]["net_result"].to_numpy()),
                     "std": lambda d: std_ok(d[0], d[1]["net_result"].to_numpy()),
                     "result_1in200": lambda d: quantile_ok(d[0], d[1]["net_result"].to_numpy(), 0.005),
                     "p_loss": lambda d: prob_ok(d[0], (d[1]["net_result"] < 0).mean())}
            for col, test in tests.items():
                miss = [k for k in rows if not test((cell(k, col), ref[k]))]
                if miss:
                    k = miss[0]
                    m = R.metrics(ref[k])
                    rep.fail(f"Summary {col} for {k} = {fmt(cell(k, col))}, reference about {fmt(m[col])}",
                             "Paste summary.csv from starter.py (100,000 years). If your Python passed above, "
                             "check the row order and that you pasted values.")
                else:
                    rep.ok(f"Summary {col}: all four structures within simulation error")
            sf_ok = all(close(cell(k, "shortfall_200"), (num(cell(k, "expected_net_result")) or 0)
                              - (num(cell(k, "result_1in200")) or 0), abs_=2) for k in rows)
            rep.check(sf_ok, "shortfall_200 = expected_net_result - result_1in200", "Paste it from summary.csv.")
            rep.section("Your formulas (J:M)")
            col_src = "std" if measure == "STD" else "shortfall_200"
            for k in rows:
                vol = num(cell(k, "volatility"))
                ok_vol = close(vol, num(cell(k, col_src)) or 0, abs_=1)
                if not ok_vol:
                    rep.fail(f"volatility for {k} = {fmt(vol)}", f'=IF(VolMeasure="STD", std, shortfall_200): with your '
                             f"switch on {measure} it should equal the {col_src} column.")
                    break
            else:
                rep.ok(f"volatility column follows VolMeasure ({col_src})")
            fcell = wb.f["Summary"].cell(row=rows["X"], column=hdr["volatility"]).value
            if not (isinstance(fcell, str) and "VOLMEASURE" in fcell.upper().replace("INPUTS!$B$3", "VOLMEASURE")):
                rep.warn("the volatility column does not refer to VolMeasure: flip the switch and the chart won't follow.")
            red_ok = all(close(cell(k, "vol_reduction_vs_qs_only"),
                               (num(cell("QS only", "volatility")) or 0) - (num(cell(k, "volatility")) or 0), abs_=1)
                         for k in rows)
            rep.check(red_ok, "vol_reduction_vs_qs_only = volatility(QS only) - volatility", "=$K$2-K2, filled down.")
            for k in ("Current", "X", "Y"):
                c_, r_ = num(cell(k, "ceded_margin")), num(cell(k, "vol_reduction_vs_qs_only"))
                exp_m = c_ / (r_ / 1e6) if (c_ is not None and r_) else None
                if exp_m is None or not close(cell(k, "margin_per_1m_vol_reduction"), exp_m, rel=1e-6, abs_=1):
                    rep.fail(f"margin_per_1m_vol_reduction for {k} = {fmt(cell(k, 'margin_per_1m_vol_reduction'))}",
                             "ceded margin / (reduction / 1,000,000): what each £1m of volatility removed costs a year.")
                    break
            else:
                rep.ok("margin_per_1m_vol_reduction for Current, X and Y")
            j_ok = all(close(cell(k, "margin_per_1_recovered"), (num(cell(k, "ceded_margin")) or 0)
                             / (num(cell(k, "expected_recoveries")) or 1), rel=1e-6, abs_=1e-6) for k in ("Current", "X", "Y"))
            rep.check(j_ok, "margin_per_1_recovered = ceded_margin / expected_recoveries", "=IF(C2=0,\"\",D2/C2)")
            dom, okd = named_value(rep, wb, "P4_Dominated")
            if okd:
                summ = {k: (num(cell(k, "ceded_margin")), num(cell(k, "volatility"))) for k in rows}
                dominated = [a for a in summ if any(summ[b][0] <= summ[a][0] and summ[b][1] < summ[a][1]
                                                    for b in summ if b != a)]
                exp_d = dominated[0] if dominated else "None"
                rep.check(str(dom).strip() == exp_d, f"P4_Dominated = {dom}",
                          "Dominated = some other structure is both cheaper (lower ceded margin) and less volatile.")
        rep.section("Chart")
        rep.check(wb.n_charts() >= 1, f"{wb.n_charts()} chart(s) in the workbook",
                  "Insert > Charts > Scatter: x = ceded margin (D2:D5), y = volatility (K2:K5). Label the points.")
    check_reply(rep, folder, solution, min_words=60, max_words=400,
                must=[(r"dominat", "which structure is dominated", "Say which structure is dominated and by what."),
                      (r"common random|same (simulated )?years|same draws|same seed", "common random numbers",
                       "Say why all four structures use the same simulated years.")])
    return rep.done()


# ------------------------------------------------------------------ P5
def check_5(solution=False):
    rep = Report("reinsurance B / problem 5: recommendation memo", 5)
    folder = TRACK / FOLDERS[5]
    md = folder / ("solutions/memo.md" if solution else "memo.md")
    rep.section("Memo (memo.md)")
    if not md.exists():
        rep.fail("memo.md not found", "Write the memo in the problem folder.")
        return rep.done()
    body = re.sub(r"<!--.*?-->", "", md.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    done_part = without_template(body)
    words = len(re.findall(r"\b\w+\b", body))
    rep.check("TODO" not in body, "no TODO placeholders left", "Replace every TODO in the template.")
    rep.check(250 <= words <= 600, f"length {words} words (one page = 250-600)",
              "One page: recommendation first, a small table, the reasons, the risks, the decision you need.")
    rep.check(re.search(r"recommend[^\n]*\w", done_part[:700], flags=re.I), "recommendation near the top",
              "Lead with the recommendation: the board reads the first three lines.")
    for pat, what, hint in [
            (r"\b(Programme )?(X|Y)\b|current", "the structures by name", "Name the structures you compare."),
            (r"1[- ]in[- ]200|200[- ]year|0\.5%", "the 1-in-200 year", "Say what a 1-in-200 bad year costs under each option."),
            (r"margin|cost of reinsurance|net cost", "the cost of reinsurance", "Show what each option costs a year, net of expected recoveries."),
            (r"cat|flood|storm|hail|weather", "catastrophe exposure", "Say what happens in a big weather event."),
            (r"£\s?\d", "numbers in £", "Put the key numbers in £ (rounded).")]:
        rep.check(re.search(pat, done_part, flags=re.I), f"mentions {what}", hint)
    rep.check(len(re.findall(r"^\|", done_part, flags=re.M)) >= 4, "has a comparison table", "A small table makes the trade-off visible.")
    rep.warn("the memo is graded with rubric.md: ask  review reinsurance B 5. Then practise the client conversation: "
             "role-play reinsurance B 5")
    return rep.done()


CHECKS = {1: check_1, 2: check_2, 3: check_3, 4: check_4, 5: check_5}


def run(n: int, solution: bool = False) -> int:
    R.ensure_data()
    return CHECKS[n](solution)
