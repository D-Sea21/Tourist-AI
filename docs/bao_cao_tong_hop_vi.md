# Vietnam Tourism Recommender

- **Đề tài:** Xây dựng và đánh giá hệ thống gợi ý địa điểm du lịch Việt Nam
- **Môn học / lớp:** [Điền thông tin]
- **Sinh viên thực hiện:** [Họ tên và mã sinh viên]
- **Giảng viên hướng dẫn:** [Điền thông tin]

## Tóm tắt

Đồ án xây dựng hệ thống gợi ý địa điểm du lịch Việt Nam dựa trên danh mục 116 địa điểm và 10.000 lượt tương tác mô phỏng của 200 hồ sơ. Hệ thống so sánh các phương pháp dựa trên độ phổ biến, nội dung, lọc cộng tác và mô hình kết hợp. Đánh giá sử dụng cách chia dữ liệu theo thời gian và xem NDCG@10 trên tập validation là tiêu chí chọn mô hình. Content-Based đạt NDCG@10 cao nhất trên validation (0,0927) và được tích hợp vào demo Streamlit. Trên tập test, Popularity theo số lượt đạt NDCG@10 cao nhất trong các cấu hình được báo cáo (0,0856). Kết quả phản ánh hành vi trong mô phỏng, quy mô danh mục và giao thức đánh giá của đồ án.

**Từ khóa:** hệ gợi ý, địa điểm du lịch, dữ liệu mô phỏng, Content-Based Filtering, đánh giá Top-K.

## 1. Bài toán và phạm vi

Mục tiêu là trả về danh sách K địa điểm được xếp hạng theo sở thích khai báo hoặc lịch sử tương tác. Sau khi áp dụng các bộ lọc phù hợp, ứng dụng hiển thị lý do gợi ý và thông tin giá vé nếu có nguồn. Quy trình gồm bốn phần: xây dựng danh mục, sinh và kiểm định tương tác mô phỏng, đánh giá mô hình, và triển khai bản trình diễn.

## 2. Xây dựng và kiểm định dữ liệu

### 2.1. Danh mục địa điểm

Catalog v4 có 116 địa điểm, gồm 42 ở miền Bắc, 36 ở miền Trung và 38 ở miền Nam. Danh mục gồm 46 địa điểm văn hóa, 29 thiên nhiên, 16 tâm linh, 15 biển, 9 giải trí và 1 ẩm thực. Mục tiêu ban đầu là 120 địa điểm. Bốn địa điểm còn thiếu thuộc chỉ tiêu miền Trung do chưa hoàn tất xác minh ứng viên đủ điều kiện. Trình kiểm tra catalog v4 báo 0 lỗi và 2 cảnh báo về giá từ nguồn thứ cấp thiếu ngày hiệu lực.

Năm địa điểm có thông tin giá vé, trong đó ba có giá bằng VND kèm nguồn đã kiểm tra và mốc hiệu lực được ghi nhận. 111 địa điểm chưa có giá vé. Dữ liệu về thời lượng và giờ mở cửa còn bỏ trống. Lớp thông tin bổ sung v5 giữ dấu vết nguồn và trạng thái xác minh phục vụ trình diễn. Xem [báo cáo catalog v4](final_catalog_report_v4.md) và [báo cáo lớp thông tin v5](catalog_v5_metadata_overlay_report.md).

### 2.2. Tương tác mô phỏng

Synthetic v2 dùng seed 42, 200 hồ sơ, 116 địa điểm và 10.000 sự kiện trong gần 12 tháng. Cơ chế chọn địa điểm dựa trên độ phù hợp với loại hình, vùng và các thuộc tính mô phỏng khác, kết hợp nhiễu. Có 97% lượt xem được lấy mẫu theo trọng số và 3% dành cho khám phá ngẫu nhiên. Các loại sự kiện được phân bổ theo tổng số đặt trước.

| Sự kiện | Số lượng | Cách sử dụng |
|---|---:|---|
| View | 6.000 | Ghi nhận tiếp xúc, áp dụng trong bộ lọc của Protocol B |
| Like | 1.500 | Tín hiệu tích cực |
| Save | 1.200 | Tín hiệu tích cực |
| Visit | 700 | Tín hiệu tích cực |
| Rating | 600 | Điểm 1–5 được phân tích riêng |

Ma trận có 6.000 cặp được quan sát trên 23.200 cặp có thể có, tương ứng mật độ 25,86% và độ thưa 74,14%. Mỗi cặp có một lượt xem trước các hành động tiếp theo. Tỷ lệ cặp có ít nhất một tương tác tích cực ở nhóm địa điểm thuộc loại hình ưa thích tăng từ 47,4% ở v1 lên 52,8% ở v2. Tỷ lệ ở nhóm không thích giảm từ 50,0% xuống 18,2%. Các chênh lệch này phản ánh quy tắc sinh dữ liệu. Validator v2 ghi nhận 0 lỗi và 0 cảnh báo. Xem [báo cáo kiểm định v2](synthetic_data_deep_audit_v2.md) và [so sánh v1 với v2](synthetic_data_v1_v2_comparison.md).

## 3. Phương pháp xây dựng mô hình

| Phương pháp | Cách tính điểm |
|---|---|
| Popularity theo số lượt | Đếm lượt thích, lưu và ghé thăm trong tập train theo địa điểm |
| Popularity có trọng số | Cộng tín hiệu với trọng số like = 1, save = 1,5 và visit = 2 |
| Content-Based | Dùng TF-IDF từ tên, mô tả và thẻ từ khóa, cùng mã hóa one-hot cho loại hình, vùng và tỉnh có căn cứ nguồn. So sánh cosine với lịch sử tích cực của hồ sơ |
| Collaborative Filtering | Dùng ma trận nhị phân người dùng–địa điểm từ các cặp tương tác tích cực và độ tương đồng cosine giữa các địa điểm |
| Hybrid | Chuẩn hóa điểm theo từng hồ sơ rồi kết hợp Content-Based, Collaborative Filtering và Popularity có trọng số. Cấu hình chọn trên validation dùng trọng số lần lượt 0,75, 0,10 và 0,15 |

Giá vé, thời lượng và giờ mở cửa nằm ngoài đặc trưng dùng chấm điểm mô hình. Xem [phương pháp mô hình hóa](modeling_methodology.md).

## 4. Thiết kế thực nghiệm

| Tập | Khoảng thời gian (UTC) | Sự kiện | Sự kiện tích cực trước khi lọc mục tiêu |
|---|---|---:|---:|
| Train | Trước 01/07/2026 | 5.908 | 1.998 |
| Validation | Từ 01/07 đến trước 01/10/2026 | 2.610 | 897 |
| Test | Từ 01/10/2026 trở đi | 1.482 | 505 |

Train được dùng để xây dựng mô hình và hồ sơ tương tác. Validation được dùng để chọn cấu hình Hybrid và phương pháp chính. Test dùng để báo cáo hiệu năng cuối. Đánh giá tính Precision, Recall, NDCG và MAP ở K=5 và K=10. Precision đo tỷ lệ gợi ý liên quan, Recall đo phần mục tiêu được tìm thấy, NDCG ưu tiên thứ hạng cao, còn MAP tổng hợp độ chính xác tại các vị trí tìm thấy mục tiêu.

Protocol B loại khỏi danh sách các địa điểm từng có bất kỳ sự kiện nào trong train của hồ sơ. Protocol A chỉ loại địa điểm từng có like, save hoặc visit. Mục tiêu đánh giá được lọc theo cùng quy tắc với danh sách ứng viên. Trên validation, B loại 19 sự kiện tích cực thuộc 18 cặp, còn A loại 2 sự kiện tích cực. Trên test của lần chia này, cả hai không loại sự kiện tích cực nào. Xem [kiểm tra giao thức](evaluation_protocol_audit.md).

## 5. Kết quả và thảo luận

Kết quả tại K=10 theo Protocol B, làm tròn bốn chữ số thập phân. Validation có 192 hồ sơ đủ mục tiêu đánh giá và test có 174 hồ sơ.

| Mô hình | NDCG validation | NDCG test | Precision test | Recall test | MAP test |
|---|---:|---:|---:|---:|---:|
| Content-Based | **0,0927** | 0,0620 | 0,0293 | 0,1198 | 0,0277 |
| Collaborative Filtering | 0,0663 | 0,0541 | 0,0247 | 0,0955 | 0,0263 |
| Hybrid (α = 0,75) | 0,0887 | 0,0792 | 0,0316 | 0,1388 | 0,0426 |
| Popularity theo số lượt | 0,0672 | **0,0856** | **0,0356** | **0,1413** | **0,0448** |
| Popularity có trọng số | 0,0667 | 0,0792 | 0,0351 | 0,1303 | 0,0406 |

Content-Based được chọn theo validation. Popularity theo số lượt đạt điểm cao nhất trên test, đồng thời có độ phủ catalog 15,52% so với 96,55% của Content-Based tại K=10 trên cùng tập. Hai số liệu cho thấy lựa chọn phương pháp phụ thuộc cả chất lượng thứ hạng và số địa điểm có cơ hội xuất hiện. Kết quả từ một lần chia dữ liệu chưa đủ để quy sự khác biệt thứ hạng cho một nguyên nhân. Nguồn: [bảng so sánh mô hình](../reports/model_comparison.csv).

Thử nghiệm người dùng mới thực hiện trên 40 hồ sơ chọn từ train. Ở mức không có lịch sử, Content-Based có hỗ trợ từ hồ sơ sở thích đạt NDCG@10 bằng 0,1285. Hồ sơ sở thích này cũng tham gia quá trình sinh dữ liệu, vì vậy kết quả có điều kiện theo thiết kế mô phỏng. Trong thử nghiệm địa điểm mới, khi ẩn lịch sử của 23 địa điểm, Content-Based đưa các địa điểm đó vào Top-10 tổng cộng 352 lượt, còn Collaborative Filtering có 0 lượt. Hai thử nghiệm này thực hiện riêng trên train. Xem [báo cáo cold-start](cold_start_simulation_report.md).

## 6. Bản trình diễn

Streamlit hỗ trợ người dùng mới và hồ sơ mô phỏng có lịch sử, cho phép chọn khu vực, tỉnh thành và loại hình yêu thích. Hồ sơ mới có thể nhận gợi ý từ lựa chọn khai báo. Hồ sơ có lịch sử tích cực dùng Content-Based trên dữ liệu train. Popularity theo số lượt được dùng khi chưa đủ thông tin tạo hồ sơ nội dung.

Khi có ngân sách vé, giao diện hiển thị riêng các địa điểm có giá đã kiểm tra và nằm trong ngưỡng, cùng nhóm chưa đủ thông tin để đối chiếu. Chế độ lọc chặt chỉ giữ nhóm đủ điều kiện. Bộ lọc thời gian dùng ngày đi, khung giờ rảnh và số phút người dùng muốn dành cho mỗi địa điểm để tìm một lượt tham quan liên tục trong giờ mở cửa. Người dùng có thể bật cả hai bộ lọc trong cùng một lần tìm.

Bảng [giờ tham quan](../data/processed/tourism_catalog/visit_hours.csv) chứa lịch công bố cho 3/116 địa điểm. Bộ lọc kiểm tra lịch theo thứ trong tuần và giờ ngừng nhận khách nếu nguồn có công bố. Lịch sự kiện và ngày nghỉ đặc biệt cần đối chiếu với đơn vị quản lý. Số phút do người dùng nhập là thời lượng dự kiến, còn độ phủ thời lượng tham quan trong catalog v4 vẫn bằng 0. Bảng giá bổ sung dùng trong demo đã cập nhật giá phổ thông của Bảo tàng Chứng tích Chiến tranh theo nguồn chính thức, nâng số địa điểm đủ điều kiện so ngân sách lên 4. Số liệu đánh giá offline ở trên dùng các tập dữ liệu gốc.

Ví dụ chạy từ thư mục gốc dự án trong môi trường đã cài `requirements-demo.txt`:

```powershell
python -m streamlit run app.py
```

**Hình minh họa cần chèn trước khi nộp:** màn hình nhập sở thích và màn hình kết quả có lý do gợi ý, giá vé và đường dẫn nguồn.

## 7. Hạn chế và hướng phát triển

- Nên mở rộng danh mục để bổ sung các nhóm ít mẫu, đặc biệt ẩm thực, và hoàn thành mục tiêu danh mục miền Trung.
- Cần thêm giá vé có nguồn, thời lượng và giờ mở cửa được xác minh để cải thiện các điều kiện lọc.
- Nên lặp thực nghiệm với nhiều seed và giai đoạn đánh giá, đồng thời thu thập phản hồi độc lập để kiểm tra mức độ phù hợp với khách du lịch thực tế.

## 8. Kết luận

Đồ án hoàn thành quy trình từ kiểm định danh mục, mô phỏng tương tác, đánh giá theo thời gian đến trình diễn kết quả. Content-Based là lựa chọn theo validation và có thể gợi ý địa điểm mới khi đã có đặc trưng mô tả. Popularity là đường cơ sở phù hợp để so sánh và dự phòng khi hồ sơ thiếu thông tin. Sự thay đổi thứ hạng giữa validation và test là kết quả cần trình bày cùng với các giới hạn của dữ liệu mô phỏng.
