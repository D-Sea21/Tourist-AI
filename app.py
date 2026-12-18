"""Streamlit entry point for the academic Vietnam Tourism Recommender demo."""
from __future__ import annotations

from datetime import date, time

import streamlit as st

from src.demo.display_copy import ITEM_NAMES, display_description
from src.demo.engine import DemoEngine, REGION_MAP
from src.demo.visit_time import VisitWindow

st.set_page_config(page_title="Vietnam Tourism Recommender", page_icon="🧭", layout="wide")


@st.cache_resource(show_spinner="Đang tải danh mục địa điểm và chuẩn bị gợi ý…")
def get_engine() -> DemoEngine:
    """Cache immutable, train-only recommender resources for this app process."""
    return DemoEngine()


CATEGORY_LABELS = {
    "beach": "Biển", "culture": "Văn hóa", "entertainment": "Giải trí",
    "food": "Ẩm thực", "nature": "Thiên nhiên", "spiritual": "Tâm linh",
}
PRICE_UNITS = {"per_person": "/người"}
USER_WITH_HISTORY = "Hồ sơ mô phỏng có lịch sử"
SORT_OPTIONS = {"Điểm xếp hạng": "score", "Tên địa điểm": "name", "Giá tham khảo tăng dần": "price"}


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
    st.error("Không thể tải dữ liệu. Hãy chạy ứng dụng từ thư mục gốc của dự án và kiểm tra các tệp dữ liệu.")
    with st.expander("Chi tiết kỹ thuật"):
        st.exception(exc)
    st.stop()

st.warning("Bản trình diễn dùng hồ sơ và lượt tương tác mô phỏng. Điểm xếp hạng chỉ dùng để so sánh các gợi ý.", icon="⚠️")

stat1, stat2, stat3 = st.columns(3)
stat1.metric("Địa điểm trong danh mục", money(engine.stats["items"]))
stat2.metric("Hồ sơ mô phỏng", money(engine.stats["users"]))
stat3.metric("Lượt tương tác dùng để huấn luyện", money(engine.stats["interactions"]))

with st.sidebar:
    st.header("Lên kế hoạch chuyến đi")
    with st.form("trip_preferences"):
        region_label = st.selectbox("Khu vực", ["Toàn quốc", *REGION_MAP.keys()])
        region_value = REGION_MAP.get(region_label)
        provinces = sorted({item.get("province", "") for item in engine.catalog if item.get("province")})
        province = st.selectbox("Tỉnh hoặc thành phố", ["Không giới hạn", *provinces])
        province_value = None if province == "Không giới hạn" else province
        raw_categories = sorted({item.get("category", "") for item in engine.catalog if item.get("category")})
        categories = st.multiselect("Loại hình du lịch yêu thích", raw_categories,
                                    format_func=lambda value: CATEGORY_LABELS.get(value, value))

        budget_enabled = st.checkbox("Giới hạn ngân sách vé mỗi người")
        budget = st.number_input("Ngân sách tối đa (VND)", min_value=0, max_value=100_000_000,
                                 value=1_000_000, step=10_000)
        strict_budget = st.checkbox("Chỉ hiện địa điểm có giá đã kiểm tra và trong ngân sách",
                                    help="Áp dụng khi bật giới hạn ngân sách. Hãy kiểm tra lại giá vé trước ngày đi.")
        with st.expander("Thời gian tham quan"):
            time_enabled = st.checkbox("Lọc theo ngày và khung giờ")
            visit_day = st.date_input("Ngày tham quan", format="DD/MM/YYYY")
            visit_start = st.time_input("Có thể bắt đầu từ", value=time(8))
            visit_end = st.time_input("Cần kết thúc trước hoặc đúng", value=time(17))
            visit_minutes = st.number_input("Số phút muốn dành cho mỗi địa điểm", min_value=5,
                                            max_value=720, value=60, step=5)
            include_unknown_hours = st.checkbox("Hiển thị thêm địa điểm chưa đủ thông tin giờ mở cửa")
        user_mode = st.radio("Chế độ gợi ý", ["Người dùng mới", USER_WITH_HISTORY])
        user_id = None
        if user_mode == USER_WITH_HISTORY:
            user_id = st.selectbox("Mã hồ sơ mô phỏng", sorted(engine.user_index))

        with st.expander("Tùy chọn nâng cao"):
            protocol_label = st.selectbox(
                "Ẩn địa điểm đã tương tác",
                ["B — Ẩn mọi địa điểm từng tương tác", "A — Chỉ ẩn địa điểm từng thích, lưu hoặc ghé thăm"],
                help="Cách B tính cả lượt xem và đánh giá. Hai cách chỉ dùng lịch sử trong tập huấn luyện.",
            )
            limit = st.slider("Số gợi ý", min_value=3, max_value=20, value=10)
            sort_label = st.selectbox("Sắp xếp theo", list(SORT_OPTIONS))

        submitted = st.form_submit_button("Tìm gợi ý", type="primary", use_container_width=True)

result = st.session_state.get("recommendation")
if submitted:
    protocol = "A" if protocol_label.startswith("A") else "B"
    sort_by = SORT_OPTIONS[sort_label]
    try:
        visit_window = VisitWindow(visit_day, visit_start, visit_end, int(visit_minutes)) if time_enabled else None
    except ValueError as exc:
        st.warning(str(exc))
        st.session_state.pop("recommendation", None)
        result = None
    else:
        with st.spinner("Đang chọn và xếp hạng các địa điểm…"):
            result = engine.recommend(
                categories=categories, region=region_value, province=province_value,
                budget_max=float(budget) if budget_enabled else None,
                strict_budget=bool(strict_budget and budget_enabled), user_id=user_id,
                protocol=protocol, limit=limit, sort_by=sort_by,
                visit_window=visit_window, include_unknown_hours=include_unknown_hours,
            )
        st.session_state["recommendation"] = result

if result is not None:
    st.subheader("Gợi ý cho chuyến đi của bạn")
    window = result.get("visit_window")
    if window is not None:
        counts = result["filter_counts"]
        st.caption(
            f"Ngày {window.day:%d/%m/%Y} · {window.start:%H:%M}–{window.end:%H:%M} (giờ Việt Nam) · "
            f"{window.minutes} phút mỗi địa điểm. "
            f"Đã loại {counts['time_no_fit']} địa điểm ngoài khung giờ "
            f"và {counts['time_unknown_excluded']} địa điểm chưa đủ thông tin."
        )
    sort_names = {"score": "điểm xếp hạng", "name": "tên địa điểm", "price": "giá đã kiểm tra, từ thấp đến cao"}
    method = {
        "Popularity": "Mức độ phổ biến",
        "Content-Based": "Độ tương đồng với lịch sử",
        "Content-Based (hồ sơ sở thích khai báo)": "Độ tương đồng với sở thích đã chọn",
    }.get(result["method"], result["method"])
    st.caption(
        f"**{method}** · Cách lọc {result['protocol']} · "
        f"Sắp xếp theo {sort_names[result['sort_by']]} · {result['candidate_count']} địa điểm sau khi lọc"
    )
    if result["fallback"]:
        st.info(f"{result['fallback_reason']} Gợi ý dựa trên số lượt thích, lưu và ghé thăm trong tập huấn luyện.")
    if not result["results"]:
        st.warning("Không có địa điểm phù hợp. Hãy thử mở rộng khu vực, khung giờ hoặc điều chỉnh các bộ lọc.")
    else:
        def render_recommendations(rows):
            for rec in rows:
                item = rec["item"]
                with st.container(border=True):
                    left, right = st.columns([5, 1])
                    with left:
                        name = ITEM_NAMES.get(item["item_id"], item.get("name") or "Địa điểm chưa có tên")
                        st.markdown(f"### {rec['rank']}. {name}")
                        region = item.get("region")
                        place = " · ".join(x for x in (item.get("province"), f"Miền {region}" if region else "") if x)
                        place = place or "Chưa có thông tin vị trí"
                        category = CATEGORY_LABELS.get(item.get("category"), "Chưa phân loại")
                        st.caption(f"{place}  |  {category}")
                    with right:
                        if result["fallback"]:
                            st.metric("Lượt tương tác tích cực", money(rec["score"]))
                        else:
                            st.metric("Điểm tương đồng", f"{rec['score']:.3f}".replace(".", ","))
                    st.write(display_description(item))
                    visit = rec.get("visit_time")
                    if visit:
                        if visit["status"] == "fits":
                            st.write(f"Khung tham quan theo giờ mở cửa công bố · {visit['start']}–{visit['end']}")
                        else:
                            st.write("Chưa đủ thông tin giờ mở cửa để đối chiếu lịch của bạn.")
                        if visit.get("source"):
                            st.markdown(f"[Xem nguồn giờ mở cửa]({visit['source']})")
                        if visit.get("note"):
                            st.caption(visit["note"])
                    price = rec["price"]
                    if price["confirmed"]:
                        unit = PRICE_UNITS.get(item.get("price_unit"), "")
                        price_text = f"**Giá vé tham khảo** · {money(price['amount'])} đồng{unit}"
                        try:
                            effective_from = date.fromisoformat(price["effective_from"])
                        except ValueError:
                            pass
                        else:
                            price_text += f" · Áp dụng từ {effective_from:%d/%m/%Y} theo nguồn"
                        st.markdown(price_text)
                        if price["source"]:
                            st.markdown(f"[Xem nguồn giá vé]({price['source']})")
                    elif price["amount"] is not None:
                        st.write("Giá vé ghi nhận chưa đủ căn cứ để đối chiếu với ngân sách.")
                        if price["source"]:
                            st.markdown(f"[Xem nguồn tham khảo]({price['source']})")
                    else:
                        st.write("Chưa có thông tin giá vé.")
                    st.markdown("**Vì sao địa điểm này được gợi ý?** " + " · ".join(rec["reason"]))

        if result["budget_max"] is not None:
            verified = [row for row in result["results"] if row["price"]["confirmed"] and row["price"]["amount"] <= result["budget_max"]]
            unverified = [row for row in result["results"] if not row["price"]["confirmed"]]
            st.subheader(f"Giá vé đã kiểm tra và trong ngân sách ({len(verified)})")
            if verified:
                render_recommendations(verified)
            else:
                st.info("Danh sách gợi ý hiện tại chưa có địa điểm nào có giá vé đã kiểm tra và nằm trong ngân sách.")
            if unverified:
                st.subheader(f"Chưa đủ thông tin để đối chiếu ngân sách ({len(unverified)})")
                render_recommendations(unverified)
        else:
            render_recommendations(result["results"])

st.divider()
st.caption("Nguồn dữ liệu gồm danh mục du lịch v4, bảng thông tin bổ sung v5 và lượt tương tác mô phỏng trong tập huấn luyện.")
