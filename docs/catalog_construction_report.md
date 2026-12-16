# Báo cáo xây dựng catalog Vietnam Tourism Recommender (Task 04)

**Ngày thực hiện:** 2026-12-02  
**Phạm vi:** tạo catalog điểm đến/hoạt động từ seed đã được chấp thuận; chưa xây recommender, user/interactions hay giao diện.

## Kết quả

Đã tải bản CSV công khai tại commit cố định `fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c` và dataset card. Raw CSV có 315 dòng, 9 cột. SHA-256 của `github_places.csv`: `7C2898ED9C828E61DE20D505A7DB672485B103AD72CF3DD802E47B6E522812F5`; SHA-256 của `DATASET.md`: `393D1206CF3D8BFEBFB8F37F6184B1A689464AE466FF840B7308328B425BCF0B`.

Catalog phiên bản này có **76 mục**. Mục tiêu quota là 120 (Bắc 42, Trung 40, Nam 38), nhưng seed không có bằng chứng đủ rõ để gán một số nhãn bắt buộc; các phần thiếu được để thiếu thay vì suy diễn. Danh mục hiện có Bắc 27/42, Trung 27/40, Nam 22/38. Theo nhãn chính hiện tại: tự nhiên 25, văn hóa 21, bãi biển 15, tâm linh 11, giải trí 3, ẩm thực 1; phiêu lưu và nghỉ dưỡng 0. Ẩm thực có một mục miền Trung (Bảo tàng cà phê Thế giới); mô tả chợ nổi có nhắc thực phẩm/đặc sản nhưng chưa đủ bằng chứng rõ về trải nghiệm ẩm thực theo quy tắc hiện tại. Cần mở rộng nguồn hoặc review thủ công có chứng cứ trước khi lấp quota.

## Nguồn và điều kiện sử dụng

- Seed: [HongTin2104/VietNam-Travel-Recommendation-System](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/tree/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c), file `data/processed/places.csv` và [dataset card](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/DATASET.md).
- Dataset card công bố CC BY 4.0 cho dữ liệu dạng text. `image_url` bị loại khỏi catalog; không tải hoặc phân phối ảnh.
- Attribution được lưu trong `source_registry.csv` và `item_sources.csv`: “Data: HongTin2104, Vietnam Travel Recommendation System, CC BY 4.0”.
- Tỉnh hiện hành được đối chiếu theo [Nghị quyết 202/2025/QH15](https://cms.baochinhphu.vn/nghi-quyet-cua-quoc-hoi-ve-sap-xep-don-vi-hanh-chinh-cap-tinh-102250612191145158.htm). `historical_province` giữ tên cũ từ nguồn; `admin_area_version` ghi `VN-PROVINCE-2025-06-12`.

## Quy trình và giới hạn dữ liệu

1. Giữ raw CSV và `DATASET.md` trong `data/raw/tourism_catalog/`; không sửa dữ liệu nguồn.
2. `candidate_review.csv` giữ đủ 315 bản ghi, thêm vùng Bắc/Trung/Nam, nhãn ứng viên, trích dấu hiệu văn bản, quyết định, lý do, nguồn/license và tham chiếu bản ghi trùng/cảnh báo.
3. Lọc các ID có cảnh báo nguồn hoặc mâu thuẫn nội bộ (60, 98, 304, 290). Khử 5 tên trùng chính xác sau chuẩn hóa; giữ bản ghi xuất hiện trước trong nguồn và ghi ID bị loại/tham chiếu trong staging.
4. Nhãn chính được chọn theo từ khóa trong name/keywords/description và quota vùng. Đây là bước phân loại bán tự động trên text nguồn, **chưa được chuyên gia/đơn vị địa phương xác nhận**; `item_sources.category_review_status` còn `needs_human_confirmation`.
5. `rating` không dùng vì nguồn không xác lập ý nghĩa/thang đo đồng nhất. Chi phí, thời lượng, giờ hoạt động, mùa đẹp, địa chỉ và tọa độ không có trong seed nên để rỗng; không đổi giá trị thiếu thành 0.
6. `last_verified_at=2026-12-02` chỉ là ngày rà bản ghi nguồn/catalog, không khẳng định hiện trạng thực địa. Trạng thái mọi item là `seed_unverified`.

### OSM/Wikidata

Không tải PBF trong Task 04. Môi trường được kiểm tra nhưng không có Osmium/pyosmium, pyrosm, GDAL/OGR, QGIS hoặc distro WSL để xử lý; theo giới hạn Task 04, không cài thêm gói. Vì vậy không có đối chiếu tọa độ, địa chỉ hay entity OSM/Wikidata và không có kết quả match nào được tuyên bố. Tọa độ trong catalog để trống. Trang [Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html) công bố extract OSM và công cụ [Osmium](https://osmcode.org/osmium-tool/) có thể được dùng ở bước tiếp theo khi môi trường xử lý sẵn sàng.

## Tệp được tạo

- `data/raw/tourism_catalog/github_places.csv` — raw seed tại commit cố định.
- `data/raw/tourism_catalog/DATASET.md` — metadata/license gốc.
- `data/interim/tourism_catalog/candidate_review.csv` — staging đủ 315 dòng.
- `data/processed/tourism_catalog/items.csv` — 76 mục catalog, schema gồm ID, tên, category, tỉnh hiện hành/tỉnh cũ, vùng, mô tả, tags, rating (rỗng), image_url (rỗng), tọa độ, địa chỉ, giá, thời lượng, giờ, mùa, ngày rà, trạng thái chất lượng và khóa nguồn.
- `data/processed/tourism_catalog/item_sources.csv` — lineage, attribution, license, evidence và trạng thái rà nhãn cho từng item.
- `data/processed/tourism_catalog/source_registry.csv` — registry và metadata nguồn.
- `scripts/build_tourism_catalog.py` — tái tạo staging và các CSV processed, chỉ dùng thư viện chuẩn.
- `scripts/validate_tourism_catalog.py` — kiểm tra schema tối thiểu, tỉnh/vùng/category, tính duy nhất, liên kết nguồn/license, staging, việc để trống tọa độ chưa xác minh và không rò rating/ảnh vào catalog.

## Kiểm tra

Đã chạy builder và validator ngày 2026-12-02. Kết quả validator: **PASS** — raw 315, staging 315, items 76, item_sources 76, source_registry 1; không có ID/tên trùng trong catalog, mọi province/category/region hợp lệ, source link có CC BY 4.0, tọa độ chưa xác minh để trống, rating/ảnh không được đưa sang catalog.

## Việc cần bổ sung trước khi dùng như dữ liệu đáng tin cậy

- Bổ sung nguồn có giấy phép phù hợp và review bằng chứng để đạt độ phủ 120 mục, nhất là food/adventure/resort.
- Đối chiếu từng địa điểm với nguồn định danh/tọa độ được phép; xử lý các địa danh có tỉnh cũ/mới hoặc mô tả không nhất quán.
- Xác minh category thủ công; thiết lập nguồn operator/đơn vị quản lý cho giá, thời lượng và giờ hoạt động. Nếu không có nguồn được phép thì tiếp tục để null.
- Không dùng catalog này để tuyên bố giá/giờ/chỉ đường hoặc hiện trạng điểm đến; những trường đó hiện chưa có dữ liệu.
