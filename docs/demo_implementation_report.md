# Demo implementation report

## Delivered

Implemented a local Streamlit application titled **Vietnam Tourism Recommender**. The landing section describes the academic/synthetic nature of the demo and shows item, synthetic-user, and train-interaction counts. The sidebar accepts region, province, multiple categories, optional budget and duration, new-user/history-user mode, synthetic ID, Protocol A/B, result limit and sort order.

## Recommender and filtering

Warm-start defaults to the validation-selected Content-Based model from Task 06.1. The app reuses the existing feature builder and recommender scoring code with the Task 06 settings, and loads only `train.csv`; it never reads validation/test interactions. New users receive an explicit profile built from their selected filters and provenance-supported item feature rows. Popularity count from train provides a fallback when a usable content profile or synthetic-user history is absent.

Protocol B is the default and removes all train-seen items for a selected synthetic user. Protocol A removes only train-positive items. Region/category/province filters use values present in catalog v4. Result reasons describe preference filters, history or popularity; scores are expressly labeled as ranking scores rather than probabilities.

## Data integrity and missing metadata

No catalog, synthetic dataset, benchmark split, Task 06 report, or Task 06.1 report was edited. Pre/post SHA-256 records are stored in `reports/task07_input_checksums_before.csv` and `reports/task07_input_checksums_after.csv`. The app does not regenerate data or tune a model. It builds its in-memory feature/model structures from the same train-only inputs on process start and caches them for Streamlit reruns.

Catalog v4 has 116 items, 200 synthetic users and 5,908 training interactions. Category/region/province are present; travel style, duration and opening hours are absent. Five rows carry a ticket-price amount; three meet the app's source-checked/VND/effective-from criterion. Unknown prices are not treated as zero or as satisfying a budget. The app does not fabricate photos, prices, coordinates or descriptions.

## Testing and launch

Run the suite with:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the app with:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

The demo uses the existing `.venv` versions listed in `requirements-demo.txt`. It has no login, persistence, external API, or booking integration.

## Interface/function review

The latest review added an explicit sort description and changed price sorting so only source-checked prices affect the numeric order; secondary-only and missing prices follow afterward. This prevents an unverified amount from quietly controlling rank. Results remain visible across Streamlit reruns and update when the user submits the form. The page includes a CSS background fallback and exposes loading errors inside a technical-details expander.

The current suite has 17 passing tests. Streamlit AppTest covers the initial page, form submission, rendered recommendation cards and persisted results. A headless server health check also passed. The two catalog validator warnings about undated secondary-source prices remain data-quality warnings, not app errors.

## Limits and next work

Results are educational outputs from synthetic interactions and a 116-item catalog. The synthetic profile IDs do not represent real travelers. Recommendation quality is not externally validated. A travel-style filter and hard duration matching cannot be implemented until reliable corresponding metadata is collected. Ticket prices are sparse reference observations, may change, and are not guaranteed quotes. A production version would need updated source verification, broader item coverage, privacy review, and independently collected user feedback.
