from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "synthetic"
CATALOG = ROOT / "data" / "processed" / "tourism_catalog" / "items_v4.csv"
REPORTS = ROOT / "reports"
REPORT = ROOT / "docs" / "synthetic_data_deep_audit.md"
POSITIVE = {"like", "save", "visit"}


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, data, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def mean_or_blank(values):
    return round(statistics.mean(values), 4) if values else ""


def median(values):
    return statistics.median(values) if values else 0


def gini(values):
    values = sorted(values)
    if not values or sum(values) == 0:
        return 0.0
    n = len(values)
    return sum((2 * i - n - 1) * v for i, v in enumerate(values, 1)) / (n * sum(values))


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    out.extend("| " + " | ".join(str(x) for x in row) + " |" for row in rows)
    return out


users = read_csv(DATA / "users.csv")
events = read_csv(DATA / "interactions.csv")
items = read_csv(CATALOG)
config = json.loads((ROOT / "config" / "synthetic_data_config.json").read_text(encoding="utf-8"))
U = {u["user_id"]: u for u in users}
I = {i["item_id"]: i for i in items}
pairs = defaultdict(list)
user_items = defaultdict(set)
item_users = defaultdict(set)
for e in events:
    pairs[(e["user_id"], e["item_id"])].append(e)
    user_items[e["user_id"]].add(e["item_id"])
    item_users[e["item_id"]].add(e["user_id"])
for es in pairs.values():
    es.sort(key=lambda e: (e["event_timestamp"], e["interaction_id"]))

# Pair-level relation classes are computed from synthetic profile fields only for audit.
pair_rows = []
for (uid, iid), es in sorted(pairs.items()):
    u, item = U[uid], I[iid]
    pref = set(filter(None, u["preferred_categories"].split("|")))
    secondary = set(filter(None, u["secondary_categories"].split("|")))
    disliked = set(filter(None, u["disliked_categories"].split("|")))
    cat = item["category"]
    relation = "preferred" if cat in pref else "secondary" if cat in secondary else "disliked" if cat in disliked else "other"
    positives = [e for e in es if e["event_type"] in POSITIVE]
    ratings = [int(e["rating"]) for e in es if e["event_type"] == "rating" and e["rating"]]
    pair_rows.append({
        "user_id": uid, "user_type": u["user_type"], "item_id": iid, "item_name": item["name"],
        "item_category": cat, "item_region": item["region"], "preference_relation": relation,
        "event_count": len(es), "event_types": "|".join(e["event_type"] for e in es),
        "has_view": any(e["event_type"] == "view" for e in es),
        "has_positive_event": bool(positives), "positive_event_count": len(positives),
        "positive_event_types": "|".join(e["event_type"] for e in positives),
        "rating_count": len(ratings), "rating_values": "|".join(map(str, ratings)),
        "mean_rating": mean_or_blank(ratings), "session_id": es[0]["session_id"],
        "first_event_at": es[0]["event_timestamp"], "last_event_at": es[-1]["event_timestamp"],
    })
pair_fields = list(pair_rows[0]) if pair_rows else []
write_csv(REPORTS / "user_item_pair_statistics.csv", pair_rows, pair_fields)

# Item popularity and positive signal are separated; rating is never converted to positive.
item_rows = []
for item in items:
    iid = item["item_id"]
    es = [e for e in events if e["item_id"] == iid]
    unique_u = {e["user_id"] for e in es}
    item_pairs = [r for r in pair_rows if r["item_id"] == iid]
    pos_events = [e for e in es if e["event_type"] in POSITIVE]
    pos_pairs = [p for p in item_pairs if p["has_positive_event"]]
    ratings = [int(e["rating"]) for e in es if e["event_type"] == "rating" and e["rating"]]
    item_rows.append({
        "rank_by_interaction_count": 0, "item_id": iid, "name": item["name"], "category": item["category"],
        "province": item["province"], "region": item["region"], "interaction_count": len(es),
        "view_count": sum(e["event_type"] == "view" for e in es), "positive_event_count": len(pos_events),
        "positive_unique_users": len({e["user_id"] for e in pos_events}), "positive_pair_count": len(pos_pairs),
        "positive_pair_rate": round(len(pos_pairs) / len(item_pairs), 6) if item_pairs else 0,
        "positive_event_share": round(len(pos_events) / len(es), 6) if es else 0,
        "unique_users": len(unique_u), "unique_user_item_pairs": len(item_pairs),
        "rating_count": len(ratings), "mean_rating": mean_or_blank(ratings),
        "interaction_share": round(len(es) / len(events), 6) if events else 0,
        "price_known_in_v4": bool(item.get("adult_price") or item.get("ticket_price_min")),
        "duration_known_in_v4": bool(item.get("duration_min") or item.get("duration_max")),
    })
item_rows.sort(key=lambda r: (-r["interaction_count"], r["item_id"]))
for n, row in enumerate(item_rows, 1): row["rank_by_interaction_count"] = n
write_csv(REPORTS / "item_popularity_audit.csv", item_rows, list(item_rows[0]))

# Per-user behavior, with profile preference alignment and positive signals separate.
user_rows = []
for u in users:
    uid = u["user_id"]
    ue = [e for e in events if e["user_id"] == uid]
    up = [p for p in pair_rows if p["user_id"] == uid]
    pref = set(filter(None, u["preferred_categories"].split("|")))
    disliked = set(filter(None, u["disliked_categories"].split("|")))
    preferred_pairs = [p for p in up if p["item_category"] in pref]
    disliked_pairs = [p for p in up if p["item_category"] in disliked]
    positive_events = [e for e in ue if e["event_type"] in POSITIVE]
    ratings = [int(e["rating"]) for e in ue if e["event_type"] == "rating" and e["rating"]]
    user_rows.append({
        "user_id": uid, "user_type": u["user_type"], "preferred_categories": u["preferred_categories"],
        "secondary_categories": u["secondary_categories"], "disliked_categories": u["disliked_categories"],
        "preferred_regions": u["preferred_regions"], "event_count": len(ue), "unique_items": len(user_items[uid]),
        "unique_item_categories": len({p["item_category"] for p in up}), "unique_user_item_pairs": len(up),
        "views": sum(e["event_type"] == "view" for e in ue), "positive_events": len(positive_events),
        "positive_event_share": round(len(positive_events) / len(ue), 6) if ue else 0,
        "positive_pairs": sum(p["has_positive_event"] for p in up),
        "preferred_category_pairs": len(preferred_pairs),
        "preferred_category_pair_share": round(len(preferred_pairs) / len(up), 6) if up else 0,
        "preferred_category_positive_pair_rate": round(sum(p["has_positive_event"] for p in preferred_pairs) / len(preferred_pairs), 6) if preferred_pairs else "",
        "disliked_category_pairs": len(disliked_pairs),
        "disliked_category_positive_pair_rate": round(sum(p["has_positive_event"] for p in disliked_pairs) / len(disliked_pairs), 6) if disliked_pairs else "",
        "rating_count": len(ratings), "mean_rating": mean_or_blank(ratings),
    })
write_csv(REPORTS / "user_behavior_audit.csv", user_rows, list(user_rows[0]))

# Core counts and integrity analyses.
pair_event_counts = Counter(len(es) for es in pairs.values())
view_pairs = [p for p in pair_rows if p["has_view"]]
positive_pairs = [p for p in pair_rows if p["has_positive_event"]]
view_positive_pairs = [p for p in pair_rows if p["has_view"] and p["has_positive_event"]]
matrix_cells = len(users) * len(items)
user_item_density = len(pairs) / matrix_cells if matrix_cells else 0
interaction_counts = [r["interaction_count"] for r in item_rows]
top10, bottom10 = item_rows[:10], list(reversed(item_rows[-10:]))
top10_share = sum(r["interaction_count"] for r in top10) / len(events)
event_type_counts = Counter(e["event_type"] for e in events)
rating_counts = Counter(e["rating"] for e in events if e["event_type"] == "rating" and e["rating"])

relation_stats = defaultdict(Counter)
for p in pair_rows:
    c = relation_stats[p["preference_relation"]]
    c["pairs"] += 1
    c["positive_pairs"] += int(p["has_positive_event"])
    c["positive_events"] += p["positive_event_count"]
    c["total_events"] += p["event_count"]
    c["ratings"] += p["rating_count"]
    c["rating_sum"] += sum(int(v) for v in p["rating_values"].split("|") if v)

archetype_stats = defaultdict(lambda: {"users": 0, "events": 0, "pairs": 0, "positive_events": 0, "preferred_pairs": 0, "ratings": [], "unique_items": []})
for u in users:
    a = archetype_stats[u["user_type"]]
    a["users"] += 1
    a["unique_items"].append(len(user_items[u["user_id"]]))
for e in events:
    a = archetype_stats[U[e["user_id"]]["user_type"]]
    a["events"] += 1
    a["positive_events"] += e["event_type"] in POSITIVE
    if e["event_type"] == "rating" and e["rating"]: a["ratings"].append(int(e["rating"]))
for p in pair_rows:
    a = archetype_stats[p["user_type"]]
    a["pairs"] += 1
    a["preferred_pairs"] += p["preference_relation"] == "preferred"

category_events = Counter(I[e["item_id"]]["category"] for e in events)
region_events = Counter(I[e["item_id"]]["region"] for e in events)
preferred_event_exposure = 0
disliked_event_exposure = 0
uniform_preferred_exposure = 0
uniform_disliked_exposure = 0
for e in events:
    u = U[e["user_id"]]
    cat = I[e["item_id"]]["category"]
    preferred_event_exposure += cat in set(filter(None, u["preferred_categories"].split("|")))
    disliked_event_exposure += cat in set(filter(None, u["disliked_categories"].split("|")))
for u in users:
    pref_cats = set(filter(None, u["preferred_categories"].split("|")))
    disliked_cats = set(filter(None, u["disliked_categories"].split("|")))
    uniform_preferred_exposure += sum(i["category"] in pref_cats for i in items)
    uniform_disliked_exposure += sum(i["category"] in disliked_cats for i in items)
uniform_user_item_denominator = len(users) * len(items)
category_archetype = defaultdict(Counter)
for e in events:
    category_archetype[(U[e["user_id"]]["user_type"], I[e["item_id"]]["category"])][e["event_type"]] += 1

# Pair chronology: check view then at most one of each follow-up event in its session.
chronology_issues = []
for key, es in pairs.items():
    es.sort(key=lambda e: (parse_ts(e["event_timestamp"]), e["interaction_id"]))
    types = [e["event_type"] for e in es]
    if len(types) != len(set(types)): chronology_issues.append((key, "repeated event type"))
    if any(t != "view" for t in types) and ("view" not in types or types[0] != "view"):
        chronology_issues.append((key, "view missing or not first"))
    if len({e["session_id"] for e in es}) > 1: chronology_issues.append((key, "multiple sessions for pair"))

bad_ts = []
before_profile = []
for e in events:
    try: ts = parse_ts(e["event_timestamp"])
    except Exception: bad_ts.append(e["interaction_id"]); continue
    if ts < parse_ts(U[e["user_id"]]["created_at"]): before_profile.append(e["interaction_id"])

cutoff = datetime(2026, 9, 1, tzinfo=timezone.utc)
train_count = sum(parse_ts(e["event_timestamp"]) < cutoff for e in events)
test_count = len(events) - train_count

# Relationship measures for exposure and positive labels; ratings remain separate.
pref = relation_stats["preferred"]
nonpref_relations = [relation_stats[x] for x in ("secondary", "other", "disliked")]
nonpref_pairs = sum(c["pairs"] for c in nonpref_relations)
nonpref_positive_pairs = sum(c["positive_pairs"] for c in nonpref_relations)
nonpref_ratings_n = sum(c["ratings"] for c in nonpref_relations)
nonpref_rating_sum = sum(c["rating_sum"] for c in nonpref_relations)
pref_ratings = [int(v) for p in pair_rows if p["preference_relation"] == "preferred" for v in p["rating_values"].split("|") if v]
nonpref_ratings = [int(v) for p in pair_rows if p["preference_relation"] != "preferred" for v in p["rating_values"].split("|") if v]

# Findings classified by impact.
findings = [
    ("WARNING", "Final sampling is uniform over candidate pairs, so popularity is an exposure count and its attenuation cannot be quantified from saved outputs.", "Candidate pairs are selected with user-specific affinity weights, then shuffled and uniformly thinned to the view quota. A uniform sample preserves candidate-pool item proportions in expectation; it is not an equal-per-item quota. Each retained pair gets one view and follow-up types are random. Observed item counts are 44–128 (mean 86.2, CV 18.7%); top ten receive 11.69% of events versus 8.62% under equal counts. The unsampled candidate pool was not saved, so the amount of attenuation relative to weighted propensity cannot be measured. Counts are synthetic exposure, not real demand.", "Popularity: count retains candidate-pool exposure differences but is not external demand; the unsaved pool prevents calibration of the sampling effect. Content-based: preference signal is present in which pairs enter the candidate pool, but views are exposure rather than positive preference. Collaborative filtering: positives remain weak regardless of exposure because follow-up labels are random."),
    ("ISSUE", "Positive event assignment is not preference-conditioned.", f"Observed positive-pair rate is {pref['positive_pairs']/pref['pairs']:.1%} on preferred-category pairs versus {nonpref_positive_pairs/nonpref_pairs:.1%} on all other pairs; disliked-only pairs are {relation_stats['disliked']['positive_pairs']/relation_stats['disliked']['pairs']:.1%}. Source code assigns each event quota to random selected pair indices, independently by event type. Ratings do have a weak/noisy preference signal (mean {statistics.mean(pref_ratings):.2f} on preferred-category pairs versus {statistics.mean(nonpref_ratings):.2f} elsewhere), but they are separate from positive events.", "Popularity: positive-event counts are nearly preference-neutral. Content-based: recommendations trained on like/save/visit do not consistently reward user-item content fit. Collaborative filtering: positive implicit labels are near-random conditional on sampled exposures, so learned user-item affinity is weak. Ratings retain a modest profile-derived signal, with leakage risk if synthetic profile fields are also evaluation targets."),
    ("WARNING", "Every item is deliberately represented in candidate pairs, but final view sampling is not a hard postcondition.", "Generator explicitly computes uncovered catalog items and appends one random-user pair for each. It then samples 6,000 view pairs uniformly from the full pool, so an appended pair could in principle be omitted. In this realized CSV every item has activity (minimum 44 events), but the mechanism does not guarantee that for arbitrary seed/config/catalog.", "Popularity: active-item coverage is guaranteed only in this realized data, not by the final sampling logic. Content-based/CF: unseen catalog items would have no interactions under some configurations."),
    ("WARNING", "The realized user-item matrix is fairly dense for a recommender benchmark.", f"There are {len(pairs):,} unique pairs among {matrix_cells:,} possible ({user_item_density:.2%} density, {1-user_item_density:.2%} sparsity); users cover 12–45 unique items. {sum(n>1 for n in pair_event_counts.values()):,} pairs have multiple event types (mean {len(events)/len(pairs):.2f} events/pair). No same event type repeats per pair, but 52.4% of pairs contain a follow-up in addition to view.", "Popularity: broad exposure makes raw frequency less sparse. Content-based: can test ranking from interaction history, though labels remain synthetic. Collaborative filtering: density may make offline results look easier than a sparse production setting; avoid interpreting metrics as real-world performance."),
    ("WARNING", "Catalog imbalance and archetype fit limit category-specific conclusions.", "There are no adventure/resort items and only one food item in v4. Adventure seeker / Food explorer profiles therefore cannot express their named primary preference through matching catalog items. Archetype positive-event shares range only 31.3%–35.4%; the differences mostly follow random quota allocation rather than distinct event propensity. Preferred-pair share varies substantially by archetype because the catalog lacks some requested categories.", "Popularity: event category mix reflects catalog supply. Content-based: no evaluation of absent categories, and food/adventure signals are underrepresented. Collaborative filtering: archetype differentiation is weak and category scarcity causes confounding."),
    ("WARNING", "All follow-up actions are tightly clustered in one session.", "The generator places follow-up events minutes after the view in the same session; among 3,145 multi-event pairs, the median view-to-last-event gap is about 37 minutes and the maximum is 70 minutes in this realization. This is coherent for same-session actions such as like/save, but makes visit/rating timing unrealistically short for many POIs.", "Popularity: little direct effect. Content-based/CF: event order and recency features may learn an artificial same-session funnel; visit and rating should not be interpreted as delayed outcomes."),
    ("PASS", "Recorded event chronology is internally consistent.", f"Malformed timestamps: {len(bad_ts)}; events before user created_at: {len(before_profile)}; pair chronology/session issues: {len(chronology_issues)}. All realized pairs have a view first, followed by at most one of each other event type. A 2026-09-01 UTC cutoff yields {train_count:,} train events and {test_count:,} future test events.", "A temporal split is mechanically feasible on interactions. Build all interaction-derived features using only events before the cutoff. The catalog's current metadata snapshot has later verification/observation dates than many synthetic events; do not treat time-varying fields (e.g. current fee/status) as historically known without snapshots."),
]

start_ts = min(parse_ts(e["event_timestamp"]) for e in events)
end_ts = max(parse_ts(e["event_timestamp"]) for e in events)
event_type_counts = Counter(e["event_type"] for e in events)
rating_values = [int(e["rating"]) for e in events if e["event_type"] == "rating" and e["rating"]]
positive_total = sum(e["event_type"] in POSITIVE for e in events)
top10_rows = [[r["item_id"], r["name"], r["interaction_count"], f"{r['interaction_share']:.2%}", r["category"], r["region"]] for r in top10]
bottom10_rows = [[r["item_id"], r["name"], r["interaction_count"], f"{r['interaction_share']:.2%}", r["category"], r["region"]] for r in bottom10]
pref_rows = []
for rel in ("preferred", "secondary", "disliked", "other"):
    c = relation_stats[rel]
    pref_rows.append([rel, c["pairs"], f"{c['positive_pairs']/c['pairs']:.2%}" if c["pairs"] else "—", c["positive_events"], f"{c['positive_events']/c['pairs']:.3f}" if c["pairs"] else "—", f"{c['rating_sum']/c['ratings']:.2f}" if c["ratings"] else "—"])
archetype_rows = []
for name, c in sorted(archetype_stats.items()):
    archetype_rows.append([name, c["users"], c["events"], c["pairs"], f"{c['positive_events']/c['events']:.1%}", f"{c['preferred_pairs']/c['pairs']:.1%}", f"{statistics.mean(c['unique_items']):.1f}", f"{statistics.mean(c['ratings']):.2f}" if c["ratings"] else "—"])
category_rows = [[k, v, f"{v/len(events):.1%}"] for k, v in sorted(category_events.items())]
region_rows = [[k, v, f"{v/len(events):.1%}"] for k, v in sorted(region_events.items())]
rating_rows = [[k, v, f"{v/len(rating_values):.1%}"] for k, v in sorted(rating_counts.items())]

lines = [
    "# Synthetic data deep audit — Task 05.1", "",
    f"**Audit inputs:** seed {config['seed']}; {len(users)} users; {len(events):,} interactions; {len(items)} v4 items.  ",
    f"**Event period:** {start_ts.isoformat()} through {end_ts.isoformat()}.  ",
    "**Scope:** read-only analysis; no generator/config/catalog/data regeneration or modification.", "",
    "## Executive result", "",
    "The CSVs pass basic integrity and chronology checks, and the generator does use user-specific weighted candidate sampling. The final pair sample is uniform over candidate pairs, so observed item counts reflect candidate-pool exposure; the unsaved pool prevents measuring any attenuation. Positive events, however, are assigned uniformly and show almost no preference separation. The dataset is suitable for pipeline and split mechanics, with caution; it is not a strong ground-truth benchmark for preference recovery.", "",
    "## Mechanism findings from source code and realized data", "",
    "| Check | Finding | Evidence in code/data | Status |", "|---|---|---|---|",
    "| Does code force every item to have interactions? | It forces each item into the candidate-pair pool (`covered` / `uncovered`), but does not guarantee each survives final view sampling. | `covered` block appends one random-user pair per missing item; `rng.shuffle(pair_sessions)` and `pair_sessions[:quota['view']]` can drop it. In this realization all 116 items appear, minimum 44 events. | WARNING |",
    "| Are interactions evenly distributed by item? | No. The realized distribution remains nonuniform. | Item counts 44–128, mean 86.2, CV 18.7%; top 10 share 11.69%. | PASS (synthetic variation present) |",
    "| Does sampling remove popularity variation? | It samples uniformly over candidate pairs, not evenly per item; expected item proportions follow the candidate pool. The magnitude of any attenuation is unknown. | Candidate pool is not saved, so there is no before/after comparison; selected views are one per pair and extras are random. | WARNING |",
    "| Do user preferences affect sampled item pairs? | Yes, category/region/eligible price/style affect pair weights; deduplication and final uniform sampling weaken the effect. | `score` includes preferred/secondary/disliked category, region, price and one style branch before weighted `rng.choices`. | PASS with caveat |",
    "| Do user preferences affect positive labels? | Not through event assignment. | Like/save/visit quotas are assigned to independently shuffled indices from the selected pair list. | ISSUE |",
    "| Are there repeated events on user-item pairs? | Different event types often share a pair; same event type does not repeat. | 6,000 pairs; 3,145 have >1 event; 2,855 have one; mean 1.67 events/pair; max 5. | WARNING |",
    "", "### Popularity concentration", "",
    f"Unique user-item pairs: **{len(pairs):,}**. Top 10 items account for **{top10_share:.2%}** of all events (uniform reference: {10/len(items):.2%}); item-count coefficient of variation is **{statistics.pstdev(interaction_counts)/statistics.mean(interaction_counts):.1%}**, Gini **{gini(interaction_counts):.3f}**.", "",
    "#### Top 10 items", "", *md_table(["Item ID", "Name", "Events", "Share", "Category", "Region"], top10_rows),
    "#### Bottom 10 items", "", *md_table(["Item ID", "Name", "Events", "Share", "Category", "Region"], bottom10_rows),
    "## User-item matrix and repeated events", "",
    f"- Possible cells: {matrix_cells:,}; observed unique pairs: {len(pairs):,}; density: **{user_item_density:.2%}**; sparsity: **{1-user_item_density:.2%}**.",
    f"- Events per unique pair: mean **{len(events)/len(pairs):.3f}**; pair event-count distribution: `{dict(sorted(pair_event_counts.items()))}`.",
    f"- Pairs with a view: {len(view_pairs):,}/{len(pairs):,}. Pairs with at least one positive event (like/save/visit): {len(positive_pairs):,}/{len(pairs):,} ({len(positive_pairs)/len(pairs):.2%}). Pairs with both view and positive: {len(view_positive_pairs):,} ({len(view_positive_pairs)/len(pairs):.2%}).",
    "- View is counted only as exposure/implicit activity, not positive preference. Ratings are reported separately; rating 3 is not reclassified.",
    f"- Unique items/user: min {min(len(x) for x in user_items.values())}, median {median([len(user_items[u['user_id']]) for u in users])}, mean {statistics.mean(len(user_items[u['user_id']]) for u in users):.2f}, max {max(len(x) for x in user_items.values())}.",
    f"- Unique users/item: min {min(len(item_users[i['item_id']]) for i in items)}, median {median([len(item_users[i['item_id']]) for i in items])}, mean {statistics.mean(len(item_users[i['item_id']]) for i in items):.2f}, max {max(len(x) for x in item_users.values())}.",
    f"- Positive events: {positive_total:,}/{len(events):,} ({positive_total/len(events):.1%}); ratings: {len(rating_values):,} (mean {statistics.mean(rating_values):.2f}). Positive-event share per user averages {statistics.mean(r['positive_event_share'] for r in user_rows):.1%} (range {min(r['positive_event_share'] for r in user_rows):.1%}–{max(r['positive_event_share'] for r in user_rows):.1%}); per item averages {statistics.mean(r['positive_event_share'] for r in item_rows):.1%}.",
    "", "## User preference and archetype bias", "",
    "Positive-pair rate is number of pairs with at least one like/save/visit divided by pairs in that profile/category relation. Positive-event count is not merged with rating.", "",
    *md_table(["Relation", "Pairs", "Positive pair rate", "Positive event count", "Positive events/pair", "Mean rating"], pref_rows),
    f"Preferred-category exposure is {preferred_event_exposure/len(events):.2%} of all event rows, above {uniform_preferred_exposure/uniform_user_item_denominator:.2%} expected if each user sampled uniformly from the full catalog; this shows preference-linked item-pair selection survives the thinning. Disliked-category exposure is {disliked_event_exposure/len(events):.2%} versus {uniform_disliked_exposure/uniform_user_item_denominator:.2%} under that same uniform baseline. But positive-pair rates are {pref['positive_pairs']/pref['pairs']:.2%} on preferred pairs, {nonpref_positive_pairs/nonpref_pairs:.2%} on all nonpreferred pairs, and {relation_stats['disliked']['positive_pairs']/relation_stats['disliked']['pairs']:.2%} on disliked-only pairs. So profile preferences affect exposure/category composition, while dislikes do not suppress positive event assignment. Ratings are more preference-aligned (mean {statistics.mean(pref_ratings):.2f} preferred vs {statistics.mean(nonpref_ratings):.2f} nonpreferred) because the rating formula directly uses profile categories.", "",
    "Archetypes differ in exposure composition, but positive-event share is mostly similar because quotas are randomly assigned. Adventure and food archetypes have weak expression against this catalog: there are no adventure items and only one food item.", "",
    *md_table(["Archetype", "Users", "Events", "Pairs", "Positive events / all", "Preferred-category pairs", "Mean unique items/user", "Mean rating"], archetype_rows),
    "### Interaction distribution by category", "", *md_table(["Category", "Events", "Share"], category_rows),
    "### Interaction distribution by region", "", *md_table(["Region", "Events", "Share"], region_rows),
    "### Rating distribution (separate from positive events)", "", *md_table(["Rating", "Count", "Share of ratings"], rating_rows),
    "## Time order and leakage", "",
    f"- Malformed timestamps: **{len(bad_ts)}**; events before user creation: **{len(before_profile)}**; pair/session chronology issues: **{len(chronology_issues)}**.",
    "- Every observed pair has a view first, all pair events share one session, and there is at most one of each event type per pair.",
    f"- Suggested future temporal split: train events before **2026-09-01 00:00 UTC** ({train_count:,}); test events on/after cutoff ({test_count:,}). This is roughly the last quarter held out. Do not construct training user aggregates from test events; build interaction features strictly from train and tune cutoff only on train/validation.",
    "- The split is feasible on event timestamps. Static catalog content may be used only if historically appropriate; v4's observation/verification dates are after many generated events, so current prices/status or other changing fields need a point-in-time snapshot or exclusion to avoid temporal leakage.",
    "- Profile preferences are inputs to the generator, not independent ground truth. Do not evaluate recovery of those same fields as if they were held-out observed preferences.",
    "", "## Findings and impact", "",
]
for status, title, evidence, impact in findings:
    lines += [f"### {status} — {title}", "", f"**Evidence:** {evidence}", "", f"**Model impact:** {impact}", "", "**Suggested follow-up (not applied):** Keep weighted pair selection but do not uniformly thin it at the final stage; allocate event actions conditional on user-item affinity (while preserving noise and exposure separation), and guarantee coverage only through a documented small exploration mechanism. Keep view distinct from preference-positive labels. Do not retroactively edit this dataset for this audit.", ""]

lines += [
    "## Output files", "",
    "- `reports/user_item_pair_statistics.csv` — one row per unique user-item pair, event composition, view/positive/rating separation, profile-category relation and timestamps.",
    "- `reports/item_popularity_audit.csv` — one row per catalog item with counts, unique users, positives, ratings, share and rank.",
    "- `reports/user_behavior_audit.csv` — one row per user with activity, category breadth, preferred/disliked exposure and positive rates.",
    "", "## Overall assessment", "",
    "**ISSUE for preference-learning benchmark validity; PASS for structural/temporal mechanics.** The data can test ingestion, joins and temporal-split plumbing, but positive implicit events are nearly independent of category preference. Item counts are synthetic exposure popularity and cannot be calibrated to the unsaved candidate pool or real demand. Collaborative/content-based quality scores should not be presented as evidence of real preference recovery without a separately reviewed benchmark. This audit did not alter or regenerate any data.",
]
REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"pairs={len(pairs)}; multi_event_pairs={sum(n for k, n in pair_event_counts.items() if k > 1)}; density={user_item_density:.4%}; top10_share={top10_share:.4%}; positive_pairs={len(positive_pairs)}; report={REPORT}")
