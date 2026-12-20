"""Checks for claims-analytics/B problem 1 (run via: python check.py claims B 1)."""
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module, near

LEAKAGE = ["last_payment_date", "settlement_date", "status", "paid", "case_reserve", "incurred",
           "large_loss_flag", "reopened", "settle_month", "settle_days"]
FAIRNESS = ["driver_age", "age_band", "territory"]
MUST_USE = ["prior_claims", "report_delay_days", "fnol_estimate", "garage_id", "loss_date", "inception_date",
            "notification_channel"]
DECISIONS = {"used", "used to derive", "target", "excluded - leakage", "excluded - fairness", "excluded - other"}

FEATURE_HINTS = {
    "report_delay_days": "report_date - loss_date in whole days: (a - b).dt.days.",
    "days_since_inception": "loss_date - inception_date in whole days (inception_date is already on the claims table).",
    "early_tenure": "1 if days_since_inception <= 60 (inclusive), else 0, as an integer.",
    "prior_claims": "Blank prior_claims (the invalid -1 / 99 sentinels blanked in track A) -> 0, then integer.",
    "log_fnol_estimate": "np.log(fnol_estimate). The FNOL estimate is never below GBP 250, so no zeros to worry about.",
    "is_tpbi": "1 if line == 'TPBI', else 0.",
    "channel_phone": "1 if notification_channel == 'Phone'. Email and Unknown are the baseline (all four dummies 0).",
    "channel_web": "1 if notification_channel == 'Web'.",
    "channel_app": "1 if notification_channel == 'App'.",
    "channel_broker": "1 if notification_channel == 'Broker'.",
    "garage_claims_train": "Count claims per garage_id in ALL_CLAIMS with report_date <= TRAIN_END (any status, line "
                           "or cat flag), then .map() onto the population; TPBI (blank) and 'UNKNOWN' -> 0.",
    "garage_unknown": "1 only for OD claims with garage_id == 'UNKNOWN' (TPBI has no garage by design).",
    "policy_prior_claims": "Merge the population to all_claims on policy_id, keep OTHER claims with an earlier "
                           "report_date (strictly), count per claim_id; claims with none -> 0.",
    "vehicle_group_num": "'VG3' -> 3: .str[2:].astype(int) or .str.extract(r'(\\d)').",
}


def _same(a, b):
    a = pd.to_numeric(pd.Series(a), errors="coerce").to_numpy(dtype=float)
    b = pd.to_numeric(pd.Series(b), errors="coerce").to_numpy(dtype=float)
    return len(a) == len(b) and np.allclose(a, b, equal_nan=True, rtol=1e-9, atol=1e-9)


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p1_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "solution.xlsx" if solutions else pdir / "starter.xlsx"
    rep = Report(f"claims B 1 - Fraud features   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p1_student")
    claims = ref.load()
    include_cat = bool(getattr(mod, "INCLUDE_CAT", getattr(mod, "POPULATION_BASIS", "") == "include cat"))
    if solutions:
        include_cat = ref.POPULATION_BASIS == "include cat"

    rep.section("Modelling population")
    for ic in (False, True):
        lab = "include_cat=True" if ic else "include_cat=False"
        ok, pop = call(rep, f"modelling_population({lab})", mod.modelling_population, claims.copy(), ic)
        if not ok:
            continue
        exp = ref.modelling_population(claims, ic)
        got_ids = set(pop["claim_id"])
        n_open = int(pop["status"].eq("Open").sum()) if "status" in pop else 0
        n_cat = int(pop["cat_event_id"].notna().sum()) if "cat_event_id" in pop else 0
        hint = ""
        if n_open:
            hint = (f"{n_open} open claims are in. An open claim shows confirmed_fraud = 0 because nobody has "
                    "finished investigating it: that's 'unknown', not 'honest'. Training on them teaches the model "
                    "that honest-looking = recent.")
        elif not ic and n_cat:
            hint = f"{n_cat} cat-event claims are still in with include_cat=False."
        elif ic and n_cat == 0:
            hint = "With include_cat=True, keep the closed cat-event claims."
        else:
            hint = f"Expected {len(exp):,} claims, got {len(pop):,}."
        rep.check(got_ids == set(exp["claim_id"]) and len(pop) == len(exp),
                  f"{lab}: {len(pop):,} claims (expected {len(exp):,})", hint)

    rep.section("Features (tested on the reference population, include_cat=False)")
    pop = ref.modelling_population(claims, False)
    expf = ref.add_features(pop, claims, False)
    ok, f = call(rep, "add_features", mod.add_features, pop.copy(), claims.copy(), False)
    if ok:
        if len(f) != len(pop) or not np.array_equal(f["claim_id"].to_numpy(), pop["claim_id"].to_numpy()):
            rep.check(False, "add_features keeps the population's rows and order",
                      "Return the same rows in the same order (a merge can reorder or duplicate rows; "
                      "use .map() for lookups, or merge with how='left' and validate='many_to_one').")
        else:
            for col in ref.FEATURES:
                if col not in f.columns:
                    rep.check(False, f"{col}", f"Column missing. {FEATURE_HINTS[col]}")
                    continue
                good = _same(f[col], expf[col])
                hint = "" if good else FEATURE_HINTS[col]
                if not good and col == "garage_claims_train":
                    all_period = pop["garage_id"].map(claims["garage_id"].value_counts().drop("UNKNOWN", errors="ignore")).fillna(0)
                    if _same(f[col], all_period):
                        hint = ("You counted claims from ALL years. 2024-25 is the test period: counting those claims "
                                "into a training feature leaks test information. Filter report_date <= TRAIN_END first.")
                    elif _same(f[col], pop["garage_id"].map(pop[pop["report_date"] <= ref.TRAIN_END]["garage_id"].value_counts()).fillna(0)):
                        hint = ("Close, but you counted only the modelling population. Count every claim at the garage "
                                "in the training years (open, cat and TPBI rows included), from all_claims.")
                if not good and col == "policy_prior_claims" and (pd.Series(f[col]).to_numpy() >= expf[col].to_numpy()).all():
                    hint += " Too high: are you counting the claim itself, or claims reported later (unknown at FNOL)?"
                rep.check(good, col, hint)
            leaky = [c for c in ("incurred", "settle_days", "reopened", "paid", "case_reserve")
                     if c in getattr(mod, "FEATURES", [])]
            rep.check(not leaky, "FEATURES list holds no post-investigation columns",
                      f"{leaky} are only known after the investigation: remove them from FEATURES.")
    ok, f2 = call(rep, "add_features(include_cat=True)", mod.add_features,
                  ref.modelling_population(claims, True), claims.copy(), True)
    if ok:
        exp2 = ref.add_features(ref.modelling_population(claims, True), claims, True)
        rep.check("is_cat" in f2.columns and _same(f2["is_cat"], exp2["is_cat"]),
                  "is_cat added when include_cat=True", "is_cat = 1 if cat_event_id is present, else 0.")

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p1 folder."):
        return rep.summary()
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    if "FeatureLog" not in wb.sheetnames:
        rep.check(False, "FeatureLog sheet present", "Keep the FeatureLog sheet from the starter.")
        return rep.summary()
    rows = {}
    for r in wb["FeatureLog"].iter_rows(min_row=2, values_only=True):
        if r and r[0]:
            rows[str(r[0]).strip()] = (str(r[1] or "").strip().lower(), str(r[2] or "").strip())
    blanks = [c for c, (d, _) in rows.items() if d == ""]
    invalid = [c for c, (d, _) in rows.items() if d and d not in DECISIONS]
    rep.check(not blanks, f"every column has a decision ({len(blanks)} blank)",
              f"Blank: {blanks[:8]}{' ...' if len(blanks) > 8 else ''}")
    rep.check(not invalid, "decisions use the dropdown labels", f"Unrecognised: {invalid}")
    noreason = [c for c, (d, why) in rows.items() if d.startswith("excluded") and len(why) < 15]
    rep.check(not noreason, "every exclusion has a reason",
              f"One line each, saying WHEN the information becomes known or WHY it's unfair: {noreason}")
    missed = [c for c in LEAKAGE if rows.get(c, ("", ""))[0] != "excluded - leakage"]
    rep.check(not missed, "post-investigation columns marked 'Excluded - leakage'",
              f"Not marked as leakage: {missed}. Ask of each column: would I know this on the day the claim is "
              "reported, before anyone investigates?")
    h = rows.get("handler_id", ("", ""))[0]
    rep.check(h in ("excluded - leakage", "excluded - other"), "handler_id excluded",
              "Handlers are assigned during handling (and complex or suspicious claims go to particular handlers), "
              "so handler_id partly encodes the outcome. Exclude it and say why.")
    unfair = [c for c in FAIRNESS if rows.get(c, ("", ""))[0] != "excluded - fairness"]
    rep.check(not unfair, "driver_age, age_band, territory marked 'Excluded - fairness'",
              f"Not marked: {unfair}. Age is a protected characteristic, and postcode area can stand in for "
              "ethnicity. A fraud referral that turns on either is hard to defend to a regulator.")
    rep.check(rows.get("confirmed_fraud", ("", ""))[0] == "target", "confirmed_fraud marked 'Target'",
              "It's the label, not a feature.")
    wrong = [c for c in MUST_USE if rows.get(c, ("", ""))[0] not in ("used", "used to derive")]
    rep.check(not wrong, "FNOL-time columns used", f"These are known at notification and feed features: {wrong}")

    nc = NamedCells(xlsx)
    basis = str(nc.get("population_basis") or "").strip().lower()
    if not rep.check(basis in ("exclude cat", "include cat"), f"population_basis = '{basis}'",
                     "Choose exclude cat / include cat from the dropdown: the brief's ambiguity."):
        basis = "include cat" if include_cat else "exclude cat"
    ic = basis == "include cat"
    if not solutions:
        rep.check(ic == include_cat, "population_basis matches INCLUDE_CAT in starter.py",
                  f"Answers says '{basis}' but INCLUDE_CAT = {include_cat}.")
    rep.check(len(str(nc.get("population_reason") or "")) > 40, "population_reason written",
              "One or two sentences: what including or excluding cat claims does to the model and to the SIU.")
    ep = ref.modelling_population(claims, ic)
    ef = ref.add_features(ep, claims, ic)
    y = ef["confirmed_fraud"]
    early = ef["early_tenure"] == 1
    expected = {
        "n_model_rows": len(ef), "n_fraud": int(y.sum()), "fraud_rate": float(y.mean()),
        "n_open_excluded": int(claims["status"].eq("Open").sum()),
        "n_cat_excluded": 0 if ic else int((claims["status"].eq("Closed") & claims["cat_event_id"].notna()).sum()),
        "fraud_rate_early": float(y[early].mean()), "fraud_rate_not_early": float(y[~early].mean()),
    }
    for k, v in expected.items():
        got = nc.get(k)
        rep.check(near(got, v, 0.0006 if "rate" in k else 0.5), f"{k} = {got}",
                  UNCACHED_HINT if k in nc.uncached else "Blank: fill it from your starter.py output." if got is None
                  else f"Doesn't match the {basis} population"
                  + (". Rates are fractions (0.027) or a % format on the same number." if "rate" in k else "."))
    rep.check(len(str(nc.get("garage_leak_note") or "")) > 40, "garage_leak_note written",
              "Say what would go wrong if 2024-25 claims were counted into the garage feature.")
    return rep.summary()
