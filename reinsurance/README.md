# Reinsurance track

You are a **reinsurance analyst with about one year of experience** on a Big Four-style actuarial
consulting team. Your client is the cedant, **Corvane Motor**, a UK motor insurer. Corvane's 2026 programme
(a 20% quota share plus a per-risk excess of loss in two layers) incepted on 1 January on a held-covered basis.
Terms must be firm by the end of January. Your engagement manager is **Hannah Okafor**. The client CFO is **Martin Ellery**.

Read `data/output/reinsurance/programme_2026.md` before problem 1 (run `python data/generate.py` first).

## Variant A: Treaty mechanics and burning cost

Do the problems in order: each one uses the ideas of the one before. From problem 3 on, each starter gives you
"your manager's version" of the earlier output, so a slip in problem 1 does not carry forward.

| # | Folder | Problem | Tools | Time |
|---|---|---|---|---|
| 1 | `A/p1_as_if_listing` | Index historical large losses to 2026 cost levels | Excel + pandas cross-check | 2–3 h |
| 2 | `A/p2_apply_programme` | Apply the QS and both XoL layers to every claim; gross = net + ceded | Excel sample + pandas on all claims | 3–4 h |
| 3 | `A/p3_reinstatements` | Reinstatements, AAL and reinstatement premium; broker stress tests | Excel + pandas | 3–4 h |
| 4 | `A/p4_burning_cost` | Burning cost technical price for Layer 1, scenario switch for inflation | Excel | 3–4 h |
| 5 | `A/p5_retention_options` | Three retention options and a one-page CFO note | Excel + writing | 3–4 h |

Total: roughly 15–19 hours.

Each problem folder contains:
- `brief.md`: the email that sets the task. It has a deadline, the stakes, and one deliberate ambiguity.
- `starter.xlsx` / `starter.py`: yellow cells and TODO functions are yours; green cells hold your stated assumptions.
- `reply.md` (or `cfo_summary.md`): your short written reply.
- `hints.md`: three escalating hints, plus a primer whenever a new tool is introduced.
- `rubric.md`: how your written work is judged.
- `REVIEW.md`: what the reviewing manager looks for (used by "review reinsurance A <n>").
- `solutions/`: the model answer. Look last.

Check any problem with:

```bash
python check.py reinsurance A 3
```

The checker reads the **saved** values in your workbook, so save in Excel first. It grades you on **the
assumption you state**: there is a defensible answer each way, but you must pick one and say why.

## Skills checklist

Tick these off as you go.

**Reinsurance concepts**
- [ ] As-if / on-levelling losses with a claims inflation index (from the loss date, to a target date)
- [ ] Reporting-threshold effect on an indexed listing
- [ ] Quota share vs excess of loss; "QS inures to the benefit of the XoL"
- [ ] Layer notation (`2m xs 1m`) and the MIN/MAX layer formula
- [ ] Per claim vs per occurrence ("each and every Loss") and pro-rata allocation of recoveries
- [ ] Reinstatements, AAL = limit × (1 + n), reinstatement premium pro rata to amount (and time)
- [ ] Burning cost: as-if losses, on-levelled exposure (GNPI), development (LDFs), AAL cap
- [ ] Technical premium build-up: risk load, brokerage, expenses; rate on GNPI, ROL, payback
- [ ] Leverage of inflation on an excess layer
- [ ] Retention trade-off: cost of reinsurance vs volatility vs net loss ratio, explained to a CFO

**Excel**
- [ ] INDEX/MATCH (or XLOOKUP) on named ranges, quarter keys from dates
- [ ] MIN/MAX layer formulas driven by named inputs (no hard-coded retentions)
- [ ] SUMIFS on an expanding range for running totals by group
- [ ] Scenario switch: data-validation dropdown → INDEX/MATCH → whole model
- [ ] SUMPRODUCT with an include/exclude flag
- [ ] *New:* What-If Data Table (optional, P4) and Goal Seek (optional stretch, P5)

**Python / pandas**
- [ ] `.dt.year` / `.dt.quarter`, `merge(how="left")` and checking for NaN after a merge
- [ ] *New:* vectorised layers with `.clip(lower=, upper=)`
- [ ] *New:* `groupby(...).transform("sum")` (an occurrence total on every claim row)
- [ ] *New:* `groupby(...).cumsum()` (running totals that restart by group)
- [ ] Tie-outs across tools (Excel total = pandas total)
