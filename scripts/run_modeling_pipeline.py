"""Run the fully reproducible Task 06 temporal recommender experiments."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.split import temporal_split, parse_utc
from src.features.item_features import build_item_features
from src.recommenders.models import RecommenderSet, recommend
from src.evaluation.ranking_metrics import ranking_metrics
from src.evaluation.diversity_metrics import list_stats

POSITIVE = {"like", "save", "visit"}
MODELS = ("popularity_count", "popularity_weighted", "content", "collaborative", "hybrid")
ALPHAS = (0.25, 0.5, 0.75)
KS = (5, 10)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None: fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)


def sha256(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(models, events, users, items, feature_similarity, split_name, alphas=ALPHAS, ks=KS, popularity_weight=0.15):
    item_index = models.item_index
    user_map = {u["user_id"]: u for u in users}
    item_map = {i["item_id"]: i for i in items}
    relevant = defaultdict(set)
    excluded_seen_truth = 0
    for event in events:
        if event["event_type"] in POSITIVE:
            idx = item_index[event["item_id"]]
            if idx in models.seen_history[event["user_id"]]:
                excluded_seen_truth += 1
            else:
                relevant[event["user_id"]].add(idx)
    train_history = models.seen_history
    users_with_truth = sorted(relevant)
    aggregate = defaultdict(lambda: defaultdict(list))
    group_acc = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    catalog_seen = defaultdict(set)
    unscorable = defaultdict(int)
    for model in MODELS:
        for alpha in alphas if model == "hybrid" else (None,):
            model_name = f"hybrid_a{alpha:.2f}" if alpha is not None else model
            for k in ks:
                all_lists = {}
                for user_id in users_with_truth:
                    # Exclude all previously exposed items: view is exposure, never a label.
                    ranked = recommend(models.scores(user_id, model, alpha=alpha or 0.5, beta=popularity_weight), train_history[user_id], k)
                    all_lists[user_id] = ranked
                    if not ranked:
                        unscorable[(model_name, k)] += 1
                        continue
                    metric = ranking_metrics([item_index for item_index in ranked], relevant[user_id])
                    for key, val in metric.items(): aggregate[(model_name, k)][key].append(val)
                    coverage, ild, novelty = list_stats(ranked, feature_similarity, models.popularity, len(items))
                    aggregate[(model_name, k)]["intra_list_diversity"].append(ild)
                    aggregate[(model_name, k)]["novelty_bits"].append(novelty)
                    catalog_seen[(model_name, k)].update(ranked)
                    # Group results are descriptive strata of users receiving relevant items.
                    meta = user_map[user_id]
                    item_groups = defaultdict(set)
                    for idx in relevant[user_id]:
                        item = item_map[items[idx]["item_id"]]
                        item_groups[("category", item.get("category") or "unknown")].add(idx)
                        item_groups[("region", item.get("region") or "unknown")].add(idx)
                    item_groups[("archetype", meta.get("user_type") or "unknown")] = relevant[user_id]
                    for (kind, group), positives in item_groups.items():
                        gm = ranking_metrics(ranked, positives)
                        for key, val in gm.items():
                            if val is not None: group_acc[(split_name, model_name, k)][(kind, group)][key].append(val)
    rows = []
    for (model, k), metrics in sorted(aggregate.items()):
        rows.append({"split": split_name, "model": model, "k": k,
                     **{key: (sum(vals) / len(vals) if vals else "") for key, vals in metrics.items()},
                     "evaluated_users": len(users_with_truth), "users_without_recommendations": unscorable[(model, k)],
                     "users_without_positive_ground_truth": len(users) - len(users_with_truth),
                     "catalog_coverage": len(catalog_seen[(model, k)]) / len(items) if items else 0,
                     "positive_events_excluded_seen_train_pairs": excluded_seen_truth})
    groups = []
    for (split, model, k), values in group_acc.items():
        for (kind, group), metrics in values.items():
            groups.append({"split": split, "model": model, "k": k, "dimension": kind, "group": group,
                           "users": len(metrics["recall"]), **{metric: sum(v) / len(v) for metric, v in metrics.items() if v}})
    return rows, groups


def main():
    config = json.loads((ROOT / "config/modeling_config.json").read_text(encoding="utf-8"))
    users = read_csv(ROOT / "data/processed/synthetic_v2/users.csv")
    events = read_csv(ROOT / "data/processed/synthetic_v2/interactions.csv")
    items = read_csv(ROOT / "data/processed/tourism_catalog/items_v4.csv")
    sources = read_csv(ROOT / "data/processed/tourism_catalog/item_sources_v4.csv")
    checks = read_csv(ROOT / "reports/modeling_input_checksums_before.csv")
    required = {"user_id": {r["user_id"] for r in users}, "item_id": {r["item_id"] for r in items}}
    if not users or not events or not items or not sources: raise SystemExit("Required input is empty")
    if len(required["user_id"]) != len(users) or len({r["item_id"] for r in items}) != len(items): raise SystemExit("Duplicate user/item IDs")
    if any(e["user_id"] not in required["user_id"] or e["item_id"] not in required["item_id"] for e in events): raise SystemExit("Orphan interaction")
    v2_validation = __import__("subprocess").run([sys.executable, str(ROOT / "scripts/validate_synthetic_data_v2.py")], capture_output=True, text=True)
    if v2_validation.returncode: raise SystemExit("Synthetic v2 validator failed; modeling stopped")
    checksum_now = {r["path"]: sha256(ROOT / r["path"]) for r in checks}
    if any(checksum_now[r["path"]] != r["sha256_before"] for r in checks): raise SystemExit("Input checksum changed since preflight")

    splits = temporal_split(events)
    out = ROOT / "data/processed/modeling"; out.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items(): write_csv(out / f"{name}.csv", rows, list(events[0]))
    positives = {name: sum(e["event_type"] in POSITIVE for e in rows) for name, rows in splits.items()}
    train_users = {e["user_id"] for e in splits["train"]}; train_items = {e["item_id"] for e in splits["train"]}
    manifest = {"seed": 42, "timestamp_timezone": "UTC", "train_condition": "timestamp < 2026-07-01T00:00:00Z",
                "validation_condition": "2026-07-01T00:00:00Z <= timestamp < 2026-10-01T00:00:00Z",
                "test_condition": "timestamp >= 2026-10-01T00:00:00Z", "positive_events": sorted(POSITIVE),
                "views_are_exposure_only": True, "ratings_are_explicit_and_separate": True,
                "counts": {}, "leakage_policy": "Fit all feature transforms and models on train only; validation selects hybrid alpha; test used once for final reporting."}
    split_stats = []
    for name, rows in splits.items():
        u = {e["user_id"] for e in rows}; it = {e["item_id"] for e in rows}
        manifest["counts"][name] = {"events": len(rows), "users": len(u), "items": len(it), "positive_events": positives[name],
                                     "cold_users_vs_train": len(u - train_users), "cold_items_vs_train": len(it - train_items),
                                     "users_without_train_history": len(u - train_users), "items_not_in_train": len(it - train_items),
                                     "rating_events": sum(e["event_type"] == "rating" for e in rows)}
        split_stats.append({"partition": name, **manifest["counts"][name], "earliest_utc": min((e["event_timestamp"] for e in rows), default=""),
                            "latest_utc": max((e["event_timestamp"] for e in rows), default="")})
    manifest["files"] = {name: sha256(out / f"{name}.csv") for name in splits}
    (out / "split_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_csv(ROOT / "reports/modeling_split_statistics.csv", split_stats)

    # Export train-only popularity rankings for the complete catalog and metadata slices.
    train_counts = Counter(e["item_id"] for e in splits["train"] if e["event_type"] in POSITIVE)
    train_weighted = Counter()
    for event in splits["train"]:
        if event["event_type"] in POSITIVE:
            train_weighted[event["item_id"]] += config["popularity_event_weights"][event["event_type"]]
    popularity_rows = [{"item_id": item["item_id"], "name": item.get("name", ""), "category": item.get("category", ""), "region": item.get("region", ""),
                        "positive_event_count_train": train_counts[item["item_id"]], "weighted_popularity_train": train_weighted[item["item_id"]]} for item in items]
    popularity_rows.sort(key=lambda row: (-row["positive_event_count_train"], row["item_id"]))
    top_rows = [{**row, "rank": rank, "slice": "catalog"} for rank, row in enumerate(popularity_rows[:10], 1)]
    for field in ("category", "region"):
        for value in sorted({row[field] for row in popularity_rows if row[field]}):
            ranked = sorted((row for row in popularity_rows if row[field] == value), key=lambda row: (-row["positive_event_count_train"], row["item_id"]))
            top_rows.extend({**row, "rank": rank, "slice": f"{field}:{value}"} for rank, row in enumerate(ranked[:10], 1))
    write_csv(ROOT / "reports/popularity_top_items.csv", top_rows)

    metadata_rows = []
    for field in ("price_min", "ticket_price_min", "duration_min", "duration_max", "opening_hours"):
        known = sum(bool((item.get(field) or "").strip()) for item in items)
        metadata_rows.append({"constraint_field": field, "catalog_items": len(items), "items_with_value": known, "coverage": known / len(items) if items else 0,
                             "constraint_evaluated": False, "reason": "time-varying/current metadata lacks complete point-in-time availability proof" if field in {"price_min", "ticket_price_min", "opening_hours"} else "metadata coverage recorded; no user constraint policy defined"})
    write_csv(ROOT / "reports/constraint_metadata_coverage.csv", metadata_rows)

    features, _, _ = build_item_features(items, sources, config["content_feature_weights"])
    feature_similarity = (features @ features.T).toarray()
    alphas = tuple(config["hybrid"]["alpha_candidates"])
    ks = tuple(config["evaluation_k"])
    popularity_weight = config["hybrid"]["popularity_weight"]
    models = RecommenderSet(users, items, splits["train"], features, config["popularity_event_weights"])
    validation_rows, validation_groups = evaluate(models, splits["validation"], users, items, feature_similarity, "validation", alphas, ks, popularity_weight)
    # Alpha selected using only validation NDCG@10; deterministic fixed search grid.
    hybrid = [r for r in validation_rows if r["model"].startswith("hybrid_") and r["k"] == 10]
    best = max(hybrid, key=lambda r: (r["ndcg"], r["recall"], r["model"])) if hybrid else None
    selected_alpha = float(best["model"].split("a")[-1]) if best else 0.5
    # Only the validation-selected hybrid alpha is evaluated on test; no test tuning/grid search.
    test_rows, test_groups = evaluate(models, splits["test"], users, items, feature_similarity, "test", (selected_alpha,), ks, popularity_weight)
    write_csv(ROOT / "reports/model_comparison.csv", validation_rows + test_rows)
    write_csv(ROOT / "reports/model_metrics_by_category.csv", [r for r in validation_groups + test_groups if r["dimension"] == "category"])
    write_csv(ROOT / "reports/model_metrics_by_region.csv", [r for r in validation_groups + test_groups if r["dimension"] == "region"])
    write_csv(ROOT / "reports/model_metrics_by_archetype.csv", [r for r in validation_groups + test_groups if r["dimension"] == "archetype"])
    (ROOT / "reports/hybrid_alpha_selection.json").write_text(json.dumps({"selection_split": "validation", "metric": "NDCG@10", "candidate_alphas": ALPHAS,
        "selected_alpha": selected_alpha, "popularity_weight": popularity_weight, "validation_metrics": best}, indent=2) + "\n", encoding="utf-8")

    # Cold-start accounting from the fixed split plus low-history cohorts.
    positive_counts = Counter(e["user_id"] for e in splits["train"] if e["event_type"] in POSITIVE)
    history_count = Counter(e["user_id"] for e in splits["train"] if e["event_type"] in POSITIVE)
    cold_rows = []
    for cohort, ids in (("new_users_in_test", sorted({e["user_id"] for e in splits["test"]} - train_users)),
                        ("low_history_1_2_positive_pairs", sorted(u for u in {r["user_id"] for r in users} if 1 <= history_count[u] <= 2)),
                        ("no_positive_train_history", sorted(set(required["user_id"]) - set(positive_counts)))):
        cold_rows.append({"cohort": cohort, "users": len(ids), "items_unseen_in_train": len(set(e["item_id"] for e in splits["test"]) - train_items),
                          "handling": "popularity/content fallback; collaborative has no learned user signal" if cohort != "new_users_in_test" else "none observed in temporal test"})
    cold_rows.append({"cohort": "new_items_in_test", "users": len({e["user_id"] for e in splits["test"]}), "items_unseen_in_train": len(set(e["item_id"] for e in splits["test"]) - train_items),
                      "handling": "content metadata or global popularity; CF cannot recommend unseen items"})
    write_csv(ROOT / "reports/cold_start_metrics.csv", cold_rows)

    # Train-only rating baseline report keeps explicit feedback separate from implicit matrices.
    train_ratings = [float(e["rating"]) for e in splits["train"] if e["event_type"] == "rating" and e["rating"]]
    val_ratings = [float(e["rating"]) for e in splits["validation"] if e["event_type"] == "rating" and e["rating"]]
    test_ratings = [float(e["rating"]) for e in splits["test"] if e["event_type"] == "rating" and e["rating"]]
    rating_baseline = sum(train_ratings) / len(train_ratings) if train_ratings else 3.0
    rating_rows = [{"partition": name, "rating_events": len(values), "train_mean_baseline": rating_baseline,
                    "mae": sum(abs(v-rating_baseline) for v in values)/len(values) if values else ""} for name, values in (("train", train_ratings), ("validation", val_ratings), ("test", test_ratings))]
    write_csv(ROOT / "reports/explicit_rating_baseline.csv", rating_rows)

    # Input immutability checksum report.
    after_rows = [{**row, "sha256_after": sha256(ROOT / row["path"]), "unchanged": sha256(ROOT / row["path"]) == row["sha256_before"]} for row in checks]
    write_csv(ROOT / "reports/modeling_input_checksums_after.csv", after_rows)
    print(json.dumps({"split_counts": manifest["counts"], "selected_alpha": selected_alpha,
                      "validation_rows": len(validation_rows), "test_rows": len(test_rows), "input_files_unchanged": all(r["unchanged"] for r in after_rows)}, indent=2))


if __name__ == "__main__": main()
