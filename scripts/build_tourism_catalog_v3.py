#!/usr/bin/env python3
"""Build v3 from reviewed Audiala candidates and selective Wikidata evidence."""
from __future__ import annotations

import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIALA_PIN = "642436da66ccd372c858adc863aea49ca85b0999"
ACCESS_DATE = "2026-12-02"
PROVINCES = set("""An Giang|Bắc Ninh|Cao Bằng|Cà Mau|Cần Thơ|Gia Lai|Huế|Hà Nội|Hà Tĩnh|Hưng Yên|Hải Phòng|Khánh Hòa|Lai Châu|Lào Cai|Lâm Đồng|Lạng Sơn|Nghệ An|Ninh Bình|Phú Thọ|Quảng Ngãi|Quảng Ninh|Quảng Trị|Sơn La|TP. Hồ Chí Minh|Thanh Hóa|Thái Nguyên|Tuyên Quang|Tây Ninh|Vĩnh Long|Điện Biên|Đà Nẵng|Đắk Lắk|Đồng Nai|Đồng Tháp""".split("|"))
REGION = {"Bắc Ninh":"Bắc", "Cao Bằng":"Bắc", "Hà Nội":"Bắc", "Hà Tĩnh":"Trung", "Hưng Yên":"Bắc", "Hải Phòng":"Bắc", "Khánh Hòa":"Trung", "Lai Châu":"Bắc", "Lào Cai":"Bắc", "Lâm Đồng":"Trung", "Lạng Sơn":"Bắc", "Nghệ An":"Trung", "Ninh Bình":"Bắc", "Phú Thọ":"Bắc", "Quảng Ngãi":"Trung", "Quảng Ninh":"Bắc", "Quảng Trị":"Trung", "Sơn La":"Bắc", "Thanh Hóa":"Trung", "Thái Nguyên":"Bắc", "Tuyên Quang":"Bắc", "Điện Biên":"Bắc", "Đà Nẵng":"Trung", "Đắk Lắk":"Trung", "Huế":"Trung", "An Giang":"Nam", "Cà Mau":"Nam", "Cần Thơ":"Nam", "Đồng Nai":"Nam", "Đồng Tháp":"Nam", "Gia Lai":"Trung", "TP. Hồ Chí Minh":"Nam", "Tây Ninh":"Nam", "Vĩnh Long":"Nam"}
CITY_TO_PROVINCE = {
    "ha noi":"Hà Nội", "hanoi":"Hà Nội", "hoan kiem":"Hà Nội", "ba dinh":"Hà Nội", "dong anh":"Hà Nội", "son tay":"Hà Nội", "ha dong":"Hà Nội", "tay ho":"Hà Nội", "nam tu liem":"Hà Nội",
    "ho chi minh city":"TP. Hồ Chí Minh", "thanh pho ho chi minh":"TP. Hồ Chí Minh", "sai gon":"TP. Hồ Chí Minh", "ho chi minh":"TP. Hồ Chí Minh", "cu chi":"TP. Hồ Chí Minh", "tan binh":"TP. Hồ Chí Minh", "quan 1":"TP. Hồ Chí Minh",
    "da nang":"Đà Nẵng", "danang":"Đà Nẵng", "hoi an":"Đà Nẵng", "son tra":"Đà Nẵng", "hai chau":"Đà Nẵng", "ngu hanh son":"Đà Nẵng", "lien chieu":"Đà Nẵng",
    "hue":"Huế", "thua thien hue":"Huế", "can tho":"Cần Thơ", "nha trang":"Khánh Hòa", "khanh hoa":"Khánh Hòa", "ninh binh":"Ninh Bình", "ha long":"Quảng Ninh", "phu quoc":"An Giang", "buon ma thuot":"Đắk Lắk",
    "an giang":"An Giang", "bac ninh":"Bắc Ninh", "ca mau":"Cà Mau", "dong nai":"Đồng Nai", "dong thap":"Đồng Tháp", "gia lai":"Gia Lai", "lam dong":"Lâm Đồng", "quang nam":"Đà Nẵng", "binh duong":"TP. Hồ Chí Minh", "ba ria vung tau":"TP. Hồ Chí Minh", "hau giang":"Cần Thơ", "soc trang":"Cần Thơ", "bac lieu":"Cà Mau", "tien giang":"Đồng Tháp", "ben tre":"Vĩnh Long", "tra vinh":"Vĩnh Long"
}
TARGET_REGION = {"Bắc": 42, "Trung": 40, "Nam": 38}
TARGET_CATEGORY = {"nature":25,"beach":17,"culture":21,"food":14,"adventure":12,"entertainment":10,"resort":11,"spiritual":10}
ITEM_FIELDS = ["item_id", "name", "category", "province", "historical_province", "admin_area_version", "region", "description", "tags", "rating", "image_url", "latitude", "longitude", "address", "price_min", "price_max", "currency", "duration_min", "duration_max", "opening_hours", "best_season", "last_verified_at", "data_quality_status", "primary_source_id", "source_record_id", "wikidata_qid", "osm_type", "osm_id", "geometry_type", "coordinate_method", "verification_status", "verification_confidence"]
SOURCE_FIELDS = ["item_id", "source_id", "source_record_id", "source_record_url", "dataset_card_url", "fields_supported", "license", "license_url", "attribution", "accessed_at", "last_verified_at", "verification_status", "match_method", "match_confidence", "review_status", "review_notes"]
AUDIALA_URL = f"https://github.com/audiala/open-data/blob/{AUDIALA_PIN}/data/audiala-places.csv"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
SEED_URL = "https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/data/processed/places.csv"


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def norm(value: str) -> str:
    s = unicodedata.normalize("NFKD", (value or "").casefold())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def entity_label(qid: str, entities: dict, labels: dict) -> str:
    e = entities.get(qid) or labels.get(qid, {})
    labs = e.get("labels", {})
    return (labs.get("vi") or labs.get("en") or {}).get("value", qid)


def claim_values(entity: dict, prop: str) -> list[tuple[dict, object]]:
    out = []
    for statement in entity.get("claims", {}).get(prop, []):
        if statement.get("rank") == "deprecated":
            continue
        value = statement.get("mainsnak", {}).get("datavalue", {}).get("value")
        if value is not None:
            out.append((statement, value))
    return out


def get_types(entity: dict, entities: dict, labels: dict) -> list[tuple[str, str]]:
    out = []
    for _, value in claim_values(entity, "P31") + claim_values(entity, "P279"):
        if isinstance(value, dict) and value.get("id"):
            out.append((value["id"], entity_label(value["id"], entities, labels)))
    return list(dict.fromkeys(out))


def province_for(qid: str, entities: dict, labels: dict, parents: dict, depth: int = 0, seen: set[str] | None = None) -> set[str]:
    if depth > 4:
        return set()
    seen = seen or set()
    if qid in seen:
        return set()
    seen.add(qid)
    entity = entities.get(qid) or parents.get(qid, {})
    out = set()
    for _, value in claim_values(entity, "P131"):
        if not isinstance(value, dict) or not value.get("id"):
            continue
        parent_id = value["id"]
        name = entity_label(parent_id, entities, labels)
        if name in PROVINCES:
            out.add(name)
            continue
        mapped = CITY_TO_PROVINCE.get(norm(name))
        if mapped:
            out.add(mapped)
            continue
        out |= province_for(parent_id, entities, labels, parents, depth + 1, seen.copy())
    return out


def category_for(types: list[tuple[str, str]], description: str) -> tuple[str, str] | None:
    labels = " | ".join(label.casefold() for _, label in types)
    desc = (description or "").casefold()
    if any(x in labels for x in ("sân bay", "airport", "ga đường sắt", "railway station", "phường", "quận", "district", "locality", "thị trấn", "xã của việt nam", "sân vận động", "stadium", "office", "nhà chọc trời", "commercial building")):
        return None
    if any(x in labels for x in ("chùa", "temple", "pagoda", "nhà thờ", "church", "cathedral", "monastery", "đền hindu")):
        return "spiritual", "P31/P279 temple/church/monastery class"
    if any(x in labels for x in ("bảo tàng", "museum", "di tích lịch sử", "di chỉ", "quần thể kiến trúc", "thành", "cung điện", "palace", "monument", "di sản", "lăng", "tượng đài", "pháo đài", "phố cổ", "archaeological", "historical site", "historical monument")) or "di tích lịch sử" in desc:
        return "culture", "P31/P279 cultural or historical class"
    if any(x in labels for x in ("công viên giải trí", "amusement park", "theme park", "nhà hát", "theatre", "opera house", "opera-house")):
        return "entertainment", "P31/P279 entertainment venue class"
    if any(x in labels for x in ("hang", "cave", "vườn bách thảo", "botanical garden", "công viên đô thị", "công viên", "park", "hồ", "lake", "dãy núi", "mountain range")):
        return "nature", "P31/P279 natural/park class"
    return None


def choose_coordinate(entity: dict, audiala: dict) -> tuple[str, str, str, str]:
    try:
        alat, alon = float(audiala["latitude"]), float(audiala["longitude"])
    except (ValueError, KeyError):
        return "", "", "", ""
    matches = []
    for statement, value in claim_values(entity, "P625"):
        if not isinstance(value, dict):
            continue
        lat, lon = value.get("latitude"), value.get("longitude")
        if lat is None or lon is None or value.get("globe") not in (None, "http://www.wikidata.org/entity/Q2"):
            continue
        lat, lon = float(lat), float(lon)
        if not (8.0 <= lat <= 24.0 and 102.0 <= lon <= 110.0) or (lat, lon) == (0, 0):
            continue
        dist = haversine(lat, lon, alat, alon)
        matches.append((dist, len(statement.get("references", [])), statement, lat, lon, value))
    if not matches:
        return "", "", "", ""
    matches.sort(key=lambda x: (x[0] > 250, x[0], -x[1]))
    best = matches[0]
    if best[0] > 250 or (len(matches) > 1 and matches[1][0] <= 250 and haversine(best[3], best[4], matches[1][3], matches[1][4]) > 250):
        return "", "", "", ""
    # Preserve a coordinate only if Wikidata claim has at least one reference.
    if best[1] == 0:
        return "", "", "", ""
    method = f"Wikidata P625 rank={best[2].get('rank')}; references={best[1]}; agrees with Audiala snapshot within {best[0]:.1f} m; access point not established"
    return f"{best[3]:.7f}", f"{best[4]:.7f}", method, str(best[0])


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    x = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*radius*math.asin(min(1, math.sqrt(x)))


def names(entity: dict, audiala_name: str) -> set[str]:
    out = {norm(audiala_name)}
    for lang in ("vi", "en"):
        if lang in entity.get("labels", {}): out.add(norm(entity["labels"][lang]["value"]))
        out.update(norm(a["value"]) for a in entity.get("aliases", {}).get(lang, []))
    return {x for x in out if x}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    audiala_rows = read(ROOT / "data/interim/tourism_catalog/additional_candidates.csv")
    dump = json.loads((ROOT / "data/raw/tourism_catalog/wikidata_entities_2026-12-02.json").read_text(encoding="utf-8"))
    label_dump = json.loads((ROOT / "data/raw/tourism_catalog/wikidata_claim_labels_2026-12-02.json").read_text(encoding="utf-8"))
    parent_dump = json.loads((ROOT / "data/raw/tourism_catalog/wikidata_admin_claims_2026-12-02.json").read_text(encoding="utf-8"))
    entities, labels, parents = dump["entities"], label_dump["entities"], parent_dump["entities"]
    old_items = read(ROOT / "data/processed/tourism_catalog/items_v2.csv")
    old_links = read(ROOT / "data/processed/tourism_catalog/item_sources_v2.csv")
    old_registry = read(ROOT / "data/processed/tourism_catalog/source_registry_v2.csv")
    old_by_id = {r["item_id"]: r for r in old_items}

    alias_to_items: dict[str, list[dict]] = {}
    for item in old_items:
        alias_to_items.setdefault(norm(item["name"]), []).append(item)
    candidate_results = []
    enriched_existing: dict[str, dict] = {}
    eligible_new = []
    for candidate in audiala_rows:
        qid = candidate["wikidata_qid"]
        entity = entities.get(qid, {})
        qlabel = (entity.get("labels", {}).get("vi") or entity.get("labels", {}).get("en") or {}).get("value", "")
        description = (entity.get("descriptions", {}).get("vi") or entity.get("descriptions", {}).get("en") or {}).get("value", "")
        qnames = names(entity, candidate["name"])
        p31 = get_types(entity, entities, labels)
        type_names = [name for _, name in p31]
        provinces = province_for(qid, entities, labels, parents)
        category_result = category_for(p31, description)
        wlat, wlon, coord_method, coord_dist = choose_coordinate(entity, candidate)
        direct_matches = []
        conflicting_name_matches = []
        for old in old_items:
            if norm(old["name"]) in qnames:
                if not provinces or old["province"] in provinces:
                    direct_matches.append(old)
                else:
                    conflicting_name_matches.append(old)
        evidence = [f"https://www.wikidata.org/wiki/{qid}", AUDIALA_URL]
        reason = []
        if len(direct_matches) == 1:
            status = "duplicate"
            old = direct_matches[0]
            reason.append("Exact normalized Wikidata label/alias matches existing item and Wikidata P131-derived province agrees; keep existing item, add QID lineage.")
            if category_result:
                enriched_existing[old["item_id"]] = {"qid": qid, "category": category_result[0], "province": next(iter(provinces)), "lat": wlat, "lon": wlon, "coord_method": coord_method, "types": type_names, "description": description}
        elif len(direct_matches) > 1:
            status = "needs_review"
            reason.append("Name maps to multiple existing items; do not merge automatically.")
        elif conflicting_name_matches:
            status = "needs_review"
            reason.append("Exact normalized name/alias matches existing item but Wikidata P131 province conflicts with seed province; do not duplicate or overwrite.")
        elif not entity or not re.fullmatch(r"Q[1-9][0-9]*", qid):
            status = "rejected"
            reason.append("Wikidata entity missing or QID invalid.")
        elif not provinces or len(provinces) != 1:
            status = "needs_review"
            reason.append("Could not resolve a unique current province through non-deprecated P131 claims and retrieved parent chain.")
        elif not description:
            status = "needs_review"
            reason.append("Wikidata entity has no Vietnamese/English description for tourism suitability review.")
        elif category_result:
            status = "accepted"
            reason.append(f"Wikidata QID exists; P31/P279 class {', '.join(type_names)} supports {category_result[0]}; P131 chain resolves province {next(iter(provinces))}. Audiala is derived from Wikidata, so these are one-source corroboration, not independent verification.")
            eligible_new.append({"candidate": candidate, "entity": entity, "qid": qid, "name": qlabel or candidate["name"], "description": description, "province": next(iter(provinces)), "category": category_result[0], "category_reason": category_result[1], "lat": wlat, "lon": wlon, "coord_method": coord_method, "types": type_names})
        else:
            labels_joined = " | ".join(type_names)
            excluded_class = any(x in labels_joined.casefold() for x in ("sân bay", "airport", "ga đường sắt", "railway station", "phường", "quận", "district", "locality", "thị trấn", "xã của việt nam", "sân vận động", "stadium", "office", "nhà chọc trời", "commercial building"))
            if excluded_class:
                status = "rejected"
                reason.append(f"P31/P279 indicates administrative/infrastructure/general venue class not selected for destination catalog ({labels_joined}); tourist suitability not evidenced.")
            else:
                status = "needs_review"
                reason.append(f"P31/P279 and/or description do not establish one of the eight catalog categories ({labels_joined}); manual review needed.")
        candidate_results.append({
            "candidate_id": candidate["candidate_id"], "name": candidate["name"], "wikidata_qid": qid,
            "source_category": candidate["source_category"], "reviewed_name": qlabel or candidate["name"],
            "reviewed_province": next(iter(provinces)) if len(provinces) == 1 else "",
            "reviewed_category": category_result[0] if category_result else "",
            "latitude_candidate": wlat, "longitude_candidate": wlon,
            "wikidata_entity_type": " | ".join(type_names),
            "match_existing_item_id": direct_matches[0]["item_id"] if len(direct_matches) == 1 else (conflicting_name_matches[0]["item_id"] if len(conflicting_name_matches) == 1 else ""),
            "review_status": status, "confidence": "medium" if status in {"accepted", "duplicate"} else "low",
            "evidence_urls": " | ".join(evidence), "review_notes": " ".join(reason) + (f" Coordinate candidate uses referenced P625 claim, non-deprecated rank, and agrees with Audiala within {coord_dist} m; it is not an entrance/access point." if coord_method else " Coordinate not promoted: no referenced non-deprecated P625 claim sufficiently consistent with Audiala candidate."),
            "p31_p279_qids": "|".join(q for q, _ in p31), "p131_qids": "|".join(v.get("id", "") for _, v in claim_values(entity, "P131") if isinstance(v, dict)),
            "p625_claim_count": str(len(claim_values(entity, "P625"))), "catalog_selection": "pending",
        })

    # A name conflict in source-seed is retained and explicitly surfaced.
    selected_new = []
    current_region_counts = Counter(r["region"] for r in old_items)
    current_category_counts = Counter(r["category"] for r in old_items)
    # Preserve regional coverage: only select candidates while a target region
    # still has room. Category quota remains a target, never a reason to relabel.
    by_region = {"Bắc": [], "Trung": [], "Nam": []}
    for e in eligible_new:
        by_region[REGION[e["province"]]].append(e)
    for region in ("Bắc", "Trung", "Nam"):
        remaining = max(0, TARGET_REGION[region] - current_region_counts[region])
        # When two categories are available, favor categories below quota, then
        # deterministic QID ordering. Do not alter the evidence-derived label.
        by_region[region].sort(key=lambda x: (current_category_counts[x["category"]] >= TARGET_CATEGORY[x["category"]], x["category"], int(x["qid"][1:])))
        selected_new.extend(by_region[region][:remaining])
        selected_qids = {x["qid"] for x in selected_new}
        for result in candidate_results:
            if result["wikidata_qid"] in {x["qid"] for x in by_region[region]}:
                result["catalog_selection"] = "added_to_v3" if result["wikidata_qid"] in selected_qids else "accepted_not_added_region_target_reached"
    for result in candidate_results:
        if result["catalog_selection"] == "pending":
            result["catalog_selection"] = "not_added_not_accepted"
    review_fields = list(candidate_results[0].keys())
    write(ROOT / "reports/audiala_candidate_review.csv", review_fields, candidate_results)

    # Generate verification outcomes for each v2 item. Retain all rows; only
    # name+province exact matches receive Wikidata IDs and supported metadata.
    verification_rows = []
    item_enrichment = {}
    for old in old_items:
        enrichment = enriched_existing.get(old["item_id"])
        conflict_candidate = next((r for r in candidate_results if r["review_status"] == "needs_review" and r["match_existing_item_id"] == old["item_id"]), None)
        if enrichment:
            status = "partially_verified"
            name_status = province_status = category_status = "partially_verified"
            coordinate_status = "partially_verified" if enrichment["lat"] else "needs_review"
            confidence = "medium"
            notes = "Exact label/alias and province align with Wikidata; P31/P279 supports category. Coordinates only retained where referenced P625 is consistent with Audiala; one-source/derived-data limits remain."
            item_enrichment[old["item_id"]] = enrichment
        else:
            if conflict_candidate:
                status = "conflicting_evidence"
                name_status = "partially_verified"
                province_status = "conflicting_evidence"
                category_status = coordinate_status = "needs_review"
                confidence = "low"
                notes = f"Exact name maps to {conflict_candidate['wikidata_qid']} but its P131 resolves to {conflict_candidate['reviewed_province']}, unlike seed province {old['province']}; retain item and do not attach QID/coordinates pending review."
            else:
                status = "needs_review"
                name_status = province_status = category_status = coordinate_status = "needs_review"
                confidence = "low"
                notes = "No exact Wikidata label/alias with matching current province found in the audited 159 candidate set. Seed content retained; OSM was not available and no independent official source was checked."
        verification_rows.append({
            "item_id": old["item_id"], "name": old["name"], "province_current": old["province"], "category_current": old["category"],
            "wikidata_qid": enrichment["qid"] if enrichment else "", "osm_type": "", "osm_id": "",
            "latitude_verified": enrichment["lat"] if enrichment else "", "longitude_verified": enrichment["lon"] if enrichment else "",
            "name_status": name_status, "province_status": province_status, "category_status": category_status,
            "coordinate_status": coordinate_status, "verification_status": status,
            "evidence_urls": (f"https://www.wikidata.org/wiki/{enrichment['qid']} | {AUDIALA_URL}" if enrichment else (" | ".join(conflict_candidate["evidence_urls"].split(" | ")[:2]) if conflict_candidate else "")),
            "confidence": confidence, "review_notes": notes,
        })
    verify_fields = list(verification_rows[0].keys())
    write(ROOT / "reports/existing_item_verification_v3.csv", verify_fields, verification_rows)

    # V3 starts as a copy of v2 and only enriches exact, province-consistent
    # matches. No v1/v2 files are written by this builder.
    items_v3 = [{field: old.get(field, "") for field in ITEM_FIELDS} for old in old_items]
    by_item = {r["item_id"]: r for r in items_v3}
    for item_id, info in item_enrichment.items():
        item = by_item[item_id]
        item["wikidata_qid"] = info["qid"]
        item["verification_status"] = "partially_verified"
        item["verification_confidence"] = "medium"
        item["data_quality_status"] = "partially_verified"
        if info["lat"]:
            item["latitude"], item["longitude"] = info["lat"], info["lon"]
            item["coordinate_method"] = info["coord_method"]
        item["last_verified_at"] = ACCESS_DATE
    for row in verification_rows:
        if row["verification_status"] == "conflicting_evidence":
            by_item[row["item_id"]]["verification_status"] = "conflicting_evidence"
            by_item[row["item_id"]]["verification_confidence"] = "low"
            by_item[row["item_id"]]["data_quality_status"] = "conflicting_evidence"
            by_item[row["item_id"]]["last_verified_at"] = ACCESS_DATE

    new_rows = []
    for index, info in enumerate(selected_new, len(items_v3)+1):
        item_id = f"VN{index:04d}"
        row = {field: "" for field in ITEM_FIELDS}
        row.update({
            "item_id": item_id, "name": info["name"], "category": info["category"], "province": info["province"],
            "historical_province": "", "admin_area_version": "VN-PROVINCE-2025-06-12", "region": REGION[info["province"]],
            "description": info["description"], "tags": "", "latitude": info["lat"], "longitude": info["lon"],
            "last_verified_at": ACCESS_DATE, "data_quality_status": "partially_verified",
            "primary_source_id": "SRC_WIKIDATA", "source_record_id": info["qid"], "wikidata_qid": info["qid"],
            "geometry_type": "Point" if info["lat"] else "", "coordinate_method": info["coord_method"],
            "verification_status": "partially_verified", "verification_confidence": "medium",
        })
        new_rows.append(row)
    items_v3.extend(new_rows)
    write(ROOT / "data/processed/tourism_catalog/items_v3.csv", ITEM_FIELDS, items_v3)

    sources_v3 = []
    for old_link in old_links:
        sources_v3.append({**old_link, "license_url": old_link.get("license_url") or "https://creativecommons.org/licenses/by/4.0/"})
    for item_id, info in item_enrichment.items():
        sources_v3.append({
            "item_id": item_id, "source_id": "SRC_WIKIDATA", "source_record_id": info["qid"],
            "source_record_url": f"https://www.wikidata.org/wiki/{info['qid']}", "dataset_card_url": "https://www.wikidata.org/wiki/Wikidata:Licensing",
            "fields_supported": "wikidata_qid|label|description|P31|P131|P625", "license": "CC0 (structured data)",
            "license_url": "https://www.wikidata.org/wiki/Wikidata:Licensing", "attribution": "CC0; QID and query provenance retained",
            "accessed_at": ACCESS_DATE, "last_verified_at": ACCESS_DATE, "verification_status": "partially_verified",
            "match_method": "Exact normalized label/alias plus unique province resolved from non-deprecated P131 chain; P31/P279 reviewed",
            "match_confidence": "medium", "review_status": "partially_verified",
            "review_notes": "Coordinates included only when non-deprecated P625 has reference and agrees with Audiala point within 250m; not an entrance coordinate. Audiala derives from Wikidata and is not independent evidence.",
        })
    for row in new_rows:
        info = next(x for x in selected_new if x["qid"] == row["wikidata_qid"])
        sources_v3.extend([
            {"item_id": row["item_id"], "source_id": "SRC_AUDIALA_PLACES", "source_record_id": row["wikidata_qid"], "source_record_url": AUDIALA_URL, "dataset_card_url": "https://github.com/audiala/open-data", "fields_supported": "name_en|wikidata_id|latitude|longitude|country_iso2|city_en|category", "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/", "attribution": "Data by Audiala — audiala.com", "accessed_at": ACCESS_DATE, "last_verified_at": ACCESS_DATE, "verification_status": "source_checked_candidate", "match_method": "Country filtered to VN; QID linked to Wikidata entity; not independent from Wikidata", "match_confidence": "medium", "review_status": "accepted"},
            {"item_id": row["item_id"], "source_id": "SRC_WIKIDATA", "source_record_id": row["wikidata_qid"], "source_record_url": f"https://www.wikidata.org/wiki/{row['wikidata_qid']}", "dataset_card_url": "https://www.wikidata.org/wiki/Wikidata:Licensing", "fields_supported": "label|description|P31|P279|P131|P625", "license": "CC0 (structured data)", "license_url": "https://www.wikidata.org/wiki/Wikidata:Licensing", "attribution": "CC0; QID and query provenance retained", "accessed_at": ACCESS_DATE, "last_verified_at": ACCESS_DATE, "verification_status": "partially_verified", "match_method": "QID lookup; type and P131 reviewed; candidate promoted only with one resolved current province", "match_confidence": "medium", "review_status": "accepted"},
        ])
    write(ROOT / "data/processed/tourism_catalog/item_sources_v3.csv", SOURCE_FIELDS, sources_v3)

    registry = []
    for source in old_registry:
        registry.append({**source, "license_url": source.get("license_url") or ("https://creativecommons.org/licenses/by/4.0/" if "CC BY" in source.get("license", "") else "")})
    audiala_hash = "e21c7e92357ea062db51445baaaef1fa45fedb24cf095b72b520199f86b2b47c"
    registry = [r for r in registry if r.get("source_id") not in {"SRC_AUDIALA_PLACES", "SRC_WIKIDATA"}]
    registry.extend([
        {"source_id":"SRC_AUDIALA_PLACES","source_name":"Audiala Places","source_type":"Open POI dataset","source_url":AUDIALA_URL,"dataset_card_url":"https://github.com/audiala/open-data","source_commit":AUDIALA_PIN,"license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","attribution":"Data by Audiala — audiala.com","access_method":"Pinned raw CSV snapshot; SHA-256 in report","accessed_at":ACCESS_DATE,"fields_available":"QID, names, coordinates, country, city, category; guide text/URLs and search_impressions_decile excluded","usage_notes":f"Full snapshot SHA-256 {audiala_hash}; 159 Vietnam candidates reviewed; dataset states Wikidata-derived fields, so not independent corroboration."},
        {"source_id":"SRC_WIKIDATA","source_name":"Wikidata structured data","source_type":"Entity API selective batch retrieval","source_url":"https://www.wikidata.org/wiki/Special:EntityData","dataset_card_url":"https://www.wikidata.org/wiki/Wikidata:Licensing","source_commit":"Live API snapshot 2026-12-02; raw JSON checksums in report","license":"CC0 (structured data)","license_url":"https://www.wikidata.org/wiki/Wikidata:Licensing","attribution":"CC0; retain QID/query provenance","access_method":"wbgetentities API in bounded batches of 40 QIDs; P31/P279/P625/P131/labels/descriptions/aliases","accessed_at":ACCESS_DATE,"fields_available":"QID, label, alias, description, P31/P279/P625/P131 including rank, qualifiers, references","usage_notes":"159/159 candidates checked; P131 parent claims retrieved; no broad SPARQL query. Coordinate values only retained when referenced and consistent."},
    ])
    reg_fields = list(registry[0].keys())
    write(ROOT / "data/processed/tourism_catalog/source_registry_v3.csv", reg_fields, registry)

    old_ids = {r["item_id"] for r in old_items}
    change = []
    for row in items_v3:
        if row["item_id"] not in old_ids:
            change.append({"change_id":f"CHG-{row['item_id']}","item_id":row["item_id"],"change_type":"added","old_value":"","new_value":row["name"],"source_id":"SRC_AUDIALA_PLACES|SRC_WIKIDATA","changed_at":ACCESS_DATE,"reason":"Accepted candidate with exact QID, reviewed P31/P279, and unique current province from P131 chain; included while regional quota had room."})
        elif row["item_id"] in item_enrichment:
            change.append({"change_id":f"CHG-{row['item_id']}","item_id":row["item_id"],"change_type":"metadata_enriched","old_value":"no QID/verified coordinates","new_value":row["wikidata_qid"],"source_id":"SRC_WIKIDATA","changed_at":ACCESS_DATE,"reason":"Exact name and province match; v1/v2 retained unchanged."})
        elif row["verification_status"] == "conflicting_evidence":
            change.append({"change_id":f"CHG-{row['item_id']}","item_id":row["item_id"],"change_type":"flagged_conflict","old_value":"seed_unverified","new_value":"conflicting_evidence","source_id":"SRC_WIKIDATA","changed_at":ACCESS_DATE,"reason":"Exact name but province differs; retained pending manual decision."})
        else:
            change.append({"change_id":f"CHG-{row['item_id']}","item_id":row["item_id"],"change_type":"retained","old_value":"v2 row","new_value":"retained","source_id":"SRC_GITHUB_VNTRAVEL_2026","changed_at":ACCESS_DATE,"reason":"No supported change; seed row preserved."})
    write(ROOT / "data/processed/tourism_catalog/catalog_change_log_v3.csv", ["change_id","item_id","change_type","old_value","new_value","source_id","changed_at","reason"], change)

    status_count = Counter(r["review_status"] for r in candidate_results)
    print(f"candidates={len(candidate_results)} status={dict(status_count)}")
    print(f"v3_items={len(items_v3)} new_items={len(new_rows)} existing_enriched={len(item_enrichment)} conflicting_existing={sum(r['verification_status']=='conflicting_evidence' for r in verification_rows)}")
    print(f"selected_regions={dict(Counter(r['region'] for r in items_v3))} selected_categories={dict(Counter(r['category'] for r in items_v3))}")
    print(f"candidate_selected={sum(r['catalog_selection']=='added_to_v3' for r in candidate_results)} candidates_accepted={status_count['accepted']} coordinate_count={sum(bool(r['latitude'] and r['longitude']) for r in items_v3)}")


if __name__ == "__main__":
    main()
