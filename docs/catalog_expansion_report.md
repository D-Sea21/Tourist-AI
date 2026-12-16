# Báo cáo mở rộng catalog — Task 04.1

**Ngày audit:** 2026-12-02  
**Kết quả thực tế:** v2 giữ nguyên **76 items**, thêm **0 item mới**. Mục tiêu 120 không đạt; không tạo dữ liệu giả. Catalog v1 (`items.csv`, `item_sources.csv`, `source_registry.csv`) không bị ghi đè. Các trường cũ trong v1 được đối chiếu nguyên giá trị khi sinh v2.

## 1. Tổng quan

Task 04.1 đánh giá OSM/Geofabrik, Wikidata, Audiala Places, Kho dữ liệu Văn hóa số Quốc gia và các nguồn khác; tạo pool candidate Audiala có provenance; tạo catalog v2 song song; giữ missing values; và kiểm tra lại item cũ. Không tải ảnh, không scrape website điểm tham quan, không tải OSM PBF, không dùng `search_impressions_decile`.

## 2. Nguồn đã khảo sát và quyết định

| Nguồn | License/attribution | Dataset/định dạng và bản ghi VN | Quyết định và lưu ý |
|---|---|---:|---|
| GitHub seed HongTin2104, commit `fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c` | CC BY 4.0 theo dataset card; attribution HongTin2104 | CSV 315 rows, đang là cơ sở 76 item | `accepted`, chỉ giữ nguyên thông tin Task 04. |
| OSM qua Geofabrik Vietnam | ODbL 1.0; © OpenStreetMap contributors, phải ghi attribution và xem xét share-alike | PBF khoảng 319 MB hiện được công bố; chưa tải, số bản ghi VN chưa thống kê | `candidate_only`; không có Osmium/GDAL/QGIS/WSL khả dụng. Không tải extract nếu chưa có quy trình lọc. |
| Wikidata structured data | CC0; lưu QID và query provenance để tái lập | Chưa truy vấn toàn bộ. Audiala pool có 159 QID VN. Một query thử 4 QID trả HTTP 200; 4 entity nhưng có nhiều coordinate/admin claims | `candidate_only`; dùng cho kiểm chứng có chọn lọc, không khẳng định query thử là match. |
| Audiala Places | CC BY 4.0; `Data by Audiala — audiala.com` | CSV 33,289 rows / 33 columns; 159 hàng `country_iso2=VN` | `accepted` làm candidate pool sau khi tải snapshot; không tự động nhập điểm. |
| Kho dữ liệu Văn hóa số Quốc gia (`dt.gov.vn`) | Quyền khác nhau theo record: PD/CC0, CC BY, CC BY-SA, CC BY-NC-SA, theo yêu cầu, hạn chế; attribution per record | Trang kho/API preview, số liệu demo; không xác lập được bản ghi dữ liệu thật đủ quyền cho catalog | `candidate_only`; không tải/import. Cần xác nhận đúng asset, rights status và điều kiện phát hành. |
| Kaggle Vietnam Tourism V2 | Không xác minh được quyền cho artifact cụ thể | Không tải | `rejected` trong phiên này. |
| Website du lịch/Google Maps/Google Places | Không phải nguồn được duyệt/license audit cụ thể | Không thu thập | `rejected`; không scrape. |

Kho Văn hóa số hiển thị rõ đây là demo phi thương mại và một số số liệu minh họa; quyền dùng lưu theo từng asset, API gateway preview chưa vận hành. Vì thế không suy rộng quyền của một số asset có CC BY thành quyền dùng cả kho.

## 3. Audiala snapshot và kiểm tra dữ liệu

Audiala CSV được tải vào bộ nhớ rồi lưu phần 159 hàng Vietnam dưới dạng candidate đã chọn lọc; **không lưu toàn bộ dataset 40.7 MB**. Nguồn raw URL: `https://raw.githubusercontent.com/audiala/open-data/main/data/audiala-places.csv`. Snapshot audit SHA-256: `e21c7e92357ea062db51445baaaef1fa45fedb24cf095b72b520199f86b2b47c`; kích thước 40,673,872 bytes; retrieval timestamp do script ghi trong registry v2. Branch `main` chưa pin commit SHA, vì vậy cần pin revision trước lần tái sinh tiếp theo.

Trong 159 hàng Vietnam:

- QID hợp định dạng và duy nhất: **159/159**.
- Tên `name_en` và trường `city_en` không rỗng: **159/159**.
- Tọa độ số trong phạm vi vĩ độ/kinh độ: **159/159**, nhưng một hàng `Q61133593` (Hai Bà Trưng Temple (Mê Linh), Hanoi) có `(0,0)` và bị bỏ tọa độ trong candidate.
- Category nguồn: temple 25, attraction 24, museum 16, building 15, bridge 10, church 8, stadium 7, palace 7, monument 7, locality 6, square 5, fortification 4, park 3, cathedral 3, amusement-park 3, tower 2, opera-house 2, cemetery 2, garden 2, monastery/market/lake/library/archaeological-site/theatre/botanical-garden/cave mỗi loại 1.
- 159 hàng đều `legacy` tier. Category của nguồn là taxonomy riêng, đôi khi dựa vào Wikidata class hoặc fallback theo tên; được giữ dưới `source_category`, không xem là taxonomy đã xác minh của catalog.
- Nhiều dòng là locality/phường/khu dân cư, stadium, airport/building hoặc nhãn “attraction” chung. `city_en` không được coi là province Việt Nam. Candidate mới vì vậy đều `needs_manual_review`; chưa có hàng nào được nhập vào items.
- Các trường URL guide, nội dung guide, PageRank/sitelinks và `search_impressions_decile` không được nhập vào feature catalog. Đặc biệt search impressions là ML target và không được dùng.

## 4. Matching và xác minh hiện tại

Quy tắc matching yêu cầu tên được chuẩn hóa, tỉnh/địa giới, category/type, tọa độ/khoảng cách khi có và QID/external ID. Tên gần giống đơn lẻ không đủ. Candidate phải có nguồn gốc rõ và người review xử lý các trường hợp mơ hồ.

- **OSM matches:** 0. Không extract PBF vì môi trường thiếu công cụ; không có OSM data được tải.
- **Wikidata matches:** 0 đối với 76 item. Query thử một nhóm 4 QID Audiala chỉ kiểm tra SPARQL có phản hồi và cho thấy có thể có nhiều P625/P131 claim; không được tính là match item.
- **Item mới:** 0. **Item cũ được bổ sung metadata đã xác minh:** 0.
- **Tọa độ xác minh provenance:** 0/76. Mọi latitude/longitude trong `items_v2.csv` giữ null.
- **Item cần review:** 76/76 giữ `needs_review` cho verification; category cũ chưa xác nhận. Candidate Audiala: 159/159 `needs_manual_review`.
- Báo cáo rà soát cũ `reports/catalog_verification_v2.csv` có một dòng cho mỗi item; không item nào bị xóa hoặc loại bỏ khi chưa có bằng chứng sai.

Không có tuyên bố xác minh tên, tỉnh hoặc category ngoài dữ liệu seed. Với một số QID SPARQL có nhiều claim, cần lưu qualifier/rank/source và giải quyết bằng kiểm tra cụ thể; không lấy claim đầu làm chân lý.

## 5. Kết quả v2, phân bố và missing fields

Tổng số **76/120** (thiếu 44). Phân bổ vùng giữ nguyên: Bắc **27/42**, Trung **27/40**, Nam **22/38**.

| Category chính (seed, chưa xác minh thủ công) | Số lượng |
|---|---:|
| Nature | 25 |
| Beach | 15 |
| Culture | 21 |
| Food | 1 |
| Adventure | 0 |
| Entertainment | 3 |
| Resort | 0 |
| Spiritual | 11 |

`items_v2.csv` dùng schema tương thích với v1 và thêm: `wikidata_qid`, `osm_type`, `osm_id`, `geometry_type`, `coordinate_method`, `verification_status`, `verification_confidence`. 76 item cũ được giữ cùng giá trị của tất cả cột v1; các trường bổ sung định danh để trống, verification là `needs_review`/`low_confidence`. `item_sources_v2.csv` giữ lineage seed và thêm license URL, phương pháp match, confidence, status, review notes. `source_registry_v2.csv` tách license/attribution theo nguồn. `catalog_change_log.csv` ghi một dòng retained cho từng item cũ.

| Trường | Missing | Ghi chú |
|---|---:|---|
| Latitude/longitude | 76/76 | Chưa có tọa độ nào được verified/provenance cho item hiện tại. |
| Giá (`price_min`, `price_max`) | 76/76 | Missing hợp lệ; không suy diễn. |
| Thời lượng (`duration_min`, `duration_max`) | 76/76 | Missing hợp lệ. |
| Opening hours | 76/76 | Missing hợp lệ. |
| Address | 76/76 | Missing hợp lệ. |
| Rating | 76/76 | Không dùng làm feature, raw seed rating không đưa qua. |
| Image URL | 76/76 | Không nhập ảnh/URL ảnh bên thứ ba. |

## 6. License và provenance

Không gộp license của nguồn thành một license catalog: seed/Audiala CC BY 4.0; Wikidata structured data CC0; OSM nếu dùng sẽ là ODbL; Kho Văn hóa số phụ thuộc từng asset. `source_registry_v2.csv` ghi license URL, attribution, source/access method và usage notes tách biệt. Nếu sau này trộn OSM vào một database phân phối, cần rà soát nghĩa vụ ODbL/share-alike trước khi phát hành.

## 7. Validator

Đã chạy `scripts/validate_tourism_catalog_v2.py`: **PASS** — 76 retained items, 0 new, 159 candidates, 5 registry sources. Không phát hiện ID/name trùng hoặc source/license thiếu; lat/lon rỗng hợp lệ và đồng nhất; không có giá/thời lượng giả, ảnh ngoài, QID malformed hay OSM type/id lệch. Validator báo missing allowed thay vì fail vì null giá/coordinate. Warnings hiện tại: không có.

## 8. Artifact được tạo

- `docs/catalog_additional_sources_audit.md` — audit nguồn và quyết định.
- `data/interim/tourism_catalog/additional_candidates.csv` — 159 candidate Audiala với source fields, QID, point nếu hợp lệ, source category, confidence thấp, review state và notes.
- `data/processed/tourism_catalog/items_v2.csv` — catalog versioned, giữ đủ 76 item cũ.
- `data/processed/tourism_catalog/item_sources_v2.csv` — lineage/licensing/matching metadata.
- `data/processed/tourism_catalog/source_registry_v2.csv` — registry gồm seed, Audiala, Wikidata, OSM candidate và Kho Văn hóa số.
- `data/processed/tourism_catalog/catalog_change_log.csv` — log giữ nguyên 76 item.
- `reports/catalog_verification_v2.csv` — 76 hàng review, status `needs_review`.
- `scripts/expand_tourism_catalog_v2.py` — tạo candidate và v2, dùng requests đã có trong môi trường.
- `scripts/validate_tourism_catalog_v2.py` — validator v2 phân biệt error, warning, missing allowed.

## 9. Giới hạn và quyết định cần người thực hiện

1. Chưa cài Osmium Tool hoặc môi trường xử lý PBF. Tool chính thức có binary/packages Windows; nếu muốn chạy OSM ở bước sau, cần chốt cài đặt Osmium/Conda rồi tải PBF đã kiểm tra dung lượng/checksum.
2. Audiala cung cấp nhiều candidate nhưng dữ liệu branch `main` cần pin commit. Cần pin snapshot rồi tái tạo checksum/source timestamp.
3. Cần review thủ công candidate Audiala, nhất là 24 `attraction`, 6 `locality`, loại infrastructure/building, tỉnh hiện hành sau đổi địa giới và duplicate với 76 item cũ.
4. Cần xác minh category 76 item cũ. Hiện mọi item vẫn `needs_review`; source-row inspection date không phải xác minh thực địa.
5. Cần xác nhận quyền sử dụng của từng record nếu cân nhắc Kho Văn hóa số; không coi toàn bộ trang là open data.
6. Catalog ở 76 item; thiếu 44 so với mục tiêu 120. Các trường giá, thời lượng, giờ mở cửa, địa chỉ vẫn null. OSM/Wikidata match và tọa độ verified đều bằng 0.

## Nguồn tham khảo

- [OSM/Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html), [OSM license](https://www.openstreetmap.org/copyright), [Osmium Tool](https://osmcode.org/osmium-tool/)
- [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)
- [Audiala Places README](https://github.com/audiala/open-data)
- [Kho Văn hóa số — terms/method](https://dt.gov.vn/about), [Du lịch số](https://dt.gov.vn/applications/tourism)
- [Seed dataset card](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/DATASET.md)
