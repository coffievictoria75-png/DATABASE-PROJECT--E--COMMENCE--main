from datetime import date

from flask import Blueprint, jsonify, request

from app.db import fetch_all, fetch_one
from app.logic import customer_metrics, popularity_scores, segment_for


analysis = Blueprint("analysis", __name__, url_prefix="/api")


@analysis.get("/analysis/revenue")
def revenue():
    group_by = request.args.get("group_by", "month")
    fields = {
        "month": ("DATE_FORMAT(o.order_date, '%Y-%m')", "month"),
        "category": ("c.category_name", "category"),
        "product": ("p.product_name", "product"),
        "customer": ("o.customer_id", "customer_id"),
    }
    if group_by not in fields:
        return jsonify({"error": "group_by must be month, category, product or customer."}), 400
    expression, label = fields[group_by]
    clauses = ["o.order_status IN ('Paid','Shipped','Delivered')"]
    params = []
    start, end = request.args.get("from"), request.args.get("to")
    try:
        start_date = date.fromisoformat(start) if start else None
        end_date = date.fromisoformat(end) if end else None
    except ValueError:
        return jsonify({"error": "Dates must use YYYY-MM-DD format."}), 400
    if start_date and end_date and start_date > end_date:
        return jsonify({"error": "from must be on or before to."}), 400
    if start:
        clauses.append("o.order_date >= %s")
        params.append(start)
    if end:
        clauses.append("o.order_date <= %s")
        params.append(end)
    where = " AND ".join(clauses)
    rows = fetch_all(
        f"""SELECT {expression} AS label,
                   SUM(oi.quantity * oi.unit_price) AS revenue,
                   COUNT(DISTINCT o.order_id) AS orders,
                   SUM(oi.quantity) AS units
            FROM orders o JOIN order_items oi USING (order_id)
            JOIN products p USING (product_id) JOIN categories c USING (category_id)
            WHERE {where} GROUP BY label ORDER BY label""", params
    )
    total = sum(float(row["revenue"]) for row in rows)
    for row in rows:
        row[label] = row.pop("label")
        row["share_percent"] = round(100 * float(row["revenue"]) / total, 2) if total else 0
    return jsonify(rows)


@analysis.get("/analysis/products")
def product_ranking():
    sort_by = request.args.get("sort_by", "units")
    sort_columns = {"units": "units_sold", "revenue": "revenue", "rating": "average_rating", "popularity": "popularity_score"}
    if sort_by not in sort_columns:
        return jsonify({"error": "sort_by must be units, revenue, rating or popularity."}), 400
    try:
        limit = int(request.args.get("n", "10"))
    except ValueError:
        return jsonify({"error": "n must be a positive whole number no greater than 100."}), 400
    if not 1 <= limit <= 100:
        return jsonify({"error": "n must be a positive whole number no greater than 100."}), 400
    rows = fetch_all(
        """SELECT p.product_id AS id, p.product_name AS name, c.category_name AS category,
                  COALESCE(s.units_sold, 0) AS units_sold, COALESCE(s.revenue, 0) AS revenue,
                  r.average_rating, COALESCE(r.review_count, 0) AS review_count
           FROM products p JOIN categories c USING(category_id)
           LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold,
                             SUM(oi.quantity * oi.unit_price) AS revenue
                      FROM order_items oi JOIN orders o USING(order_id)
                      WHERE o.order_status IN ('Paid','Shipped','Delivered')
                      GROUP BY oi.product_id) s USING(product_id)
           LEFT JOIN (SELECT product_id, AVG(rating) AS average_rating, COUNT(*) AS review_count
                      FROM reviews GROUP BY product_id) r USING(product_id)"""
    )
    popularity_scores(rows)
    rows.sort(key=lambda row: row[sort_columns[sort_by]] or 0, reverse=True)
    return jsonify(rows[:limit])


@analysis.get("/analysis/together")
def together():
    raw_product_id = request.args.get("product_id")
    try:
        product_id = int(raw_product_id)
        support = int(request.args.get("min_support", "2"))
        limit = int(request.args.get("n", "5"))
    except (TypeError, ValueError):
        return jsonify({"error": "product_id, min_support and n must be positive whole numbers."}), 400
    if product_id < 1 or support < 1 or not 1 <= limit <= 100:
        return jsonify({"error": "product_id, min_support and n must be positive; n cannot exceed 100."}), 400
    rows = fetch_all(
        """SELECT other.product_id AS id, p.product_name AS name,
                  COUNT(DISTINCT base.order_id) AS orders_together
           FROM order_items base JOIN orders o USING (order_id)
           JOIN order_items other ON other.order_id = base.order_id AND other.product_id <> base.product_id
           JOIN products p ON p.product_id = other.product_id
           WHERE base.product_id = %s AND o.order_status IN ('Paid','Shipped','Delivered')
           GROUP BY other.product_id HAVING orders_together >= %s
           ORDER BY orders_together DESC, name LIMIT %s""", (product_id, support, limit)
    )
    base = fetch_one(
        """SELECT COUNT(DISTINCT oi.order_id) AS count FROM order_items oi
           JOIN orders o USING(order_id) WHERE oi.product_id = %s
           AND o.order_status IN ('Paid','Shipped','Delivered')""", (product_id,)
    )
    denominator = base["count"] if base else 0
    for row in rows:
        row["share_percent"] = round(100 * row["orders_together"] / denominator, 2) if denominator else 0
    return jsonify(rows)


@analysis.get("/recommendations/<customer_id>")
def recommendations(customer_id):
    try:
        customer_id = int(customer_id)
        limit = int(request.args.get("n", "5"))
    except ValueError:
        return jsonify({"error": "Customer id and n must be positive whole numbers."}), 400
    if customer_id < 1 or not 1 <= limit <= 20:
        return jsonify({"error": "Customer id must be positive and n must be from 1 to 20."}), 400
    if not fetch_one("SELECT customer_id FROM customers WHERE customer_id = %s", (customer_id,)):
        return jsonify({"error": "Customer not found."}), 404
    bought = fetch_all(
        """SELECT DISTINCT oi.product_id FROM order_items oi JOIN orders o USING(order_id)
           WHERE o.customer_id = %s AND o.order_status IN ('Paid','Shipped','Delivered')""", (customer_id,)
    )
    excluded = {row["product_id"] for row in bought}
    prefs = fetch_all(
        """SELECT category_id, preference_score FROM customer_preferences
           WHERE customer_id = %s ORDER BY preference_score DESC""", (customer_id,)
    )
    recs = []
    for pref in prefs:
        candidates = fetch_all(
            """SELECT p.product_id AS id, p.product_name AS name, c.category_name AS category,
                      p.price, p.category_id, COALESCE(s.units_sold, 0) AS units_sold,
                      COALESCE(r.average_rating, 0) AS average_rating,
                      COALESCE(r.review_count, 0) AS review_count
               FROM products p JOIN categories c USING(category_id)
               LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold
                          FROM order_items oi JOIN orders o USING(order_id)
                          WHERE o.order_status IN ('Paid','Shipped','Delivered')
                          GROUP BY oi.product_id) s USING(product_id)
               LEFT JOIN (SELECT product_id, AVG(rating) AS average_rating, COUNT(*) AS review_count
                          FROM reviews GROUP BY product_id) r USING(product_id)
               WHERE p.category_id = %s AND p.stock_quantity > 0
               ORDER BY units_sold DESC, average_rating DESC, review_count DESC""", (pref["category_id"],)
        )
        for candidate in candidates:
            if candidate["id"] not in excluded:
                share = round(float(pref["preference_score"]) * 100)
                units = int(candidate.pop("units_sold", 0) or 0)
                rating = float(candidate.pop("average_rating", 0) or 0)
                candidate.pop("review_count", None)
                why = f"{share}% of this customer's purchases are {candidate['category']}; {units} units sold"
                why += f", rated {rating:.1f}/5." if rating else "."
                candidate.update(recommendation_type="category_preference", reason=why)
                recs.append(candidate)
                excluded.add(candidate["id"])
                if len(recs) == limit:
                    return jsonify(recs)
    purchased_products = [row["product_id"] for row in bought]
    if purchased_products and len(recs) < limit:
        placeholders = ",".join(["%s"] * len(purchased_products))
        related = fetch_all(
            f"""SELECT p.product_id AS id, p.product_name AS name,
                       c.category_name AS category, p.price, p.category_id,
                       COUNT(DISTINCT shared.order_id) AS together_count
                FROM order_items source
                JOIN order_items shared ON shared.order_id = source.order_id
                JOIN orders o ON o.order_id = shared.order_id
                JOIN products p ON p.product_id = shared.product_id
                JOIN categories c ON c.category_id = p.category_id
                WHERE source.product_id IN ({placeholders})
                  AND shared.product_id NOT IN ({placeholders})
                  AND p.stock_quantity > 0
                  AND o.order_status IN ('Paid','Shipped','Delivered')
                GROUP BY p.product_id
                ORDER BY together_count DESC, p.product_name LIMIT %s""",
            (*purchased_products, *purchased_products, limit - len(recs)),
        )
        for candidate in related:
            candidate.pop("together_count", None)
            candidate.update(recommendation_type="frequently_bought_together", reason="Often bought with products this customer has purchased.")
            recs.append(candidate)
            excluded.add(candidate["id"])
    if len(recs) >= limit:
        return jsonify(recs[:limit])
    popular = fetch_all(
        """SELECT p.product_id AS id, p.product_name AS name,
                  c.category_name AS category, p.price, p.category_id,
                  COALESCE(s.units_sold, 0) AS units_sold,
                  COALESCE(r.average_rating, 0) AS average_rating,
                  COALESCE(r.review_count, 0) AS review_count
           FROM products p JOIN categories c USING(category_id)
           LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold
                      FROM order_items oi JOIN orders o USING(order_id)
                      WHERE o.order_status IN ('Paid','Shipped','Delivered')
                      GROUP BY oi.product_id) s USING(product_id)
           LEFT JOIN (SELECT product_id, AVG(rating) AS average_rating, COUNT(*) AS review_count
                      FROM reviews GROUP BY product_id) r USING(product_id)
           WHERE p.stock_quantity > 0"""
    )
    popularity_scores(popular)
    popular.sort(key=lambda row: row["popularity_score"], reverse=True)
    for candidate in popular:
        if candidate["id"] not in excluded:
            candidate.update(recommendation_type="popularity", reason="Popular product currently in stock.")
            candidate.pop("units_sold", None)
            candidate.pop("average_rating", None)
            candidate.pop("review_count", None)
            candidate.pop("popularity_score", None)
            recs.append(candidate)
            if len(recs) == limit:
                break
    return jsonify(recs)
