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

### Each problem folder
| File | What it is |
|---|---|
| `brief.md` | The email that sets the task. It has a deadline, the stakes, and **one deliberate ambiguity**: state your assumption in the cell provided. |
| `starter.xlsx` | Work in this file. Yellow cells are named answer cells (Formulas > Name Manager), blue cells are inputs. Don't rename or delete named cells. |
| `starter.py` | P1, P3, P5. Fill in the TODO functions; keep their names and arguments. |
| `hints.md` | Three hints, each more explicit than the last. Primers for any new Excel/Python tool are in here. |
| `rubric.md` | How the written parts are judged. |
| `solutions/` | Model answers. Look only after the checker is clean and you've had a review. |

### Workflow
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

## Skills checklist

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
