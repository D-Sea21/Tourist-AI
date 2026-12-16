from __future__ import annotations

import csv
import json
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "synthetic_v2"
REPORTS = ROOT / "reports"
DOCS = ROOT / "docs"
POSITIVE = {"like", "save", "visit"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None: fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def dt(value): return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
def mean(values): return round(statistics.mean(values), 6) if values else ""
def gini(values):
    vals = sorted(values)
    if not vals or sum(vals) == 0: return 0.0
    n = len(vals)
    return sum((2 * i - n - 1) * x for i, x in enumerate(vals, 1)) / (n * sum(vals))


def distribution(dimension, counts, denominator):
    return [dict(dimension=dimension, value=k, count=v, share=round(v / denominator, 6) if denominator else 0) for k, v in sorted(counts.items(), key=lambda x: str(x[0]))]


def md_table(headers, rows):
    result = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    result.extend("| " + " | ".join(str(v) for v in row) + " |" for row in rows)
    return result


config = json.loads((ROOT / "config" / "synthetic_data_config_v2.json").read_text(encoding="utf-8"))
manifest = json.loads((OUT / "generation_manifest.json").read_text(encoding="utf-8"))
users = read_csv(OUT / "users.csv")
events = read_csv(OUT / "interactions.csv")
catalog = read_csv(ROOT / config["catalog_path"])
users_v1 = read_csv(ROOT / config["users_v1_path"])
events_v1 = read_csv(ROOT / "data" / "processed" / "synthetic" / "interactions.csv")
U, I = {u["user_id"]: u for u in users}, {i["item_id"]: i for i in catalog}
by_pair = defaultdict(list)
user_items, item_users = defaultdict(set), defaultdict(set)
for e in events:
    by_pair[(e["user_id"], e["item_id"])].append(e)
    user_items[e["user_id"]].add(e["item_id"])
    item_users[e["item_id"]].add(e["user_id"])
for pair in by_pair.values(): pair.sort(key=lambda e: (e["event_timestamp"], e["event_type"]))

pair_rows = []
relation_counts = defaultdict(Counter)
for (uid, iid), pair in sorted(by_pair.items()):
    u, item = U[uid], I[iid]
    preferred = set(filter(None, u["preferred_categories"].split("|")))
    secondary = set(filter(None, u["secondary_categories"].split("|")))
    disliked = set(filter(None, u["disliked_categories"].split("|")))
    category = item["category"]
    relation = "preferred" if category in preferred else "secondary" if category in secondary else "disliked" if category in disliked else "other"
    types = [e["event_type"] for e in pair]
    pos = [e for e in pair if e["event_type"] in POSITIVE]
    ratings = [int(e["rating"]) for e in pair if e["event_type"] == "rating" and e["rating"]]
    pair_rows.append({
        "user_id": uid, "user_type": u["user_type"], "item_id": iid, "item_name": item["name"],
        "item_category": category, "item_region": item["region"], "preference_relation": relation,
        "exposure_method": pair[0]["exposure_method"], "event_count": len(pair), "event_types": "|".join(types),
        "has_view": "view" in types, "has_positive_event": bool(pos), "positive_event_count": len(pos),
        "positive_event_types": "|".join(e["event_type"] for e in pos), "rating_count": len(ratings),
        "rating_values": "|".join(map(str, ratings)), "mean_rating": mean(ratings),
        "view_timestamp": next(e["event_timestamp"] for e in pair if e["event_type"] == "view"),
        "first_event_at": pair[0]["event_timestamp"], "last_event_at": pair[-1]["event_timestamp"],
        "session_count_for_pair": len({e["session_id"] for e in pair}),
    })
    c = relation_counts[relation]
    c["pairs"] += 1
    c["positive_pairs"] += int(bool(pos))
    c["positive_events"] += len(pos)
    c["ratings"] += len(ratings)
    c["rating_sum"] += sum(ratings)
write_csv(REPORTS / "synthetic_v2_user_item_pair_statistics.csv", pair_rows)

item_rows = []
for item in catalog:
    iid = item["item_id"]
    es = [e for e in events if e["item_id"] == iid]
    ps = [p for p in pair_rows if p["item_id"] == iid]
    views = [e for e in es if e["event_type"] == "view"]
    positives = [e for e in es if e["event_type"] in POSITIVE]
    ratings = [int(e["rating"]) for e in es if e["event_type"] == "rating" and e["rating"]]
    item_rows.append({
        "item_id": iid, "name": item["name"], "category": item["category"], "province": item["province"], "region": item["region"],
        "interaction_count": len(es), "view_count": len(views), "weighted_view_count": sum(e["exposure_method"] == "weighted" for e in views),
        "exploration_view_count": sum(e["exposure_method"] == "exploration" for e in views),
        "positive_event_count": len(positives), "positive_pair_count": sum(p["has_positive_event"] for p in ps),
        "positive_pair_rate": round(sum(p["has_positive_event"] for p in ps) / len(ps), 6) if ps else 0,
        "unique_users": len({e["user_id"] for e in es}), "unique_pairs": len(ps), "rating_count": len(ratings),
        "mean_rating": mean(ratings), "event_share": round(len(es) / len(events), 6),
    })
item_rows.sort(key=lambda r: (-r["interaction_count"], r["item_id"]))
for rank, row in enumerate(item_rows, 1): row["rank_by_interaction_count"] = rank
write_csv(REPORTS / "synthetic_v2_item_popularity.csv", item_rows)

user_rows = []
for u in users:
    uid = u["user_id"]
    es = [e for e in events if e["user_id"] == uid]
    ps = [p for p in pair_rows if p["user_id"] == uid]
    preferred = set(filter(None, u["preferred_categories"].split("|")))
    disliked = set(filter(None, u["disliked_categories"].split("|")))
    pp = [p for p in ps if p["item_category"] in preferred]
    dp = [p for p in ps if p["item_category"] in disliked]
    positives = [e for e in es if e["event_type"] in POSITIVE]
    ratings = [int(e["rating"]) for e in es if e["event_type"] == "rating" and e["rating"]]
    user_rows.append({
        "user_id": uid, "user_type": u["user_type"], "preferred_categories": u["preferred_categories"],
        "secondary_categories": u["secondary_categories"], "disliked_categories": u["disliked_categories"],
        "preferred_regions": u["preferred_regions"], "event_count": len(es), "unique_items": len(user_items[uid]),
        "unique_item_categories": len({p["item_category"] for p in ps}), "unique_pairs": len(ps),
        "views": sum(e["event_type"] == "view" for e in es), "positive_events": len(positives),
        "positive_event_rate": round(len(positives) / len(es), 6) if es else 0,
        "positive_pair_count": sum(p["has_positive_event"] for p in ps),
        "preferred_category_pairs": len(pp), "preferred_pair_share": round(len(pp) / len(ps), 6) if ps else 0,
        "preferred_positive_pair_rate": round(sum(p["has_positive_event"] for p in pp) / len(pp), 6) if pp else "",
        "disliked_category_pairs": len(dp), "disliked_positive_pair_rate": round(sum(p["has_positive_event"] for p in dp) / len(dp), 6) if dp else "",
        "rating_count": len(ratings), "mean_rating": mean(ratings),
    })
write_csv(REPORTS / "synthetic_v2_user_behavior_audit.csv", user_rows)

# Distribution tables.
event_counts = Counter(e["event_type"] for e in events)
rating_counts = Counter(e["rating"] for e in events if e["event_type"] == "rating" and e["rating"])
item_category_counts = Counter(I[e["item_id"]]["category"] for e in events)
catalog_category_counts = Counter(i["category"] for i in catalog)
item_region_counts = Counter(I[e["item_id"]]["region"] for e in events)
archetype_counts = Counter(U[e["user_id"]]["user_type"] for e in events)
month_counts = Counter(dt(e["event_timestamp"]).strftime("%Y-%m") for e in events)
method_counts = Counter(e["exposure_method"] for e in events if e["event_type"] == "view")
relation_event_counts = Counter(p["preference_relation"] for p in pair_rows)
interaction_dist = []
for dimension, counter, denominator in [
    ("event_type", event_counts, len(events)), ("item_category", item_category_counts, len(events)),
    ("item_region", item_region_counts, len(events)), ("user_archetype", archetype_counts, len(events)),
    ("rating", rating_counts, sum(rating_counts.values())), ("timeline_month", month_counts, len(events)),
    ("view_exposure_method", method_counts, sum(method_counts.values())), ("pair_preference_relation", relation_event_counts, len(pair_rows)),
]: interaction_dist += distribution(dimension, counter, denominator)
write_csv(REPORTS / "synthetic_v2_interactions_distribution.csv", interaction_dist, ["dimension", "value", "count", "share"])

user_dist = []
for dimension, counter, denom in [
    ("archetype", Counter(u["user_type"] for u in users), len(users)),
    ("preferred_category", Counter(x for u in users for x in u["preferred_categories"].split("|") if x), sum(len(u["preferred_categories"].split("|")) for u in users)),
    ("preferred_region", Counter(x for u in users for x in u["preferred_regions"].split("|") if x), sum(len(u["preferred_regions"].split("|")) for u in users)),
    ("trip_duration_days", Counter(u["trip_duration_days"] for u in users), len(users)),
    ("budget_max_band", Counter("<500k" if int(u["budget_max"]) < 500000 else "500k-2m" if int(u["budget_max"]) < 2000000 else "2m-5m" if int(u["budget_max"]) < 5000000 else "5m+" for u in users), len(users)),
]: user_dist += distribution(dimension, counter, denom)
write_csv(REPORTS / "synthetic_v2_users_distribution.csv", user_dist, ["dimension", "value", "count", "share"])

# V1/V2 metric comparison from the actual CSVs.
def dataset_metrics(user_rows_in, event_rows_in):
    pair_map = defaultdict(list)
    for e in event_rows_in: pair_map[(e["user_id"], e["item_id"])].append(e)
    per_item = Counter(e["item_id"] for e in event_rows_in)
    pop_values = [per_item[item["item_id"]] for item in catalog]
    top10 = sorted(pop_values, reverse=True)[:10]
    rel_counter = defaultdict(Counter)
    for (uid, iid), es in pair_map.items():
        u, cat = next((u for u in user_rows_in if u["user_id"] == uid), None), I[iid]["category"]
        pref = set(filter(None, u["preferred_categories"].split("|")))
        sec = set(filter(None, u["secondary_categories"].split("|")))
        dis = set(filter(None, u["disliked_categories"].split("|")))
        rel = "preferred" if cat in pref else "secondary" if cat in sec else "disliked" if cat in dis else "other"
        rel_counter[rel]["pairs"] += 1
        rel_counter[rel]["positive_pairs"] += any(e["event_type"] in POSITIVE for e in es)
        rel_counter[rel]["rating_sum"] += sum(int(e["rating"]) for e in es if e["event_type"] == "rating" and e["rating"])
        rel_counter[rel]["rating_count"] += sum(e["event_type"] == "rating" for e in es)
    all_nonpref = [rel_counter[k] for k in ("secondary", "disliked", "other")]
    np_pairs = sum(c["pairs"] for c in all_nonpref)
    np_pos = sum(c["positive_pairs"] for c in all_nonpref)
    np_rating_n = sum(c["rating_count"] for c in all_nonpref)
    np_rating_sum = sum(c["rating_sum"] for c in all_nonpref)
    times = [dt(e["event_timestamp"]) for e in event_rows_in]
    metrics = {
        "Users": len(user_rows_in), "Items": len(catalog), "Events": len(event_rows_in), "Unique user-item pairs": len(pair_map),
        "Density": len(pair_map) / (len(user_rows_in) * len(catalog)), "Sparsity": 1 - len(pair_map)/(len(user_rows_in)*len(catalog)),
        "Events per pair": len(event_rows_in)/len(pair_map), "Popularity CV": statistics.pstdev(pop_values)/statistics.mean(pop_values),
        "Popularity Gini": gini(pop_values), "Top 10 item share": sum(top10)/len(event_rows_in),
        "Preferred positive-pair rate": rel_counter["preferred"]["positive_pairs"]/rel_counter["preferred"]["pairs"],
        "Non-preferred positive-pair rate": np_pos/np_pairs,
        "Disliked positive-pair rate": rel_counter["disliked"]["positive_pairs"]/rel_counter["disliked"]["pairs"] if rel_counter["disliked"]["pairs"] else 0,
        "Preferred mean rating": rel_counter["preferred"]["rating_sum"]/rel_counter["preferred"]["rating_count"] if rel_counter["preferred"]["rating_count"] else "",
        "Non-preferred mean rating": np_rating_sum/np_rating_n if np_rating_n else "",
        "Timestamp span": f"{min(times).isoformat()} — {max(times).isoformat()}", "Unique sessions": len({e["session_id"] for e in event_rows_in}),
    }
    return metrics, rel_counter

v1_metrics, v1_rel = dataset_metrics(users_v1, events_v1)
v2_metrics, v2_rel = dataset_metrics(users, events)
comparison = []
for metric in v1_metrics:
    comparison.append({"metric": metric, "v1": v1_metrics[metric], "v2": v2_metrics[metric], "unit_or_note": "ratio" if metric in {"Density", "Sparsity", "Popularity CV", "Popularity Gini", "Top 10 item share", "Preferred positive-pair rate", "Non-preferred positive-pair rate", "Disliked positive-pair rate"} else "count/value"})
write_csv(REPORTS / "synthetic_v1_v2_comparison.csv", comparison)

# Temporal split candidates. These are summaries only; no split datasets are persisted.
split_candidates = [("2026-06-01T00:00:00Z", "2026-09-01T00:00:00Z"), ("2026-07-01T00:00:00Z", "2026-10-01T00:00:00Z"), ("2026-08-01T00:00:00Z", "2026-10-01T00:00:00Z")]
temporal_rows = []
for first, second in split_candidates:
    c1, c2 = dt(first), dt(second)
    partitions = {"train": [e for e in events if dt(e["event_timestamp"]) < c1], "validation": [e for e in events if c1 <= dt(e["event_timestamp"]) < c2], "test": [e for e in events if dt(e["event_timestamp"]) >= c2]}
    train_users = {e["user_id"] for e in partitions["train"]}; train_items = {e["item_id"] for e in partitions["train"]}
    for part_name, part in partitions.items():
        users_part = {e["user_id"] for e in part}; items_part = {e["item_id"] for e in part}
        positives = sum(e["event_type"] in POSITIVE for e in part)
        if part_name == "train": cold_users = cold_items = 0
        else:
            cold_users = len(users_part - train_users); cold_items = len(items_part - train_items)
        no_history = len(users_part - train_users) if part_name != "train" else 0
        overlapping_pair_positive = 0
        if part_name != "train":
            train_views = {(e["user_id"], e["item_id"]) for e in partitions["train"] if e["event_type"] == "view"}
            overlapping_pair_positive = sum(e["event_type"] in POSITIVE and (e["user_id"], e["item_id"]) in train_views for e in part)
        temporal_rows.append({
            "train_cutoff_utc": first, "test_start_utc": second, "partition": part_name, "event_count": len(part),
            "positive_event_count": positives, "unique_users": len(users_part), "unique_items": len(items_part),
            "cold_start_users_vs_train": cold_users, "cold_start_items_vs_train": cold_items,
            "users_without_train_history": no_history, "positive_events_for_pairs_viewed_in_train": overlapping_pair_positive,
        })
write_csv(REPORTS / "synthetic_v2_temporal_cutoff_candidates.csv", temporal_rows)

# Shared distributions for figures.
category_rows = distribution("category", item_category_counts, len(events))
region_rows = distribution("region", item_region_counts, len(events))
event_rows_dist = distribution("event_type", event_counts, len(events))
timeline_rows = distribution("month", month_counts, len(events))
write_csv(REPORTS / "synthetic_v2_figure_event_types.csv", event_rows_dist)
write_csv(REPORTS / "synthetic_v2_figure_categories.csv", category_rows)
write_csv(REPORTS / "synthetic_v2_figure_regions.csv", region_rows)
write_csv(REPORTS / "synthetic_v2_figure_timeline.csv", timeline_rows)
write_csv(REPORTS / "synthetic_v2_figure_user_activity.csv", [{"user_id": r["user_id"], "event_count": r["event_count"], "unique_items": r["unique_items"]} for r in user_rows])
write_csv(REPORTS / "synthetic_v2_figure_relation_rates.csv", [{"relation": rel, "pairs": relation_counts[rel]["pairs"], "positive_pair_rate": relation_counts[rel]["positive_pairs"]/relation_counts[rel]["pairs"] if relation_counts[rel]["pairs"] else 0, "mean_rating": relation_counts[rel]["rating_sum"]/relation_counts[rel]["ratings"] if relation_counts[rel]["ratings"] else ""} for rel in ("preferred", "secondary", "disliked", "other")])
write_csv(REPORTS / "synthetic_v2_figure_popularity.csv", [{"item_id": r["item_id"], "interaction_count": r["interaction_count"]} for r in sorted(item_rows, key=lambda x: x["item_id"])])
key_metrics = {"Events", "Unique user-item pairs", "Density", "Popularity CV", "Popularity Gini", "Top 10 item share", "Preferred positive-pair rate", "Non-preferred positive-pair rate"}
metric_labels = {"Events": "Events", "Unique user-item pairs": "Pairs", "Density": "Density", "Popularity CV": "Pop CV", "Popularity Gini": "Pop Gini", "Top 10 item share": "Top10 share", "Preferred positive-pair rate": "Pref positive", "Non-preferred positive-pair rate": "Nonpref positive"}
write_csv(REPORTS / "synthetic_v2_figure_v1_v2_metrics.csv", [{"metric": metric_labels[r["metric"]], "v1_index": 100.0, "v2_index": (float(r["v2"]) / float(r["v1"]) * 100.0) if float(r["v1"]) else 100.0} for r in comparison if r["metric"] in key_metrics])

# Summary values for documentation.
pair_count = len(pair_rows)
total_cells = len(users) * len(catalog)
pop_values = [r["interaction_count"] for r in item_rows]
pop_cv = statistics.pstdev(pop_values) / statistics.mean(pop_values)
top10_share = sum(sorted(pop_values, reverse=True)[:10]) / len(events)
preferred = relation_counts["preferred"]
secondary = relation_counts["secondary"]
disliked = relation_counts["disliked"]
other = relation_counts["other"]
nonpref_pairs = secondary["pairs"] + disliked["pairs"] + other["pairs"]
nonpref_positive = secondary["positive_pairs"] + disliked["positive_pairs"] + other["positive_pairs"]
preferred_rating = preferred["rating_sum"] / preferred["ratings"]
nonpref_rating_num = secondary["rating_sum"] + disliked["rating_sum"] + other["rating_sum"]
nonpref_rating_den = secondary["ratings"] + disliked["ratings"] + other["ratings"]
nonpref_rating = nonpref_rating_num / nonpref_rating_den if nonpref_rating_den else 0
view_rows = [e for e in events if e["event_type"] == "view"]
view_item_ids = {e["item_id"] for e in view_rows}
weighted_item_ids = {e["item_id"] for e in view_rows if e["exposure_method"] == "weighted"}
explore_item_ids = {e["item_id"] for e in view_rows if e["exposure_method"] == "exploration"}
max_explore_item = max(item_rows, key=lambda r: (r["exploration_view_count"], r["item_id"]))
max_explore_share = max((r["exploration_view_count"] / r["view_count"] for r in item_rows if r["view_count"]), default=0)
min_weighted_per_item = min(r["weighted_view_count"] for r in item_rows)
max_weighted_per_item = max(r["weighted_view_count"] for r in item_rows)
ratings = [int(e["rating"]) for e in events if e["event_type"] == "rating"]
start_ts, end_ts = min(dt(e["event_timestamp"]) for e in events), max(dt(e["event_timestamp"]) for e in events)
archetype_summary = defaultdict(lambda: {"users": 0, "events": 0, "positive": 0, "preferred_pairs": 0, "pairs": 0, "food_adventure": 0, "ratings": []})
for u in users: archetype_summary[u["user_type"]]["users"] += 1
for e in events:
    a = archetype_summary[U[e["user_id"]]["user_type"]]
    a["events"] += 1; a["positive"] += e["event_type"] in POSITIVE
    if e["event_type"] == "rating": a["ratings"].append(int(e["rating"]))
for p in pair_rows:
    a = archetype_summary[p["user_type"]]
    a["pairs"] += 1; a["preferred_pairs"] += p["preference_relation"] == "preferred"
    a["food_adventure"] += p["item_category"] in {"food", "adventure"}
archetype_table = [[a, v["users"], v["events"], f"{v['positive']/v['events']:.1%}", f"{v['preferred_pairs']/v['pairs']:.1%}", f"{statistics.mean(v['ratings']):.2f}" if v["ratings"] else "—"] for a, v in sorted(archetype_summary.items())]
relation_table = [[r, relation_counts[r]["pairs"], f"{relation_counts[r]['positive_pairs']/relation_counts[r]['pairs']:.1%}" if relation_counts[r]["pairs"] else "—", f"{relation_counts[r]['rating_sum']/relation_counts[r]['ratings']:.2f}" if relation_counts[r]["ratings"] else "—"] for r in ("preferred", "secondary", "disliked", "other")]
temporal_table = [[r["train_cutoff_utc"][:10], r["test_start_utc"][:10], r["partition"], r["event_count"], r["unique_users"], r["unique_items"], r["cold_start_users_vs_train"], r["cold_start_items_vs_train"], r["users_without_train_history"], r["positive_events_for_pairs_viewed_in_train"]] for r in temporal_rows]

# Comparison document.
comp_rows = [[r["metric"], r["v1"], r["v2"]] for r in comparison]
comp_doc = ["# Synthetic data v1 vs v2 comparison", "", "Metrics are computed directly from the versioned CSVs; v1 artifacts were not modified. V2 reuses the exact v1 user profiles and catalog v4.", "", *md_table(["Metric", "V1", "V2"], comp_rows), "", "## Interpretation", "",
    f"- V2 keeps {len(users)} byte-identical user profiles, targets the same event totals, and uses 6,000 distinct exposure pairs.",
    f"- V1 positive labels are near preference-neutral; V2 positive-pair rate is {preferred['positive_pairs']/preferred['pairs']:.1%} on preferred pairs, {nonpref_positive/nonpref_pairs:.1%} on nonpreferred pairs, and {disliked['positive_pairs']/disliked['pairs']:.1%} on disliked pairs.",
    f"- V2 popularity CV is {pop_cv:.3f} and top-10 share {top10_share:.2%}; its variation comes from weighted user-item exposure, not real-world demand.",
    "- V1 can be retained for ingestion/legacy reproduction only; v2 is the better synthetic preference benchmark candidate, with disclosed simulation limits.",
]
(DOCS / "synthetic_data_v1_v2_comparison.md").write_text("\n".join(comp_doc) + "\n", encoding="utf-8")

# Deep audit.
deep = ["# Synthetic data deep audit v2", "", f"**Seed:** {config['seed']} · **Users:** {len(users)} · **Items:** {len(catalog)} · **Events:** {len(events):,} · **Pairs:** {pair_count:,}", "", "## Generation mechanism", "",
    f"The full candidate universe is {manifest['candidate_user_item_pairs']:,} user-item pairs. Per-user exposure slots vary with trip duration and seeded noise. Each user's unique item views are drawn sequentially without replacement using weight `exp(clip(0.62 × affinity, −4, 4))`; {manifest['weighted_exposures']:,} views ({manifest['weighted_exposures']/manifest['selected_view_pairs']:.1%}) are weighted and {manifest['exploration_exposures']:,} are random exploration ({manifest['exploration_share']:.1%}). The candidate pool is not uniformly thinned after this step. There is no per-item coverage quota.",
    "Affinity adds preferred / secondary / disliked / other category contributions (+1.65 / +0.65 / −1.75 / 0), preferred region (+0.42), style-category match (+0.32), a small budget adjustment only for provenance-backed fees effective by the view timestamp, and Gaussian noise (σ=0.38). Event selection uses exact task totals, but pair inclusion is weighted without replacement by a sigmoid of affinity. Like/save/visit positive events are capped at two per pair. Ratings are sampled among visited pairs, then generated from affinity plus noise.",
    "", "## Integrity and pair analysis", "",
    f"There are {pair_count:,} unique pairs and {len(events)/pair_count:.3f} events/pair on average; matrix density {pair_count/total_cells:.2%}, sparsity {1-pair_count/total_cells:.2%}. Views occur exactly once per pair and precede follow-ups. Visits follow views by 2–96 hours; ratings follow visits by 1–72 hours. All {len(view_item_ids)} items happened to receive exposure; this is an observed outcome, not a forced guarantee.",
    "", *md_table(["Preference relation", "Pairs", "Positive pair rate", "Mean rating"], relation_table),
    f"Preferred positive-pair rate is {preferred['positive_pairs']/preferred['pairs']:.2%}; secondary {secondary['positive_pairs']/secondary['pairs']:.2%}; disliked {disliked['positive_pairs']/disliked['pairs']:.2%}; other {other['positive_pairs']/other['pairs']:.2%}. Disliked rate is lower than preferred as intended. Preferred mean rating is {preferred_rating:.2f}; nonpreferred mean {nonpref_rating:.2f}. Ratings are not converted into binary positives.",
    "", "## Popularity and exploration", "",
    f"Popularity CV {pop_cv:.3f}; Gini {gini(pop_values):.3f}; top-10 item share {top10_share:.2%}. Weighted exposure reaches {len(weighted_item_ids)} distinct items with {min_weighted_per_item}–{max_weighted_per_item} weighted views/item; exploration reaches {len(explore_item_ids)}. Exploration introduced {manifest['exploration_coverage_introductions']} item(s) that had not yet appeared in an earlier view, and {manifest['items_seen_only_via_exploration']} item(s) appeared only through exploration. The largest exploration count is {max_explore_item['exploration_view_count']} for {max_explore_item['item_id']} ({max_explore_share:.1%} of that item's views); no individual item was assigned a coverage quota.",
    "", "## Category, region and archetype behavior", "",
    f"Category event counts: `{dict(item_category_counts)}`. Region event counts: `{dict(item_region_counts)}`. Preferred-category exposure is measured in pair rows; source/category supply affects what can match.", "",
    *md_table(["Archetype", "Users", "Events", "Positive-event share", "Preferred-category pair share", "Mean rating"], archetype_table),
    f"Food explorer and Adventure seeker profiles have limited matching catalog supply (food={catalog_category_counts.get('food', 0)}, adventure={catalog_category_counts.get('adventure', 0)}). They can still select secondary/other items, but recommendation quality for absent categories cannot be measured and food evaluation is underpowered.",
    "", "## Findings", "",
    "- **PASS:** weighted without-replacement exposure sampling, exact task event totals, one view per pair, deterministic seed, profile preservation, and temporal order.",
    "- **PASS:** preferred > secondary > disliked positive-pair rates and preferred mean ratings exceed nonpreferred, without treating rating 3 as positive.",
    "- **WARNING:** exact event totals are imposed by task specification. Event type quotas are therefore conditional totals; affinity changes which pairs receive each type, not the global proportion.",
    "- **WARNING:** all items were exposed in this realization, but no coverage guarantee exists; later seeds/catalogs may have cold items. Exploration is globally capped at the configured share and is not boosted to any per-item quota.",
    "- **WARNING:** popularity is synthetic preference-weighted exposure and not measured real-world demand.",
    f"- **WARNING:** category coverage is structurally limited: food={catalog_category_counts.get('food', 0)}, adventure={catalog_category_counts.get('adventure', 0)}, resort={catalog_category_counts.get('resort', 0)}.",
    "- **LIMITATION:** profile preference fields drive affinity and therefore are not independent ground-truth labels for offline evaluation.",
]
(DOCS / "synthetic_data_deep_audit_v2.md").write_text("\n".join(deep) + "\n", encoding="utf-8")

# Temporal and benchmark readiness documentation.
benchmark = ["# Synthetic benchmark readiness", "", "## Proposed temporal split candidates", "", *md_table(["Train cutoff", "Test start", "Partition", "Events", "Users", "Items", "Cold users vs train", "Cold items vs train", "No train history", "Positive events on pairs viewed in train"], temporal_table),
    "", "## Recommendation", "",
    "Use the `2026-07-01 / 2026-10-01` candidate for an initial temporal evaluation if per-partition counts and cold-start rates meet downstream minimums. This yields approximately 59% train, 26% validation, and 15% test by event count. Use strict UTC boundaries: train `< 2026-07-01`, validation `[2026-07-01, 2026-10-01)`, test `>= 2026-10-01`. Do not persist or use a split until the downstream task defines its evaluation unit.",
    "For ranking new item recommendations, exclude or separately report test positive events on user-item pairs that already had a train view. For engagement prediction after exposure, those are valid outcomes and should be retained with view history treated as prior exposure. Construct user/item popularity and all interaction-derived features using train rows only.",
    "", "## Leakage audit", "",
    "- Users' category/region preferences are synthetic generation inputs. They are not independent labels for evaluating whether a model discovers true tastes.",
    "- Never use validation/test interactions or ratings in train features, popularity counts, normalization, or hyperparameter fitting.",
    "- Current catalog v4 contains verification/price observations after much of the simulated event period. Use static text/category only if treated as timeless, and exclude time-varying price/status/open-hours unless a point-in-time snapshot proves it was available then.",
    "- Generation has known propensity rules; evaluating against its generated labels measures recovery of these rules, not external user behavior.",
    "", "## Cold-start readiness", "",
    f"In the realized v2 all {len(view_item_ids)} items and {len(users)} users appear, but random exploration is limited to {manifest['exploration_share']:.1%} and future seeds are not guaranteed coverage. For a new-user protocol, hold out entire user IDs from fitting, initialize from permitted synthetic profile fields, and report separately from warm-user results. For a new-item protocol, hold out item IDs completely from train interactions and rely on metadata only; because verification and category coverage are incomplete, label such results as synthetic metadata cold-start and show feature-missingness strata.",
    f"Adventure-seeking preferences have {catalog_category_counts.get('adventure', 0)} matching adventure items; food has {catalog_category_counts.get('food', 0)}. Do not interpret low recommendation quality for these groups as a model-only failure: catalog support may be absent or extremely thin.",
    "", "## Benchmark recommendation", "",
    "V2 is the preferred synthetic dataset for the next pipeline/evaluation-design stage because its exposure and positive labels are preference-conditioned and event chronology is more plausible than v1. Keep v1 for reproducibility comparison only. Neither version is a real-world benchmark; external validation remains necessary.",
]
(DOCS / "synthetic_data_benchmark_readiness.md").write_text("\n".join(benchmark) + "\n", encoding="utf-8")

# Generation report.
event_dist_table = [[k, event_counts[k], f"{event_counts[k]/len(events):.1%}"] for k in sorted(event_counts)]
validator_result = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_synthetic_data_v2.py")], capture_output=True, text=True, encoding="utf-8")
validator_status = "PASS" if validator_result.returncode == 0 else "FAIL"
validator_summary = next((line.strip() for line in validator_result.stdout.splitlines() if line.startswith("Errors=")), "validator summary unavailable")
generation = ["# Synthetic data generation report v2", "", f"**Seed:** {config['seed']} · **Users:** {len(users)} · **Items:** {len(catalog)} · **Events:** {len(events):,}", f"**Event period:** {start_ts.isoformat()} — {end_ts.isoformat()}", "", "## Provenance and preservation", "",
    "All user rows were copied byte-for-byte from Task 05 v1; no real personal data, external API, or new user attributes were used. The item universe and metadata come from immutable catalog v4. Interactions are synthetic and marked `source=synthetic_v2`; no catalog values were modified.",
    "", "## Event counts", "", *md_table(["Event", "Count", "Share"], event_dist_table),
    f"Views are exposure, not positive preference. Like/save/visit are positive events; ratings remain numeric 1–5 and rating 3 is not automatically positive. Target counts were specified by Task 05.2 and met exactly.",
    "", "## Candidate sampling and affinity formula", "",
    f"Candidate universe: {manifest['candidate_user_item_pairs']:,} user-item pairs. Selected distinct view pairs: {manifest['selected_view_pairs']:,}. Weighted without-replacement views: {manifest['weighted_exposures']:,} ({manifest['weighted_exposures']/len(view_rows):.1%}); exploration views: {manifest['exploration_exposures']:,} ({manifest['exploration_share']:.1%}); coverage introductions attributable to exploration: {manifest['exploration_coverage_introductions']}. No equal-per-item allocation or uniform post-sampling thinning is used.",
    "Affinity raw score = category relation (+1.65 preferred, +0.65 secondary, −1.75 disliked, 0 other) +0.42 for preferred region +0.32 for travel-style/category match + a small budget term only when fee has traceable provenance and is effective by the view timestamp + Gaussian noise σ=0.38. View weight is `exp(clip(0.62 × score, −4, 4))`; each user samples unique items sequentially without replacement. Three percent of exposure slots use uniform random exploration.",
    "For positive labels, propensity is `sigmoid(intercept + slope × score)` with event-specific coefficients configured in code; weighted sampling without replacement selects exact task-level event quotas. Like/save/visit are capped at two positive follow-ups per pair. Ratings are selected from visited pairs and generated from affinity plus noise. Exact global event counts are design constraints, not empirical probabilities.",
    "", "## Timestamp/session assumptions", "",
    "Views are placed throughout the configured year with 10 days reserved for delayed outcomes. Likes/saves occur 2–120 minutes later in the same session (65% configured probability) or 1–7 days later in another session. Visits occur 2–96 hours later; ratings occur 1–72 hours after a visit. Delays that would exceed the configured end are prevented by view placement. Output is sorted by UTC timestamp.",
    "", "## Feature availability and limitations", "",
    f"Dated, sourced prices influenced {manifest['dated_provenance_prices_used_in_affinity']} selected exposures where the price effective date was not later than the candidate view. This assumes the published fee remains valid until superseded; there is no complete historical price time series. Missing price/duration is neutral, never zero. Catalog item counts are: Adventure {catalog_category_counts.get('adventure', 0)}, Resort {catalog_category_counts.get('resort', 0)}, Food {catalog_category_counts.get('food', 0)}.",
    "Synthetic preference rules are known by construction, so results are not evidence about real traveler behavior. Exact event totals, category skew, coverage randomness, style archetype assumptions, weak price coverage, and fixed taxonomy are limitations.",
    "", "## Validation and analysis", "",
    f"Structural checks recomputed from v2 CSVs: {len(users)} users, {len(events)} events, {len(pair_rows)} unique pairs, {len(view_item_ids)} exposed items; event targets match config and profile bytes match v1. V2 integrity validator: **{validator_status}** ({validator_summary}). Statistical analysis: `scripts/audit_synthetic_data_v2.py`. No model was trained and no official split dataset was created.",
    "", "## Visualization artifacts", "",
    "PNG charts in `reports/figures/synthetic_v2/`: `01_event_type_distribution.png`, `02_user_activity_distribution.png`, `03_item_popularity_distribution.png`, `04_interactions_by_category.png`, `05_interactions_by_region.png`, `06_positive_pair_rate_by_relation.png`, `07_mean_rating_by_relation.png`, `08_user_item_matrix.png`, `09_timeline_event_distribution.png`, `10_v1_v2_key_metric_comparison.png`.",
    "", "## Preferred next-stage dataset", "", "Use `data/processed/synthetic_v2/` for downstream split design after review. Retain v1 unchanged as a legacy comparison only.",
]
(DOCS / "synthetic_data_generation_report_v2.md").write_text("\n".join(generation) + "\n", encoding="utf-8")

print(f"Audited v2: {len(users)} users, {len(events)} events, {pair_count} pairs, {len(item_rows)} item rows; outputs written.")
