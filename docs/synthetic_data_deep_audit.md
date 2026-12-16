# Synthetic data deep audit — Task 05.1

**Audit inputs:** seed 42; 200 users; 10,000 interactions; 116 v4 items.  
**Event period:** 2025-12-02T04:47:01+00:00 through 2026-12-01T19:30:28+00:00.  
**Scope:** read-only analysis; no generator/config/catalog/data regeneration or modification.

## Executive result

The CSVs pass basic integrity and chronology checks, and the generator does use user-specific weighted candidate sampling. The final pair sample is uniform over candidate pairs, so observed item counts reflect candidate-pool exposure; the unsaved pool prevents measuring any attenuation. Positive events, however, are assigned uniformly and show almost no preference separation. The dataset is suitable for pipeline and split mechanics, with caution; it is not a strong ground-truth benchmark for preference recovery.

## Mechanism findings from source code and realized data

| Check | Finding | Evidence in code/data | Status |
|---|---|---|---|
| Does code force every item to have interactions? | It forces each item into the candidate-pair pool (`covered` / `uncovered`), but does not guarantee each survives final view sampling. | `covered` block appends one random-user pair per missing item; `rng.shuffle(pair_sessions)` and `pair_sessions[:quota['view']]` can drop it. In this realization all 116 items appear, minimum 44 events. | WARNING |
| Are interactions evenly distributed by item? | No. The realized distribution remains nonuniform. | Item counts 44–128, mean 86.2, CV 18.7%; top 10 share 11.69%. | PASS (synthetic variation present) |
| Does sampling remove popularity variation? | It samples uniformly over candidate pairs, not evenly per item; expected item proportions follow the candidate pool. The magnitude of any attenuation is unknown. | Candidate pool is not saved, so there is no before/after comparison; selected views are one per pair and extras are random. | WARNING |
| Do user preferences affect sampled item pairs? | Yes, category/region/eligible price/style affect pair weights; deduplication and final uniform sampling weaken the effect. | `score` includes preferred/secondary/disliked category, region, price and one style branch before weighted `rng.choices`. | PASS with caveat |
| Do user preferences affect positive labels? | Not through event assignment. | Like/save/visit quotas are assigned to independently shuffled indices from the selected pair list. | ISSUE |
| Are there repeated events on user-item pairs? | Different event types often share a pair; same event type does not repeat. | 6,000 pairs; 3,145 have >1 event; 2,855 have one; mean 1.67 events/pair; max 5. | WARNING |

### Popularity concentration

Unique user-item pairs: **6,000**. Top 10 items account for **11.69%** of all events (uniform reference: 8.62%); item-count coefficient of variation is **18.7%**, Gini **0.105**.

#### Top 10 items

| Item ID | Name | Events | Share | Category | Region |
|---|---|---|---|---|---|
| VN0008 | Rừng thông bản Áng | 128 | 1.28% | nature | Bắc |
| VN0096 | Lăng Tự Đức | 125 | 1.25% | culture | Trung |
| VN0051 | Vườn Quốc Gia Chư Mom Ray | 120 | 1.20% | nature | Trung |
| VN0001 | Cánh đồng Mường Than | 119 | 1.19% | nature | Bắc |
| VN0003 | Thác Tình Yêu | 119 | 1.19% | nature | Bắc |
| VN0067 | Khu di tích Truông Bồn | 118 | 1.18% | culture | Trung |
| VN0029 | Vườn quốc gia U Minh Thượng | 111 | 1.11% | nature | Nam |
| VN0068 | Đền Thánh Mẫu Liễu Hạnh | 111 | 1.11% | culture | Trung |
| VN0020 | Chùa Côn Sơn | 110 | 1.10% | culture | Bắc |
| VN0005 | Vườn quốc gia Cúc Phương | 108 | 1.08% | nature | Bắc |
#### Bottom 10 items

| Item ID | Name | Events | Share | Category | Region |
|---|---|---|---|---|---|
| VN0026 | Nhà thờ Bác Trạch | 44 | 0.44% | spiritual | Bắc |
| VN0049 | Chùa Linh Thứu | 53 | 0.53% | spiritual | Nam |
| VN0011 | Biển Bãi Cháy | 55 | 0.55% | beach | Bắc |
| VN0116 | Chùa Giác Lâm | 56 | 0.56% | spiritual | Nam |
| VN0036 | Biển Mũi Nai | 57 | 0.57% | beach | Nam |
| VN0114 | Nhà thờ Đức Bà Sài Gòn | 59 | 0.59% | spiritual | Nam |
| VN0047 | Chùa Tôn Thạnh | 60 | 0.60% | spiritual | Nam |
| VN0022 | Công viên Hạ Long | 60 | 0.60% | entertainment | Bắc |
| VN0027 | Chùa cổ Bồ Đà | 62 | 0.62% | spiritual | Bắc |
| VN0017 | Đền Hùng | 62 | 0.62% | culture | Bắc |
## User-item matrix and repeated events

- Possible cells: 23,200; observed unique pairs: 6,000; density: **25.86%**; sparsity: **74.14%**.
- Events per unique pair: mean **1.667**; pair event-count distribution: `{1: 2855, 2: 2368, 3: 703, 4: 70, 5: 4}`.
- Pairs with a view: 6,000/6,000. Pairs with at least one positive event (like/save/visit): 2,836/6,000 (47.27%). Pairs with both view and positive: 2,836 (47.27%).
- View is counted only as exposure/implicit activity, not positive preference. Ratings are reported separately; rating 3 is not reclassified.
- Unique items/user: min 12, median 30.0, mean 30.00, max 45.
- Unique users/item: min 30, median 53.0, mean 51.72, max 72.
- Positive events: 3,400/10,000 (34.0%); ratings: 600 (mean 3.64). Positive-event share per user averages 33.7% (range 18.4%–45.9%); per item averages 33.8%.

## User preference and archetype bias

Positive-pair rate is number of pairs with at least one like/save/visit divided by pairs in that profile/category relation. Positive-event count is not merged with rating.

| Relation | Pairs | Positive pair rate | Positive event count | Positive events/pair | Mean rating |
|---|---|---|---|---|---|
| preferred | 3117 | 47.45% | 1776 | 0.570 | 3.94 |
| secondary | 822 | 46.84% | 457 | 0.556 | 3.51 |
| disliked | 204 | 50.00% | 124 | 0.608 | 2.43 |
| other | 1857 | 46.85% | 1043 | 0.562 | 3.33 |
Preferred-category exposure is 52.05% of all event rows, above 35.49% expected if each user sampled uniformly from the full catalog; this shows preference-linked item-pair selection survives the thinning. Disliked-category exposure is 3.49% versus 7.41% under that same uniform baseline. But positive-pair rates are 47.45% on preferred pairs, 47.07% on all nonpreferred pairs, and 50.00% on disliked-only pairs. So profile preferences affect exposure/category composition, while dislikes do not suppress positive event assignment. Ratings are more preference-aligned (mean 3.94 preferred vs 3.32 nonpreferred) because the rating formula directly uses profile categories.

Archetypes differ in exposure composition, but positive-event share is mostly similar because quotas are randomly assigned. Adventure and food archetypes have weak expression against this catalog: there are no adventure items and only one food item.

| Archetype | Users | Events | Pairs | Positive events / all | Preferred-category pairs | Mean unique items/user | Mean rating |
|---|---|---|---|---|---|---|---|
| Adventure seeker | 17 | 888 | 522 | 35.4% | 19.5% | 30.7 | 3.19 |
| Beach lover | 16 | 747 | 446 | 35.1% | 44.4% | 27.9 | 3.97 |
| Budget traveler | 19 | 1002 | 602 | 32.3% | 83.7% | 31.7 | 4.03 |
| Culture explorer | 31 | 1530 | 919 | 33.9% | 73.2% | 29.6 | 3.71 |
| Entertainment seeker | 12 | 515 | 320 | 31.3% | 35.3% | 26.7 | 3.32 |
| Family traveler | 25 | 1254 | 767 | 33.7% | 57.4% | 30.7 | 3.50 |
| Food explorer | 16 | 851 | 504 | 34.0% | 16.1% | 31.5 | 3.57 |
| Luxury traveler | 14 | 675 | 409 | 34.5% | 30.1% | 29.2 | 3.48 |
| Mixed-interest traveler | 16 | 841 | 499 | 34.8% | 80.4% | 31.2 | 3.86 |
| Nature lover | 21 | 1056 | 626 | 34.9% | 52.1% | 29.8 | 3.51 |
| Spiritual traveler | 13 | 641 | 386 | 33.2% | 40.4% | 29.7 | 3.67 |
### Interaction distribution by category

| Category | Events | Share |
|---|---|---|
| beach | 1155 | 11.6% |
| culture | 4101 | 41.0% |
| entertainment | 692 | 6.9% |
| food | 87 | 0.9% |
| nature | 2908 | 29.1% |
| spiritual | 1057 | 10.6% |
### Interaction distribution by region

| Region | Events | Share |
|---|---|---|
| Bắc | 3609 | 36.1% |
| Nam | 3192 | 31.9% |
| Trung | 3199 | 32.0% |
### Rating distribution (separate from positive events)

| Rating | Count | Share of ratings |
|---|---|---|
| 1 | 17 | 2.8% |
| 2 | 68 | 11.3% |
| 3 | 181 | 30.2% |
| 4 | 182 | 30.3% |
| 5 | 152 | 25.3% |
## Time order and leakage

- Malformed timestamps: **0**; events before user creation: **0**; pair/session chronology issues: **0**.
- Every observed pair has a view first, all pair events share one session, and there is at most one of each event type per pair.
- Suggested future temporal split: train events before **2026-09-01 00:00 UTC** (7,452); test events on/after cutoff (2,548). This is roughly the last quarter held out. Do not construct training user aggregates from test events; build interaction features strictly from train and tune cutoff only on train/validation.
- The split is feasible on event timestamps. Static catalog content may be used only if historically appropriate; v4's observation/verification dates are after many generated events, so current prices/status or other changing fields need a point-in-time snapshot or exclusion to avoid temporal leakage.
- Profile preferences are inputs to the generator, not independent ground truth. Do not evaluate recovery of those same fields as if they were held-out observed preferences.

## Findings and impact

### WARNING — Final sampling is uniform over candidate pairs, so popularity is an exposure count and its attenuation cannot be quantified from saved outputs.

**Evidence:** Candidate pairs are selected with user-specific affinity weights, then shuffled and uniformly thinned to the view quota. A uniform sample preserves candidate-pool item proportions in expectation; it is not an equal-per-item quota. Each retained pair gets one view and follow-up types are random. Observed item counts are 44–128 (mean 86.2, CV 18.7%); top ten receive 11.69% of events versus 8.62% under equal counts. The unsampled candidate pool was not saved, so the amount of attenuation relative to weighted propensity cannot be measured. Counts are synthetic exposure, not real demand.

**Model impact:** Popularity: count retains candidate-pool exposure differences but is not external demand; the unsaved pool prevents calibration of the sampling effect. Content-based: preference signal is present in which pairs enter the candidate pool, but views are exposure rather than positive preference. Collaborative filtering: positives remain weak regardless of exposure because follow-up labels are random.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### ISSUE — Positive event assignment is not preference-conditioned.

**Evidence:** Observed positive-pair rate is 47.4% on preferred-category pairs versus 47.1% on all other pairs; disliked-only pairs are 50.0%. Source code assigns each event quota to random selected pair indices, independently by event type. Ratings do have a weak/noisy preference signal (mean 3.94 on preferred-category pairs versus 3.32 elsewhere), but they are separate from positive events.

**Model impact:** Popularity: positive-event counts are nearly preference-neutral. Content-based: recommendations trained on like/save/visit do not consistently reward user-item content fit. Collaborative filtering: positive implicit labels are near-random conditional on sampled exposures, so learned user-item affinity is weak. Ratings retain a modest profile-derived signal, with leakage risk if synthetic profile fields are also evaluation targets.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### WARNING — Every item is deliberately represented in candidate pairs, but final view sampling is not a hard postcondition.

**Evidence:** Generator explicitly computes uncovered catalog items and appends one random-user pair for each. It then samples 6,000 view pairs uniformly from the full pool, so an appended pair could in principle be omitted. In this realized CSV every item has activity (minimum 44 events), but the mechanism does not guarantee that for arbitrary seed/config/catalog.

**Model impact:** Popularity: active-item coverage is guaranteed only in this realized data, not by the final sampling logic. Content-based/CF: unseen catalog items would have no interactions under some configurations.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### WARNING — The realized user-item matrix is fairly dense for a recommender benchmark.

**Evidence:** There are 6,000 unique pairs among 23,200 possible (25.86% density, 74.14% sparsity); users cover 12–45 unique items. 5 pairs have multiple event types (mean 1.67 events/pair). No same event type repeats per pair, but 52.4% of pairs contain a follow-up in addition to view.

**Model impact:** Popularity: broad exposure makes raw frequency less sparse. Content-based: can test ranking from interaction history, though labels remain synthetic. Collaborative filtering: density may make offline results look easier than a sparse production setting; avoid interpreting metrics as real-world performance.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### WARNING — Catalog imbalance and archetype fit limit category-specific conclusions.

**Evidence:** There are no adventure/resort items and only one food item in v4. Adventure seeker / Food explorer profiles therefore cannot express their named primary preference through matching catalog items. Archetype positive-event shares range only 31.3%–35.4%; the differences mostly follow random quota allocation rather than distinct event propensity. Preferred-pair share varies substantially by archetype because the catalog lacks some requested categories.

**Model impact:** Popularity: event category mix reflects catalog supply. Content-based: no evaluation of absent categories, and food/adventure signals are underrepresented. Collaborative filtering: archetype differentiation is weak and category scarcity causes confounding.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### WARNING — All follow-up actions are tightly clustered in one session.

**Evidence:** The generator places follow-up events minutes after the view in the same session; among 3,145 multi-event pairs, the median view-to-last-event gap is about 37 minutes and the maximum is 70 minutes in this realization. This is coherent for same-session actions such as like/save, but makes visit/rating timing unrealistically short for many POIs.

**Model impact:** Popularity: little direct effect. Content-based/CF: event order and recency features may learn an artificial same-session funnel; visit and rating should not be interpreted as delayed outcomes.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

### PASS — Recorded event chronology is internally consistent.

**Evidence:** Malformed timestamps: 0; events before user created_at: 0; pair chronology/session issues: 0. All realized pairs have a view first, followed by at most one of each other event type. A 2026-09-01 UTC cutoff yields 7,452 train events and 2,548 future test events.

**Model impact:** A temporal split is mechanically feasible on interactions. Build all interaction-derived features using only events before the cutoff. The catalog's current metadata snapshot has later verification/observation dates than many synthetic events; do not treat time-varying fields (e.g. current fee/status) as historically known without snapshots.

**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.

## Output files

- `reports/user_item_pair_statistics.csv` — one row per unique user-item pair, event composition, view/positive/rating separation, profile-category relation and timestamps.
- `reports/item_popularity_audit.csv` — one row per catalog item with counts, unique users, positives, ratings, share and rank.
- `reports/user_behavior_audit.csv` — one row per user with activity, category breadth, preferred/disliked exposure and positive rates.

## Overall assessment

**ISSUE for preference-learning benchmark validity; PASS for structural/temporal mechanics.** The data can test ingestion, joins and temporal-split plumbing, but positive implicit events are nearly independent of category preference. Item counts are synthetic exposure popularity and cannot be calibrated to the unsaved candidate pool or real demand. Collaborative/content-based quality scores should not be presented as evidence of real preference recovery without a separately reviewed benchmark. This audit did not alter or regenerate any data.
