# Evaluation protocol audit

## Implementation and protocol definitions

Task 06 used all train user-item pairs (any event, including view) as the candidate exclusion set. The user scoring profile and CF matrix use only train like/save/visit positives; ratings and views do not contribute positive preference. For each protocol here, candidate exclusions and eligible ranking targets use the same rule. Raw positive target events/pairs remain counted before exclusion, and excluded target counts are explicit; ranking metrics are computed on eligible target pairs only.

| Protocol | Candidate items removed per user | Ground truth eligible for ranking |
|---|---|---|
| A — seen-positive exclusion | Items with train like/save/visit | Validation/test positives on candidate-eligible items; targets on train-positive items retained in raw counts and reported as excluded |
| B — seen-any-event exclusion | Items with any train event, including view | Validation/test positives on candidate-eligible items; targets on any train-seen item reported as excluded |

## Content-Based protocol comparison at K=10

| Partition | Protocol | Positive events before | After | Excluded events | Users evaluated | NDCG@10 | Recall@10 | Precision@10 | MAP@10 |
|---|---|---|---|---|---|---|---|---|---|
| validation | A_seen_positive | 897 | 895 | 2 | 193 | 0.0881 | 0.1304 | 0.0482 | 0.0416 |
| validation | B_seen_any_event | 897 | 878 | 19 | 192 | 0.0927 | 0.1358 | 0.0484 | 0.0452 |
| test | A_seen_positive | 505 | 505 | 0 | 174 | 0.0519 | 0.0988 | 0.0241 | 0.0235 |
| test | B_seen_any_event | 505 | 505 | 0 | 174 | 0.0620 | 0.1198 | 0.0293 | 0.0277 |

The 19 validation positive events affected by Protocol B are **19 event rows across 18 user-item pairs**. Protocol A excludes only 2 positive event rows from train-positive pairs; Protocol B excludes 19 because prior views also remove those pairs. Protocol B reduces users with an eligible positive target from 193 to 192.

At pair level, 16 had only prior views and 2 also had a prior train positive. These 18 pairs account for 19 target event rows: 17 on view-only pairs and 2 on previously-positive pairs. One view-only pair has two validation positive outcomes. There were no other prior-event categories. See `reports/excluded_validation_positives_audit.csv` for pair-level event types and timestamps.

The raw 897 validation positive events are not silently dropped: Protocol A retains 895 eligible events and reports 2 excluded; Protocol B retains 878 and reports 19 excluded. Unique target pairs are tracked separately in the comparison CSV. Test has no positive target event on any train-seen pair in this split.

## Protocol interpretation

Protocol A answers “rank items without prior positive feedback” while allowing an item previously viewed to remain recommendable. Protocol B answers “rank items not previously exposed at all.” Both are valid but evaluate different tasks. Protocol B reproduces the Task 06 implementation. For post-exposure engagement prediction, B is too restrictive because previously viewed items may be the outcome of interest; for novel-item recommendation, B is appropriate.

Results are computed with identical train models and fixed Task 06 parameters; no test tuning occurred. See `reports/evaluation_protocol_comparison.csv` for all five model variants and K=5/10.
