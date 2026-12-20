# Claims & underwriting analytics track

**Your role:** a claims & underwriting analytics analyst about a year into the job, on a Big Four-style consulting team advising **Harbourline Motor**, a (synthetic) UK private motor insurer.
**People you'll hear from:** Priya Raman (Engagement Manager), Daniel Okafor (Harbourline's Claims Director) and Sam Whitlock (Analytics Manager, who reviews your work). In Variant B you'll also meet Tom Ferris (Harbourline's SIU Manager) and Ruth Achterberg (Head of Compliance).
**Data:** the shared Harbourline data in [`data/`](../data/harbourline/README.md), plus this track's claims-system extract `data/harbourline/claims_ops.csv` and, for Variant B, the fraud-referral add-on files.

## Setup (Windows 11, once)

```bash
pip install -r requirements.txt
```

Variant B also needs scikit-learn, which is in `requirements.txt`.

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

## Skills checklist (Variant A)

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

## Variant B: "Fraud referral model"

Do Variant A first. Variant B starts from A's cleaned claims, and the garages and handler you met in A come back here.

Harbourline's counter-fraud team (the SIU, three investigators) works from four manual referral rules. Most of what those rules send is honest. Your job is to build a model that picks the claims worth investigating on the day they're reported, and to show whether it beats the rules in pounds and in workload. Then you defend it to the Claims Director and to Compliance.

| # | Folder | Problem | You produce | Time |
|---|---|---|---|---|
| 1 | `B/p1_features` | Claim-level features as known on the report date | `starter.py` functions + a FeatureLog that gives a decision and reason for every column (leakage, fairness) | 3–4 h |
| 2 | `B/p2_logistic` | Logistic regression baseline, out-of-time split | Confusion matrix, precision/recall, AUC; why accuracy misleads | 3 h |
| 3 | `B/p3_boosting` | Gradient boosting vs the baseline | Lift table, top-decile capture, importance chart, recommendation | 3–4 h |
| 4 | `B/p4_threshold` | Referral threshold calculator (Excel) | Model vs manual rules: referrals, cost, fraud caught, net savings, threshold sweep | 3–4 h |
| 5 | `B/p5_memo` | Recommendation memo + steering-group role-play | 1-page `memo.md` with a monitoring plan and fairness/explainability | 3 h + role-play |

**Total: about 15–18 hours.**

The folders are laid out as in Variant A. P5 adds a role-play: say **"role-play claims B 5"**, and Claude plays the Claims Director and the Head of Compliance in turn. They push back on your memo, concede only to good arguments, and after about six exchanges Claude steps out of role and gives you feedback.

From P2 onwards you work from `B/shared/features.csv`, the house version of P1, so everyone quotes the same numbers. P4 uses `B/shared/test_scores.csv`. `B/shared/build_features.py` and `build_scores.py` show how these were made. They spoil P1–P3, so open them only after you've done those problems.

The checker uses fixed seeds. Model metrics are checked against the reference within a tolerance (AUC within ±0.01), so use the settings given in each starter.

### Skills checklist (Variant B)

**Python** (you already know pandas, and IQR and z-scores from A)
- [ ] Defining a modelling population; "not known yet" is not the same as "negative" (P1)
- [ ] **New:** spotting **leakage**, and building count features without looking ahead (P1)
- [ ] **New:** scikit-learn `fit` / `predict_proba`, `Pipeline` with `StandardScaler` (P2)
- [ ] **New:** confusion matrix, precision, recall, ROC/AUC; the accuracy trap at a 2–3% base rate (P2)
- [ ] **New:** `GradientBoostingClassifier`; lift/gains tables and top-decile capture (P3)
- [ ] **New:** permutation importance vs built-in importance; an importance chart with a message title (P3)

**Excel** (you already know COUNTIFS, named cells, scenario switches)
- [ ] Business rules rebuilt as one `OR(...)` formula per row, with named thresholds (P4)
- [ ] A model selector, a threshold cell and a cost switch driving a whole calculator (P4)
- [ ] **New:** a **Data Table** (What-If Analysis) for a threshold sweep (P4)

**Actuarial and consulting judgement**
- [ ] Fairness: protected characteristics, proxies, and why removing them doesn't settle it (P1, P5)
- [ ] Honest comparison: same claims, same economics, uncertainty stated once (P3, P4)
- [ ] Break-even hit rate and SIU capacity as the real constraints on a threshold (P4)
- [ ] A monitoring plan that copes with labels only arriving for referred claims (P5)
- [ ] Explaining a model-assisted decision to a director, a compliance officer and a customer (P5)

## Maintainers
To rebuild the data, cleaned tables and every workbook, run these in order from the repo root. LibreOffice is needed to cache the solution formulas.

```bash
python data/harbourline/generate_data.py
```

```bash
python data/harbourline/generate_claims_ops.py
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

For Variant B (after the steps above; needs scikit-learn and LibreOffice):

```bash
python data/harbourline/generate_fraud_referral.py
```

```bash
python claims-analytics/B/shared/build_features.py
```

```bash
python claims-analytics/B/shared/build_scores.py
```

```bash
python claims-analytics/B/p3_boosting/solutions/solution.py
```

```bash
python claims-analytics/B/_build/build_workbooks.py
```

Add `--starters` to the last command only if you mean to overwrite the starter workbooks. Then:

```bash
for n in 1 2 3 4 5; do python check.py claims B $n --solutions; done
```
