import unittest
from unittest.mock import patch

from app import create_app


class ApiValidationTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_invalid_revenue_group_is_rejected_without_database_access(self):
        with patch("app.analysis.fetch_all", side_effect=AssertionError("database should not be queried")):
            response = self.client.get("/api/analysis/revenue?group_by=unknown")
        self.assertEqual(response.status_code, 400)
        self.assertIn("group_by", response.json["error"])

    def test_invalid_product_sort_is_rejected_without_database_access(self):
        with patch("app.analysis.fetch_all", side_effect=AssertionError("database should not be queried")):
            response = self.client.get("/api/analysis/products?sort_by=unknown")
        self.assertEqual(response.status_code, 400)

    def test_invalid_dashboard_date_is_rejected_without_database_access(self):
        with patch("app.api.fetch_one", side_effect=AssertionError("database should not be queried")):
            response = self.client.get("/api/dashboard?from=not-a-date")
        self.assertEqual(response.status_code, 400)

    def test_invalid_recommendation_customer_id_is_rejected(self):
        with patch("app.analysis.fetch_one", side_effect=AssertionError("database should not be queried")):
            response = self.client.get("/api/recommendations/abc")
        self.assertEqual(response.status_code, 400)

    def test_unknown_customer_returns_not_found(self):
        with patch("app.analysis.fetch_one", return_value=None):
            response = self.client.get("/api/recommendations/999")
        self.assertEqual(response.status_code, 404)

    def test_database_error_returns_safe_service_error(self):
        from mysql.connector import Error

        with patch("app.api.fetch_all", side_effect=Error("private connection details")):
            response = self.client.get("/api/categories")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {"error": "The database is not available."})


if __name__ == "__main__":
    unittest.main()
