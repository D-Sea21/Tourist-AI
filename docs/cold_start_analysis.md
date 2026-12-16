# Cold-start analysis

## Observed temporal split

| Cohort | Users | Unseen test items | Observed handling/status |
|---|---|---|---|
| new_users_in_test | 0 | 0 | none observed in temporal test |
| low_history_1_2_positive_pairs | 0 | 0 | popularity/content fallback; collaborative has no learned user signal |
| no_positive_train_history | 0 | 0 | popularity/content fallback; collaborative has no learned user signal |
| new_items_in_test | 199 | 0 | content metadata or global popularity; CF cannot recommend unseen items |

The chosen temporal test has no user or item cold starts versus train. Thus comparisons under actual cold-start are not statistically available in this split. Zero new items reflects the synthetic data realization, not a model's ability to handle unseen items.

## Capability by method

| Situation | Popularity | Content-Based | Collaborative | Hybrid |
|---|---|---|---|---|
| New user without train positives | Global train ranking works | Requires supplied preference profile; primary task forbids profile inputs | No user-specific signal; popularity fallback | Use popularity fallback; no personalized hybrid signal |
| New item without train events | Zero/no learned popularity | Can score if provenance-backed metadata exists | Cannot learn item similarity; exclude from CF candidate list | Content component can score, popularity/CF components have no signal |
| Very low positive history | Global ranking | Sparse profile; may be broad/unstable | Few neighbors and unstable similarities | Blend can dampen instability; validate by history strata |
| Missing metadata | Unaffected | Zero feature contribution; no inferred values | Works only with interaction history | Falls back to trained behavioral components |
| Preferred category absent | Cannot supply absent items | Cannot recommend absent items | Cannot recommend absent items | Cannot overcome catalog absence |

These are method capabilities, not simulated test results. Food supply is one item and adventure supply is zero in catalog v4. Metadata coverage for price_min, duration, and opening hours is absent; ticket_price_min exists for only a few entries and current snapshots are not valid historical constraints. Coverage counts are recorded in the constraint CSV.

For separate cold-start evaluation, define user/item holdouts before fitting, ensure the holdout is excluded from train interactions, report metadata-availability strata, and keep cold-start results separate from warm-start temporal ranking. Do not use generation profiles as independent preference labels.
