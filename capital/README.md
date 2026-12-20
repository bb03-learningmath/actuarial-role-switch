# Capital track

You are a capital / risk modelling analyst with about one year's experience on a consulting team advising **Larkspur Motor Insurance** (fictional). Your manager is **Sam Adeyemi**. The client's CRO is **Ruth Calloway**, and **Kenji Watanabe** runs their reserving team. The client data is in [`../data`](../data/README.md). This track also uses `capital_balance_sheet.csv` and `capital_requirement_definition.csv` from there.

## A: Reserve risk

The task is to take Larkspur's paid reserves from a single best estimate to a distribution, then to a 1-in-200 capital figure, and then to a page a board member can act on.

Work the problems in order. Later problems start from **official** inputs (`A_reserve_risk/paid_triangle_excat.csv`, and the official simulations pre-filled in P4), so a slip early on doesn't sink you later. Do each one properly anyway, because the reviews build on each other. P4's starter contains the official P3 simulations, so finish P3 before you open it.

| # | Folder | What you build | Tools | Time |
|---|---|---|---|---|
| 1 | `01_paid_chain_ladder` | Paid triangle and chain ladder in pandas, reconciled to the client's Excel to the pound; reserve basis | pandas + Excel | 3–4 h |
| 2 | `02_mack` | Mack SE by AY and in total, CVs, two-sentence explanation | numpy + Excel | 3–4 h |
| 3 | `03_bootstrap` | ODP bootstrap (seed 2026, 10,000 sims): mean, 75/95/99.5th percentiles, histogram, "worst case" | numpy + matplotlib | 5–6 h |
| 4 | `04_capital_exhibit` | 99.5th − BE vs own funds, tail switch, sensitivity table, Goal Seek, horizon assumption | Excel | 3–4 h |
| 5 | `05_board_note` | One page for a non-actuarial board member, including what the model leaves out | writing | 2 h |

About **16–20 hours** in total.

### Each problem folder
| File | What it is |
|---|---|
| `brief.md` | The email that sets the task. It has a deadline, the stakes and **one deliberate ambiguity**: state your assumption in the cell provided. |
| `starter.xlsx` | P1–P4. Yellow cells are named answer cells (Formulas > Name Manager), blue cells are inputs. Don't rename or delete named cells. |
| `starter.py` | P1–P3. Fill in the TODO functions and keep their names and arguments, because the checker imports them. |
| `board_note.md` | P5. Replace the comments with your note. |
| `hints.md` | Three hints, each more explicit than the last. Primers for new tools are in here. |
| `rubric.md` | How the written parts are judged. |
| `solutions/` | Model answers. Look only after the checker is clean and you've had a review. |

### Workflow
1. Read `brief.md`. Decide your assumption for the ambiguity before you start building.
2. Write `starter.py` and run it from the problem folder (`python starter.py`). Paste results into `starter.xlsx`. **Save in Excel** (Ctrl+S), because the checker reads the values Excel stored at the last save.
3. From the repo root:
   ```bash
   python check.py capital A 1
   ```
   Fix the FAILs. Each one comes with a specific hint. Simulation results are checked within a tolerance of a large reference run: your random numbers won't match ours draw for draw, but your distribution should.
4. Ask for a review: type **`review capital A 1`** to Claude. You'll get 3–5 ranked comments from Sam, in character. Sam won't do the work for you.
5. Compare with `solutions/`, then commit your work.

To start a problem again: `git checkout -- capital/A_reserve_risk/01_paid_chain_ladder/starter.xlsx`. Close Excel first.

## Skills checklist

Tick these off as you go.

**Actuarial / capital**
- [ ] Paid development triangle, volume-weighted factors, chain ladder with a tail (P1)
- [ ] Total outstanding vs IBNR, and why capital is held against the former (P1)
- [ ] Mack's model: variance parameters, process vs parameter error, extrapolating the last sigma² (P2)
- [ ] Why the total SE exceeds the root sum of squares (shared estimated factors) (P2)
- [ ] ODP bootstrap: fitted values, Pearson residuals, scale parameter, degrees-of-freedom adjustment, gamma process (P3)
- [ ] Sense-checking a simulation against chain ladder and Mack (P3)
- [ ] VaR at 99.5%: capital = 1-in-200 reserve − best estimate (P4)
- [ ] Applying a tail to ultimates; why a deterministic tail moves the BE more than the capital (P4)
- [ ] Own funds moving with the best estimate (P4)
- [ ] One-year vs ultimate view of reserve risk (P4, P5)
- [ ] Model limitations and the direction of each bias (P2, P5)

**Excel**
- [ ] Formula-based reconciliation checks with `SUMPRODUCT(ABS(...))` (P1)
- [ ] Data-validation dropdown driving a whole exhibit (P1, P2, P4)
- [ ] `PERCENTILE.INC` over a named 10,000-row range (P4) *(new)*
- [ ] Side-by-side sensitivity table that ties back to the live switch (P4)
- [ ] **Goal Seek** (P4) *(new)*
- [ ] `LET` (P4, optional) *(new)*

**Python**
- [ ] `merge(validate=...)`, `pivot_table`, `reindex`, `to_clipboard` (P1) *(to_clipboard new)*
- [ ] numpy arrays, boolean masks, `np.nansum`, `np.arange` indexing (P2) *(new)*
- [ ] `np.random.default_rng(seed)`, `rng.choice`, `rng.gamma`: reproducible simulation (P3) *(new)*
- [ ] `np.percentile` = Excel `PERCENTILE.INC` (P3) *(new)*
- [ ] matplotlib histogram with reference lines, saved to PNG (P3) *(new)*

**Consulting**
- [ ] Reproducing a client model exactly before changing anything (P1)
- [ ] Stating an assumption a manager or CRO can disagree with (all)
- [ ] A two-sentence methodology statement (P2)
- [ ] An exhibit a CRO can take into a meeting (P4)
- [ ] A one-page board note: number first, plain words, honest gaps, clear asks (P5)
