# actuarial-role-switch

These are practice tracks for actuarial and analytics roles. All of them share one **synthetic** motor insurer, *Harbourline Motor*, so the data, people and context carry over between tracks.

| Track | Folder | Status |
|---|---|---|
| Claims & underwriting analytics | [`claims-analytics/`](claims-analytics/README.md) | Variant A (claims MI and outliers) and Variant B (fraud referral model), 5 problems each |

- **Shared data:** [`data/README.md`](data/README.md). It's generated with a fixed seed, and the CSVs are committed.
- **Checker:** run from the repo root. Add `--solutions` to run it on the model answer.

  ```bash
  python check.py <track> <variant> <n>
  ```

- **Setup:**

  ```bash
  pip install -r requirements.txt
  ```

  Then follow the track README.

Everything here is fictional. Harbourline Motor and every person named in the briefs are invented.
