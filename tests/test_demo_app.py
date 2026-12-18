import unittest
from datetime import date, time
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DemoAppTests(unittest.TestCase):
    def test_recommendations_remain_after_rerun(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=90).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 3)
        self.assertTrue(any(widget.label == "Khu vực" for widget in app.selectbox))
        self.assertTrue(any(widget.label == "Loại hình du lịch yêu thích" for widget in app.multiselect))

        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertGreater(len(app.session_state["recommendation"]["results"]), 0)

        app.run()
        self.assertFalse(app.exception)
        self.assertGreater(len(app.session_state["recommendation"]["results"]), 0)

    def test_budget_results_display_vietnamese_text(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=90).run()
        app.checkbox[0].check()
        app.selectbox[-1].select("Giá tham khảo tăng dần")
        app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertTrue(any("Giá vé đã kiểm tra và trong ngân sách (4)" == value.value for value in app.subheader))
        self.assertTrue(any(value.value.startswith("Chưa đủ thông tin để đối chiếu ngân sách") for value in app.subheader))
        self.assertTrue(any("Vì sao địa điểm này được gợi ý?" in value.value for value in app.markdown))
        self.assertTrue(any("20.000 đồng/người" in value.value for value in app.markdown))
        self.assertTrue(any("Phố cổ Hội An nổi bật" in value.value for value in app.markdown))

    def test_time_and_budget_filters_apply_in_same_submission(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=90).run()
        app.checkbox[0].check()
        app.checkbox[1].check()
        app.checkbox[2].check()
        app.number_input[0].set_value(60_000)
        app.date_input[0].set_value(date(2026, 12, 18))
        app.time_input[0].set_value(time(16, 30))
        app.time_input[1].set_value(time(18))
        app.button[0].click().run()
        self.assertFalse(app.exception)
        rows = app.session_state["recommendation"]["results"]
        self.assertEqual([row["item"]["item_id"] for row in rows], ["VN0105"])
        self.assertEqual(rows[0]["visit_time"]["end"], "17:30")

        app.time_input[0].set_value(time(16, 45))
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["recommendation"]["results"], [])


if __name__ == "__main__":
    unittest.main()
