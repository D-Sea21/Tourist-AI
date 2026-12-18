"""Behavior tests for Task 07 demo loading, filtering, and deterministic ranking."""
import unittest
from datetime import date, time

from src.demo.engine import DemoEngine, load_catalog, price_status
from src.demo.visit_time import VisitWindow


class DemoEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = DemoEngine()

    def test_load_catalog(self):
        self.assertEqual(len(load_catalog()), 116)
        self.assertTrue(all(row.get("item_id") for row in self.engine.catalog))

    def test_load_recommender_from_train(self):
        self.assertEqual(len(self.engine.train_events), 5908)
        self.assertEqual(self.engine.features.shape[0], len(self.engine.catalog))
        self.assertEqual(len(self.engine.models.user_index), 200)

    def test_new_user_uses_explicit_content_profile(self):
        result = self.engine.recommend(categories=["culture"], limit=5)
        self.assertEqual(result["method"], "Content-Based (hồ sơ sở thích khai báo)")
        self.assertEqual(len(result["results"]), 5)

    def test_synthetic_history_uses_content_and_protocol_b_excludes_seen(self):
        user = next(u for u, history in self.engine.positive_history.items() if history)
        result = self.engine.recommend(user_id=user, limit=10, protocol="B")
        self.assertEqual(result["method"], "Content-Based")
        returned = {row["item"]["item_id"] for row in result["results"]}
        seen = {self.engine.catalog[i]["item_id"] for i in self.engine.all_history[user]}
        self.assertFalse(returned & seen)

    def test_protocol_a_and_b_candidate_filters(self):
        view_only = next((u, i) for u, seen in self.engine.all_history.items()
                         for i in seen if self.engine.positive_history[u] and i not in self.engine.positive_history[u])
        user, item = view_only
        self.assertNotIn(item, self.engine.exclusions(user, "A"))
        self.assertIn(item, self.engine.exclusions(user, "B"))
        positive = next(iter(self.engine.positive_history[user]))
        self.assertIn(positive, self.engine.exclusions(user, "A"))
        self.assertIn(positive, self.engine.exclusions(user, "B"))

    def test_region_and_category_filters(self):
        result = self.engine.recommend(categories=["culture"], region="Bắc", limit=10)
        self.assertTrue(result["results"])
        self.assertTrue(all(row["item"]["category"] == "culture" and row["item"]["region"] == "Bắc"
                            for row in result["results"]))

    def test_missing_price_is_unknown_not_zero_or_budget_fit(self):
        item = next(row for row in self.engine.catalog if not (row.get("ticket_price_min") or "").strip())
        info = price_status(item)
        self.assertIsNone(info["amount"])
        self.assertFalse(info["confirmed"])
        candidates, _ = self.engine._candidate_filter(None, "B", None, None, [], 100_000, False)
        self.assertIn(self.engine.item_index[item["item_id"]], candidates)
        strict, _ = self.engine._candidate_filter(None, "B", None, None, [], 100_000, True)
        self.assertNotIn(self.engine.item_index[item["item_id"]], strict)

    def test_missing_duration_is_reported_not_assumed(self):
        self.assertEqual(self.engine.duration_metadata_count, 0)
        result = self.engine.recommend(categories=["nature"], limit=3)
        self.assertEqual(result["duration_metadata_count"], 0)

    def test_visit_window_checks_weekday_and_last_entry(self):
        monday = date(2026, 12, 21)
        result = self.engine.recommend(
            visit_window=VisitWindow(monday, time(17, 1), time(18), 15)
        )
        self.assertEqual([r["item"]["item_id"] for r in result["results"]], ["VN0107"])
        self.assertEqual(result["filter_counts"]["time_no_fit"], 2)
        self.assertEqual(result["filter_counts"]["time_unknown_excluded"], 113)

    def test_visit_window_can_show_unknown_after_matches(self):
        result = self.engine.recommend(
            visit_window=VisitWindow(date(2026, 12, 18), time(7), time(10), 60),
            include_unknown_hours=True, limit=4,
        )
        self.assertEqual([r["visit_time"]["status"] for r in result["results"]],
                         ["fits", "fits", "fits", "unknown"])

    def test_empty_result(self):
        result = self.engine.recommend(province="__no_catalog_province__", limit=5)
        self.assertEqual(result["candidate_count"], 0)
        self.assertEqual(result["results"], [])

    def test_deterministic_ranking(self):
        args = {"categories": ["nature", "culture"], "region": "Trung", "limit": 8}
        first = self.engine.recommend(**args)["results"]
        second = self.engine.recommend(**args)["results"]
        self.assertEqual([(x["item"]["item_id"], x["score"]) for x in first],
                         [(x["item"]["item_id"], x["score"]) for x in second])

    def test_price_sort_uses_only_source_checked_prices(self):
        result = self.engine.recommend(sort_by="price", limit=20)
        rows = result["results"]
        unconfirmed_seen = False
        for row in rows:
            if not row["price"]["confirmed"]:
                unconfirmed_seen = True
            elif unconfirmed_seen:
                self.fail("Source-checked prices should sort before unconfirmed prices")
        confirmed_prices = [row["price"]["amount"] for row in rows if row["price"]["confirmed"]]
        self.assertEqual(confirmed_prices, sorted(confirmed_prices))

    def test_no_validation_or_test_rows_are_loaded_into_recommender(self):
        train_ids = {row["interaction_id"] for row in self.engine.train_events}
        self.assertEqual(len(train_ids), len(self.engine.train_events))
        self.assertEqual(self.engine.training_split_path.name, "train.csv")
        self.assertFalse(hasattr(self.engine, "validation_events"))
        self.assertFalse(hasattr(self.engine, "test_events"))


if __name__ == "__main__":
    unittest.main()
