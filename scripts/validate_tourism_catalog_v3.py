#!/usr/bin/env python3
"""Validate v3 catalog; report errors, warnings, and permitted missing fields."""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / "data/processed/tourism_catalog/items.csv"
V2 = ROOT / "data/processed/tourism_catalog/items_v2.csv"
V3 = ROOT / "data/processed/tourism_catalog/items_v3.csv"
LINKS = ROOT / "data/processed/tourism_catalog/item_sources_v3.csv"
REGISTRY = ROOT / "data/processed/tourism_catalog/source_registry_v3.csv"
LOG = ROOT / "data/processed/tourism_catalog/catalog_change_log_v3.csv"
CANDIDATE_REVIEW = ROOT / "reports/audiala_candidate_review.csv"
EXISTING_REVIEW = ROOT / "reports/existing_item_verification_v3.csv"
PROVINCES = set("""An Giang|Bắc Ninh|Cao Bằng|Cà Mau|Cần Thơ|Gia Lai|Huế|Hà Nội|Hà Tĩnh|Hưng Yên|Hải Phòng|Khánh Hòa|Lai Châu|Lào Cai|Lâm Đồng|Lạng Sơn|Nghệ An|Ninh Bình|Phú Thọ|Quảng Ngãi|Quảng Ninh|Quảng Trị|Sơn La|TP. Hồ Chí Minh|Thanh Hóa|Thái Nguyên|Tuyên Quang|Tây Ninh|Vĩnh Long|Điện Biên|Đà Nẵng|Đắk Lắk|Đồng Nai|Đồng Tháp""".split("|"))
CATEGORIES = {"nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"}
REGIONS = {"Bắc", "Trung", "Nam"}
STATUSES = {"verified", "partially_verified", "needs_review", "conflicting_evidence", "rejected", "seed_unverified"}
REQUIRED = {"item_id", "name", "category", "province", "region", "latitude", "longitude", "source_record_id", "primary_source_id", "wikidata_qid", "verification_status", "verification_confidence"}


def load(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or [])


def normalize(value: str) -> str:
    s = unicodedata.normalize("NFKD", value.casefold())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    errors, warnings = [], []
    allowed_missing = Counter()
    v1, _ = load(V1); v2, _ = load(V2); items, fields = load(V3)
    links, link_fields = load(LINKS); registry, registry_fields = load(REGISTRY)
    changes, _ = load(LOG); candidate_reviews, _ = load(CANDIDATE_REVIEW); existing_reviews, _ = load(EXISTING_REVIEW)
    if not REQUIRED.issubset(fields): errors.append(f"items_v3 missing required columns: {sorted(REQUIRED-set(fields))}")
    if len(v1) != 76 or len(v2) != 76: errors.append(f"Expected 76 rows in v1 and v2; got {len(v1)} and {len(v2)}")
    if len({r["item_id"] for r in items}) != len(items): errors.append("duplicate item_id in v3")
    if any(not r["item_id"] or not r["name"].strip() for r in items): errors.append("blank item_id/name")
    if len(links) < len(items): errors.append("not every catalog item has a source link")
    source_ids = {r.get("source_id", "") for r in registry}
    if not {"source_id", "license", "license_url", "attribution"}.issubset(registry_fields): errors.append("source registry missing license or attribution fields")
    links_by_item = {}
    for link in links:
        links_by_item.setdefault(link["item_id"], []).append(link)
        if link["source_id"] not in source_ids: errors.append(f"{link['item_id']}: source ID absent from registry")
        if not link["license"] or not link["license_url"] or not link["attribution"]: errors.append(f"{link['item_id']}: license/attribution missing")
    old_ids = {r["item_id"] for r in v1}; v3_ids = {r["item_id"] for r in items}
    if not old_ids.issubset(v3_ids): errors.append("v3 removed one or more v1 items")
    old_n = len(old_ids); new_rows = [r for r in items if r["item_id"] not in old_ids]
    if len(existing_reviews) != old_n: errors.append(f"existing item review count {len(existing_reviews)} != v1 count {old_n}")
    if len(candidate_reviews) != 159: errors.append(f"Expected 159 Audiala review rows, got {len(candidate_reviews)}")
    if len(changes) != len(items): errors.append(f"change log {len(changes)} != catalog count {len(items)}")
    # Verify unchanged seed fields for retained IDs except documented enrichment/status fields.
    v1_by = {r["item_id"]: r for r in v1}; v2_by = {r["item_id"]: r for r in v2}
    allowed_changes = {"latitude", "longitude", "last_verified_at", "data_quality_status", "wikidata_qid", "coordinate_method", "verification_status", "verification_confidence"}
    for item in items:
        iid = item["item_id"]
        if iid in v1_by:
            baseline = v2_by[iid]
            for key in baseline:
                if key not in allowed_changes and item.get(key, "") != baseline.get(key, ""):
                    errors.append(f"{iid}: unexpected change from v2 in {key}")
        else:
            if not item["wikidata_qid"] or not item["primary_source_id"]: errors.append(f"{iid}: new row lacks QID/source")
            if item["verification_status"] not in {"partially_verified", "verified"}: errors.append(f"{iid}: new row has insufficient verification state")

    ids, names = set(), {}
    category_counts, region_counts = Counter(), Counter()
    coordinate_count = 0; status_counts = Counter()
    for item in items:
        iid = item["item_id"]
        if item["category"] not in CATEGORIES: errors.append(f"{iid}: invalid category {item['category']}")
        if item["province"] not in PROVINCES: errors.append(f"{iid}: province not in current 34 list: {item['province']}")
        if item["region"] not in REGIONS: errors.append(f"{iid}: invalid region {item['region']}")
        if item["verification_status"] not in STATUSES: errors.append(f"{iid}: invalid status {item['verification_status']}")
        if item["primary_source_id"] not in source_ids: errors.append(f"{iid}: primary source missing from registry")
        if not links_by_item.get(iid): errors.append(f"{iid}: has no source rows")
        category_counts[item["category"]] += 1; region_counts[item["region"]] += 1; status_counts[item["verification_status"]] += 1
        key = normalize(item["name"])
        if key in names: errors.append(f"duplicate normalized name {item['name']} ({names[key]}, {iid})")
        names[key] = iid
        for col in ("latitude", "longitude"):
            if item[col].strip().lower() in {"null", "none", "nan", "na"}: errors.append(f"{iid}: fake missing marker in {col}")
        lat, lon = item["latitude"].strip(), item["longitude"].strip()
        if bool(lat) != bool(lon): errors.append(f"{iid}: latitude/longitude partial")
        if lat:
            try:
                y,x=float(lat),float(lon)
                if not (8 <= y <= 24 and 102 <= x <= 110) or (y,x)==(0,0): errors.append(f"{iid}: coordinate outside broad Vietnam bounds or null island")
                coordinate_count += 1
                if not item["coordinate_method"].strip(): errors.append(f"{iid}: coordinate lacks provenance")
                if not item["wikidata_qid"] and not item["osm_id"]: errors.append(f"{iid}: coordinate lacks Wikidata/OSM identifier provenance")
            except ValueError: errors.append(f"{iid}: non-numeric coordinates")
        else: allowed_missing["coordinates"] += 1
        if item["wikidata_qid"] and not re.fullmatch(r"Q[1-9][0-9]*",item["wikidata_qid"]): errors.append(f"{iid}: malformed Wikidata QID")
        if bool(item["osm_type"]) != bool(item["osm_id"]): errors.append(f"{iid}: OSM type/id mismatch")
        if item["osm_type"] and item["osm_type"] not in {"node","way","relation"}: errors.append(f"{iid}: invalid OSM type")
        if item["rating"].strip(): errors.append(f"{iid}: unverified rating present")
        if item["image_url"].strip(): errors.append(f"{iid}: third-party image/url present")
        for col in ("price_min","price_max","duration_min","duration_max","opening_hours","address","best_season"):
            if not item[col].strip(): allowed_missing[col]+=1
            if item[col].strip().lower() in {"null","none","nan","na"}: errors.append(f"{iid}: fake missing value in {col}")
    if len(new_rows) != len(items)-old_n: errors.append("new item count mismatch")
    if any(r.get("review_status") not in {"accepted","needs_review","rejected","duplicate"} for r in candidate_reviews): errors.append("candidate review has unknown status")
    if sum(1 for r in candidate_reviews if r["review_status"]=="duplicate") < 1: warnings.append("No Audiala duplicate review status found")
    if coordinate_count == 0: warnings.append("No coordinates with provenance in v3")
    # Warnings for target shortfall; target is not a hard pass/fail condition.
    for region,target in {"Bắc":42,"Trung":40,"Nam":38}.items():
        if region_counts[region] < target: warnings.append(f"Region {region} shortfall {target-region_counts[region]} ({region_counts[region]}/{target})")
    if len(items) < 120: warnings.append(f"Catalog target shortfall {120-len(items)} ({len(items)}/120)")
    if errors:
        print(f"FAIL: {len(errors)} errors, {len(warnings)} warnings")
        for e in errors: print("ERROR:",e)
        for w in warnings: print("WARNING:",w)
        return 1
    print(f"PASS: v1={len(v1)}, v2={len(v2)}, v3={len(items)}, new={len(new_rows)}, existing_reviewed={len(existing_reviews)}, candidates_reviewed={len(candidate_reviews)}")
    print(f"Coordinates with provenance (partial verification only): {coordinate_count}; fully independently verified coordinates: 0")
    print("Regions:",dict(region_counts)); print("Categories:",dict(category_counts)); print("Verification statuses:",dict(status_counts))
    print("Candidate statuses:",dict(Counter(r['review_status'] for r in candidate_reviews)))
    print("Permitted missing fields:",dict(allowed_missing))
    print("Warnings:")
    if warnings:
        for w in warnings: print("-",w)
    else: print("- none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
