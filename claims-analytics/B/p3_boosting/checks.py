"""Checks for claims-analytics/B problem 3 (run via: python check.py claims B 3)."""
import re
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module, near

AUC_TOL = 0.01
GBM_PARAMS = {"n_estimators": 200, "max_depth": 2, "learning_rate": 0.05, "subsample": 0.8, "random_state": 2026}


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p3_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "solution.xlsx" if solutions else pdir / "starter.xlsx"
    chart = pdir / "solutions" / "importance_chart.png" if solutions else pdir / "importance_chart.png"
    rep = Report(f"claims B 3 - Gradient boosting   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p3_student")
    train, test, _, rgb, p_lr, p_gb = ref.run_models()
    y = test[ref.TARGET].to_numpy()

    rep.section("Lift table on toy data")
    ty = np.array([1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])
    ts = np.array([.9, .8, .8, .7, .6, .5, .5, .4, .3, .3, .2, .2, .2, .1, .1, .1, .05, .05, .04, .01])
    ok, lt = call(rep, "lift_table", mod.lift_table, ty, ts)
    if ok:
        e = ref.lift_table(ty, ts)
        cols = ["decile", "claims", "frauds", "fraud_rate", "lift", "cum_capture"]
        missing = [c for c in cols if c not in getattr(lt, "columns", [])]
        if missing:
            rep.check(False, "lift_table columns", f"Missing: {missing}")
        else:
            lt = lt.sort_values("decile").reset_index(drop=True)
            good = len(lt) == 10 and all(np.allclose(lt[c].astype(float), e[c].astype(float)) for c in cols)
            hint = ""
            if not good:
                hint = ("Decile 1 must be the HIGHEST scores. Rank with rank(ascending=False, method='first') and "
                        "decile = ceil(rank / n * 10). lift = decile fraud rate / overall rate.")
                if len(lt) == 10 and np.allclose(lt["frauds"].to_numpy()[::-1], e["frauds"].to_numpy()):
                    hint = "Your deciles are upside down: decile 1 should hold the top 10% of SCORES."
            rep.check(good, "lift_table matches on a 20-claim example", hint)
    ok, v = call(rep, "top_decile_capture", mod.top_decile_capture, ty, ts)
    if ok:
        rep.check(close(v, ref.top_decile_capture(ty, ts)), f"top_decile_capture = {v}",
                  f"Expected {ref.top_decile_capture(ty, ts):.4f}: frauds in decile 1 / all frauds.")

    rep.section("Gradient boosting on the claims")
    ok, gb = call(rep, "fit_gbm", mod.fit_gbm, train.copy())
    if ok:
        params = gb.get_params() if hasattr(gb, "get_params") else {}
        wrong = {k: params.get(k) for k, v in GBM_PARAMS.items() if params.get(k) != v}
        rep.check(type(gb).__name__ == "GradientBoostingClassifier" and not wrong,
                  "GradientBoostingClassifier with the brief's settings",
                  f"Use {GBM_PARAMS}. Differences: {wrong}. The fixed random_state is what makes the "
                  "checker's numbers reproducible.")
        q = gb.predict_proba(test[ref.FEATURES])[:, 1]
        from sklearn.metrics import roc_auc_score
        auc, eauc = roc_auc_score(y, q), roc_auc_score(y, p_gb)
        rep.check(abs(auc - eauc) <= AUC_TOL, f"test AUC {auc:.3f} (within {AUC_TOL} of the reference)",
                  "Fit on the training years only, on FEATURES, with the settings above.")
    method = str(getattr(mod, "IMPORTANCE_METHOD", None) or "").strip().lower()
    if solutions:
        method = ref.IMPORTANCE_METHOD
    if rep.check(method in ("permutation", "builtin"), f"IMPORTANCE_METHOD = '{method}'",
                 "Set IMPORTANCE_METHOD to 'permutation' or 'builtin' in starter.py (the brief's ambiguity)."):
        ok, imp = call(rep, f"importance({method})", mod.importance, rgb, test.copy(), y, method)
        if ok:
            e = ref.importance(rgb, test, y, method)
            good = (list(getattr(imp, "columns", [])) [:2] == ["feature", "importance"]
                    and imp["feature"].iloc[0] == e["feature"].iloc[0]
                    and np.allclose(imp.set_index("feature").loc[e["feature"], "importance"].to_numpy(dtype=float),
                                    e["importance"].to_numpy(), atol=1e-4))
            hint = ("Columns feature, importance, sorted descending. Permutation: on the TEST set, "
                    "scoring='roc_auc', n_repeats=10, random_state=2026, use importances_mean.")
            rep.check(good, f"importance table ({method}) matches", "" if good else hint)
    rep.check(chart.exists(), f"{chart.name} saved",
              "Run starter.py: importance_chart() should save a PNG next to starter.py.")

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p3 folder."):
        return rep.summary()
    sheets = openpyxl.load_workbook(xlsx, read_only=True).sheetnames
    rep.check(all(s in sheets for s in ("Lift_LR", "Lift_GBM", "Importance")), "Lift_LR, Lift_GBM, Importance sheets",
              "Run starter.py: it writes these three sheets into starter.xlsx (close Excel first).")
    nc = NamedCells(xlsx)
    lt_lr, lt_gb = ref.lift_table(y, p_lr), ref.lift_table(y, p_gb)
    from sklearn.metrics import roc_auc_score
    expected = {
        "auc_lr": roc_auc_score(y, p_lr), "auc_gbm": roc_auc_score(y, p_gb),
        "top_decile_lr": lt_lr["cum_capture"].iloc[0], "top_decile_gbm": lt_gb["cum_capture"].iloc[0],
        "lift_d1_lr": lt_lr["lift"].iloc[0], "lift_d1_gbm": lt_gb["lift"].iloc[0],
    }
    for k, v in expected.items():
        got = nc.get(k)
        rep.check(near(got, v, 0.01 if "auc" in k else 0.03 if "decile" in k else 0.3),
                  f"{k} = {got}", UNCACHED_HINT if k in nc.uncached else "Blank." if got is None else
                  "Doesn't match the reference models within tolerance. Copy it from your starter.py output once "
                  "the code checks above pass; shares as fractions (0.45) or a % format.")
    im = str(nc.get("importance_method") or "").strip().lower()
    rep.check(im in ("permutation", "builtin") and (solutions or im == method),
              f"importance_method = '{im}' (matches starter.py)",
              "Choose permutation or builtin, the same as IMPORTANCE_METHOD in starter.py.")
    top = str(nc.get("top_feature") or "").strip()
    etop = ref.importance(rgb, test, y, im if im in ("permutation", "builtin") else "permutation")["feature"].iloc[0]
    rep.check(top == etop, f"top_feature = '{top}'", "Use the exact feature name at the top of your Importance sheet.")
    gc = str(nc.get("garage_comment") or "")
    rep.check(len(gc) > 80 and "garage" in gc.lower(), "garage_comment says what the top feature means",
              "What is the model really learning from garage volume? Look at which garages have high scores and "
              "think about an honest customer whose car was repaired there.")
    rm = str(nc.get("recommended_model") or "").strip().upper()
    rep.check(rm in ("LR", "GBM"), f"recommended_model = '{rm}'", "LR or GBM.")
    rr = str(nc.get("recommendation_reason") or "")
    rep.check(len(rr) > 80 and bool(re.search(r"\d", rr)), "recommendation_reason quotes numbers",
              "Two or three sentences with the numbers that decide it (AUC, top-decile capture) and the trade-off.")
    if rm == "LR" and rr:
        rep.info("You chose logistic. Fine if you argue explainability is worth giving up ~30 points of top-decile "
                 "capture - say so in numbers.")
    return rep.summary()
