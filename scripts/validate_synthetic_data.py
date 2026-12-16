from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
DATA = ROOT / "data" / "processed" / "synthetic"
REPORTS = ROOT / "reports"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def distribution_rows(dim, counter, total):
    return [dict(dimension=dim, value=k, count=v, share=round(v / total, 6) if total else 0) for k, v in sorted(counter.items(), key=lambda x: str(x[0]))]


def md_table(title, counter, total):
    lines = [f"### {title}", "", "| Category / value | Count | Share |", "|---|---:|---:|"]
    for value, count in sorted(counter.items(), key=lambda x: str(x[0])):
        share = count / total if total else 0
        lines.append(f"| {value} | {count} | {share:.1%} |")
    return lines + [""]


users = read_csv(DATA / "users.csv")
interactions = read_csv(DATA / "interactions.csv")
items = read_csv(ROOT / "data" / "processed" / "tourism_catalog" / "items_v4.csv")
features = read_csv(DATA / "item_feature_mapping.csv")
config = json.loads((ROOT / "config" / "synthetic_data_config.json").read_text(encoding="utf-8"))
errors, warnings = [], []
if len(users) != 200: errors.append(f"expected 200 users, got {len(users)}")
if not 5000 <= len(interactions) <= 15000: errors.append(f"interaction count outside 5000-15000: {len(interactions)}")
if len({u["user_id"] for u in users}) != len(users): errors.append("duplicate user_id")
if len({r["interaction_id"] for r in interactions}) != len(interactions): errors.append("duplicate interaction_id")
user_ids, item_ids = {r["user_id"] for r in users}, {r["item_id"] for r in items}
valid_categories = {"nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"}
valid_regions = {"Bắc", "Trung", "Nam"}
required = ["user_id", "user_type", "preferred_categories", "preferred_regions", "budget_min", "budget_max", "trip_duration_days", "travel_style", "preferred_group_size", "preferred_season", "origin", "created_at"]
for u in users:
    if any(not u.get(f) for f in required): errors.append(f"missing required user field: {u.get('user_id')}"); continue
    if u["origin"] != "synthetic": errors.append(f"non-synthetic origin: {u['user_id']}")
    try:
        if int(u["budget_min"]) < 0 or int(u["budget_max"]) < int(u["budget_min"]): errors.append(f"invalid budget: {u['user_id']}")
        if not 1 <= int(u["trip_duration_days"]) <= 7: errors.append(f"invalid trip duration: {u['user_id']}")
    except ValueError: errors.append(f"nonnumeric user budget/duration: {u['user_id']}")
    for f, lo, hi in (("preferred_categories", 1, 3), ("secondary_categories", 0, 2), ("disliked_categories", 0, 2), ("preferred_regions", 1, 3)):
        vals = [x for x in u[f].split("|") if x]
        if not lo <= len(vals) <= hi: errors.append(f"{f} cardinality invalid: {u['user_id']}")
        allowed = valid_regions if f == "preferred_regions" else valid_categories
        if any(v not in allowed for v in vals): errors.append(f"invalid {f} value: {u['user_id']}")

event_types = {"view", "like", "save", "visit", "rating"}
user_by_id = {u["user_id"]: u for u in users}
item_by_id = {i["item_id"]: i for i in items}
seen_events = set()
pair_session_events = defaultdict(list)
user_events, item_events = Counter(), Counter()
user_cats, item_event_types = defaultdict(set), Counter()
event_counters, category_counter, region_counter = Counter(), Counter(), Counter()
timestamps = []
for r in interactions:
    if r["user_id"] not in user_ids: errors.append(f"unknown user: {r['interaction_id']}")
    if r["item_id"] not in item_ids: errors.append(f"unknown item: {r['interaction_id']}")
    if r["event_type"] not in event_types: errors.append(f"invalid event type: {r['interaction_id']}")
    if r["source"] != "synthetic": errors.append(f"non-synthetic source: {r['interaction_id']}")
    if r["generation_seed"] != str(config["seed"]): errors.append(f"wrong seed: {r['interaction_id']}")
    if (r["event_type"] == "rating") != bool(r["rating"]): errors.append(f"rating/event mismatch: {r['interaction_id']}")
    if r["rating"]:
        try:
            if not 1 <= int(r["rating"]) <= 5: errors.append(f"rating out of range: {r['interaction_id']}")
        except ValueError: errors.append(f"nonnumeric rating: {r['interaction_id']}")
    key = (r["user_id"], r["item_id"], r["event_type"])
    if key in seen_events: errors.append(f"duplicate user-item-event: {key}")
    seen_events.add(key)
    try: ts = parse_ts(r["event_timestamp"])
    except (ValueError, AttributeError): errors.append(f"invalid timestamp: {r['interaction_id']}"); continue
    timestamps.append(ts)
    pair_session_events[(r["user_id"], r["item_id"], r["session_id"])].append((r["event_type"], ts))
    if r["user_id"] in user_by_id and ts < parse_ts(user_by_id[r["user_id"]]["created_at"]): errors.append(f"event precedes profile creation: {r['interaction_id']}")
    if r["item_id"] in item_by_id:
        cat = item_by_id[r["item_id"]]["category"]
        event_counters[r["event_type"]] += 1
        category_counter[cat] += 1
        region_counter[item_by_id[r["item_id"]]["region"]] += 1
        user_cats[r["user_id"]].add(cat)
    user_events[r["user_id"]] += 1
    item_events[r["item_id"]] += 1
if timestamps != sorted(timestamps): errors.append("interaction CSV is not chronologically ordered")
if timestamps:
    start = parse_ts(config["time_window_start"])
    end = parse_ts(config["time_window_end"])
    if min(timestamps) < start or max(timestamps) > end: errors.append("event timestamp outside configured window")
for key, seq in pair_session_events.items():
    seq.sort(key=lambda x: x[1])
    if any(event != "view" for event, _ in seq) and not any(event == "view" for event, _ in seq):
        errors.append(f"consequential event without a view in session: {key}")
    if any(event != "view" for event, _ in seq) and seq[0][0] != "view":
        errors.append(f"view does not precede follow-up event: {key}")

zero_users = user_ids - set(user_events)
zero_items = item_ids - set(item_events)
if zero_users: warnings.append(f"users with no interaction: {len(zero_users)}")
if zero_items: warnings.append(f"items with no interaction: {len(zero_items)}")
single_category = [u for u in user_ids if len(user_cats[u]) <= 1]
if single_category: warnings.append(f"users with interactions in only one category: {len(single_category)}")
if item_events and max(item_events.values()) > len(interactions) * 0.15: warnings.append("one item exceeds 15% of all interactions")
if len(user_events) and max(user_events.values()) > len(interactions) * 0.035: warnings.append("one user exceeds 3.5% of all interactions")

# Build detailed distribution artifacts.
dist = []
dist += distribution_rows("event_type", event_counters, len(interactions))
dist += distribution_rows("item_category", category_counter, len(interactions))
dist += distribution_rows("item_region", region_counter, len(interactions))
dist += distribution_rows("user_archetype", Counter(u["user_type"] for u in users), len(users))
dist += distribution_rows("preferred_category", Counter(c for u in users for c in u["preferred_categories"].split("|") if c), sum(len(u["preferred_categories"].split("|")) for u in users))
dist += distribution_rows("trip_duration_days", Counter(u["trip_duration_days"] for u in users), len(users))
budget_bins = Counter("<500k" if int(u["budget_max"]) < 500000 else "500k-2m" if int(u["budget_max"]) < 2000000 else "2m-5m" if int(u["budget_max"]) < 5000000 else "5m+" for u in users)
dist += distribution_rows("budget_max_band", budget_bins, len(users))
rating_counter = Counter(r["rating"] for r in interactions if r["rating"])
dist += distribution_rows("rating", rating_counter, sum(rating_counter.values()))
timeline = Counter(parse_ts(r["event_timestamp"]).strftime("%Y-%m") for r in interactions)
dist += distribution_rows("timeline_month", timeline, len(interactions))
write_csv(REPORTS / "synthetic_interactions_distribution.csv", dist, ["dimension", "value", "count", "share"])

user_dist = []
user_dist += distribution_rows("user_type", Counter(u["user_type"] for u in users), len(users))
user_dist += distribution_rows("preferred_category", Counter(c for u in users for c in u["preferred_categories"].split("|") if c), sum(len(u["preferred_categories"].split("|")) for u in users))
user_dist += distribution_rows("preferred_region", Counter(c for u in users for c in u["preferred_regions"].split("|") if c), sum(len(u["preferred_regions"].split("|")) for u in users))
user_dist += distribution_rows("budget_max_band", budget_bins, len(users))
user_dist += distribution_rows("trip_duration_days", Counter(u["trip_duration_days"] for u in users), len(users))
write_csv(REPORTS / "synthetic_users_distribution.csv", user_dist, ["dimension", "value", "count", "share"])

popularity = []
for i in items:
    c = item_events[i["item_id"]]
    popularity.append({"item_id": i["item_id"], "name": i["name"], "category": i["category"], "province": i["province"], "region": i["region"], "interaction_count": c, "unique_users": len({r["user_id"] for r in interactions if r["item_id"] == i["item_id"]}), "share_of_interactions": round(c / len(interactions), 6) if interactions else 0})
popularity.sort(key=lambda r: (-r["interaction_count"], r["item_id"]))
write_csv(REPORTS / "synthetic_item_popularity.csv", popularity, list(popularity[0]))

user_counts = Counter(user_events.values())
item_counts = Counter(item_events.values())
ratings = [int(r["rating"]) for r in interactions if r["rating"]]
event_share = {k: round(v / len(interactions), 4) for k, v in event_counters.items()}
feature_counts = {f: sum(x[f] == "True" for x in features) for f in ("price_available", "duration_available", "coordinates_available")}

report = [
    "# Synthetic data generation report — Task 05", "",
    f"**Seed:** {config['seed']}  ", f"**Users:** {len(users)}  ", f"**Interactions:** {len(interactions)}  ",
    f"**Timestamp range:** {min(timestamps).isoformat() if timestamps else 'n/a'} — {max(timestamps).isoformat() if timestamps else 'n/a'}", "",
    "## Summary", "",
    f"- Items: {len(items)}; items with at least one interaction: {len(set(item_events))}; users without interactions: {len(zero_users)}.",
    f"- Interaction event mix: `{json.dumps(event_share, ensure_ascii=False)}`.",
    f"- Rating events: {len(ratings)}; mean rating: {sum(ratings)/len(ratings):.2f} if available." if ratings else "- Rating events: 0.",
    f"- Interactions/user: min {min(user_events.values(), default=0)}, median {sorted(user_events.values())[len(user_events)//2] if user_events else 0}, max {max(user_events.values(), default=0)}.",
    f"- Interactions/item: min {min(item_events.values(), default=0)}, median {sorted(item_events.values())[len(item_events)//2] if item_events else 0}, max {max(item_events.values(), default=0)}.",
    "", "## Distributions", "",
    "The complete distributions are also in `reports/synthetic_users_distribution.csv`, `reports/synthetic_interactions_distribution.csv`, and `reports/synthetic_item_popularity.csv`.",
    "", "## Item feature mapping and missing metadata", "",
    f"Only {feature_counts['price_available']} items have a dated, sourced price eligible for the soft budget signal; {feature_counts['duration_available']} have duration, and {feature_counts['coordinates_available']} have coordinates. Unknown price/duration is not treated as zero or as a match. The feature mapping preserves each item's verification status and price status. Secondary prices without effective dates are not treated as current and are excluded from budget scoring.",
    "", "## Generation assumptions", "",
    "Users are fictional archetypes with correlated category/region interests, budget and travel style. Each user has 1–3 preferred categories, 0–2 secondary/disliked categories, 1–3 regions, a 1–7 day trip, and varied budget/group/season/style. User-item affinity is probabilistic: interests and region give soft weight, dated sourced prices give only a weak budget signal, and random noise preserves serendipity. Every chosen item first receives a view; optional like/save/visit/rating events follow it. Ratings depend noisily on category fit, region and a broad baseline, so they are not deterministic labels.",
    "", "## Leakage and temporal split", "",
    "Every event timestamp is after the synthetic profile creation time and within the configured 12-month window. Rows are sorted chronologically. These timestamps support a future temporal split, but Task 07 must define the cutoff and keep the held-out future events separate from profile/event aggregates used for training. User profile preferences are generation inputs and should not be treated as interaction-derived labels or evaluation ground truth.",
    "", "## Bias and limitations", "",
    "Synthetic behavior is illustrative, not survey data or a model of real Vietnamese travelers. Catalog imbalance (many culture/nature items, only one food item, no adventure/resort items) carries into interaction category counts. Missing metadata reduces what can be simulated; popularity is generated from stochastic affinity and does not represent real-world demand. User profiles deliberately vary and do not constrain interactions to preferred categories.",
    "", "## Validation", "",
    f"Result: **{'PASS' if not errors else 'FAIL'}**, {len(errors)} errors, {len(warnings)} warnings.",
]
anchor = report.index("The complete distributions are also in `reports/synthetic_users_distribution.csv`, `reports/synthetic_interactions_distribution.csv`, and `reports/synthetic_item_popularity.csv`.")
distribution_section = []
distribution_section += md_table("User archetypes", Counter(u["user_type"] for u in users), len(users))
distribution_section += md_table("Interaction event types", event_counters, len(interactions))
distribution_section += md_table("Interacted item categories", category_counter, len(interactions))
distribution_section += md_table("Interacted item regions", region_counter, len(interactions))
distribution_section += md_table("Ratings", rating_counter, sum(rating_counter.values()))
report[anchor + 1:anchor + 1] = distribution_section
if warnings:
    report += ["", "Warnings:", ""] + [f"- {w}" for w in warnings]
if errors:
    report += ["", "Errors:", ""] + [f"- {e}" for e in errors]
(ROOT / "docs" / "synthetic_data_generation_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

print(f"Users: {len(users)}; interactions: {len(interactions)}; interacted items: {len(set(item_events))}; users without interactions: {len(zero_users)}")
print(f"Event distribution: {event_counters}")
print(f"Ratings: {len(ratings)}; mean={sum(ratings)/len(ratings):.2f}" if ratings else "Ratings: 0")
print(f"Errors: {len(errors)}; warnings: {len(warnings)}")
for w in warnings: print("WARNING:", w)
for e in errors: print("ERROR:", e)
if errors: raise SystemExit(1)
print("PASS")
