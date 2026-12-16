"""Streamlit entry point for the academic Vietnam Tourism Recommender demo."""
from __future__ import annotations

import streamlit as st

from src.demo.engine import DemoEngine, REGION_MAP

st.set_page_config(page_title="Vietnam Tourism Recommender", page_icon="🧭", layout="wide")


@st.cache_resource(show_spinner="Đang nạp catalog và xây dựng bộ xếp hạng từ train split…")
def get_engine() -> DemoEngine:
    """Cache immutable, train-only recommender resources for this app process."""
    return DemoEngine()


CATEGORY_LABELS = {
    "beach": "Biển", "culture": "Văn hóa", "entertainment": "Giải trí",
    "food": "Ẩm thực", "nature": "Thiên nhiên", "spiritual": "Tâm linh",
}


def money(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


st.markdown("""
<style>
.block-container {padding-top: 1.8rem; padding-bottom: 3rem; max-width: 1380px;}
.hero {padding: 1.8rem 2rem; border: 1px solid rgba(128, 128, 128, .18); border-radius: 20px; background: var(--secondary-background-color); background: linear-gradient(120deg, color-mix(in srgb, var(--primary-color) 12%, var(--background-color)), var(--secondary-background-color)); margin-bottom: 1.25rem;}
.hero h1 {margin: 0 0 .55rem 0; color:var(--text-color); font-size:clamp(1.8rem, 3vw, 2.4rem); line-height:1.15;}
.muted {color:var(--text-color); opacity:.72; font-size:1rem;}
[data-testid="stMetric"] {background:var(--secondary-background-color); color:var(--text-color); border:1px solid rgba(128, 128, 128, .2); padding:16px 18px; border-radius:14px;}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:var(--text-color);}
[data-testid="stFormSubmitButton"] button {min-height:3rem; border:0; border-radius:12px; background:linear-gradient(135deg, #0f766e, #155e75); color:#fff; font-weight:700; box-shadow:0 6px 16px rgba(15, 118, 110, .2); transition:transform .15s ease, box-shadow .15s ease, filter .15s ease;}
[data-testid="stFormSubmitButton"] button:hover {filter:brightness(1.08); transform:translateY(-1px); box-shadow:0 9px 20px rgba(15, 118, 110, .28);}
[data-testid="stFormSubmitButton"] button:focus-visible {outline:3px solid rgba(20, 184, 166, .55); outline-offset:3px;}
[data-testid="stSidebar"] [data-testid="stForm"] {padding-bottom:.25rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🧭 Vietnam Tourism Recommender</h1>
  <div class="muted">Khám phá điểm đến phù hợp với sở thích và điều kiện chuyến đi của bạn.</div>
</div>
""", unsafe_allow_html=True)

try:
    engine = get_engine()
except Exception as exc:
    st.error("Không thể nạp dữ liệu demo. Hãy chạy ứng dụng từ thư mục gốc của project và kiểm tra các file catalog/train.")
    with st.expander("Chi tiết kỹ thuật"):
        st.exception(exc)
    st.stop()

st.warning("Đây là demo học thuật dùng users/interactions mô phỏng. Synthetic user ID chỉ là hồ sơ giả lập, không phải tài khoản người thật. Điểm xếp hạng không phải xác suất người dùng sẽ thích.", icon="⚠️")

stat1, stat2, stat3 = st.columns(3)
stat1.metric("Địa điểm trong catalog", f"{engine.stats['items']:,}")
stat2.metric("Synthetic users", f"{engine.stats['users']:,}")
stat3.metric("Train interactions", f"{engine.stats['interactions']:,}")

with st.sidebar:
    st.header("Lên kế hoạch chuyến đi")
    with st.form("trip_preferences"):
        region_label = st.selectbox("Khu vực", ["Toàn quốc", *REGION_MAP.keys()])
        region_value = REGION_MAP.get(region_label)
        provinces = sorted({item.get("province", "") for item in engine.catalog if item.get("province")})
        province = st.selectbox("Tỉnh/thành phố", ["Không giới hạn", *provinces])
        province_value = None if province == "Không giới hạn" else province
        raw_categories = sorted({item.get("category", "") for item in engine.catalog if item.get("category")})
        categories = st.multiselect("Sở thích category", raw_categories,
                                    format_func=lambda value: CATEGORY_LABELS.get(value, value))
        st.caption("Catalog hiện không có metadata travel style; demo không tự suy ra style từ tags.")

        budget_enabled = st.checkbox("Nhập ngân sách tối đa/người")
        budget = st.number_input("Ngân sách tối đa (VND)", min_value=0, max_value=100_000_000,
                                 value=1_000_000, step=100_000, disabled=not budget_enabled)
        strict_budget = st.checkbox("Chỉ giữ item có giá nguồn kiểm tra không vượt ngân sách",
                                    disabled=not budget_enabled,
                                    help="Giá thiếu nguồn/thiếu xác minh sẽ bị loại. Đây vẫn là giá catalog tham khảo, không phải báo giá theo ngày đi.")
        duration_enabled = st.checkbox("Nhập thời lượng chuyến đi")
        duration = st.number_input("Số ngày", min_value=1, max_value=60, value=3,
                                    step=1, disabled=not duration_enabled)
        user_mode = st.radio("Chế độ người dùng", ["Người dùng mới", "Synthetic user có lịch sử"])
        user_id = None
        if user_mode == "Synthetic user có lịch sử":
            user_id = st.selectbox("Synthetic user ID", sorted(engine.user_index))

        with st.expander("Tùy chọn nâng cao"):
            protocol_label = st.selectbox(
                "Protocol lọc item đã xem",
                ["B — Ẩn mọi item từng có event", "A — Chỉ ẩn item từng có positive event"],
                help="Protocol B loại view/like/save/visit/rating. Protocol A chỉ loại like/save/visit trong train.",
            )
            limit = st.slider("Số gợi ý", min_value=3, max_value=20, value=10)
            sort_label = st.selectbox("Sắp xếp", ["Điểm xếp hạng", "Tên địa điểm", "Giá tham khảo thấp trước"])

        st.caption("Kết quả cập nhật khi bạn nhấn nút bên dưới.")
        submitted = st.form_submit_button("Tìm gợi ý", type="primary", use_container_width=True)

if submitted:
    protocol = "A" if protocol_label.startswith("A") else "B"
    sort_by = {"Điểm xếp hạng": "score", "Tên địa điểm": "name", "Giá tham khảo thấp trước": "price"}[sort_label]
    with st.spinner("Đang lọc catalog và xếp hạng các địa điểm…"):
        result = engine.recommend(
            categories=categories, region=region_value, province=province_value,
            budget_max=float(budget) if budget_enabled else None,
            strict_budget=bool(strict_budget and budget_enabled), user_id=user_id,
            protocol=protocol, limit=limit, sort_by=sort_by,
        )
    result["duration_enabled"] = bool(duration_enabled)
    result["duration"] = duration
    result["budget_enabled"] = bool(budget_enabled)
    st.session_state["recommendation"] = result
else:
    result = st.session_state.get("recommendation")
    if result is not None:
        duration_enabled = result["duration_enabled"]
        duration = result["duration"]
        budget_enabled = result["budget_enabled"]

submitted = submitted or result is not None
if submitted and duration_enabled:
    st.info(f"Bạn nhập chuyến đi {duration} ngày. Catalog hiện có {engine.duration_metadata_count} item có duration hợp lệ; demo không thể xác nhận lịch trình theo thời lượng và không tự loại item.")

if submitted:
    st.subheader("Gợi ý cho chuyến đi của bạn")
    sort_names = {"score": "điểm mô hình", "name": "tên địa điểm", "price": "giá có nguồn kiểm tra trước; giá khác xếp sau"}
    st.caption(f"Phương pháp: **{result['method']}** · Protocol {result['protocol']} · sắp xếp theo {sort_names.get(result['sort_by'], result['sort_by'])} · {result['candidate_count']} ứng viên sau lọc")
    if result["fallback"]:
        st.info(f"{result['fallback_reason']} Dùng Popularity từ positive interactions trong train.")
    if duration_enabled and result["duration_metadata_count"] == 0:
        st.warning("Không có dữ liệu duration để xác nhận item phù hợp số ngày bạn nhập. Thời lượng chỉ được ghi nhận, không dùng để lọc.")
    if not result["results"]:
        st.warning("Không có kết quả khớp các bộ lọc hiện tại. Hãy nới lỏng vùng, tỉnh/thành, category hoặc chế độ ngân sách.")
    else:
        def render_recommendations(rows):
            for rec in rows:
                item = rec["item"]
                with st.container(border=True):
                    left, right = st.columns([5, 1])
                    with left:
                        st.markdown(f"### {rec['rank']}. {item.get('name') or 'Ch?a c? t?n trong catalog'}")
                        place = " ? ".join(x for x in (item.get("province"), item.get("region")) if x) or "Ch?a c? d? li?u ??a ?i?m"
                        category = CATEGORY_LABELS.get(item.get("category", ""), item.get("category", "Ch?a ph?n lo?i"))
                        st.caption(f"{place}  |  {category}")
                    with right:
                        score_name = "Popularity count" if result["fallback"] else "Content score"
                        st.metric(score_name, f"{rec['score']:.3f}")
                    description = (item.get("description") or "").strip()
                    st.write(description if description else "Catalog ch?a c? m? t? cho ??a ?i?m n?y.")
                    price = rec["price"]
                    if price["confirmed"]:
                        price_text = f"Gi? v? tham kh?o: {money(price['amount'])} VND"
                        if item.get("price_unit"):
                            price_text += f" ({item['price_unit']})"
                        if price["effective_from"]:
                            price_text += f" (hi?u l?c ghi trong catalog t? {price['effective_from']})"
                        st.write(price_text + " ? ngu?n ?? ???c ki?m tra trong catalog; gi? c? th? thay ??i v? kh?ng ph?i b?o gi? theo ng?y ?i.")
                        if price["source"]:
                            st.markdown(f"[M? ngu?n gi?]({price['source']})")
                    elif price["amount"] is not None:
                        st.write("C? gi? trong catalog nh?ng ngu?n ch?a ?? x?c minh ?? x?c nh?n ng?n s?ch.")
                        if price["source"]:
                            st.markdown(f"[M? ngu?n tham kh?o]({price['source']})")
                    else:
                        st.write("Ch?a c? d? li?u gi?; kh?ng th? x?c nh?n ??a ?i?m n?y n?m trong ng?n s?ch.")
                    st.markdown("**V? sao ???c g?i ??** " + " ? ".join(rec["reason"]))
                    st.caption("?i?m bi?u th? th? h?ng/t??ng ??ng trong danh s?ch n?y, kh?ng ph?i x?c su?t y?u th?ch.")

        if budget_enabled:
            verified = [row for row in result["results"] if row["price"]["confirmed"] and row["price"]["amount"] <= result["budget_max"]]
            unverified = [row for row in result["results"] if not row["price"]["confirmed"]]
            st.subheader(f"Gi? ngu?n ?? ki?m tra, trong ng?n s?ch ({len(verified)})")
            if verified:
                render_recommendations(verified)
            else:
                st.info("Kh?ng c? g?i ? n?o v?a c? gi? ngu?n ?? ki?m tra v?a n?m trong m?c ng?n s?ch n?y.")
            if not strict_budget:
                st.subheader(f"Ch?a x?c minh ???c m?c ng?n s?ch ({len(unverified)})")
                st.caption("C?c ??a ?i?m d??i ??y v?n ???c g?i ? theo s? th?ch v? b? l?c kh?c; d? li?u gi? thi?u ho?c ch?a ?? ngu?n ?? k?t lu?n c? n?m trong ng?n s?ch hay kh?ng.")
                if unverified:
                    render_recommendations(unverified)
                else:
                    st.caption("Kh?ng c? k?t qu? ch?a x?c minh trong danh s?ch hi?n t?i.")
        else:
            render_recommendations(result["results"])

st.divider()
st.caption("Nguồn: tourism catalog v4; lịch sử synthetic chỉ dùng train split. Giá, duration, giờ mở cửa và các trường thiếu không được tự tạo. Demo không gọi API ngoài, không lưu dữ liệu nhập và không có đăng nhập.")
