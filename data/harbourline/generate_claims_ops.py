"""
Claims-analytics add-on: claim-level OPERATIONAL extract from the claims system.

    data/harbourline/claims_ops.csv   one row per claim (in principle!) keyed by claim_id

Reads data/harbourline/claims.csv and data/harbourline/policies.csv (does not change them) and uses the
same SEED as generate_data.py (substream [SEED, 2]), so output is reproducible.

Run from the repo root:   python data/harbourline/generate_claims_ops.py

WARNING: this extract is deliberately raw. It contains planted data-quality
problems for claims-analytics/A problem 1. Their full list is documented only in
claims-analytics/A/p1_data_quality/solutions/PLANTED_ISSUES.md - try the audit
before you read it.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from generate_data import SEED, VALUATION_DATE

DATA_DIR = Path(__file__).resolve().parent

OD_HANDLERS = [f"H{i:02d}" for i in range(1, 10)]     # motor own-damage team
TPBI_HANDLERS = ["H10", "H11", "H12"]                  # injury specialists
SLOW_HANDLER = "H07"
NEW_HANDLER = "H03"            # joined Oct-2025: tiny volume (minimum-volume trap)
GARAGES = [f"G{i:03d}" for i in range(1, 41)]
BAD_GARAGES = ["G014", "G027"]
CHANNELS = ["Phone", "Web", "App", "Broker", "Email"]
CHANNEL_P = [0.40, 0.25, 0.20, 0.10, 0.05]
CHANNEL_VARIANTS = {
    "Phone": ["phone", "PHONE ", "Tel", "telephone"],
    "Web": ["web", "WEB", "Online"],
    "App": ["app", "Mobile App"],
    "Broker": ["broker", "BROKER"],
    "Email": ["e-mail", "EMAIL"],
}
TARGET_FRAUD_RATE = 0.025


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def build_clean_ops(rng, claims, pol):
    c = claims.merge(pol[["policy_id", "inception_date"]], on="policy_id", how="left")
    n = len(c)
    od = (c["line"] == "OD").to_numpy()
    closed = (c["status"] == "Closed").to_numpy()
    cat = c["cat_event_id"].notna().to_numpy()

    # Settlement date (closed claims only)
    lp = c["last_payment_date"]
    settle = lp + pd.to_timedelta(rng.integers(0, 8, n), unit="D")
    nil_settle = c["report_date"] + pd.to_timedelta(
        np.ceil(rng.lognormal(np.log(20), 0.6, n)).astype(int), unit="D")
    settle = settle.where(lp.notna(), nil_settle).clip(upper=VALUATION_DATE)
    settle = settle.where(closed)
    settle_days = (settle - c["report_date"]).dt.days.to_numpy(dtype=float)

    # Severity percentile within line (for fraud / garage steering)
    sev_pct = c.groupby("line")["incurred"].rank(pct=True).to_numpy()

    prior = rng.poisson(0.32, n)
    tenure = (c["loss_date"] - c["inception_date"]).dt.days.to_numpy()
    channel = rng.choice(CHANNELS, n, p=CHANNEL_P)

    # Confirmed fraud: low base rate, driven by prior claims, early-tenure losses,
    # high severity, phone notification; never on cat-event claims.
    score = (
        0.55 * np.minimum(prior, 4)
        + 1.1 * (tenure < 60)
        + 1.2 * (sev_pct > 0.80)
        + 1.6 * (sev_pct > 0.98)
        + 0.35 * (channel == "Phone")
        + 0.4 * (~od)
    )
    lo, hi = -12.0, 2.0
    for _ in range(60):  # calibrate intercept to the target rate
        mid = (lo + hi) / 2
        rate = _sigmoid(mid + score)[~cat].sum() / n
        lo, hi = (mid, hi) if rate < TARGET_FRAUD_RATE else (lo, mid)
    fraud = (rng.random(n) < _sigmoid(lo + score)) & ~cat
    # Confirmation needs an investigation, i.e. a closed claim
    fraud &= closed

    # Garage / repairer (own damage only)
    pop = 1 / np.arange(1, len(GARAGES) + 1) ** 0.6
    pop = pop / pop.sum()
    garage = rng.choice(GARAGES, n, p=pop).astype(object)
    to_bad = np.where(fraud, 0.55,
                      np.where(sev_pct > 0.985, 0.40,
                               np.where(sev_pct > 0.85, 0.06, 0.012)))
    use_bad = od & (rng.random(n) < to_bad)
    garage[use_bad] = rng.choice(BAD_GARAGES, use_bad.sum())
    garage[~od] = None
    # Bad garages attract the most expensive repairs (inflated bills), fraud or not.

    # Handler
    od_slow = od & ((settle_days > np.nanpercentile(settle_days[od], 70)) |
                    (~closed & ((VALUATION_DATE - c["report_date"]).dt.days.to_numpy() > 60)))
    handler = np.empty(n, dtype=object)
    others = [h for h in OD_HANDLERS if h not in (SLOW_HANDLER, NEW_HANDLER)]
    handler[od] = rng.choice(others, od.sum())
    p_slow = np.where(od_slow, 0.30, 0.045)
    pick_slow = od & (rng.random(n) < p_slow)
    handler[pick_slow] = SLOW_HANDLER
    recent = od & (c["report_date"] >= pd.Timestamp("2025-10-01")).to_numpy()
    pick_new = recent & (rng.random(n) < 0.12)
    handler[pick_new] = NEW_HANDLER
    handler[~od] = rng.choice(TPBI_HANDLERS, (~od).sum(), p=[0.4, 0.35, 0.25])

    # Reopened (closed claims only)
    p_reopen = np.where(od, 0.035, 0.06)
    p_reopen = np.where(handler == SLOW_HANDLER, 0.13, p_reopen)
    p_reopen = np.where(np.isin(garage.astype(str), BAD_GARAGES), 0.16, p_reopen)
    p_reopen = np.where(fraud, np.maximum(p_reopen, 0.20), p_reopen)
    reopened = closed & (rng.random(n) < p_reopen)

    ops = pd.DataFrame({
        "claim_id": c["claim_id"],
        "handler_id": handler,
        "notification_channel": channel,
        "garage_id": garage,
        "settlement_date": settle,
        "prior_claims": prior,
        "reopened": reopened.astype(int),
        "confirmed_fraud": fraud.astype(int),
    })
    return ops, c


def plant_issues(rng, ops, c):
    """Plant documented data-quality problems. Each issue uses a disjoint set of
    claims (except the formatting issues), so counts are unambiguous."""
    ops = ops.copy()
    ops["prior_claims"] = ops["prior_claims"].astype(object)
    n = len(ops)
    used = set()

    def pick(mask, k):
        pool = np.flatnonzero(mask & ~np.isin(np.arange(n), list(used)))
        chosen = rng.choice(pool, k, replace=False)
        used.update(chosen.tolist())
        return chosen

    closed = (c["status"] == "Closed").to_numpy()
    od = (c["line"] == "OD").to_numpy()
    allrows = np.ones(n, dtype=bool)

    # 1 settlement before loss date (year typed one year too early)
    i = pick(closed & (ops["settlement_date"].notna()).to_numpy(), 18)
    ops.loc[i, "settlement_date"] = c.loc[i, "loss_date"] - pd.to_timedelta(
        rng.integers(200, 400, len(i)), unit="D")
    # 2 settlement after the valuation (extract) date
    i = pick(closed & (ops["settlement_date"].notna()).to_numpy(), 9)
    ops.loc[i, "settlement_date"] = VALUATION_DATE + pd.to_timedelta(
        rng.integers(20, 300, len(i)), unit="D")
    # 3 settlement date on a claim still open in the core system
    i = pick(~closed, 14)
    ops.loc[i, "settlement_date"] = c.loc[i, "report_date"] + pd.to_timedelta(
        rng.integers(10, 60, len(i)), unit="D")
    # 4 missing handler
    i = pick(allrows, int(round(0.015 * n)))
    ops.loc[i, "handler_id"] = None
    # 5 missing channel
    i = pick(allrows, int(round(0.010 * n)))
    ops.loc[i, "notification_channel"] = None
    # 6 missing garage on own-damage claims (TPBI has no garage by design)
    i = pick(od, int(round(0.02 * od.sum())))
    ops.loc[i, "garage_id"] = None
    # 7 invalid prior-claims counts (system sentinels)
    i = pick(allrows, 11)
    ops.loc[i, "prior_claims"] = rng.choice([-1, 99], len(i))

    # Formatting (not disjoint - these are cosmetic, fixable codes)
    ch = ops["notification_channel"].copy()
    msk = ch.notna().to_numpy() & (rng.random(n) < 0.08)
    for j in np.flatnonzero(msk):
        ch.iat[j] = rng.choice(CHANNEL_VARIANTS[ch.iat[j]])
    ops["notification_channel"] = ch
    g = ops["garage_id"].copy()
    msk = g.notna().to_numpy() & (rng.random(n) < 0.04)
    for j in np.flatnonzero(msk):
        num = int(g.iat[j][1:])
        g.iat[j] = rng.choice([f"g{num}", f"G-{num:03d}", f" G{num:03d}"])
    ops["garage_id"] = g

    # 8 exact duplicate rows (extract appended twice)
    dup_idx = pick(allrows, 30)
    exact = ops.loc[dup_idx].copy()
    # 9 conflicting duplicates: same claim_id, different handler (re-assignment
    #   history leaking into a one-row-per-claim extract)
    conf_idx = pick(od, 12)
    conf = ops.loc[conf_idx].copy()
    conf["handler_id"] = [
        rng.choice([h for h in OD_HANDLERS if h != cur]) for cur in conf["handler_id"]
    ]
    # 10 orphan rows: claim ids that do not exist in the core claims table
    orph = ops.loc[rng.choice(n, 7, replace=False)].copy()
    orph["claim_id"] = [f"C9{k:06d}" for k in rng.integers(0, 999999, len(orph))]

    out = pd.concat([ops, exact, conf, orph], ignore_index=True)
    out = out.sample(frac=1, random_state=SEED % (2**32)).reset_index(drop=True)
    return out


def main():
    rng = np.random.default_rng([SEED, 2])
    claims = pd.read_csv(DATA_DIR / "claims.csv",
                         parse_dates=["loss_date", "report_date", "last_payment_date"])
    pol = pd.read_csv(DATA_DIR / "policies.csv", parse_dates=["inception_date"])
    ops, c = build_clean_ops(rng, claims, pol)
    raw = plant_issues(rng, ops, c)
    raw.to_csv(DATA_DIR / "claims_ops.csv", index=False, date_format="%Y-%m-%d")
    print(f"claims_ops.csv: {len(raw):,} rows for {claims.shape[0]:,} core claims; "
          f"fraud rate {ops['confirmed_fraud'].mean():.2%}")


if __name__ == "__main__":
    main()
