# Problem 2: what the reviewer looks for

1. **Vectorised and seeded.** One `default_rng(SEED)` passed in; no global `np.random.*`; no loop over 100,000 years.
   A Python loop that gets the right answer is a Major (fine for 100k, but it won't scale to problem 4).
2. **Severity draw.** `u * U**(-1/alpha)`, or `u * (1 + rng.pareto(alpha))`. Using `u * rng.pareto(alpha)` is a Blocker:
   the checker catches it, because the mean is far too low.
3. **QS before the layer, AAL on the annual total.** Capping each loss at the AAL, or forgetting the 80%, is a Blocker.
   P(attach) about 59% (2025 out) means they applied the QS. Without it the figure is about 77%.
4. **2025.** 1 loss above £450k against 3–9 in other years. The average reporting delay for these losses is about 140
   days and 30% are reported after six months. Excluding 2025 (lambda 8.66) is the better answer. Including it
   (7.33) is defensible only if they then adjust for IBNR, which they can't do here. Graded on reasoning.
5. **Precision.** Mean £0.54m, SE about £2.6k. Quoting "£538,396" without an SE is a Minor. Quoting a 1-in-100 to the
   pound is the same point.
6. **The gap, honestly.** Simulation £0.54m vs burning cost £1.02m. Good answers give these reasons, roughly in order:
   - the BC's LDFs add about £1.0m to £4.6m of raw layer losses (about 22%). The simulation has no development: the
     severity is fitted to case-reserved amounts, 28 of 40 open.
   - one 2023 loss (£7.9m as-if) fills the layer and is about 40% of the BC. Under alpha 2.22 a loss that size is a
     1-in-100+ event.
   - 7 years of a layer with annual CoV 1.5 gives a burning-cost SE of about £0.3m. The two numbers are about 1.5 SE apart,
     so neither "proves" the other wrong.
   - problem 1: the Pareto sits below the largest observed losses. The lognormal gives about £0.81m.
   **[Major]** if they present the simulation as "the right answer" and the BC as "wrong". **[Stretch]** proposes
   blending, or adds IBNER to the severity (e.g. scale open claims by an LDF) before fitting.
7. **Frequency check.** [Stretch] 6 historical layer losses in 7 years, against about 0.9 a year at 2026 exposure from
   the model. So the frequency into the layer agrees; the gap is all severity and development.
