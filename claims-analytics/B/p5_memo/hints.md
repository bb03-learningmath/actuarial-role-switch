# P5 hints: read one level at a time

## Hint 1: what each reader needs
- Daniel reads the first paragraph and the table. Put the decision, the pilot date and the headline numbers there.
- Ruth reads the fairness section word by word. She'll want to know whether an algorithm decides anything about a customer, what the customer is told, and whether any group is treated worse.
- Answer the ambiguity in your first paragraph. "Claims above 0.08 go to a triage handler, who decides" and "the model refers claims automatically" lead to very different conversations.

## Hint 2: monitoring that would actually catch a problem
- **Volumes:** referrals a month against plan. A sudden jump usually means an input changed (a new garage on the panel, a change to the FNOL process).
- **Hit rate** of closed referrals, against your break-even rate. Set a trigger: a level and a period.
- **Drift:** the score distribution and the mix of key inputs, compared with the test period.
- **The blind spot:** once live, fraud is only confirmed on claims the SIU investigates. How will you ever find out what the model *missed*? (A small random sample of unreferred claims is the standard answer.)
- **Outcomes by group:** referral rates by age band and territory, *even though neither is an input*. Proxies get in through other variables. Join `shared/test_scores.csv` to track A's `claims_clean.csv` to see the current figures.

## Hint 3: fairness and explainability, concretely
- Name what you left out and why. Then name the input that worries you most. Look at who gets referred because of the garage feature: what share of honest referrals come from two repairers? Is the fix to keep referring their customers, or to go after the repairers?
- Explainability means the handler gets the score *and* its top reasons. Write those reasons in plain English ("repaired at a garage with an unusually high fraud history", "loss within 30 days of taking out the policy"). The customer is told their claim is being reviewed, never that "the algorithm flagged you".
- Caveats belong in one place, stated once: the size of the test set, and the fact that the threshold was chosen on the same data.
