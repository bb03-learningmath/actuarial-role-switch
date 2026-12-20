"""Checks for claims-analytics/A problem 4 (run via: python check.py claims A 4)."""
from pathlib import Path

from checklib import UNCACHED_HINT, NamedCells, Report, call, close, load_module, xlsx_has_chart

COLS = ["n_claims", "n_closed", "mean_report_delay", "median_report_delay", "median_settle_days",
        "p90_settle_days", "reopen_rate", "open_share"]


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p4_ref")
    src = pdir / "solutions" / "solution.py" if solutions else pdir / "starter.py"
    base = pdir / "solutions" if solutions else pdir
    xlsx = base / ("lifecycle_solution.xlsx" if solutions else "starter.xlsx")
    rep = Report(f"claims A 4 - Claim lifecycle   [{'SOLUTIONS' if solutions else 'your work'}]")
    mod = load_module(src, "p4_student")
    claims = ref.load()

    rep.section("pandas")
    for by in ("handler_id", "garage_id"):
        ok, t = call(rep, f"lifecycle_by('{by}')", mod.lifecycle_by, claims.copy(), by, 50)
        if not ok:
            continue
        e = ref.lifecycle_by(claims, by, 50)
        missing = [c for c in COLS + ["reliable"] if c not in t.columns]
        if missing:
            rep.check(False, f"lifecycle_by('{by}') columns", f"Missing columns: {missing}")
            continue
        t = t.reindex(e.index)
        wrong = [c for c in COLS if not all(close(t.at[i, c], e.at[i, c], rel=1e-6, abs_=1e-9) for i in e.index)]
        hints = {
            "median_settle_days": "settle_days is blank for open claims - median() skips NaN; don't fill with 0.",
            "reopen_rate": "Denominator = CLOSED claims (an open claim can't have been reopened yet).",
            "open_share": "open_share = 1 - n_closed / n_claims.",
            "p90_settle_days": "Use .quantile(0.9) on settle_days.",
        }
        rep.check(not wrong, f"lifecycle_by('{by}') values",
                  "Wrong: " + ", ".join(wrong) + "\n" + "\n".join(hints[c] for c in wrong if c in hints))
        rep.check((t["reliable"] == e["reliable"]).all(), f"lifecycle_by('{by}') reliable flag uses min_claims",
                  "reliable = n_claims >= min_claims (the function argument, not a hard-coded number).")

    ok, h = call(rep, "rank_handlers", mod.rank_handlers, claims.copy(), 50)
    if ok:
        eh = ref.rank_handlers(claims, 50)
        hint = "Expected OD handlers only, reliable, sorted slowest first."
        if any(x in list(h.index) for x in ("H10", "H11", "H12")):
            hint = ("H10-H12 are the injury (TPBI) team - their claims take ~7x longer by nature. Ranking them "
                    "against motor OD handlers isn't like-for-like: filter to line == 'OD'.")
        elif "UNKNOWN" in list(h.index):
            hint = "Exclude 'UNKNOWN' - it's a data gap, not a person."
        rep.check(list(h.index) == list(eh.index), f"rank_handlers order: {list(h.index)[:3]}...", hint)
    ok, g = call(rep, "rank_garages", mod.rank_garages, claims.copy(), 50)
    if ok:
        eg = ref.rank_garages(claims, 50)
        rep.check(list(g.index[:5]) == list(eg.index[:5]), f"rank_garages top 5: {list(g.index[:5])}",
                  "OD claims only, reliable, 'UNKNOWN' excluded, sorted by reopen_rate descending.")

    rep.section("Chart")
    png = base / "lifecycle_chart.png"
    has_png = png.exists() and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    has_xl = xlsx.exists() and xlsx_has_chart(xlsx)
    rep.check(has_png or has_xl, "one chart saved (lifecycle_chart.png or an Excel chart)",
              "Run starter.py to save lifecycle_chart.png (make_chart), or insert a chart in starter.xlsx.")

    rep.section(f"Excel: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p4 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)
    mv = nc.get("min_volume")
    if not rep.check(isinstance(mv, (int, float)) and mv >= 1, f"min_volume = {mv}",
                     "State the minimum claims before you rank a handler/garage (brief ambiguity)."):
        mv = 30
    mv = int(mv)
    sb = nc.get("settle_basis")
    rep.check(isinstance(sb, str) and len(sb) > 25 and "open" in sb.lower(),
              "settle_basis explains the treatment of open claims",
              "One sentence: are open claims in or out of time-to-settle, and what do you show instead?")
    hl = ref.headline(claims, mv)
    for nm, rel in [("median_settle_od", 1e-6), ("median_settle_tpbi", 1e-6), ("reopen_rate_overall", 1e-4),
                    ("slowest_handler_median", 1e-6), ("highest_reopen_garage_rate", 1e-4)]:
        v = nc.get(nm)
        hint = UNCACHED_HINT if nm in nc.uncached else {
            "median_settle_od": "Median of settle_days for OD claims, blanks excluded. If you used MEDIAN(IF()), "
                                "exclude blanks in the condition - IF returns 0 for an empty cell.",
            "median_settle_tpbi": "Same as OD but line = TPBI.",
            "reopen_rate_overall": "Reopened / CLOSED claims (not / all claims).",
            "slowest_handler_median": "Median settle days for your slowest handler, OD only.",
            "highest_reopen_garage_rate": "Reopened / closed OD claims for that garage.",
        }[nm]
        rep.check(close(v, hl[nm], rel=rel), f"{nm} = {v}", hint)
    sh = str(nc.get("slowest_handler") or "").strip().upper()
    rep.check(sh == hl["slowest_handler"], f"slowest_handler = {sh}",
              "Injury handlers (H10-H12) aren't comparable with OD handlers - compare like with like."
              if sh in ("H10", "H11", "H12") else
              f"With min_volume {mv}, rank OD handlers with at least that many OD claims by median settle days.")
    gg = str(nc.get("highest_reopen_garage") or "").strip().upper()
    rep.check(gg == hl["highest_reopen_garage"], f"highest_reopen_garage = {gg}",
              f"Among garages with >= {mv} OD claims, which has the highest reopened / closed?")
    ct = str(nc.get("chart_title") or "")
    rep.check(len(ct) > 25 and any(ch.isdigit() for ch in ct),
              "chart title states a finding with a number",
              "Titles like 'Median settlement days by handler' describe the axes. Say what the reader should "
              "conclude, with the number: 'H.. takes 2x as long...'.")
    return rep.summary()
