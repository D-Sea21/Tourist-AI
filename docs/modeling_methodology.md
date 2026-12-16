# Modeling methodology

## Inputs and integrity

Task 05.2 v2 users/interactions, tourism catalog v4, and `item_sources_v4.csv` were used read-only. Synthetic v2 validation passed with zero errors/warnings. SHA-256 and byte counts before/after are recorded in `reports/modeling_input_checksums_before.csv` and `reports/modeling_input_checksums_after.csv`; all five inputs are unchanged.

## Temporal split

| Partition | Events | Users | Items | Positive | Ratings | Cold users | Cold items |
|---|---|---|---|---|---|---|---|
| train | 5908 | 200 | 116 | 1998 | 338 | 0 | 0 |
| validation | 2610 | 200 | 116 | 897 | 165 | 0 | 0 |
| test | 1482 | 199 | 116 | 505 | 97 | 0 | 0 |

UTC cutoffs are exact: train `< 2026-07-01T00:00:00Z`; validation `[2026-07-01T00:00:00Z, 2026-10-01T00:00:00Z)`; test `>= 2026-10-01T00:00:00Z`. The three CSV partitions and their checksums are in `data/processed/modeling/split_manifest.json`. All feature fitting uses train only. Hybrid alpha was selected on validation by NDCG@10; test results are a final report and were not used for selection.

## Semantics and features

Like/save/visit are positive implicit events. Views are exposure only and ratings remain separate explicit feedback. Evaluation excludes from candidate lists every item seen in train; positive events for those previously exposed pairs are reported as excluded. User generation profiles are not used by the primary recommender or as ground truth.

Item TF-IDF uses name, description and tags only where `item_sources_v4.csv` declares provenance (keywords maps to tags; name_en/label to name). One-hot category, region and province are included only when provenance supports the field. No price, duration, opening hours, inferred category, or inferred region is used. Empty values contribute no feature.

## Recommenders

- Popularity count: train positive pair event counts over like/save/visit.
- Weighted popularity: train events weighted like=1.0, save=1.5, visit=2.0. Both weights are configurable in `config/modeling_config.json`; exports include top items overall/category/region.
- Content-Based: TF-IDF (unigrams/bigrams) and one-hot metadata, weighted 0.75/0.5, cosine item similarity; each user's profile is the sum of train positive item features.
- Collaborative: binary train-only positive user-item matrix and item-item cosine similarity. Views and ratings are excluded; no unseen-item signal is fabricated.
- Hybrid: per-user min-max normalized content, collaborative, and weighted popularity scores. Popularity weight is 0.15; alpha grid [0.25, 0.5, 0.75] blends content and collaborative. Validation selected alpha=0.75 by NDCG@10.

## Evaluation

Per-user Precision/Recall/NDCG/MAP@5 and @10 use positive events in the corresponding partition. Users without positive targets are counted and excluded from ranking means; users with targets but no recommendations are reported separately. Catalog coverage, content-space intra-list diversity, and train-only novelty are also reported. Archetype results are descriptive synthetic strata, not independent taste validation.

Ratings are analyzed separately with a train-mean rating baseline; see `reports/explicit_rating_baseline.csv`. No recommender scores ratings as implicit positives.

## Reproduction

From the workspace root with Python 3.10: `.venv\Scripts\python.exe scripts/run_modeling_pipeline.py`, then `.venv\Scripts\python.exe scripts/plot_modeling_results.py`, then `.venv\Scripts\python.exe scripts/write_modeling_docs.py`. Runtime dependencies used: NumPy, SciPy, scikit-learn, Matplotlib (already installed in `.venv`).
