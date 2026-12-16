# Model evaluation report

## Results

| Split | Model | K | Precision | Recall | NDCG | MAP | Users evaluated | No positive target | No recommendations |
|---|---|---|---|---|---|---|---|---|---|
| validation | content | 10 | 0.0484 | 0.1358 | 0.0927 | 0.0452 | 192 | 8 | 0 |
| test | content | 10 | 0.0293 | 0.1198 | 0.0620 | 0.0277 | 174 | 26 | 0 |
| test | hybrid_a0.75 | 10 | 0.0316 | 0.1388 | 0.0792 | 0.0426 | 174 | 26 | 0 |
| test | popularity_count | 10 | 0.0356 | 0.1413 | 0.0856 | 0.0448 | 174 | 26 | 0 |

The overall validation winner is **content** at NDCG@10=0.0927; this is the selected method for the next stage. Within the hybrid-only alpha grid, validation selected alpha=0.75 by NDCG@10=0.0887. Only that hybrid setting was carried to test. The highest reported test NDCG@10 is popularity_count (0.0856); this is descriptive and does not change validation selection.

All model/K/split rows are in `reports/model_comparison.csv`. Category, region and archetype breakdowns are in their corresponding CSVs. Top popularity lists are train-only. Constraint metadata completeness is in `reports/constraint_metadata_coverage.csv`; no constraints were scored because price/opening hours lack complete point-in-time provenance, and duration coverage/user policy are insufficient. Unknown is not treated as satisfied.

## Reading the scores

The generated preference mechanism is known and synthetic. These metrics measure recovery within that simulation and candidate protocol, not real tourist preference. Test contains no user/item cold-start relative to train. The 19 validation positive events on previously viewed train pairs were excluded from ranking targets; test had none. See the cold-start report for capability and metadata gaps.

Figures are in `reports/figures/modeling/`.
