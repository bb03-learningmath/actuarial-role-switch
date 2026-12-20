# P5 hints: read one level at a time

## Hint 1: decide before you build
- **Reporting or accident month?** Count the claims for each 2025 month on both bases (a quick pivot on Data). Look at what happens to accident-month counts in the last month or two, and ask why: late-reported claims haven't arrived yet. An operations director usually wants **workload arriving** (reporting basis). Underwriting wants accident basis. Whichever you pick, say so on the page and in the brief.
- Settlement KPIs are about the month the claim **settled**, whatever basis you choose for claim counts.
- **Frequency** for a month = claims ÷ that month's earned exposure (the Exposure sheet). Exposure is in policy-years, so the result is already annualised. Don't multiply by 12.
- Sketch the page on paper first: a selector at the top, a KPI block on the left, two small trend charts on the right, and a basis footnote.

## Hint 2: the mechanics
- The month keys in Data are **text** like `2025-12`. If you type 2025-12 into a General-format cell, Excel turns it into a date and every COUNTIFS returns 0. Keep `sel_month` formatted as **Text** and pick from the dropdown (Data > Data Validation > List > `=Lists!$A$2:$A$85`).
- **The basis switch**, using your scenario-switch pattern:
  ```
  =IF(month_basis="accident", COUNTIFS(Data!$D:$D, sel_month), COUNTIFS(Data!$C:$C, sel_month))
  ```
- **New: a rolling month axis.** `DATEVALUE(sel_month&"-01")` turns the text into a real date, `EDATE(date, -k)` steps back k months, and `TEXT(..., "yyyy-mm")` turns it back into a key:
  ```
  =TEXT(EDATE(DATEVALUE(sel_month&"-01"), -11), "yyyy-mm")    ' first row of the 12-month trend
  ```
  The same trick with -12 gives "same month last year".
- Average settle days for the month: `=IFERROR(AVERAGEIFS(Data!$J:$J, Data!$E:$E, sel_month), 0)`.

## Hint 3: finishing
- Charts: select the trend table and use Insert > Column (claims) and Insert > Line (average cost). Use **two small charts, not one dual-axis chart**. Delete the legends, make the titles say what's shown, and use muted colours.
- Page Layout > Print Area > Set, then Scale to Fit: Width 1 page and Height 1 page. Use File > Print preview to check.
- **Test the dropdown.** Pick 2025-03 (look for the CAT04 windstorm spike), then 2019-01, then back to 2025-12. Does everything move, and does nothing show #DIV/0!?
- **The brief.** Daniel asked what to *act on*, not what happened. The month's numbers are context (two or three lines). The three actions come from the whole engagement: P1, P3 and P4. Each action needs the evidence (a number), the impact (£, days or %), and the ask (who does what, by when). Keep it under 450 words.
