# Synthetic data generation report v2

**Seed:** 42 · **Users:** 200 · **Items:** 116 · **Events:** 10,000
**Event period:** 2025-12-02T01:43:03+00:00 — 2026-11-27T19:37:40+00:00

## Provenance and preservation

All user rows were copied byte-for-byte from Task 05 v1; no real personal data, external API, or new user attributes were used. The item universe and metadata come from immutable catalog v4. Interactions are synthetic and marked `source=synthetic_v2`; no catalog values were modified.

## Event counts

| Event | Count | Share |
|---|---|---|
| like | 1500 | 15.0% |
| rating | 600 | 6.0% |
| save | 1200 | 12.0% |
| view | 6000 | 60.0% |
| visit | 700 | 7.0% |
Views are exposure, not positive preference. Like/save/visit are positive events; ratings remain numeric 1–5 and rating 3 is not automatically positive. Target counts were specified by Task 05.2 and met exactly.

## Candidate sampling and affinity formula

Candidate universe: 23,200 user-item pairs. Selected distinct view pairs: 6,000. Weighted without-replacement views: 5,820 (97.0%); exploration views: 180 (3.0%); coverage introductions attributable to exploration: 4. No equal-per-item allocation or uniform post-sampling thinning is used.
Affinity raw score = category relation (+1.65 preferred, +0.65 secondary, −1.75 disliked, 0 other) +0.42 for preferred region +0.32 for travel-style/category match + a small budget term only when fee has traceable provenance and is effective by the view timestamp + Gaussian noise σ=0.38. View weight is `exp(clip(0.62 × score, −4, 4))`; each user samples unique items sequentially without replacement. Three percent of exposure slots use uniform random exploration.
For positive labels, propensity is `sigmoid(intercept + slope × score)` with event-specific coefficients configured in code; weighted sampling without replacement selects exact task-level event quotas. Like/save/visit are capped at two positive follow-ups per pair. Ratings are selected from visited pairs and generated from affinity plus noise. Exact global event counts are design constraints, not empirical probabilities.

## Timestamp/session assumptions

Views are placed throughout the configured year with 10 days reserved for delayed outcomes. Likes/saves occur 2–120 minutes later in the same session (65% configured probability) or 1–7 days later in another session. Visits occur 2–96 hours later; ratings occur 1–72 hours after a visit. Delays that would exceed the configured end are prevented by view placement. Output is sorted by UTC timestamp.

## Feature availability and limitations

Dated, sourced prices influenced 131 selected exposures where the price effective date was not later than the candidate view. This assumes the published fee remains valid until superseded; there is no complete historical price time series. Missing price/duration is neutral, never zero. Catalog item counts are: Adventure 0, Resort 0, Food 1.
Synthetic preference rules are known by construction, so results are not evidence about real traveler behavior. Exact event totals, category skew, coverage randomness, style archetype assumptions, weak price coverage, and fixed taxonomy are limitations.

## Validation and analysis

Structural checks recomputed from v2 CSVs: 200 users, 10000 events, 6000 unique pairs, 116 exposed items; event targets match config and profile bytes match v1. V2 integrity validator: **PASS** (Errors=0; warnings=0). Statistical analysis: `scripts/audit_synthetic_data_v2.py`. No model was trained and no official split dataset was created.

## Visualization artifacts

PNG charts in `reports/figures/synthetic_v2/`: `01_event_type_distribution.png`, `02_user_activity_distribution.png`, `03_item_popularity_distribution.png`, `04_interactions_by_category.png`, `05_interactions_by_region.png`, `06_positive_pair_rate_by_relation.png`, `07_mean_rating_by_relation.png`, `08_user_item_matrix.png`, `09_timeline_event_distribution.png`, `10_v1_v2_key_metric_comparison.png`.

## Preferred next-stage dataset

Use `data/processed/synthetic_v2/` for downstream split design after review. Retain v1 unchanged as a legacy comparison only.
