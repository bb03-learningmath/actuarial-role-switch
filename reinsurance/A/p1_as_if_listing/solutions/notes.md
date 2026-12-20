# Problem 1: model answer

Assumption: **2026Q3** (index 188.12, Base). The 2026 treaty is losses-occurring for the calendar year, so the
average loss under it happens around 1 July 2026. 2026Q1 (index 182.72) would be about 3% lower on every loss (total £54.9m).

| | Value (2026Q3) |
|---|---|
| Losses in listing | 93 occurrences (64 open) |
| Total historical incurred | £44.75m |
| Total as-if incurred | £56.56m |
| Weighted average trend factor | 1.264 |
| Losses > £1m: historical → as-if | 5 → 6 |
| As-if losses > £1.25m gross (reach the £1m retention after the 20% QS) | 6 |
| Largest as-if loss | £7.92m (LL2023-019) |
| Listing complete above (as-if) | £406k |

## Model reply
> Hi Hannah, I've used **2026Q3** cost levels (mid-point of the losses-occurring 2026 year; inception would be
> about 3% lower). Restating the 93 listed losses takes them from **£44.8m to £56.6m**, an average uplift of
> **26%**. One more loss now goes through £1m (5 → 6), and the largest becomes £7.9m. Caveat for the reinsurer: the
> listing threshold of £250k wasn't indexed, so as-if the early years are only complete above about **£0.4m**. That's
> fine for Layer 1, but it understates frequency if anyone looks at lower retentions. Also, 64 of the 93 losses are
> open: we've trended the full incurred, which is prudent if case reserves are already at current cost. Excel and
> pandas tie to the pound.

## Why
- Index from the **loss date**: the cost of a bodily-injury claim is driven by awards and care costs that escalate
  from the accident. Report and payment dates measure when we learned about it or paid it.
- **Incurred**, not paid: the layer prices the ultimate cost of each loss, and most of these are open.
- Threshold creep: a 2019Q1 loss of £249k is not in the listing, yet as-if it is worth £249k × 188.12/115.88 ≈ £404k.
  So the as-if listing is incomplete for early years below about £406k.
