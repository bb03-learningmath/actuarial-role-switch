# Pricing track

You are a pricing analyst with about one year's experience on a consulting team advising **Larkspur Motor Insurance** (fictional). The client data is in [`../data`](../data/README.md).

## A: Rate indication

Work the problems in order. Each later problem's inputs are pre-filled with "official" numbers, so a mistake in P2 doesn't sink P4. Do the earlier ones properly anyway: the review comments build on each other.

| # | Folder | What you build | Tools | Time |
|---|---|---|---|---|
| 1 | `01_earned_premium` | CY written / earned exposure / earned premium, UPR, tie-out; pandas cross-check | Excel + pandas | 3–4 h |
| 2 | `02_on_level` | Parallelogram on-level factors, switch for an approved change | Excel | 2–3 h |
| 3 | `03_ultimate_losses` | Ex-cat incurred triangle (pandas), LDF selection, tail, chain-ladder ultimates, loss trend | pandas + Excel | 4–5 h |
| 4 | `04_rate_indication` | Loss-ratio indication with expense/profit loads, Low/Base/High trend switch, client email | Excel + writing | 2–3 h |
| 5 | `05_glm_frequency` | One-way vs Poisson GLM (statsmodels) for age × territory, 3-sentence explanation | Excel + statsmodels | 3–4 h |

About **15–19 hours** in total.

## B: GLM rating plan and rate change

Set in **Jan–Mar 2027**, a year after A. Larkspur wants a new GLM-based rating plan for renewals from **1 July 2027**, carrying the committee's **+6% overall**. Do A first: B assumes A's P5 (the Poisson GLM) and builds on it. As in A, each later problem starts from **official** inputs (`B_glm_rating_plan/official_relativities.csv`, `04_dislocation/book.csv`), so one weak week doesn't sink the next.

New data: the current plan (`rating_plan.csv`), extra rating fields (`policy_features.csv`), and the **AY2026 holdout** (`holdout_*_2026.csv`). See [`../data/README.md`](../data/README.md).

| # | Folder | What you build | Tools | Time |
|---|---|---|---|---|
| 1 | `01_glm_models` | Poisson frequency + Gamma OD severity GLMs; age bands, NCD/mileage groupings; factor selection (incl. gender); large-loss cap; decision log | statsmodels + Excel | 6–8 h |
| 2 | `02_holdout_validation` | Score the 2026 holdout: lift, double lift vs current plan, A/E by factor; charts; conclusion | pandas + **matplotlib** + Excel | 4–5 h |
| 3 | `03_excel_rater` | Excel rater for 6 factors; base rate rebalanced to +6%; test policy tied to Python | Excel (**Goal Seek**, approximate-match lookups, **LET**) + Python | 4–5 h |
| 4 | `04_dislocation` | Premium-change distribution, by age band, capping rule, funding the cap, cap sensitivity; histogram | Excel (**Data Table**, Goal Seek) + numpy | 3–4 h |
| 5 | `05_committee_memo` | One-page committee memo recommending the plan, then **`role-play pricing B 5`** with Larkspur's head of distribution | writing + conversation | 3–4 h |

About **20–26 hours** in total. Check with `python check.py pricing B <n>`, review with **`review pricing B <n>`**. P2 and P4 write PNG charts next to `starter.py`. Commit them with your work.

## Each problem folder (A and B)
| File | What it is |
|---|---|
| `brief.md` | The email that sets the task. It has a deadline, the stakes, and **one deliberate ambiguity**: state your assumption in the cell provided. |
| `starter.xlsx` | Work in this file. Yellow cells are named answer cells (Formulas > Name Manager), blue cells are inputs. Don't rename or delete named cells. |
| `starter.py` | A: P1, P3, P5. B: P1–P4. Fill in the TODO functions; keep their names and arguments. |
| `hints.md` | Three hints, each more explicit than the last. Primers for any new Excel/Python tool are in here. |
| `rubric.md` | How the written parts are judged. |
| `solutions/` | Model answers. Look only after the checker is clean and you've had a review. |

## Workflow
1. Read `brief.md`. Decide your assumption for the ambiguity before you start building.
2. Build in `starter.xlsx` / `starter.py`. **Save the workbook in Excel** (Ctrl+S): the checker reads the values Excel stored at the last save.
3. From the repo root:
   ```bash
   python check.py pricing A 1
   ```
   Fix the FAILs. Each one comes with a specific hint.
4. Ask for a review: type **`review pricing A 1`** to Claude. You'll get 3–5 ranked comments from your manager, in character. It won't do the work for you.
5. Compare with `solutions/`, then commit your work.

To start a problem again: `git checkout -- pricing/A_rate_indication/01_earned_premium/starter.xlsx`. Close Excel first.

## Skills checklist: A

Tick these off as you go.

**Actuarial / pricing**
- [ ] Written vs earned vs unearned premium; the WP = EP + UPR control total (P1)
- [ ] Calendar-year earning from policy dates; partial-year effects at the start of a data extract (P1)
- [ ] Rate level index, average rate level, on-level factor (P2)
- [ ] Parallelogram method for annual policies (P2)
- [ ] Treatment of approved-but-not-effective rate changes (P2)
- [ ] Development triangles: cumulative incurred vs paid, ex-cat (P3)
- [ ] Link ratios, volume-weighted vs simple averages, LDF selection, tail, CDFs (P3)
- [ ] Chain-ladder ultimates and IBNR (P3)
- [ ] Loss trend: exponential fit on pure premium, judgement on distorted years (P3)
- [ ] Trend periods, average accident date, effective-date sensitivity (P4)
- [ ] Loss ratio method: permissible LR, fixed vs variable expenses, ULAE, cat load, profit (P4)
- [ ] One-way relativities and why they double count correlated factors (P5)
- [ ] Poisson frequency GLM with exposure offset; reading relativities (P5)

**Excel**
- [ ] Model layout: Inputs / Calcs / Checks / Outputs, named answer cells (all)
- [ ] Mixed references to fill a grid with one formula (P1, P2)
- [ ] `SUMPRODUCT` with arithmetic inside (P1, P2) *(new)*
- [ ] `SUMIFS` with date and year-range criteria (P1, P5)
- [ ] Nested `IF` for a piecewise function (P2)
- [ ] `INDEX` / `MATCH` for diagonals and lookups (P3, P4)
- [ ] `LN` / `SLOPE` / `EXP` (or `LOGEST`) for exponential trend (P3) *(new)*
- [ ] Data-validation dropdown as a scenario switch; values-only scenario summary (P2, P4)

**Python**
- [ ] `read_csv(parse_dates=...)`, `.dt.days`, `.dt.year`, `.clip()` (P1)
- [ ] `merge`, `pivot_table`, `to_excel` (P3) *(pivot_table new)*
- [ ] `pd.cut`, `map` + `fillna` for counts (P5) *(new)*
- [ ] `statsmodels` formula GLM, `np.log` / `np.exp` (P5) *(new)*

**Consulting**
- [ ] Stating an assumption a manager can disagree with (all)
- [ ] Reconciling Excel against code to the penny (P1)
- [ ] A client email that leads with the number (P4)
- [ ] Explaining a model result to non-statisticians in three sentences (P5)

## Skills checklist: B

**Actuarial / pricing**
- [ ] Banding a continuous factor from one-way plots and GLM confidence intervals (P1)
- [ ] Factor selection: p-values, CIs, AIC / likelihood-ratio tests, and when the evidence isn't enough (P1)
- [ ] Prohibited factors (gender) and proxies; payment frequency as a conduct question (P1, P5)
- [ ] Year controls in a GLM, fitted and then left out of the plan (P1)
- [ ] Severity by peril; Gamma log-link GLM; combining peril severity into one relativity (P1)
- [ ] Large-loss capping and a flat excess load (P1)
- [ ] Out-of-time holdout validation; lift, double lift, A/E by factor; credibility of a holdout (P2)
- [ ] Rebalancing the base rate to a target; why the GLM intercept isn't the base rate (P3)
- [ ] Dislocation analysis: distribution, segments, premium-weighted change (P4)
- [ ] Capping and flooring rules; funding the off-balance (P4)

**Excel**
- [ ] Approximate-match lookups for bands (`XLOOKUP` match mode -1 / `INDEX`+`MATCH` type 1) (P3) *(new)*
- [ ] `LET` for readable rating formulas (P3) *(new)*
- [ ] Goal Seek, and replacing it with algebra where possible (P3, P4) *(new)*
- [ ] Data Table for one-input sensitivity (P4) *(new)*
- [ ] `COUNTIFS` buckets, `MEDIAN`, `FREQUENCY` / dynamic arrays (P4) *(FREQUENCY new)*

**Python**
- [ ] statsmodels Gamma family with `links.Log()`; `res.aic`, LR test with `scipy.stats.chi2` (P1) *(new)*
- [ ] Equal-exposure bucketing with `cumsum` (P2) *(new)*
- [ ] **matplotlib**: `fig, ax`, line charts, twin axes, histograms, `savefig` (P2, P4) *(new)*
- [ ] numpy vectorised maths (`np.clip`) and a bisection solver (P4) *(new)*

**Consulting**
- [ ] A decision log a client analytics head can audit (P1)
- [ ] Declining a client request that is unlawful, in writing (P1)
- [ ] An Excel/Python tie-out as sign-off evidence for an IT build (P3)
- [ ] A one-page committee recommendation (P5)
- [ ] Handling commercial pushback: conceding fair points, holding the line on the rest (P5)
