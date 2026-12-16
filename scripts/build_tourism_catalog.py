#!/usr/bin/env python3
"""Build a reviewable seed-based Vietnam tourism catalog (stdlib only)."""
from __future__ import annotations

import csv
import re
import unicodedata
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/tourism_catalog/github_places.csv"
STAGING = ROOT / "data/interim/tourism_catalog/candidate_review.csv"
ITEMS = ROOT / "data/processed/tourism_catalog/items.csv"
ITEM_SOURCES = ROOT / "data/processed/tourism_catalog/item_sources.csv"
REGISTRY = ROOT / "data/processed/tourism_catalog/source_registry.csv"
AUDIT_DATE = "2026-12-02"
SOURCE_ID = "SRC_GITHUB_VNTRAVEL_2026"
SOURCE_RECORD_URL = "https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/data/processed/places.csv"
DATASET_CARD_URL = "https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/DATASET.md"

PROVINCES = set("""An Giang|Bắc Ninh|Cao Bằng|Cà Mau|Cần Thơ|Gia Lai|Cà Mau|Huế|Hà Nội|Hà Tĩnh|Hưng Yên|Hải Phòng|Khánh Hòa|Lai Châu|Lào Cai|Lâm Đồng|Lạng Sơn|Nghệ An|Ninh Bình|Phú Thọ|Quảng Ngãi|Quảng Ninh|Quảng Trị|Sơn La|TP. Hồ Chí Minh|Thanh Hóa|Thái Nguyên|Tuyên Quang|Tây Ninh|Vĩnh Long|Điện Biên|Đà Nẵng|Đắk Lắk|Đồng Nai|Đồng Tháp""".split("|"))
REGION_MAP = {
    "Trung du và miền núi phía Bắc": "Bắc",
    "Đồng bằng sông Hồng": "Bắc",
    "Bắc Trung Bộ": "Trung",
    "Duyên hải Nam Trung Bộ và Tây Nguyên": "Trung",
    "Đông Nam Bộ": "Nam",
    "Đồng bằng sông Cửu Long": "Nam",
}
CATEGORIES = ["nature", "beach", "culture", "food", "adventure", "entertainment", "resort", "spiritual"]
QUOTAS = {
    "Bắc": {"nature": 10, "beach": 4, "culture": 8, "food": 4, "adventure": 5, "entertainment": 3, "resort": 3, "spiritual": 5},
    "Trung": {"nature": 7, "beach": 8, "culture": 8, "food": 4, "adventure": 4, "entertainment": 3, "resort": 4, "spiritual": 2},
    "Nam": {"nature": 8, "beach": 5, "culture": 5, "food": 6, "adventure": 3, "entertainment": 3, "resort": 4, "spiritual": 4},
}
EXCLUDED = {
    "60": "Audit seed ghi cảnh báo tên/địa danh cần kiểm chứng; loại khỏi catalog.",
    "98": "Audit seed ghi xung đột/candidate trùng liên quan Vườn cò Tân Long; loại để chờ xác minh.",
    "304": "Audit seed ghi xung đột/candidate trùng liên quan Vườn cò Tân Long; loại để chờ xác minh.",
    "290": "Mô tả ghi Quảng Bình nhưng tỉnh hiện hành ghi Hà Tĩnh; mâu thuẫn địa danh.",
    "145": "Trùng tên chính xác với ID 22; giữ ID 22 theo thứ tự nguồn.",
    "183": "Trùng tên chính xác với ID 108; giữ ID 108 theo thứ tự nguồn.",
    "214": "Trùng tên sau chuẩn hóa với ID 82; giữ ID 82 theo thứ tự nguồn.",
    "228": "Trùng tên chính xác với ID 132; giữ ID 132 theo thứ tự nguồn.",
    "240": "Trùng tên chính xác với ID 90; giữ ID 90 theo thứ tự nguồn.",
}
# Patterns require explicit words in the name/keywords/description. Broad terms
# such as "làng nghề", "công viên địa chất", and generic "hang động" are not
# used alone as evidence for food, entertainment, and adventure respectively.
RULES = {
    "nature": re.compile(r"vườn quốc gia|khu bảo tồn|rừng|thác|suối|hang động|động\s|núi\s|đỉnh\s|hồ\s|sông\s|đầm\s|vịnh\s|đảo\s|cao nguyên|ruộng bậc thang|cánh đồng|ghềnh|đèo\s|cồn\s", re.I),
    "beach": re.compile(r"bãi biển|bãi tắm|biển\s|bờ biển|bãi cát", re.I),
    "culture": re.compile(r"đền|chùa|miếu|nhà thờ|thánh địa|di tích|bảo tàng|lăng\s|thành cổ|cố đô|phố cổ|làng cổ|nhà cổ|đình\s|tháp chăm|văn miếu|cung đình|địa đạo|lịch sử|văn hóa", re.I),
    "food": re.compile(r"ẩm thực|món ăn|đặc sản|phố ẩm thực|bánh\s|mắm\s|cà phê|rượu\s|thực phẩm|thưởng thức ẩm thực", re.I),
    "adventure": re.compile(r"trekking|leo núi|zipline|chèo kayak|lặn biển|dù lượn|mạo hiểm|vượt thác|đạp xe địa hình|thám hiểm", re.I),
    "entertainment": re.compile(r"công viên giải trí|khu vui chơi|show diễn|sân khấu|trò chơi|giải trí|thủy cung|vườn thú", re.I),
    "resort": re.compile(r"khu nghỉ dưỡng|resort|suối nước nóng|tắm bùn|spa|nghỉ dưỡng|ngâm mình|trị liệu", re.I),
    "spiritual": re.compile(r"thiền viện|tượng phật|phật đài|trung tâm hành hương|thánh địa|đền thờ|chùa|nhà thờ|đền\s", re.I),
}
# Categories that legitimately overlap nature/culture are selected only when
# their explicit evidence is independently present. Evaluate these first so a
# generic nature word cannot mask a food/spiritual/adventure activity.
PRIORITY_CATEGORIES = ["spiritual", "food", "adventure", "entertainment", "resort", "beach", "culture", "nature"]


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def evidence_for(row: dict[str, str], category: str) -> tuple[int, str]:
    pattern = RULES[category]
    evidence = []
    score = 0
    for field, label, weight in ((row["name"], "name", 4), (row["keywords"], "keywords", 2), (row["description"], "description", 1)):
        match = pattern.search(field)
        if match:
            evidence.append(f"{label}:{match.group(0)}")
            score += weight
    return score, "; ".join(evidence)


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with RAW.open(encoding="utf-8-sig", newline="") as stream:
        source_rows = list(csv.DictReader(stream))
    for row in source_rows:
        row["region_bucket"] = REGION_MAP.get(row["region"], "")
        row["selected_category"] = ""
        row["category_evidence"] = ""
        row["category_score"] = "0"
        row["decision"] = "pending"
        row["decision_reason"] = ""
        row["duplicate_of_source_id"] = ""

    # Exclude flagged IDs and exact normalized duplicates first. Earlier source
    # record wins; duplicate resolution is visible in candidate_review.csv.
    first_by_name: dict[str, str] = {}
    for row in source_rows:
        if row["id"] in EXCLUDED:
            row["decision"] = "excluded"
            row["decision_reason"] = EXCLUDED[row["id"]]
            for other in source_rows:
                if other["id"] != row["id"] and norm(other["name"]) == norm(row["name"]) and other["id"] not in EXCLUDED:
                    row["duplicate_of_source_id"] = other["id"]
                    break
            continue
        key = norm(row["name"])
        if key in first_by_name:
            row["decision"] = "excluded"
            row["decision_reason"] = "Trùng tên sau chuẩn hóa; giữ bản ghi đầu tiên trong nguồn."
            row["duplicate_of_source_id"] = first_by_name[key]
        else:
            first_by_name[key] = row["id"]

    eligible = []
    for row in source_rows:
        if row["decision"] == "excluded":
            continue
        if row["province"] not in PROVINCES:
            row["decision"] = "needs_review"
            row["decision_reason"] = "Tên tỉnh không thuộc danh mục hiện hành đã khai báo trong script."
            continue
        matches = []
        for category in CATEGORIES:
            score, evidence = evidence_for(row, category)
            if score >= 3:
                matches.append((score, category, evidence))
        # Category rules with broad literal words need an explicit-context
        # gate to avoid false positives (e.g. church as "spiritual" was allowed,
        # but a plain marine bay must not become "adventure" due to caves).
        gated = []
        full_text = " ".join((row["name"], row["keywords"], row["description"]))
        for score, category, evidence in matches:
            if category == "adventure" and not re.search(r"trekking|leo núi|zipline|chèo kayak|lặn biển|dù lượn|mạo hiểm|vượt thác|đạp xe địa hình|thám hiểm", full_text, re.I):
                continue
            if category == "resort" and not re.search(r"khu nghỉ dưỡng|resort|suối nước nóng|tắm bùn|spa|nghỉ dưỡng|ngâm mình|trị liệu", full_text, re.I):
                continue
            if category == "food" and not re.search(r"ẩm thực|món ăn|đặc sản|phố ẩm thực|bánh\s|mắm\s|cà phê|rượu\s|thưởng thức ẩm thực", full_text, re.I):
                continue
            gated.append((score, category, evidence))
        matches = gated
        if not matches:
            row["decision"] = "not_selected"
            row["decision_reason"] = "Không có bằng chứng văn bản đủ rõ cho 8 nhãn mục tiêu."
            continue
        # If multiple labels match, choose the strongest; tie-break category
        # order is deterministic and source text remains available for review.
        score, category, evidence = sorted(matches, key=lambda x: (-x[0], PRIORITY_CATEGORIES.index(x[1])))[0]
        row["selected_category"] = category
        row["category_evidence"] = evidence
        row["category_score"] = str(score)
        row["decision"] = "eligible"
        row["decision_reason"] = "Nháp phân loại theo bằng chứng trong nội dung nguồn; cần người phụ trách xác nhận trước triển khai."
        eligible.append(row)

    # Fill geography/category quotas, retaining a shortfall where the source
    # lacks explicit category evidence rather than weakening the threshold.
    chosen = []
    chosen_ids = set()
    for region in ("Bắc", "Trung", "Nam"):
        for category in CATEGORIES:
            candidates = [r for r in eligible if r["region_bucket"] == region and r["selected_category"] == category]
            candidates.sort(key=lambda r: (-int(r["category_score"]), int(r["id"])))
            for row in candidates[: QUOTAS[region][category]]:
                chosen.append(row)
                chosen_ids.add(row["id"])
    for row in eligible:
        if row["id"] in chosen_ids:
            row["decision"] = "selected"
            row["decision_reason"] = "Đạt ngưỡng bằng chứng và được chọn trong quota vùng/nhãn; nhãn vẫn cần xác nhận của người phụ trách."
        else:
            row["decision"] = "not_selected"
            row["decision_reason"] = "Ứng viên vượt quota hoặc không thuộc vùng mục tiêu; không đưa vào catalog phiên bản này."

    staging_fields = list(source_rows[0].keys()) + ["source_id", "source_record_url", "license", "accessed_at"]
    staged = [{**r, "source_id": SOURCE_ID, "source_record_url": SOURCE_RECORD_URL, "license": "CC BY 4.0", "accessed_at": AUDIT_DATE} for r in source_rows]
    write_csv(STAGING, staging_fields, staged)

    item_rows = []
    source_rows_out = []
    for seq, row in enumerate(sorted(chosen, key=lambda r: (r["region_bucket"], CATEGORIES.index(r["selected_category"]), int(r["id"]))), 1):
        item_id = f"VN{seq:04d}"
        item_rows.append({
            "item_id": item_id,
            "name": row["name"],
            "category": row["selected_category"],
            "province": row["province"],
            "historical_province": row["old_province"],
            "admin_area_version": "VN-PROVINCE-2025-06-12",
            "region": row["region_bucket"],
            "description": row["description"],
            "tags": row["keywords"],
        "rating": "",
        "image_url": "",
            "latitude": "",
            "longitude": "",
            "address": "",
            "price_min": "",
            "price_max": "",
            "currency": "",
            "duration_min": "",
            "duration_max": "",
            "opening_hours": "",
            "best_season": "",
            "last_verified_at": AUDIT_DATE,
            "data_quality_status": "seed_unverified",
            "primary_source_id": SOURCE_ID,
            "source_record_id": row["id"],
        })
        source_rows_out.append({
            "item_id": item_id,
            "source_id": SOURCE_ID,
            "source_record_id": row["id"],
            "source_record_url": SOURCE_RECORD_URL,
            "dataset_card_url": DATASET_CARD_URL,
            "fields_supported": "name|province|historical_province|region|description|keywords",
            "license": "CC BY 4.0",
            "attribution": "Data: HongTin2104, Vietnam Travel Recommendation System, CC BY 4.0",
            "accessed_at": AUDIT_DATE,
            "last_verified_at": AUDIT_DATE,
            "verification_status": "source_checked_not_fact_verified",
            "category_evidence": row["category_evidence"],
            "category_review_status": "needs_human_confirmation",
        })
    item_fields = ["item_id", "name", "category", "province", "historical_province", "admin_area_version", "region", "description", "tags", "rating", "image_url", "latitude", "longitude", "address", "price_min", "price_max", "currency", "duration_min", "duration_max", "opening_hours", "best_season", "last_verified_at", "data_quality_status", "primary_source_id", "source_record_id"]
    write_csv(ITEMS, item_fields, item_rows)
    write_csv(ITEM_SOURCES, list(source_rows_out[0].keys()), source_rows_out)
    write_csv(REGISTRY, ["source_id", "source_name", "source_type", "source_url", "dataset_card_url", "source_commit", "license", "attribution", "access_method", "accessed_at", "fields_available", "usage_notes"], [{
        "source_id": SOURCE_ID,
        "source_name": "Vietnam Travel Recommendation System — places.csv",
        "source_type": "GitHub repository dataset",
        "source_url": SOURCE_RECORD_URL,
        "dataset_card_url": DATASET_CARD_URL,
        "source_commit": "fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c",
        "license": "CC BY 4.0 (dataset text; images excluded)",
        "attribution": "Data: HongTin2104, Vietnam Travel Recommendation System, CC BY 4.0",
        "access_method": "Pinned raw HTTP download; no images downloaded",
        "accessed_at": AUDIT_DATE,
        "fields_available": "id,name,province,old_province,region,description,rating,keywords,image_url",
        "usage_notes": "Rating excluded as non-comparable; image_url is blank in items.csv (raw pointer remains in staging only), no images were downloaded or distributed; no cost, duration, hours, address, or coordinates supplied. Audit date indicates source-row inspection only, not real-world verification.",
    }])
    print(f"source_rows={len(source_rows)} selected={len(item_rows)} staging={STAGING} items={ITEMS}")
    counts = Counter((r["region"], r["category"]) for r in item_rows)
    for region in ("Bắc", "Trung", "Nam"):
        got = sum(v for (reg, _), v in counts.items() if reg == region)
        target = sum(QUOTAS[region].values())
        print(f"{region}: {got}/{target}")
        for category in CATEGORIES:
            q = QUOTAS[region][category]
            c = counts[(region, category)]
            if c < q:
                print(f"  {category}: short {q-c} ({c}/{q})")


if __name__ == "__main__":
    main()
