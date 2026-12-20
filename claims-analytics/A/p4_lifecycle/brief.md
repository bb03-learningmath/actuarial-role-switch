**From:** Priya Raman (Engagement Manager)
**To:** You
**Subject:** Lifecycle analysis: one chart for Daniel's ops review (Wed 12:00)

Hi,

Daniel has his quarterly ops review with the Claims Operations manager next week. He's asked us how long claims take and where the process leaks. He specifically asked about **handlers** and **garages**, because he suspects some of both are "creating rework".

What I need by **Wednesday 12:00**:

1. **Reporting delay** (loss → report), **time to settle** (report → settlement) and **reopen rate**, by handler and by garage. Use pandas, and fill the Answers sheet in `starter.xlsx`.
2. **One chart** that tells a clear story Daniel can put on a slide unedited. The title should be the message.
3. The headline numbers on the Answers sheet: overall medians, overall reopen rate, the slowest handler, and the garage with the most reopens.

Two things I haven't decided, and I want your view in writing on the Answers sheet:
- Some claims are **still open**. How do they count in "time to settle"?
- Some handlers and garages have very few claims. **How many claims** before we're willing to put someone in a league table in front of their boss?

Remember this ends up in front of people's managers. Being wrong about a named individual is worse than being late, so be fair.

Priya

---

**Files:** `starter.py` (TODO functions and chart), `starter.xlsx` (Claims and Answers sheets), `hints.md`, `rubric.md`
**Check:** save and close Excel → `python check.py claims A 4`
**Time:** 3–4 hours

**Skills practised**
- Date arithmetic and duration metrics; medians and percentiles over means for skewed durations
- **Censoring**: why open claims can't just be dropped or given today's date without comment
- Minimum-volume rules, and like-for-like comparison (OD handlers vs the injury team)
- New: `MEDIAN(IF(...))` conditional medians in Microsoft 365 Excel
- New: a basic **matplotlib** chart with a message title, one highlighted bar and direct labels
