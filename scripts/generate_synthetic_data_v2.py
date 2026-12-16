from __future__ import annotations

import argparse
import csv
import json
import math
import random
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSITIVE = {"like", "save", "visit"}
STYLE_CATEGORY_FIT = {
    "outdoor": {"nature", "beach", "adventure"}, "photography": {"nature", "beach", "culture"},
    "coastal": {"beach", "nature", "food"}, "food-focused": {"food", "culture"},
    "heritage": {"culture", "spiritual"}, "walking": {"culture", "nature", "spiritual"},
    "museum-focused": {"culture"}, "culinary": {"food"}, "local": {"food", "culture"},
    "market-exploring": {"food", "culture"}, "active": {"adventure", "nature"},
    "small-group": {"adventure", "nature"}, "family-friendly": {"nature", "entertainment", "beach"},
    "structured": {"culture", "entertainment"}, "relaxed": {"nature", "beach", "resort"},
    "budget": {"culture", "nature", "spiritual"}, "independent": {"nature", "culture"},
    "slow": {"nature", "culture", "spiritual"}, "premium": {"resort", "beach"},
    "comfort": {"resort", "beach"}, "curated": {"culture", "food", "resort"},
    "reflective": {"spiritual", "nature"}, "quiet": {"spiritual", "nature"},
    "lively": {"entertainment", "food"}, "event-focused": {"entertainment"},
    "social": {"entertainment", "food"}, "balanced": set(), "flexible": set(),
}


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def fmt_dt(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def apportion(total: int, weights: list[float], caps: list[int] | None = None) -> list[int]:
    """Largest-remainder allocation with optional integer capacities."""
    if total < 0 or not weights:
        raise ValueError("invalid apportionment request")
    out = [0] * len(weights)
    remaining = total
    eligible = set(range(len(weights)))
    while remaining and eligible:
        sw = sum(max(0.0, weights[i]) for i in eligible)
        if sw == 0: sw = len(eligible)
        exact = {i: remaining * (max(0.0, weights[i]) if sum(max(0.0, weights[j]) for j in eligible) else 1.0) / sw for i in eligible}
        floors = {i: int(exact[i]) for i in eligible}
        for i in sorted(eligible, key=lambda k: (-(exact[k] - floors[k]), k)):
            cap = caps[i] if caps is not None else total
            add = min(floors[i], cap - out[i])
            out[i] += add
        used = sum(out)  # includes earlier loop allocations
        remaining = total - used
        eligible = {i for i in eligible if caps is None or out[i] < caps[i]}
        if remaining and eligible:
            # Assign one residual slot at a time by largest fractional remainder.
            sw2 = sum(max(0.0, weights[i]) for i in eligible)
            order = sorted(eligible, key=lambda i: (-(weights[i] / sw2 if sw2 else 1 / len(eligible)), i))
            progress = False
            for i in order:
                if not remaining: break
                if caps is None or out[i] < caps[i]:
                    out[i] += 1; remaining -= 1; progress = True
            if not progress: break
        # floors can exhaust all requested seats; avoid looping with a stale remaining count.
        if sum(out) >= total: remaining = 0
    if sum(out) != total:
        raise ValueError(f"cannot allocate {total} slots within capacities")
    return out


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-min(x, 40))
        return 1 / (1 + z)
    z = math.exp(max(x, -40))
    return z / (1 + z)


def weighted_sample_without_replacement(candidates, k: int, weight_fn, rng: random.Random):
    if k > len(candidates):
        raise ValueError(f"requested {k} selections from {len(candidates)} candidates")
    keys = []
    for candidate in candidates:
        weight = max(float(weight_fn(candidate)), 1e-9)
        # Efraimidis-Spirakis exponential-race key, deterministic under seeded RNG.
        key = math.log(max(rng.random(), 1e-15)) / weight
        keys.append((key, candidate))
    keys.sort(key=lambda row: row[0], reverse=True)
    return [candidate for _, candidate in keys[:k]]


def item_price_for_time(item, timestamp):
    raw = item["raw"]
    value = raw.get("adult_price") or raw.get("ticket_price_min")
    if not value or not raw.get("price_source_url") or not raw.get("price_effective_from"):
        return None
    if raw.get("price_verification_status") not in {"source_checked", "partially_verified"}:
        return None
    if "unclear" in (raw.get("price_license", "")).lower():
        return None
    try:
        effective = datetime.fromisoformat(raw["price_effective_from"]).date()
        price = float(value)
    except (ValueError, TypeError):
        return None
    if effective > timestamp.date():
        return None
    if raw.get("price_effective_to"):
        try:
            if datetime.fromisoformat(raw["price_effective_to"]).date() < timestamp.date(): return None
        except ValueError: return None
    return price


def pair_affinity(user, item, timestamp, rng):
    primary = set(filter(None, user["preferred_categories"].split("|")))
    secondary = set(filter(None, user["secondary_categories"].split("|")))
    disliked = set(filter(None, user["disliked_categories"].split("|")))
    regions = set(filter(None, user["preferred_regions"].split("|")))
    category = item["category"]
    relation = "preferred" if category in primary else "secondary" if category in secondary else "disliked" if category in disliked else "other"
    score = {"preferred": 1.65, "secondary": 0.65, "disliked": -1.75, "other": 0.0}[relation]
    if item["region"] in regions: score += 0.42
    style = user["travel_style"].lower()
    style_fits = STYLE_CATEGORY_FIT.get(style, set())
    if category in style_fits: score += 0.32
    # Budget is only used for a fee that has a traceable source and an effective date
    # at or before the candidate view timestamp. Missing fees have no effect.
    price = item_price_for_time(item, timestamp)
    if price is not None:
        budget = max(1.0, float(user["budget_max"]))
        if price > budget * 0.35: score -= 0.28
        elif price <= budget * 0.08: score += 0.08
    score += rng.gauss(0.0, 0.38)
    propensity = sigmoid(score)
    return score, propensity, relation, price is not None


def generate(config_path: Path):
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rng = random.Random(int(config["seed"]))
    users_source = ROOT / config["users_v1_path"]
    catalog = read_csv(ROOT / config["catalog_path"])
    users = read_csv(users_source)
    if len(users) != int(config["user_count"]): raise ValueError("v1 user count does not match config")
    if len(catalog) != int(config["item_count_expected"]): raise ValueError("catalog count does not match config")
    output = ROOT / config["output_dir"]
    output.mkdir(parents=True, exist_ok=True)
    # Copy byte-for-byte so the 200 profiles are exactly the v1 profiles.
    shutil.copyfile(users_source, output / config["users_filename"])
    items = []
    for raw in catalog:
        items.append({"item_id": raw["item_id"], "name": raw["name"], "category": raw["category"], "province": raw["province"], "region": raw["region"], "tags": raw.get("tags", ""), "verification_status": raw.get("verification_status", "unknown"), "raw": raw})

    start = parse_dt(config["time_window_start"])
    end = parse_dt(config["time_window_end"])
    latest_view = end - timedelta(days=int(config["latest_view_offset_days"]))
    if latest_view <= start: raise ValueError("window too short for configured follow-up lags")
    target_views = int(config["event_targets"]["view"])
    target_events = {k: int(v) for k, v in config["event_targets"].items()}
    target_total = sum(target_events.values())

    # Allocate different view counts by trip duration with controlled random variation,
    # then sample unique items per user using weighted sequential sampling without replacement.
    raw_slot_weights = [18 + 2 * int(u["trip_duration_days"]) + rng.randint(0, 8) for u in users]
    user_slots = apportion(target_views, raw_slot_weights)
    target_exploration = round(target_views * float(config["exploration_share_of_views"]))
    exploration_slots = apportion(target_exploration, user_slots, caps=user_slots)
    candidate_count = len(users) * len(items)
    views = []
    pair_state = {}
    pair_counter = 0
    price_used_count = 0
    for user_index, user in enumerate(users):
        slots = user_slots[user_index]
        n_explore = exploration_slots[user_index]
        times = [start + timedelta(seconds=rng.randint(0, int((latest_view - start).total_seconds()))) for _ in range(slots)]
        times.sort()
        explore_indices = set(rng.sample(range(slots), n_explore)) if n_explore else set()
        remaining_items = list(items)
        for slot_index, view_time in enumerate(times):
            if slot_index in explore_indices:
                item = rng.choice(remaining_items)
                score, propensity, relation, used_price = pair_affinity(user, item, view_time, rng)
                method = "exploration"
            else:
                weighted = []
                for candidate in remaining_items:
                    score0, propensity0, relation0, used_price0 = pair_affinity(user, candidate, view_time, rng)
                    # Exponential affinity weight leaves non-preferred items discoverable.
                    weight = math.exp(max(-4.0, min(4.0, score0 * 0.62)))
                    weighted.append((candidate, score0, propensity0, relation0, used_price0, weight))
                selected = weighted_sample_without_replacement(weighted, 1, lambda x: x[5], rng)[0]
                item, score, propensity, relation, used_price, _ = selected
                method = "weighted"
            remaining_items.remove(item)
            pair_counter += 1
            pair_id = (user["user_id"], item["item_id"])
            if pair_id in pair_state: raise RuntimeError(f"duplicate view pair generated: {pair_id}")
            if used_price: price_used_count += 1
            session = f"S{pair_counter:06d}_V"
            row = {"user_id": user["user_id"], "item_id": item["item_id"], "event_type": "view", "rating": "", "event_timestamp": fmt_dt(view_time), "session_id": session, "exposure_method": method}
            views.append(row)
            pair_state[pair_id] = {"user": user, "item": item, "view_time": view_time, "view_session": session, "affinity_score": score, "propensity": propensity, "relation": relation, "positive_count": 0, "events": [row], "visit_time": None, "exploration": method == "exploration"}

    if len(views) != target_views: raise AssertionError("view target not met")
    # Select exact required event totals, but sample pair membership by an affinity-linked
    # propensity. Quotas are task-level totals, not uniform/random labels per pair.
    states = list(pair_state.values())
    event_interactions = []

    def select_event(event_type, count, eligible, intercept=0.0, slope=0.85):
        chosen = weighted_sample_without_replacement(eligible, count, lambda st: sigmoid(intercept + slope * st["affinity_score"]), rng)
        for st in chosen:
            event_interactions.append((st, event_type))
            if event_type in POSITIVE: st["positive_count"] += 1
        return chosen

    cap = int(config["max_positive_followups_per_pair"])
    all_pairs = states[:]
    selected_likes = select_event("like", target_events["like"], all_pairs, intercept=-0.1, slope=0.92)
    eligible_save = [s for s in states if s["positive_count"] < cap]
    selected_saves = select_event("save", target_events["save"], eligible_save, intercept=0.05, slope=0.82)
    eligible_visit = [s for s in states if s["positive_count"] < cap]
    selected_visits = select_event("visit", target_events["visit"], eligible_visit, intercept=-0.25, slope=1.05)
    visit_set = set(id(s) for s in selected_visits)
    eligible_ratings = [s for s in selected_visits if s["view_time"] + timedelta(days=8) <= end]
    selected_ratings = select_event("rating", target_events["rating"], eligible_ratings, intercept=0.35, slope=0.75)

    def add_event(st, event_type, timestamp, session_id, rating=""):
        row = {"user_id": st["user"]["user_id"], "item_id": st["item"]["item_id"], "event_type": event_type, "rating": rating, "event_timestamp": fmt_dt(timestamp), "session_id": session_id, "exposure_method": "exploration" if st["exploration"] else "weighted"}
        st["events"].append(row)

    # First place visits; ratings are conditioned on a visit and always follow it.
    for st in selected_visits:
        lag_hours = rng.uniform(2, 96)
        ts = st["view_time"] + timedelta(hours=lag_hours)
        if ts > end: raise RuntimeError("visit would exceed event window")
        st["visit_time"] = ts
        add_event(st, "visit", ts, f"{st['view_session']}_VISIT")
    for st in selected_ratings:
        visit_time = st["visit_time"]
        if visit_time is None: raise RuntimeError("rating pair lacks visit")
        lag_hours = rng.uniform(1, 72)
        ts = visit_time + timedelta(hours=lag_hours)
        if ts > end: raise RuntimeError("rating would exceed event window")
        score = st["affinity_score"] + rng.gauss(0, 0.85)
        rating_value = int(round(max(1, min(5, 3.0 + 0.72 * score + rng.gauss(0, 0.78)))))
        add_event(st, "rating", ts, f"{st['view_session']}_RATING", rating_value)

    # Like/save can occur in the view session or a later session; maintain time order.
    for st, event_type in [(s, "like") for s in selected_likes] + [(s, "save") for s in selected_saves]:
        same_session = rng.random() < float(config["same_session_like_save_probability"])
        if same_session:
            ts = st["view_time"] + timedelta(minutes=rng.randint(2, 120))
            session = st["view_session"]
        else:
            lag_days = rng.uniform(1, 7)
            ts = st["view_time"] + timedelta(days=lag_days)
            if ts > end - timedelta(minutes=1):
                ts = st["view_time"] + timedelta(minutes=rng.randint(2, 120))
                session = st["view_session"]
            else:
                session = f"{st['view_session']}_{event_type.upper()}_NEXT"
        if ts <= st["view_time"] or ts > end: raise RuntimeError("like/save timestamp invalid")
        add_event(st, event_type, ts, session)

    # Sort events per pair and verify the modeled temporal constraints before output.
    all_events = []
    for st in states:
        st["events"].sort(key=lambda r: (r["event_timestamp"], r["event_type"]))
        types = [r["event_type"] for r in st["events"]]
        if types[0] != "view": raise RuntimeError("view not first in pair sequence")
        if len(types) != len(set(types)): raise RuntimeError("duplicate event type on pair")
        if "rating" in types and ("visit" not in types or types.index("rating") < types.index("visit")):
            raise RuntimeError("rating must follow visit")
        all_events.extend(st["events"])
    all_events.sort(key=lambda r: (r["event_timestamp"], r["user_id"], r["item_id"], r["event_type"]))
    for index, row in enumerate(all_events, 1):
        row.update({"interaction_id": f"V2I{index:06d}", "source": "synthetic_v2", "generation_seed": int(config["seed"])})
    actual = Counter(r["event_type"] for r in all_events)
    if dict(actual) != target_events: raise RuntimeError(f"event target mismatch: {actual} != {target_events}")

    # Report exploration and coverage without forcing every item to be represented.
    seen_items = set()
    exploration_introductions = 0
    for row in sorted((r for r in all_events if r["event_type"] == "view"), key=lambda r: r["event_timestamp"]):
        if row["item_id"] not in seen_items and row["exposure_method"] == "exploration":
            exploration_introductions += 1
        seen_items.add(row["item_id"])
    weighted_items = {r["item_id"] for r in views if r["exposure_method"] == "weighted"}
    exploration_items = {r["item_id"] for r in views if r["exposure_method"] == "exploration"}
    weighted_rows = sum(r["exposure_method"] == "weighted" for r in views)
    exploration_rows = sum(r["exposure_method"] == "exploration" for r in views)
    manifest = {
        "seed": int(config["seed"]), "users": len(users), "catalog_items": len(items), "candidate_user_item_pairs": candidate_count,
        "selected_view_pairs": len(views), "event_targets": target_events, "event_counts": dict(actual),
        "weighted_exposures": weighted_rows, "exploration_exposures": exploration_rows,
        "exploration_share": exploration_rows / len(views), "exploration_coverage_introductions": exploration_introductions,
        "items_seen_at_least_once": len(seen_items), "items_with_weighted_exposure": len(weighted_items),
        "items_with_exploration_exposure": len(exploration_items), "items_seen_only_via_exploration": len(exploration_items - weighted_items),
        "dated_provenance_prices_used_in_affinity": price_used_count,
        "candidate_sampling": "sequential weighted sampling without replacement per user; 3% random exploration slots; no uniform thinning and no per-item coverage quota",
        "positive_selection": "exact task quotas sampled without replacement using sigmoid affinity propensity; maximum 2 of like/save/visit per pair",
        "rating_selection": "sampled from visited pairs only; rating timestamp is after visit",
    }
    output.mkdir(parents=True, exist_ok=True)
    interaction_fields = ["interaction_id", "user_id", "item_id", "event_type", "rating", "event_timestamp", "session_id", "source", "generation_seed", "exposure_method"]
    write_csv(output / config["interactions_filename"], all_events, interaction_fields)
    (output / "generation_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated users={len(users)} views={len(views)} interactions={len(all_events)} weighted={weighted_rows} exploration={exploration_rows} coverage_introductions={exploration_introductions}")


def main():
    parser = argparse.ArgumentParser(description="Generate preference-conditioned synthetic tourism interactions v2.")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "synthetic_data_config_v2.json")
    args = parser.parse_args()
    generate(args.config)


if __name__ == "__main__":
    main()
