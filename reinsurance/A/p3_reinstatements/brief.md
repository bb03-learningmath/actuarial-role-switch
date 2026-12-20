**From:** Hannah Okafor
**To:** you
**Date:** Monday 12 January 2026, 09:05
**Subject:** FW: Corvane Layer 1: reinstatement terms + broker stress tests. Tue EOD

Hi,

See below from the broker. Martin's finance team were surprised that recovering money from Layer 1 can
*cost* Corvane money (reinstatement premium). They want to understand it before they agree the terms and set up
their accruals.

Can you build the Layer 1 aggregate mechanics in Excel, with a pandas version that does the same thing (Daniel
wants it reusable for other clients):
- replay each accident year 2019–2025 of your as-if listing through the **2026 Layer 1 terms**, treating each year
  as if it were a 2026 treaty year (I've put my version of the as-if listing in the starter so you're not
  dependent on problem 1), and
- run the broker's three **stress scenarios** S1–S3 (also in the starter).

For each period, tell me what the reinsurer pays, what they don't pay because of the **annual aggregate limit**, and the
**reinstatement premium** Corvane pays back. Reinstatement premium is calculated on the deposit premium of £1,350,000.

The slip says "2 reinstatements: 1st @ 100%, 2nd @ 50% additional premium" and that's all it says. Whether that's
pro rata to amount only, or to amount **and time**, makes a real difference for a loss in December. Pick one,
state it, and tell me in your reply how much the other reading would change the answer for S3.

Reply in `reply.md`: your basis, the numbers for S1–S3, and two or three lines Martin's team could read without a
reinsurance background, explaining why a recovery triggers a payment. **Tuesday end of day**, please.

Hannah

> **From:** broker, Monday 12 Jan 08:31
> Stress tests for the Layer 1 discussion (as-if gross, 2026 money): S1 two full losses; S2 four losses including
> one after the aggregate is exhausted; S3 a single full loss on 1 December. Happy to walk through.

---
**Skills:** reinstatements and the AAL · cumulative bands · reinstatement premium pro rata to amount (and time) ·
SUMIFS over an expanding range (a running total by group) · pandas `groupby().cumsum()` · explaining mechanics to non-specialists
