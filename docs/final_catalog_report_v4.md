# Báo cáo catalog du lịch Việt Nam — Task 04.3

**Ngày rà soát:** 2026-12-02 (Asia/Bangkok)  
**Catalog:** `data/processed/tourism_catalog/items_v4.csv`  
**Trạng thái:** 116 items; chưa đạt mục tiêu 120. Giữ nguyên v1, v2, v3 và các raw files.

## Tóm tắt thay đổi

| Metric | v3 | v4 |
|---|---:|---:|
| Items | 116 | 116 |
| Items mới | — | 0 |
| Giá/vé có dữ liệu | 0 | 5 |
| Giá từ nguồn chính thức/cơ quan quản lý | 0 | 3 |
| Giá từ dataset Kaggle | 0 | 0 |
| Giá không có ngày hiệu lực trong nguồn | 0 | 2 |
| Địa điểm đã có metadata review từng dòng | — | 116/116 |

V4 thêm schema nullable cho vé/giá: loại vé, adult/child/local/foreigner, đơn vị, phần bao gồm/không bao gồm, ngày hiệu lực, ngày quan sát, URL, loại nguồn, license, trạng thái xác minh và confidence. Các cột giá tổng quát v3 vẫn để trống để tránh nhầm với vé combo hay dịch vụ. Null nghĩa là chưa biết.

Năm mức giá được gắn vào item đã tồn tại:

| Item | Giá ghi nhận | Loại | Nguồn / trạng thái |
|---|---:|---|---|
| VN0005 — Vườn quốc gia Cúc Phương | 60.000 VND/người lớn | Vé thắng cảnh cơ bản, không gồm chương trình bảo tồn/dịch vụ | Cổng xúc tiến du lịch Ninh Bình, cập nhật 27-02-2026; source checked |
| VN0016 — Cố đô Hoa Lư | 20.000 VND/người lớn | Vé tham quan | Cổng xúc tiến du lịch Ninh Bình, cập nhật 27-02-2026; source checked |
| VN0069 — Phố cổ Hội An | 120.000 VND | Vé người lớn gói di sản theo mô tả đơn vị quản lý, không phải vé 20.000/điểm | Trang di sản Hội An đăng 16-03-2026; source checked |
| VN0105 — Bảo tàng Chứng tích chiến tranh | 40.000 VND/người lớn | Vé tham quan, secondary source only | Day Trips Vietnam index, CC BY 4.0; mốc hiệu lực không xác định |
| VN0107 — Dinh Độc Lập | 65.000 VND/người lớn | Vé tham quan, secondary source only | Day Trips Vietnam index, CC BY 4.0; mốc hiệu lực không xác định |

Giá không được xem là bảo đảm hiện hành. Ba mục chính thức được ghi theo ngày trang hoặc bảng giá; hai mục secondary có `price_effective_from` rỗng để thể hiện không có ngày hiệu lực rõ ràng. Không nhập các giá tour, thuyền, cáp treo, combo ăn uống hay phụ phí thành vé vào cửa cho POI không khớp.

## Dataset Kaggle

Đã tìm các cụm `Vietnam tourism attractions`, `Vietnam tourist destinations`, `Vietnam travel cost`, `Vietnam entrance fee`, `Vietnam ticket price`, `Vietnam tourist attractions price`, `Vietnam travel itinerary`, `Vietnam tourism places`, `Vietnam hotels and resorts`, cùng truy vấn `site:kaggle.com/datasets` có lọc attraction/ticket price. Dataset `vuonglsts/vietnam-tourism-v2` vẫn không hiển thị metadata đọc được; license, phiên bản, file, schema và số dòng chưa xác minh. Trạng thái `candidate_only_license_unclear`, không tải/nhập. Các kết quả khác không đủ bằng chứng liên quan đến phí POI và license. Chi tiết trong `docs/kaggle_tourism_dataset_audit_v3.md` và `reports/kaggle_dataset_candidates_v3.csv`.

## Metadata review và giới hạn

`reports/item_metadata_review_v4.csv` có 116 dòng, mỗi dòng rà giá, thời lượng, giờ, địa chỉ, category, tỉnh, tọa độ và trạng thái hoạt động. Việc rà soát này không khẳng định mọi trường đã được tìm thấy/xác minh: category/province giữ như v3, thời lượng, giờ, địa chỉ và hiện trạng không được xác minh trong lượt này; coordinate provenance giữ như v3. Riêng VN0041 (Bảo tàng lịch sử Việt Nam) giữ nguyên xung đột địa giới, không tự sửa.

Không thêm POI mới vì chưa hoàn tất cùng lúc xác minh danh tính, tỉnh hiện hành, category Food/Adventure/Resort/Entertainment phù hợp, nguồn/license và duplicate check. `data/interim/tourism_catalog/additional_candidates_v3.csv` vì vậy chỉ có header. Miền Trung giữ 36/40; tổng catalog còn thiếu 4 so với 120.

### Phân bố category

| Category | Count |
|---|---:|
| culture | 46 |
| nature | 29 |
| spiritual | 16 |
| beach | 15 |
| entertainment | 9 |
| food | 1 |
| adventure | 0 |
| resort | 0 |

### Phân bố vùng

| Vùng | Count | Mục tiêu | Chênh |
|---|---:|---:|---:|
| Bắc | 42 | 42 | 0 |
| Trung | 36 | 40 | -4 |
| Nam | 38 | 38 | 0 |

### Missing fields trong v4

| Field | Missing / 116 | Ghi chú |
|---|---:|---|
| Latitude / longitude | 89 / 89 | Giữ nguyên provenance v3 |
| Address | 116 | Chưa xác minh |
| Ticket price min/max | 111 / 111 | Chưa có nguồn đủ điều kiện cho phần còn lại |
| Duration | 116 | Chưa xác minh |
| Opening hours | 116 | Chưa xác minh |
| Best season | 116 | Không suy diễn |

## Nguồn và quyền sử dụng

- Ninh Binh Tourism Promotion Center, [bảng giá vé 2026](https://dulichninhbinh.com.vn/index.php/item/3525): dùng phí cơ bản Cúc Phương và vé người lớn Hoa Lư. Trang ghi ngày cập nhật 27-02-2026. Không thấy license dataset riêng; chỉ dùng sự kiện giá và ghi attribution.
- [Hoi An World Heritage Management](https://www.hoianworldheritage.org.vn/vi/news/Du-lich-Hoi-An/cap-nhat-ve-tham-quan-khu-pho-co-hoi-an-hanh-trinh-cham-ve-nguyen-ban-giua-long-di-san-3033.hwh): vé 120.000 VND với thành phần theo mô tả của cơ quan quản lý, đăng 16-03-2026. Không thấy license dataset riêng; ghi attribution.
- [Day Trips Vietnam index](https://daytripsvietnam.com/guides/vietnam-entrance-fee-index-2026/), [JSON per-row sources](https://daytripsvietnam.com/data/vietnam-entrance-fee-index-2026.json): CC BY 4.0. Phương pháp nói dùng nguồn chính thức ở nơi có và guide/operator dated cho các nơi khác; index tự nêu snapshot mid-2026 và thay đổi phí có thể xảy ra. Chỉ dùng hai dòng vé phù hợp cho item đã có, đánh dấu secondary/undated; không coi index là xác minh chính thức.
- Dataset seed, Audiala và Wikidata provenance vẫn được giữ riêng như v3. Không tuyên bố license đồng nhất cho catalog.
- Kaggle `vuonglsts/vietnam-tourism-v2`: license không đọc được; không sử dụng.

## Validator

Chạy `python scripts/validate_tourism_catalog_v4.py`: **PASS**, 0 lỗi, 2 warning (hai mức phí secondary thiếu ngày hiệu lực). Validator kiểm tra ID, category, province, tọa độ/provenance, giá/nguồn/đơn vị/license/ngày, phí 0, nguồn, duplicate, giữ nguyên danh tính/tỉnh từ v3, phân bố vùng/category và missing fields. Missing metadata là thống kê, không làm fail.

## Artifact Task 04.3

- `docs/kaggle_tourism_dataset_audit_v3.md`
- `reports/kaggle_dataset_candidates_v3.csv`
- `reports/item_metadata_review_v4.csv`
- `data/interim/tourism_catalog/additional_candidates_v3.csv`
- `data/processed/tourism_catalog/items_v4.csv`
- `data/processed/tourism_catalog/item_sources_v4.csv`
- `data/processed/tourism_catalog/source_registry_v4.csv`
- `data/processed/tourism_catalog/catalog_change_log_v4.csv`
- `scripts/build_tourism_catalog_v4.py`
- `scripts/validate_tourism_catalog_v4.py`
- `docs/final_catalog_report_v4.md`

**Task 04.3 hoàn tất.** Dừng tại đây để người dùng xem xét trước Task 05.
