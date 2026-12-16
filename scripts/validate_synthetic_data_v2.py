from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
CONFIG = json.loads((ROOT / "config" / "synthetic_data_config_v2.json").read_text(encoding="utf-8"))
OUT = ROOT / CONFIG["output_dir"]


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


users_v1_path = ROOT / CONFIG["users_v1_path"]
users_path = OUT / CONFIG["users_filename"]
events_path = OUT / CONFIG["interactions_filename"]
users, users_v1 = rows(users_path), rows(users_v1_path)
events = rows(events_path)
items = rows(ROOT / CONFIG["catalog_path"])
manifest = json.loads((OUT / "generation_manifest.json").read_text(encoding="utf-8"))
errors, warnings = [], []
user_ids = [u["user_id"] for u in users]
if len(users) != int(CONFIG["user_count"]): errors.append(f"expected users={CONFIG['user_count']}, got={len(users)}")
if len(set(user_ids)) != len(user_ids): errors.append("duplicate user_id")
if len(users) != len(users_v1) or users != users_v1: errors.append("v2 users are not equal to v1 profiles")
if hashlib.sha256(users_path.read_bytes()).hexdigest() != hashlib.sha256(users_v1_path.read_bytes()).hexdigest(): errors.append("v2 users byte checksum differs from v1")
item_ids = {i["item_id"] for i in items}
user_map = {u["user_id"]: u for u in users}
user_item_events = defaultdict(list)
ids = set()
counts = Counter()
timestamp_order = []
for e in events:
    if e["interaction_id"] in ids: errors.append(f"duplicate interaction_id: {e['interaction_id']}")
    ids.add(e["interaction_id"])
    if e["user_id"] not in user_map: errors.append(f"orphan user: {e['interaction_id']}")
    if e["item_id"] not in item_ids: errors.append(f"orphan item: {e['interaction_id']}")
    if e["event_type"] not in CONFIG["event_targets"]: errors.append(f"invalid event type: {e['interaction_id']}")
    if e["source"] != "synthetic_v2": errors.append(f"invalid source marker: {e['interaction_id']}")
    if e["generation_seed"] != str(CONFIG["seed"]): errors.append(f"wrong seed marker: {e['interaction_id']}")
    if (e["event_type"] == "rating") != bool(e["rating"]): errors.append(f"rating/event mismatch: {e['interaction_id']}")
    if e["rating"]:
        try:
            if not 1 <= int(e["rating"]) <= 5: errors.append(f"rating out of range: {e['interaction_id']}")
        except ValueError: errors.append(f"invalid rating value: {e['interaction_id']}")
    if e["exposure_method"] not in {"weighted", "exploration"}: errors.append(f"invalid exposure method: {e['interaction_id']}")
    try: ts = parse_ts(e["event_timestamp"])
    except Exception: errors.append(f"invalid timestamp: {e['interaction_id']}"); continue
    if e["user_id"] in user_map and ts < parse_ts(user_map[e["user_id"]]["created_at"]): errors.append(f"event before user creation: {e['interaction_id']}")
    if ts < parse_ts(CONFIG["time_window_start"]) or ts > parse_ts(CONFIG["time_window_end"]): errors.append(f"event outside configured window: {e['interaction_id']}")
    timestamp_order.append(ts)
    if not e["session_id"]: errors.append(f"missing session_id: {e['interaction_id']}")
    user_item_events[(e["user_id"], e["item_id"])].append((e, ts))
    counts[e["event_type"]] += 1
if counts != Counter(CONFIG["event_targets"]): errors.append(f"event quotas differ: {dict(counts)}")
if timestamp_order != sorted(timestamp_order): errors.append("interaction rows are not sorted by timestamp")
if len(events) != sum(CONFIG["event_targets"].values()): errors.append("wrong total interaction count")
if len(manifest.get("event_counts", {})) == 0 or manifest["event_counts"] != dict(counts): errors.append("manifest event counts mismatch")

view_method_counts = Counter()
view_items = set()
for key, pair in user_item_events.items():
    pair.sort(key=lambda x: (x[1], x[0]["event_type"]))
    es = [x[0] for x in pair]
    types = [e["event_type"] for e in es]
    if types.count("view") != 1: errors.append(f"pair must have exactly one view: {key}")
    if len(types) != len(set(types)): errors.append(f"duplicate same event type on pair: {key}")
    if types[0] != "view": errors.append(f"view not first on pair: {key}")
    if len({e["exposure_method"] for e in es}) != 1: errors.append(f"pair exposure marker inconsistent: {key}")
    positives = sum(e["event_type"] in {"like", "save", "visit"} for e in es)
    if positives > int(CONFIG["max_positive_followups_per_pair"]): errors.append(f"positive follow-up cap exceeded: {key}")
    view = next(e for e in es if e["event_type"] == "view")
    view_ts = parse_ts(view["event_timestamp"])
    view_items.add(view["item_id"])
    view_method_counts[view["exposure_method"]] += 1
    event_by_type = {e["event_type"]: (e, ts) for e, ts in pair}
    if "visit" in event_by_type:
        visit, visit_ts = event_by_type["visit"]
        hours = (visit_ts - view_ts).total_seconds() / 3600
        if not 2 <= hours <= 96: errors.append(f"visit lag outside 2-96 hours: {key}")
        if visit["session_id"] == view["session_id"]: errors.append(f"visit should be a later session: {key}")
    if "rating" in event_by_type:
        if "visit" not in event_by_type: errors.append(f"rating lacks visit: {key}")
        else:
            _, visit_ts = event_by_type["visit"]
            _, rating_ts = event_by_type["rating"]
            hours = (rating_ts - visit_ts).total_seconds() / 3600
            if not 1 <= hours <= 72: errors.append(f"rating lag outside 1-72 hours after visit: {key}")
    for event_type in ("like", "save"):
        if event_type not in event_by_type: continue
        follow, follow_ts = event_by_type[event_type]
        minutes = (follow_ts - view_ts).total_seconds() / 60
        if minutes <= 0: errors.append(f"{event_type} not after view: {key}")
        elif follow["session_id"] == view["session_id"] and not 2 <= minutes <= 120: errors.append(f"same-session {event_type} lag outside 2-120 minutes: {key}")
        elif follow["session_id"] != view["session_id"] and not (1 <= minutes / 1440 <= 7): errors.append(f"next-session {event_type} lag outside 1-7 days: {key}")

if len(user_item_events) != manifest["selected_view_pairs"]: errors.append("selected pair count mismatch")
if manifest.get("candidate_user_item_pairs") != len(users) * len(items): errors.append("candidate pair count mismatch")
if len(view_items) != manifest.get("items_seen_at_least_once"): errors.append("manifest item coverage count mismatch")
if view_method_counts != Counter({"weighted": manifest["weighted_exposures"], "exploration": manifest["exploration_exposures"]}): errors.append("view exposure counts differ from manifest")
if manifest["exploration_exposures"] / max(1, manifest["selected_view_pairs"]) > 0.05: warnings.append("exploration exceeds 5% of views")
if len(view_items) < len(items): warnings.append(f"catalog items without exposure: {len(items)-len(view_items)} (coverage is not forced)")
for event_type, target in CONFIG["event_targets"].items():
    if counts[event_type] != target: errors.append(f"{event_type} count {counts[event_type]} != target {target}")

print(f"Users={len(users)}; events={len(events)}; unique_pairs={len(user_item_events)}; interacted_items={len(view_items)}")
print(f"Events={dict(counts)}; exposures={dict(view_method_counts)}")
print(f"Errors={len(errors)}; warnings={len(warnings)}")
for warning in warnings: print("WARNING:", warning)
for error in errors: print("ERROR:", error)
if errors: raise SystemExit(1)
print("PASS")
