# Fraud referral model: recommendation

**To:** Daniel Okafor, Claims Director; cc Ruth Achterberg, Head of Compliance
**From:** Analytics team, for Priya Raman
**Date:** 15 January 2026

## Recommendation

Replace the four manual referral rules with the gradient-boosting score from 1 March 2026, on a three-month pilot. The model does not refer anyone by itself. Claims scoring 0.08 or more go to a triage handler, who sees the score and its top three reasons and decides whether to send the claim to the SIU. No claim is declined or delayed on the score alone. In parallel, the SIU should audit repairers G014 and G027 directly.

## What the numbers say

On the 1,774 non-catastrophe claims reported in 2024–25 (gradient boosting, threshold 0.08, honest-customer delay cost included):

| | Manual rules | Model |
|---|---|---|
| Referrals a year | 179 | 63 |
| Hit rate | 6.7% | 20.6% |
| Fraud caught (2 years) | 20.4 | 22.1 |
| Honest customers referred (2 years) | 334 | 100 |
| Net savings (2 years) | –£62,170 | +£57,020 |

A referral pays for itself above a 10.6% hit rate, so the current rules lose money on the average referral and need 50% more referrals than the SIU's capacity of 120 a year. The model catches slightly more fraud with a third of the referrals and refers 70% fewer honest customers.

Caveats: the test set holds only 41 frauds, so treat the savings as ±50%. The threshold was chosen on the same data, so live results will be a little worse.

## Monitoring plan

- **Monthly (analytics team):**
  - referral volume against the 5–6 a month expected;
  - hit rate of SIU-closed referrals, with action if it falls below 10% for a quarter;
  - score drift: the share of claims above 0.08, and the input mix.
- **Quarterly (model owner, reported to the claims committee):**
  - referral rate by age band and territory, although neither is an input. In testing, T2 ran at 10.6% against 4.5% in T5. Any group above 1.5× the average gets reviewed.
- **Every six months:** refit on new outcomes.

Live labels will only come from claims that were referred, so the SIU will also review a random 2% sample of unreferred claims. Without that check, missed fraud cannot be measured.

## Fairness and explainability

The model does not use age, territory or any other protected characteristic. It also excludes anything learned after the claim is reported, such as the final cost, the settlement date or the handler. Its strongest input is the repairer's claim volume. That is a real signal, but it means 83% of claims repaired at G014 and G027 are referred, and 68 of the 100 honest customers referred used one of those two garages. That is why the garages, not their customers, should be the SIU's first target. Once they are dealt with, the garage feature comes out and the model is refitted.

Each referral is logged with its score, its top three reasons and the handler's decision. A customer is told their claim is being reviewed, never that "a model flagged" them, and the handler can explain the reasons in plain terms.

## Decision needed

Approval by 31 January to run the pilot from 1 March, with one SIU investigator released to audit the two garages.
