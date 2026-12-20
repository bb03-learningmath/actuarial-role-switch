**From:** Priya Raman (Engagement Manager)
**To:** You
**Cc:** Tom Achterberg (Senior Consultant)
**Subject:** Harbourline – claims extract audit before we build anything (needed Thu 12:00)

Hi,

Harbourline's claims team sent their operational extract overnight (`data/harbourline/claims_ops.csv`): handler, channel, garage, settlement date, prior claims, reopen and fraud flags. We join it to the core claims table (`data/harbourline/claims.csv`) we already hold from the actuarial warehouse.

Before anyone builds MI on it, I need to know how much I can trust it. On the last engagement we presented handler league tables built on a file with duplicated rows, and the client's head of claims found it in about four minutes. I'd rather that didn't happen twice.

What I need by **Thursday 12:00** (Daniel, their Claims Director, is on the steering call at 14:00 and I'll take him through it):

1. An audit in pandas covering missing values, impossible or inconsistent dates, duplicates, and inconsistent codes. Check the extract and also how it lines up with the core claims table.
2. An Excel **issues log** (`issues_log.xlsx`) with one row per issue: rows affected, claims affected, and the **dollar impact** of each. Daniel will ask "so what is this worth?", and I want a number for every line.
3. An Assumptions sheet in the same file covering anything you had to decide.

Keep to the issue keys in the starter so Tom can drop the log straight into our standard template. Don't fix anything in the source file. Flag only, and we'll agree the cleaning rules with Daniel's team.

One thing I haven't pinned down is what "dollar impact" means. Use your judgement, but tell me what basis you used and why in the Assumptions sheet. I'll be asked.

Thanks,
Priya

---

**Files:** `starter.py` (fill the TODOs; running it writes `issues_log.xlsx`), `hints.md`, `rubric.md`
**Check:** `python check.py claims A 1` from the repo root
**Time:** 3–4 hours

**Skills practised**
- pandas: `isna`, `duplicated(keep=...)`, `drop_duplicates`, `isin`, joins that keep the index aligned, datetime comparisons
- New: the `.str` accessor (`strip`, `lower`, `extract`), `Series.map(dict)` for code standardisation
- Thinking in **rows vs distinct claims**, and attaching a £ measure to a data problem
- Separating *design* (TPBI has no garage) from *defect*
- Writing assumptions a manager can defend in front of a client
