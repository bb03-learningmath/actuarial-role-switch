**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Cc:** Ruth Calloway (CRO, Larkspur)
**Date:** Mon 16 Mar 2026, 09:30
**Subject:** Larkspur ORSA part 3: putting the risks together

We now have three stand-alone 1-in-200 figures (official versions in `starter.xlsx`):
- reserve risk: £3.12m (capital A, Base tail)
- premium risk: £2.16m (P1, over expected claims)
- cat risk: £1.30m (P2, AEP over the AAL)

They won't all go wrong at once, so the total is less than £6.6m. How much less depends on the **correlations**. I've put our proposal in `data/capital_correlation_proposal.csv`, each with a one-line rationale. I want two independent aggregations:

1. **Variance-covariance in Excel**: the standard-formula approach, √(c′Rc). Build it with `MMULT` so it can be audited in the cell.
2. **Gaussian copula in Python**: the internal-model approach, run on the official stand-alone simulations in `official_marginals.csv`. **Seed 2026, 20,000 joint simulations.**

Report the **diversification benefit** from each, and the 1-in-10 combined loss from the copula (we'll need it for the appetite in P4–P5). Then write Ruth a short paragraph on **why the two answers differ**. She *will* ask, and "it's a different method" isn't an answer.

One more thing. Ruth wants a **total SCR** for the dashboard, so the £0.4m for market, counterparty and operational risk (`other_risks_capital` in the plan file) has to go in somewhere. We haven't modelled those risks. Decide how they enter, and write down why.

By **Friday 20 Mar, 17:00**.

Sam

---

### Deliverables
- `starter.py`: `load_correlation`, `var_covar`, `gaussian_copula`, `summarise_joint`. Running it writes `joint_sims.csv`
- `starter.xlsx`: `VarCovar` (formulas), `Copula` (pasted results + formulas), `SCR` (total, assumption, explanation)
- `python check.py capital B 3` clean

### Skills you'll pick up
- Variance-covariance aggregation and when it is exact
- Gaussian copula: Cholesky, normal CDF, inverse empirical CDF *(new)*
- Matrix operations in numpy (`@`, `np.linalg.cholesky`) and `scipy.stats.norm` *(new)*
- `MMULT` and array formulas in Excel *(new)*
- Diversification benefit, and explaining a model difference to a non-specialist
