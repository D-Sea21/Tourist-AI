# Báo cáo catalog du lịch Việt Nam — Task 04.2

**Ngày rà soát:** 2026-12-02 (Asia/Bangkok)  
**Catalog phát hành:** `data/processed/tourism_catalog/items_v3.csv`  
**Trạng thái tổng thể:** 116 items, 40 item mới; còn thiếu 4 so với mục tiêu 120. v1 và v2 không bị ghi đè.

## 1. Tổng quan phiên bản

| Phiên bản | Items | Thay đổi |
|---|---:|---|
| v1 `items.csv` | 76 | Seed Task 04 |
| v2 `items_v2.csv` | 76 | Bản versioned Task 04.1, giữ nguyên item |
| v3 `items_v3.csv` | **116** | Giữ 76 dòng cũ, enrich 5 item có match QID + province rõ, gắn 1 item xung đột, thêm 40 candidate |

Trong v3, có 27 tọa độ với provenance Wikidata P625 có reference và nhất quán trong 250 m với điểm Audiala. Đây là **partial verification**, không phải tọa độ cổng vào và không được coi là đối chứng độc lập vì Audiala công bố một số trường dẫn xuất từ Wikidata. Tọa độ được xác minh độc lập bằng OSM/nguồn chính thức: **0**.

## 2. Review 159 Audiala candidates

`reports/audiala_candidate_review.csv` có một dòng cho từng candidate, kèm label/alias, P31/P279, P131 chain, P625, category, trạng thái, QID, match hiện có, evidence URL, lý do và selection state.

| Trạng thái review | Số lượng | Xử lý |
|---|---:|---|
| `accepted` | 60 | Đủ bằng chứng entity/type/province để coi là candidate phù hợp; 40 được chọn vào v3 theo quota vùng còn chỗ, 20 candidate Bắc không thêm vì quota Bắc đạt 42. “Accepted” không đồng nghĩa verified độc lập. |
| `duplicate` | 5 | Exact normalized label/alias + province cùng khớp và có QID; không tạo dòng lặp, enrich dòng cũ. |
| `needs_review` | 61 | Thiếu province/type/category duy nhất, loại có thể có giá trị du lịch nhưng chưa đủ bằng chứng (ví dụ market/bridge/square), hoặc có xung đột tên/tỉnh; không thêm. |
| `rejected` | 33 | Entity type cho thấy phường/quận/locality, sân bay, sân vận động hoặc office/skyscraper không phù hợp với catalog điểm tham quan; không thêm. |

Ngoài 5 duplicate, có candidate `National Museum of Vietnamese History` khớp exact alias với item `VN0041` nhưng Wikidata P131 dẫn Hà Nội, còn seed item ghi TP. Hồ Chí Minh. Candidate được để `needs_review`; item cũ giữ nguyên và được gắn `conflicting_evidence`. Không gộp, đổi tỉnh hay thay item tự động.

Audiala snapshot có 33,289 dòng, 33 cột; 159 dòng `country_iso2=VN`. QID hợp dạng và duy nhất 159/159; tên và `city_en` không rỗng 159/159. Tọa độ nằm trong range số học 159/159, nhưng một candidate có `(0,0)` nên bị bỏ tọa độ. Có nhiều locality, phường, sân vận động, sân bay và building; không coi `city_en` là province. 60 candidate được chọn bởi Wikidata entity type và địa giới, chủ yếu culture/spiritual. Không dùng guide prose, guide URLs, PageRank, sitelinks hay `search_impressions_decile`.

Audiala CSV tại commit `642436da66ccd372c858adc863aea49ca85b0999` được kiểm tra khớp snapshot: SHA-256 `e21c7e92357ea062db51445baaaef1fa45fedb24cf095b72b520199f86b2b47c`, 40,673,872 bytes. Attribution theo README: `Data by Audiala — audiala.com`, license CC BY 4.0.

## 3. Review 76 item cũ

`reports/existing_item_verification_v3.csv` rà đủ 76 dòng:

- `partially_verified`: 5 items có exact normalized Wikidata label/alias và province phù hợp; giữ QID và category type evidence. Trong số này, 3 item có tọa độ P625 được reference và agreement check nên được lưu kèm coordinate provenance.
- `conflicting_evidence`: 1 item (`VN0041`, Bảo tàng lịch sử Việt Nam), do tên khớp nhưng province seed mâu thuẫn với P131 của Wikidata.
- `needs_review`: 70 items. Không tìm exact label/alias + province phù hợp trong nhóm 159 QID đã audit; OSM chưa chạy và không có nguồn chính thức khác được kiểm tra theo từng item.
- `verified`: 0; `rejected`: 0. Không xóa item nào.

Năm QID được liên kết: `Q192721` (Củ Chi), `Q5965459` (Phố cổ Hội An), `Q7818621` (Lăng Khải Định), `Q7481070` (Lăng Minh Mạng), `Q975568` (Chùa Thiên Mụ). Các tọa độ không có reference hoặc không đủ điều kiện consistency check vẫn để null.

## 4. Wikidata

Kiểm tra `wbgetentities` có chọn lọc cho 159/159 QID, chia 4 batch tối đa 40; không gặp rate limit/timeout. Lấy labels, descriptions, aliases, claims; rà P31/P279, P625, P131 cùng rank, qualifiers và references. Lấy thêm label/claim của 130 entity được tham chiếu bởi P31/P279/P131 và truy xuất 40 parent entities cho chuỗi P131. Province được giải từ P131/parent claims; các tên city/địa giới cũ không phải tên một trong 34 tỉnh hiện hành chỉ được ánh xạ qua bảng alias tường minh trong script, không dùng trực tiếp `city_en` làm province. Snapshot và checksum nằm dưới `data/raw/tourism_catalog/` và `wikidata_query_manifest_2026-12-02.json`.

Kết quả match trực tiếp tới item cũ: 5 exact match tỉnh khớp; 1 exact tên có tỉnh mâu thuẫn; không có match tên gần đúng nào được chấp nhận. Chỉ 5 item cũ có QID được thêm vào v3. Không có OSM match. Wikidata claims là chứng cứ nguồn, không phải xác minh độc lập tuyệt đối.

## 5. OpenStreetMap và môi trường Windows

Đã kiểm tra Windows 10 x64, Python 3.10.11 trong `.venv`, dung lượng C còn khoảng 72 GB. `osmium`, Conda, GDAL/OGR và QGIS không có trong PATH/môi trường; WSL không có distro. Trang Osmium liệt kê Conda-forge `win-64`, nhưng máy không có Conda. GitHub release chính thức v1.19.0 hiện không có binary assets; `winget search osmium` không có package. Vì task yêu cầu không tự đổi cấu hình hệ thống và không cài nhiều gói, không cài tool, không tải PBF. PBF 319 MB không tải; checksum PBF không áp dụng.

Vì thế OSM matching = 0, OSM ID/type/tags = null, không có representative-point method. Bước tiếp theo nếu cần OSM: cài Conda/Miniforge cục bộ hoặc có binary Windows portable đã kiểm chứng, chạy `osmium`, rồi mới tải một snapshot Geofabrik có ngày cố định. Giữ attribution © OpenStreetMap contributors, ODbL URL và đánh giá share-alike trước khi phát hành derived database.

## 6. Catalog v3: vùng, category, missing

### Vùng

| Vùng | Items | Mục tiêu | Thiếu |
|---|---:|---:|---:|
| Bắc | 42 | 42 | 0 |
| Trung | 36 | 40 | 4 |
| Nam | 38 | 38 | 0 |
| **Tổng** | **116** | **120** | **4** |

### Category chính

| Category | Items v3 | Mục tiêu |
|---|---:|---:|
| Nature | 29 | 25 |
| Beach | 15 | 17 |
| Culture | 46 | 21 |
| Food | 1 | 14 |
| Adventure | 0 | 12 |
| Entertainment | 9 | 10 |
| Resort | 0 | 11 |
| Spiritual | 16 | 10 |

Đây là primary category suy ra từ P31/P279 cho item mới và category seed giữ nguyên cho item cũ; các category chưa được chuyên gia du lịch xác nhận. Nguồn Audiala hiện tại không giải quyết tốt food/adventure/resort và còn tập trung địa lý ở Hà Nội/TP.HCM; không đổi nhãn để khớp quota.

### Missing fields

| Trường | Missing trong 116 | Ghi chú |
|---|---:|---|
| Latitude / longitude | 89 | 27 có tọa độ kèm provenance, partial verification. |
| Address | 116 | Không có nguồn đủ điều kiện. |
| Price min/max | 116 / 116 | Không có nguồn operator được kiểm tra. |
| Duration min/max | 116 / 116 | Không suy ra từ category. |
| Opening hours | 116 | Chưa xác minh từ operator. |
| Best season | 116 | Không suy diễn. |
| Rating | 116 | Không sử dụng rating seed chưa xác minh. |
| Image URL | 116 | Không nhập/tải ảnh bên thứ ba. |
| Tags | 40 | Audiala/Wikidata type không tự chuyển thành tags. |

Null ở giá, thời lượng, giờ, địa chỉ, mùa và tọa độ chưa xác minh là missing allowed; không có giá trị 0 giả.

## 7. License và attribution

License được giữ riêng ở `source_registry_v3.csv` và từng dòng `item_sources_v3.csv`:

- Seed HongTin2104: CC BY 4.0, attribution HongTin2104.
- Audiala: CC BY 4.0, `Data by Audiala — audiala.com`.
- Wikidata structured data: CC0; giữ QID và API snapshot provenance.
- OSM: ODbL 1.0 registry candidate only; không có dữ liệu OSM được nhập.
- Kho Văn hóa số: per-record rights, không có dữ liệu được nhập.

Không tuyên bố toàn catalog có một license duy nhất. Không phân phối nội dung guide hay ảnh.

## 8. Validator và artifact

`scripts/validate_tourism_catalog_v3.py` đã chạy và **PASS**. Không có ID/source/license lỗi, tên trùng chưa xử lý, QID malformed, tọa độ ngoài bbox/rỗng một phía, tọa độ thiếu provenance, rating chưa xác minh, ảnh ngoài hoặc missing giả. Validator báo **warning** cho Trung thiếu 4 (36/40) và tổng catalog thiếu 4 (116/120); warning không làm fail.

Tệp được tạo trong Task 04.2:

- `reports/audiala_candidate_review.csv`
- `reports/existing_item_verification_v3.csv`
- `data/processed/tourism_catalog/items_v3.csv`
- `data/processed/tourism_catalog/item_sources_v3.csv`
- `data/processed/tourism_catalog/source_registry_v3.csv`
- `data/processed/tourism_catalog/catalog_change_log_v3.csv`
- `data/raw/tourism_catalog/wikidata_entities_2026-12-02.json`
- `data/raw/tourism_catalog/wikidata_claim_labels_2026-12-02.json`
- `data/raw/tourism_catalog/wikidata_admin_claims_2026-12-02.json`
- `data/raw/tourism_catalog/wikidata_query_manifest_2026-12-02.json`
- `scripts/build_tourism_catalog_v3.py`
- `scripts/validate_tourism_catalog_v3.py`
- `docs/final_catalog_report.md`

## 9. Giới hạn và quyết định cần người thực hiện

1. Cần quyết định cài Conda/Miniforge cục bộ hoặc cung cấp binary Osmium Windows để hoàn tất OSM. Hiện chưa có PBF hoặc OSM matches.
2. Cần review mâu thuẫn tỉnh của `VN0041` (Bảo tàng lịch sử Việt Nam) trước khi sửa/tách record.
3. Cần review thủ công category và hiện trạng của 70 item cũ; 40 item mới cũng chỉ ở mức partially verified.
4. Cần thêm nguồn có license rõ cho food, adventure và resort, đặc biệt miền Trung còn thiếu 4 mục theo target vùng và miền Nam chưa có candidate mới ở lần audit này.
5. Cần xác minh giá, giờ mở cửa, thời lượng, địa chỉ và trạng thái hiện hành từ đơn vị quản lý nếu muốn dùng các thuộc tính đó.

## Nguồn tham khảo

- [Audiala Places repository](https://github.com/audiala/open-data/tree/642436da66ccd372c858adc863aea49ca85b0999), [license CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [Wikidata Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing), [Entity API](https://www.wikidata.org/wiki/Special:EntityData)
- [Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html), [OSM copyright/license](https://www.openstreetmap.org/copyright), [Osmium Tool](https://osmcode.org/osmium-tool/)
- [Seed dataset card](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/DATASET.md)
- [Nghị quyết 202/2025/QH15 về sắp xếp đơn vị hành chính cấp tỉnh](https://cms.baochinhphu.vn/nghi-quyet-cua-quoc-hoi-ve-sap-xep-don-vi-hanh-chinh-cap-tinh-102250612191145158.htm)
