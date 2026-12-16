from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "tourism_catalog"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


items = rows("items_v4.csv")
v3 = rows("items_v3.csv")
sources = rows("item_sources_v4.csv")
registry = rows("source_registry_v4.csv")
errors, warnings = [], []
by_id = {r["item_id"]: r for r in items}
if len(by_id) != len(items): errors.append("duplicate item_id")
if len(items) != len(v3): errors.append("unexpected item count change; v4 should only extend with evidence-backed items")
if set(by_id) != {r["item_id"] for r in v3}: errors.append("item identifiers differ from v3")
allowed_categories = {"nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"}
for r in items:
    if not r["item_id"] or not r["name"]: errors.append(f"missing identity: {r}")
    if r["category"] not in allowed_categories: errors.append(f"invalid category {r['item_id']}: {r['category']}")
    if not r["province"]: errors.append(f"missing province: {r['item_id']}")
    lat, lon = r["latitude"], r["longitude"]
    if bool(lat) != bool(lon): errors.append(f"partial coordinate pair: {r['item_id']}")
    if lat and (not r["coordinate_method"] or not r["primary_source_id"]): errors.append(f"coordinate missing provenance: {r['item_id']}")
    price_fields = ("ticket_price_min", "ticket_price_max", "adult_price", "child_price", "local_price", "foreigner_price")
    if any(r.get(f) for f in price_fields):
        for f in price_fields:
            if not r.get(f):
                continue
            try: value = float(r[f])
            except ValueError:
                errors.append(f"nonnumeric {f}: {r['item_id']}"); continue
            if value < 0: errors.append(f"negative {f}: {r['item_id']}")
            if r["ticket_currency"] != "VND" or not r["price_unit"]: errors.append(f"price missing currency/unit: {r['item_id']}")
            if not r["price_source_url"]: errors.append(f"price missing URL: {r['item_id']}")
            if not r["price_license"]: errors.append(f"price missing license status: {r['item_id']}")
            if not r["price_observed_at"]: errors.append(f"price missing observation date: {r['item_id']}")
            if not r["ticket_type"]: errors.append(f"price missing type: {r['item_id']}")
            if value == 0 and "free" not in (r["price_includes"] + r["price_verification_status"]).lower(): errors.append(f"zero fee lacks explicit free evidence: {r['item_id']}")
        if r["price_verification_status"] == "secondary_source_only" and not r["price_effective_from"]:
            warnings.append(f"undated secondary fee: {r['item_id']}")
    if r["price_min"] or r["price_max"]:
        warnings.append(f"legacy generic price populated; inspect ticket semantics: {r['item_id']}")

source_ids = {r["source_id"] for r in registry}
by_source = {r["source_id"]: r for r in registry}
for s in sources:
    if s["source_id"] not in source_ids: errors.append(f"unknown source_id: {s['item_id']} {s['source_id']}")
    if not s["license"] or "unclear" in s["license"].lower(): errors.append(f"unclear source license imported: {s['item_id']} {s['source_id']}")
for r in items:
    if r["price_source_url"] and not any(s["item_id"] == r["item_id"] and s["source_record_url"] == r["price_source_url"] for s in sources): errors.append(f"price provenance row absent: {r['item_id']}")

names = Counter(" ".join(r["name"].lower().split()) for r in items)
for name, count in names.items():
    if count > 1: errors.append(f"duplicate normalized name: {name}")
for r in v3:
    if by_id.get(r["item_id"], {}).get("name") != r["name"] or by_id.get(r["item_id"], {}).get("province") != r["province"]:
        errors.append(f"v3 identity/province changed: {r['item_id']}")

counts = Counter(r["region"] for r in items)
category_counts = Counter(r["category"] for r in items)
missing = {field: sum(not r.get(field, "") for r in items) for field in ("latitude", "longitude", "address", "ticket_price_min", "duration_min", "opening_hours", "best_season")}
print(f"Items: v3={len(v3)}, v4={len(items)}, new={len(items)-len(v3)}")
print(f"Regions: {dict(counts)}")
print(f"Categories: {dict(category_counts)}")
print(f"Missing metadata: {missing}")
print(f"Sources: {len(registry)} registry entries, {len(sources)} item-source links")
print(f"Errors: {len(errors)}; warnings: {len(warnings)}")
for x in errors: print("ERROR:", x)
for x in warnings: print("WARNING:", x)
if errors: raise SystemExit(1)
print("PASS")
