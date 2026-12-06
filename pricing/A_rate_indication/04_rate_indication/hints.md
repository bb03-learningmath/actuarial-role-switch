# P4 hints: read one at a time

<details><summary><b>Hint 1: the formula</b></summary>

Loss ratio method:

```
indicated change = (projected loss & LAE ratio + F) / (1 − V − Q) − 1
```

- **Projected loss & LAE ratio** = Σ(ultimate × trend factor × (1 + ULAE)) / Σ(on-level EP), then **+ cat load**. The ultimates are ex-cat, so the cat load puts cat back in.
- **V** = variable expenses (commission + premium tax + other variable): they scale with premium.
- **F** = fixed expense ratio: it doesn't scale with premium, so it sits with losses in the numerator.
- **Q** = profit and contingencies.

Watch the units: 12.5% must go in as 0.125 (or typed as `12.5%`), not 12.5.
</details>

<details><summary><b>Hint 2: trend period</b></summary>

You trend from the average accident date of the **experience** period to the average accident date of the **future** period the new rates will cover.

- Experience: AY 2023's average accident date is 1 Jul 2023 (2023.5).
- Future: rates go live on the effective date E and stay in force 12 months, so policies are written over [E, E+1]. Each policy covers 12 months, so accidents happen over [E, E+2] and the average is **E + 1 year**. In general: E + (rates-in-effect + term)/2.

Decimal year for a date: `=YEAR(d)+(d-DATE(YEAR(d),1,1))/365.25`.

Trend factor = (1 + trend)^(period).

On the effective date: committee is 28 Jan. Filing, IT build and broker notice take time, and IT said "Q1 or Q2". What's the earliest date that's actually achievable? And what does each quarter of delay add to the number? Say so in the memo.
</details>

<details><summary><b>Hint 3: the switch, and the memo</b></summary>

> **Primer: a dropdown switch**
> Data > Data Validation > Allow: List > Source: `Low,Base,High`. Then
> `=INDEX(trend_list, MATCH(Scenario, scenario_names, 0))` picks the matching trend. `CHOOSE` works too if you use 1/2/3.
> Every calculation must flow from `LossTrend_Used`. Flip the switch and watch the headline move.

You don't know Data Tables yet, so record the three scenarios by hand: set Low, copy the indicated change, Paste Special > Values into the summary, and repeat. This is a common, honest way to present scenarios, provided the live cell still agrees with its row afterwards (the check cell).

Memo structure that works for committees:
1. The number (Base) in the first sentence, with the range from Low to High.
2. What drives it: a few points of loss trend, the rate level already in force including the approved 1 Jan change, and experience.
3. Key assumptions: effective date, trend, cat load, ULAE, profit target.
4. What would change it: effective-date slippage, the tail study in March.
</details>
