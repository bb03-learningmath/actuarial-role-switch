**From:** Hannah Okafor (Manager, Reinsurance Advisory)
**To:** you
**Date:** Monday 5 January 2026, 08:47
**Subject:** Corvane: as-if large losses for the XoL renewal, by Wed 10:00

Hi,

Happy new year! Straight in, I'm afraid.

Corvane's 2026 XoL incepted on 1 Jan on a held-covered basis, and terms have to be firm by the end of the month.
The broker has sent the lead reinsurer the large-loss listing (all occurrences ≥ £250k, valued at 31 Dec 2025).
The underwriter will price off it, and I don't want us arguing from historical amounts when a 2019 bodily-injury
claim would cost a lot more today. Claims inflation has run at 7–11% a year since 2022.

Can you **bring every loss in the listing up to 2026 cost levels** using the claims inflation index? The index
file has actuals to 2025Q4 and a Base projection for the 2026 quarters. "2026 levels" is my phrase, not a
technical one, so decide what it should mean for this treaty, and tell me which quarter you used and why.

What I need:
1. `starter.xlsx`: as-if columns on the Listing sheet and the named answers filled in.
2. A pandas cross-check in `starter.py` that ties to your Excel total to the pound. Daniel will ask.
3. A short reply in `reply.md`: your assumption, the headline (historical vs as-if total, average uplift,
   how many losses now go through £1m), and one caveat you'd want the reinsurer to hear from us first.

This feeds everything we do on Layer 1 this month, so it needs to be right rather than fast. That said, I need it by
**Wednesday 10:00**: I'm on a call with the broker at 11.

Thanks,
Hannah

---
**Files:** `data/corvane/output/reinsurance/large_loss_listing.csv`, `claims_inflation_index.csv`, `programme_2026.md`

**Skills:** indexing losses to a cost level · quarter keys from dates · INDEX/MATCH or XLOOKUP on named ranges ·
weighted vs simple averages · reporting-threshold effect · pandas `.dt`, `merge(how="left")`, tie-out between tools
