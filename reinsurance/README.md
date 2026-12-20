# Reinsurance track

You are a **reinsurance analyst with about one year of experience** on a Big Four-style actuarial
consulting team. Your client is the cedant, **Corvane Motor**, a UK motor insurer. Corvane's 2026 programme
(a 20% quota share plus a per-risk excess of loss in two layers) incepted on 1 January on a held-covered basis.
Terms must be firm by the end of January. Your engagement manager is **Hannah Okafor**. The client CFO is **Martin Ellery**.

Read `data/corvane/output/reinsurance/programme_2026.md` before problem 1 (run `python data/corvane/generate.py` first).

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

---

## Variant B: Simulation pricing and programme design

**Setting.** It's March 2026. Corvane liked January's work and has asked the team to help redesign the programme for
the **1/1/2027 renewal**. The lead reinsurer, **Halden Re**, has quoted two alternative structures
(`data/corvane/output/reinsurance/reinsurer_quote_2027.md`). Same people: Hannah (manager), Daniel (reviewer), Martin (CFO).

Variant B replaces January's seven-year burning cost with a **frequency-severity simulation**. It adds the risk the
current programme doesn't cover at all (catastrophes), and ends with a board recommendation and a live conversation
with a sceptical CFO. Do variant A first: B quotes A's numbers.

| # | Folder | Problem | Tools | Time |
|---|---|---|---|---|
| 1 | `B/p1_severity_fit` | Fit Pareto and lognormal above a threshold; QQ and mean excess plots; choose one | scipy, matplotlib | 3–4 h |
| 2 | `B/p2_layer_simulation` | Monte Carlo for Layer 1: expected loss, std, P(attach); reconcile to A's burning cost | numpy | 3–4 h |
| 3 | `B/p3_cat_xol` | Cat event set: occurrence vs aggregate cover, OEP/AEP and a return-period table | numpy + Excel | 4–5 h |
| 4 | `B/p4_programme_comparison` | Four structures: ceded margin vs volatility, efficient-frontier chart, Excel summary | numpy + matplotlib + Excel | 4–5 h |
| 5 | `B/p5_recommendation` | One-page board memo, then a role-play with the CFO ("reinsurance is too expensive") | writing + conversation | 2–3 h |

Total: roughly 16–21 hours. From problem 2 on, the starter fixes "your manager's version" of the earlier answers, so
a slip doesn't carry forward.

Each folder has the same files as variant A (`brief.md`, `starter.py` and/or `starter.xlsx`, `reply.md` or
`memo.md`, `hints.md`, `rubric.md`, `REVIEW.md`, `solutions/`). Running a starter writes its outputs (plots, CSVs to
paste into Excel) into the problem folder.

```bash
python reinsurance/B/p2_layer_simulation/starter.py
```

```bash
python check.py reinsurance B 2
```

**How simulations are checked.** Deterministic parts (fits, layer arithmetic, a return-period table on a given input,
the event-set OEP in Excel) must match exactly. Your simulation functions are called with the checker's own seed, and
the values you paste into Excel are compared with a 1,000,000-year reference. Each must be within about 4 simulation
standard errors. A correct method passes whatever order you draw your random numbers in. Simulate 100,000 years with
`SEED = 2026` as the starters do, so Daniel can reproduce your numbers.

When the checker passes: **review reinsurance B <n>**. After writing the problem 5 memo, practise the client call:
**role-play reinsurance B 5**. Claude plays Martin, pushes back, concedes only to good arguments, and after about six
exchanges steps out of role to give you feedback.

## Skills checklist (variant B)

**Reinsurance concepts**
- [ ] Threshold selection: reporting-threshold completeness after indexing
- [ ] Single-parameter Pareto and lognormal for large losses; reading a tail fit
- [ ] Frequency on exposure; Poisson; why the latest accident year is immature (reporting delay)
- [ ] Frequency-severity simulation of a layer with QS inuring and an AAL; P(attach), 1-in-100
- [ ] Reconciling a simulation to a burning cost (development, one dominant loss, sampling error, tail choice)
- [ ] Event sets, OEP vs AEP, exceedance probability, return periods
- [ ] Occurrence vs aggregate cat cover; net retained basis vs common account
- [ ] Net result, ceded margin (cost of reinsurance), std vs 1-in-200 shortfall, efficient frontier, dominance
- [ ] Risk appetite; board recommendation; handling "reinsurance is too expensive"

**Python**
- [ ] *New:* `scipy.stats` fit / logpdf / sf / ppf; AIC
- [ ] *New:* matplotlib: QQ plot, mean excess plot, annotated scatter (`savefig`)
- [ ] *New:* `np.random.default_rng(seed)`, Poisson counts, inverse-transform sampling, the `rng.pareto` (Lomax) trap
- [ ] *New:* vectorised simulation with `np.repeat` + `np.bincount`, `np.maximum.at`, `rng.choice(p=...)`
- [ ] Simulation standard error; checking against a closed form
- [ ] *New:* common random numbers across scenarios

**Excel**
- [ ] Running totals and `1 - EXP(-rate)` down a 2,000-row event set
- [ ] Return-period lookup on a sorted curve: COUNTIF + INDEX (or XLOOKUP, match mode 1)
- [ ] Paste Special > Values from Python output (Ctrl+Alt+V, V)
- [ ] Switch-driven columns (`IF(VolMeasure=...)`) and a native scatter chart with labels from cells
