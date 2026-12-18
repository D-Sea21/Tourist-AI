# Dàn ý thuyết trình · Vietnam Tourism Recommender

Gợi ý 11 slide trong 8–10 phút. Thay thông tin nhóm, lớp và giảng viên trên trang bìa. Các đường dẫn bên dưới dẫn tới biểu đồ và bảng số liệu sẵn có trong dự án.

| Slide | Nội dung đưa lên slide | Gợi ý trình bày |
|---|---|---|
| 1. Trang bìa | Vietnam Tourism Recommender · Hệ thống gợi ý địa điểm du lịch Việt Nam. Thêm tên nhóm, môn học và giảng viên. | Giới thiệu đây là nguyên mẫu học thuật dùng dữ liệu tương tác mô phỏng. |
| 2. Bài toán và mục tiêu | Xếp hạng Top-K địa điểm theo sở thích hoặc lịch sử. Hỗ trợ lọc theo khu vực, tỉnh thành và loại hình. So sánh mô hình trên cùng quy trình đánh giá. | Đầu ra là danh sách địa điểm và lý do gợi ý. |
| 3. Danh mục địa điểm | 116/120 địa điểm. Bắc 42, Trung 36, Nam 38. Có 5 địa điểm ghi nhận giá vé và 4 địa điểm đủ điều kiện đối chiếu ngân sách trong demo sau khi cập nhật nguồn. | Mục tiêu thiếu 4 địa điểm do chưa đủ bằng chứng xác minh; độ phủ giá còn thấp. |
| 4. Tương tác mô phỏng | 200 hồ sơ, 10.000 sự kiện, 6.000 cặp người dùng–địa điểm. Like, save, visit là tín hiệu tích cực; view là lượt tiếp xúc; rating phân tích riêng. | Dùng [biểu đồ loại sự kiện](../reports/figures/synthetic_v2/01_event_type_distribution.png). Nêu tổng số sự kiện từng loại là tham số thiết kế. |
| 5. Cải tiến từ v1 sang v2 | V2 lấy mẫu theo độ phù hợp và dành 3% lượt xem cho khám phá ngẫu nhiên. Tỷ lệ cặp có tương tác tích cực ở nhóm ưa thích là 52,8%, nhóm không thích là 18,2%. | Dùng [biểu đồ so sánh v1 và v2](../reports/figures/synthetic_v2/10_v1_v2_key_metric_comparison.png). Đây là dấu hiệu cơ chế mô phỏng hoạt động theo thiết kế. |
| 6. Mô hình gợi ý | Popularity đếm tương tác; Content-Based so khớp đặc trưng địa điểm; Collaborative Filtering dùng mẫu tương tác chung; Hybrid kết hợp điểm các mô hình. | Minh họa chuỗi: danh mục + lịch sử → đặc trưng và điểm → lọc → Top-K. Nêu TF-IDF và cosine cho Content-Based. |
| 7. Thiết kế đánh giá | Chia theo thời gian: train 5.908, validation 2.610, test 1.482 sự kiện. Đánh giá ở K=5 và K=10. Chọn mô hình theo NDCG@10 trên validation. | Dùng [biểu đồ phân chia dữ liệu](../reports/figures/modeling/01_split_event_distribution.png). Protocol B ẩn địa điểm từng có bất kỳ sự kiện nào trong train, kể cả lượt xem. |
| 8. Kết quả chính | NDCG@10 theo Protocol B, validation/test: Content-Based **0,0927 / 0,0620**; Hybrid **0,0887 / 0,0792**; Popularity theo số lượt **0,0672 / 0,0856**. | Dùng [biểu đồ NDCG](../reports/figures/modeling/04_model_ndcg.png). Content-Based được chọn theo validation. Popularity dẫn đầu trên tập test này và được dùng làm phương án dự phòng trong demo. |
| 9. Kiểm tra bổ sung | Protocol A giữ địa điểm từng xem nếu chưa có tương tác tích cực. Thử nghiệm 23 địa điểm mới: Content-Based xuất hiện 352 lượt trong các danh sách Top-10, CF có 0 lượt. | Dùng [biểu đồ cold-start địa điểm](../reports/figures/evaluation_audit/06_new_item_cold_start.png). 352 là số lượt xuất hiện cộng dồn, có thể lặp địa điểm giữa các hồ sơ. |
| 10. Trình diễn Streamlit | Chọn ngày, khung giờ rảnh, số phút tham quan và ngân sách → tìm gợi ý → xem khung giờ phù hợp và nguồn. Có giờ mở cửa cho 3/116 địa điểm. | Để minh họa, chọn 16:30–18:00, thời lượng 60 phút và ngân sách vé tối đa 60.000 đồng ở chế độ lọc chặt. Bảo tàng Chứng tích Chiến tranh có thể xuất hiện với khung 16:30–17:30 theo lịch công bố. |
| 11. Giới hạn và hướng phát triển | Dữ liệu hành vi mô phỏng, catalog 116 địa điểm và giá vé còn thưa. Bổ sung dữ liệu có nguồn, đánh giá nhiều seed và thu thập phản hồi độc lập. | Kết luận bằng kết quả đạt được: có quy trình từ dữ liệu đến đánh giá, có demo và có số liệu để giải thích vì sao chọn mô hình. |

## Ba câu dễ được hỏi khi bảo vệ

- **Vì sao demo dùng Content-Based khi Popularity dẫn đầu trên test?** Quy tắc chọn mô hình đặt trên validation. Content-Based đứng đầu validation với NDCG@10 bằng 0,0927. Kết quả test được giữ để báo cáo khả năng tổng quát hóa của cấu hình đã chọn.
- **Điểm NDCG@10 có phải tỷ lệ người dùng thích gợi ý không?** NDCG@10 đo chất lượng thứ tự trong 10 gợi ý đầu, ưu tiên địa điểm liên quan xuất hiện ở vị trí cao. Giá trị đo được phụ thuộc dữ liệu mô phỏng và quy tắc lọc.
- **Ứng dụng xác nhận được tổng chi phí chuyến đi không?** Bộ lọc đối chiếu giá vé tham khảo theo từng địa điểm khi đủ nguồn. Chi phí chuyến đi còn gồm các khoản như di chuyển và lưu trú.

Xem [bản thảo báo cáo](bao_cao_tong_hop_vi.md) để lấy số liệu chi tiết, phương pháp và nguồn đối chiếu.
