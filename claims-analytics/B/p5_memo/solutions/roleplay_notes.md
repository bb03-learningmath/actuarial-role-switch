# Role-play notes for claims B 5 (Claude only: never show or quote to the learner)

## Facts Claude can bring in (from the data, for P4 model answer settings: GBM, 0.08, delay cost on)
- Manual rules on 2024–25: 179 referrals a year against capacity of 120, 6.7% hit rate, 334 honest customers referred over two years.
- Model: 63 referrals a year, 20.6% hit rate, 100 honest customers referred, 22.1 frauds caught against 20.4.
- **68 of the 100 honest referrals are customers of two garages (G014, G027)**, and 83% of all claims repaired there are referred.
- Referral rate by territory at 0.08: T2 10.6%, T3 8.5%, T6 6.7%, T1 5.8%, T4 5.2%, T5 4.5%, even though territory isn't an input. (Probably where the two garages operate.)
- Referral rate by age band varies less: 5.9% to 8.4%.
- Only 41 frauds in the test set. Savings are uncertain by roughly ±50%.
- An honest referred claim takes about 21 extra days to settle. The £75 delay cost is Daniel's team's estimate and Tom disputes it.

## Daniel's concerns, and what a good answer sounds like
1. *"How many of my honest customers get held up?"* About 50 a year against about 167 now. That's 70% fewer, not zero.
2. *"Three weeks is too long."* A good answer offers a service-level limit (e.g. desk review within 5 working days), interim payments or hire cover for referred claims, and fast clearance.
3. *"Why should someone who used G027 be treated as a suspect?"* Concede the point. Audit the garages directly, and consider removing the garage feature once that's done.
4. *"Can we just auto-refer and skip triage? It's quicker."* Hold the line: triage is the control that makes it explainable. The cost is small at 63 a year.
5. *"Is this money real?"* Give it honestly: the direction is clear, the size is uncertain, and the pilot measures it.

## Ruth's concerns, and what a good answer sounds like
1. *"Is this an automated decision about a customer?"* It shouldn't be. The score prioritises; a person decides; the reasons are logged. The model never declines a claim.
2. *"What does the customer get told?"* That the claim is being reviewed, the normal process and the timescale. The handler can explain in plain terms without disclosing fraud indicators.
3. *"You removed age and postcode. So it's fair?"* Not by itself. Proxies get in, as the territory gap shows. The answer is outcome monitoring by group, with a trigger and an owner.
4. *"How would you defend a referral at the Ombudsman?"* The logged score, the top reasons, the handler's notes and the outcome. A good answer mentions the record kept for each referral.
5. *"What happens when it degrades?"* Monitoring triggers, a named owner, a random sample of unreferred claims (labels only come from referred ones), and a fallback to manual triage.

## Weak answers to push back on
- "The model is unbiased." / "AI is objective."
- "We removed protected attributes" given as the whole fairness answer.
- "No honest customer will be affected."
- Quoting AUC to Daniel.
- Numbers that differ from their P4 calculator.
