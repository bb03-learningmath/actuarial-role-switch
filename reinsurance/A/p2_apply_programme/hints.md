# Problem 2: hints

## Hint 1: order and units
- Read `programme_2026.md`: "the QS **inures** to the benefit of the XoL". The QS comes off first, and the XoL
  retention and limit apply to what Corvane keeps (80%).
- `2m xs 1m` means the layer pays the part of a loss between 1m and 3m: nothing below 1m, at most 2m.
- Claim or occurrence? An occurrence here is the same `policy_id` and the same `loss_date`. Is there evidence in
  the files of how the market treats Corvane's losses? Look at the broker's listing: what is one row?
- The checker reads your green cell and grades you on that basis. Either can pass; the reasoning is what Daniel reviews.

## Hint 2: method
Excel (Sample sheet):
1. QS ceded = gross × QS_Share. Net of QS = gross - QS ceded.
2. If OCCURRENCE: build a key (policy & date), get the occurrence gross with SUMIFS over the key, and layer the
   **occurrence** net of QS. Then give each claim its share: claim net / occurrence net.
   If CLAIM: layer each claim's own net of QS, with share = 1.
3. Layer = MIN(limit, MAX(0, base - retention)) × share. Use the named cells `L1_Ret`, `L1_Lim`, and so on.
4. Net retained = net of QS - L1 - L2. Check column = gross - QS - L1 - L2 - net, which must be 0 on every row.

Python: you have not used two of these tools yet.
- **`.clip`**: `(x - retention).clip(lower=0, upper=limit)` is the vectorised MIN/MAX. It works on a whole column at once.
- **`groupby(...).transform("sum")`**: unlike `.sum()`, which gives one row per group, `transform` returns a
  Series **as long as the original**, with each row holding its group's total. It is the pandas version of a SUMIFS column.
  ```python
  df = pd.DataFrame({"occ": ["a", "a", "b"], "x": [1, 2, 5]})
  df.groupby("occ")["x"].transform("sum")   # -> 3, 3, 5
  ```

## Hint 3: nearly the formulas
```
F2 =B2&"|"&TEXT(D2,"yyyy-mm-dd")           G2 =SUMIFS($E$2:$E$26,$F$2:$F$26,F2)
J2 =IF(P2_Basis="OCCURRENCE", G2*(1-QS_Share), I2)
K2 =IF(P2_Basis="OCCURRENCE", IF(J2>0, I2/J2, 0), 1)
L2 =MIN(L1_Lim, MAX(0, J2-L1_Ret))*K2
```
```python
df["net_of_qs"] = df["gross"] * (1 - QS_SHARE)
occ_net = df.groupby([claims["policy_id"], claims["loss_date"]])["net_of_qs"].transform("sum")
share = df["net_of_qs"] / occ_net     # watch out for occurrences that total 0 (nil claims)
df["l1_ceded"] = layer(occ_net, 1_000_000, 2_000_000) * share
```
