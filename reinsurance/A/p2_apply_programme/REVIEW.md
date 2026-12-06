# Problem 2: what the reviewer looks for

1. **QS inures.** Layers applied to gross rather than the 80% net is a Blocker. The checker detects it, so make sure
   they understand *why* (the reinsurer's retention is on Corvane's net account).
2. **Stated basis is followed.** A green cell saying OCCURRENCE with per-claim formulas underneath is a Major
   (the checker flags it). Is the allocation back to claims pro-rata to net, and do recoveries per occurrence still
   equal the layer on the occurrence?
3. **Named inputs, not hard-coding.** Any `1000000` or `0.8` typed into a formula is a Major: the broker will move
   the structure in problem 5. Absolute references (`$`) on SUMIFS ranges.
4. **Tie-out at row level**, not just totals. A total can tie while two rows are wrong in opposite directions.
5. **Test rows.** TEST-1 sits exactly at the retention (no recovery). TEST-3 exhausts both layers: Corvane keeps
   £3m of a £12.5m loss, £2m of it **above the programme**. A strong reply flags the exposure above £8m net
   (UK bodily injury is unlimited) as a [Stretch] point.
6. **Python.** It must be vectorised (no `iterrows` over 28k claims; that's a Minor, unless it's slow and wrong).
   Watch for nil occurrences causing divide-by-zero NaNs in the share. `tie_out` returns the max absolute difference,
   not the sum of differences (signed errors cancel).
7. **Basis effect.** On all claims, occurrence vs claim changes Layer 1 by about £0.65m over 7 years (the claim basis is about 18% lower).
   Did they quantify it? Did they say *why*: claimants of one accident below £1m each but above it together?
8. Context a manager would add: these are incurred recoveries including case reserves, not cash, and no AAL is
   applied yet (problem 3).
