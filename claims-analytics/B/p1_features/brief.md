**From:** Daniel Okafor (Claims Director, Harbourline Motor)
**To:** Priya Raman; you
**Subject:** Fraud referrals: can we do better than the four rules?

Priya,

Our SIU (counter-fraud team) is three people. They get every claim that trips one of our four referral rules: two or more prior claims, a loss within 30 days of inception, a report more than 60 days late, or a big own-damage estimate. Tom Ferris, who runs the SIU, tells me they're drowning, and that most of what they get is honest people with bad luck. Last year's audit gave us a hit rate of under 6%.

I'd like your team to build something that picks the claims worth investigating **on the day they're reported**. If it only works with information we get months later, it's no use to me.

Daniel

> **Priya (forwarding):** Before anyone fits a model, I want the feature table right, because that's where fraud models go wrong. Every feature must be something Harbourline knows on the **report date**. For every raw column you leave out, write down why. Ruth in Compliance will read that log, so record anything excluded on fairness grounds as well.
>
> The ambiguity: catastrophe claims (the hail and flood events). None has ever been confirmed as fraud, and they're handled through a separate surge process. Do they belong in the modelling population or not? Your call. Set `population_basis` and `INCLUDE_CAT`, and give one or two sentences on why.
>
> Feature table and log by **Wednesday 12:00**, please. Sam will review.

---

**Files:** `starter.py` (TODO functions, definitions at the top), `starter.xlsx` (FeatureLog and Answers sheets), `hints.md`, `rubric.md`
**Data:** track A's cleaned claims `claims-analytics/A/shared/claims_clean.csv` + `data/harbourline/claims_fnol.csv` (the estimate set on the report date)
**Check:** `python starter.py` → fill FeatureLog and Answers in Excel → save and close → `python check.py claims B 1`
**Time:** 3–4 hours

**Skills practised**
- New: **leakage**. You ask of every column "when does Harbourline learn this?" and "could the investigation have changed it?"
- New: defining the **modelling population**. An open claim's `confirmed_fraud = 0` means "not known yet", not "honest".
- Date arithmetic (`.dt.days`), dummy variables, `.map()` lookups that keep rows aligned
- Counting features (garage volume, earlier claims on the policy) **without using information from the future**
- Fairness: which columns are protected characteristics, or proxies for them
