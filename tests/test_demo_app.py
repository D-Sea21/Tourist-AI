import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DemoAppTests(unittest.TestCase):
    def test_recommendations_remain_after_rerun(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=90).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 3)
        self.assertTrue(any(widget.label == "Khu vực" for widget in app.selectbox))
        self.assertTrue(any(widget.label == "Sở thích category" for widget in app.multiselect))

        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertGreater(len(app.session_state["recommendation"]["results"]), 0)

        app.run()
        self.assertFalse(app.exception)
        self.assertGreater(len(app.session_state["recommendation"]["results"]), 0)


if __name__ == "__main__":
    unittest.main()
