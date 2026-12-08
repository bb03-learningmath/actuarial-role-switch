"""Reinsurance track B extras: a stochastic catastrophe event set and a reinsurer's
quote for two alternative programmes, plus the 2026 plan assumptions used for the
net result.

Adds files only; it never changes an existing output. Its randomness comes from its
own stream, np.random.default_rng([seed, 102]), so the core data and the track A
extras are untouched.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

STREAM = 102

# ---------------------------------------------------------------- cat event set
N_EVENTS = 2000
TOTAL_RATE = 1.20            # expected cat events a year (any size in the set)
EVENT_XM = 500_000.0         # smallest event in the set (gross, 2026 money)
EVENT_ALPHA = 1.85
EVENT_CAP = 25_000_000.0
PERILS = [("Flood", 0.45), ("Windstorm", 0.30), ("Hail", 0.20), ("Freeze", 0.05)]
TERRITORIES = ["T1", "T2", "T3", "T4", "T5", "T6"]
TERR_W = [0.15, 0.20, 0.20, 0.20, 0.15, 0.10]

# ---------------------------------------------------------------- 2026 plan (all GBP)
PLAN = [
    ("gross_earned_premium", 44_890_000, "2026 plan GEP (= GNPI / 0.8)"),
    ("qs_cession", 0.20, "quota share cession (unchanged in every structure)"),
    ("qs_ceding_commission", 0.275, "on ceded premium"),
    ("expense_ratio", 0.27, "cedant's own expenses as % of gross earned premium"),
    ("attritional_loss_ratio", 0.49, "gross losses other than large (>= 450k as-if) and cat losses, % of GEP; treat as fixed"),
    ("plan_gross_loss_ratio", 0.68, "all gross losses incl. large and cat, % of GEP"),
]

QUOTE = {
    "quote_from": "Halden Re (lead reinsurer)",
    "date": "2026-03-02",
    "period": "Losses occurring 1 Jan 2027 - 31 Dec 2027 (priced at 2026 cost levels; firm until 30 April 2026)",
    "currency": "GBP",
    "basis_note": "Quota share 20% unchanged and outside this quote. Per-risk XoL: the QS inures to the benefit "
                  "of the XoL, as now. Cat XoL: retention and limit 'each and every event' - basis to be agreed.",
    "programmes": {
        "X": {
            "name": "Programme X: wide per-risk + cat occurrence",
            "per_risk": [{"layer": "7m xs 1m", "retention": 1_000_000, "limit": 7_000_000,
                          "reinstatements": [1.00, 1.00], "deposit_premium": 1_600_000}],
            "cat": {"type": "occurrence", "retention": 3_000_000, "limit": 8_000_000,
                    "reinstatements": [1.00], "deposit_premium": 300_000},
        },
        "Y": {
            "name": "Programme Y: high per-risk + cat aggregate",
            "per_risk": [{"layer": "5m xs 3m", "retention": 3_000_000, "limit": 5_000_000,
                          "reinstatements": [0.00], "deposit_premium": 450_000}],
            "cat": {"type": "aggregate", "retention": 6_000_000, "limit": 10_000_000,
                    "reinstatements": [], "deposit_premium": 220_000,
                    "note": "annual aggregate of all cat events in the year; no reinstatement"},
        },
    },
    "current_for_reference": {
        "name": "Current 2026 programme (renewal as is)",
        "per_risk": [{"layer": "2m xs 1m", "retention": 1_000_000, "limit": 2_000_000,
                      "reinstatements": [1.00, 0.50], "deposit_premium": 1_350_000},
                     {"layer": "5m xs 3m", "retention": 3_000_000, "limit": 5_000_000,
                      "reinstatements": [0.00], "deposit_premium": 450_000}],
        "cat": None,
    },
}

QUOTE_MD = """# Halden Re: indicative quote, Corvane Motor 2027 renewal

From: Halden Re (lead reinsurer), via broker. Dated 2 March 2026. Firm until 30 April 2026.
Period: losses occurring 1 Jan 2027 - 31 Dec 2027. All amounts GBP, priced at 2026 cost levels.

The 20% quota share is unchanged and outside this quote. As now, **the QS inures to the benefit of the
per-risk XoL** (retentions and limits apply to Corvane's 80% share of each Loss).

## Programme X: wide per-risk + cat occurrence
| Cover | Retention | Limit | Reinstatements | Deposit premium |
|---|---|---|---|---|
| Per-risk XoL | 1,000,000 | 7,000,000 | 2 @ 100% | 1,600,000 |
| Cat XoL, each and every event | 3,000,000 | 8,000,000 | 1 @ 100% | 300,000 |

## Programme Y: high per-risk + cat aggregate
| Cover | Retention | Limit | Reinstatements | Deposit premium |
|---|---|---|---|---|
| Per-risk XoL | 3,000,000 | 5,000,000 | 1 free | 450,000 |
| Cat aggregate XoL (sum of all cat events in the year) | 6,000,000 | 10,000,000 | none | 220,000 |

## For reference: renewing the current programme as is
| Cover | Retention | Limit | Reinstatements | Deposit premium |
|---|---|---|---|---|
| Per-risk Layer 1 | 1,000,000 | 2,000,000 | 1 @ 100%, 1 @ 50% | 1,350,000 |
| Per-risk Layer 2 | 3,000,000 | 5,000,000 | 1 free | 450,000 |
| Cat | none | | | |

Reinstatement premiums are pro rata to amount only (no time adjustment), on the deposit premium.
*Cat XoL: retention and limit "each and every event". Whether they apply to 100% of the event loss or to
Corvane's retained share after the QS is to be agreed in the wording.*
"""


def build_event_set(rng) -> pd.DataFrame:
    n = N_EVENTS
    u = rng.random(n)
    loss = np.minimum(EVENT_XM * u ** (-1 / EVENT_ALPHA), EVENT_CAP)
    w = rng.gamma(2.0, 1.0, n)
    rate = w / w.sum() * TOTAL_RATE
    peril = rng.choice([p for p, _ in PERILS], n, p=[w_ for _, w_ in PERILS])
    terr = rng.choice(TERRITORIES, n, p=TERR_W)
    ev = pd.DataFrame({"peril": peril, "territory": terr,
                       "annual_rate": rate.round(8), "event_loss": np.round(loss, -3)})
    ev = ev.sort_values("event_loss", ascending=False, kind="stable").reset_index(drop=True)
    ev.insert(0, "event_id", [f"EV{i:04d}" for i in range(1, n + 1)])
    return ev


def build(ctx):
    out = ctx["out"] / "reinsurance"
    out.mkdir(exist_ok=True)
    rng = np.random.default_rng([ctx["seed"], STREAM])
    build_event_set(rng).to_csv(out / "cat_event_set.csv", index=False)
    (out / "reinsurer_quote_2027.json").write_text(json.dumps(QUOTE, indent=2))
    (out / "reinsurer_quote_2027.md").write_text(QUOTE_MD)
    pd.DataFrame(PLAN, columns=["item", "value", "note"]).to_csv(out / "plan_2026_assumptions.csv", index=False)
