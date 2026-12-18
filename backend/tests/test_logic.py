"""Unit tests for the pure business rules (no database needed)."""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.logic import customer_metrics, popularity_scores, segment_for  # noqa: E402

LATEST = date(2026, 10, 31)


def metric(orders, spending, last_days_ago, first_days_ago=None, registered_days_ago=400):
    last = LATEST - timedelta(days=last_days_ago) if last_days_ago is not None else None
    first = LATEST - timedelta(days=first_days_ago if first_days_ago is not None else (last_days_ago or 0)) if orders else None
    return {"customer_id": 1, "orders": orders, "spending": spending, "last_order": last, "first_order": first,
            "registration_date": LATEST - timedelta(days=registered_days_ago),
            "days_since_last_order": last_days_ago}


class SegmentTests(unittest.TestCase):
    def setUp(self):
        # nine ordinary customers + the one under test, so the top-10% spending cut-off is meaningful
        self.crowd = [metric(2, 100.0 * i, 10) for i in range(1, 10)]

    def segment(self, m):
        return segment_for(m, self.crowd + [m])

    def test_no_orders_is_inactive(self):
        self.assertEqual(self.segment(metric(0, 0, None)), "Inactive")

    def test_over_90_days_is_inactive(self):
        self.assertEqual(self.segment(metric(6, 5000, 91, first_days_ago=300)), "Inactive")

    def test_exactly_90_days_is_still_active(self):
        self.assertNotEqual(self.segment(metric(6, 5000, 90, first_days_ago=300)), "Inactive")

    def test_recent_registration_is_new(self):
        self.assertEqual(self.segment(metric(1, 200, 5, registered_days_ago=20)), "New")

    def test_vip_needs_five_orders_and_top_spend(self):
        self.assertEqual(self.segment(metric(6, 99999, 5, first_days_ago=300)), "VIP")
        self.assertNotEqual(self.segment(metric(4, 99999, 5, first_days_ago=300)), "VIP")

    def test_regular_three_orders(self):
        self.assertEqual(self.segment(metric(3, 50, 20, first_days_ago=200)), "Regular")

    def test_occasional_one_or_two_old_orders(self):
        self.assertEqual(self.segment(metric(2, 50, 40, first_days_ago=200)), "Occasional")


class MetricTests(unittest.TestCase):
    def test_customer_metrics_counts_and_recency(self):
        rows = [
            {"customer_id": 1, "registration_date": date(2026, 1, 1), "order_id": 1, "order_date": date(2026, 3, 1), "total_amount": 100},
            {"customer_id": 1, "registration_date": date(2026, 1, 1), "order_id": 2, "order_date": date(2026, 10, 31), "total_amount": 50},
            {"customer_id": 2, "registration_date": date(2026, 1, 1), "order_id": None, "order_date": None, "total_amount": None},
        ]
        by_id = {m["customer_id"]: m for m in customer_metrics(rows)}
        self.assertEqual(by_id[1]["orders"], 2)
        self.assertEqual(by_id[1]["spending"], 150.0)
        self.assertEqual(by_id[1]["days_since_last_order"], 0)
        self.assertEqual(by_id[2]["orders"], 0)
        self.assertIsNone(by_id[2]["days_since_last_order"])


class PopularityTests(unittest.TestCase):
    def test_weights_sum_to_one_for_best_product(self):
        rows = [{"units_sold": 10, "average_rating": 5, "review_count": 4},
                {"units_sold": 5, "average_rating": None, "review_count": 0}]
        popularity_scores(rows)
        self.assertAlmostEqual(rows[0]["popularity_score"], 1.0, places=4)   # 0.5 + 0.3 + 0.2
        self.assertAlmostEqual(rows[1]["popularity_score"], 0.25, places=4)  # half the units only

    def test_empty_input(self):
        self.assertEqual(popularity_scores([]), [])


if __name__ == "__main__":
    unittest.main()
