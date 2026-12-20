# P5 hints: read one at a time

<details><summary><b>Hint 1: structure</b></summary>

A board member reads the first two sentences and decides whether to read the rest. So:

1. **Answer**: capital in £m (one decimal), the share of own funds, and what's left after the shock.
2. **Meaning**: what reserves are, why they can turn out higher, what a "1-in-200" year is. Describe the simulation in one plain sentence. Don't name the method.
3. **Sensitivity**: the tail, described as "claims still being paid after seven years", with the Low/High range and your Goal Seek result.
4. **Gaps**: each limitation, and **which direction** it pushes the number.
5. **Next steps**: one to three concrete actions with owners or dates.

The template headings follow this order. You can rename them.
</details>

<details><summary><b>Hint 2: what the model leaves out (and which way)</b></summary>

Go through your own work. Every simplification you made, or that the brief made for you, is a candidate:

- one-year vs ultimate horizon (direction: ?);
- the tail treated as a known number, with no uncertainty of its own (direction: ?);
- the future assumed to develop like the past seven years: inflation, settlement speed, case-reserving practice (direction: ?);
- large and catastrophe claims: what's in the triangle, what's excluded, what a new one would do;
- only reserve risk: premium, cat, market and operational risk are outside it. Ruth gave you £4.2m for those. How do you combine them without overclaiming diversification?

Saying "the number could be too low because…" is not weakness. It's what a CRO needs from a pack.
</details>

<details><summary><b>Hint 3: jargon translation</b></summary>

| Instead of | Try |
|---|---|
| bootstrap / stochastic simulation | "we re-ran our estimate thousands of times on plausible variations of our own claims history" |
| 99.5th percentile / VaR | "a 1-in-200 year outcome" |
| best estimate reserve | "the amount we've set aside for claims already incurred" |
| tail factor | "our allowance for claims still being paid after seven years" |
| chain ladder / development | "how past claims have built up over time" |
| own funds | fine, but gloss it once: "our capital, i.e. assets less liabilities" |

Read it aloud. If a sentence needs a breath in the middle, split it.
</details>
