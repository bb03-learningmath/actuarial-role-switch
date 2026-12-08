Hi Hannah,

**Threshold: £450k as-if.** The listing is complete only above about £406k (the £250k cut at 2019Q1, indexed to
2026Q3). I rounded up to £450k so the losses right at the cut are clearly complete. That leaves **40 losses**.

**Fits at £450k:** Pareto alpha **2.22**. Lognormal on the excess: mu 11.72, sigma 1.59. AIC: Pareto 1095.4, lognormal
1091.9. Losses above £2m: 2 observed, Pareto 1.5, lognormal 2.2.

**Plots:** both fit the body well. The Pareto QQ sits *below* the six largest losses, so the Pareto at 2.22 is lighter
in the tail than our data. The lognormal follows them better. The mean excess rises roughly linearly to about £1m
(the Pareto signature), and above that it rests on six points and is mostly noise.

**Choice: Pareto, for the base simulation.** One parameter, which matters with 40 points. It is the market's
convention, so our number is comparable with Halden Re's. The lognormal's better fit is fragile: its sigma comes from the
log of the excess, so losses a few £k above the threshold drive it, and it jumps with the threshold (1.39 / 1.97 /
1.59 at 350k / 400k / 450k). **But it is not the prudent choice here.** At this alpha the Pareto gives a Layer 1 cost
about a third lower than the lognormal. I'll run the lognormal as a sensitivity in the simulation.

**Caveat:** 28 of the 40 losses are still open and the curve is fitted to case-reserved amounts. Any IBNER would
fatten the tail. Alpha also moves with the threshold (2.24 at £406k, 1.87 at £500k). Treat ±0.3 as the real uncertainty.
