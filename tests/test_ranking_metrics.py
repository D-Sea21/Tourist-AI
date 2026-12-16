"""Small hand-computed examples for ranking metric definitions."""
import unittest

from src.evaluation.ranking_metrics import ranking_metrics
from src.recommenders.models import recommend


class RankingMetricTests(unittest.TestCase):
    def test_perfect_two_item_ranking(self):
        result = ranking_metrics(["a", "b", "c"], {"a", "b"})
        self.assertAlmostEqual(result["precision"], 2 / 3)
        self.assertAlmostEqual(result["recall"], 1.0)
        self.assertAlmostEqual(result["ndcg"], 1.0)
        self.assertAlmostEqual(result["map"], 1.0)

    def test_miss_then_hit(self):
        result = ranking_metrics(["x", "a"], {"a"})
        self.assertAlmostEqual(result["precision"], 0.5)
        self.assertAlmostEqual(result["recall"], 1.0)
        self.assertAlmostEqual(result["ndcg"], 1 / __import__("math").log2(3))
        self.assertAlmostEqual(result["map"], 0.5)

    def test_empty_ground_truth_is_not_scored(self):
        self.assertIsNone(ranking_metrics(["a"], set())["recall"])

    def test_seen_items_are_excluded_and_ties_are_stable(self):
        self.assertEqual(recommend([4, 3, 2, 1], {1, 3}, 5), [0, 2])


if __name__ == "__main__":
    unittest.main()
