**From:** Hannah Okafor
**To:** you
**Cc:** Daniel Reyes
**Date:** Thursday 8 January 2026, 16:12
**Subject:** Corvane: how would the 2026 programme have split our claims? Fri 17:00

Hi,

Thanks for the as-if listing. Daniel was happy with it.

Next one comes from Martin (CFO). His finance team want to see what the 2026 programme would have done to
**every claim since 2019**: how much the QS takes, how much each XoL layer takes, and what Corvane keeps. They
will reconcile it to their own numbers, so **gross must equal net plus ceded, claim by claim and in total**. If it
doesn't tie, we lose credibility on everything else.

Use **nominal incurred at 31 Dec 2025**: no indexing this time. It's a "what would the structure have done"
exercise, not pricing. Ignore aggregate limits and reinstatements for now. That's next week.

Two things:
- Please do a **small worked sample in Excel** (MIN/MAX layer formulas, so Martin's team can follow it), and
  **all claims in Python**. The sample has the broker's three test rows at the bottom. They check your layer
  boundaries, so don't delete them.
- The XoL is "each and every Loss", and the broker still hasn't sent the wording with the definition of Loss.
  Several of our accidents produce more than one claim (an OD claim plus one or two injured third parties). Decide
  how you are applying the layers, put it in the assumption cell, and in your reply tell me **how much it matters**.

Reply in `reply.md` with your basis, the total split for all claims, and the size of the basis effect.
I need it by **Friday 17:00**.

Hannah

---
**Files:** `data/corvane/output/claims.csv`, `programme_2026.md`, `large_loss_listing.csv`

**Skills:** QS inuring to the XoL · layer notation and MIN/MAX layer formulas · named inputs instead of hard-coding ·
occurrence vs claim basis, SUMIFS on a key, pro-rata allocation · row-level and total tie-outs ·
pandas `.clip`, `groupby().transform("sum")`
