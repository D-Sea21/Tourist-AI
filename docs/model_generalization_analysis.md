# Model generalization analysis

## Temporal composition

| Partition | Dimension | Largest event-count groups |
|---|---|---|
| train | category | culture 2498 (42.3%), nature 1650 (27.9%), beach 709 (12.0%), spiritual 596 (10.1%), entertainment 411 (7.0%) |
| validation | category | culture 1060 (40.6%), nature 782 (30.0%), spiritual 311 (11.9%), beach 255 (9.8%), entertainment 180 (6.9%) |
| test | category | culture 645 (43.5%), nature 401 (27.1%), beach 155 (10.5%), spiritual 145 (9.8%), entertainment 126 (8.5%) |
| train | region | Bắc 2116 (35.8%), Nam 1906 (32.3%), Trung 1886 (31.9%) |
| validation | region | Bắc 989 (37.9%), Trung 839 (32.1%), Nam 782 (30.0%) |
| test | region | Bắc 545 (36.8%), Trung 481 (32.5%), Nam 456 (30.8%) |

## Item popularity stability

Train-to-validation item positive-count correlation is **0.025**; train-to-test is **0.287**. Top-10 positive-item shares are 14.5% (train), 16.2% (validation), and 18.2% (test). Top-10 overlaps are 0 items (train/validation), 3 (train/test), and 0 (validation/test). These statistics show unstable head membership, especially validation; they do not by themselves explain model ranking changes.

| Partition | Top five by positive event count |
|---|---|
| train | VN0067 Khu di tích Truông Bồn (38), VN0088 Bảo tàng Phòng không - Không quân (33), VN0020 Chùa Côn Sơn (29), VN0033 Hồ Dầu Tiếng (29), VN0072 Lăng Minh Mạng (28) |
| validation | VN0005 Vườn quốc gia Cúc Phương (17), VN0052 Thác Đắk Tô (16), VN0016 Cố đô Hoa Lư (15), VN0095 Thành Điện Hải (15), VN0004 Vườn quốc gia Xuân Thủy (14) |
| test | VN0020 Chùa Côn Sơn (12), VN0056 Ruộng bậc thang Pù Luông (10), VN0014 Đền Thượng (9), VN0045 Công viên giải trí Vinpearl Hậu Giang (9), VN0079 Cổ Loa (9) |

## User activity and group performance

| Partition | Train activity stratum | Model | Users | NDCG@10 | Recall@10 |
|---|---|---|---|---|---|
| validation | low | content | 48 | 0.0695 | 0.1103 |
| validation | lower_mid | content | 61 | 0.0992 | 0.1477 |
| validation | upper_mid | content | 42 | 0.0783 | 0.1022 |
| validation | high | content | 41 | 0.1248 | 0.1825 |
| validation | low | popularity_count | 48 | 0.0909 | 0.1348 |
| validation | lower_mid | popularity_count | 61 | 0.0498 | 0.0705 |
| validation | upper_mid | popularity_count | 42 | 0.0810 | 0.1044 |
| validation | high | popularity_count | 41 | 0.0512 | 0.1041 |
| validation | low | hybrid | 48 | 0.0656 | 0.1037 |
| validation | lower_mid | hybrid | 61 | 0.0967 | 0.1345 |
| validation | upper_mid | hybrid | 42 | 0.0863 | 0.1240 |
| validation | high | hybrid | 41 | 0.1065 | 0.1697 |
| test | low | content | 44 | 0.0689 | 0.1477 |
| test | lower_mid | content | 53 | 0.0843 | 0.1788 |
| test | upper_mid | content | 40 | 0.0559 | 0.0750 |
| test | high | content | 37 | 0.0283 | 0.0505 |
| test | low | popularity_count | 44 | 0.0562 | 0.1058 |
| test | lower_mid | popularity_count | 53 | 0.0935 | 0.1624 |
| test | upper_mid | popularity_count | 40 | 0.0938 | 0.1271 |
| test | high | popularity_count | 37 | 0.1005 | 0.1685 |
| test | low | hybrid | 44 | 0.0887 | 0.1591 |
| test | lower_mid | hybrid | 53 | 0.0912 | 0.1832 |
| test | upper_mid | hybrid | 40 | 0.0734 | 0.1062 |
| test | high | hybrid | 37 | 0.0568 | 0.0865 |

Largest Content-Based group results by each dimension:

| Partition | Dimension | Top group | Users | NDCG@10 | Recall@10 |
|---|---|---|---|---|---|
| validation | category | culture | 144 | 0.0953 | 0.1562 |
| test | category | beach | 34 | 0.0673 | 0.1912 |
| validation | region | Bắc | 149 | 0.0764 | 0.1537 |
| test | region | Bắc | 107 | 0.0673 | 0.1573 |

Group results are descriptive and use Protocol B. Activity bins use train positive-event-count quartile cut points; tie values can make bin sizes unequal. Full breakdowns are in `reports/model_metrics_by_user_activity.csv` and `reports/model_performance_temporal_groups.csv`.

## Validation/test divergence

Content was the validation leader under Protocol B, while train-count Popularity led test NDCG@10 and Recall@10. Popularity count rose from validation to test, while Content fell. The candidate/target protocol is identical for both partitions under B, and the test positive-target count is lower. Partition-specific category mix, the very low train-to-validation popularity correlation, and 0/3/0 top-10 overlap patterns are plausible contributors, but this audit does not establish a single cause. Results come from one synthetic seed and one temporal split.

All category/region/event distributions and item counts are available in `reports/train_validation_test_distribution.csv` and `reports/item_popularity_temporal_analysis.csv`.
