**From:** Priya Raman (Manager)
**To:** you
**Date:** Tue 16 Feb 2027, 08:30
**Subject:** Larkspur: committee memo (Fri 19 Feb), then Gareth

Great work on the dislocation pack. Two last things before the committee on **Wed 3 March**.

**1. The memo (Fri 19 Feb).** One page in `memo.md`, addressed to the Larkspur pricing committee from us. It **recommends** the new plan. The committee are senior people (Daniel, Margaret the CFO, Gareth from distribution, Sofia, the Chief Underwriter). They'll read the first paragraph properly and skim the rest. I want:

- the recommendation and the overall change, first;
- what changes for customers, and who moves most, in numbers;
- why they should trust the model (the holdout, in one or two sentences);
- the capping rule and what it costs;
- what we are **not** doing and why (gender);
- the risks, and what we'll monitor after go-live (effective 1 July 2027).

Use the official numbers from weeks 3-5 (`solutions/` workbooks are fine for this one; the memo is the skill). If the memo has the wrong number, the committee is right to doubt every other number in it.

**2. Gareth (week of 22 Feb).** Gareth Lowe, Larkspur's Head of Distribution, asked to see us before the committee. He runs the aggregator and broker channels, and young drivers are a big share of his new business. He has seen the dislocation pack and isn't happy:

> *"You're putting up premiums for 17-24s by a quarter on average, and some of them by 80%. On the price-comparison sites, that's the end of that segment. I need to understand why before I stand up in committee."*

When the memo's checker is clean, say **`role-play pricing B 5`**. Claude will play Gareth. He'll push back the way a commercial director does: volumes, competitors, the brokers, and anything in our own numbers he can use. **Stick to what's right and give way where he has a point.** A plan that survives Gareth will survive the committee. After about six exchanges, Claude steps out of character and gives you feedback.

Priya

---

### Deliverables
- `memo.md`: one page (300-500 words). Graded with `rubric.md`.
- `python check.py pricing B 5` clean, then `role-play pricing B 5`.

### Skills you'll pick up
- Writing a recommendation (not an indication) for a decision-making committee
- Putting model evidence in plain language: lift, holdout, credibility
- Communicating dislocation and capping honestly
- Handling commercial pushback: separating a fair point from pressure, conceding the first and holding on the second
- The regulatory guard-rails a UK pricing team works inside (gender, FCA fair value, renewal pricing)
