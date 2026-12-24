"""Checks for claims-analytics/B problem 5 (run via: python check.py claims B 5).

Only the mechanics are checked here. The quality of the memo is graded with rubric.md
('review claims B 5'), and the stakeholder questions with 'role-play claims B 5'.
"""
import re
from pathlib import Path

from checklib import NamedCells, Report, num

HEADINGS = ["recommendation", "numbers", "monitoring", "fairness", "decision"]
WORD_LIMIT = 600


def _sections(text):
    parts = re.split(r"^##\s+(.+)$", text, flags=re.M)
    return {parts[i].strip().lower(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def _words(s):
    return len(re.findall(r"\b\w[\w'’£%.,-]*\b", s))


def _money(text):
    """All £ amounts in the text, as numbers (handles £57,020 / £57k / £0.06m / -£62k)."""
    out = []
    for m in re.finditer(r"£\s?(\d[\d,]*(?:\.\d+)?)\s?(k|m|bn)?\b", text, flags=re.I):
        v = float(m.group(1).replace(",", ""))
        v *= {"k": 1e3, "m": 1e6, "bn": 1e9}.get((m.group(2) or "").lower(), 1)
        out.append(v)
    return out


def run(pdir, solutions=False):
    pdir = Path(pdir)
    memo = pdir / "solutions" / "memo.md" if solutions else pdir / "memo.md"
    p4 = pdir.parent / "p4_threshold"
    p4x = p4 / "solutions" / "threshold_solution.xlsx" if solutions else p4 / "starter.xlsx"
    rep = Report(f"claims B 5 - Recommendation memo   [{'SOLUTIONS' if solutions else 'your work'}]")
    if not rep.check(memo.exists(), "memo.md exists", "Write memo.md in the p5 folder (start from the template)."):
        return rep.summary()
    raw = memo.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<!--.*?-->", "", raw, flags=re.S)

    rep.section("Shape")
    rep.check("<!--" not in raw, "template comments removed", "Delete the <!-- ... --> prompts.")
    rep.check(not re.search(r"\[(you|date)\]", text), "placeholders filled", "Replace [you] and [date].")
    n = _words(text)
    rep.check(n <= WORD_LIMIT, f"length: {n} words (limit {WORD_LIMIT})",
              "One page. Cut adjectives and anything Daniel already knows; keep the numbers.")
    secs = _sections(text)
    for h in HEADINGS:
        body = next((b for k, b in secs.items() if h in k), None)
        rep.check(body is not None and _words(body) >= (10 if h == "decision" else 25),
                  f"section '{h}' present and written",
                  f"Keep a '## ...' heading containing '{h}' with at least a few sentences under it.")

    rep.section("Content")
    rep.check(bool(re.search(r"triage|human|handler (review|decides|decision)|reviewed by|not (auto|automatic)",
                             text, re.I)),
              "says who decides on a referral (the brief's ambiguity)",
              "Does the score send claims straight to the SIU, or rank them for a person who decides? Say which.")
    rep.check(bool(re.search(r"manual|current rules|existing rules", text, re.I)), "compared with the current rules",
              "The client's question is 'better than what we do now?': show the manual rules side by side.")
    rep.check(bool(re.search(r"\d\s?%", text)) and bool(_money(text)), "quantified (a hit rate and £ figures)",
              "Give the hit rate and the net savings, with £ and %.")
    rep.check(bool(re.search(r"capacity|\b120\b", text, re.I)), "SIU capacity addressed",
              "How many referrals a year does each option need against the SIU's 120?")
    mon = next((b for k, b in secs.items() if "monitoring" in k), "")
    rep.check(bool(re.search(r"monthly|quarterly|weekly|every \w+ months|annual", mon, re.I))
              and bool(re.search(r"\d", mon)),
              "monitoring has a frequency and a trigger level",
              "Say what is checked, how often, and the number that triggers action (e.g. hit rate below break-even).")
    rep.check(bool(re.search(r"label|unreferred|not referred|random sample|selection", mon, re.I)),
              "monitoring handles labels that only come from referred claims",
              "Once live, fraud is only confirmed on claims the SIU sees. How will you ever measure what the "
              "model missed?")
    fair = next((b for k, b in secs.items() if "fairness" in k), "")
    rep.check(bool(re.search(r"\bage\b", fair, re.I)) and bool(re.search(r"territor|postcode|location|area", fair, re.I)),
              "fairness names what is excluded (age, territory/postcode)",
              "Say which inputs were left out on fairness grounds, and why.")
    rep.check("garage" in fair.lower(), "fairness deals with the garage effect",
              "Your strongest feature is about the repairer, not the customer. Who carries the cost of that?")
    rep.check(bool(re.search(r"reason|explain", fair, re.I)), "explainability: what a referral comes with",
              "What does the handler (and the customer) get told when a claim is referred?")

    rep.section("Ties to your P4 calculator")
    if not p4x.exists():
        rep.info("P4 workbook not found - skipping the tie-out.")
        return rep.summary()
    nc = NamedCells(p4x)
    targets = [num(nc.get("model_net_savings")), num(nc.get("model_net_savings_per_year"))]
    targets = [abs(t) for t in targets if t]
    if not targets:
        rep.info("P4 net savings not filled or not cached - skipping the tie-out.")
        return rep.summary()
    money = _money(text)
    hit = any(abs(m - t) <= max(0.02 * t, 600) for m in money for t in targets)
    rep.check(hit, "memo quotes the model's net savings from your P4 calculator",
              "The memo's net savings should be the same figure your calculator gives (two-year or per year, "
              "rounding to £k is fine). If you changed the threshold since, update one or the other.")
    return rep.summary()
