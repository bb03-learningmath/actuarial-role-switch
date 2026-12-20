"""
P1 model solution: frequency (Poisson) and OD severity (Gamma) GLMs.

Run it:      python solution.py                         (from this folder)
Check it:    python check.py pricing B 1 --solution     (from the repo root)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

DATA = Path(__file__).resolve().parents[4] / "data"
TRAIN_FROM, TRAIN_TO = 2021, 2025
VALUATION = pd.Timestamp("2025-12-31")

# ---- decisions -----------------------------------------------------------
LARGE_CAP = 100_000          # cap each claim at £100k; the excess goes into a flat large-loss load

FREQ_FORMULA = ('claim_count ~ C(age_band, Treatment("35-49")) + C(territory, Treatment("T3"))'
                ' + C(ncd_group, Treatment("5+")) + C(mileage_band, Treatment("5001-10000"))'
                ' + C(payment_frequency, Treatment("Annual")) + C(policy_year)')
SEV_FORMULA = 'capped_incurred ~ C(vehicle_group, Treatment("3")) + C(accident_year)'

FACTOR_COLS = ["driver_age", "age_band", "territory", "vehicle_group", "ncd_years", "ncd_group",
               "annual_mileage", "mileage_band", "payment_frequency", "vehicle_age", "gender"]


def load_data():
    """Given: (policies with rating features merged on, claims)."""
    pol = pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])
    pol = pol.merge(pd.read_csv(DATA / "policy_features.csv"), on="policy_id")
    clm = pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])
    return pol, clm


def band_age(age: pd.Series) -> pd.Series:
    # Flat within 17-24, 25-34, 35-49, 50-64 and 65+ on a single-year-of-age plot; finer bands
    # (e.g. 17-20 / 21-24) weren't significantly different and halve the young-driver credibility.
    return pd.cut(age, bins=[0, 24, 34, 49, 64, 200],
                  labels=["17-24", "25-34", "35-49", "50-64", "65+"]).astype(str)


def group_ncd(ncd: pd.Series) -> pd.Series:
    # 0 and 1 are clearly different; 2, 3 and 4 overlap (wide CIs, out of order), so grouped.
    return pd.cut(ncd, bins=[-1, 0, 1, 4, 99], labels=["0", "1", "2-4", "5+"]).astype(str)


def band_mileage(miles: pd.Series) -> pd.Series:
    return pd.cut(miles, bins=[-1, 5000, 10000, 15000, 10 ** 7],
                  labels=["0-5000", "5001-10000", "10001-15000", "15001+"]).astype(str)


def _add_bands(df):
    df = df.copy()
    df["age_band"] = band_age(df["driver_age"])
    df["ncd_group"] = group_ncd(df["ncd_years"])
    df["mileage_band"] = band_mileage(df["annual_mileage"])
    df["vehicle_group"] = df["vehicle_group"].astype(str)
    return df


def build_frequency_data(policies, claims) -> pd.DataFrame:
    pol = policies[policies.start_date.dt.year.between(TRAIN_FROM, TRAIN_TO)].copy()
    term = (pol.end_date - pol.start_date).dt.days
    elapsed = (pol.end_date.clip(upper=VALUATION + pd.Timedelta(days=1)) - pol.start_date).dt.days
    pol["exposure"] = pol.written_exposure * elapsed / term
    pol["policy_year"] = pol.start_date.dt.year
    counts = claims[claims.cat_event_id.isna()].groupby("policy_id").size()
    pol["claim_count"] = pol.policy_id.map(counts).fillna(0).astype(int)
    pol = _add_bands(pol)
    return pol[["policy_id", "policy_year", "exposure", "claim_count"] + FACTOR_COLS].reset_index(drop=True)


def build_severity_data(policies, claims, cap) -> pd.DataFrame:
    pol = policies[policies.start_date.dt.year.between(TRAIN_FROM, TRAIN_TO)]
    c = claims[claims.cat_event_id.isna() & (claims.incurred > 0)].merge(pol, on="policy_id")
    c["accident_year"] = c.loss_date.dt.year
    c["capped_incurred"] = c.incurred.clip(upper=cap) if cap else c.incurred
    c = _add_bands(c)
    return c[["claim_id", "policy_id", "accident_year", "line", "incurred", "capped_incurred"]
             + FACTOR_COLS].reset_index(drop=True)


def fit_frequency(df):
    return smf.glm(FREQ_FORMULA, data=df, family=sm.families.Poisson(), offset=np.log(df["exposure"])).fit()


def fit_od_severity(sev):
    od = sev[sev.line == "OD"].reset_index(drop=True)
    return smf.glm(SEV_FORMULA, data=od, family=sm.families.Gamma(sm.families.links.Log())).fit()


def od_share(sev) -> float:
    return float(sev.loc[sev.line == "OD", "capped_incurred"].sum() / sev["capped_incurred"].sum())


def relativities(res) -> dict:
    """Given: {column: {level: exp(coef)}} from a fitted formula GLM (base levels are absent = 1)."""
    out = {}
    for name, coef in res.params.items():
        if "[T." not in name:
            continue
        var = name.split("[T.")[0]
        if var.startswith("C("):
            var = var[2:].split(",")[0].rstrip(")")
        out.setdefault(var, {})[name.split("[T.")[1].rstrip("]")] = float(np.exp(coef))
    return out


def plan_relativities(freq_res, sev_res, share) -> dict:
    rf, rs = relativities(freq_res), relativities(sev_res)
    out = {}
    for col in set(rf) | set(rs):
        if col in ("policy_year", "accident_year"):
            continue
        levels = set(rf.get(col, {})) | set(rs.get(col, {}))
        out[col] = {lv: rf.get(col, {}).get(lv, 1.0) * (share * rs.get(col, {}).get(lv, 1.0) + 1 - share)
                    for lv in levels}
    return out


if __name__ == "__main__":
    pol, clm = load_data()
    fd = build_frequency_data(pol, clm)
    sd = build_severity_data(pol, clm, LARGE_CAP)
    print(f"frequency rows {len(fd):,}  exposure {fd.exposure.sum():,.2f}  claims {fd.claim_count.sum():,}")
    print(f"severity: {len(sd):,} claims, {(sd.line == 'OD').sum():,} OD, OD share {od_share(sd):.4f}")
    fr = fit_frequency(fd)
    sr = fit_od_severity(sd)
    print(fr.summary())
    print(sr.summary())
    # TPBI severity: checked, nothing significant -> flat
    tp = sd[sd.line == "TPBI"].reset_index(drop=True)
    t = smf.glm('capped_incurred ~ C(vehicle_group) + C(age_band) + C(territory) + C(accident_year)', data=tp,
                family=sm.families.Gamma(sm.families.links.Log())).fit()
    print("TPBI severity p-values:\n", t.pvalues.round(3))
    print("plan relativities:")
    for col, d in sorted(plan_relativities(fr, sr, od_share(sd)).items()):
        print(f"  {col:<18}", {k: round(v, 3) for k, v in sorted(d.items())})
