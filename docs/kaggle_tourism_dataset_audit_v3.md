# Kaggle tourism dataset audit — Task 04.3

**Audit date:** 2026-12-02 (Asia/Bangkok)  
**Decision:** no Kaggle data imported into catalog v4.

## Search log

Queries used on Kaggle/search: `Vietnam tourism attractions`, `Vietnam tourist destinations`, `Vietnam travel cost`, `Vietnam entrance fee`, `Vietnam ticket price`, `Vietnam tourist attractions price`, `Vietnam travel itinerary`, `Vietnam tourism places`, `Vietnam hotels and resorts`; additionally targeted `site:kaggle.com/datasets` queries for Vietnam tourism attractions/ticket price and the named dataset.

Search results were mostly unrelated tourism trend, travel budget, flight-price, notebook or global datasets. Search engine results alone did not establish relevant files or terms of reuse. Kaggle’s dataset documentation explains that the dataset page exposes metadata such as license, file types and sizes, but those details were not readable for the target page in this environment ([Kaggle dataset documentation](https://www.kaggle.com/docs/datasets)).

## Dataset candidates checked

| Dataset | Owner | URL | Version / update | License | Files / format / size / columns / rows | Original source and data nature | Decision |
|---|---|---|---|---|---|---|---|
| `vietnam-tourism-v2` | `vuonglsts` | [Kaggle dataset page](https://www.kaggle.com/datasets/vuonglsts/vietnam-tourism-v2) | Not readable | Not readable | Not readable | Unknown | `candidate_only_license_unclear`; do not download/import until contents and terms can be checked. |

The public page could be opened, but returned no readable metadata. Kaggle CLI was not available and no Kaggle credential environment variable was configured. The Kaggle API endpoints tried in the earlier audit returned 404. No archive was obtained; consequently the file list, schema, row count, file sizes, provenance, and ticket-related columns could not be verified. Public download availability would not itself establish redistribution rights.

Other search hits were excluded from the candidate inventory because their visible descriptions did not establish Vietnam attraction-level fees or rights. A travel-cost or trip-budget value is not a POI entrance fee, and a tour/flight/hotel price cannot be assigned to an attraction.

## Ticket/price field check

No Kaggle dataset was inspected at file/column level. Therefore none of `ticket_price`, `entrance_fee`, `admission_fee`, `price`, `cost`, `budget`, `tour_price`, `activity_price`, `adult_price`, `child_price`, `foreigner_price`, or `local_price` was imported or claimed to exist in the target dataset. Kaggle-derived ticket prices in v4: **0**.

## Reproducibility and limitation

This is a bounded web search, not proof that no other matching Kaggle dataset exists. Re-run when the target page metadata/archive is accessible. Before reuse, record version, license, actual files, rows/columns, origin, data nature and permission to redistribute. Do not infer a license from Kaggle hosting or from a notebook’s separate license.
