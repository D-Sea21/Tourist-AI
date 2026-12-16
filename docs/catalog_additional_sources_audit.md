# Audit nguồn dữ liệu bổ sung — Task 04.1

**Ngày kiểm tra:** 2026-12-02 (Asia/Bangkok)  
**Mục đích:** đánh giá nguồn trước khi đưa thêm dữ liệu vào catalog. Raw và 3 CSV của Task 04 chưa bị sửa; chưa tải PBF.

## Tóm tắt quyết định

| Nguồn | License / attribution | Dạng và quy mô quan sát được | Số dòng Việt Nam | Quyết định |
|---|---|---:|---:|---|
| [OpenStreetMap / Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html) | ODbL 1.0; ghi công OpenStreetMap contributors và liên kết copyright | Vietnam `.osm.pbf` khoảng 319 MB tại thời điểm audit; có tags/geometry tùy đối tượng | Chưa truy xuất extract; chưa có thống kê | `candidate_only` — nguồn hợp lệ nhưng môi trường hiện thiếu công cụ để lọc/match. Không tải PBF. |
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) | Structured data CC0; nội dung text ngoài namespace dữ liệu theo CC BY-SA 4.0 | SPARQL có chọn lọc/EntityData; QID, label, aliases, P31/P279, P625, P131 | Chưa chạy truy vấn toàn bộ. Audiala cho 159 QID VN; một query thử 4 QID đã phản hồi 200, không tính là audit coverage Wikidata | `candidate_only` — dùng cho xác minh từng QID, không coi mọi entity là POI. |
| [Audiala Places](https://github.com/audiala/open-data) | CC BY 4.0; attribution `Data by Audiala — audiala.com` | CSV 40.7 MB / GeoJSON 55.6 MB; README công bố 33,289 hàng, 93 quốc gia, QID, tọa độ, tên đa ngôn ngữ, category | **159** hàng `country_iso2=VN` (159/33,289) | `accepted` để dùng làm nguồn ứng viên, sau lọc/matching/review; không tự động chấp nhận mọi hàng. |
| [Kho dữ liệu Văn hóa số Quốc gia](https://dt.gov.vn/data) và [Du lịch số](https://dt.gov.vn/applications/tourism) | Quyền ở cấp bản ghi (PD/CC0, CC BY, CC BY-SA, CC BY-NC-SA, theo yêu cầu, hạn chế); attribution tùy tài sản. Nền tảng tự ghi là demo phi thương mại, một số tài sản phải xác minh trước phát hành | Trang kho và API preview; API gateway được ghi “preview — chưa vận hành”; ví dụ phản hồi là dữ liệu dựng từ demo | Chưa có số đếm đáng tin cậy cho dữ liệu thật | `candidate_only` — không lấy vào catalog; trước hết cần xác nhận bản ghi thật, quyền từng trường và quyền tái sử dụng ngoài demo. |
| GitHub tourism seed của Task 04 | CC BY 4.0 theo dataset card; attribution HongTin2104 | CSV 315 hàng, giữ nguyên raw | 315 seed rows | `accepted` (đã dùng trong v1; không thay đổi ở audit này). |
| Kaggle Vietnam Tourism V2 | License và quyền truy cập chưa được xác minh cho artifact cụ thể | Không tải | Chưa xác định | `rejected` cho phiên này, theo ràng buộc Task 04.1 không sử dụng khi chưa rõ quyền. |
| Website du lịch / Google Maps / Google Places | Không audit điều khoản cụ thể; không phải nguồn open-data đã được chấp thuận | Không thu thập | — | `rejected`; không scrape. |

## OSM và khả năng xử lý

Geofabrik công bố PBF Vietnam khoảng 319 MB. OSM cấp dữ liệu theo ODbL, yêu cầu attribution và giữ điều kiện share-alike khi phân phối cơ sở dữ liệu phái sinh. Osmium Tool hỗ trợ đọc/convert PBF, lọc theo tag và trích xuất địa lý; có binary/packages Windows qua Conda-forge. Trong workspace hiện tại chưa có `osmium`, `pyosmium`, `pyrosm`, GDAL/OGR/QGIS hoặc distro WSL. Vì Task yêu cầu không cài nhiều package và không tải PBF nếu chưa có cách xử lý, PBF chưa được tải. Cần cài Osmium Tool Windows (hoặc môi trường Linux/Conda tương đương) và kiểm tra lại rồi mới bắt đầu extract.

OSM candidates cần lọc `tourism`, `historic`, `leisure`, `natural`, `amenity`, `name`, `website`, `opening_hours`, `addr:*`, `wikidata`. Tag/type chỉ tạo ứng viên; phải đối chiếu đúng entity, địa giới, geometry và mục đích du lịch. Lưu object type/id/tags/geometry type; không biến centroid polygon thành entrance/access coordinate.

## Audit Audiala CSV

Đã tải CSV vào bộ nhớ qua raw URL để thống kê, không lưu snapshot trong workspace. SHA-256 nguồn được kiểm tra trong quá trình audit nhưng chưa lưu artifact raw. Quan sát được:

- 33,289 dòng, 33 cột; Vietnam (`country_iso2=VN`): **159 dòng**.
- 159/159 có QID đúng dạng `Q` + chữ số, QID duy nhất; 159/159 tọa độ trong range latitude/longitude; name_en và city_en không rỗng.
- Không có duplicate QID trong tập Vietnam.
- Category nguồn: `temple` 25, `attraction` 24, `museum` 16, `building` 15, `bridge` 10, `church` 8, `stadium` 7, `palace` 7, `monument` 7, `locality` 6, `square` 5, các nhóm khác ít hơn. Đây là taxonomy của Audiala, không tương đương taxonomy đồ án; `locality`, `stadium`, `airport/building` và attraction chung cần sàng lọc.
- Mọi hàng Vietnam trong snapshot trả về đều ở `legacy` tier. README mô tả category được tính từ Wikidata P31/P279 theo vocabulary ưu tiên, sau đó name-pattern fallback/final `attraction`. Vì vậy category là candidate, không xem là xác minh độc lập.
- Tập Vietnam có cả tên địa danh hành chính/cấp khu vực như `Mỹ Luông`, `Chợ Mới`, `Ninh Kiều`, `An Hải Tây`, `Mỹ An`, `Phường 4`; không đưa tự động vào catalog điểm tham quan.
- Một số QID có tọa độ (0,0) hoặc tọa độ/label cần kiểm tra. Ví dụ `Q61133593` có tọa độ `(0,0)`, cần đánh dấu tọa độ không hợp lệ dù nằm trong khoảng số học.
- Dataset README gắn dữ liệu với Wikidata, nhưng cũng nêu một số trường đến từ cơ sở dữ liệu Audiala; chưa có field-level lineage đầy đủ cho mỗi hàng. Chỉ dùng Attribution Audiala theo CC BY 4.0, lưu cả QID/URL/QID source và không nhập guide prose, URL guide, `search_impressions_decile`, PageRank hoặc sitelinks vào feature catalog.

### Wikidata query thử

Đã gửi một SPARQL query nhỏ có chọn 4 QID (`Q391406`, `Q1048345`, `Q10733190`, `Q7038773`) qua Query Service; HTTP 200. Đây chỉ là thử kết nối/kiểm tra các trường P625/P131/label; số binding lớn hơn 4 vì một QID có nhiều claim location/coordinate. Chưa dùng kết quả này để thêm hay xác minh item. Khi matching cần lưu response/query timestamp, QID, label/aliases, P31/P279, P625, P131 và kiểm tra nhiều claim/qualifier thay vì lấy hàng đầu tiên.

## Quy tắc matching dự kiến

1. Lấy QID Audiala làm khóa entity nếu QID đã có; đối với seed hiện tại không có QID thì tạo candidate dựa vào exact normalized name cùng province/admin match và category/type phù hợp.
2. So tên tiếng Việt (Wikidata labels/aliases khi có), tên Anh Audiala, địa giới theo thời điểm, loại POI và khoảng cách khi đã có tọa độ độc lập.
3. Không match chỉ theo tên gần giống. Nếu nhiều candidate hoặc province mismatch, `needs_manual_review`; nếu thiếu bằng chứng, không bổ sung QID/coordinates.
4. Candidate mới chỉ được vào `items_v2.csv` sau review tên, tỉnh, loại điểm du lịch, duplicate và provenance. Tọa độ Audiala/Wikidata phải có source ID, QID, license và phương pháp; không ghi đè `items.csv`.
5. Giữ license/attribution riêng theo nguồn. Không gộp ODbL, CC0, Audiala CC BY 4.0 và seed CC BY 4.0 thành một license tổng.

## Nguồn khác

Kho dữ liệu Văn hóa số có trang Du lịch số và hiển thị dữ liệu theo quyền cấp record, nhưng trang tự mô tả là demo phi thương mại, ghi “số liệu minh họa”; API là preview chưa vận hành và phản hồi ví dụ là dữ liệu dựng. Một số quyền yêu cầu ghi công, chia sẻ tương tự, phi thương mại hoặc xin phép. Do đó không đủ căn cứ coi toàn bộ trang là open dataset hay tải các record vào catalog. Có thể xem xét lại sau khi xác nhận API/record thực tế và license của đúng record.

Các nguồn khác (portal nhà nước cụ thể, dataset học thuật/GitHub) chỉ nhận khi có license và nguồn gốc áp dụng cho dữ liệu cụ thể. Không dùng Kaggle V2 chưa rõ license, Google Maps/Places scrape hay ảnh bên thứ ba.

## Việc có thể tiến hành trong bước matching

Audiala CSV đã được tải trong bộ nhớ và audit qua schema, nhưng không lưu snapshot raw/interim; vì thế hiện chưa thể tái lập candidate extraction từ file workspace. Khi tiến hành giai đoạn B cần tải lại bản pin commit, ghi SHA-256/timestamp/URL, rồi mới lưu raw snapshot và tạo `additional_candidates.csv`. Trước đó, catalog v1 giữ nguyên 76 items; OSM matching chưa chạy; Wikidata matching chưa chạy cho 76 items; số verified coordinates mới thêm là 0.

## Nguồn tham khảo

- [Geofabrik Vietnam extract](https://download.geofabrik.de/asia/vietnam.html)
- [OSM Copyright & License](https://www.openstreetmap.org/copyright)
- [Osmium Tool](https://osmcode.org/osmium-tool/)
- [Wikidata Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)
- [Audiala repository / README](https://github.com/audiala/open-data)
- [Kho dữ liệu Văn hóa số — quyền và phương pháp](https://dt.gov.vn/about)
- [Kho dữ liệu Văn hóa số — Du lịch số](https://dt.gov.vn/applications/tourism)
- [GitHub seed dataset card](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/fc5d9be09b7d569de5fb1cdd70bb09b84070bf6c/DATASET.md)
