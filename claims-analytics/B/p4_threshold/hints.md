# P4 hints: read one level at a time

## Hint 1: the economics in one line
- One referral costs £400. If it's fraud, the SIU confirms it 85% of the time and saves £5,200. Expected value of a referral with fraud probability h: `h × 0.85 × 5,200 − 400`. That's positive above h ≈ 9%. The **break-even hit rate** is the number Tom should remember. If you count the delay cost, an honest referral also costs £75, so the bar rises.
- The manual rules' hit rate in the file is history (2019–23). Recompute the rules on the 2024–25 claims in the Data sheet, so both options are measured on the same claims.
- Threshold direction: a *lower* threshold refers *more* claims.

## Hint 2: the formulas
- Manual rule, per row, using the named thresholds (so changing a rule on the Rules sheet flows through):
  `=IF(OR(D2>=r1_threshold, E2<=r2_threshold, F2>r3_threshold, AND(C2="OD", G2>r4_threshold)), 1, 0)`
  Double-click the fill handle to copy it down all 1,774 rows.
- Chosen model's score: `=IF(model_choice="GBM", J2, I2)`.
- Referrals: `=COUNTIFS(Data!$L$2:$L$1775, ">="&threshold)`. Add `Data!$H$2:$H$1775, 1` for frauds referred.
- Switch: `delay cost = (referrals − frauds referred) × delay_cost × IF(include_delay_cost="Yes", 1, 0)`.

## Hint 3: the sweep, with a Data Table
**Primer: Data Tables (What-If Analysis).** A Data Table re-runs your whole calculator once for each input value in a list, without copying any formulas.
1. A Data Table reads its formulas from the row directly above the first threshold, which is the header row (row 23). Retype the three labels one row higher, in row 22. Then replace the headers in B23:D23 with `=model_referrals`, `=model_frauds_referred` and `=model_net_savings`. The thresholds stay in A24:A38.
2. Select A23:D38: the reference row, the thresholds and the empty result cells.
3. **Data → What-If Analysis → Data Table**. Leave *Row input cell* blank. Set *Column input cell* to the yellow `threshold` cell (`Calculator!B4`). Click OK.
4. Excel fills the block with `{=TABLE(,B4)}`. Change the model or the switch and the whole sweep updates.
- If Excel is set to *Automatic except for data tables*, press **F9** to recalculate. Save afterwards so the checker can read the values.
- Plain formulas work too: write each row's COUNTIFS against its own threshold in column A. The checker reads only the values.
- The curve is flat near the top. Pick a threshold inside that flat band that fits within the 120-a-year capacity, and say how sure you are. You chose it on the same data you're reporting, so the live result will be a little lower.
