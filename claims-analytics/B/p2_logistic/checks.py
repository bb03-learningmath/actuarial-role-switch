"""Checks for claims-analytics/B problem 2 (run via: python check.py claims B 2)."""
import re
from pathlib import Path

import numpy as np

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module, near

AUC_TOL = 0.01


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p2_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "solution.xlsx" if solutions else pdir / "starter.xlsx"
    rep = Report(f"claims B 2 - Logistic baseline   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p2_student")
    df = ref.load()
    rtrain, rtest = ref.split(df)

    rep.section("Metrics on toy data")
    y = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
    p = np.array([0.9, 0.4, 0.05, 0.6, 0.3, 0.2, 0.1, 0.1, 0.02, 0.01])
    ok, c = call(rep, "confusion", mod.confusion, y, p, 0.3)
    if ok:
        e = ref.confusion(y, p, 0.3)
        rep.check(isinstance(c, dict) and all(int(c.get(k, -1)) == v for k, v in e.items()),
                  f"confusion at 0.3 -> {c}", f"Expected {e}. Fraud is predicted when p >= threshold "
                  "(note the >=); tp = predicted fraud AND actually fraud.")
    ok, m = call(rep, "metrics", mod.metrics, y, p, 0.3)
    if ok:
        e = ref.metrics(y, p, 0.3)
        bad = [k for k in ("precision", "recall", "accuracy", "auc") if not close(m.get(k), e[k], rel=1e-6)]
        rep.check(not bad, "metrics: precision, recall, accuracy, auc",
                  "Wrong: " + ", ".join(f"{k} (expected {e[k]:.4f}, got {m.get(k)})" for k in bad)
                  + ". precision = tp/(tp+fp); recall = tp/(tp+fn); auc = roc_auc_score(y, p) on the "
                  "probabilities, not on 0/1 predictions.")
    ok, m = call(rep, "metrics with nothing flagged", mod.metrics, y, p, 0.99)
    if ok:
        rep.check(close(m.get("precision"), 0.0) and close(m.get("recall"), 0.0),
                  "precision = 0 (not an error) when nothing is flagged",
                  "With no flagged claims tp+fp = 0: return 0.0 rather than dividing by zero.")

    rep.section("Split and model")
    ok, sp = call(rep, "split", mod.split, df.copy())
    if ok:
        tr, te = sp
        good = len(tr) == len(rtrain) and len(te) == len(rtest) and set(te["claim_id"]) == set(rtest["claim_id"])
        hint = ""
        if not good:
            if abs(len(te) - 0.3 * len(df)) < 5 or abs(len(te) - 0.2 * len(df)) < 5 or abs(len(te) - 0.25 * len(df)) < 5:
                hint = ("That looks like a random split. The brief asks for out-of-time: train on claims reported up to "
                        "2023-12-31, test on 2024-25 - the model will be used on FUTURE claims.")
            else:
                hint = (f"Expected train {len(rtrain):,} / test {len(rtest):,}. Is 2023-12-31 itself in train "
                        "(report_date <= TRAIN_END)?")
        rep.check(good, f"out-of-time split: train {len(tr):,} / test {len(te):,}", hint)
    ok, model = call(rep, "fit_logistic", mod.fit_logistic, rtrain.copy())
    if ok:
        steps = [type(s).__name__ for s in getattr(model, "named_steps", {}).values()] if hasattr(model, "named_steps") else [type(model).__name__]
        rep.check("StandardScaler" in steps, f"pipeline steps: {steps}",
                  "Scale first: make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)). Features on very "
                  "different scales (days vs 0/1 flags vs garage counts in the hundreds) slow the solver and make "
                  "coefficients incomparable.")
        ok2, pr = call(rep, "predict", mod.predict, model, rtest.copy())
        if ok2:
            from sklearn.metrics import roc_auc_score
            pr = np.asarray(pr)
            if pr.ndim == 2:
                rep.check(False, "predict returns one probability per claim",
                          "predict_proba returns two columns (honest, fraud). Take [:, 1].")
            else:
                auc = roc_auc_score(rtest[ref.TARGET], pr)
                eauc = ref.metrics(rtest[ref.TARGET], ref.predict(ref.fit_logistic(rtrain), rtest), 0.5)["auc"]
                hint = ("Outside tolerance. Fit on the TRAIN rows only, on FEATURES, with default settings apart "
                        "from max_iter=1000.")
                if set(np.unique(pr)) <= {0, 1}:
                    hint = "You're returning 0/1 predictions. AUC needs probabilities: predict_proba(...)[:, 1]."
                elif auc < 0.5:
                    hint = "AUC below 0.5: you're probably returning the probability of HONEST (column 0)."
                rep.check(abs(auc - eauc) <= AUC_TOL, f"test AUC {auc:.3f} (within {AUC_TOL} of the reference)", hint)

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p2 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)
    thr = nc.get("cm_threshold")
    try:
        thr = float(thr)
        valid = 0 < thr < 1
    except (TypeError, ValueError):
        valid = False
    if not rep.check(valid, f"cm_threshold = {nc.get('cm_threshold')}",
                     "Choose a threshold between 0 and 1 for Daniel's confusion matrix (the brief's ambiguity)."):
        thr = ref.CM_THRESHOLD
    if not solutions:
        st = getattr(mod, "CM_THRESHOLD", None)
        rep.check(st is not None and close(st, thr), "cm_threshold matches CM_THRESHOLD in starter.py",
                  f"Answers has {thr}, starter.py has {st}.")
    a = ref.answers(thr)
    if valid and thr >= 0.5:
        rep.info("Your cm_threshold is 0.5 or above, so it shows Daniel the same empty matrix twice. Is that the "
                 "point you want to make?")
    for k in ("n_train", "n_test", "n_fraud_test", "auc_lr", "tp_50", "fp_50", "fn_50", "tn_50", "accuracy_50",
              "recall_50", "accuracy_all_honest", "tp_t", "fp_t", "fn_t", "tn_t", "precision_t", "recall_t",
              "accuracy_t"):
        got = nc.get(k)
        hint = (UNCACHED_HINT if k in nc.uncached else "Blank." if got is None
                else "Doesn't match the reference model at this threshold. Copy it from starter.py once the code "
                     "checks pass; rates as fractions (0.05) or a % format.")
        if k in ("fp_t", "tp_t") and got is not None and close(got, a["fp_t" if k == "tp_t" else "tp_t"]):
            hint += " - looks like TP and FP are swapped (rows = actual, columns = predicted)."
        rep.check(near(got, a[k], 0.0015) if k.startswith(("auc", "acc", "rec", "prec"))
                  else near(got, a[k], 0.5), f"{k} = {got}", hint)
    why = str(nc.get("why_accuracy") or "")
    rep.check(len(why) > 80 and bool(re.search(r"97|base rate|imbalanc|rare|2\.\d\s?%|recall|precision", why, re.I)),
              "why_accuracy explains the trap",
              "2-3 sentences Daniel would follow: what does a model that never flags fraud score on accuracy, and "
              "what should he look at instead?")
    rep.check(len(str(nc.get("threshold_reason") or "")) > 40, "threshold_reason written",
              "Why this threshold? Tie it to the base rate, how many claims it refers, or the SIU's workload.")
    return rep.summary()
