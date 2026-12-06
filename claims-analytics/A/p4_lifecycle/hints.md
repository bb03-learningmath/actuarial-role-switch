# P4 hints: read one level at a time

## Hint 1: what to compare and what to leave out
- Before ranking handlers, run `claims.groupby(["handler_id", "line"]).size().unstack()`. Who handles which line? Is it fair to put an injury-claims handler in the same table as a motor own-damage handler?
- Durations are skewed, so a handful of 2-year claims drags the **mean** up. Report the **median** (and the 90th percentile if you want the tail).
- **Censoring.** An open claim reported in November has been open for at most 6 weeks, and we don't know its final settlement time. If you drop open claims, recent and slow books look *faster* than they are. If you count them at "days so far", you understate them. Common practice is to report the median on closed claims **plus** the share still open, and to say so.
- Look at the newest handler's claims: when did they join? What does censoring do to *their* median?

## Hint 2: the mechanics
```python
df = claims.assign(closed=(claims["status"] == "Closed").astype(int))
g = df.groupby("handler_id")
out = pd.DataFrame({
    "n_claims": g.size(),
    "median_settle_days": g["settle_days"].median(),   # NaN (open) skipped automatically
    "reopen_rate": g["reopened"].sum() / g["closed"].sum(),
})
```
**Excel primer: conditional median.** There's no MEDIANIFS. In Microsoft 365, this works as a normal formula:
```
=MEDIAN(IF((Claims!$B$2:$B$5915="OD")*(Claims!$G$2:$G$5915<>""), Claims!$G$2:$G$5915))
```
The `*` means AND. The `<>""` part matters: `IF` returns **0** for an empty cell, which would drag the median down. Use bounded ranges (`$B$2:$B$5915`), not whole columns.

## Hint 3: the chart (matplotlib primer)
```python
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(8, 4.5))
colors = ["#257de0" if h == worst else "#c4c4c4" for h in t.index]   # highlight one, grey the rest
ax.barh(t.index, t["median_settle_days"], color=colors)
for y, v in enumerate(t["median_settle_days"]):
    ax.text(v + 1, y, f"{v:.0f} days", va="center")                    # direct labels beat gridlines
ax.set_title("<the finding, with a number>", loc="left")
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(path, dpi=150)
```
- One message per chart. If you want to show settle days *and* reopen rate, don't use two y-axes: put the second number in the label or the title.
- Sort the bars. Put the method (minimum volume, closed claims only, data date) in a small footnote. Daniel won't read it, but Claims Ops will.
- Before naming anyone, check the slow handler's **volume** and **line** are comparable to their peers, and that the result holds in more than one year.
