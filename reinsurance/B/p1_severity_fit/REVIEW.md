# Problem 1: what the reviewer looks for

Follow `../REVIEW.md`. Open the PNGs in `plots/` as well as the code. Problem-specific lookouts:

1. **Threshold above completeness.** The listing is complete only above about £406k as-if (250k × index 2026Q3 /
   index 2019Q1). A threshold below that is a Blocker. The checker fails it. Fitting at 250k gives alpha ≈ 1.5,
   far too heavy, because the early years lose their smaller losses. Good answers pick 410–500k and say why.
2. **Conditional models.** Pareto with `fscale=u, floc=0`; lognormal on the excess `x − u`. A lognormal fitted to `x`
   itself, or a scipy fit with a free `loc`, is a Major: the AIC comparison is then apples and oranges.
3. **QQ plots read properly.** At 450k: the Pareto (alpha 2.22) fits the body but sits *below* the six largest losses.
   The lognormal-on-excess follows them better, and its AIC is about 3.6 lower. Did they see that, or just
   report the AIC?
4. **The choice is argued.** Either curve is acceptable. What matters is the reasoning:
   - for Pareto: one parameter; market convention, so comparable with Halden Re; the lognormal-on-excess sigma is
     driven by log of tiny excesses just above u, so it jumps with the threshold (1.39 / 1.97 / 1.59 at 350k / 400k / 450k)
   - for lognormal: better fit where the layer sits; a heavier tail in the £1–10m range, which is prudent here
   - **[Major]** if they claim the Pareto is "the prudent choice". With this data it is the *lighter* tail in the layer
     range: Layer 1 expected loss is about 50% higher under the lognormal.
5. **Threshold sensitivity.** Alpha moves 2.24 / 2.22 / 1.87 at 406k / 450k / 500k. [Stretch] for noticing and
   saying what it means for parameter uncertainty (about 40 points: the SE of alpha is roughly alpha/√n ≈ 0.35).
6. **Plots usable.** Log axes on the QQ plots, a y = x line, labelled axes. The mean excess plot stops before the last
   few points (or they say why the end is noise).
7. **[Stretch]** Mentions that 28 of the 40 are open: reported incurred may still develop (IBNER), which would fatten
   the tail; or suggests a GPD or a truncated lognormal fitted on x with the threshold built into the likelihood.
