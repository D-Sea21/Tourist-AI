# Synthetic data generation report — Task 05

**Seed:** 42  
**Users:** 200  
**Interactions:** 10000  
**Timestamp range:** 2025-12-02T04:47:01+00:00 — 2026-12-01T19:30:28+00:00

## Summary

- Items: 116; items with at least one interaction: 116; users without interactions: 0.
- Interaction event mix: `{"view": 0.6, "like": 0.15, "rating": 0.06, "save": 0.12, "visit": 0.07}`.
- Rating events: 600; mean rating: 3.64 if available.
- Interactions/user: min 20, median 51, max 76.
- Interactions/item: min 44, median 86, max 128.

## Distributions

The complete distributions are also in `reports/synthetic_users_distribution.csv`, `reports/synthetic_interactions_distribution.csv`, and `reports/synthetic_item_popularity.csv`.
### User archetypes

| Category / value | Count | Share |
|---|---:|---:|
| Adventure seeker | 17 | 8.5% |
| Beach lover | 16 | 8.0% |
| Budget traveler | 19 | 9.5% |
| Culture explorer | 31 | 15.5% |
| Entertainment seeker | 12 | 6.0% |
| Family traveler | 25 | 12.5% |
| Food explorer | 16 | 8.0% |
| Luxury traveler | 14 | 7.0% |
| Mixed-interest traveler | 16 | 8.0% |
| Nature lover | 21 | 10.5% |
| Spiritual traveler | 13 | 6.5% |

### Interaction event types

| Category / value | Count | Share |
|---|---:|---:|
| like | 1500 | 15.0% |
| rating | 600 | 6.0% |
| save | 1200 | 12.0% |
| view | 6000 | 60.0% |
| visit | 700 | 7.0% |

### Interacted item categories

| Category / value | Count | Share |
|---|---:|---:|
| beach | 1155 | 11.6% |
| culture | 4101 | 41.0% |
| entertainment | 692 | 6.9% |
| food | 87 | 0.9% |
| nature | 2908 | 29.1% |
| spiritual | 1057 | 10.6% |

### Interacted item regions

| Category / value | Count | Share |
|---|---:|---:|
| Bắc | 3609 | 36.1% |
| Nam | 3192 | 31.9% |
| Trung | 3199 | 32.0% |

### Ratings

| Category / value | Count | Share |
|---|---:|---:|
| 1 | 17 | 2.8% |
| 2 | 68 | 11.3% |
| 3 | 181 | 30.2% |
| 4 | 182 | 30.3% |
| 5 | 152 | 25.3% |


## Item feature mapping and missing metadata

Only 3 items have a dated, sourced price eligible for the soft budget signal; 0 have duration, and 27 have coordinates. Unknown price/duration is not treated as zero or as a match. The feature mapping preserves each item's verification status and price status. Secondary prices without effective dates are not treated as current and are excluded from budget scoring.

## Generation assumptions

Users are fictional archetypes with correlated category/region interests, budget and travel style. Each user has 1–3 preferred categories, 0–2 secondary/disliked categories, 1–3 regions, a 1–7 day trip, and varied budget/group/season/style. User-item affinity is probabilistic: interests and region give soft weight, dated sourced prices give only a weak budget signal, and random noise preserves serendipity. Every chosen item first receives a view; optional like/save/visit/rating events follow it. Ratings depend noisily on category fit, region and a broad baseline, so they are not deterministic labels.

## Leakage and temporal split

Every event timestamp is after the synthetic profile creation time and within the configured 12-month window. Rows are sorted chronologically. These timestamps support a future temporal split, but Task 07 must define the cutoff and keep the held-out future events separate from profile/event aggregates used for training. User profile preferences are generation inputs and should not be treated as interaction-derived labels or evaluation ground truth.

## Bias and limitations

Synthetic behavior is illustrative, not survey data or a model of real Vietnamese travelers. Catalog imbalance (many culture/nature items, only one food item, no adventure/resort items) carries into interaction category counts. Missing metadata reduces what can be simulated; popularity is generated from stochastic affinity and does not represent real-world demand. User profiles deliberately vary and do not constrain interactions to preferred categories.

## Validation

Result: **PASS**, 0 errors, 0 warnings.
