# Synthetic benchmark readiness

## Proposed temporal split candidates

| Train cutoff | Test start | Partition | Events | Users | Items | Cold users vs train | Cold items vs train | No train history | Positive events on pairs viewed in train |
|---|---|---|---|---|---|---|---|---|---|
| 2026-06-01 | 2026-09-01 | train | 5035 | 200 | 116 | 0 | 0 | 0 | 0 |
| 2026-06-01 | 2026-09-01 | validation | 2605 | 200 | 116 | 0 | 0 | 0 | 12 |
| 2026-06-01 | 2026-09-01 | test | 2360 | 200 | 116 | 0 | 0 | 0 | 0 |
| 2026-07-01 | 2026-10-01 | train | 5908 | 200 | 116 | 0 | 0 | 0 | 0 |
| 2026-07-01 | 2026-10-01 | validation | 2610 | 200 | 116 | 0 | 0 | 0 | 19 |
| 2026-07-01 | 2026-10-01 | test | 1482 | 199 | 116 | 0 | 0 | 0 | 0 |
| 2026-08-01 | 2026-10-01 | train | 6778 | 200 | 116 | 0 | 0 | 0 | 0 |
| 2026-08-01 | 2026-10-01 | validation | 1740 | 200 | 116 | 0 | 0 | 0 | 14 |
| 2026-08-01 | 2026-10-01 | test | 1482 | 199 | 116 | 0 | 0 | 0 | 0 |

## Recommendation

Use the `2026-07-01 / 2026-10-01` candidate for an initial temporal evaluation if per-partition counts and cold-start rates meet downstream minimums. This yields approximately 59% train, 26% validation, and 15% test by event count. Use strict UTC boundaries: train `< 2026-07-01`, validation `[2026-07-01, 2026-10-01)`, test `>= 2026-10-01`. Do not persist or use a split until the downstream task defines its evaluation unit.
For ranking new item recommendations, exclude or separately report test positive events on user-item pairs that already had a train view. For engagement prediction after exposure, those are valid outcomes and should be retained with view history treated as prior exposure. Construct user/item popularity and all interaction-derived features using train rows only.

## Leakage audit

- Users' category/region preferences are synthetic generation inputs. They are not independent labels for evaluating whether a model discovers true tastes.
- Never use validation/test interactions or ratings in train features, popularity counts, normalization, or hyperparameter fitting.
- Current catalog v4 contains verification/price observations after much of the simulated event period. Use static text/category only if treated as timeless, and exclude time-varying price/status/open-hours unless a point-in-time snapshot proves it was available then.
- Generation has known propensity rules; evaluating against its generated labels measures recovery of these rules, not external user behavior.

## Cold-start readiness

In the realized v2 all 116 items and 200 users appear, but random exploration is limited to 3.0% and future seeds are not guaranteed coverage. For a new-user protocol, hold out entire user IDs from fitting, initialize from permitted synthetic profile fields, and report separately from warm-user results. For a new-item protocol, hold out item IDs completely from train interactions and rely on metadata only; because verification and category coverage are incomplete, label such results as synthetic metadata cold-start and show feature-missingness strata.
Adventure-seeking preferences have 0 matching adventure items; food has 1. Do not interpret low recommendation quality for these groups as a model-only failure: catalog support may be absent or extremely thin.

## Benchmark recommendation

V2 is the preferred synthetic dataset for the next pipeline/evaluation-design stage because its exposure and positive labels are preference-conditioned and event chronology is more plausible than v1. Keep v1 for reproducibility comparison only. Neither version is a real-world benchmark; external validation remains necessary.
