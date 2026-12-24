"""Checks for claims-analytics/A problem 5 (run via: python check.py claims A 5)."""
import datetime as dt
import re
from pathlib import Path

import openpyxl

from checklib import UNCACHED_HINT, NamedCells, Report, close, load_module, xlsx_has_chart

KPI_HINTS = {
    "kpi_claims": "COUNTIFS on the report_month (or accident_month) column = sel_month, switched by month_basis.",
    "kpi_claims_prev_year": "Same count for the month 12 months earlier: TEXT(EDATE(DATEVALUE(sel_month&\"-01\"),-12),\"yyyy-mm\").",
    "kpi_incurred": "SUMIFS of incurred on the same month/basis condition.",
    "kpi_avg_cost": "Incurred / claims for the month (nil claims included).",
    "kpi_frequency": "Claims / that month's earned exposure (Exposure sheet). Exposure is already in policy-years, "
                     "so this is an annualised frequency - no x12.",
    "kpi_large": "SUM of large_loss_flag on the month/basis condition.",
    "kpi_tpbi_share": "TPBI claims / all claims in the month.",
    "kpi_settled": "Settlement KPIs use settle_month = sel_month, whatever the basis.",
    "kpi_avg_settle_days": "AVERAGEIFS of settle_days where settle_month = sel_month.",
    "kpi_fraud": "SUM of confirmed_fraud on the month/basis condition.",
}


def _month_text(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y-%m"), True
    return str(v or "").strip(), False


def run(pdir, solutions=False):
    pdir = Path(pdir)
    ref = load_module(pdir / "solutions" / "solution.py", "p5_ref")
    xlsx = pdir / "solutions" / "mi_pack_solution.xlsx" if solutions else pdir / "starter.xlsx"
    brief = pdir / "solutions" / "director_brief.md" if solutions else pdir / "director_brief.md"
    rep = Report(f"claims A 5 - Monthly claims MI pack   [{'SOLUTIONS' if solutions else 'your work'}]")
    claims, expo = ref.load()

    rep.section(f"Dashboard: {xlsx.relative_to(pdir)}")
    if not rep.check(xlsx.exists(), "workbook exists", "Expected starter.xlsx in the p5 folder."):
        return rep.summary()
    nc = NamedCells(xlsx)
    month, was_date = _month_text(nc.get("sel_month"))
    if was_date:
        rep.info("sel_month is stored as a DATE, not text 'YYYY-MM'. Your COUNTIFS against the text month keys "
                 "will return 0 - format the cell as Text and pick from the dropdown.")
    if not rep.check(bool(re.fullmatch(r"20(19|2[0-5])-(0[1-9]|1[0-2])", month)), f"sel_month = '{month}'",
                     "Pick a month 2019-01..2025-12 from the dropdown."):
        return rep.summary()
    basis = str(nc.get("month_basis") or "").strip().lower()
    if not rep.check(basis in ("reporting", "accident"), f"month_basis = '{basis}'",
                     "Choose reporting or accident - the brief's ambiguity. Say why in your director brief."):
        basis = "reporting"
    exp = ref.kpis(claims, expo, month, basis)
    for nm, ev in exp.items():
        v = nc.get(nm)
        rel = 1e-4 if isinstance(ev, float) else 1e-9
        rep.check(close(v, ev, rel=rel, abs_=1e-6), f"{nm} = {v}",
                  UNCACHED_HINT if nm in nc.uncached else KPI_HINTS[nm])
    tr = ref.trend(claims, month, basis)
    got_m = [_month_text(x)[0] for x in (nc.get("trend_months", as_list=True) or [])]
    rep.check(got_m == tr["trend_months"], "trend_months = 12 months ending in sel_month",
              UNCACHED_HINT if "trend_months" in nc.uncached else
              "Oldest first, last row = sel_month, as text YYYY-MM. EDATE + TEXT, driven by sel_month.")
    tc = nc.get("trend_claims", as_list=True) or []
    rep.check(len(tc) == 12 and all(close(a, b) for a, b in zip(tc, tr["trend_claims"])), "trend_claims",
              "Same COUNTIFS as kpi_claims, but against each trend month.")
    ta = nc.get("trend_avg_cost", as_list=True) or []
    rep.check(len(ta) == 12 and all(close(a, b, rel=1e-4, abs_=1e-6) for a, b in zip(ta, tr["trend_avg_cost"])),
              "trend_avg_cost", "Incurred / claims per trend month (0 if no claims).")

    # Is it formula-driven? (values typed in would pass once, and break next month)
    wb_f = openpyxl.load_workbook(xlsx)
    formula_driven = []
    for nm in ("kpi_claims", "kpi_incurred", "trend_claims"):
        for sheet, coord in wb_f.defined_names[nm].destinations:
            cells = wb_f[sheet][coord.replace("$", "")]
            cells = [c for row in cells for c in row] if isinstance(cells, tuple) else [cells]
            formula_driven.append(all(str(getattr(c.value, "text", c.value) or "").startswith("=") for c in cells))
    rep.check(all(formula_driven), "KPIs and trend are formulas (next month = one click)",
              "Some KPI/trend cells hold typed values. Replace them with formulas driven by sel_month.")
    rep.check(xlsx_has_chart(xlsx), "dashboard has at least one chart",
              "Insert a chart of the 12-month trend (e.g. claims per month) on the Dashboard.")
    ws = wb_f["Dashboard"]
    fit = bool(ws.sheet_properties.pageSetUpPr and ws.sheet_properties.pageSetUpPr.fitToPage) and \
        (ws.page_setup.fitToHeight in (1, "1"))
    rep.check(fit, "Dashboard set to print on 1 page",
              "Page Layout > Scale to Fit: Width 1 page, Height 1 page (and set a print area).")

    rep.section(f"Director brief: {brief.relative_to(pdir)}")
    if not rep.check(brief.exists(), "director_brief.md exists",
                     "Write director_brief.md in the p5 folder (see rubric.md)."):
        return rep.summary()
    text = brief.read_text(encoding="utf-8", errors="replace")
    words = len(re.findall(r"\b\w[\w'’£%.,-]*\b", text))
    rep.check(words <= 450, f"length: {words} words (limit 450)", "Daniel reads this on his phone - cut it.")
    actions = re.findall(r"^\s*(?:#+\s*)?(?:\*\*)?(?:1|2|3)[.)]", text, flags=re.M)
    rep.check(len(actions) >= 3, "three numbered actions", "Number the three actions 1. 2. 3.")
    rep.check(bool(re.search(r"£\s?\d|\d\s?%|\d+(\.\d+)?x\b|\d+ days", text)), "actions are quantified",
              "Each action should carry a number (£, %, days, x) - 'H07 is slow' doesn't get budget.")
    rep.check(bool(re.search(r"reporting month|accident month|reported in|basis", text, flags=re.I)),
              "month basis stated", "Say which month basis the numbers use - the brief's ambiguity.")
    rep.info("Quality of the brief is graded with rubric.md / 'review claims A 5'.")
    return rep.summary()
