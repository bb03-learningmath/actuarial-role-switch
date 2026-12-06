# Claims & underwriting analytics track

**Your role:** a claims & underwriting analytics analyst about a year into the job, on a Big Four-style consulting team advising **Harbourline Motor**, a (synthetic) UK private motor insurer.
**People you'll hear from:** Priya Raman (Engagement Manager), Daniel Okafor (Harbourline's Claims Director) and Sam Whitlock (Analytics Manager, who reviews your work).
**Data:** the shared Harbourline data in [`data/`](../data/README.md), plus this track's claims-system extract `data/claims_ops.csv`.

## Setup (Windows 11, once)

```bash
pip install -r requirements.txt
```

Run everything from the **repo root**. For example, to check problem 1:

```bash
python check.py claims A 1
```

Excel files are checked from their **saved** values. After editing in Excel, press Ctrl+S, **close the file**, then run the checker. If a cell has a formula but no saved value, the checker will tell you.

## Variant A: "Claims MI and outliers"

Do the problems in order. Each one builds on the one before, and P5 pulls them all together.

| # | Folder | Problem | You produce | Time |
|---|---|---|---|---|
| 1 | `A/p1_data_quality` | Data quality audit of the claims extract | `starter.py` functions + `issues_log.xlsx` (counts, £ impact, assumptions) | 3–4 h |
| 2 | `A/p2_freq_sev` | Frequency and severity by segment | PivotTables + Answers sheet tied to pandas | 3–4 h |
| 3 | `A/p3_outliers` | Outliers on severity and settlement time | IQR / z-score functions, flagged list with judgements | 3–4 h |
| 4 | `A/p4_lifecycle` | Reporting delay, time to settle, reopens by handler and garage | Lifecycle tables + one story chart | 3–4 h |
| 5 | `A/p5_mi_pack` | Monthly claims MI pack | 1-page Excel dashboard + 3-action brief to the Claims Director | 4–5 h |

**Total: about 16–21 hours.**

Every problem folder has the same layout:

| File | What it's for |
|---|---|
| `brief.md` | The email that sets the task. It has a deadline, the stakes, and **one deliberate ambiguity**: state your assumption about it. Skills are listed at the bottom. |
| `starter.py` / `starter.xlsx` | Your working files. Keep the function names and the yellow named cells. |
| `hints.md` | Three escalating hints. Read one, try again, then read the next. |
| `rubric.md` | How the written and judgement parts are graded. |
| `checks.py` | Used by `python check.py claims A <n>`. You don't need to open it. |
| `REVIEW.md` | Say **"review claims A <n>"** to Claude for a ranked, in-character review from Sam. It reviews your work and doesn't do it for you. |
| `solutions/` | The model answer. Try first. `python check.py claims A <n> --solutions` shows the checker passing on it. |

From P2 onwards you work from the cleaned tables in `A/shared/` (`claims_clean.csv`, `exposure_clean.csv`, `exposure_monthly.csv`), so everyone starts from the same numbers whatever you decided in P1. `A/shared/build_clean.py` shows the cleaning rules, which spoil P1, so open it **after** P1.

## Skills checklist

Tick these off as you go.

**Excel** (you already know SUMIFS/COUNTIFS, lookups, mixed references, PivotTables, cleaning and tie-outs)
- [ ] PivotTables by segment, with Count and Sum and clean field names (P2)
- [ ] Linking answers to pivots or data; formula tie-outs to zero (P2)
- [ ] **Scenario switch:** an `IF` on a named cell that changes the basis of a whole table (P2, P5)
- [ ] COUNTIF on a review log; data validation lists (P3, P5)
- [ ] **New:** `MEDIAN(IF(...))` conditional medians in Microsoft 365 (P4)
- [ ] **New:** text month keys with `EDATE` / `TEXT` / `DATEVALUE` for a rolling 12-month axis (P5)
- [ ] Selector-driven 1-page dashboard: named ranges, print area, Fit to 1 page, two small charts (P5)

**Python / pandas** (you already know loops, functions, read/filter/groupby/merge)
- [ ] Boolean masks that stay aligned to the original index; `duplicated`, `isin`, `.map` lookups (P1)
- [ ] **New:** the `.str` accessor (`strip`, `lower`, `extract`, `zfill`) for code standardisation (P1)
- [ ] `groupby().agg()` with named aggregations; `reindex` to a fixed order (P2)
- [ ] **New:** log transforms (`np.log`, `np.log1p`) for skewed data (P3)
- [ ] **New:** IQR fences and z-scores; `groupby().transform()` to apply rules within groups (P3)
- [ ] Writing into an existing workbook with `ExcelWriter(mode="a")` (P3)
- [ ] Medians and percentiles of durations; handling censored (open) claims (P4)
- [ ] **New:** a matplotlib bar chart with a message title, one highlight and direct labels (P4)

**Actuarial and consulting judgement**
- [ ] Rows vs distinct claims; attaching a £ measure to a data problem (P1)
- [ ] Design vs defect (TPBI has no garage) (P1)
- [ ] Frequency ÷ earned exposure; knowing when a metric can't be computed (P2)
- [ ] Explained vs genuine outliers; spotting patterns across claims (P3)
- [ ] Like-for-like comparison, minimum volumes and fairness before naming people (P4)
- [ ] Reporting vs accident month; leading with actions, each with a number, an owner and a date (P5)

## Maintainers
To rebuild the data, cleaned tables and every workbook, run these in order from the repo root. LibreOffice is needed to cache the solution formulas.

```bash
python data/generate_data.py
```

```bash
python data/generate_claims_ops.py
```

```bash
python claims-analytics/A/shared/build_clean.py
```

```bash
python claims-analytics/A/p1_data_quality/solutions/solution.py
```

```bash
python claims-analytics/A/p4_lifecycle/solutions/solution.py
```

```bash
python claims-analytics/A/_build/build_workbooks.py
```

Then confirm every solution passes:

```bash
for n in 1 2 3 4 5; do python check.py claims A $n --solutions; done
```
