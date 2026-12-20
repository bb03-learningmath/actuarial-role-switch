**From:** Priya Raman (Engagement Manager)
**To:** you
**Cc:** Sam Whitlock
**Subject:** Fraud model: recommendation memo, then the steering group

We're on the agenda at Friday's claims steering group. Two people will matter in the room.

- **Daniel Okafor (Claims Director)** likes the savings. He's also the one who takes the complaints when an honest customer's claim is held up for three weeks.
- **Ruth Achterberg (Head of Compliance)** will ask how a referral decision is explained, to a customer, to the Financial Ombudsman, or to the FCA under Consumer Duty. She'll also ask whether the model treats any group of customers unfairly.

Please write a **one-page memo** (`memo.md`, 600 words at most) that:
- recommends what Harbourline should do, with the numbers from your P4 calculator against the current rules;
- sets out a **monitoring plan**: what gets checked, how often, by whom, and what triggers action;
- covers **fairness and explainability**. Name the inputs we left out and why. Say what comes with each referral. Name the risk you're most worried about.

The ambiguity: Daniel keeps saying "let the model refer them". Does a high score send a claim straight to the SIU, or does it rank claims for a triage handler who decides? Choose, and say so in the memo. It changes almost every answer you'll give Ruth.

Draft by **Thursday 12:00**. Then we'll rehearse: say **"role-play claims B 5"** and I'll get Daniel and Ruth to grill you.

Priya

---

**Files:** `memo.md` (template with the five headings), `rubric.md`, `hints.md`
**Check:** `python check.py claims B 5` (mechanics and the tie-out to your P4 numbers). Then **"review claims B 5"** for Sam's review, and **"role-play claims B 5"** for the steering group rehearsal.
**Time:** 3 hours, plus about 30 minutes of role-play

**Skills practised**
- A one-page recommendation: decision first, a small numbers table, caveats stated once
- Monitoring a live model: volumes, hit rate, drift, and labels that only arrive for referred claims
- Fairness: excluded attributes, proxies, and checking outcomes by group even for attributes the model doesn't use
- Explainability: reason codes, a human in the loop, and what a customer is told
- Handling pushback from senior stakeholders without overclaiming or caving
