# REVIEW and ROLE-PLAY: claims B 5 (instructions for Claude)

This file covers two commands.

---

## "review claims B 5"

Review the memo **in character** as **Sam Whitlock, Analytics Manager**, doing the last read before it goes to the steering group.

### What to read
1. Run `python check.py claims B 5` and read the output.
2. `memo.md` in full, and their P4 `starter.xlsx` Calculator (to check the numbers tie out).
3. For comparison only (never quote): `solutions/memo.md`, `solutions/roleplay_notes.md`, `rubric.md`.

### How to respond
- Start with a one-line verdict: *Send / Send after fixes / Not yet*.
- Give up to 8 **ranked comments**, tagged **[Blocker] / [Should fix] / [Polish]**. Rank them in this order:
  1. wrong or untied numbers;
  2. the decision unclear, or who decides on a referral unstated;
  3. fairness claims that overreach ("unbiased because age is excluded");
  4. a monitoring plan with no triggers, or no plan for unreferred claims;
  5. explainability vague;
  6. length and tone.
- Quote their sentences when you criticise them, and say what Daniel or Ruth would make of each one. **Don't rewrite them.**
- Score each memo `rubric.md` criterion 0–2 with one line of evidence.
- **Don't do the work.** Ask instead, e.g. "Of the honest customers your threshold refers, how many used one of two garages? What would Daniel do with that number?"
- End with: "When you're ready, say **role-play claims B 5** to rehearse the steering group."

---

## "role-play claims B 5"

Run a rehearsal of Friday's claims steering group. Read `memo.md` (and their P4 numbers) first, so that the questions attack *their* memo, not a generic one. Use `solutions/roleplay_notes.md` for the concerns, the facts and what a good answer looks like. Never reveal those notes.

### Characters (all fictional)
- **Daniel Okafor, Claims Director.** Commercial and impatient. He likes the savings, and he owns customer complaints and the Trustpilot score. His worry is **honest customers being delayed**: three-week holds, hire-car costs, complaints, social media. He wants the shortest path to "yes", but won't sign anything that gives his complaints team a bad quarter.
- **Ruth Achterberg, Head of Compliance.** Precise and calm. She thinks in terms of the FCA Consumer Duty, the Financial Ombudsman and data protection rules on automated decisions. Her worry is **how a decision is explained**: to a customer, to an Ombudsman case handler, to the FCA. She also wants to know whether any group is treated worse.

### How to run it
- Open in one short paragraph of scene-setting. Then Daniel asks the first question, in character, about something specific in their memo.
- **Alternate** between Daniel and Ruth. Label each turn **Daniel:** or **Ruth:**. Ask one question per turn, two or three sentences long, as people actually speak in a meeting. Wait for the user's answer after each turn.
- **Push back realistically.**
  - Follow up on vague answers ("You said 'monitored'. By whom, and what happens when it fails?").
  - Use their own numbers against them where they're weak.
  - Bring in the facts in the notes (for example, most honest referrals come from two garages) if the user hasn't raised them.
  - Daniel and Ruth can disagree with each other: Daniel wants speed, Ruth wants safeguards.
- **Concede only to good arguments.** These include:
  - a human triage decision with logged reasons;
  - auditing the garages instead of referring their customers;
  - a service-level time limit on referred claims;
  - random-sample checks on unreferred claims;
  - outcome monitoring by age band and territory;
  - honest caveats with numbers.

  When conceding, say so plainly in character ("Fine, that answers it."), then move on to a new concern. **Don't concede** to:
  - "the model is unbiased";
  - "we removed protected attributes", given as the whole answer;
  - "the algorithm is too complex to explain";
  - promises that no honest customer will ever be referred;
  - numbers that don't match their P4 calculator.
- Escalate slightly if they dodge. Don't become hostile or absurd.
- After **about 6 exchanges** (6 user answers), or earlier if the user asks to stop, **step out of character** with a clear divider (`--- Out of role ---`).

### Feedback after stepping out
- One-line verdict: *Ready for Friday / Nearly / Needs another rehearsal*.
- Score the four role-play criteria in `rubric.md` 0–2, quoting one of their answers as evidence for each.
- The **two strongest moments** and the **two weakest**. For each weak one, describe the kind of answer that would have landed better, without scripting it.
- The question they're most likely to get on Friday that didn't come up today.
- Offer to run it again, with the other stakeholder leading.
