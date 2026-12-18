"""Integration tests: run against the real MySQL database loaded with schema.sql + data.sql.
They are skipped automatically when the database is unreachable."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mysql.connector import Error as MySQLError  # noqa: E402

from app import create_app  # noqa: E402
from app.db import fetch_one  # noqa: E402


def database_ready():
    try:
        return fetch_one("SELECT COUNT(*) AS n FROM orders")["n"] > 0
    except MySQLError:
        return False


@unittest.skipUnless(database_ready(), "MySQL database with the project data is not available")
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_app().test_client()

    def get(self, url, status=200):
        response = self.client.get(url)
        self.assertEqual(response.status_code, status, f"{url} -> {response.get_data(as_text=True)[:200]}")
        return response

    # ---- data integrity -------------------------------------------------
    def test_expected_row_counts(self):
        data = self.get("/api/dashboard").get_json()
        self.assertEqual((data["customers"], data["products"], data["orders"], data["reviews"]), (200, 40, 1500, 800))

    def test_order_totals_match_their_lines(self):
        bad = fetch_one("""SELECT COUNT(*) AS n FROM orders o JOIN
                           (SELECT order_id, SUM(quantity * unit_price) AS s FROM order_items GROUP BY order_id) x
                           USING (order_id) WHERE ABS(o.total_amount - x.s) > 0.005""")["n"]
        self.assertEqual(bad, 0)

    def test_revenue_views_agree(self):
        dashboard = float(self.get("/api/dashboard").get_json()["revenue"])
        by_category = sum(float(r["revenue"]) for r in self.get("/api/analysis/revenue?group_by=category").get_json())
        by_month = sum(float(r["revenue"]) for r in self.get("/api/analysis/revenue?group_by=month").get_json())
        self.assertAlmostEqual(dashboard, by_category, places=2)
        self.assertAlmostEqual(dashboard, by_month, places=2)

    def test_foreign_keys_enforced(self):
        from app.db import cursor
        with cursor() as cur:
            with self.assertRaises(MySQLError):
                cur.execute("INSERT INTO orders (customer_id, order_date, order_status, total_amount) "
                            "VALUES (999999, '2026-01-01', 'Paid', 10)")

    # ---- endpoints and validation ---------------------------------------
    def test_pagination_and_total_header(self):
        response = self.get("/api/orders?per_page=10&page=2")
        self.assertEqual(len(response.get_json()), 10)
        self.assertEqual(response.headers["X-Total-Count"], "1500")

    def test_segment_filter_matches_segment_summary(self):
        summary = {r["segment"]: r["customers"] for r in self.get("/api/analysis/segments").get_json()}
        for segment, count in summary.items():
            self.assertEqual(self.get(f"/api/customers?segment={segment}&per_page=1").headers["X-Total-Count"], str(count))

    def test_bad_input_is_rejected(self):
        for url in ["/api/orders?page=abc", "/api/orders?status=Nope", "/api/customers?segment=Nope",
                    "/api/customers?per_page=0", "/api/products?sort_by=x", "/api/products/abc",
                    "/api/dashboard?from=2026-13-01", "/api/dashboard?from=2026-05-01&to=2026-01-01",
                    "/api/analysis/products?n=0", "/api/recommendations/1?n=99"]:
            self.get(url, 400)

    def test_missing_records_are_404(self):
        for url in ["/api/products/99999", "/api/customers/99999", "/api/orders/99999", "/api/recommendations/99999"]:
            self.get(url, 404)

    def test_recommendations_exclude_bought_products(self):
        recs = self.get("/api/recommendations/1?n=10").get_json()
        self.assertTrue(recs)
        bought = {r["product_id"] for r in __import__("app.db", fromlist=["fetch_all"]).fetch_all(
            """SELECT DISTINCT oi.product_id FROM order_items oi JOIN orders o USING (order_id)
               WHERE o.customer_id = 1 AND o.order_status IN ('Paid','Shipped','Delivered')""")}
        self.assertFalse(bought & {r["id"] for r in recs})

    # ---- statistics ------------------------------------------------------
    def test_statistics_endpoints(self):
        for name in ["descriptive", "correlation", "trend", "hypothesis"]:
            self.get(f"/api/stats/{name}")

    def test_p_values_are_probabilities(self):
        for test in self.get("/api/stats/hypothesis").get_json()["tests"]:
            self.assertTrue(0 <= test["p_value"] <= 1, test["name"])
        for c in self.get("/api/stats/correlation").get_json()["correlations"]:
            self.assertTrue(-1 <= c["pearson_r"] <= 1 and 0 <= c["pearson_p"] <= 1)

    # ---- pages -----------------------------------------------------------
    def test_pages_are_served(self):
        for page in ["/", "/products", "/customers", "/orders", "/analytics", "/statistics", "/recommendations"]:
            self.get(page)
        self.get("/nonexistent", 404)
        self.get("/assets/../app/db.py", 404)


if __name__ == "__main__":
    unittest.main()
