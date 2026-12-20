# Problem 4: what the reviewer looks for

1. **Common random numbers.** One `simulate_portfolio` call, reused for all four structures. Re-simulating inside the
   loop is a Major: the ranking between X and Y can flip on noise, and they can't explain the comparison.
2. **Net result build.** The attritional must also be net of the QS (× 80%). Commission is income. Reinstatement
   premiums are a cost that arrives in bad years, so leaving them out understates the volatility of the per-risk
   structures. The checker tests `net_results` exactly on a 4-year example.
3. **Numbers (model answer, 100,000 years, seed 2026; ±noise):**

   | | Ceded margin | Std | 1-in-200 shortfall | E[net result] |
   |---|---|---|---|---|
   | QS only | 0 | £3.4m | £13.8m | £1.93m |
   | Current | £1.48m | £3.0m | £12.1m | £0.46m |
   | X | £1.29m | £2.7m | £8.0m | £0.64m |
   | Y | £0.48m | £2.9m | £9.0m | £1.46m |

4. **The insight.** Current is **dominated by Y** (and by X): it costs the most and leaves both tail sources open,
   cat and large losses above £8m net. Its Layer 1 is a working layer where Corvane pays about £2.2 of margin per £1 of
   expected recovery. Y is the cheap efficient point. X buys about £1m more 1-in-200 protection for about £0.8m a year
   more margin. Whether that is worth it depends on the board's risk appetite (problem 5).
5. **Measure.** SHORTFALL_200 is the model answer, and STD is acceptable if argued. Under STD, Y (2.95m) is barely less
   volatile than Current (2.98m), because std is dominated by frequent mid-sized years, which Layer 1 smooths.
   Did they notice that the measure changes the story, even though the dominance doesn't?
6. **Simulation error.** A 1-in-200 from 100,000 years rests on 500 years, so it is accurate to about ±£0.3m.
   [Stretch] if they note it, or show that the *differences* between structures are much more stable than the levels
   (common random numbers).
7. **Chart.** Native Excel scatter, points labelled, axis titles with units, driven by the switch. A line chart or
   a bar chart is a Minor. A chart that doesn't move with `VolMeasure` is a Minor.
8. **[Stretch]** Notices what isn't on the chart: earnings volatility vs capital (Solvency II SCR), counterparty
   risk, the value of a long-term relationship with Halden, and that "ceded margin" is not pure waste (it pays for
   capital relief).
