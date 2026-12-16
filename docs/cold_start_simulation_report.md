# Cold-start simulation report

## New user experiment

Seed 42 selected 40 users with at least four distinct train positive items. For each selected user, all their train events were removed while fitting the recommender. The first zero, one, or three chronological positive items were then revealed as history; remaining positive train events served as held-out targets. The same cohort is used across history sizes. This is a simulation over train events, not the untouched temporal test.

| Visible positives | Model | Users | Eligible target pairs | NDCG@10 | Recall@10 |
|---|---|---|---|---|---|
| 0 | popularity_count | 40 | 366 | 0.1059 | 0.1246 |
| 0 | popularity_weighted | 40 | 366 | 0.1048 | 0.1161 |
| 0 | content_history | 40 | 366 | 0.1048 | 0.1161 |
| 0 | collaborative_history | 40 | 366 | 0.1048 | 0.1161 |
| 0 | hybrid_history | 40 | 366 | 0.1048 | 0.1161 |
| 0 | content_explicit_profile_assisted | 40 | 366 | 0.1285 | 0.1237 |
| 1 | popularity_count | 40 | 326 | 0.0960 | 0.1199 |
| 1 | popularity_weighted | 40 | 326 | 0.0949 | 0.1177 |
| 1 | content_history | 40 | 326 | 0.1146 | 0.1178 |
| 1 | collaborative_history | 40 | 326 | 0.1127 | 0.1254 |
| 1 | hybrid_history | 40 | 326 | 0.1187 | 0.1234 |
| 1 | content_explicit_profile_assisted | 40 | 326 | 0.1223 | 0.1213 |
| 3 | popularity_count | 40 | 246 | 0.0758 | 0.1029 |
| 3 | popularity_weighted | 40 | 246 | 0.0813 | 0.1308 |
| 3 | content_history | 40 | 246 | 0.0819 | 0.0865 |
| 3 | collaborative_history | 40 | 246 | 0.0776 | 0.1099 |
| 3 | hybrid_history | 40 | 246 | 0.1070 | 0.1439 |
| 3 | content_explicit_profile_assisted | 40 | 246 | 0.1053 | 0.1283 |

The “content_explicit_profile_assisted” row uses synthetic generation profile categories/regions and is not independent preference recovery. The “content_history” row uses only revealed positive interactions; zero-history content, CF, and hybrid fall back to weighted popularity because they otherwise have no personalized vector. At one/three positives the models use only the revealed items; hidden user events were withheld from fitting. These scores describe this synthetic generator and the seeded cohort.

## New item experiment

Seed 43 selected 23 items (20% of train-positive items, rounded) and removed all train events for those items from popularity and CF fitting. Their positive train events were held out as evaluation targets and were not used for fit or model selection. Content metadata remained available only through the v4 item catalog and source-supported fields.

| Model | Held-out items | Hidden positive event rows | Eligible positive pairs | Users scored | NDCG@10 | Cold-item recommendations at K=10 |
|---|---|---|---|---|---|---|
| content | 23 | 367 | 304 | 164 | 0.0630 | 352 |
| collaborative | 23 | 367 | 0 | 0 | — | 0 |
| hybrid_a0.75 | 23 | 367 | 304 | 164 | 0.0000 | 0 |
| popularity_count | 23 | 367 | 304 | 164 | 0.0000 | 0 |
| popularity_weighted | 23 | 367 | 304 | 164 | 0.0000 | 0 |

Collaborative Filtering explicitly removes items with no train interaction signal from its candidate set; it cannot recommend a new item. Popularity also assigns no learned demand to held-out items. Content can rank them from metadata. The selected hybrid did not surface any of the held-out items in its top-ten lists in this realization, despite having a content component; the component weights and score normalization favored seen-item signals.

No cold-start outcomes from either experiment replace the Task 06 temporal test. The held-out labels are used only to score this isolated simulation; model settings are fixed in advance.
