# Problem 4: what the reviewer looks for

1. **Switch is live.** The 2026 index quarters are formulas from `Infl_Rate`, and the as-if uses them. Typed 2026
   index values, or P4_TP_* that are all equal, mean the switch doesn't work: Blocker.
2. **Order of operations.** As-if, then net of QS, then layer per loss, then sum by year, then develop, then cap at the AAL.
   Developing individual ground-up losses *before* the layer is defensible (IBNER), but the starter's LDFs are layer
   factors. Capping before developing is a Major (no effect here, but wrong).
3. **Exposure-weighted burning cost.** SUMPRODUCT total/total, not AVERAGE of yearly rates.
4. **On-levelling direction.** Factor = 2026 level / year level, above 1 for every year here. Inverted is a Blocker.
   [Stretch] Earned premium straddles two rate years (parallelogram method). The starter simplifies; a sharp
   analyst mentions it.
5. **Loadings.** Brokerage and expenses are % of premium, so they divide (1 - b - e). Adding them as % of loss is a Major.
6. **2020 judgement.** The reasoning should be about large losses, not total claims frequency. Including 2020:
   2.83% BC, TP £1.44m. Excluding it: 3.30%, £1.67m. The quote then looks 19% cheap rather than 6%. Did they notice
   that Martin's instinct *raises* the price?
7. **Data comfort.** Six layer losses; AY2023 (one £7.9m loss) is about half of the capped total; AY2020–22 have
   none. Burning cost on this is fragile. Strong answers suggest a cross-check: an exposure rate, or a burning cost
   excluding the largest loss. A Major if they present £1.44m as precise.
8. **Leverage.** Low to High is about 8% on price for a 7-point change in one year's inflation, which is more than
   the ground-up effect (about 5% at 2026Q3). Do they spot that excess layers react more than ground-up?
