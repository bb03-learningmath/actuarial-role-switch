**From:** Hannah Okafor (Manager, Reinsurance Advisory)
**To:** you
**Cc:** Daniel Reyes
**Date:** Monday 9 March 2026, 08:52
**Subject:** Corvane 2027 programme design: severity curve first, by Wed 12:00

Hi,

Good news: Martin was happy with January's work and has asked us to help redesign the programme for the 1/1/2027
renewal. Halden Re (the lead) has already sent an indicative quote for two alternative structures
(`data/corvane/output/reinsurance/reinsurer_quote_2027.md`). Have a read, but don't price anything yet.

In January we priced Layer 1 off seven years of burning cost. You saw how fragile that was: six layer losses, and
one 2023 loss was half the answer. This time we model it properly: a **frequency-severity simulation**. It starts
with a severity curve for the large losses, so please:

1. Fit a **Pareto** and a **lognormal** to the as-if large losses (2026Q3 money, gross of QS) **above a threshold**.
   Use scipy. The starter gives you the as-if listing (our version from January).
2. Check the goodness of fit: **QQ plots** for both and a **mean excess plot**. Put the log-likelihoods/AIC and the
   observed vs fitted number of losses above £2m side by side.
3. **Choose one** curve for the simulation and tell me why, in `reply.md`. I want reasons I can repeat to Halden Re's
   actuary, not just "the AIC is lower".

The judgement call is **the threshold**. The listing is "≥ £250k at valuation, nominal". After indexing, that isn't
a clean £250k cut any more. Too low and you fit to an incomplete sample; too high and you have hardly any data left.
Pick one, state it in `starter.py`, and tell me why.

Halden Re will price off their own curve, and Martin will ask whose number is right. Our curve has to stand up.
**Wednesday 12:00** please.

Hannah

---
**Files:** `starter.py` (TODO functions; your plots go to `plots/`), `reply.md`.
Data: `data/corvane/output/reinsurance/large_loss_listing.csv`, `claims_inflation_index.csv`.

**Skills:** threshold selection and data completeness · single-parameter Pareto and lognormal MLE ·
*new:* `scipy.stats` fitting (`fit`, `logpdf`, `sf`, `ppf`) · *new:* matplotlib (QQ plot, mean excess plot) ·
log-likelihood and AIC · reading a tail fit by eye
