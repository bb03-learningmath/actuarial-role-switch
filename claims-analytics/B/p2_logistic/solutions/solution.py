"""
P2 model answer: logistic regression baseline (SPOILER - try starter.py first).

Run from the repo root:   python claims-analytics/B/p2_logistic/solutions/solution.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[1] / "shared"
TRAIN_END = pd.Timestamp("2023-12-31")
TARGET = "confirmed_fraud"
FEATURES = [
    "report_delay_days", "days_since_inception", "early_tenure", "prior_claims",
    "log_fnol_estimate", "is_tpbi", "channel_phone", "channel_web", "channel_app",
    "channel_broker", "garage_claims_train", "garage_unknown", "policy_prior_claims",
    "vehicle_group_num",
]
CM_THRESHOLD = 0.05   # the brief's ambiguity: see notes.md


def load():
    return pd.read_csv(SHARED / "features.csv", parse_dates=["report_date"])


def split(df):
    """Out-of-time split: train = reported up to TRAIN_END, test = reported after."""
    train = df[df["report_date"] <= TRAIN_END]
    test = df[df["report_date"] > TRAIN_END]
    return train.copy(), test.copy()


def fit_logistic(train):
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(train[FEATURES], train[TARGET])
    return model


def predict(model, df):
    return model.predict_proba(df[FEATURES])[:, 1]


def confusion(y, p, threshold):
    y = np.asarray(y).astype(int)
    pred = (np.asarray(p) >= threshold).astype(int)
    return {"tp": int(((pred == 1) & (y == 1)).sum()), "fp": int(((pred == 1) & (y == 0)).sum()),
            "fn": int(((pred == 0) & (y == 1)).sum()), "tn": int(((pred == 0) & (y == 0)).sum())}


def metrics(y, p, threshold):
    c = confusion(y, p, threshold)
    n = sum(c.values())
    flagged = c["tp"] + c["fp"]
    return {
        **c,
        "precision": c["tp"] / flagged if flagged else 0.0,
        "recall": c["tp"] / (c["tp"] + c["fn"]) if (c["tp"] + c["fn"]) else 0.0,
        "accuracy": (c["tp"] + c["tn"]) / n,
        "auc": float(roc_auc_score(y, p)),
    }


def answers(cm_threshold=CM_THRESHOLD):
    df = load()
    train, test = split(df)
    model = fit_logistic(train)
    p = predict(model, test)
    y = test[TARGET].to_numpy()
    m50 = metrics(y, p, 0.5)
    mt = metrics(y, p, cm_threshold)
    return {
        "n_train": len(train), "n_test": len(test), "n_fraud_test": int(y.sum()),
        "auc_lr": m50["auc"],
        "tp_50": m50["tp"], "fp_50": m50["fp"], "fn_50": m50["fn"], "tn_50": m50["tn"],
        "accuracy_50": m50["accuracy"], "recall_50": m50["recall"],
        "accuracy_all_honest": 1 - y.mean(),
        "cm_threshold": cm_threshold,
        "tp_t": mt["tp"], "fp_t": mt["fp"], "fn_t": mt["fn"], "tn_t": mt["tn"],
        "precision_t": mt["precision"], "recall_t": mt["recall"], "accuracy_t": mt["accuracy"],
    }


def coefficients(model):
    lr = model.named_steps["logisticregression"]
    return (pd.Series(lr.coef_[0], index=FEATURES, name="coef_per_sd")
            .sort_values(key=np.abs, ascending=False))


if __name__ == "__main__":
    for k, v in answers().items():
        print(f"{k:22s} {v:.4f}" if isinstance(v, float) else f"{k:22s} {v}")
    df = load()
    tr, _ = split(df)
    print(coefficients(fit_logistic(tr)).round(3))
