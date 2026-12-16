# Synthetic data deep audit v2

**Seed:** 42 · **Users:** 200 · **Items:** 116 · **Events:** 10,000 · **Pairs:** 6,000

## Generation mechanism

The full candidate universe is 23,200 user-item pairs. Per-user exposure slots vary with trip duration and seeded noise. Each user's unique item views are drawn sequentially without replacement using weight `exp(clip(0.62 × affinity, −4, 4))`; 5,820 views (97.0%) are weighted and 180 are random exploration (3.0%). The candidate pool is not uniformly thinned after this step. There is no per-item coverage quota.
Affinity adds preferred / secondary / disliked / other category contributions (+1.65 / +0.65 / −1.75 / 0), preferred region (+0.42), style-category match (+0.32), a small budget adjustment only for provenance-backed fees effective by the view timestamp, and Gaussian noise (σ=0.38). Event selection uses exact task totals, but pair inclusion is weighted without replacement by a sigmoid of affinity. Like/save/visit positive events are capped at two per pair. Ratings are sampled among visited pairs, then generated from affinity plus noise.

## Integrity and pair analysis

There are 6,000 unique pairs and 1.667 events/pair on average; matrix density 25.86%, sparsity 74.14%. Views occur exactly once per pair and precede follow-ups. Visits follow views by 2–96 hours; ratings follow visits by 1–72 hours. All 116 items happened to receive exposure; this is an observed outcome, not a forced guarantee.

| Preference relation | Pairs | Positive pair rate | Mean rating |
|---|---|---|---|
| preferred | 3065 | 52.8% | 4.30 |
| secondary | 746 | 46.2% | 3.71 |
| disliked | 137 | 18.2% | 2.33 |
| other | 2052 | 39.3% | 3.36 |
Preferred positive-pair rate is 52.79%; secondary 46.25%; disliked 18.25%; other 39.28%. Disliked rate is lower than preferred as intended. Preferred mean rating is 4.30; nonpreferred mean 3.47. Ratings are not converted into binary positives.

## Popularity and exploration

Popularity CV 0.194; Gini 0.109; top-10 item share 11.78%. Weighted exposure reaches 116 distinct items with 28–68 weighted views/item; exploration reaches 87. Exploration introduced 4 item(s) that had not yet appeared in an earlier view, and 0 item(s) appeared only through exploration. The largest exploration count is 5 for VN0100 (10.6% of that item's views); no individual item was assigned a coverage quota.

## Category, region and archetype behavior

Category event counts: `{'entertainment': 717, 'nature': 2833, 'spiritual': 1052, 'culture': 4203, 'beach': 1119, 'food': 76}`. Region event counts: `{'Nam': 3144, 'Bắc': 3650, 'Trung': 3206}`. Preferred-category exposure is measured in pair rows; source/category supply affects what can match.

| Archetype | Users | Events | Positive-event share | Preferred-category pair share | Mean rating |
|---|---|---|---|---|---|
| Adventure seeker | 17 | 858 | 30.7% | 21.1% | 3.63 |
| Beach lover | 16 | 775 | 33.3% | 40.9% | 3.81 |
| Budget traveler | 19 | 972 | 36.5% | 80.8% | 4.20 |
| Culture explorer | 31 | 1560 | 35.4% | 72.9% | 4.19 |
| Entertainment seeker | 12 | 631 | 33.3% | 35.8% | 3.92 |
| Family traveler | 25 | 1247 | 34.2% | 56.4% | 4.05 |
| Food explorer | 16 | 741 | 32.1% | 14.2% | 3.48 |
| Luxury traveler | 14 | 696 | 31.0% | 29.3% | 3.36 |
| Mixed-interest traveler | 16 | 810 | 36.3% | 82.1% | 4.14 |
| Nature lover | 21 | 1049 | 34.5% | 52.9% | 4.03 |
| Spiritual traveler | 13 | 661 | 34.0% | 46.7% | 3.98 |
Food explorer and Adventure seeker profiles have limited matching catalog supply (food=1, adventure=0). They can still select secondary/other items, but recommendation quality for absent categories cannot be measured and food evaluation is underpowered.

## Findings

- **PASS:** weighted without-replacement exposure sampling, exact task event totals, one view per pair, deterministic seed, profile preservation, and temporal order.
- **PASS:** preferred > secondary > disliked positive-pair rates and preferred mean ratings exceed nonpreferred, without treating rating 3 as positive.
- **WARNING:** exact event totals are imposed by task specification. Event type quotas are therefore conditional totals; affinity changes which pairs receive each type, not the global proportion.
- **WARNING:** all items were exposed in this realization, but no coverage guarantee exists; later seeds/catalogs may have cold items. Exploration is globally capped at the configured share and is not boosted to any per-item quota.
- **WARNING:** popularity is synthetic preference-weighted exposure and not measured real-world demand.
- **WARNING:** category coverage is structurally limited: food=1, adventure=0, resort=0.
- **LIMITATION:** profile preference fields drive affinity and therefore are not independent ground-truth labels for offline evaluation.
