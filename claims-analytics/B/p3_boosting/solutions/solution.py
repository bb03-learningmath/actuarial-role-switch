"""
P3 model answer: gradient boosting vs the logistic baseline (SPOILER - try starter.py first).

Run from the repo root:   python claims-analytics/B/p3_boosting/solutions/solution.py
Writes solutions/importance_chart.png.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
B = HERE.parents[1]
SEED = 2026
IMPORTANCE_METHOD = "permutation"   # the brief's ambiguity

_spec = importlib.util.spec_from_file_location("p2_solution", B / "p2_logistic" / "solutions" / "solution.py")
p2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p2)
FEATURES, TARGET = p2.FEATURES, p2.TARGET
load, split, fit_logistic, predict = p2.load, p2.split, p2.fit_logistic, p2.predict


def fit_gbm(train):
    model = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05,
                                       subsample=0.8, random_state=SEED)
    model.fit(train[FEATURES], train[TARGET])
    return model


def lift_table(y, score, n_bins=10):
    """Decile 1 = the 10% of claims with the HIGHEST scores. Ties broken by row order."""
    y = pd.Series(np.asarray(y).astype(int))
    rank = pd.Series(np.asarray(score)).rank(ascending=False, method="first")
    decile = np.ceil(rank / len(y) * n_bins).astype(int)
    t = (pd.DataFrame({"decile": decile, "y": y}).groupby("decile")["y"]
         .agg(claims="size", frauds="sum").reset_index())
    t["fraud_rate"] = t["frauds"] / t["claims"]
    t["lift"] = t["fraud_rate"] / y.mean()
    t["cum_capture"] = t["frauds"].cumsum() / y.sum()
    return t


def top_decile_capture(y, score):
    return float(lift_table(y, score)["cum_capture"].iloc[0])


def importance(model, X, y, method=IMPORTANCE_METHOD):
    if method == "permutation":
        r = permutation_importance(model, X[FEATURES], y, scoring="roc_auc", n_repeats=10, random_state=SEED)
        vals = r.importances_mean
    elif method == "builtin":
        vals = model.feature_importances_
    else:
        raise ValueError("method must be 'permutation' or 'builtin'")
    return (pd.DataFrame({"feature": FEATURES, "importance": vals})
            .sort_values("importance", ascending=False).reset_index(drop=True))


def run_models():
    df = load()
    train, test = split(df)
    lr, gb = fit_logistic(train), fit_gbm(train)
    p_lr, p_gb = predict(lr, test), gb.predict_proba(test[FEATURES])[:, 1]
    return train, test, lr, gb, p_lr, p_gb


def answers():
    train, test, lr, gb, p_lr, p_gb = run_models()
    y = test[TARGET].to_numpy()
    lt_lr, lt_gb = lift_table(y, p_lr), lift_table(y, p_gb)
    imp = importance(gb, test, y)
    return {
        "auc_lr": float(roc_auc_score(y, p_lr)), "auc_gbm": float(roc_auc_score(y, p_gb)),
        "top_decile_lr": float(lt_lr["cum_capture"].iloc[0]), "top_decile_gbm": float(lt_gb["cum_capture"].iloc[0]),
        "lift_d1_lr": float(lt_lr["lift"].iloc[0]), "lift_d1_gbm": float(lt_gb["lift"].iloc[0]),
        "importance_method": IMPORTANCE_METHOD, "top_feature": imp["feature"].iloc[0],
    }, lt_lr, lt_gb, imp


def importance_chart(imp, path, top_n=8):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = imp.head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4))
    colours = ["#1F3864" if f == d["feature"].iloc[-1] else "#9DB0CF" for f in d["feature"]]
    ax.barh(d["feature"], d["importance"], color=colours)
    for i, v in enumerate(d["importance"]):
        ax.text(v, i, f" {v:.3f}", va="center", fontsize=9)
    ax.set_title("Garage volume drives the model: shuffling it costs the most AUC", loc="left", fontsize=11)
    ax.set_xlabel("Drop in test AUC when the feature is shuffled (permutation importance)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    ans, lt_lr, lt_gb, imp = answers()
    for k, v in ans.items():
        print(f"{k:18s} {v:.4f}" if isinstance(v, float) else f"{k:18s} {v}")
    print(lt_gb.round(3).to_string(index=False))
    print(imp.round(4).to_string(index=False))
    importance_chart(imp, HERE / "importance_chart.png")
