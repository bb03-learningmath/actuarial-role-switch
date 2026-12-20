# Problem 3: hints

## Hint 1: what a reinstatement is
Layer 1 gives £2m of cover. After a £2m loss the cover is used up, and a reinstatement **restores** it, for a price.
With 2 reinstatements the reinsurer pays at most the original limit plus two reinstated limits:
**AAL = 2m × (1 + 2) = 6m** a year. After that, nothing more is paid.

The premium for restoring cover is charged on the amount restored: the 1st £2m of recoveries is restored at 100%
of the premium (pro rata to the amount), and the 2nd £2m at 50%. Recoveries beyond the 2nd £2m are not restored,
because nothing is left to restore, so they carry no reinstatement premium even though they are still paid (up to
the AAL).

Everything depends on the **running total of layer losses within the year**, so the order of losses matters.

## Hint 2: method, one column at a time
1. `net_of_qs`, then `layer_loss` = MIN(L_Lim, MAX(0, net - L_Ret)).
2. `cum_before` = layer losses on **earlier rows of the same period**. `cum_after` = cum_before + layer_loss.
3. `recovered` = MIN(cum_after, AAL) - MIN(cum_before, AAL). Check that S2's last loss recovers only £1m.
4. Band 1 (1st reinstatement) is the part of this loss's cumulative interval [cum_before, cum_after] that falls in
   [0, 2m]. Band 2 is the part in [2m, 4m].
5. `rip` = (R1_Rate × band1 + R2_Rate × band2) / L_Lim × Deposit × time_factor, where the time factor is 1 for
   AMOUNT, and days left in the loss's year / 365 for AMOUNT_TIME.

**Excel primer: running total by group.** `=SUMIFS($F$1:F1, $A$1:A1, A2)` in row 2 sums column F for rows *above*
the current one with the same period. Fill it down: the `$` anchors the top while the bottom grows.

**pandas primer: `groupby().cumsum()`.** It works like the SUMIFS trick, but includes the current row:
```python
df = pd.DataFrame({"period": ["A", "A", "B"], "x": [1, 2, 5]})
df.groupby("period")["x"].cumsum()     # -> 1, 3, 5   (restarts at B)
```
so `cum_before = cum_after - layer_loss`.

## Hint 3: nearly the formulas
```
G2 =SUMIFS($F$1:F1,$A$1:A1,A2)        H2 =G2+F2
I2 =MIN(H2,P3_AAL)-MIN(G2,P3_AAL)
J2 =MAX(0, MIN(H2, L_Lim) - MAX(G2, 0))            band 1
K2 =MAX(0, MIN(H2, 2*L_Lim) - MAX(G2, L_Lim))      band 2
L2 =IF(RIP_Basis="AMOUNT_TIME", (DATE(YEAR(C2)+1,1,1)-C2)/365, 1)
```
```python
df["cum_after"] = df.groupby("period")["layer_loss"].cumsum()
band = (np.minimum(df["cum_after"], j * limit) - np.maximum(df["cum_before"], (j - 1) * limit)).clip(lower=0)
```
