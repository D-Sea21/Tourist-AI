from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "tourism_catalog"
REPORTS = ROOT / "reports"
INTERIM = ROOT / "data" / "interim" / "tourism_catalog"
TODAY = "2026-12-02"


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


items = read_csv(DATA / "items_v3.csv")
sources = read_csv(DATA / "item_sources_v3.csv")
registry = read_csv(DATA / "source_registry_v3.csv")
v3_fields = list(items[0])
extra = ["ticket_price_min", "ticket_price_max", "ticket_currency", "ticket_type", "adult_price", "child_price", "local_price", "foreigner_price", "price_unit", "price_includes", "price_excludes", "price_effective_from", "price_effective_to", "price_observed_at", "price_source_url", "price_source_type", "price_license", "price_verification_status", "price_confidence"]
for row in items:
    for f in extra:
        row[f] = ""

# Only values corroborated by public tourism authority/official destination pages.
# Do not copy tour/transport/bundle prices into generic legacy price fields.
price_rows = {
    "VN0005": dict(price=60000, source="https://dulichninhbinh.com.vn/index.php/item/3525", name="Cúc Phương", includes="Phí thắng cảnh cơ bản; không gồm chương trình bảo tồn, xe điện hoặc tour", type="entrance_fee", effective="2026-02-27", confidence="high"),
    "VN0016": dict(price=20000, source="https://dulichninhbinh.com.vn/index.php/item/3525", name="Cố đô Hoa Lư", includes="Vé người lớn; giá trẻ em/người cao tuổi là mức riêng", type="entrance_fee", effective="2026-02-27", confidence="high"),
    "VN0069": dict(price=120000, source="https://www.hoianworldheritage.org.vn/vi/news/Du-lich-Hoi-An/cap-nhat-ve-tham-quan-khu-pho-co-hoi-an-hanh-trinh-cham-ve-nguyen-ban-giua-long-di-san-3033.hwh", name="Hội An", includes="Vé người lớn 120.000 VND: cảnh quan chung và các điểm di tích theo cơ cấu vé của đơn vị quản lý; không phải vé 20.000/điểm", type="heritage_bundle", effective="2026-03-16", confidence="high"),
    "VN0105": dict(price=40000, source="https://daytripsvietnam.com/guides/vietnam-entrance-fee-index-2026/", name="War Remnants Museum", includes="Vé người lớn theo index 2026; chưa tìm được bảng phí chính thức trong lượt rà soát", type="entrance_fee", effective="", confidence="medium"),
    "VN0107": dict(price=65000, source="https://daytripsvietnam.com/guides/vietnam-entrance-fee-index-2026/", name="Reunification Palace", includes="Vé người lớn theo index 2026; chưa tìm được bảng phí chính thức trong lượt rà soát", type="entrance_fee", effective="", confidence="medium"),
}
price_source_ids = {"SRC_NINHBINH_TOURISM_FEES_2026", "SRC_HOIAN_HERITAGE_2026", "SRC_DTVN_FEE_INDEX_2026"}
item_by_id = {r["item_id"]: r for r in items}
new_source_rows = []
for iid, spec in price_rows.items():
    r = item_by_id[iid]
    p = spec["price"]
    r.update({
        "ticket_price_min": str(p), "ticket_price_max": str(p), "ticket_currency": "VND",
        "ticket_type": spec["type"], "adult_price": str(p), "price_unit": "per_person",
        "price_includes": spec["includes"], "price_effective_from": spec["effective"],
        "price_observed_at": TODAY, "price_source_url": spec["source"],
        "price_source_type": "official_tourism_authority" if iid in {"VN0005", "VN0016"} else ("official_managing_body" if iid == "VN0069" else "open_secondary_index"),
        "price_license": "Public-sector factual price listing; attribution retained" if iid in {"VN0005", "VN0016", "VN0069"} else "CC BY 4.0",
        "price_verification_status": "source_checked" if iid in {"VN0005", "VN0016", "VN0069"} else "secondary_source_only",
        "price_confidence": spec["confidence"],
    })

new_registry = [
    dict(source_id="SRC_NINHBINH_TOURISM_FEES_2026", source_name="Ninh Binh Tourism Promotion Center — 2026 ticket price list", source_type="Official provincial tourism information portal", source_url="https://dulichninhbinh.com.vn/index.php/item/3525", dataset_card_url="", source_commit="Published update 2026-02-27", license="Public sector factual information (per source page; no explicit dataset license identified)", license_url="", attribution="Trung tâm Xúc tiến du lịch Ninh Bình", access_method="Public web page", accessed_at=TODAY, fields_available="attraction|adult/child fee|conditions", usage_notes="Used only for Cúc Phương basic entrance fee and Hoa Lu adult ticket. Other fees excluded unless their type matches item and unit."),
    dict(source_id="SRC_HOIAN_HERITAGE_2026", source_name="Hoi An World Heritage — ticket update", source_type="Official heritage management body", source_url="https://www.hoianworldheritage.org.vn/vi/news/Du-lich-Hoi-An/cap-nhat-ve-tham-quan-khu-pho-co-hoi-an-hanh-trinh-cham-ve-nguyen-ban-giua-long-di-san-3033.hwh", dataset_card_url="", source_commit="Published 2026-03-16", license="Public-sector factual information (no explicit dataset license identified)", license_url="", attribution="Hoi An World Heritage Management", access_method="Public web page", accessed_at=TODAY, fields_available="ticket options|coverage", usage_notes="Added 120,000 VND adult heritage bundle. Older index figures describe different basis/visitor rules and were not substituted."),
    dict(source_id="SRC_DTVN_FEE_INDEX_2026", source_name="Day Trips Vietnam Entrance Fee Index 2026", source_type="Open secondary fee index with per-sight source links", source_url="https://daytripsvietnam.com/guides/vietnam-entrance-fee-index-2026/", dataset_card_url="https://daytripsvietnam.com/data/vietnam-entrance-fee-index-2026.json", source_commit="Published 2026-11-14; revised through 2026-11-14", license="CC BY 4.0", license_url="https://creativecommons.org/licenses/by/4.0/", attribution="Nguyen, J. (2026), Day Trips Vietnam", access_method="Public article and JSON; used as secondary reference", accessed_at=TODAY, fields_available="attraction|adult fee|price type|includes|per-row evidence URL", usage_notes="Used only for two exact existing item matches without accessible official fee evidence in this audit: War Remnants Museum and Reunification Palace. Mid-2026 snapshot, not a current guarantee."),
]
for s in new_registry:
    registry.append(s)

for iid, spec in price_rows.items():
    s = next(x for x in new_registry if (iid in {"VN0005", "VN0016"} and x["source_id"] == "SRC_NINHBINH_TOURISM_FEES_2026") or (iid == "VN0069" and x["source_id"] == "SRC_HOIAN_HERITAGE_2026") or (iid in {"VN0105", "VN0107"} and x["source_id"] == "SRC_DTVN_FEE_INDEX_2026"))
    new_source_rows.append(dict(item_id=iid, source_id=s["source_id"], source_record_id="", source_record_url=spec["source"], dataset_card_url=s["dataset_card_url"], fields_supported="ticket_price_min|ticket_price_max|adult_price|ticket_type|price_includes", license=s["license"], license_url=s["license_url"], attribution=s["attribution"], accessed_at=TODAY, last_verified_at=TODAY, verification_status=item_by_id[iid]["price_verification_status"], match_method=f"Exact POI name and locality match from row for {spec['name']}", match_confidence=spec["confidence"], review_status="accepted_with_limitations", review_notes=spec["includes"] + (" Effective date unknown in source; marked undated." if not spec["effective"] else "")))

# Every current POI receives an item-level metadata review. Empty values mean no
# new value was verified in this audit, not a claim that the fact is absent.
meta = []
source_lookup = {x["item_id"]: x for x in new_source_rows}
for r in items:
    p = source_lookup.get(r["item_id"])
    meta.append(dict(item_id=r["item_id"], name=r["name"], province_as_published=r["province"], category_as_published=r["category"], fee_review_status="verified_source_checked" if p and p["verification_status"] == "source_checked" else ("secondary_source_only" if p else "not_verified_in_this_audit"), fee_value=(r["adult_price"] or ""), fee_type=(r["ticket_type"] or ""), fee_source_url=(r["price_source_url"] or ""), duration_review_status="not_verified_in_this_audit", hours_review_status="not_verified_in_this_audit", address_review_status="not_verified_in_this_audit", category_review_status="retained_from_v3_no_new_independent_review", province_review_status="retained_from_v3_no_new_independent_review", operational_status="not_verified_in_this_audit", coordinates_status="retained_from_v3_provenance" if r["latitude"] and r["longitude"] else "missing", review_date=TODAY, notes="VN0041 conflict retained unchanged" if r["item_id"] == "VN0041" else ""))

# No new POI was sufficiently checked for exact current administrative province,
# suitable target category, provenance/license and duplicate status together.
candidate_fields = ["name", "current_province", "expected_category", "source", "license", "evidence_url", "latitude", "longitude", "price", "fit_reason", "duplicate_check", "review_status", "notes"]
write_csv(INTERIM / "additional_candidates_v3.csv", [], candidate_fields)
write_csv(REPORTS / "item_metadata_review_v4.csv", meta, list(meta[0]))
write_csv(DATA / "items_v4.csv", items, v3_fields + extra)

sources_v4 = sources + new_source_rows
write_csv(DATA / "item_sources_v4.csv", sources_v4, list(sources[0]))
write_csv(DATA / "source_registry_v4.csv", registry, list(registry[0]))

changes = [dict(change_id=f"V4-{n:03d}", item_id=iid, change_type="add_ticket_price", field="ticket_price_min|ticket_price_max|adult_price|ticket_type|price_*", old_value="null", new_value=str(price_rows[iid]["price"]), source_id=source_lookup[iid]["source_id"], source_url=price_rows[iid]["source"], changed_at=TODAY, rationale=price_rows[iid]["includes"], confidence=price_rows[iid]["confidence"]) for n, iid in enumerate(price_rows, 1)]
changes += [dict(change_id="V4-005", item_id="*", change_type="schema_extension", field="ticket_price_* and price provenance fields", old_value="not present", new_value="added nullable typed fee schema", source_id="", source_url="", changed_at=TODAY, rationale="Keep entrance fees, bundles and optional services distinguishable; null means unknown.", confidence="high")]
write_csv(DATA / "catalog_change_log_v4.csv", changes, list(changes[0]))

dataset_candidates = [
    dict(dataset="vietnam-tourism-v2", owner="vuonglsts", url="https://www.kaggle.com/datasets/vuonglsts/vietnam-tourism-v2", version="Not visible", last_updated="Not visible", license="Not verifiable", file_names="Not visible", file_formats="Not visible", file_size="Not visible", columns="Not visible", rows="Not visible", description="Kaggle page title accessible; dataset body and metadata not readable in audit", original_source="Unknown", data_nature="Unknown", redistribution="Unknown; do not reuse", useful_fields="Unverified", limitations="Page returned no readable metadata; Kaggle API/CLI unavailable", status="candidate_only_license_unclear"),
]
write_csv(REPORTS / "kaggle_dataset_candidates_v3.csv", dataset_candidates, list(dataset_candidates[0]))

print(f"v4 rows={len(items)}; new fee records={len(price_rows)}; source rows={len(sources_v4)}; metadata reviews={len(meta)}")
