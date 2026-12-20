# P3 rubric: build quality and the book assumption

The checker covers the numbers. A reviewer scores how the rater is **built**, because IT will copy it.

### Build (0-4)
| Points | Looks for |
|---|---|
| 1 | One lookup formula per factor, filled down. Approximate match for banded factors. Ranges anchored to that factor's rows only. |
| 1 | `New_Base` is the closed form, or Goal Seek **with** a note that it needs re-running. Rebalance check = 0. |
| 1 | No typed numbers in Outputs or Rater. `Current_Base` linked. Relativities live in one place (NewPlan) and are never retyped. |
| 1 | Tie-out is a pasted Python value, difference 0.00, with the test policy's six relativities visible on Rater. |

### `Assumption_Book` (0-2)
| 2 | Choice with a reason tied to **who renews**, plus the size of the effect on target premium (about 7%) and on the base rate (tiny). |
|---|---|
| 1 | Choice with a reason, no sense of size. |
| 0 | Blank. |

**Reviewer extras.** Would the rater survive a new relativity table being pasted in? What happens to a 90-year-old, or 40,000 miles? (Is there a top band? Does the lookup fail loudly?) Do they know the test policy's +80% and what it means for week 5? Do they know why the GLM intercept isn't the base rate (trend, year controls, the cap load, the target)?
