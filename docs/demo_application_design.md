# Vietnam Tourism Recommender demo — application design

## Purpose and data boundary

The app is an academic, local Streamlit demo over tourism catalog v4 and Task 05 synthetic profiles/interactions. It is not a real travel booking service and does not contain real accounts. The recommender reads only `data/processed/modeling/train.csv`; validation and test rows are never loaded by the app. Catalogs, synthetic inputs, split files, Task 06/06.1 reports, and model code remain read-only.

## Architecture

```mermaid
flowchart LR
  UI[Streamlit form] --> Input[Trip and preference inputs]
  Input --> Engine[DemoEngine]
  Cat[Catalog v4 + source fields] --> Feat[Shared item feature builder]
  Train[Train split only] --> Fit[Shared RecommenderSet]
  Feat --> Fit
  Input --> Profile[Explicit feature profile]
  Feat --> Profile
  Fit --> Score[Content-Based score]
  Profile --> Score
  Fit --> Pop[Train-only popularity fallback]
  Score --> Filter[Protocol and trip filters]
  Pop --> Filter
  Filter --> Explain[Rank, explanation, metadata status]
  Explain --> UI
```

`src/demo/engine.py` loads the catalog, provenance rows, synthetic user IDs and training interactions. It calls the existing `src/features/item_features.py` builder and `src/recommenders/models.py` implementation. The catalog feature representation matches Task 06: provenance-supported name/description/tags plus one-hot category/region/province, TF-IDF/categorical weights 0.75/0.5, and row normalization. Ranking scores are not probabilities.

## Recommendation paths

- **Synthetic user with history:** build the user vector from train like/save/visit pairs and score items with the selected Content-Based model. A positive history is required; ratings and views are not preference-positive.
- **New user:** average the feature rows matching the declared categories and selected location to create a query profile, then score by item-feature cosine similarity. This profile comes from the demo visitor's explicit inputs; it does not use any synthetic user's generation profile.
- **Popularity fallback:** if a new user has not supplied enough profile information, or a selected synthetic ID has no train positive history, rank by train positive-event count. This is the baseline chosen as the fallback in Task 06.1.

## Request flow

1. Read categories, region/province, optional budget/duration, user mode, protocol, sort and result limit.
2. For history mode, remove that synthetic user's seen items under Protocol B (default) or positive items only under Protocol A.
3. Apply catalog-supported location/category filters. When a budget is entered, exclude source-checked VND prices above the maximum. Unknown/secondary-only prices remain visibly unknown by default; strict budget mode excludes them.
4. Rank the eligible candidates and sort deterministically, with item ID breaking score ties.
5. Explain matching category/location, positive history or popularity fallback. Display available description and source-linked price state without filling missing fields.

## Constraint semantics

The catalog has category, region and province for all 116 rows. It contains no `travel_style`, `duration_min`, `duration_max`, or `opening_hours` values. Style is not inferred from tags. A duration entered by a visitor is acknowledged, but cannot be enforced. Five items have a numeric ticket-price field; three have a source URL, VND currency, `source_checked` status and an effective-from date. The other price rows are marked secondary-source-only. Even source-checked prices are displayed as references that can change, not guaranteed quotes; the app has no requested travel date with which to validate the price. Missing prices are never zero or considered within budget. Coordinates, photos, prices, visit duration and opening hours are not fabricated.

## Project layout

- `app.py`: Streamlit UI.
- `src/demo/engine.py`: data loading, feature-based new-user profile, candidate filtering and explanations.
- `tests/test_demo_engine.py`: app engine behavior tests.
- `requirements-demo.txt`: versions already available in the project's Python 3.10 `.venv`.
