# Problem 5: hints

## Hint 1: what the board is really choosing
Each option is priced at the technical rate, so the reinsurer expects to make the same margin on all three.
Corvane's *expected* result therefore changes very little with the retention. The real difference is
**certainty**: paying a known premium to avoid an uncertain bad year.

Before calculating, sketch the stack: Layer 1 sits on top of the retention, and Layer 2 starts at £3m. If you keep
the limit at £2m and move the retention to £750k or £1.5m, where does Layer 1 end, and does it still meet Layer 2?

## Hint 2: method
1. Options sheet: limit per option from LayerBasis (FIXED_TOP: 3m - retention; FIXED_LIMIT: 2m). AAL = limit × 3.
2. Losses: MIN/MAX layer per option, pointing at the Options cells (one formula filled across). Plus the existing Layer 2.
3. Years: SUMIFS by year per option, then developed and capped (as in problem 4). Retained = total net large losses
   - MIN(option layer, AAL) - Layer 2 (capped), as-if and undeveloped. This is "how bad could a year be".
4. Options: BC rate → expected recoveries → technical premium (same loadings) →
   net premium = GNPI - Layer 1 premium; net losses = GNPI × 68% - recoveries; net LR = net losses / net premium.
5. Then write. Lead with the recommendation, then the table, then what it means.

**Writing for a board.** Write "the reinsurer pays the part of any one claim between £1m and £3m", not "2m xs 1m".
Round: £1.4m, not £1,436,354. Net loss ratios differ in the first decimal place, so show one decimal and *say*
that they barely move. That is the finding.

## Hint 3: the story in the numbers
Compare each option with today's £1m on two lines: **extra (or saved) net cost per year** (premium minus expected
recoveries) and **change in the worst-year retained cost**. Retaining £1.5m saves roughly £0.2m a year net but adds
roughly £1m to a bad year. Is that a good trade for a company of Corvane's size (GNPI about £36m)? That is the board's
call; your page frames it.

**Optional stretch: Goal Seek** (Data > What-If Analysis > Goal Seek). For example: "what retention makes the Layer 1
premium exactly £1.0m?" Use a fourth, scratch option column. Set cell = its premium, To value = 1000000,
By changing = its retention. Goal Seek iterates one input until an output hits a target, a one-off solve rather than
a live formula. Not checked; mention the result in the caveats if you like.
