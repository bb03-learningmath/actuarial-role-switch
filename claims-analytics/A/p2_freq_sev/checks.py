"""Checks for claims-analytics/A problem 2 (run via: python check.py claims A 2)."""
from pathlib import Path

import pandas as pd

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module, xlsx_has_pivot

SEG_KEYS = {"age": "age_band", "terr": "territory", "vg": "vehicle_group", "chan": "notification_channel"}


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p2_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    xlsx = pdir / "solutions" / "freq_sev_solution.xlsx" if solutions else pdir / "starter.xlsx"
    rep = Report(f"claims A 2 - Frequency & severity by segment   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p2_student")
    claims, expo = ref.load()

    rep.section("pandas: freq_sev_by()")
    for basis in ("incurred", "paid"):
        for by in ("age_band", "territory", "vehicle_group"):
            exp = ref.freq_sev_by(claims, expo, by, basis)
            ok, got = call(rep, f"freq_sev_by(by='{by}', basis='{basis}')", mod.freq_sev_by,
                           claims.copy(), expo.copy(), by, basis)
            if not ok:
                break
            try:
                got = got.reindex(exp.index)
                good = all(close(got.at[i, c], exp.at[i, c], rel=1e-6)
                           for i in exp.index for c in exp.columns)
            except Exception as e:  # noqa: BLE001
                good = False
                exp_hint = f"Couldn't compare ({e}). Index = segment values; columns {list(exp.columns)}."
            else:
                exp_hint = ("Frequency = claims / SUM of earned_exposure from the EXPOSURE table (not a count of "
                            "policies). Severity = sum of the basis column / claim count, nil claims included. "
                            "Check the basis argument is actually used.")
            rep.check(good, f"freq_sev_by(by='{by}', basis='{basis}') matches", "" if good else exp_hint)
            if not ok:
                break
    ok, got = call(rep, "freq_sev_by(by='notification_channel')", mod.freq_sev_by,
                   claims.copy(), expo.copy(), "notification_channel", "incurred")
    if ok:
        good = got["frequency"].isna().all() and got["exposure"].isna().all()
        rep.check(good, "channel: exposure & frequency left blank (NaN)",
                  "Channel is a CLAIM attribute - policies have no channel, so there is no exposure to divide "
                  "by. A 'frequency by channel' would be invented. Return NaN for exposure and frequency.")
        exp = ref.freq_sev_by(claims, expo, "notification_channel", "incurred")
        got = got.reindex(exp.index)
        rep.check(all(close(got.at[i, "severity"], exp.at[i, "severity"], rel=1e-6) for i in exp.index),
                  "channel: severity matches", "Severity by channel is still valid - incurred / claims.")
    ok, t = call(rep, "totals()", mod.totals, claims.copy(), expo.copy(), "incurred")
    if ok:
        et = ref.totals(claims, expo, "incurred")
        rep.check(all(close(t.get(k), et[k], rel=1e-6) for k in et), "totals() matches",
                  f"Expected keys {list(et)}. Frequency = all claims / all earned exposure.")

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p2 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)
    basis = nc.get("sev_basis")
    basis = str(basis).strip().lower() if basis else ""
    if not rep.check(basis in ("incurred", "paid"), f"sev_basis = '{basis}'",
                     "Type incurred or paid in the yellow sev_basis cell (Answers!B2) - the brief's ambiguity."):
        basis = "incurred"
    for key, by in SEG_KEYS.items():
        exp = ref.freq_sev_by(claims, expo, by, basis)
        cnt = nc.get(f"{key}_count", as_list=True)
        sev = nc.get(f"{key}_sev", as_list=True)
        if cnt is None or sev is None:
            rep.check(False, f"{by}: named ranges present", f"Named range {key}_count/{key}_sev missing - "
                                                            "don't delete rows on Answers.")
            continue
        rep.check(all(close(a, b, rel=1e-6) for a, b in zip(cnt, exp["claim_count"])), f"{by}: claim counts",
                  UNCACHED_HINT if f"{key}_count" in nc.uncached else
                  f"Expected {exp['claim_count'].tolist()}, got {cnt}. Pivot 'Count of claim_id' by {by}.")
        rep.check(all(close(a, b, rel=0.001) for a, b in zip(sev, exp["severity"])),
                  f"{by}: severity on {basis}",
                  UNCACHED_HINT if f"{key}_sev" in nc.uncached else
                  f"Severity = SUM of {basis} / claims for each segment. Does your formula switch on sev_basis?")
        if key == "chan":
            fq = nc.get("chan_freq", as_list=True)
            rep.check(not any(_num(v) and v != 0 for v in fq), "channel: no invented frequency",
                      "Leave channel frequency blank or 'n/a' - there's no exposure by channel. Say why in your "
                      "assumption.")
        else:
            fq = nc.get(f"{key}_freq", as_list=True)
            rep.check(all(close(a, b, rel=0.001) for a, b in zip(fq, exp["frequency"])), f"{by}: frequency",
                      UNCACHED_HINT if f"{key}_freq" in nc.uncached else
                      "Frequency = claims / SUMIFS of earned_exposure on the Exposure sheet for the same segment. "
                      "Dividing by a COUNT of policies understates exposure for part-year policies.")
    et = ref.totals(claims, expo, basis)
    rep.check(close(nc.get("tot_count"), et["count"]) and close(nc.get("tot_freq"), et["frequency"], rel=0.001)
              and close(nc.get("tot_sev"), et["severity"], rel=0.001), "totals: count, frequency, severity",
              "Whole-book totals - should equal the sum of any one segment table.")
    pdc, pda = nc.get("pd_count"), nc.get("pd_amount")
    rep.check(close(pdc, et["count"]) and close(pda, et["amount"], rel=1e-6),
              "pandas totals pasted (count and £ on your basis)",
              "Paste the VALUES from your totals() output (count and amount) into the two pandas cells.")
    dc, da = nc.get("tie_count_diff"), nc.get("tie_amount_diff")
    rep.check(_num(dc) and _num(da) and abs(dc) < 0.5 and abs(da) < 1,
              f"tie-out differences are zero (claims {dc}, £ {da})",
              "Tie-out cells should be formulas: Excel total - pandas total. Non-zero means a filter, a missed "
              "row, or a different basis between the two sides.")
    a = nc.get("assumption")
    rep.check(isinstance(a, str) and len(a) > 30 and any(w in a.lower() for w in ("incurred", "paid")),
              "assumption written (mentions your basis)", "One or two sentences: which basis, and why.")
    if solutions:
        rep.info("PivotTable check skipped for the model answer (built by code with COUNTIFS/SUMIFS).")
    else:
        rep.check(xlsx_has_pivot(xlsx), "workbook contains PivotTables",
                  "The brief asks for PivotTables: Insert > PivotTable on the Claims and Exposure sheets.")
    return rep.summary()
