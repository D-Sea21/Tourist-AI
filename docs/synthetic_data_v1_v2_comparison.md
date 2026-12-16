# Synthetic data v1 vs v2 comparison

Metrics are computed directly from the versioned CSVs; v1 artifacts were not modified. V2 reuses the exact v1 user profiles and catalog v4.

| Metric | V1 | V2 |
|---|---|---|
| Users | 200 | 200 |
| Items | 116 | 116 |
| Events | 10000 | 10000 |
| Unique user-item pairs | 6000 | 6000 |
| Density | 0.25862068965517243 | 0.25862068965517243 |
| Sparsity | 0.7413793103448276 | 0.7413793103448276 |
| Events per pair | 1.6666666666666667 | 1.6666666666666667 |
| Popularity CV | 0.18721495666746285 | 0.19351568411888478 |
| Popularity Gini | 0.10525 | 0.1094344827586207 |
| Top 10 item share | 0.1169 | 0.1178 |
| Preferred positive-pair rate | 0.47449470644850816 | 0.5278955954323001 |
| Non-preferred positive-pair rate | 0.4706902532084634 | 0.4006814310051107 |
| Disliked positive-pair rate | 0.5 | 0.18248175182481752 |
| Preferred mean rating | 3.9391025641025643 | 4.304843304843305 |
| Non-preferred mean rating | 3.3159722222222223 | 3.465863453815261 |
| Timestamp span | 2025-12-02T04:47:01+00:00 — 2026-12-01T19:30:28+00:00 | 2025-12-02T01:43:03+00:00 — 2026-11-27T19:37:40+00:00 |
| Unique sessions | 6000 | 8231 |

## Interpretation

- V2 keeps 200 byte-identical user profiles, targets the same event totals, and uses 6,000 distinct exposure pairs.
- V1 positive labels are near preference-neutral; V2 positive-pair rate is 52.8% on preferred pairs, 40.1% on nonpreferred pairs, and 18.2% on disliked pairs.
- V2 popularity CV is 0.194 and top-10 share 11.78%; its variation comes from weighted user-item exposure, not real-world demand.
- V1 can be retained for ingestion/legacy reproduction only; v2 is the better synthetic preference benchmark candidate, with disclosed simulation limits.
