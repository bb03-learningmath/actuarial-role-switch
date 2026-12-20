"""
P3 - Gradient boosting vs the logistic baseline: AUC, lift, top-decile capture, and drivers.

Workflow
  1. Copy your working split / fit_logistic / predict from p2_logistic/starter.py into the marked
     section below (or import them - your choice).
  2. Fill the TODO functions. check.py imports this file and tests them.
  3. `python starter.py` prints the comparison, writes the Lift_LR, Lift_GBM and Importance sheets
     into starter.xlsx (keeping Answers) and saves importance_chart.png.
  4. Fill the Answers sheet, save, close. From the repo root: python check.py claims B 3

Definitions the checker uses:
  * Same data and split as P2.
  * GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, subsample=0.8,
    random_state=2026) fitted on FEATURES -> confirmed_fraud
  * lift_table: rank claims by score, highest first, ties broken by row order
    (Series.rank(ascending=False, method='first')); decile = ceil(rank / n * 10), so decile 1 holds
    the top 10%. One row per decile with columns:
        decile, claims, frauds, fraud_rate, lift (= fraud_rate / overall fraud rate),
        cum_capture (= cumulative frauds / all frauds, from decile 1 down)
  * importance: 'permutation' = sklearn.inspection.permutation_importance on the TEST set with
    scoring='roc_auc', n_repeats=10, random_state=2026 (use importances_mean);
    'builtin' = model.feature_importances_. Return a DataFrame (feature, importance), sorted
    descending.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"
TRAIN_END = pd.Timestamp("2023-12-31")
TARGET = "confirmed_fraud"
SEED = 2026
FEATURES = [
    "report_delay_days", "days_since_inception", "early_tenure", "prior_claims",
    "log_fnol_estimate", "is_tpbi", "channel_phone", "channel_web", "channel_app",
    "channel_broker", "garage_claims_train", "garage_unknown", "policy_prior_claims",
    "vehicle_group_num",
]

# The brief's ambiguity: 'permutation' or 'builtin'. Must match 'importance_method' on the Answers sheet.
IMPORTANCE_METHOD = None


def load():
    """Done for you."""
    return pd.read_csv(SHARED / "features.csv", parse_dates=["report_date"])


# ---- from P2 (paste your working versions) -------------------------------------------------
def split(df):
    raise NotImplementedError


def fit_logistic(train):
    raise NotImplementedError


def predict(model, df):
    raise NotImplementedError
# ---------------------------------------------------------------------------------------------


def fit_gbm(train):
    """TODO: return a FITTED GradientBoostingClassifier with the settings above."""
    raise NotImplementedError


def lift_table(y, score, n_bins=10):
    """TODO: decile table as defined above (one row per decile, decile 1 = highest scores)."""
    raise NotImplementedError


def top_decile_capture(y, score):
    """TODO: share of all frauds that fall in decile 1 (a float between 0 and 1)."""
    raise NotImplementedError


def importance(model, X, y, method="permutation"):
    """TODO: DataFrame(feature, importance) sorted descending. X is the test DataFrame."""
    raise NotImplementedError


def importance_chart(imp, path):
    """TODO: a horizontal bar chart of the top features, saved to `path` (PNG).
    Give it a title that says what the reader should conclude, not just 'Feature importance'."""
    raise NotImplementedError


def write_sheets(sheets, xlsx_path):
    """Done for you: (re)writes the given sheets in starter.xlsx, keeping the others (Answers)."""
    with pd.ExcelWriter(xlsx_path, engine="openpyxl", mode="a", if_sheet_exists="replace") as xw:
        for name, table in sheets.items():
            table.to_excel(xw, sheet_name=name, index=False)


if __name__ == "__main__":
    from sklearn.metrics import roc_auc_score

    df = load()
    train, test = split(df)
    y = test[TARGET].to_numpy()
    lr, gb = fit_logistic(train), fit_gbm(train)
    p_lr, p_gb = predict(lr, test), gb.predict_proba(test[FEATURES])[:, 1]
    lt_lr, lt_gb = lift_table(y, p_lr), lift_table(y, p_gb)
    for nm, p, lt in (("logistic", p_lr, lt_lr), ("boosting", p_gb, lt_gb)):
        print(f"{nm:9s} AUC {roc_auc_score(y, p):.4f}  top-decile capture {top_decile_capture(y, p):.2%}  "
              f"decile-1 lift {lt['lift'].iloc[0]:.2f}")
    print(lt_gb.round(3).to_string(index=False))
    imp = importance(gb, test, y, IMPORTANCE_METHOD)
    print(imp.round(4).to_string(index=False))
    importance_chart(imp, HERE / "importance_chart.png")
    write_sheets({"Lift_LR": lt_lr, "Lift_GBM": lt_gb, "Importance": imp}, HERE / "starter.xlsx")
    print("wrote importance_chart.png and the Lift_LR / Lift_GBM / Importance sheets")
