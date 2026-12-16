#!/usr/bin/env python3
"""Validate generated tourism catalog files using Python's standard library."""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "data/processed/tourism_catalog/items.csv"
ITEM_SOURCES = ROOT / "data/processed/tourism_catalog/item_sources.csv"
STAGING = ROOT / "data/interim/tourism_catalog/candidate_review.csv"
REGISTRY = ROOT / "data/processed/tourism_catalog/source_registry.csv"
RAW = ROOT / "data/raw/tourism_catalog/github_places.csv"

PROVINCES = set("""An Giang|Bắc Ninh|Cao Bằng|Cà Mau|Cần Thơ|Gia Lai|Huế|Hà Nội|Hà Tĩnh|Hưng Yên|Hải Phòng|Khánh Hòa|Lai Châu|Lào Cai|Lâm Đồng|Lạng Sơn|Nghệ An|Ninh Bình|Phú Thọ|Quảng Ngãi|Quảng Ninh|Quảng Trị|Sơn La|TP. Hồ Chí Minh|Thanh Hóa|Thái Nguyên|Tuyên Quang|Tây Ninh|Vĩnh Long|Điện Biên|Đà Nẵng|Đắk Lắk|Đồng Nai|Đồng Tháp""".split("|"))
REGIONS = {"Bắc", "Trung", "Nam"}
CATEGORIES = {"nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"}
REQUIRED = {"item_id", "name", "category", "province", "region", "last_verified_at", "data_quality_status", "primary_source_id", "source_record_id"}
REQUIRED_METADATA = {"source_id", "source_name", "source_url", "license", "attribution", "access_method", "accessed_at"}


def load(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    errors: list[str] = []
    items, fields = load(ITEMS)
    links, link_fields = load(ITEM_SOURCES)
    staging, staging_fields = load(STAGING)
    registry, registry_fields = load(REGISTRY)
    raw, _ = load(RAW)

    if not REQUIRED.issubset(fields):
        errors.append(f"items.csv thiếu cột bắt buộc: {sorted(REQUIRED - set(fields))}")
    if not REQUIRED_METADATA.issubset(registry_fields):
        errors.append(f"source_registry.csv thiếu cột: {sorted(REQUIRED_METADATA - set(registry_fields))}")
    if len(raw) != 315:
        errors.append(f"Raw seed expected 315 rows, got {len(raw)}")
    if len(staging) != len(raw):
        errors.append(f"Staging rows {len(staging)} != raw rows {len(raw)}")
    if len(items) != len(links):
        errors.append(f"items rows {len(items)} != item_sources rows {len(links)}")
    if len(registry) != 1:
        errors.append(f"Expected one source registry row, got {len(registry)}")

    ids = [row.get("item_id", "") for row in items]
    if len(ids) != len(set(ids)):
        errors.append("item_id duplicates")
    if any(not value for value in ids):
        errors.append("blank item_id")
    if set(ids) != {f"VN{i:04d}" for i in range(1, len(items) + 1)}:
        errors.append("item_id sequence is not contiguous VN0001..VNxxxx")
    link_by_item = {row.get("item_id", ""): row for row in links}
    if len(link_by_item) != len(links):
        errors.append("item_sources has duplicate item_id")
    if set(ids) != set(link_by_item):
        errors.append("items and item_sources item_id sets differ")

    counts = Counter()
    seen_names = set()
    for row in items:
        if not row["name"].strip():
            errors.append(f"{row['item_id']}: blank name")
        if row["province"] not in PROVINCES:
            errors.append(f"{row['item_id']}: province outside current province list: {row['province']}")
        if row["region"] not in REGIONS:
            errors.append(f"{row['item_id']}: invalid region {row['region']}")
        if row["category"] not in CATEGORIES:
            errors.append(f"{row['item_id']}: invalid category {row['category']}")
        if row["data_quality_status"] != "seed_unverified":
            errors.append(f"{row['item_id']}: unexpected verification status")
        if row["latitude"] or row["longitude"]:
            errors.append(f"{row['item_id']}: coordinates should remain blank without a verified match")
        norm_name = " ".join(row["name"].casefold().split())
        if norm_name in seen_names:
            errors.append(f"duplicate normalized name in catalog: {row['name']}")
        seen_names.add(norm_name)
        counts[(row["region"], row["category"])] += 1
        link = link_by_item.get(row["item_id"], {})
        if link.get("verification_status") != "source_checked_not_fact_verified":
            errors.append(f"{row['item_id']}: source verification status is misleading/missing")
        if link.get("license") != "CC BY 4.0":
            errors.append(f"{row['item_id']}: missing CC BY 4.0 attribution metadata")

    selected_source_ids = {row["source_record_id"] for row in items}
    stage_by_id = {row["id"]: row for row in staging}
    if not selected_source_ids.issubset(stage_by_id):
        errors.append("selected source_record_id absent from staging")
    for row in items:
        candidate = stage_by_id.get(row["source_record_id"], {})
        if candidate.get("decision") != "selected":
            errors.append(f"{row['item_id']}: staging selection mismatch")
        if row.get("image_url"):
            errors.append(f"{row['item_id']}: image_url must remain blank")
        if row.get("rating"):
            errors.append(f"{row['item_id']}: seed rating must remain blank")
    for row in staging:
        if row.get("decision") == "selected" and row.get("id") not in selected_source_ids:
            errors.append(f"staging ID {row['id']} selected but absent from items")

    if errors:
        print("FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"PASS: raw={len(raw)}, staging={len(staging)}, items={len(items)}, item_sources={len(links)}, registry={len(registry)}")
    print(f"Columns: items={len(fields)}, item_sources={len(link_fields)}, staging={len(staging_fields)}")
    print("Checks: required schema; unique IDs/names; province/category/region values; source linkage/license; no image/rating leakage; blank unverified coordinates; staging selection consistency.")
    print("Category totals:")
    for region in ("Bắc", "Trung", "Nam"):
        by_cat = [f"{category}={counts[(region, category)]}" for category in sorted(CATEGORIES)]
        print(f"  {region}: " + ", ".join(by_cat))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
