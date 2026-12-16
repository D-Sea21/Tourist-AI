from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ["nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"]
REGIONS = ["Bắc", "Trung", "Nam"]
ARCHETYPES = ["Nature lover", "Beach lover", "Culture explorer", "Food explorer", "Adventure seeker", "Family traveler", "Budget traveler", "Luxury traveler", "Spiritual traveler", "Entertainment seeker", "Mixed-interest traveler"]
ARCHETYPE_WEIGHTS = [0.11, 0.09, 0.12, 0.09, 0.08, 0.11, 0.10, 0.06, 0.07, 0.07, 0.10]
PROFILE = {
    "Nature lover": (["nature"], ["beach", "adventure"], ["entertainment"], ["Trung", "Bắc"]),
    "Beach lover": (["beach"], ["nature", "food"], ["spiritual"], ["Trung", "Nam"]),
    "Culture explorer": (["culture"], ["spiritual", "food"], ["beach"], ["Bắc", "Trung"]),
    "Food explorer": (["food"], ["culture", "entertainment"], ["nature"], ["Nam", "Bắc"]),
    "Adventure seeker": (["adventure"], ["nature", "beach"], ["spiritual"], ["Trung", "Bắc"]),
    "Family traveler": (["nature", "entertainment"], ["beach", "culture"], ["adventure"], ["Nam", "Trung"]),
    "Budget traveler": (["culture", "nature"], ["spiritual", "food"], ["resort"], ["Bắc", "Nam"]),
    "Luxury traveler": (["resort", "beach"], ["food", "nature"], ["adventure"], ["Trung", "Nam"]),
    "Spiritual traveler": (["spiritual"], ["culture", "nature"], ["entertainment"], ["Bắc", "Trung"]),
    "Entertainment seeker": (["entertainment"], ["food", "beach"], ["spiritual"], ["Nam", "Trung"]),
    "Mixed-interest traveler": (["culture", "nature"], ["beach", "food", "entertainment"], [], REGIONS),
}


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, data, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(data)


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc)


def generate(config_path: Path, users_override: int | None = None, interactions_override: int | None = None):
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    seed = int(cfg.get("seed", 42))
    rng = random.Random(seed)
    user_count = users_override if users_override is not None else int(cfg["user_count"])
    target = interactions_override if interactions_override is not None else int(cfg["target_interaction_count"])
    catalog_path = ROOT / cfg["catalog_path"]
    catalog = read_csv(catalog_path)
    outdir = ROOT / cfg["output_dir"]
    start, end = parse_dt(cfg["time_window_start"]), parse_dt(cfg["time_window_end"])
    if end <= start: raise ValueError("time_window_end must be after start")
    span = (end - start).total_seconds()

    items = []
    for raw in catalog:
        price = None
        status = "unknown"
        val = raw.get("adult_price") or raw.get("ticket_price_min")
        if val:
            try:
                if raw.get("price_source_url") and raw.get("price_verification_status") == "source_checked" and raw.get("price_effective_from"):
                    price = float(val)
                    status = "official_source_dated"
                elif raw.get("price_source_url") and raw.get("price_verification_status") == "secondary_source_only" and raw.get("price_effective_from"):
                    price = float(val)
                    status = "secondary_source_dated"
                else: status = "known_but_not_current_eligible"
            except ValueError: status = "invalid_price"
        item = {
            "item_id": raw["item_id"], "category": raw["category"], "province": raw["province"], "region": raw["region"],
            "tags": raw.get("tags", ""), "price_available": bool(price is not None), "price_value": price,
            "price_status": status, "price_source_url": raw.get("price_source_url", ""),
            "price_source_type": raw.get("price_source_type", ""), "price_effective_from": raw.get("price_effective_from", ""),
            "price_confidence": raw.get("price_confidence", ""),
            "duration_available": bool(raw.get("duration_min") or raw.get("duration_max")),
            "coordinates_available": bool(raw.get("latitude") and raw.get("longitude")),
            "verification_status": raw.get("verification_status", "unknown"), "raw": raw,
        }
        items.append(item)
    if not items: raise ValueError("Catalog contains no items")

    users = []
    archetype_counts = Counter()
    base_time = start - timedelta(days=40)
    for i in range(user_count):
        archetype = rng.choices(ARCHETYPES, weights=ARCHETYPE_WEIGHTS, k=1)[0]
        archetype_counts[archetype] += 1
        primary_seed, secondary_seed, dislikes_seed, region_seed = PROFILE[archetype]
        primary = list(primary_seed)
        while len(primary) < rng.randint(1, 3):
            options = [c for c in CATEGORIES if c not in primary]
            if not options: break
            primary.append(rng.choice(options))
        secondary = [c for c in secondary_seed if c not in primary]
        rng.shuffle(secondary)
        secondary = secondary[:rng.randint(0, min(2, len(secondary)))]
        disliked_options = [c for c in CATEGORIES if c not in primary and c not in secondary]
        disliked = []
        if dislikes_seed and rng.random() < 0.75:
            disliked = [c for c in dislikes_seed if c in disliked_options][:1]
        if len(disliked) < 2 and rng.random() < 0.16:
            opts = [c for c in disliked_options if c not in disliked]
            if opts: disliked.append(rng.choice(opts))
        region_pool = list(dict.fromkeys(region_seed))
        regions = rng.sample(region_pool, k=min(len(region_pool), rng.randint(1, min(3, len(region_pool)))))

        if archetype == "Budget traveler": low, high = rng.choice([(150000, 700000), (250000, 1500000), (500000, 3000000)])
        elif archetype == "Luxury traveler": low, high = rng.choice([(1000000, 5000000), (2000000, 15000000), (500000, 8000000)])
        elif archetype == "Family traveler": low, high = rng.choice([(500000, 3000000), (1000000, 6000000)])
        else: low, high = rng.choice([(200000, 1500000), (500000, 4000000), (1000000, 8000000), (0, 2500000)])
        if rng.random() < 0.12: low, high = sorted([low, high * rng.randint(2, 4)])
        created_at = base_time + timedelta(seconds=rng.random() * span * 0.08)
        users.append({
            "user_id": f"U{i+1:04d}", "user_type": archetype,
            "preferred_categories": "|".join(primary), "secondary_categories": "|".join(secondary), "disliked_categories": "|".join(disliked),
            "preferred_regions": "|".join(regions), "budget_min": int(low), "budget_max": int(high),
            "trip_duration_days": rng.choices(range(1, 8), weights=[8, 16, 22, 20, 16, 11, 7], k=1)[0],
            "travel_style": rng.choice({"Nature lover": ["slow", "outdoor", "photography"], "Beach lover": ["relaxed", "coastal", "food-focused"], "Culture explorer": ["heritage", "walking", "museum-focused"], "Food explorer": ["culinary", "local", "market-exploring"], "Adventure seeker": ["active", "outdoor", "small-group"], "Family traveler": ["family-friendly", "relaxed", "structured"], "Budget traveler": ["budget", "independent", "slow"], "Luxury traveler": ["premium", "comfort", "curated"], "Spiritual traveler": ["reflective", "heritage", "quiet"], "Entertainment seeker": ["lively", "event-focused", "social"], "Mixed-interest traveler": ["balanced", "flexible", "independent"]}[archetype]),
            "preferred_group_size": rng.choices(["solo", "couple", "family", "friends"], weights=[22, 34, 20, 24], k=1)[0],
            "preferred_season": rng.choice(["spring", "summer", "autumn", "winter", "flexible"]),
            "origin": "synthetic", "created_at": created_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
        })

    user_by_id = {u["user_id"]: u for u in users}
    # First sample user-item pairs by an imperfect preference score, then create
    # an event sequence per pair. Profiles are not used as evaluation labels.
    pairs = []
    for u in users:
        primary = set(u["preferred_categories"].split("|"))
        secondary = set(filter(None, u["secondary_categories"].split("|")))
        disliked = set(filter(None, u["disliked_categories"].split("|")))
        regions = set(u["preferred_regions"].split("|"))
        weights = []
        for it in items:
            score = 0.75
            if it["category"] in primary: score += 2.3
            elif it["category"] in secondary: score += 1.0
            if it["category"] in disliked: score *= 0.45
            if it["region"] in regions: score += 0.55
            if it["price_available"]:
                price = it["price_value"]
                # Budget is only a soft signal, and uses only dated, sourced fees.
                if price > u["budget_max"] * 0.65: score *= 0.78
                elif price <= u["budget_max"] * 0.30: score *= 1.05
            # Partial metadata earns neither bonus nor penalty.
            if "nature" in primary and it["category"] == "nature" and "outdoor" in u["travel_style"]: score += 0.2
            score *= rng.uniform(0.72, 1.32)  # taste noise and serendipity
            weights.append(max(score, 0.08))
        n_pairs = max(8, min(75, int(rng.gauss(36, 8))))
        chosen = rng.choices(items, weights=weights, k=min(len(items), n_pairs))
        seen = set()
        for it in chosen:
            if it["item_id"] in seen: continue
            seen.add(it["item_id"])
            pairs.append((u, it))

    # Ensure broad item coverage without forcing every user to visit every kind.
    covered = {it["item_id"] for _, it in pairs}
    uncovered = [it for it in items if it["item_id"] not in covered]
    for it in uncovered:
        u = rng.choice(users)
        pairs.append((u, it))

    # Build enough potential user-item sessions to meet all five event quotas.
    event_weights = cfg.get("event_weights", {"view": .60, "like": .15, "save": .12, "visit": .07, "rating": .06})
    normalized = {k: float(v) for k, v in event_weights.items()}
    totalw = sum(normalized.values())
    normalized = {k: v / totalw for k, v in normalized.items()}
    pair_sessions = []
    for u, it in pairs:
        created = parse_dt(u["created_at"])
        # Personal active window begins after profile creation.
        active_start = max(start, created + timedelta(hours=1))
        if active_start >= end: active_start = end - timedelta(days=1)
        latest_start = max(active_start, end - timedelta(hours=2))
        t0 = active_start + timedelta(seconds=rng.random() * max(1, (latest_start-active_start).total_seconds()))
        session = f"S{len(pair_sessions)+1:06d}"
        pair_sessions.append((u, it, session, t0))

    desired_events = target
    if desired_events < 1: raise ValueError("interaction count must be positive")
    # Enforce a plausible, explicit event mix rather than letting repeated views
    # dominate merely because the dataset has many candidate pairs.
    quota = {name: int(desired_events * normalized[name]) for name in normalized}
    quota["view"] += desired_events - sum(quota.values())
    if quota["view"] > len(pair_sessions):
        # Add independent user-item sessions until there are enough view opportunities.
        existing_keys = {(pu["user_id"], pi["item_id"]) for pu, pi, _, _ in pair_sessions}
        extra_pairs = [(u, it) for u in users for it in items if (u["user_id"], it["item_id"]) not in existing_keys]
        rng.shuffle(extra_pairs)
        for u, it in extra_pairs[:quota["view"] - len(pair_sessions)]:
            created = parse_dt(u["created_at"])
            lo = max(start, created + timedelta(hours=1))
            hi = max(lo, end - timedelta(hours=2))
            t0 = lo + timedelta(seconds=rng.random() * max(1, (hi - lo).total_seconds()))
            pair_sessions.append((u, it, f"S{len(pair_sessions)+1:06d}", t0))
    if quota["view"] > len(pair_sessions): raise ValueError("Unable to create enough view sessions")

    rng.shuffle(pair_sessions)
    selected = pair_sessions[:quota["view"]]
    event_rows = []
    pair_assigned = {i: [] for i in range(len(selected))}
    for i, (u, it, session, t0) in enumerate(selected):
        event_rows.append({"user_id": u["user_id"], "item_id": it["item_id"], "event_type": "view", "rating": "", "event_timestamp": t0.isoformat(timespec="seconds").replace("+00:00", "Z"), "session_id": session})
    # Add other event types to viewed pairs without repeating the same event on a pair.
    indices = list(range(len(selected)))
    for event in [e for e in normalized if e != "view"]:
        available = indices[:]
        rng.shuffle(available)
        count = quota[event]
        if count > len(available): raise ValueError(f"Not enough viewed pairs for {event} quota")
        for idx in available[:count]:
            pair_assigned[idx].append(event)
    for idx, events in pair_assigned.items():
        u, it, session, t0 = selected[idx]
        order = {"like": 1, "save": 2, "visit": 3, "rating": 4}
        events.sort(key=lambda e: order[e])
        for j, event in enumerate(events, 1):
            ts = t0 + timedelta(minutes=5 * j + rng.randint(1, 55))
            row = {"user_id": u["user_id"], "item_id": it["item_id"], "event_type": event, "rating": "", "event_timestamp": ts.isoformat(timespec="seconds").replace("+00:00", "Z"), "session_id": session}
            if event == "rating":
                primary = set(u["preferred_categories"].split("|"))
                secondary = set(filter(None, u["secondary_categories"].split("|")))
                disliked = set(filter(None, u["disliked_categories"].split("|")))
                base = 3.25
                if it["category"] in primary: base += 0.65
                elif it["category"] in secondary: base += 0.25
                elif it["category"] in disliked: base -= 0.65
                if it["region"] in u["preferred_regions"].split("|"): base += 0.12
                rating = int(round(max(1, min(5, rng.gauss(base, 1.05)))))
                row["rating"] = rating
            event_rows.append(row)

    event_rows.sort(key=lambda r: (r["event_timestamp"], r["user_id"], r["item_id"]))
    final = []
    for i, r in enumerate(event_rows, 1):
        r.update({"interaction_id": f"I{i:06d}", "source": "synthetic", "generation_seed": seed})
        final.append(r)

    user_fields = ["user_id", "user_type", "preferred_categories", "secondary_categories", "disliked_categories", "preferred_regions", "budget_min", "budget_max", "trip_duration_days", "travel_style", "preferred_group_size", "preferred_season", "origin", "created_at"]
    interaction_fields = ["interaction_id", "user_id", "item_id", "event_type", "rating", "event_timestamp", "session_id", "source", "generation_seed"]
    write_csv(outdir / cfg.get("users_filename", "users.csv"), users, user_fields)
    write_csv(outdir / cfg.get("interactions_filename", "interactions.csv"), final, interaction_fields)

    # Persist item feature mapping including missingness/provenance state.
    feature_fields = ["item_id", "category", "province", "region", "tags", "price_available", "price_value", "price_status", "price_source_url", "price_source_type", "price_effective_from", "price_confidence", "duration_available", "coordinates_available", "verification_status"]
    write_csv(outdir / "item_feature_mapping.csv", [{k: it[k] for k in feature_fields} for it in items], feature_fields)
    print(f"Generated users={len(users)} interactions={len(final)} seed={seed}")


def main():
    ap = argparse.ArgumentParser(description="Generate deterministic synthetic tourism users and interactions.")
    ap.add_argument("--config", type=Path, default=ROOT / "config" / "synthetic_data_config.json")
    ap.add_argument("--users", type=int, default=None)
    ap.add_argument("--interactions", type=int, default=None)
    args = ap.parse_args()
    generate(args.config, args.users, args.interactions)


if __name__ == "__main__":
    main()
