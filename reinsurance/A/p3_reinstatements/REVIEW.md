# Problem 3: what the reviewer looks for

1. **AAL logic.** Recovered = MIN(cum_after, AAL) - MIN(cum_before, AAL). S2 must show £6m recovered and £1m unrecovered.
   Recovering £7m is a Blocker.
2. **Running total resets per period** (SUMIFS on rows above with the same period, or `groupby().cumsum()`). A
   whole-sheet running total is a Blocker.
3. **Bands and rates.** Band 1 at 100%, band 2 at 50%. Recoveries above 2 × limit carry **no** RIP but are still paid.
   That last part is the most common conceptual miss: check S2-03 and S2-04 show RIP = 0.
4. **Time basis.** If they chose AMOUNT_TIME, is the time factor measured from the loss date to the end of that
   loss's year? For S3 (1 Dec) it should be about 31/365. Did they quantify the other reading as the brief asked?
5. **Deposit vs adjusted premium.** Reinstatement premium here is on the deposit premium, as stated. A strong
   analyst notes that slips often say "on the annual (adjusted) premium", which changes the base. [Stretch]
6. **Python matches Excel** for both time bases. The function takes the reinstatement rates as a list, so it works
   for any number of reinstatements, with no hard-coded 2.
7. **Plain-English explanation** for finance: RIP is the price of restoring cover; it is payable when a recovery is
   made, so the recovery is effectively net of it. History: about £4.6m recovered against about £2.9m RIP. Did they
   notice how much RIP claws back on a working layer? That leads into problem 4.
