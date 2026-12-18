"""Read-only smoke checks for the configured sample database and Flask API."""

import re
from pathlib import Path

from app import create_app
from app.db import connect, fetch_one


def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def main():
    counts = fetch_one(
        """SELECT
             (SELECT COUNT(*) FROM categories) AS categories,
             (SELECT COUNT(*) FROM customers) AS customers,
             (SELECT COUNT(*) FROM products) AS products,
             (SELECT COUNT(*) FROM orders) AS orders,
             (SELECT COUNT(*) FROM order_items) AS order_items,
             (SELECT COUNT(*) FROM reviews) AS reviews,
             (SELECT COUNT(*) FROM customer_preferences) AS preferences"""
    )
    expected = {"categories": 6, "customers": 5, "products": 12, "orders": 11,
                "order_items": 20, "reviews": 6, "preferences": 10}
    require(counts == expected, f"sample record counts differ: {counts}")
    print("PASS: all seven tables contain the documented sample record counts")

    constraints = fetch_one(
        """SELECT
             SUM(constraint_type = 'FOREIGN KEY') AS foreign_keys,
             SUM(constraint_type = 'CHECK') AS check_constraints,
             SUM(constraint_type = 'UNIQUE') AS unique_constraints
           FROM information_schema.table_constraints
           WHERE constraint_schema = DATABASE()"""
    )
    require(int(constraints["foreign_keys"]) == 8, f"expected 8 foreign keys, got {constraints}")
    require(int(constraints["check_constraints"]) == 7, f"expected 7 CHECK constraints, got {constraints}")
    require(int(constraints["unique_constraints"]) == 4, f"expected 4 unique constraints, got {constraints}")
    print("PASS: live schema exposes 8 foreign keys, 7 CHECK constraints and 4 unique constraints")

    totals = fetch_one(
        """SELECT COUNT(DISTINCT o.order_id) AS eligible_orders,
                  COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
           FROM orders o JOIN order_items oi USING (order_id)
           WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')"""
    )
    require(int(totals["eligible_orders"]) == 10, f"expected 10 eligible orders, got {totals}")
    require(float(totals["revenue"]) == 3780.0, f"expected GHS 3,780 revenue, got {totals}")
    print("PASS: eligible order revenue reconciles to GHS 3,780 across 10 orders")

    mismatches = fetch_one(
        """SELECT COUNT(*) AS count FROM (
             SELECT o.order_id
             FROM orders o LEFT JOIN order_items oi USING (order_id)
             GROUP BY o.order_id, o.total_amount
             HAVING o.total_amount <> COALESCE(SUM(oi.quantity * oi.unit_price), 0)
           ) inconsistent"""
    )
    require(int(mismatches["count"]) == 0, "some stored order totals do not match their item lines")
    print("PASS: every sample order total matches its item lines")

    invalid_reviews = fetch_one(
        """SELECT COUNT(*) AS count
           FROM reviews r
           WHERE NOT EXISTS (
             SELECT 1 FROM orders o JOIN order_items oi USING (order_id)
             WHERE o.customer_id = r.customer_id AND oi.product_id = r.product_id
               AND o.order_status IN ('Paid', 'Shipped', 'Delivered')
           )"""
    )
    require(int(invalid_reviews["count"]) == 0, "some reviews do not match an eligible customer purchase")
    print("PASS: all sample reviews match eligible purchases")

    preference_sums = fetch_one(
        """SELECT COUNT(*) AS count FROM (
             SELECT customer_id FROM customer_preferences
             GROUP BY customer_id HAVING ABS(SUM(preference_score) - 1) > 0.0001
           ) inconsistent"""
    )
    require(int(preference_sums["count"]) == 0, "a stored customer's preference scores do not sum to one")
    print("PASS: each customer's stored preference scores sum to one")

    client = create_app().test_client()
    dashboard = client.get("/api/dashboard")
    require(dashboard.status_code == 200, f"dashboard returned {dashboard.status_code}")
    require(float(dashboard.json["revenue"]) == 3780.0, "dashboard revenue differs from the SQL total")
    require(dashboard.json["eligible_orders"] == 10, "dashboard eligible order count differs")
    print("PASS: dashboard API returns matching revenue and order totals")

    category = client.get("/api/analysis/revenue?group_by=category")
    require(category.status_code == 200, f"category analysis returned {category.status_code}")
    require(round(sum(float(row["revenue"]) for row in category.json), 2) == 3780.0,
            "category revenues do not sum to total revenue")
    print("PASS: category revenue groups sum to total revenue")

    recommendations = client.get("/api/recommendations/1")
    require(recommendations.status_code == 200, f"recommendations returned {recommendations.status_code}")
    recommended_names = {row["name"] for row in recommendations.json}
    require(recommended_names == {"Hair Dryer", "Yoga Mat"},
            f"unexpected sample recommendations: {recommended_names}")
    print("PASS: customer 1 recommendations match the documented sample")

    for path in ("/", "/products", "/customers", "/orders", "/analytics", "/recommendations"):
        response = client.get(path)
        require(response.status_code == 200, f"page {path} returned {response.status_code}")
    print("PASS: all six browser page routes return successfully")

    query_path = Path(__file__).resolve().parent / "db" / "assessment_queries.sql"
    query_text = re.sub(r"(?m)^\s*--.*$", "", query_path.read_text(encoding="utf-8"))
    connection = connect()
    cursor = connection.cursor()
    try:
        statements = [statement.strip() for statement in query_text.split(";") if statement.strip()]
        for index, statement in enumerate(statements, start=1):
            cursor.execute(statement)
            if cursor.with_rows:
                cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
    print(f"PASS: all {len(statements)} assessment SQL statements execute")
    print("All read-only project checks passed.")


if __name__ == "__main__":
    main()
