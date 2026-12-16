"""Write reproducible Task 06 methodology, evaluation, and cold-start reports."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with (ROOT/path).open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))


def table(headers, data):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(v) for v in row) + " |" for row in data]
    return out


def main():
    splits = rows("reports/modeling_split_statistics.csv")
    metrics = rows("reports/model_comparison.csv")
    selection = json.loads((ROOT/"reports/hybrid_alpha_selection.json").read_text(encoding="utf-8"))
    coverage = rows("reports/constraint_metadata_coverage.csv")
    test_best = max((r for r in metrics if r["split"] == "test" and r["k"] == "10"), key=lambda r: float(r["ndcg"]))
    val_best = max((r for r in metrics if r["split"] == "validation" and r["k"] == "10"), key=lambda r: float(r["ndcg"]))
    split_rows = [[r["partition"], r["events"], r["users"], r["items"], r["positive_events"], r["rating_events"], r["cold_users_vs_train"], r["cold_items_vs_train"]] for r in splits]
    md = ["# Modeling methodology", "", "## Inputs and integrity", "", "Task 05.2 v2 users/interactions, tourism catalog v4, and `item_sources_v4.csv` were used read-only. Synthetic v2 validation passed with zero errors/warnings. SHA-256 and byte counts before/after are recorded in `reports/modeling_input_checksums_before.csv` and `reports/modeling_input_checksums_after.csv`; all five inputs are unchanged.", "", "## Temporal split", "", *table(["Partition", "Events", "Users", "Items", "Positive", "Ratings", "Cold users", "Cold items"], split_rows), "", "UTC cutoffs are exact: train `< 2026-07-01T00:00:00Z`; validation `[2026-07-01T00:00:00Z, 2026-10-01T00:00:00Z)`; test `>= 2026-10-01T00:00:00Z`. The three CSV partitions and their checksums are in `data/processed/modeling/split_manifest.json`. All feature fitting uses train only. Hybrid alpha was selected on validation by NDCG@10; test results are a final report and were not used for selection.", "", "## Semantics and features", "", "Like/save/visit are positive implicit events. Views are exposure only and ratings remain separate explicit feedback. Evaluation excludes from candidate lists every item seen in train; positive events for those previously exposed pairs are reported as excluded. User generation profiles are not used by the primary recommender or as ground truth.", "", "Item TF-IDF uses name, description and tags only where `item_sources_v4.csv` declares provenance (keywords maps to tags; name_en/label to name). One-hot category, region and province are included only when provenance supports the field. No price, duration, opening hours, inferred category, or inferred region is used. Empty values contribute no feature.", "", "## Recommenders", "", "- Popularity count: train positive pair event counts over like/save/visit.", "- Weighted popularity: train events weighted like=1.0, save=1.5, visit=2.0. Both weights are configurable in `config/modeling_config.json`; exports include top items overall/category/region.", "- Content-Based: TF-IDF (unigrams/bigrams) and one-hot metadata, weighted 0.75/0.5, cosine item similarity; each user's profile is the sum of train positive item features.", "- Collaborative: binary train-only positive user-item matrix and item-item cosine similarity. Views and ratings are excluded; no unseen-item signal is fabricated.", f"- Hybrid: per-user min-max normalized content, collaborative, and weighted popularity scores. Popularity weight is 0.15; alpha grid {selection['candidate_alphas']} blends content and collaborative. Validation selected alpha={selection['selected_alpha']} by NDCG@10.", "", "## Evaluation", "", "Per-user Precision/Recall/NDCG/MAP@5 and @10 use positive events in the corresponding partition. Users without positive targets are counted and excluded from ranking means; users with targets but no recommendations are reported separately. Catalog coverage, content-space intra-list diversity, and train-only novelty are also reported. Archetype results are descriptive synthetic strata, not independent taste validation.", "", "Ratings are analyzed separately with a train-mean rating baseline; see `reports/explicit_rating_baseline.csv`. No recommender scores ratings as implicit positives.", "", "## Reproduction", "", "From the workspace root with Python 3.10: `.venv\\Scripts\\python.exe scripts/run_modeling_pipeline.py`, then `.venv\\Scripts\\python.exe scripts/plot_modeling_results.py`, then `.venv\\Scripts\\python.exe scripts/write_modeling_docs.py`. Runtime dependencies used: NumPy, SciPy, scikit-learn, Matplotlib (already installed in `.venv`)."]
    (ROOT/"docs/modeling_methodology.md").write_text("\n".join(md)+"\n", encoding="utf-8")

    show = lambda r: [r["split"], r["model"], r["k"], *(f"{float(r[x]):.4f}" for x in ("precision","recall","ndcg","map")), r["evaluated_users"], r["users_without_positive_ground_truth"], r["users_without_recommendations"]]
    chosen_test_models = {test_best["model"], val_best["model"], f"hybrid_a{selection['selected_alpha']:.2f}"}
    best_rows = [r for r in metrics if r["k"] == "10" and ((r["split"] == "validation" and r["model"] == val_best["model"]) or (r["split"] == "test" and r["model"] in chosen_test_models))]
    report = ["# Model evaluation report", "", "## Results", "", *table(["Split", "Model", "K", "Precision", "Recall", "NDCG", "MAP", "Users evaluated", "No positive target", "No recommendations"], [show(r) for r in best_rows]), "", f"The overall validation winner is **{val_best['model']}** at NDCG@10={float(val_best['ndcg']):.4f}; this is the selected method for the next stage. Within the hybrid-only alpha grid, validation selected alpha={selection['selected_alpha']} by NDCG@10={float(selection['validation_metrics']['ndcg']):.4f}. Only that hybrid setting was carried to test. The highest reported test NDCG@10 is {test_best['model']} ({float(test_best['ndcg']):.4f}); this is descriptive and does not change validation selection.", "", "All model/K/split rows are in `reports/model_comparison.csv`. Category, region and archetype breakdowns are in their corresponding CSVs. Top popularity lists are train-only. Constraint metadata completeness is in `reports/constraint_metadata_coverage.csv`; no constraints were scored because price/opening hours lack complete point-in-time provenance, and duration coverage/user policy are insufficient. Unknown is not treated as satisfied.", "", "## Reading the scores", "", "The generated preference mechanism is known and synthetic. These metrics measure recovery within that simulation and candidate protocol, not real tourist preference. Test contains no user/item cold-start relative to train. The 19 validation positive events on previously viewed train pairs were excluded from ranking targets; test had none. See the cold-start report for capability and metadata gaps.", "", "Figures are in `reports/figures/modeling/`."]
    (ROOT/"docs/model_evaluation_report.md").write_text("\n".join(report)+"\n", encoding="utf-8")

    cold = rows("reports/cold_start_metrics.csv")
    cold_rows = [[r["cohort"], r["users"], r["items_unseen_in_train"], r["handling"]] for r in cold]
    cold_doc = ["# Cold-start analysis", "", "## Observed temporal split", "", *table(["Cohort", "Users", "Unseen test items", "Observed handling/status"], cold_rows), "", "The chosen temporal test has no user or item cold starts versus train. Thus comparisons under actual cold-start are not statistically available in this split. Zero new items reflects the synthetic data realization, not a model's ability to handle unseen items.", "", "## Capability by method", "", *table(["Situation", "Popularity", "Content-Based", "Collaborative", "Hybrid"], [
        ["New user without train positives", "Global train ranking works", "Requires supplied preference profile; primary task forbids profile inputs", "No user-specific signal; popularity fallback", "Use popularity fallback; no personalized hybrid signal"],
        ["New item without train events", "Zero/no learned popularity", "Can score if provenance-backed metadata exists", "Cannot learn item similarity; exclude from CF candidate list", "Content component can score, popularity/CF components have no signal"],
        ["Very low positive history", "Global ranking", "Sparse profile; may be broad/unstable", "Few neighbors and unstable similarities", "Blend can dampen instability; validate by history strata"],
        ["Missing metadata", "Unaffected", "Zero feature contribution; no inferred values", "Works only with interaction history", "Falls back to trained behavioral components"],
        ["Preferred category absent", "Cannot supply absent items", "Cannot recommend absent items", "Cannot recommend absent items", "Cannot overcome catalog absence"]]), "", "These are method capabilities, not simulated test results. Food supply is one item and adventure supply is zero in catalog v4. Metadata coverage for price_min, duration, and opening hours is absent; ticket_price_min exists for only a few entries and current snapshots are not valid historical constraints. Coverage counts are recorded in the constraint CSV.", "", "For separate cold-start evaluation, define user/item holdouts before fitting, ensure the holdout is excluded from train interactions, report metadata-availability strata, and keep cold-start results separate from warm-start temporal ranking. Do not use generation profiles as independent preference labels."]
    (ROOT/"docs/cold_start_analysis.md").write_text("\n".join(cold_doc)+"\n", encoding="utf-8")
    print("Wrote modeling methodology, evaluation, and cold-start docs.")


if __name__ == "__main__": main()
