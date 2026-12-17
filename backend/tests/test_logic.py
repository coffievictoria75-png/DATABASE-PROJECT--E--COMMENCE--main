import unittest
from datetime import date

from app.logic import customer_metrics, popularity_scores, segment_for


class PopularityScoreTests(unittest.TestCase):
    def test_combines_units_rating_and_review_count(self):
        rows = [{"units_sold": 10, "average_rating": 4, "review_count": 2}]
        self.assertEqual(popularity_scores(rows)[0]["popularity_score"], 0.94)

    def test_empty_values_produce_zero_score(self):
        rows = [{"units_sold": 0, "average_rating": None, "review_count": 0}]
        self.assertEqual(popularity_scores(rows)[0]["popularity_score"], 0.0)


class CustomerMetricTests(unittest.TestCase):
    def setUp(self):
        self.reference = date(2026, 10, 22)
        self.metrics = [
            {"customer_id": 1, "orders": 5, "spending": 2220.0, "last_order": self.reference,
             "first_order": date(2026, 2, 10), "days_since_last_order": 0,
             "registration_date": date(2025, 10, 10)},
            {"customer_id": 2, "orders": 3, "spending": 1165.0, "last_order": date(2026, 10, 20),
             "first_order": date(2026, 7, 15), "days_since_last_order": 2,
             "registration_date": date(2025, 11, 5)},
            {"customer_id": 3, "orders": 1, "spending": 85.0, "last_order": self.reference,
             "first_order": self.reference, "days_since_last_order": 0,
             "registration_date": date(2026, 10, 10)},
            {"customer_id": 4, "orders": 1, "spending": 310.0, "last_order": date(2026, 5, 1),
             "first_order": date(2026, 5, 1), "days_since_last_order": 174,
             "registration_date": date(2025, 12, 1)},
            {"customer_id": 5, "orders": 0, "spending": 0.0, "last_order": None,
             "first_order": None, "days_since_last_order": None,
             "registration_date": date(2026, 1, 15)},
        ]

    def test_segments_match_the_sample_data_rules(self):
        result = {row["customer_id"]: segment_for(row, self.metrics) for row in self.metrics}
        self.assertEqual(result, {1: "VIP", 2: "Regular", 3: "New", 4: "Inactive", 5: "Inactive"})

    def test_customer_metrics_keep_customers_without_orders(self):
        rows = [
            {"customer_id": 1, "registration_date": date(2025, 10, 10), "order_id": 1,
             "order_date": date(2026, 10, 22), "total_amount": 325},
            {"customer_id": 2, "registration_date": date(2026, 1, 15), "order_id": None,
             "order_date": None, "total_amount": None},
        ]
        metrics = {row["customer_id"]: row for row in customer_metrics(rows)}
        self.assertEqual(metrics[1]["orders"], 1)
        self.assertEqual(metrics[2]["orders"], 0)
        self.assertIsNone(metrics[2]["days_since_last_order"])


if __name__ == "__main__":
    unittest.main()
