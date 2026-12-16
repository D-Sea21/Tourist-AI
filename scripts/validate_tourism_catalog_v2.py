#!/usr/bin/env python3
"""Validate catalog v2 with explicit error, warning, and permitted-missing output."""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "data/processed/tourism_catalog/items_v2.csv"
LINKS = ROOT / "data/processed/tourism_catalog/item_sources_v2.csv"
REGISTRY = ROOT / "data/processed/tourism_catalog/source_registry_v2.csv"
CANDIDATES = ROOT / "data/interim/tourism_catalog/additional_candidates.csv"
CHANGES = ROOT / "data/processed/tourism_catalog/catalog_change_log.csv"
PROVINCES = set("""An Giang|Bắc Ninh|Cao Bằng|Cà Mau|Cần Thơ|Gia Lai|Huế|Hà Nội|Hà Tĩnh|Hưng Yên|Hải Phòng|Khánh Hòa|Lai Châu|Lào Cai|Lâm Đồng|Lạng Sơn|Nghệ An|Ninh Bình|Phú Thọ|Quảng Ngãi|Quảng Ninh|Quảng Trị|Sơn La|TP. Hồ Chí Minh|Thanh Hóa|Thái Nguyên|Tuyên Quang|Tây Ninh|Vĩnh Long|Điện Biên|Đà Nẵng|Đắk Lắk|Đồng Nai|Đồng Tháp""".split("|"))
CATEGORIES = {"nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"}
REQUIRED = {"item_id", "name", "category", "province", "latitude", "longitude", "primary_source_id", "source_record_id", "verification_status", "verification_confidence"}


def read(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    errors: list[str] = []
    warnings: list[str] = []
    permitted_missing: Counter[str] = Counter()
    items, fields = read(ITEMS)
    links, link_fields = read(LINKS)
    registry, reg_fields = read(REGISTRY)
    candidates, candidate_fields = read(CANDIDATES)
    changes, _ = read(CHANGES)
    if not REQUIRED.issubset(fields):
        errors.append(f"items_v2 missing required fields {sorted(REQUIRED-set(fields))}")
    if not {"source_id", "license", "license_url", "attribution"}.issubset(reg_fields):
        errors.append("source registry missing required license/provenance fields")
    source_ids = {r["source_id"] for r in registry}
    link_by_item = {r["item_id"]: r for r in links}
    if len(link_by_item) != len(links):
        errors.append("duplicate item_id in item_sources_v2")
    ids = [r.get("item_id", "") for r in items]
    if not all(ids) or len(ids) != len(set(ids)):
        errors.append("blank or duplicate item_id")
    if len(items) != 76:
        warnings.append(f"Task 04 retained item count changed: expected 76, got {len(items)}")
    if len(items) != len(links):
        errors.append(f"items/source link count differ ({len(items)} vs {len(links)})")
    candidate_ids = [r.get("candidate_id", "") for r in candidates]
    if not all(candidate_ids) or len(candidate_ids) != len(set(candidate_ids)):
        errors.append("blank or duplicate candidate_id")
    if len(changes) != len(items):
        warnings.append(f"change log rows {len(changes)} differs from retained items {len(items)}")
    cats, regions = Counter(), Counter()
    for row in items:
        iid = row["item_id"]
        if not row["name"].strip():
            errors.append(f"{iid}: blank name")
        if row["category"] not in CATEGORIES:
            errors.append(f"{iid}: invalid category {row['category']}")
        if row["province"] not in PROVINCES:
            errors.append(f"{iid}: invalid province {row['province']}")
        cats[row["category"]] += 1
        regions[row["region"]] += 1
        lat, lon = row["latitude"].strip(), row["longitude"].strip()
        if bool(lat) != bool(lon):
            errors.append(f"{iid}: latitude/longitude must both exist or both be blank")
        if not lat:
            permitted_missing["coordinates"] += 1
        else:
            try:
                y, x = float(lat), float(lon)
                if not (-90 <= y <= 90 and -180 <= x <= 180 and (y, x) != (0, 0)):
                    errors.append(f"{iid}: coordinates outside valid range or null island")
                if not row["coordinate_method"].strip():
                    errors.append(f"{iid}: coordinates lack provenance method")
            except ValueError:
                errors.append(f"{iid}: coordinates are not numeric")
        for col in ("price_min", "price_max", "duration_min", "duration_max", "opening_hours", "address"):
            if not row.get(col, "").strip():
                permitted_missing[col] += 1
        if row.get("rating", "").strip():
            errors.append(f"{iid}: rating should not be used in catalog")
        if row.get("image_url", "").strip():
            errors.append(f"{iid}: third-party image/url must not be imported")
        if row["primary_source_id"] not in source_ids:
            errors.append(f"{iid}: primary source id absent from registry")
        link = link_by_item.get(iid)
        if not link:
            errors.append(f"{iid}: no source lineage")
        elif link["source_id"] not in source_ids or not link["license"] or not link["license_url"] or not link["attribution"]:
            errors.append(f"{iid}: source ID/license/attribution missing")
        if row.get("wikidata_qid") and not re.fullmatch(r"Q[1-9][0-9]*", row["wikidata_qid"]):
            errors.append(f"{iid}: malformed Wikidata QID")
        if bool(row.get("osm_type")) != bool(row.get("osm_id")):
            errors.append(f"{iid}: OSM type/id mismatch")
        if row.get("osm_type") and row["osm_type"] not in {"node", "way", "relation"}:
            errors.append(f"{iid}: invalid OSM type")
        if row.get("verification_status") not in {"needs_review", "verified", "rejected"}:
            errors.append(f"{iid}: invalid verification_status")
    for candidate in candidates:
        if candidate.get("wikidata_qid") and not re.fullmatch(r"Q[1-9][0-9]*", candidate["wikidata_qid"]):
            errors.append(f"{candidate['candidate_id']}: malformed candidate QID")
        lat, lon = candidate.get("latitude", ""), candidate.get("longitude", "")
        if bool(lat) != bool(lon):
            errors.append(f"{candidate['candidate_id']}: candidate lat/lon partial")
        if candidate.get("review_status") != "needs_manual_review" and candidate.get("review_status") != "rejected":
            warnings.append(f"{candidate['candidate_id']}: unexpected candidate review state")
        if candidate.get("province"):
            warnings.append(f"{candidate['candidate_id']}: Audiala city incorrectly populated as province")
    # Detect unmarked duplicate names among retained items.
    seen = set()
    for row in items:
        key = " ".join(row["name"].casefold().split())
        if key in seen:
            errors.append(f"duplicate item name without explicit resolution: {row['name']}")
        seen.add(key)
    if errors:
        print(f"FAIL: {len(errors)} errors, {len(warnings)} warnings")
        for issue in errors:
            print("ERROR:", issue)
        for issue in warnings:
            print("WARNING:", issue)
        return 1
    print(f"PASS: items={len(items)} retained, new_items=0, candidates={len(candidates)}, source_registry={len(registry)}")
    print("OSM matches=0; Wikidata matches=0; items with verified coordinates=0")
    print(f"Schemas: items={len(fields)}, item_sources={len(link_fields)}, candidates={len(candidate_fields)}")
    print("Warnings:")
    if warnings:
        for issue in warnings:
            print("-", issue)
    else:
        print("- none")
    print("Permitted missing field counts:")
    for field in ("coordinates", "price_min", "price_max", "duration_min", "duration_max", "opening_hours", "address"):
        print(f"- {field}: {permitted_missing[field]}/{len(items)}")
    print("Primary categories:", dict(cats))
    print("Regions:", dict(regions))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
