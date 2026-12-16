# Model evaluation addendum — Task 06.1

This addendum supplements Task 06; it does not replace or modify its outputs.

## Protocol sensitivity

The Task 06 Protocol B reproduces the original candidate rule. Changing to Protocol A retains view-only prior exposures, increasing eligible validation positives from 878 to 895. Content NDCG@10 changes from 0.0927 to 0.0881 on validation; on test it changes from 0.0620 to 0.0519. This shows protocol choice affects both eligible targets and scores.

## Feature ablation

| Content features | NDCG@10 | Recall@10 | Precision@10 |
|---|---|---|---|
| category_only | 0.0917 | 0.1275 | 0.0443 |
| category_region | 0.0890 | 0.1228 | 0.0443 |
| category_region_province | 0.0875 | 0.1205 | 0.0474 |
| text_tfidf | 0.0843 | 0.1232 | 0.0474 |
| combined_metadata_text | 0.0927 | 0.1358 | 0.0484 |

Combined metadata+text is the top validation content setting (NDCG@10 0.0927). Category-only is competitive; region/province and text-only changes are not uniformly beneficial. No inferred metadata was introduced.

## Hybrid component ablation

| Components | Weights | NDCG@10 | Recall@10 |
|---|---|---|---|
| content_popularity | content:0.750|popularity_weighted:0.250 | 0.0906 | 0.1276 |
| content_popularity | content:0.500|popularity_weighted:0.500 | 0.0866 | 0.1348 |
| content_collaborative | content:0.750|collaborative:0.250 | 0.0850 | 0.1336 |
| all_content_heavy | content:0.600|collaborative:0.250|popularity_weighted:0.150 | 0.0812 | 0.1203 |
| content_popularity | content:0.250|popularity_weighted:0.750 | 0.0782 | 0.1185 |
| collaborative_popularity | collaborative:0.500|popularity_weighted:0.500 | 0.0770 | 0.1127 |

Best tested validation combination was content_popularity (content:0.750|popularity_weighted:0.250) at NDCG@10=0.0906. This differs from and is not a replacement for the original Task 06 alpha sweep; all ablation selection is validation-only.

## Remaining limits

- Results use one synthetic seed and a small 116-item catalog; category supply is especially weak for adventure and food.
- Test is small and popularity ordering changes across periods; observed test-leading popularity is not evidence to select it post hoc.
- User explicit-profile cold-start is generation-input-assisted, not an independent benchmark.
- Metadata cold-start depends on field provenance and completeness; unavailable values are not imputed.
- Task 06 split, source data, and reports remain unchanged; checksums are in the Task 06.1 integrity manifests.
