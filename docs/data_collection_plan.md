# Kế hoạch thu thập dữ liệu — Vietnam Tourism Recommender

Ngày khảo sát nguồn: 2026-12-02. Đây là kế hoạch nghiên cứu, chưa phải dữ liệu đã thu thập. Không tải dữ liệu hay tạo `items.csv`, `users.csv`, `interactions.csv` trong giai đoạn này.

## 1. Mục tiêu, phạm vi và nguyên tắc

- Phạm vi không gian: toàn quốc Việt Nam, hiện dùng 34 đơn vị hành chính cấp tỉnh kể từ 01/07/2025; giữ địa danh cũ trong alias/provenance để đối chiếu dữ liệu lịch sử.
- Quy mô mục tiêu ban đầu: 100–150 điểm/hoạt động; 200 người dùng mô phỏng; 5.000–15.000 sự kiện synthetic. Đây là mục tiêu thiết kế, chưa phải số liệu thu thập.
- Ưu tiên metadata có nguồn và quyền rõ. Không scrape website/API trái điều khoản. Không suy diễn giá, rating, giờ mở cửa hay tọa độ.
- Dùng OSM và dữ liệu mở như nguồn gợi ý/định vị; xác minh các thông tin biến động từ nơi quản lý địa điểm. Ghi nguồn theo từng trường, không chỉ một URL chung cho cả dòng.
- Nếu ghép dữ liệu có giấy phép khác nhau, giữ phân tách nguồn và kiểm tra tương thích trước khi phát hành bộ dữ liệu tổng hợp.

## 2. Nguồn dữ liệu đã khảo sát

| Nguồn và URL chính xác | Loại dữ liệu / trường hữu ích | Phạm vi | Truy cập | Giấy phép / điều kiện | Hạn chế và mức phù hợp |
|---|---|---|---|---|---|
| [OpenStreetMap](https://www.openstreetmap.org/) · [Copyright/ODbL](https://www.openstreetmap.org/copyright) · [Geofabrik Vietnam extracts](https://download.geofabrik.de/asia/vietnam.html) · [API policy](https://operations.osmfoundation.org/policies/api/) | POI dựa trên tags: `name`, `tourism`, `historic`, `leisure`, `amenity`, `natural`, `addr:*`, `opening_hours`, `website`, tọa độ/geometry tùy từng đối tượng. | Toàn quốc; mật độ không đồng đều, có thể thiếu điểm ở vùng xa hoặc thiếu tags. | Tải extract PBF/GPKG/SHP theo quốc gia từ Geofabrik để lọc cục bộ; Overpass phù hợp truy vấn vừa/nhỏ, cần tuân thủ giới hạn instance. Tránh dùng editing API cho tải read-only/bulk. | ODbL; cần attribution OSM contributors, nêu giấy phép. Dữ liệu phái sinh có thể kéo theo điều kiện chia sẻ tương tự. Chính sách API có thể đổi. | **Rất phù hợp** cho tọa độ, phân loại ban đầu và không gian; không đảm bảo giá, rating, thời lượng hoặc độ chính xác. Không coi OSM là nguồn xác nhận giờ/giá. |
| [Vietnam Tourism – Places to Go](https://vietnam.travel/place-to-go/) · [Things to Do](https://vietnam.travel/things-to-do/) · [Terms](https://vietnam.travel/term-conditions/) | Tên điểm đến, bài giới thiệu, loại trải nghiệm, vùng/chủ đề (thiên nhiên, di sản, biển, ẩm thực...). | Toàn quốc, nội dung được tuyển chọn/biên tập. | Duyệt thủ công để phát hiện ứng viên và dùng làm tài liệu tham khảo; không tự động scrape. | Điều khoản trang hiện ghi quyền sở hữu của VNAT/đối tác; scraping, sao chép, phân phối, sửa đổi bị cấm nếu không có chấp thuận bằng văn bản. | **Phù hợp làm nguồn khám phá và kiểm chứng tên/chủ đề**, nhưng chỉ nhập nội dung gốc khi được cho phép; không phải API/dataset mở. |
| [Cổng thống kê du lịch quốc gia](https://thongke.tourism.vn/) · [Cục Du lịch Quốc gia](https://vietnamtourism.gov.vn/statistic/international) | Thống kê khách theo thời gian/thị trường/phương tiện, một số số liệu hướng dẫn viên/khách nội địa; cổng hiển thị chức năng tải CSV ở một số bảng. | Toàn quốc và một số phân tổ theo địa phương/nhóm. | Tải CSV nếu được cung cấp trên bảng; lưu kỳ thống kê và ngày tải. | Quyền tái sử dụng cần kiểm tra tại bộ dữ liệu/tệp cụ thể; trang ghi nguồn Tổng cục/Cục Thống kê. | **Phù hợp làm bối cảnh** hoặc đặc trưng xu hướng vùng-thời gian; không thay danh mục POI hay dữ liệu rating item. |
| [Cổng du lịch thành phố Đà Nẵng FantastiCity](https://danangfantasticity.com/) | Tin, giới thiệu điểm, sự kiện, dịch vụ; trang mẫu thể hiện đơn vị quản lý liên quan cơ quan văn hóa/thành phố. | Địa phương, không đại diện cả nước. | Tra cứu thủ công từng nội dung; hỏi cơ quan quản lý về feed/dataset và quyền sử dụng nếu muốn nhập có hệ thống. | Trang có bản quyền/điều khoản riêng; chưa xác minh được giấy phép mở cho nội dung. | **Phù hợp làm ví dụ về nguồn địa phương chính thức** và đối chiếu sự kiện/điểm ở Đà Nẵng. Cần tìm cổng tương ứng ở tỉnh khác; không được lấy một tỉnh làm đại diện toàn quốc. |
| [Website chính thức của từng điểm/khu du lịch](https://tourism.danang.vn/trung-tam-du-khach-da-nang-visitor-center/) (trang trung tâm hỗ trợ du khách nêu kênh chính thức `tourism.danang.gov.vn`) | Giá vé, giờ mở cửa, cách tham quan, mùa vụ, thời lượng nếu đơn vị công bố. | Từng điểm/khu; độ phủ phụ thuộc có website và mức công bố. | Xác minh thủ công, ưu tiên trang của ban quản lý/chủ thể vận hành; hỏi quyền khi cần tái sử dụng quy mô lớn. | Theo điều khoản từng website; thông tin truy cập công khai không tự động đồng nghĩa với quyền sao chép. | **Nguồn tốt nhất cho giá/giờ biến động** nếu đúng website chính thức; cập nhật thủ công tốn công, một số nơi không công bố. |
| [GitHub: Vietnam Travel Recommendation System](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System) · [Dataset card](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/main/data/DATASET.md) | 315 điểm; fields: `name`, `province`, `old_province`, `description`, `rating`, `keywords`, `image_url`; text data CC BY 4.0 theo dataset card. | Toàn quốc, 5 điểm mỗi 63 tỉnh cũ, ánh xạ sang 34 đơn vị hành chính từ 01/07/2025. | Repo công khai; xem dataset card và dữ liệu trước khi cân nhắc tái sử dụng. | Dataset card ghi text data CC BY 4.0; ảnh không thuộc dataset và chỉ được tham chiếu qua URL. Attribution. | **Ứng viên tham khảo tốt** về tên/mô tả/tag và coverage hành chính; không đầy đủ: thiếu địa chỉ, tọa độ, giá/giờ, rating không đồng thang; tác giả nêu 100 item không có keyword, lỗi gán nhãn/trùng tên, danh sách chỉ là mẫu, không đầy đủ. Kiểm tra từng item trước khi nhập. |
| [Kaggle: vietnam-tourism-v2](https://www.kaggle.com/datasets/vuonglsts/vietnam-tourism-v2) | Chưa xác minh được schema và danh sách trường qua trang công khai trong phiên khảo sát này. Người thực hiện cho biết đã thử và thấy thiếu trường. | Theo mô tả dataset là Việt Nam; phạm vi/độ phủ cụ thể cần audit file. | Kaggle dataset page; tải/chạy audit ở giai đoạn sau khi quyết định dùng. | License do chủ dataset khai báo; cần xác minh trên trang dataset và nguồn gốc từng trường. Không suy luận quyền chỉ từ việc công khai trên Kaggle. | **Chỉ dùng như nguồn khởi đầu tùy chọn** sau audit; không dùng độc lập. Chưa xác nhận được trường, số dòng, ngày cập nhật, độ tin cậy hay license cụ thể. |
| [GitHub: Vietnam_tourism_2026.json](https://github.com/TNTruong196/data_VietNamtour_v2_2026/blob/main/Vietnam_tourism_2026.json) | JSON có tên điểm, thể loại, giới thiệu, giá vé tham khảo ở một số bản ghi. | Có danh sách theo địa phương trong file; độ phủ và tính chính xác chưa được kiểm chứng độc lập. | Tệp repo công khai; xem file và lịch sử trước khi dùng. | Chưa thấy license/provenance được xác minh trong trang đã khảo sát. | **Chỉ dùng để phát hiện ứng viên và đối chiếu**, không coi giá hay mô tả là dữ liệu đã xác minh; không tái phân phối nếu chưa rõ quyền. |
| [Wikidata](https://www.wikidata.org/) · [Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing) · [Query Service](https://query.wikidata.org/) | Tên đa ngôn ngữ, tọa độ/địa điểm, loại thực thể, định danh liên kết (nếu có). | Toàn cầu, có các bản ghi Việt Nam nhưng completeness khác nhau. | Query có chọn lọc qua SPARQL hoặc dump; endpoint có giới hạn xử lý và rate limit. | Structured data CC0 theo chính sách Wikidata. | **Phù hợp bổ sung định danh/alias/địa lý**, nhưng dữ liệu cộng đồng có thể thiếu/sai; không đáng tin cho giá, giờ, rating. Ghi lại QID và thời điểm truy vấn. |
| [Google Places API policies](https://developers.google.com/maps/documentation/places/web-service/policies) | API có thể trả thông tin địa điểm, giờ, rating/review trong phạm vi dịch vụ và field được cấp. | Rộng, nhưng chịu điều khoản và cấu hình API. | API chính thức, có billing/quota; không scrape website/app. | Hạn chế lưu trữ/caching/xuất dữ liệu; cấm scrape và dùng content ngoài dịch vụ, attribution/display requirements. | **Không phù hợp làm nguồn lưu trữ CSV huấn luyện** trong thiết kế hiện tại; chỉ cân nhắc trong ứng dụng/API đúng điều khoản nếu cần và rà soát kỹ. |
| [Hugging Face: VN_Attractions](https://huggingface.co/datasets/PhamPhien/VN_Attractions) | Dataset ảnh-văn bản; viewer hiện cho thấy `id`, `image`, `label`, khoảng 7.91k hàng. README/dataset card đang rỗng theo trang được xem. | Các lớp địa điểm du lịch, độ bao phủ thực tế chưa rõ. | Hugging Face dataset viewer/files. | Chưa thấy license/provenance rõ trong dataset card được kiểm tra. | **Không dùng cho items.csv hiện tại** cho tới khi rõ nguồn ảnh, quyền, ý nghĩa label và phạm vi. Có thể khảo sát riêng cho bài toán ảnh nếu sau này cần. |
| [ViHoRec paper](https://borowiecki.dev/pdf/2607.12946) | Dataset nghiên cứu khách sạn: interactions rating, hồ sơ reviewer giả danh, hotel catalogue và metadata giá/tiện ích/vùng. | Khách sạn Việt Nam ở nhiều thành phố, không phải POI/hoạt động. | Bài báo/repository được tác giả mô tả; kiểm tra license và điều kiện dữ liệu trước tái dùng. | Cần thẩm tra repository và quyền dữ liệu nền tảng. | **Không ghép ratings khách sạn vào danh mục điểm tham quan**; chỉ tham khảo cách thiết kế benchmark/split. |

Các trang đã khảo sát là bằng chứng về khả năng/điều kiện nguồn, không có dữ liệu thật nào được tải hoặc xác minh từng bản ghi trong nhiệm vụ này.

## 3. Phương pháp bao phủ toàn quốc

Đề xuất lấy mẫu phân tầng theo **vùng × tỉnh/thành × category**, sau đó chọn điểm cụ thể dựa trên nguồn có thể kiểm chứng. Chọn đơn vị địa lý theo địa giới hiện hành, nhưng thêm `admin_area_name_at_source`/alias để không làm mất cách ghi cũ trong dataset.

Không phân bổ đều tuyệt đối theo tỉnh vì 100–150 item không đủ đại diện mọi tỉnh và mọi loại hình. Mục tiêu là cân bằng ba miền, có điểm nổi bật quốc gia, có tỉnh ít được nhắc đến và có category hiếm; không chọn 5 địa điểm mỗi tỉnh khi dữ liệu không đạt chất lượng.

### Phân bổ đề xuất cho 120 item (mục tiêu, chưa thu thập)

| Vùng | Số item mục tiêu | Category ưu tiên |
|---|---:|---|
| Miền Bắc | 42 | Núi/rừng/công viên, biển/đảo, di sản-lịch sử, tâm linh, ẩm thực, trekking/mạo hiểm |
| Miền Trung | 40 | Biển/đảo, di sản-văn hóa, hang động/thiên nhiên, ẩm thực, tâm linh, vui chơi/nghỉ dưỡng |
| Miền Nam | 38 | Sông nước/đồng bằng, biển/đảo, đô thị/ẩm thực, thiên nhiên, di sản-tâm linh, giải trí/nghỉ dưỡng |
| **Tổng** | **120** | — |

### Ma trận vùng × category (120 item)

| Vùng \ category | Thiên nhiên | Biển | Văn hóa & lịch sử | Ẩm thực | Mạo hiểm | Giải trí | Nghỉ dưỡng | Tâm linh | Tổng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Miền Bắc | 10 | 4 | 8 | 4 | 5 | 3 | 3 | 5 | 42 |
| Miền Trung | 7 | 8 | 8 | 4 | 4 | 3 | 4 | 2 | 40 |
| Miền Nam | 8 | 5 | 5 | 6 | 3 | 4 | 4 | 3 | 38 |
| **Tổng** | **25** | **17** | **21** | **14** | **12** | **10** | **11** | **10** | **120** |

Đây là **phân bổ thiết kế**, không phải thống kê thực tế về số lượng/độ phổ biến điểm đến. Category đa nhãn: một item có thể thuộc nhiều category; trong bảng mỗi item được gán một category chính để kiểm soát quota, còn tags lưu các nhãn phụ. Nếu chọn 100 hoặc 150, co giãn quota theo tỷ lệ rồi làm tròn và rà soát tối thiểu từng vùng/category.

Quy tắc chọn tỉnh: bảo đảm có đại diện các tiểu vùng địa lý và loại hình riêng; tránh để các trung tâm nổi tiếng chiếm phần lớn quota; ưu tiên các bản ghi có thể xác minh nguồn và trường lõi. Lập danh sách ứng viên trước, chấm completeness/provenance, sau đó chọn; không lấy quota làm lý do điền dữ liệu thiếu.

## 4. Schema `items.csv`

Quy ước: UTF-8; một dòng là một POI/hoạt động có thể gợi ý độc lập. Đơn vị tiền VND; thời lượng phút; tọa độ WGS84 thập phân. Danh mục enum lưu trong data dictionary để nhất quán.

| Trường | Phân loại | Kiểu/đơn vị | Quy tắc |
|---|---|---|---|
| `item_id` | Bắt buộc, định danh | string | ID nội bộ ổn định, không tái dùng. |
| `name` | Bắt buộc | string | Tên chuẩn hiển thị; tên nguồn/alias lưu riêng nếu khác. |
| `category` | Bắt buộc | enum | Category chính trong taxonomy được kiểm soát. |
| `subcategory` | Tùy chọn | enum/string | Có thể null khi nguồn không đủ. |
| `province` | Bắt buộc | string/ID | Đơn vị cấp tỉnh theo phiên bản địa giới đã chốt; dùng null nếu chưa xác minh chứ không đoán. |
| `district` | Tùy chọn | string/ID | Có thể null; lưu phiên bản địa giới. |
| `address` | Tùy chọn | string | Chỉ ghi nếu nguồn hỗ trợ. |
| `description` | Tùy chọn | string | Tự viết tóm tắt fact-based hoặc dùng nội dung có quyền; ghi nguồn. |
| `tags` | Tùy chọn | JSON array/string chuẩn | Nhiều nhãn phụ theo taxonomy; không nhét nhận định không rõ nguồn. |
| `ticket_cost_min`, `ticket_cost_max` | Tùy chọn | integer VND | Giá vé riêng, tính theo đối tượng/loại vé cần ghi chú ở `price_basis`; null khi không có giá xác minh. |
| `avg_cost_estimate` | Tùy chọn/có thể tính | integer VND/người/ngày hoặc lần | Ước tính chi phí trải nghiệm/chuyến đi, không đồng nghĩa vé. Chỉ tính từ cấu phần và giả định công khai; nếu chưa có thì null. |
| `duration_min`, `duration_max` | Tùy chọn | integer phút | Khoảng thời gian tham quan; không suy từ khoảng cách. |
| `season` | Tùy chọn | JSON array/months | Chỉ dùng khi có nguồn/nhãn biên tập có phương pháp. |
| `opening_hours` | Tùy chọn | string/JSON | Theo nguồn và ngày xác minh; null nếu không rõ. |
| `rating`, `rating_count` | Tùy chọn | float/integer | Chỉ một nguồn rating cho mỗi trường kèm nguồn, thang điểm và thời điểm; không so sánh thang khác nhau. Khuyến nghị đưa rating theo nguồn vào bảng riêng. |
| `latitude`, `longitude` | Bắt buộc để đưa vào tính khoảng cách/map; nếu chưa có thì item có thể ở trạng thái chờ | float WGS84 | Phải có nguồn và kiểm tra nằm trong lãnh thổ/đúng địa điểm; không nội suy tùy tiện. |
| `indoor_outdoor` | Tùy chọn | enum | `indoor`, `outdoor`, `mixed`, `unknown`. |
| `difficulty` | Tùy chọn | enum | Dùng taxonomy theo hoạt động; áp dụng chủ yếu cho trekking/mạo hiểm. |
| `best_time` | Tùy chọn | enum/string | Ngày/đêm/bình minh/mùa… chỉ khi có căn cứ. |
| `weather_dependency` | Tùy chọn | enum | `low`, `medium`, `high`, `unknown`, cần định nghĩa và nguồn/nhãn biên tập. |
| `status` | Bắt buộc | enum | `active`, `temporarily_closed`, `permanently_closed`, `unknown`. Không có xác minh gần đây thì `unknown`. |
| `last_verified_at` | Bắt buộc | date ISO | Ngày kiểm tra lần cuối; không thay bằng ngày scrape chung. |
| `source` | Tùy chọn tương thích | string | URL/ID nguồn chính để hiển thị nhanh; nguồn đầy đủ nằm trong `item_sources.csv`. |

**Bắt buộc tối thiểu để nhận vào catalog:** ID, tên, category, tỉnh/thành, trạng thái, ngày xác minh và ít nhất một nguồn có quyền sử dụng phù hợp. Tọa độ cần có trước khi dùng feature khoảng cách; giá, giờ, rating, thời lượng có thể null. Tách tên và địa giới lịch sử trong bảng alias/provenance nếu cần.

Nên bổ sung `data_quality_status`, `admin_area_version`, `price_basis`, `currency`, `rating_source`, `rating_scale`, `rating_as_of` hoặc chuyển các trường nguồn cụ thể sang bảng phụ để tránh trộn dữ liệu không đồng nhất.

## 5. Schema `item_sources.csv`

Một dòng cho **một item × nguồn × trường/nhóm trường** (có thể nhiều dòng trên item):

| Trường | Ý nghĩa |
|---|---|
| `item_id` | Khóa tham chiếu tới `items.csv`. |
| `source_id` | ID nguồn trong registry. |
| `source_name`, `source_url` | Tên nguồn và URL cụ thể của bản ghi/trang. |
| `source_record_id` | OSM element ID, Wikidata QID, ID dataset hoặc null. |
| `fields_supported` | Trường nào được lấy/đối chiếu từ nguồn này. |
| `observed_value` | Tùy chọn; giá trị gốc cần audit, không nhất thiết đưa ra bản phát hành. |
| `license` | Giấy phép/điều khoản áp dụng cho trường hoặc nội dung đó. |
| `attribution_text` | Văn bản ghi công theo yêu cầu. |
| `access_method` | `download`, `api`, `manual`, `provided`, v.v. |
| `accessed_at`, `last_verified_at` | Thời điểm truy cập và xác minh. |
| `valid_from`, `valid_to` | Khoảng hiệu lực nếu nguồn cung cấp hoặc dữ liệu thay đổi. |
| `confidence`, `verification_status` | Mức tin cậy và `verified`, `needs_review`, `conflict`, `unverified`. |
| `notes` | Ghi chú quyền, mâu thuẫn, phương pháp chuẩn hóa. |

Giữ `source_registry.csv` riêng nếu nhiều bản ghi dùng lại cùng metadata nguồn (đơn vị, license URL, điều khoản, loại nguồn). Không lưu nội dung có bản quyền trong `observed_value` nếu quyền không cho phép; chỉ lưu link, trích dẫn ngắn cần thiết hoặc fingerprint/ghi chú.

## 6. Schema và quy tắc synthetic data

### `users.csv`

200 hồ sơ mô phỏng; không có dữ liệu cá nhân thực.

| Trường | Bắt buộc? | Ghi chú |
|---|---:|---|
| `user_id` | Có | ID giả lập ổn định, ví dụ U0001. |
| `data_origin` | Có | Luôn `synthetic`. |
| `preferred_categories` | Có | Multi-label, phân bố không đồng nhất. |
| `preferred_locations` | Có | Một hoặc nhiều vùng/tỉnh ưa thích; một nhóm có lựa chọn `anywhere`. |
| `budget_level` | Có | `low`, `medium`, `high`; thêm `budget_vnd_per_day` synthetic nếu cần constraint. |
| `preferred_duration_days` | Có | Giá trị trong khoảng hợp lý do nhóm định nghĩa và ghi trong config. |
| `travel_style` | Có | Ví dụ `relaxed`, `family`, `adventure`, `culture`, `foodie`, `budget`; có thể đa nhãn. |
| `profile_seed` | Có trong metadata mô phỏng | Seed hoặc profile archetype để tá पुन: tạo dữ liệu; không cần dùng làm feature mô hình. |

Tạo archetype có tỷ trọng khác nhau: thiên nhiên, biển, văn hóa/lịch sử, ẩm thực, mạo hiểm, nghỉ dưỡng/giải trí, tâm linh; đồng thời lấy chéo mức ngân sách, thời lượng và vùng quan tâm. Phân bố đa sở thích, không gán mỗi người đúng một nhóm. Dùng mixture probabilities thay vì quota cứng để hồ sơ đa dạng. Tỷ trọng cụ thể cần lưu trong config và sensitivity analysis, không được coi là khảo sát dân số thật.

### `interactions.csv`

Mỗi hàng là một sự kiện theo thời gian; tổng mục tiêu 5.000–15.000.

| Trường | Bắt buộc? | Ghi chú |
|---|---:|---|
| `event_id` | Có | ID sự kiện duy nhất. |
| `user_id`, `item_id` | Có | Tham chiếu profile/item. |
| `event_type` | Có | `view`, `like`, `save`, `visit`, `rating`. |
| `event_value` | Có với rating | Điểm rating rời rạc/ordinal trong thang đã định; null cho event khác. |
| `event_time` | Có | Thời gian synthetic, ISO-8601; timestamp không đại diện lịch sử thực. |
| `data_origin` | Có | Luôn `synthetic`. |
| `session_id`, `simulation_seed`, `generator_version` | Nên có | Dùng tái lập và phân tích. |

#### Sinh sự kiện có nhiễu, không hoàn hảo

1. Tạo latent preference theo user-category, vùng, ngân sách, thời lượng và style bằng xác suất/profile weights khác nhau.
2. Với mỗi user-session, tạo context chuyến đi (vùng/điểm xuất phát giả lập, số ngày, ngân sách). Candidate được lấy từ nhiều khu vực, không chỉ item phù hợp.
3. Sinh xác suất view từ tổng điểm có trọng số giữa độ hợp category, vùng/khoảng cách, affordability, duration fit, style fit và popularity prior. Chuẩn hóa popularity (log/count prior có smoothing) để không áp đảo các sở thích khác.
4. Thêm biến thiên ngẫu nhiên ở cả lựa chọn và thứ tự; thêm một phần “serendipity” có xác suất công bố để user chọn item ngoài sở thích chính. Tạo bất đồng giữa sessions của cùng user.
5. Sinh funnel có điều kiện: view là phổ biến nhất; like/save thấp hơn view; visit thấp hơn và phụ thuộc độ khả thi/kế hoạch; rating chỉ phát sinh ở một phần visit/view, không sinh độc lập đồng đều. Chốt xác suất trong config, chạy nhiều seed và kiểm tra tỷ lệ sự kiện.
6. Rating dựa trên latent satisfaction có nhiễu và thang ordinal (ví dụ 1–5), có bias nhẹ theo user và item/context; không đặt rating bằng score recommender, không cho mọi item tốt một rating cao. Cho phép ngoại lệ: user thích item ngoài category chính và không thích item có score cao.
7. Tránh deterministic rules: không để category match đồng nghĩa với like; affordability không quyết định mọi lựa chọn; popularity chỉ là prior. Sinh missing/negative implicit outcomes bằng cơ chế exposure: chỉ xem “không tương tác” là negative nếu item đã được đưa vào exposure set, không thì coi là unknown.
8. Lưu tệp cấu hình tạo dữ liệu, seed, phiên bản generator, tham số và thống kê marginal/joint để báo cáo. Không ghi synthetic như real ở tên, dashboard hoặc kết luận.

#### Split và tránh leakage

- Chia theo thời gian sự kiện trong mỗi user: train sớm, validation tiếp theo, test cuối. Chỉ đánh giá user đủ lịch sử theo tiêu chí công bố; giữ thêm nhóm cold-start riêng.
- Seed/sampling tạo profile và interactions phải được tạo trước split nhưng generator metadata không làm feature. Không đưa latent true-preference, archetype hoặc propensity sinh vào model; chúng chỉ dùng ground-truth phân tích riêng.
- Popularity, chuẩn hóa, vocabulary, imputation và feature thống kê fit trên train בלבד.
- Candidate test phản ánh thời điểm dự đoán; loại khỏi feature mọi sự kiện tương lai. Lưu exposure để negatives có ý nghĩa.
- Với item cold-start, giữ một tập item không xuất hiện trong train interactions và chỉ cho dùng metadata có sẵn ở thời điểm split.
- Báo cáo rõ mô phỏng kiểm tra khả năng pipeline và behavior theo giả định, không chứng minh hiệu quả với du khách thật.

## 7. Tính khả thi quy mô và bốn phương pháp

Với 200 users × 100–150 items, 5k–15k events tương đương density danh nghĩa khoảng **16,7%–75%** nếu mọi event là cặp user-item khác nhau; nhưng event log có thể có nhiều loại event lặp cùng cặp, nên ma trận user-item hiệu dụng thưa hơn đáng kể. Đây là phép tính từ quy mô mục tiêu, không phải số liệu hiện có. Khoảng 25–75 distinct user-item pair/user trước trùng sự kiện là mục tiêu khả dĩ nhưng phải đo sau khi generator được chốt.

- **Popularity-based:** dễ làm baseline; nếu synthetic popularity prior được dùng khi sinh thì baseline được lợi theo thiết kế. Cần kiểm tra cả popularity prior khác với popularity train/test.
- **Content-based:** chạy được khi items có tags/category/địa lý/chi phí đủ; cold-start item tốt hơn. Rủi ro synthetic labels sinh từ chính content features làm content-based thắng giả tạo. Cần held-out noise/serendipity và stress scenario.
- **Collaborative filtering:** có thể chạy thử thuật toán neighborhood/factorization, nhưng 200 users và 100–150 items là nhỏ; độ thưa, ít item/user và đồng nhất simulator làm metric dao động lớn. Không dùng một split duy nhất để kết luận.
- **Hybrid:** khả thi để so sánh, nhưng phải tránh chọn trọng số trên test và tránh tổng hợp lại các feature đã leak từ generator.

Khuyến nghị 5k–15k **events** không đồng nghĩa 5k–15k cặp độc lập. Đặt kiểm tra tối thiểu: unique user-item pairs, interactions/user, interactions/item, tỷ lệ user/item cô lập, độ phủ category, ma trận sparsity, tỷ lệ mỗi event type. Nếu nhiều user chỉ có vài pair sau dedup, tăng sessions/số pair mô phỏng hoặc giảm độ phức tạp của CF; không tăng số event lặp để làm dày giả tạo.

## 8. Kế hoạch QC và đánh giá

### QC catalog

- Schema/type/null/domain checks; ID duy nhất; category nằm trong taxonomy; tỉnh/thành hợp lệ theo phiên bản địa giới.
- Tọa độ trong miền hợp lệ, khớp tỉnh/địa danh và nguồn; giá không âm, min ≤ max; thời lượng dương; opening hours parseable nếu chuẩn hóa.
- Duplicate candidate theo tên chuẩn hóa + province + khoảng cách tọa độ + external IDs; xác nhận thủ công, giữ alias và không gộp chỉ bằng tên.
- Kiểm tra completeness theo vùng/category và trường; không bù dữ liệu thiếu bằng giá trị trung bình không căn cứ.
- Audit conflict/recency: giá, trạng thái, giờ mở cửa cần tuổi dữ liệu tối đa do nhóm quy định; hết hạn chuyển `needs_review`/`unknown`.
- License audit mỗi nguồn/cột; kiểm tra attribution và ODbL obligations trước khi phát hành.

### QC synthetic interactions

- Cặp khóa hợp lệ, event ID duy nhất, thứ tự thời gian hợp lý, `rating` có miền đúng; không rating ở sự kiện khác; tỷ lệ funnel nhất quán với config.
- Kiểm tra phân phối user archetype, category, popularity, region, budget, duration, event types; đo entropy và độ đa dạng danh sách.
- Đánh giá độ nhạy nhiều seed và nhiều mức noise/serendipity; nếu cùng mô hình luôn thắng ở mọi seed và noise, xem lại generator để tránh thiên vị.
- Kiểm tra mức sparsity trên unique pairs, cold-start user/item, item không xuất hiện, user ít lịch sử.

### Metrics và giao thức

- `Recall@K`, `NDCG@K` cho relevance top-K; định nghĩa rõ positives (ví dụ like/save/visit hoặc rating ngưỡng) và trọng số implicit/explicit.
- `Coverage`: tỷ lệ item catalog từng được gợi ý; báo thêm catalog coverage theo vùng/category.
- `Diversity`: intra-list dissimilarity/category coverage; chốt công thức/taxonomy trước khi chạy.
- `Constraint Satisfaction`: tỷ lệ đề xuất thỏa ngân sách, vùng, thời lượng riêng và đồng thời; item thiếu cost/duration không được tính là chắc chắn thỏa.
- Baseline popularity, content, CF, hybrid dùng cùng user split, candidate set, K, lọc item đã xem và quy tắc constraint.
- Có validation để chọn tham số; test chỉ chạy một lần cuối sau khi khóa pipeline. Báo nhiều seed/interval và phân nhóm cold-start.
- Gắn kết luận “trên synthetic data theo simulator version/assumptions”; không tuyên bố dự đoán hành vi du khách thực.

## 9. Rủi ro chất lượng và quyết định cần chốt

1. **Kaggle schema/license chưa xác minh:** audit file và license trước khi nhập bất cứ bản ghi nào.
2. **Tái sử dụng website chính thức:** Vietnam.travel hiện cấm scraping và tái sử dụng khi chưa có chấp thuận; cần dựa vào nguồn mở/được phép hoặc xin phép.
3. **OSM không đồng đều:** thiếu giờ/địa chỉ/tags và độ phủ vùng xa; cần kiểm chứng, không coi trống là không có tính năng.
4. **Thông tin thay đổi:** giá, lịch mở cửa, tình trạng hoạt động cần ngày xác minh và quy trình hết hạn.
5. **Địa giới 2025:** chuẩn hóa theo 34 đơn vị hiện hành nhưng giữ tên cũ/source labels; cần chọn mã/danh mục authoritative và version.
6. **Rating không tương thích:** chỉ giữ rating nếu có nguồn, thang điểm, count và ngày chụp; nếu không thì bỏ khỏi core catalog.
7. **License hỗn hợp:** ODbL, CC BY và nội dung “all rights reserved” không thể gộp mà bỏ provenance; cần rà soát chia sẻ alike và quyền nội dung từng nguồn.
8. **Simulator bias:** synthetic feedback không thay ground truth người thật; cần công khai giả định, seed, độ nhiễu và hạn chế kết luận.
9. **Phân bổ:** bảng 120 item là quota thiết kế, không dựa vào thống kê chính thức về sức hút; cần người thực hiện duyệt taxonomy và phân bổ.

Quyết định nên chốt trước giai đoạn thu thập: (a) chọn target là 120 hay khoảng khác; (b) chỉ nhập text/data được cấp phép hay xin phép cổng du lịch; (c) chốt taxonomy và địa giới 34 tỉnh/thành; (d) định nghĩa relevance/event weights và budget/duration contexts cho simulator; (e) rating có cần thiết không khi không có nguồn tương thích.

## 10. Kế hoạch giai đoạn

1. Chốt quota, taxonomy, nguồn ưu tiên và chính sách license.
2. Audit schema/license Kaggle và repo CC BY trước khi nhập; lập nguồn registry.
3. Sau xác nhận, tải OSM Vietnam extract từ provider phù hợp hoặc truy vấn nhỏ hợp lệ; lọc POI cục bộ và ghi timestamp/license.
4. Lập candidate catalog, xác minh thủ công tên/địa bàn/tọa độ và thêm item_sources; chỉ bổ sung giá/giờ từ nguồn được phép.
5. Chạy QC, xử lý alias/duplicate, đóng băng phiên bản catalog.
6. Chốt simulator parameters, sinh users/interactions synthetic tái lập được, audit sparsity/exposure/noise.
7. Khóa split/metrics; sau đó mới triển khai bốn recommender và đánh giá.

**Dừng ở kế hoạch này. Chưa thu thập/tải dữ liệu, chưa tạo CSV hay triển khai mô hình.**

---

## 11. Audit nguồn ứng viên (Task 03)

Ngày kiểm tra: 2026-12-02. Audit A được thực hiện bằng cách đọc CSV công khai qua raw URL và phân tích nội dung trong bộ nhớ; không lưu file dataset vào workspace. Không tải OSM extract, không chạy truy vấn Wikidata quy mô lớn và không scrape website điểm tham quan.

### 11.1 Nguồn A — GitHub Vietnam Travel Recommendation System

- Repository: [HongTin2104/VietNam-Travel-Recommendation-System](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System)
- File dữ liệu thực tế: [`data/processed/places.csv`](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/main/data/processed/places.csv); nguồn gốc theo dataset card là `data/DataSet.xlsx`, đã xử lý bởi script trong repo.
- Đọc CSV qua raw URL công khai, không ghi tệp xuống dự án. Kết quả hiện tại: **315 dòng dữ liệu, 9 cột**, đúng 315 bản ghi theo số dòng GitHub hiển thị. Các cột CSV đều được đọc thành chuỗi; ép kiểu theo mô tả dataset card: `id` integer, `rating` float, các trường còn lại text (các danh sách/tags cũng đang là chuỗi phân cách dấu phẩy).
- Cột thực tế: `id`, `name`, `province`, `old_province`, `region`, `description`, `rating`, `keywords`, `image_url`.
- Có **34 giá trị `province` hiện hành** và **63 giá trị `old_province`**. Phân bổ mới ghi trong dataset card: 11 đơn vị có 5 bản ghi, 17 đơn vị có 10, 6 đơn vị có 15. Mã chuyển đổi cũ→mới nằm tại [`scripts/province_mapping.py`](https://github.com/HongTin2104/VietNam-Travel-Recommendation-System/blob/main/scripts/province_mapping.py), tác giả ghi căn cứ Nghị quyết 202/2025/QH15; có thể dùng như mapping tham khảo sau khi đối chiếu danh mục chính thức và bản ghi.
- Thiếu rỗng trong CSV: `name` 0/315; `description` 0/315; `keywords` **100/315 (31,75%)**; `rating` **1/315 (0,32%)**; `image_url` 6/315 (1,90%); các cột `id`, `province`, `old_province`, `region` không có ô rỗng trong phép kiểm tra này.
- **Không có cột category hoặc subcategory**: không thể tính tỷ lệ thiếu category dưới dạng null; category cần được bổ sung/biên tập từ tags hoặc nguồn khác, có ghi phương pháp và confidence. `keywords` trống không đồng nghĩa đã biết item không thuộc category nào.
- Duplicate/name audit: có 5 tên xuất hiện hai lần (`Thiền Viện Trúc Lâm`, `Bãi biển Mỹ Khê`/biến thể hoa-thường, `Động Thiên Cung`, `Hồ Dầu Tiếng`, `Cầu Mỹ Thuận`). Không có dòng trùng hoàn toàn theo tổ hợp `name + province + description` trong phép kiểm tra hiện tại. Đây là **ứng viên trùng tên**, không phải 5 duplicate chắc chắn: địa bàn khác nhau và một số có thể là điểm khác nhau/liên tỉnh; không tự động gộp.
- Lỗi cụ thể kiểm tra được: ID 290 mang `province=Hà Tĩnh`, nhưng mô tả ghi “Đèo Ngang (Quảng Bình)” và nói nối hai tỉnh; cần xác minh vị trí POI/đoạn đèo chứ không tự sửa. Dataset card còn nêu ID 60 có thể nhầm tên Hồ Ba Bể với mô tả hồ nước mặn ở Ninh Thuận; đây là cảnh báo có sẵn nhưng phép rà soát CSV lần này chưa xác nhận thêm ngoài mô tả gắn cờ, nên phải đánh dấu kiểm tra tay trước nhập. ID 304 và ID 98 cũng được card nêu là có bất nhất/đụng tên liên quan Vườn cò Tân Long; giữ trạng thái `needs_review` tới khi đối chiếu nguồn độc lập.
- Rating: 314 giá trị parse được trong khoảng thang dự kiến 0–5, 1 null; không có `rating_count` hoặc nguồn rating ở từng dòng. Dataset card nói ratings thu từ các nguồn khác nhau và **không so sánh trực tiếp được**, vì vậy không dùng làm target/feature thống nhất nếu chưa truy về nguồn, thang và ngày.
- Địa giới: ánh xạ 63 → 34 có thể dùng về mặt cấu trúc; kiểm tra mẫu bằng mapping cho thấy Bắc Kạn→Thái Nguyên, Bắc Giang→Bắc Ninh, Quảng Bình→Quảng Trị, Quảng Nam→Đà Nẵng, Bình Dương và Bà Rịa–Vũng Tàu→TP.HCM, Sóc Trăng/Hậu Giang→Cần Thơ, Yên Bái→Lào Cai. Đây chỉ là mapping cấp tỉnh, không xác định vị trí thực tế bên trong tỉnh mới và không tạo được `district` (địa giới cấp huyện đã thay đổi/bỏ trong cấu trúc mới).
- License: dataset card ghi **text data** trong `DataSet.xlsx` và `processed/places.csv` theo CC BY 4.0; cho phép dùng/chỉnh sửa với attribution và điều kiện CC BY. Ảnh **không** thuộc dataset; chỉ có URL tham chiếu, quyền ảnh thuộc bên thứ ba. Không tải, đóng gói hoặc phát hành ảnh chỉ dựa trên license của CSV. Nên lưu attribution/license và URL card/commit cùng dữ liệu.

#### Đối chiếu A với schema `items.csv`

Quy ước tỷ lệ: số liệu chính xác chỉ tính cho cột có trong CSV. Với trường tổng hợp/suy diễn không có cột tương ứng, tỷ lệ là “không áp dụng/chưa audit”, không phải 0%. `province` 315/315 có giá trị; `latitude` và `longitude` không có cột CSV nhưng có thể đối chiếu từ OSM/Wikidata.

| Field | Có dữ liệu? | Tỷ lệ có dữ liệu | Chất lượng | Có thể sử dụng? |
|---|---|---:|---|---|
| `item_id` | Có, `id` | 315/315 (100%) | Số thứ tự dòng nguồn, không bảo đảm ổn định khi nguồn đổi | Có thể dùng làm `source_record_id`; tạo ID nội bộ riêng. |
| `name` | Có trực tiếp | 315/315 | Đầy đủ, nhưng có tên lặp khác tỉnh và cần xác minh lỗi tên | Có, sau kiểm tra candidate duplicate. |
| `category` | Không có cột | N/A | Không thể suy category chính thức chỉ từ tên | Bổ sung qua taxonomy + kiểm duyệt/tag/nguồn khác. |
| `subcategory` | Không | N/A | Không có | Null tới khi có căn cứ. |
| `province` | Có trực tiếp, đơn vị mới | 315/315 | Đủ về mặt chuỗi; một số bản ghi mô tả mâu thuẫn/địa điểm liên tỉnh cần soát | Dùng để nhóm sơ bộ, chưa coi là tọa độ/địa chỉ xác minh. |
| `district/historical_district` | Không | N/A | Không có | Nguồn khác/manual; không suy từ tên tỉnh. |
| `address` | Không | N/A | Không có | Bổ sung nếu nguồn cho phép. |
| `description` | Có trực tiếp | 315/315 | Ngắn, median 148 ký tự theo card; có bất nhất và không đồng đều | Có thể dùng text CC BY sau attribution, nhưng rà soát fact và provenance. |
| `tags` | Có dạng `keywords` | 215/315 (68,25%) có; 100 trống | Văn bản phân cách dấu phẩy, không taxonomy chuẩn; có lỗi chính tả/thẻ không nhất quán | Có thể làm ứng viên tag sau chuẩn hóa và audit thủ công. |
| `ticket_cost_min` | Không | N/A | Không có | Null; cần nguồn giá vé được xác minh. |
| `ticket_cost_max` | Không | N/A | Không có | Null; cần nguồn giá vé được xác minh. |
| `avg_cost_estimate` | Không | N/A | Không có | Null; không suy từ rating/description. |
| `duration_min` | Không | N/A | Không có | Null. |
| `duration_max` | Không | N/A | Không có | Null. |
| `season` | Không | N/A | Không có | Null. |
| `opening_hours` | Không | N/A | Không có | Null. |
| `rating` | Có trực tiếp | 314/315 (99,68%) parse được | Không đồng nhất nguồn/thang/thời điểm; card xác nhận không comparable | Không dùng chung làm điểm relevance; chỉ giữ trong staging kèm nguồn chưa rõ và không đưa vào core. |
| `rating_count` | Không | N/A | Không có | Null. |
| `latitude` | Không trong CSV | 0 cột trực tiếp | Chưa đối chiếu trong audit | Bổ sung từ OSM/Wikidata nếu khớp entity được xác minh. |
| `longitude` | Không trong CSV | 0 cột trực tiếp | Chưa đối chiếu trong audit | Như latitude. |
| `indoor_outdoor` | Không | N/A | Không có | Null hoặc gán nhãn biên tập có phương pháp, không giả là dữ liệu nguồn. |
| `difficulty` | Không | N/A | Không có | Null. |
| `best_time` | Không | N/A | Không có | Null. |
| `weather_dependency` | Không | N/A | Không có | Null. |
| `status` | Không | N/A | Không có, trạng thái hiện hành chưa kiểm tra | `unknown` đến khi kiểm chứng. |

### 11.2 Nguồn B — Kaggle Vietnam Tourism V2

- URL: [kaggle.com/datasets/vuonglsts/vietnam-tourism-v2](https://www.kaggle.com/datasets/vuonglsts/vietnam-tourism-v2).
- Kaggle API metadata công khai truy cập được khi audit (không tải archive): tên `vietnam_tourism_v2`; description cho biết đây là tập **Hỏi–Đáp du lịch tiếng Việt**, định dạng JSON, chia `train` và `valid`, các chủ đề gồm văn hóa/lịch sử, điểm nổi tiếng, ẩm thực và mẹo du lịch. API trả `lastUpdated=2025-10-13`, dung lượng metadata ở endpoint view 9,943,241 bytes và ở kết quả list 1,712,258 bytes (không nhất quán giữa hai endpoint); do đó **không dùng kích thước đó như kích thước đã tải xác nhận**.
- License metadata được Kaggle trả về: **“Database: Open Database, Contents: © Original Authors”**. Đây không phải CC0/CC BY blanket license cho nội dung; cần xác minh quyền của nội dung gốc trước tái phân phối/tạo phái sinh. Metadata API `view` không trả danh sách file (mảng `files` rỗng); endpoint tải không xác thực thử bằng HEAD trả 404. Vì vậy ở lần này **không truy cập được file thực tế**.
- Chưa xác minh tên file, schema JSON thực tế, dòng/record count, kiểu dữ liệu, missing, tỉnh/thành, duplicate, nguồn từng context/answer. Không suy diễn cột hoặc tỷ lệ thiếu. Dataset được mô tả là QA, nên có vẻ không cùng mục tiêu POI catalog; kết luận này dựa vào metadata mô tả, không phải audit nội dung JSON.
- Quyết định: **không dùng Kaggle làm nguồn `items.csv` trong trạng thái hiện tại**. Chỉ xem xét riêng nếu sau này truy cập được archive, kiểm tra license/provenance và tìm thấy record cấu trúc POI hữu ích. Có thể cân nhắc cho tác vụ QA/RAG ngoài phạm vi recommender catalog.

#### Đối chiếu B với schema `items.csv`

Toàn bộ tỷ lệ field-level: **chưa xác minh**, do không truy cập được file. Không hiểu “chưa xác minh” thành thiếu 100% trong dữ liệu thực.

| Field | Có dữ liệu? | Tỷ lệ có dữ liệu | Chất lượng | Có thể sử dụng? |
|---|---|---|---|---|
| `item_id` | Chưa xác minh | Chưa xác minh | Chưa đọc file | Chưa. |
| `name` | Chưa xác minh | Chưa xác minh | Metadata chỉ nói QA, không xác nhận cột tên item | Chưa. |
| `category` | Chưa xác minh | Chưa xác minh | Topics mô tả không đồng nghĩa field category | Chưa. |
| `subcategory` | Chưa xác minh | Chưa xác minh | Chưa đọc file | Chưa. |
| `province` | Chưa xác minh | Chưa xác minh | Metadata nêu một số ví dụ địa điểm, không coverage | Chưa. |
| `district/historical_district` | Chưa xác minh | Chưa xác minh | Chưa đọc file | Chưa. |
| `address` | Chưa xác minh | Chưa xác minh | Chưa đọc file | Chưa. |
| `description` | Context/answer được mô tả ở metadata; schema exact chưa xác minh | Chưa xác minh | QA text có thể không phải mô tả item và có thể chứa thông tin nguồn/niên đại không rõ | Chỉ xem xét sau khi đọc JSON và quyền rõ; không nhập trực tiếp. |
| `tags` | Chủ đề được mô tả ở mức dataset; field tags chưa xác minh | Chưa xác minh | Chưa thể dùng làm taxonomy | Chưa. |
| `ticket_cost_min`, `ticket_cost_max`, `avg_cost_estimate` | Chưa xác minh | Chưa xác minh | Không thể kết luận từ description | Không điền. |
| `duration_min`, `duration_max`, `season`, `opening_hours` | Chưa xác minh | Chưa xác minh | Không thể kết luận từ description | Không điền. |
| `rating`, `rating_count` | Chưa xác minh | Chưa xác minh | Không được mô tả là review dataset | Không điền. |
| `latitude`, `longitude` | Chưa xác minh | Chưa xác minh | Không được metadata xác nhận | Không dùng. |
| `indoor_outdoor`, `difficulty`, `best_time`, `weather_dependency`, `status` | Chưa xác minh | Chưa xác minh | Chưa đọc file | Không điền. |

### 11.3 Nguồn C — OpenStreetMap Vietnam / Geofabrik

- Trang extract: [Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html). Trang được kiểm tra hiển thị các định dạng: `vietnam-latest.osm.pbf` **319 MB**, `vietnam-latest-free.shp.zip` **697 MB**, `vietnam-latest-free.gpkg.zip` **715 MB**; thời điểm file cập nhật hiển thị gần thời điểm audit và PBF chứa dữ liệu tới khoảng một ngày trước đó. Các dung lượng là snapshot động, nên cần kiểm tra lại trước khi tải. **Không tải file trong Task 03.**
- Laptop Windows: khuyến nghị PBF rồi lọc cục bộ bằng [Osmium Tool](https://osmcode.org/osmium-tool/), công cụ có gói Windows/conda-forge và lọc theo tag; hoặc GPKG nếu workflow desktop GIS cần, nhưng ZIP lớn hơn gấp đôi. Không mở/parse PBF như văn bản. Kịch bản phù hợp là tải một bản snapshot PBF sau khi duyệt, kiểm tra checksum, filter tags locally thành subset nhỏ (nodes/ways/relations có `tourism`, `historic`, `leisure`, `natural`, `amenity` phù hợp), xuất/chuẩn hóa GeoJSON/CSV rồi kiểm tra hình học và attribution. Filter theo tag có thể cần bảo toàn node tham chiếu của ways/relations.
- Tag usefulness: `tourism=*`, `historic=*`, `leisure=*`, `natural=*`, `amenity=*`, `name=*`, `website=*`, `opening_hours=*`, `addr:*`, `wikidata=*` có thể hỗ trợ POI. Không phải mọi object đều là điểm tham quan; cần whitelist loại tag và loại bỏ cơ sở dịch vụ không phù hợp. OSM node thường có tọa độ điểm; way/area cần chuyển thành geometry/representative point có quy tắc, không gọi centroid là tọa độ lối vào.
- Chất lượng: có thể lấy location + tag đã được mapper nhập, nhưng completeness không đảm bảo, tagging biến thiên theo địa phương; `opening_hours`, `website`, tên địa phương hoặc `wikidata` có thể vắng/sai/cũ. Không có coverage/missing rates được tính trong Task 03 vì không tải extract. OSM không xác nhận giá vé, rating, duration, season hay status hiện tại một cách đầy đủ.
- License: ODbL; cần attribution OpenStreetMap contributors và ghi rõ dữ liệu sẵn theo ODbL. Khi phân phối cơ sở dữ liệu phái sinh/được chuyển đổi, rà soát nghĩa vụ share-alike; giữ nguồn và timestamp. Geofabrik cung cấp extract OSM, không biến dữ liệu thành license khác.

#### Đối chiếu C với schema `items.csv`

Tỷ lệ dưới đây là **khả năng có theo schema/tag**, không phải phần trăm đã đo trên extract Việt Nam. Mọi coverage thực nghiệm vẫn chưa audit vì không tải extract.

| Field | Có dữ liệu? | Tỷ lệ có dữ liệu | Chất lượng | Có thể sử dụng? |
|---|---|---|---|---|
| `item_id` | Có định danh OSM element (type + ID) | Chưa đo | Ổn định trong OSM nhưng không nên thay ID nội bộ; đối tượng có thể split/merge | Giữ `source_record_id`, tạo `item_id` nội bộ. |
| `name` | Có tag `name` và biến thể ngôn ngữ | Chưa đo | Phụ thuộc mapper; có thể đa ngôn ngữ/không tên | Dùng nếu tồn tại, kiểm tra alias. |
| `category` | Có thể map từ các tags phân loại | Chưa đo | Taxonomy OSM không trùng taxonomy recommender | Map bằng rule/version, lưu tag gốc và confidence. |
| `subcategory` | Suy từ value của tag | Chưa đo | Phụ thuộc loại feature | Có thể dùng sau mapping có kiểm duyệt. |
| `province` | Có thể suy qua spatial join với ranh giới phù hợp | Chưa đo | Không nhất thiết có tag hành chính trên mỗi item; ranh giới là nguồn/layer khác | Suy có quy tắc, ghi phiên bản boundary. |
| `district/historical_district` | Có thể spatial join nếu có boundary | Chưa đo | Dataset target hiện chốt cấp tỉnh; huyện khó do thay đổi địa giới | Bổ sung nếu cần, ghi vintage. |
| `address` | Có thể có `addr:*` | Chưa đo | Không đồng nhất; tourist POI hay thiếu số nhà/đường | Chỉ lưu các thành phần hiện có. |
| `description` | Không có mô tả du lịch chuẩn; có thể có `description=*` hiếm | Chưa đo | User-authored tag có ngôn ngữ/nguồn không đồng đều | Không phụ thuộc OSM để có description; không tự tạo từ tag mà không ghi là derived. |
| `tags` | Có trực tiếp | Chưa đo | Rich tags, nhưng từ vựng đa dạng | Rất hữu ích làm feature raw/categorical sau chuẩn hóa. |
| `ticket_cost_min`, `ticket_cost_max` | Có thể một số object có `fee`, `charge` | Chưa đo | Không đủ đảm bảo cấu trúc min/max, đơn vị/vé/đối tượng | Không dùng làm giá đáng tin nếu chưa xác minh. |
| `avg_cost_estimate` | Không chuẩn | Chưa đo | Không có định nghĩa chi phí chuyến đi | Không suy ra. |
| `duration_min`, `duration_max` | Có thể một số nơi có `duration`/`opening_hours` không đồng nghĩa thời gian tham quan | Chưa đo | Rất thiếu/không thống nhất | Không suy từ opening hours. |
| `season` | Có thể `seasonal=*` ở một số feature | Chưa đo | Không bao quát | Null nếu không có nguồn xác minh. |
| `opening_hours` | Tag có thể tồn tại | Chưa đo | Cú pháp có thể parse nhưng stale/missing | Chỉ dùng kèm nguồn và verified date. |
| `rating`, `rating_count` | Không phải field chuẩn của OSM POI | Không áp dụng/chưa đo | Không có review corpus chuẩn | Không sử dụng. |
| `latitude`, `longitude` | Có tọa độ node; way/relation là geometry | Chưa đo | Tốt cho bản đồ ở mức dữ liệu mapper; cần xử lý centroid/geometry | Dùng sau kiểm tra hình học và khớp entity. |
| `indoor_outdoor` | Có thể suy từ tags cụ thể | Chưa đo | Không có trường tổng quát chuẩn | Chỉ map khi rule rõ; nếu không null. |
| `difficulty` | Có tags difficulty cho hiking/cycling/skiing… | Chưa đo | Có ích cho một số hoạt động, thiếu ở nhiều POI | Có thể map theo activity-specific taxonomy. |
| `best_time` | Không có chuẩn tổng quát | Chưa đo | Không có | Null. |
| `weather_dependency` | Không có trực tiếp | Không áp dụng | Chỉ có thể suy diễn, rủi ro cao | Null hoặc nhãn derived riêng có phương pháp. |
| `status` | Một vài tags như `disused`, `abandoned`, `access` | Chưa đo | Không đồng nghĩa trạng thái đang mở | Chỉ cảnh báo/derive thận trọng; xác minh operator. |

### 11.4 Nguồn D — Wikidata

- Nguồn: [Wikidata](https://www.wikidata.org/), [SPARQL endpoint](https://query.wikidata.org/), [Data access guide](https://www.wikidata.org/wiki/Help:Linked_Data_Interface), [Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing).
- Có thể lấy QID, labels/tên, aliases, descriptions, statements `instance of`/`subclass of`, coordinate location (P625), administrative location (P131), external identifiers và sitelinks khi được khai báo. Các trường là statements cộng đồng, có thể thiếu, nhiều giá trị hoặc qualifiers/references; không có bảo đảm một POI có QID.
- Phù hợp đối chiếu entity khi đã có tên + vùng/tọa độ hoặc external ID. Không nối tự động theo tên đơn; yêu cầu candidate match có ít nhất hai tín hiệu độc lập (ví dụ tên chuẩn hóa + province/spatial distance + loại thực thể), sau đó rà soát trường hợp mơ hồ. QID là `source_record_id` hữu ích, không thay ID nội bộ.
- Structured data của Wikidata theo CC0. Khuyến nghị ghi nguồn dù CC0 không bắt buộc attribution. Text ở namespace khác có thể có license khác; không nhầm nội dung bài Wikipedia với structured data Wikidata.
- WDQS public service có giới hạn công bằng truy vấn; trang implementation công bố timeout 60 giây, processing budget theo client/IP và throttle khi vượt mức; có thể thay đổi. Dùng query nhỏ, giới hạn trường/địa lý, đặt timeout và User-Agent, cache có trách nhiệm; không chạy truy vấn toàn bộ trong audit.

#### Đối chiếu D với schema `items.csv`

Tỷ lệ coverage chưa đo; các mục “có thể” là khả năng trường của Wikidata, không phải khẳng định coverage cho 120 ứng viên.

| Field | Có dữ liệu? | Tỷ lệ có dữ liệu | Chất lượng | Có thể sử dụng? |
|---|---|---|---|---|
| `item_id` | Có QID cho entity đã được tạo | Chưa đo | Không phải mọi POI có item | Giữ làm external ID; tạo ID nội bộ. |
| `name` | Có label đa ngôn ngữ | Chưa đo | Có thể thiếu tiếng Việt, khác tên hiển thị hoặc nhiều alias | Dùng đối chiếu cùng nguồn khác. |
| `category` | Có thể suy từ P31/P279 | Chưa đo | Cây phân loại cộng đồng, có thể quá chung/nhiều lớp | Map sang taxonomy và giữ provenance. |
| `subcategory` | Có thể suy từ class cụ thể | Chưa đo | Chưa đồng nhất theo recommender taxonomy | Có thể map, review. |
| `province` | Có thể suy từ P131/location/admin entities | Chưa đo | Quan hệ có thể thiếu/cũ và phụ thuộc entity tỉnh | Dùng kiểm tra chéo, không thay nguồn hành chính authoritative. |
| `district/historical_district` | Có thể có administrative location | Chưa đo | Historical/territorial relations có thể phức tạp | Chỉ giữ nếu nguồn/định niên đại rõ. |
| `address` | Một số entity có street address | Chưa đo | Không đầy đủ | Bổ sung khi cần, đối chiếu. |
| `description` | Có thể có description ngắn | Chưa đo | Không phải nội dung du lịch đầy đủ, độ dài/ngôn ngữ biến đổi | Không thay description biên tập/nguồn chính. |
| `tags` | Không có tags recommender; có claims/classes/aliases | N/A | Có thể tạo features từ classes nhưng phải map | Dùng làm categorical/entity matching, không gọi là tags gốc. |
| `ticket_cost_min`, `ticket_cost_max`, `avg_cost_estimate` | Không phải thuộc tính phổ biến/chuẩn | Chưa đo | Khả năng thấp, không đáng tin cho giá vận hành | Null, cần website/operator. |
| `duration_min`, `duration_max`, `season`, `opening_hours` | Có thể vài claims đặc thù nhưng không chuẩn/đầy đủ | Chưa đo | Không nên kỳ vọng coverage | Null nếu chưa có chứng cứ. |
| `rating`, `rating_count` | Không phải rating visitor thống nhất | Không áp dụng | Không đại diện đánh giá thực | Không dùng. |
| `latitude`, `longitude` | Có tọa độ P625 | Chưa đo | Có thể tọa độ tâm vùng hoặc tọa độ sai/chưa cập nhật | Dùng đối chiếu; kiểm tra loại entity và sai số. |
| `indoor_outdoor`, `difficulty`, `best_time`, `weather_dependency`, `status` | Không chuẩn/không phổ biến | Chưa đo | Không thể dựa vào để điền | Null trừ khi có statement cụ thể và kiểm chứng. |

### 11.5 Kết luận kết hợp và khả năng đủ 120 items

- **Nguồn catalog ứng viên chính:** GitHub dataset CC BY 4.0 có thể tái sử dụng/chỉnh sửa phần text data với attribution, nhưng chỉ đủ làm seed danh sách tên, mô tả ngắn và keywords hiện có. Bản này có 315 record toàn quốc nên về số dòng vượt quota 120; có 34 tỉnh mới và 63 tỉnh cũ. Điều đó **không chứng minh** đủ 120 bản ghi đạt chuẩn chất lượng sau xác minh/loại khỏi catalog. Chọn tối đa 120 từ các record đã qua fact-check và category review.
- **Nguồn bổ sung không gian:** OSM PBF Vietnam (319 MB snapshot tại thời điểm xem) cho tag/geometry/address/opening_hours khi có; lọc cục bộ, không tải trong task này. Coverage thực tế chưa đo. Wikidata CC0 bổ sung QID, alias, class, coordinates khi match được.
- **Nguồn xác minh biến động:** website/đơn vị quản lý chính thức cho ticket cost, duration, opening hours, status; truy cập thủ công theo điều khoản, xin phép nếu tái sử dụng nội dung có bản quyền. Không scrape Vietnam.travel theo terms đang công bố.
- **Kaggle V2:** không dùng làm items catalog hiện tại; metadata mô tả QA và license nội dung gốc chưa cấp quyền tái sử dụng rõ. Chưa audit file nên không kết luận schema cụ thể.
- **Nguồn chỉ tham khảo:** JSON GitHub `TNTruong196/data_VietNamtour_v2_2026` chưa xác minh provenance/license; dùng để phát hiện ứng viên, không lấy giá/mô tả vào catalog như fact đã xác minh. Dataset ảnh `VN_Attractions` trên Hugging Face có dataset card rỗng theo lần xem; không dùng cho items hiện tại.
- **Không dùng:** Google Maps content để scrape/lưu thành dataset; chính sách Places hạn chế scraping/export/storing ngoài điều khoản API. Vietnam.travel scraping/republication cũng bị cấm nếu không có chấp thuận theo terms đang công bố.
- **Trường phải null nếu chưa có bằng chứng:** ticket costs, avg cost estimate, duration, season, opening hours, rating/count, best time, weather dependency, status, indoor/outdoor/difficulty (trừ khi source/tag cụ thể và rule được ghi); không tự nội suy. Category chỉ gán nếu có mapping/tag hoặc review được ghi rõ là nhãn biên tập.
- **Mâu thuẫn nguồn:** giữ mọi quan sát trong `item_sources`; ưu tiên website/operator cho giờ/giá/trạng thái có ngày kiểm tra; OSM/Wikidata cho tọa độ/alias chỉ sau entity match; dataset GitHub cho text có CC BY nhưng phải fact-check; nếu hai nguồn uy tín ngang nhau bất đồng, giữ null/`conflict` và rà soát thủ công, không lấy trung bình hoặc chọn theo tên gần giống.
- **Bao phủ 3 miền/8 category:** 315 dòng GitHub chia theo 34 đơn vị mới là đủ để tạo shortlist toàn quốc, nhưng source audit chưa chứng minh category coverage vì không có category field và 100 keywords rỗng. Cần kiểm tra thủ công tỷ lệ mỗi category trước khi chốt quota. OSM có tag categories rộng nhưng coverage VN chưa đo. Chưa thể cam kết đủ 120 record có coordinates + description/tags + đúng category.
- **Tọa độ:** có thể bổ sung cho nhiều POI từ OSM/Wikidata, nhưng chưa đo tỷ lệ match/độ chính xác. Dùng tọa độ chỉ khi match đúng entity; lưu phương pháp và confidence.
- **Giá/thời lượng:** đây là khoảng trống lớn nhất. A và Kaggle metadata không cung cấp chứng cứ trường này; OSM/Wikidata không đảm bảo. Giá vé/thời gian phải xác minh riêng từ operator; nếu không đủ thời gian hoặc quyền, để null và metric Constraint Satisfaction phải loại hoặc tính `unknown`, không tính là đạt.
- **Địa giới cũ/mới:** A có sẵn cả old/new province và mapping code; có thể chuẩn hóa tên cấp tỉnh theo Nghị quyết 202/2025/QH15, nhưng phải giữ `old_province` và kiểm tra địa điểm sát ranh giới. `district` không được bảo đảm và không nên dùng như khóa ghép.

### 11.6 Rà soát kế hoạch sau audit

1. Khởi đầu từ 315 rows GitHub chỉ để tạo shortlist; không đưa cả bộ rating vào recommender do nguồn rating không đồng nhất.
2. Trước khi gắn nhãn `category`, dùng taxonomy chung, lấy tags khi có, và có bước review; audit category distribution sau đó mới quyết định có đủ coverage cho ma trận mục tiêu 120 hay cần điều chỉnh.
3. Ở giai đoạn có xác nhận thu thập, lấy OSM snapshot, lọc tags offline bằng Osmium, giữ license/timestamp; đối chiếu entity với tên/tỉnh/QID và spatial distance. Mọi match mơ hồ chuyển `needs_review`.
4. Chưa lập trình pipeline hay tải dữ liệu ở Task 03. Bước cần người thực hiện xác nhận sau audit: có chấp nhận dùng text của GitHub theo CC BY 4.0 (kèm attribution và loại bỏ/không dùng ảnh) làm seed không; và có chấp nhận giá/giờ/thời lượng null khi không tìm được nguồn được phép không.
