# P5 rubric: memo and steering group

**Memo.** Score each row 0–2. **9 or more out of 14** means it can go to the steering group.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Decision first** | Recommendation buried | Stated, vague | First paragraph: what, from when, scope (pilot?), and who decides on a referral |
| 2 | **Numbers tie out** | Don't match P4 | Match, but model only | Model vs manual rules on the same claims: referrals a year, hit rate, fraud caught, honest customers referred, net £ |
| 3 | **Uncertainty stated once** | None, or hedged everywhere | Mentioned | Test-set size and threshold-on-test-data, stated once, with what it means for the numbers |
| 4 | **Monitoring plan** | Generic ("monitor performance") | Metrics listed | Metric, frequency, owner and trigger, plus a plan for the blind spot (labels only on referred claims) |
| 5 | **Fairness** | "We don't use protected attributes" and nothing else | Exclusions named | Exclusions named, *outcomes* monitored by group (proxies), and the garage effect on honest customers addressed with a concrete action |
| 6 | **Explainability** | Not covered | Human in the loop mentioned | What the handler sees (score and reasons), what the customer is told, what is logged for complaints and the Ombudsman |
| 7 | **Fits on a page and reads cleanly** | Over length or padded | Fits, some padding | Under 600 words, a table, no jargon Daniel would trip on |

**Role-play.** Scored by Claude after the role-play, 0–2 each:
- answers the question asked, with a number where one exists;
- concedes when a point is fair, and holds the line when it isn't;
- makes no promise the model can't keep ("no honest customer will ever be referred");
- ends with an agreed next step.

**Common ways to lose marks**
- "The model is unbiased because we removed age."
- An automated referral with no human decision, and no way of explaining it to a customer.
- A monitoring plan that only watches AUC. Once live, you can only compute AUC on claims you investigated.
