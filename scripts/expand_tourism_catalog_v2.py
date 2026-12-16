#!/usr/bin/env python3
"""Create a versioned v2 catalog and Audiala candidate pool; preserve v1."""
from __future__ import annotations

import csv
import hashlib
import io
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
AUDIALA_URL = "https://raw.githubusercontent.com/audiala/open-data/main/data/audiala-places.csv"
AUDIALA_REPO = "https://github.com/audiala/open-data"
AUDIALA_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
WIKIDATA_LICENSE = "https://www.wikidata.org/wiki/Wikidata:Licensing"
AUDIT_DATE = "2026-12-02"
AUDIALA_ID = "SRC_AUDIALA_PLACES"
SEED_ID = "SRC_GITHUB_VNTRAVEL_2026"
REGION_BY_PROVINCE = {
    "An Giang":"Nam", "Bắc Ninh":"Bắc", "Cao Bằng":"Bắc", "Cà Mau":"Nam", "Cần Thơ":"Nam", "Gia Lai":"Trung", "Huế":"Trung", "Hà Nội":"Bắc", "Hà Tĩnh":"Trung", "Hưng Yên":"Bắc", "Hải Phòng":"Bắc", "Khánh Hòa":"Trung", "Lai Châu":"Bắc", "Lào Cai":"Bắc", "Lâm Đồng":"Trung", "Lạng Sơn":"Bắc", "Nghệ An":"Trung", "Ninh Bình":"Bắc", "Phú Thọ":"Bắc", "Quảng Ngãi":"Trung", "Quảng Ninh":"Bắc", "Quảng Trị":"Trung", "Sơn La":"Bắc", "TP. Hồ Chí Minh":"Nam", "Thanh Hóa":"Trung", "Thái Nguyên":"Bắc", "Tuyên Quang":"Bắc", "Tây Ninh":"Nam", "Vĩnh Long":"Nam", "Điện Biên":"Bắc", "Đà Nẵng":"Trung", "Đắk Lắk":"Trung", "Đồng Nai":"Nam", "Đồng Tháp":"Nam"
}
ITEM_FIELDS = ["item_id", "name", "category", "province", "historical_province", "admin_area_version", "region", "description", "tags", "rating", "image_url", "latitude", "longitude", "address", "price_min", "price_max", "currency", "duration_min", "duration_max", "opening_hours", "best_season", "last_verified_at", "data_quality_status", "primary_source_id", "source_record_id", "wikidata_qid", "osm_type", "osm_id", "geometry_type", "coordinate_method", "verification_status", "verification_confidence"]
SOURCE_FIELDS = ["item_id", "source_id", "source_record_id", "source_record_url", "dataset_card_url", "fields_supported", "license", "license_url", "attribution", "accessed_at", "last_verified_at", "verification_status", "match_method", "match_confidence", "review_status", "review_notes"]


def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def plausible_category(category: str) -> tuple[str, str]:
    mapping = {
        "temple": ("spiritual", "Wikidata/Audiala type candidate; human review required"),
        "monastery": ("spiritual", "Wikidata/Audiala type candidate; human review required"),
        "church": ("spiritual", "Wikidata/Audiala type candidate; human review required"),
        "cathedral": ("spiritual", "Wikidata/Audiala type candidate; human review required"),
        "museum": ("culture", "Wikidata/Audiala type candidate; human review required"),
        "fortification": ("culture", "Wikidata/Audiala type candidate; human review required"),
        "monument": ("culture", "Wikidata/Audiala type candidate; human review required"),
        "palace": ("culture", "Wikidata/Audiala type candidate; human review required"),
        "archaeological-site": ("culture", "Wikidata/Audiala type candidate; human review required"),
        "cave": ("nature", "Wikidata/Audiala type candidate; human review required"),
        "lake": ("nature", "Wikidata/Audiala type candidate; human review required"),
        "amusement-park": ("entertainment", "Wikidata/Audiala type candidate; human review required"),
        "market": ("food", "Market type alone does not prove food-tourism experience; human review required"),
        "bridge": ("culture", "Infrastructure/visitor value needs human review"),
        "tower": ("culture", "Built landmark candidate; human review required"),
        "opera-house": ("entertainment", "Venue type candidate; activity/opening status needs human review"),
        "theatre": ("entertainment", "Venue type candidate; activity/opening status needs human review"),
        "park": ("nature", "Park type candidate; tourism relevance needs human review"),
        "botanical-garden": ("nature", "Garden type candidate; human review required"),
        "garden": ("nature", "Garden type candidate; human review required"),
        "attraction": ("", "Broad source category; must be classified manually"),
    }
    return mapping.get(category, ("", "Generic/non-tourism type or no approved mapping; manual review"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raw = requests.get(AUDIALA_URL, timeout=90)
    raw.raise_for_status()
    content = raw.content
    digest = hashlib.sha256(content).hexdigest()
    accessed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    all_rows = list(csv.DictReader(io.StringIO(content.decode("utf-8"))))
    vietnam = [r for r in all_rows if r.get("country_iso2", "").upper() == "VN"]
    candidate_rows = []
    for r in vietnam:
        qid = r.get("wikidata_id", "")
        lat, lon = r.get("latitude", ""), r.get("longitude", "")
        valid_qid = bool(re.fullmatch(r"Q[1-9][0-9]*", qid))
        try:
            lat_num, lon_num = float(lat), float(lon)
            valid_coord = -90 <= lat_num <= 90 and -180 <= lon_num <= 180 and (lat_num, lon_num) != (0.0, 0.0)
        except (TypeError, ValueError):
            valid_coord = False
        category, cat_note = plausible_category(r.get("category", ""))
        city = r.get("city_en", "")
        # City names are not provincial assignments. Keep province unresolved.
        # QID/category/coordinates are candidates pending query/match review.
        review = "needs_manual_review"
        notes = f"{cat_note}; city_en is not assumed to be Vietnamese province; QID/coordinates not yet checked against live Wikidata."
        if not valid_qid:
            review, notes = "rejected", "Invalid/missing Wikidata QID."
        if not valid_coord:
            review = "needs_manual_review"
            notes += " Coordinate invalid or (0,0); do not import coordinates."
        candidate_rows.append({
            "candidate_id": f"AUD{len(candidate_rows)+1:04d}",
            "name": r.get("name_en", ""),
            "normalized_name": normalize(r.get("name_en", "")),
            "province": "",
            "city_source": city,
            "region": "",
            "category_candidate": category,
            "source_category": r.get("category", ""),
            "latitude": lat if valid_coord else "",
            "longitude": lon if valid_coord else "",
            "wikidata_qid": qid if valid_qid else "",
            "osm_type": "",
            "osm_id": "",
            "source_id": AUDIALA_ID,
            "source_url": f"{AUDIALA_REPO}/blob/main/data/audiala-places.csv",
            "license": "CC BY 4.0",
            "license_url": AUDIALA_LICENSE,
            "attribution": "Data by Audiala — audiala.com",
            "match_method": "country_iso2=VN filter; source QID/type/point retained as candidate; no seed match asserted",
            "match_confidence": "low_confidence",
            "review_status": review,
            "review_notes": notes,
            "coordinate_method": "Audiala source CSV point; not independently verified",
            "source_city_en": city,
            "source_category": r.get("category", ""),
            "source_name_en": r.get("name_en", ""),
        })

    candidates_path = ROOT / "data/interim/tourism_catalog/additional_candidates.csv"
    write_csv(candidates_path, list(candidate_rows[0].keys()), candidate_rows)

    old_items, _ = read_csv(ROOT / "data/processed/tourism_catalog/items.csv")
    old_sources, _ = read_csv(ROOT / "data/processed/tourism_catalog/item_sources.csv")
    old_registry, _ = read_csv(ROOT / "data/processed/tourism_catalog/source_registry.csv")
    items_v2 = []
    links_v2 = []
    change_log = []
    for old in old_items:
        item = {field: old.get(field, "") for field in ITEM_FIELDS}
        item["verification_status"] = "needs_review"
        item["verification_confidence"] = "low_confidence"
        items_v2.append(item)
        previous = next((x for x in old_sources if x["item_id"] == old["item_id"]), {})
        links_v2.append({
            "item_id": old["item_id"], "source_id": previous.get("source_id", SEED_ID),
            "source_record_id": previous.get("source_record_id", old.get("source_record_id", "")),
            "source_record_url": previous.get("source_record_url", ""), "dataset_card_url": previous.get("dataset_card_url", ""),
            "fields_supported": previous.get("fields_supported", ""), "license": previous.get("license", "CC BY 4.0"),
            "license_url": "https://creativecommons.org/licenses/by/4.0/", "attribution": previous.get("attribution", ""),
            "accessed_at": previous.get("accessed_at", AUDIT_DATE), "last_verified_at": AUDIT_DATE,
            "verification_status": "source_checked_not_fact_verified", "match_method": "Retained from Task 04 catalog; no OSM/Wikidata match confirmed in Task 04.1",
            "match_confidence": "low_confidence", "review_status": "needs_manual_review",
            "review_notes": "Task 04 seed content retained unchanged; name/province/category and coordinate not independently fact-verified.",
        })
        change_log.append({"change_id": f"CHG-{old['item_id']}", "item_id": old["item_id"], "change_type": "retained", "old_value": "Task 04 v1 row", "new_value": "Retained without factual enrichment", "source_id": SEED_ID, "changed_at": AUDIT_DATE, "reason": "Preserve v1 item; no exact source match was established."})

    write_csv(ROOT / "data/processed/tourism_catalog/items_v2.csv", ITEM_FIELDS, items_v2)
    write_csv(ROOT / "data/processed/tourism_catalog/item_sources_v2.csv", SOURCE_FIELDS, links_v2)
    registry_v2 = []
    for r in old_registry:
        registry_v2.append({
            "source_id": r.get("source_id", ""), "source_name": r.get("source_name", ""), "source_type": r.get("source_type", ""),
            "source_url": r.get("source_url", ""), "dataset_card_url": r.get("dataset_card_url", ""), "source_commit": r.get("source_commit", ""),
            "license": r.get("license", ""), "license_url": "https://creativecommons.org/licenses/by/4.0/", "attribution": r.get("attribution", ""),
            "access_method": r.get("access_method", ""), "accessed_at": r.get("accessed_at", AUDIT_DATE), "fields_available": r.get("fields_available", ""), "usage_notes": r.get("usage_notes", ""),
        })
    registry_v2.append({
        "source_id": AUDIALA_ID, "source_name": "Audiala Places", "source_type": "GitHub open POI dataset",
        "source_url": AUDIALA_REPO, "dataset_card_url": f"{AUDIALA_REPO}#readme", "source_commit": "main (not pinned; snapshot sha256 recorded in catalog_expansion_report.md)",
        "license": "CC BY 4.0", "license_url": AUDIALA_LICENSE, "attribution": "Data by Audiala — audiala.com",
        "access_method": "Raw CSV in memory for audit; v2 candidate extract saved (no images/downloaded guides)", "accessed_at": accessed_at,
        "fields_available": "wikidata_id,name_en,...,latitude,longitude,country_iso2,country_en,city_en,category; excluded guide URLs, PageRank, sitelinks, search_impressions_decile",
        "usage_notes": "159 Vietnam rows; candidate pool only. QID/category/point require independent review. search_impressions_decile excluded as target leakage. No narrative guide text imported.",
    })
    registry_v2.append({
        "source_id": "SRC_WIKIDATA", "source_name": "Wikidata structured data", "source_type": "SPARQL / EntityData",
        "source_url": "https://www.wikidata.org/", "dataset_card_url": "https://www.wikidata.org/wiki/Wikidata:Licensing", "source_commit": "live query; query timestamp recorded in audit report",
        "license": "CC0 (structured data)", "license_url": WIKIDATA_LICENSE, "attribution": "No attribution required by CC0; keep QID and query provenance",
        "access_method": "Selective SPARQL query; no bulk query", "accessed_at": accessed_at,
        "fields_available": "QID,label,aliases,P31/P279,P625,P131,external identifiers", "usage_notes": "Not yet matched to catalog; query result is candidate evidence, not proof of POI suitability.",
    })
    registry_v2.append({
        "source_id": "SRC_OSM", "source_name": "OpenStreetMap Vietnam extract (Geofabrik candidate)", "source_type": "Open map database",
        "source_url": "https://download.geofabrik.de/asia/vietnam.html", "dataset_card_url": "https://www.openstreetmap.org/copyright", "source_commit": "Not downloaded",
        "license": "ODbL 1.0", "license_url": "https://opendatacommons.org/licenses/odbl/1-0/", "attribution": "© OpenStreetMap contributors",
        "access_method": "Not downloaded; processing tool unavailable", "accessed_at": AUDIT_DATE,
        "fields_available": "Potentially names, OSM type/id, tags, geometry, website, opening_hours, addr:*, wikidata", "usage_notes": "No OSM records contributed to v2. Check share-alike and attribution obligations before distribution.",
    })
    registry_v2.append({
        "source_id": "SRC_DTVN_CULTURE", "source_name": "Kho dữ liệu Văn hóa số Quốc gia", "source_type": "Preview repository / dataset portal",
        "source_url": "https://dt.gov.vn/data", "dataset_card_url": "https://dt.gov.vn/about", "source_commit": "Live preview pages inspected",
        "license": "Per-record: PD/CC0, CC BY, CC BY-SA, CC BY-NC-SA, by-request or restricted", "license_url": "https://dt.gov.vn/about", "attribution": "Per asset record",
        "access_method": "Web audit only; no records downloaded", "accessed_at": AUDIT_DATE,
        "fields_available": "Portal indicates identifiers, coordinates, provenance, rights and media may exist", "usage_notes": "Demo/non-commercial with illustrative records and preview API; rejected for v2 until real record rights and verification are confirmed.",
    })
    write_csv(ROOT / "data/processed/tourism_catalog/source_registry_v2.csv", ["source_id", "source_name", "source_type", "source_url", "dataset_card_url", "source_commit", "license", "license_url", "attribution", "access_method", "accessed_at", "fields_available", "usage_notes"], registry_v2)
    write_csv(ROOT / "data/processed/tourism_catalog/catalog_change_log.csv", ["change_id", "item_id", "change_type", "old_value", "new_value", "source_id", "changed_at", "reason"], change_log)

    print(f"audiala_total={len(all_rows)} vietnam={len(vietnam)} candidates={len(candidate_rows)} sha256={digest} bytes={len(content)}")
    print(f"items_v2_retained={len(items_v2)} new_items=0 osm_matches=0 wikidata_matches=0 verified_coordinates=0")
    print("categories=" + str(Counter(r["source_category"] for r in candidate_rows)))


if __name__ == "__main__":
    main()
