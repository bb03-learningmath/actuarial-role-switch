"""
P2 - Logistic regression baseline with an out-of-time train/test split.

Workflow
  1. Fill the TODO functions. check.py imports this file and tests them.
  2. `python starter.py` prints everything the Answers sheet needs.
  3. Copy the numbers into starter.xlsx (Answers), write the two short explanations, save, close.
  4. From the repo root: python check.py claims B 2

Definitions the checker uses:
  * Data: shared/features.csv (the house version of P1: closed, non-cat claims)
  * Split: train = report_date <= 2023-12-31, test = report_date after that
  * Model: StandardScaler then LogisticRegression(max_iter=1000), everything else default,
    fitted on FEATURES -> confirmed_fraud
  * A claim is predicted fraud when its probability >= threshold
  * precision = TP / (TP + FP), 0 if nothing is flagged; recall = TP / (TP + FN)
  * AUC: sklearn.metrics.roc_auc_score(y, probabilities)
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"
TRAIN_END = pd.Timestamp("2023-12-31")
TARGET = "confirmed_fraud"
FEATURES = [
    "report_delay_days", "days_since_inception", "early_tenure", "prior_claims",
    "log_fnol_estimate", "is_tpbi", "channel_phone", "channel_web", "channel_app",
    "channel_broker", "garage_claims_train", "garage_unknown", "policy_prior_claims",
    "vehicle_group_num",
]

# The brief's ambiguity: the threshold at which you show Daniel the confusion matrix.
# Must match 'cm_threshold' on the Answers sheet.
CM_THRESHOLD = None


def load():
    """Done for you."""
    return pd.read_csv(SHARED / "features.csv", parse_dates=["report_date"])


def split(df):
    """TODO: return (train, test) as COPIES, split on report_date at TRAIN_END."""
    raise NotImplementedError


def fit_logistic(train):
    """TODO: return a FITTED sklearn pipeline: StandardScaler -> LogisticRegression(max_iter=1000)."""
    raise NotImplementedError


def predict(model, df):
    """TODO: return a numpy array of fraud probabilities (predict_proba column 1) for df[FEATURES]."""
    raise NotImplementedError


def confusion(y, p, threshold):
    """TODO: return {'tp': .., 'fp': .., 'fn': .., 'tn': ..} as ints, predicting fraud when p >= threshold."""
    raise NotImplementedError


def metrics(y, p, threshold):
    """TODO: return confusion(...) plus 'precision', 'recall', 'accuracy' and 'auc' (floats)."""
    raise NotImplementedError


if __name__ == "__main__":
    df = load()
    train, test = split(df)
    model = fit_logistic(train)
    p = predict(model, test)
    y = test[TARGET].to_numpy()
    print(f"train {len(train):,} claims ({int(train[TARGET].sum())} frauds); "
          f"test {len(test):,} claims ({int(y.sum())} frauds)")
    print(f"'call every claim honest' accuracy: {1 - y.mean():.2%}")
    for t in (0.5, CM_THRESHOLD):
        if t is None:
            print("Set CM_THRESHOLD to see your own threshold.")
            continue
        m = metrics(y, p, t)
        print(f"\nthreshold {t}: " + ", ".join(f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}"
                                          for k, v in m.items()))
