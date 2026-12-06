"""Checks for claims-analytics/A problem 1 (run via: python check.py claims A 1)."""
from pathlib import Path

import openpyxl
import pandas as pd

from checklib import Report, call, close, load_module

SPECIFIC_HINTS = {
    "exact_duplicates": {
        "double": "You flagged EVERY copy, including the first. Only the extra copies are the problem "
                  "(duplicated(keep='first')).",
        "default": "An exact duplicate = the whole row repeated. Look at DataFrame.duplicated().",
    },
    "conflicting_duplicates": {
        "too_many": "You're including exact copies. Remove exact duplicates first (drop_duplicates()), "
                    "THEN look for claim_ids that still appear more than once.",
        "default": "Flag ALL rows of a claim_id that still appears >1 time after exact copies are removed "
                   "(duplicated(keep=False) on the de-duplicated table, then isin on the original).",
    },
    "orphan_rows": {"default": "Orphan = claim_id not found in claims['claim_id'] (~ .isin())."},
    "missing_handler": {"default": "Use .isna() on handler_id. Blank strings are read as NaN by read_csv."},
    "missing_channel": {"default": "Use .isna() on notification_channel."},
    "missing_garage_od": {
        "too_many": "You're counting TPBI claims. Injury claims have no repairer BY DESIGN, so a blank "
                    "garage there is not a data problem. Restrict to line == 'OD'.",
        "default": "You need the line from claims.csv. If you merged, check your result is still aligned to "
                   "ops.index (merge resets the index); .map() or .join(on=...) keeps it.",
    },
    "settlement_before_loss": {
        "default": "Bring loss_date across from claims.csv and compare datetimes. If you merged, make sure "
                   "the mask is still aligned to ops.index.",
    },
    "settlement_after_valuation": {"default": "Compare settlement_date with VALUATION_DATE (2025-12-31)."},
    "settled_but_open": {"default": "Needs status from claims.csv: status == 'Open' AND settlement_date present."},
    "invalid_prior_claims": {
        "default": "Look at ops['prior_claims'].value_counts(): which values can't be a real count? "
                   "Don't flag missing values here (that would be a 'missing' issue).",
    },
    "nonstandard_codes": {
        "too_few": "Did you check garage_id as well as channel? 'g14', 'G-014', ' G014' are all G014.",
        "default": "True where channel is present but not in VALID_CHANNELS, OR garage is present but differs "
                   "from its standardised form.",
    },
}

MASK_FUNCS = [
    ("exact_duplicates", False), ("conflicting_duplicates", False), ("orphan_rows", True),
    ("missing_handler", False), ("missing_channel", False), ("missing_garage_od", True),
    ("settlement_before_loss", True), ("settlement_after_valuation", False),
    ("settled_but_open", True), ("invalid_prior_claims", False), ("nonstandard_codes", False),
]


def _as_mask(res, ops):
    s = pd.Series(res)
    if len(s) != len(ops):
        return None
    if not s.index.equals(ops.index):
        s = pd.Series(s.to_numpy(), index=ops.index)
    return s.fillna(False).astype(bool)


def _pick_hint(key, got_rows, exp_rows, got_ids, exp_ids):
    h = SPECIFIC_HINTS[key]
    if key == "exact_duplicates" and got_rows == 2 * exp_rows:
        return h["double"]
    if key in ("conflicting_duplicates", "missing_garage_od") and len(got_ids) > len(exp_ids):
        return h["too_many"]
    if key == "nonstandard_codes" and got_rows < exp_rows:
        return h["too_few"]
    return h["default"]


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p1_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "issues_log.xlsx" if solutions else pdir / "issues_log.xlsx"
    rep = Report(f"claims A 1 - Data quality audit   [{'SOLUTIONS' if solutions else 'your work'}: {src.name}]")
    mod = load_module(src, "p1_student")

    claims, ops = ref.load_raw()
    ref_masks = ref.issue_masks(ops, claims)

    rep.section("Check functions (each tested on the raw extract)")
    for key, needs_claims in MASK_FUNCS:
        fn = getattr(mod, key, None)
        if fn is None:
            rep.check(False, key, f"Function {key}() not found - don't rename the starter functions.")
            continue
        args = (ops.copy(), claims.copy()) if needs_claims else (ops.copy(),)
        ok, res = call(rep, key, fn, *args)
        if not ok:
            continue
        m = _as_mask(res, ops)
        if m is None:
            rep.check(False, key, f"Must return one True/False per row of ops ({len(ops)} rows); "
                                  f"got {len(pd.Series(res))}. Don't filter - return a mask.")
            continue
        exp = ref_masks[key]
        got_ids = set(ops.loc[m, "claim_id"])
        exp_ids = set(ops.loc[exp, "claim_id"])
        good = (int(m.sum()) == int(exp.sum())) and got_ids == exp_ids
        rep.check(good, f"{key}: {int(m.sum())} rows flagged",
                  "" if good else _pick_hint(key, int(m.sum()), int(exp.sum()), got_ids, exp_ids))

    rep.section("Standardisers")
    test_ch = pd.Series(["PHONE ", "Tel", "Online", "e-mail", "Mobile App", None, "Web", "broker"])
    want_ch = ["Phone", "Phone", "Web", "Email", "App", None, "Web", "Broker"]
    ok, res = call(rep, "standardise_channel", getattr(mod, "standardise_channel"), test_ch.copy())
    if ok:
        got = [None if pd.isna(x) else x for x in pd.Series(res).tolist()]
        rep.check(got == want_ch, "standardise_channel maps the messy labels",
                  f"Input {test_ch.tolist()}\nexpected {want_ch}\ngot      {got}\n"
                  "Strip spaces and lower-case BEFORE mapping, and leave missing as missing.")
    test_g = pd.Series(["g14", " G014", "G-014", "G014", None, "G7"])
    want_g = ["G014", "G014", "G014", "G014", None, "G007"]
    ok, res = call(rep, "standardise_garage", getattr(mod, "standardise_garage"), test_g.copy())
    if ok:
        got = [None if pd.isna(x) else x for x in pd.Series(res).tolist()]
        rep.check(got == want_g, "standardise_garage gives 'G' + 3 digits",
                  f"Input {test_g.tolist()}\nexpected {want_g}\ngot      {got}\n"
                  "Pull out the digits (.str.extract(r'(\\d+)')), zero-pad with .str.zfill(3), prefix 'G'.")

    rep.section(f"Issues log workbook ({xlsx.relative_to(pdir)})")
    if not rep.check(xlsx.exists(), "issues_log.xlsx exists",
                     "Run `python starter.py` from the p1 folder to write it."):
        return rep.summary()
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    if not rep.check("Issues" in wb.sheetnames, "sheet 'Issues' present", "Name the sheet exactly 'Issues'."):
        return rep.summary()
    log = pd.read_excel(xlsx, sheet_name="Issues")
    log.columns = [str(c).strip().lower() for c in log.columns]
    need = {"issue", "rows_affected", "claims_affected"}
    if not rep.check(need.issubset(log.columns), "columns issue / rows_affected / claims_affected",
                     f"Found columns {list(log.columns)}."):
        return rep.summary()
    missing_keys = [k for k in ref.ISSUE_KEYS if k not in set(log["issue"])]
    rep.check(not missing_keys, "every issue key has a row",
              f"Missing: {missing_keys}. Use the exact ISSUE_KEYS spelling.")
    ref_log = ref.build_issues_log(ops, claims).set_index("issue")
    log = log.drop_duplicates("issue").set_index("issue")
    bad_counts = [k for k in ref.ISSUE_KEYS if k in log.index and not (
        int(log.at[k, "rows_affected"]) == int(ref_log.at[k, "rows_affected"])
        and int(log.at[k, "claims_affected"]) == int(ref_log.at[k, "claims_affected"]))]
    rep.check(not bad_counts, "rows / claims affected match",
              f"Counts differ for: {bad_counts}. rows = flagged rows; claims = DISTINCT claim_ids among them.")

    # Dollar column: any other numeric column whose values match incurred- or paid-based impact
    paid = claims.set_index("claim_id")["paid"]
    ref_paid = {k: float(paid.reindex(pd.Index(ops.loc[m, "claim_id"].unique())).fillna(0).sum())
                for k, m in ref_masks.items()}
    dollar_cols = [c for c in log.columns if c not in need and pd.api.types.is_numeric_dtype(log[c])
                   and log[c].abs().max() > 1000]
    basis = None
    for c in dollar_cols:
        sub = [k for k in ref.ISSUE_KEYS if k in log.index]
        if all(close(log.at[k, c], ref_log.at[k, "incurred_affected"], rel=0.01, abs_=1) for k in sub):
            basis = f"incurred ('{c}')"
        elif all(close(log.at[k, c], ref_paid[k], rel=0.01, abs_=1) for k in sub):
            basis = f"paid ('{c}')"
        if basis:
            break
    rep.check(basis is not None, f"dollar impact column ties to core amounts{': ' + basis if basis else ''}",
              "Need a column with £ impact per issue = sum of core incurred (or paid) over the DISTINCT "
              "affected claim_ids. Orphans have no core record -> 0. Don't sum duplicate rows twice.")

    if rep.check("Assumptions" in wb.sheetnames, "sheet 'Assumptions' present",
                 "Add your ASSUMPTIONS list - the brief's ambiguity must be answered in writing."):
        a = pd.read_excel(xlsx, sheet_name="Assumptions").iloc[:, 0].dropna().astype(str)
        rep.check(len(a) >= 3 and a.str.len().min() > 15, f"{len(a)} assumptions written",
                  "Write at least 3 full-sentence assumptions (dollar basis, duplicates, TPBI garages...).")
        rep.check(a.str.contains("incurred|paid", case=False).any(), "dollar basis stated",
                  "Say whether your £ impact is on incurred or paid, and why - that's the brief's ambiguity.")
    return rep.summary()
