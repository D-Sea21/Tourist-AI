"""Vietnamese display edits for catalog text used in the Streamlit demo."""

ITEM_NAMES = {
    "VN0002": "Hồ thủy điện Lai Châu",
    "VN0010": "Đỉnh Tà Xùa",
    "VN0051": "Vườn quốc gia Chư Mom Ray",
    "VN0066": "Nhà thờ Gỗ Kon Tum",
    "VN0075": "Thiền viện Trúc Lâm",
}

ITEM_DESCRIPTIONS = {
    "VN0007": "Vịnh Hạ Long được UNESCO công nhận là di sản thiên nhiên thế giới. Vịnh có nhiều đảo đá và hang động.",
    "VN0008": "Rừng thông bản Áng có không khí trong lành và những đồi thông xanh. Du khách có thể cắm trại qua đêm để đón bình minh.",
    "VN0009": "Thác Dải Yếm có hai tầng chính. Từ tháng 4 đến tháng 10, nước về nhiều, tạo thành những dòng chảy mạnh tung bọt trắng xóa.",
    "VN0011": "Bãi Cháy thu hút du khách đến tham quan, tắm biển và trải nghiệm các hoạt động như ca nô, dù bay và nhà phao.",
    "VN0012": "Bãi biển Đồng Châu còn giữ vẻ hoang sơ. Dọc bờ biển, những chiếc chòi canh nhô lên trên mặt nước.",
    "VN0013": "Bãi biển Cồn Đen có bãi cát trắng và rừng nguyên sinh. Bình minh và hoàng hôn là hai thời điểm nổi bật để ngắm cảnh.",
    "VN0021": "Chùa Chuông có kiến trúc cổ và khuôn viên thanh tịnh, thu hút Phật tử và du khách đến hành hương, tham quan.",
    "VN0025": "Chùa Keo là một ngôi chùa cổ với kiến trúc thời Lê.",
    "VN0031": "Bãi biển Hồ Bể có bờ cát dài và vẫn giữ được nét hoang sơ.",
    "VN0032": "Núi Bà Đen được gọi là «nóc nhà» của Nam Bộ. Du khách có thể đi cáp treo lên đỉnh để ngắm cảnh từ trên cao.",
    "VN0034": "Du khách có thể tìm hiểu các loài động vật, thực vật quý hiếm, đạp xe xuyên rừng hoặc khám phá rừng bằng đường sông.",
    "VN0037": "Biển Tân Thành nổi bật với bãi cát đen và cầu cảng màu xanh lam. Dọc bờ biển có các khu lưới đánh bắt cá và nghêu.",
    "VN0042": "Địa đạo Củ Chi là di tích quốc gia đặc biệt. Hệ thống đường hầm từng có bệnh xá, bếp và nơi làm việc. Các mô hình trưng bày tái hiện đời sống trong địa đạo.",
    "VN0048": "Chùa Dơi mang nét kiến trúc Phật giáo Nam tông Khmer. Du khách có thể thấy nhiều đàn dơi treo mình trên cây trong khuôn viên chùa.",
    "VN0049": "Chùa Linh Thứu là một ngôi chùa lâu đời, gắn với câu chuyện dân gian về việc vua Gia Long thoát nạn.",
    "VN0050": "Suối Ba Hồ gồm ba hồ nước trong xanh trên núi, thích hợp để đi bộ đường dài và tắm suối.",
    "VN0055": "Thác Trắng đổ giữa khung cảnh rừng núi hoang sơ, tung bọt trắng xóa.",
    "VN0056": "Ruộng bậc thang Pù Luông là điểm ngắm cảnh và chụp ảnh ở Thanh Hóa.",
    "VN0058": "Bãi biển An Bàng có bãi cát vàng, nước biển xanh và không khí trong lành.",
    "VN0059": "Bãi biển Mỹ Khê có nhiều khách sạn hướng biển, phù hợp cho kỳ nghỉ bên bờ biển.",
    "VN0063": "",  # The catalog description refers to a market, not this destination.
    "VN0069": "Phố cổ Hội An nổi bật với những ngôi nhà cổ, mái ngói và tường vàng. Du khách có thể dạo qua các con phố nhỏ ven sông Hoài.",
    "VN0071": "Lăng Khải Định kết hợp kiến trúc phương Đông và phương Tây, nổi bật với các chi tiết trang trí bằng sành sứ và thủy tinh.",
    "VN0076": "Chùa Thiên Mụ, còn gọi là chùa Linh Mụ, nằm trên đồi Hà Khê nhìn xuống sông Hương. Tháp Phước Duyên bảy tầng là điểm nổi bật trong khuôn viên chùa.",
    "VN0086": "Bảo tàng tại Hà Nội trưng bày mỹ thuật Việt Nam qua nhiều thời kỳ.",
    "VN0090": "Bảo tàng tại Hà Nội giới thiệu về phụ nữ Việt Nam.",
    "VN0092": "Công viên nước đã ngừng hoạt động tại Huế.",
    "VN0096": "Lăng của vua Tự Đức thuộc triều Nguyễn.",
    "VN0098": "Bảo tàng tại Hội An.",
    "VN0099": "Cây cầu tại Hội An.",
    "VN0103": "Khu vui chơi giải trí tại Thành phố Hồ Chí Minh.",
    "VN0111": "Công viên đô thị tại Thành phố Hồ Chí Minh.",
    "VN0115": "Chùa Phật giáo tại Việt Nam.",
    "VN0116": "Chùa Phật giáo tại Thành phố Hồ Chí Minh.",
}


def display_description(item: dict[str, str]) -> str:
    description = ITEM_DESCRIPTIONS.get(item["item_id"], (item.get("description") or "").strip())
    if not description:
        return "Chưa có mô tả về địa điểm này."
    description = description[0].upper() + description[1:]
    return description if description.endswith((".", "!", "?", "…")) else description + "."
