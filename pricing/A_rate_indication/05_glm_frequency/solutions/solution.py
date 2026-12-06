"""P5 model solution."""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

DATA = Path(__file__).resolve().parents[4] / "data"
AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]
TERRITORIES = ["T1", "T2", "T3", "T4", "T5"]
BASE_AGE, BASE_TERR = "35-49", "T3"
VALUATION = pd.Timestamp("2025-12-31")
YEAR_FROM, YEAR_TO = 2021, 2025


def load_data():
    pol = pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])
    clm = pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])
    return pol, clm


def build_model_data(policies, claims, year_from, year_to) -> pd.DataFrame:
    yr = policies["start_date"].dt.year
    df = policies[(yr >= year_from) & (yr <= year_to)].copy()
    term_days = (df["end_date"] - df["start_date"]).dt.days
    cover_to = df["end_date"].clip(upper=VALUATION + pd.Timedelta(days=1))
    df["exposure"] = df["written_exposure"] * (cover_to - df["start_date"]).dt.days / term_days
    df["age_band"] = pd.cut(df["driver_age"], bins=[0, 24, 34, 49, 64, 200], labels=AGE_BANDS).astype(str)
    non_cat = claims[claims["cat_event_id"].isna()]
    counts = non_cat.groupby("policy_id").size()
    df["claim_count"] = df["policy_id"].map(counts).fillna(0).astype(int)
    return df[["policy_id", "age_band", "territory", "exposure", "claim_count"]].reset_index(drop=True)


def one_way_relativities(df) -> dict:
    out = {}
    for col, base, prefix in (("age_band", BASE_AGE, "AGE"), ("territory", BASE_TERR, "TERR")):
        g = df.groupby(col)[["claim_count", "exposure"]].sum()
        freq = g["claim_count"] / g["exposure"]
        for level in freq.index:
            out[f"{prefix}:{level}"] = freq[level] / freq[base]
    return out


def fit_poisson_glm(df):
    formula = f'claim_count ~ C(age_band, Treatment("{BASE_AGE}")) + C(territory, Treatment("{BASE_TERR}"))'
    model = smf.glm(formula, data=df, family=sm.families.Poisson(), offset=np.log(df["exposure"]))
    return model.fit()


def glm_relativities(results) -> dict:
    out = {f"AGE:{BASE_AGE}": 1.0, f"TERR:{BASE_TERR}": 1.0}
    for name, coef in results.params.items():
        if "[T." in name:
            level = name.split("[T.")[1].rstrip("]")
            prefix = "AGE" if name.startswith("C(age_band") else "TERR"
            out[f"{prefix}:{level}"] = float(np.exp(coef))
    return out


if __name__ == "__main__":
    pol, clm = load_data()
    md = build_model_data(pol, clm, YEAR_FROM, YEAR_TO)
    ow = one_way_relativities(md)
    gl = glm_relativities(fit_poisson_glm(md))
    for k in sorted(ow):
        print(f"{k:<12}{ow[k]:>10.4f}{gl[k]:>10.4f}")
