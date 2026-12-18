from flask import Blueprint, jsonify, request

from app.db import fetch_all, fetch_one
from app.logic import customer_metrics, segment_for


def all_customer_metrics():
    rows = fetch_all(
        """SELECT c.customer_id, c.registration_date, o.order_id,
                  o.order_date, o.total_amount
           FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
             AND o.order_status IN ('Paid','Shipped','Delivered')"""
    )
    metrics = customer_metrics(rows)
    for metric in metrics:
        metric["segment"] = segment_for(metric, metrics)
    return metrics


api = Blueprint("api", __name__, url_prefix="/api")


def positive_id(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


@api.get("/categories")
def categories():
    rows = fetch_all(
        """SELECT c.category_id AS id, c.category_name AS name,
                  COUNT(p.product_id) AS product_count
           FROM categories c LEFT JOIN products p USING (category_id)
           GROUP BY c.category_id, c.category_name
           ORDER BY c.category_name"""
    )
    return jsonify(rows)


@api.get("/products")
def products():
    clauses = []
    params = []
    category_id = request.args.get("category_id")
    if category_id is not None:
        parsed = positive_id(category_id)
        if parsed is None:
            return jsonify({"error": "category_id must be a positive whole number."}), 400
        clauses.append("p.category_id = %s")
        params.append(parsed)

    search = request.args.get("search", "").strip()
    if search:
        clauses.append("p.product_name LIKE %s")
        params.append(f"%{search}%")

    stock_status = request.args.get("stock_status")
    if stock_status:
        stock_filters = {"in_stock": "p.stock_quantity > 10",
                         "low_stock": "p.stock_quantity BETWEEN 1 AND 10",
                         "out_of_stock": "p.stock_quantity = 0"}
        if stock_status not in stock_filters:
            return jsonify({"error": "stock_status must be in_stock, low_stock or out_of_stock."}), 400
        clauses.append(stock_filters[stock_status])

    sort_by = request.args.get("sort_by", "name")
    sort_orders = {
        "name": "p.product_name ASC",
        "price_low": "p.price ASC",
        "price_high": "p.price DESC",
        "rating": "average_rating DESC, p.product_name ASC",
        "stock": "p.stock_quantity DESC, p.product_name ASC",
    }
    if sort_by not in sort_orders:
        return jsonify({"error": "Unknown product sort order."}), 400

    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    rows = fetch_all(
        """SELECT p.product_id AS id, p.product_name AS name,
                  c.category_name AS category, p.price, p.stock_quantity,
                  CASE WHEN p.stock_quantity = 0 THEN 'out_of_stock'
                       WHEN p.stock_quantity <= 10 THEN 'low_stock'
                       ELSE 'in_stock' END AS stock_status,
                  ROUND(AVG(r.rating), 2) AS average_rating,
                  COUNT(DISTINCT r.review_id) AS review_count
           FROM products p JOIN categories c USING (category_id)
           LEFT JOIN reviews r USING (product_id)""" + where +
        " GROUP BY p.product_id, c.category_name ORDER BY " + sort_orders[sort_by] + " LIMIT 100",
        params,
    )
    return jsonify(rows)


@api.get("/products/<product_id>")
def product_detail(product_id):
    parsed = positive_id(product_id)
    if parsed is None:
        return jsonify({"error": "Product id must be a positive whole number."}), 400
    product = fetch_one(
        """SELECT p.product_id AS id, p.product_name AS name,
                  c.category_name AS category, p.price, p.stock_quantity
           FROM products p JOIN categories c USING (category_id)
           WHERE p.product_id = %s""", (parsed,)
    )
    if product is None:
        return jsonify({"error": "Product not found."}), 404
    stats = fetch_one(
        """SELECT COALESCE(s.units_sold, 0) AS units_sold,
                  COALESCE(s.order_count, 0) AS order_count,
                  COALESCE(s.revenue, 0) AS revenue,
                  r.average_rating, COALESCE(r.review_count, 0) AS review_count
           FROM products p
           LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold,
                             COUNT(DISTINCT o.order_id) AS order_count,
                             SUM(oi.quantity * oi.unit_price) AS revenue
                      FROM order_items oi JOIN orders o USING(order_id)
                      WHERE o.order_status IN ('Paid','Shipped','Delivered')
                      GROUP BY oi.product_id) s USING(product_id)
           LEFT JOIN (SELECT product_id, AVG(rating) AS average_rating, COUNT(*) AS review_count
                      FROM reviews GROUP BY product_id) r USING(product_id)
           WHERE p.product_id = %s""", (parsed,)
    )
    product.update(stats or {})
    product["rating_counts"] = fetch_all(
        """SELECT rating, COUNT(*) AS review_count FROM reviews
           WHERE product_id = %s GROUP BY rating ORDER BY rating""", (parsed,)
    )
    product["reviews"] = fetch_all(
        """SELECT r.rating, r.review_comment, r.review_date,
                  CONCAT(c.first_name, ' ', c.last_name) AS customer
           FROM reviews r JOIN customers c USING (customer_id)
           WHERE r.product_id = %s ORDER BY r.review_date DESC, r.review_id DESC LIMIT 5""",
        (parsed,),
    )
    return jsonify(product)


def page_args(default_per_page=25, max_per_page=500):
    """Read ?page= and ?per_page= safely. Returns (page, per_page, error_response)."""
    page = request.args.get("page", "1")
    per_page = request.args.get("per_page", str(default_per_page))
    if not page.isdigit() or int(page) < 1:
        return None, None, (jsonify({"error": "page must be a positive whole number."}), 400)
    if not per_page.isdigit() or not 1 <= int(per_page) <= max_per_page:
        return None, None, (jsonify({"error": f"per_page must be from 1 to {max_per_page}."}), 400)
    return int(page), int(per_page), None


def with_total(rows, total):
    response = jsonify(rows)
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
    return response


@api.get("/customers")
def customers():
    clauses = []
    params = []
    segment = request.args.get("segment")
    if segment and segment not in {"VIP", "Regular", "New", "Occasional", "Inactive"}:
        return jsonify({"error": "Unknown customer segment."}), 400
    sort_by = request.args.get("sort_by", "name")
    sort_keys = {"name": lambda r: (r["last_name"], r["first_name"]),
                 "spending": lambda r: -float(r["spending"]),
                 "orders": lambda r: -r["order_count"]}
    if sort_by not in sort_keys:
        return jsonify({"error": "sort_by must be name, spending or orders."}), 400
    page, per_page, error = page_args()
    if error:
        return error
    metrics = {row["customer_id"]: row for row in all_customer_metrics()}
    location = request.args.get("location", "").strip()
    if location:
        clauses.append("c.location = %s")
        params.append(location)
    search = request.args.get("search", "").strip()
    if search:
        clauses.append("(c.first_name LIKE %s OR c.last_name LIKE %s OR c.email LIKE %s)")
        params.extend([f"%{search}%"] * 3)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    rows = fetch_all(
        """SELECT c.customer_id AS id, c.first_name, c.last_name, c.email,
                  c.location, c.registration_date,
                  COUNT(DISTINCT o.order_id) AS order_count,
                  COALESCE(SUM(CASE WHEN o.order_status IN ('Paid','Shipped','Delivered')
                                    THEN o.total_amount ELSE 0 END), 0) AS spending
           FROM customers c LEFT JOIN orders o USING (customer_id)""" + where +
        " GROUP BY c.customer_id", params
    )
    for row in rows:
        row["segment"] = metrics.get(row["id"], {}).get("segment", "Inactive")
    if segment:
        rows = [row for row in rows if row["segment"] == segment]
    rows.sort(key=sort_keys[sort_by])
    total = len(rows)
    start = (page - 1) * per_page
    return with_total(rows[start:start + per_page], total)


@api.get("/locations")
def locations():
    return jsonify(fetch_all(
        """SELECT location, COUNT(*) AS customers FROM customers
           WHERE location IS NOT NULL GROUP BY location ORDER BY location"""))


@api.get("/customers/<customer_id>")
def customer_detail(customer_id):
    parsed = positive_id(customer_id)
    if parsed is None:
        return jsonify({"error": "Customer id must be a positive whole number."}), 400
    customer = fetch_one(
        """SELECT customer_id AS id, first_name, last_name, email, location,
                  registration_date FROM customers WHERE customer_id = %s""", (parsed,)
    )
    if customer is None:
        return jsonify({"error": "Customer not found."}), 404
    metric = next((row for row in all_customer_metrics() if row["customer_id"] == parsed), None)
    customer["segment"] = metric["segment"] if metric else "Inactive"
    customer["order_count"] = metric["orders"] if metric else 0
    customer["spending"] = metric["spending"] if metric else 0
    customer["average_order_value"] = round(metric["spending"] / metric["orders"], 2) if metric and metric["orders"] else 0
    customer["days_since_last_order"] = metric["days_since_last_order"] if metric else None
    customer["first_order_date"] = metric["first_order"] if metric else None
    customer["last_order_date"] = metric["last_order"] if metric else None
    customer["preferences"] = fetch_all(
        """SELECT c.category_name AS category, cp.preference_score AS score
           FROM customer_preferences cp JOIN categories c USING(category_id)
           WHERE cp.customer_id = %s ORDER BY cp.preference_score DESC""", (parsed,)
    )
    customer["orders"] = fetch_all(
        """SELECT order_id AS id, order_date, order_status, total_amount
           FROM orders WHERE customer_id = %s ORDER BY order_date DESC, order_id DESC LIMIT 10""",
        (parsed,),
    )
    return jsonify(customer)


@api.get("/orders")
def orders():
    clauses = []
    params = []
    customer_id = request.args.get("customer_id")
    if customer_id is not None:
        parsed = positive_id(customer_id)
        if parsed is None:
            return jsonify({"error": "customer_id must be a positive whole number."}), 400
        clauses.append("o.customer_id = %s")
        params.append(parsed)
    status = request.args.get("status")
    if status:
        if status not in {"Pending", "Paid", "Shipped", "Delivered", "Cancelled", "Returned"}:
            return jsonify({"error": "Unknown order status."}), 400
        clauses.append("o.order_status = %s")
        params.append(status)
    search = request.args.get("search", "").strip()
    if search:
        clauses.append("(CAST(o.order_id AS CHAR) LIKE %s OR c.first_name LIKE %s OR c.last_name LIKE %s)")
        params.extend([f"%{search}%"] * 3)
    for key, operator in (("from", ">="), ("to", "<=")):
        value = request.args.get(key)
        if value:
            try:
                from datetime import date
                date.fromisoformat(value)
            except ValueError:
                return jsonify({"error": f"{key} must use YYYY-MM-DD format."}), 400
            clauses.append(f"o.order_date {operator} %s")
            params.append(value)
    if request.args.get("from") and request.args.get("to") and request.args["from"] > request.args["to"]:
        return jsonify({"error": "from must be on or before to."}), 400
    page, per_page, error = page_args(default_per_page=100, max_per_page=200)
    if error:
        return error
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = fetch_one(
        "SELECT COUNT(*) AS n FROM orders o JOIN customers c USING (customer_id)" + where, params
    )["n"]
    params.extend([per_page, (page - 1) * per_page])
    return with_total(fetch_all(
        """SELECT o.order_id AS id, o.order_date, o.order_status, o.total_amount,
                  CONCAT(c.first_name, ' ', c.last_name) AS customer,
                  COUNT(oi.order_item_id) AS item_count
           FROM orders o JOIN customers c USING (customer_id)
           LEFT JOIN order_items oi USING (order_id)""" + where +
        " GROUP BY o.order_id ORDER BY o.order_date DESC, o.order_id DESC LIMIT %s OFFSET %s",
        params,
    ), total)


@api.get("/orders/<order_id>")
def order_detail(order_id):
    parsed = positive_id(order_id)
    if parsed is None:
        return jsonify({"error": "Order id must be a positive whole number."}), 400
    order = fetch_one(
        """SELECT o.order_id AS id, o.order_date, o.order_status, o.total_amount,
                  CONCAT(c.first_name, ' ', c.last_name) AS customer
           FROM orders o JOIN customers c USING (customer_id) WHERE o.order_id = %s""",
        (parsed,),
    )
    if order is None:
        return jsonify({"error": "Order not found."}), 404
    order["items"] = fetch_all(
        """SELECT p.product_name AS product, oi.quantity, oi.unit_price,
                  oi.quantity * oi.unit_price AS line_total
           FROM order_items oi JOIN products p USING (product_id)
           WHERE oi.order_id = %s""", (parsed,)
    )
    return jsonify(order)


@api.get("/dashboard")
def dashboard_data():
    from datetime import date

    start, end = request.args.get("from"), request.args.get("to")
    try:
        start_date = date.fromisoformat(start) if start else None
        end_date = date.fromisoformat(end) if end else None
    except ValueError:
        return jsonify({"error": "Dates must use YYYY-MM-DD format."}), 400
    if start_date and end_date and start_date > end_date:
        return jsonify({"error": "from must be on or before to."}), 400
    summary = fetch_one(
        """SELECT (SELECT COUNT(*) FROM customers) AS customers,
                  (SELECT COUNT(*) FROM products) AS products,
                  (SELECT COUNT(*) FROM categories) AS categories,
                  (SELECT COUNT(*) FROM orders) AS orders,
                  (SELECT COUNT(*) FROM orders WHERE order_status IN ('Paid','Shipped','Delivered')) AS eligible_orders,
                  (SELECT COUNT(*) FROM reviews) AS reviews,
                  (SELECT MAX(order_date) FROM orders) AS latest_data_date,
                  (SELECT COALESCE(SUM(oi.quantity * oi.unit_price), 0)
                   FROM order_items oi JOIN orders o USING (order_id)
                   WHERE o.order_status IN ('Paid','Shipped','Delivered')) AS revenue"""
    )
    if start or end:
        clauses = []
        params = []
        if start:
            clauses.append("order_date >= %s")
            params.append(start)
        if end:
            clauses.append("order_date <= %s")
            params.append(end)
        filtered = fetch_one(
            """SELECT COUNT(*) AS orders,
                      COUNT(CASE WHEN order_status IN ('Paid','Shipped','Delivered') THEN 1 END) AS eligible_orders,
                      COALESCE(SUM(CASE WHEN order_status IN ('Paid','Shipped','Delivered')
                                        THEN total_amount ELSE 0 END), 0) AS revenue
               FROM orders WHERE """ + " AND ".join(clauses), params
        )
        summary.update(filtered)
    summary["best_sellers"] = fetch_all(
        """SELECT p.product_id AS id, p.product_name AS name,
                  SUM(oi.quantity) AS units_sold
           FROM order_items oi JOIN orders o USING (order_id)
           JOIN products p USING (product_id)
           WHERE o.order_status IN ('Paid','Shipped','Delivered')
           GROUP BY p.product_id ORDER BY units_sold DESC LIMIT 5"""
    )
    latest = summary.get("latest_data_date")
    if latest:
        summary["last_30_days"] = fetch_one(
            """SELECT COUNT(DISTINCT o.order_id) AS orders,
                      COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue,
                      (SELECT COUNT(*) FROM orders c WHERE c.order_status = 'Cancelled'
                       AND c.order_date > DATE_SUB(%s, INTERVAL 30 DAY)
                       AND c.order_date <= %s) AS cancelled_orders
               FROM orders o LEFT JOIN order_items oi USING(order_id)
               WHERE o.order_status IN ('Paid','Shipped','Delivered')
                 AND o.order_date > DATE_SUB(%s, INTERVAL 30 DAY) AND o.order_date <= %s""",
            (latest, latest, latest, latest),
        )
    else:
        summary["last_30_days"] = {"orders": 0, "revenue": 0, "cancelled_orders": 0}
    summary["average_order_value"] = round(float(summary["revenue"]) / max(1, int(summary.get("eligible_orders") or summary["orders"])), 2)
    summary["segments"] = [
        {"segment": row["segment"], "customers": row["customers"]}
        for row in segment_summary().get_json()
    ]
    return jsonify(summary)


@api.get("/dashboard/charts")
def dashboard_charts():
    from datetime import date

    start, end = request.args.get("from"), request.args.get("to")
    try:
        start_date = date.fromisoformat(start) if start else None
        end_date = date.fromisoformat(end) if end else None
    except ValueError:
        return jsonify({"error": "Dates must use YYYY-MM-DD format."}), 400
    if start_date and end_date and start_date > end_date:
        return jsonify({"error": "from must be on or before to."}), 400

    date_filters = []
    params = []
    if start:
        date_filters.append("o.order_date >= %s")
        params.append(start)
    if end:
        date_filters.append("o.order_date <= %s")
        params.append(end)
    date_sql = " AND " + " AND ".join(date_filters) if date_filters else ""

    monthly = fetch_all(
        """SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS month,
                  SUM(CASE WHEN o.order_status IN ('Paid','Shipped','Delivered')
                           THEN oi.quantity * oi.unit_price ELSE 0 END) AS revenue,
                  COUNT(DISTINCT o.order_id) AS orders,
                  COUNT(DISTINCT o.customer_id) AS customers
           FROM orders o LEFT JOIN order_items oi USING(order_id)
           WHERE 1=1""" + date_sql + " GROUP BY month ORDER BY month", params
    )
    statuses = fetch_all(
        """SELECT order_status AS status, COUNT(*) AS orders
           FROM orders o WHERE 1=1""" + date_sql +
        " GROUP BY order_status ORDER BY orders DESC", params
    )
    top_products = fetch_all(
        """SELECT p.product_name AS name, SUM(oi.quantity) AS units
           FROM order_items oi JOIN orders o USING(order_id)
           JOIN products p USING(product_id)
           WHERE o.order_status IN ('Paid','Shipped','Delivered')""" + date_sql +
        " GROUP BY p.product_id ORDER BY units DESC LIMIT 5", params
    )
    return jsonify({"monthly": monthly, "statuses": statuses, "top_products": top_products})


@api.get("/analysis/segments")
def segment_summary():
    metrics = all_customer_metrics()
    from collections import defaultdict
    totals = defaultdict(lambda: {"customers": 0, "orders": 0, "revenue": 0.0})
    for metric in metrics:
        group = totals[metric["segment"]]
        group["customers"] += 1
        group["orders"] += metric["orders"]
        group["revenue"] += metric["spending"]
    count = len(metrics)
    return jsonify([{"segment": segment, **values,
                     "share_percent": round(100 * values["customers"] / count, 2) if count else 0}
                    for segment, values in totals.items()])


@api.get("/analysis/customers")
def ranked_customers():
    from app.db import fetch_all
    try:
        limit = int(request.args.get("n", "10"))
        min_orders = int(request.args.get("min_orders", "0"))
    except ValueError:
        return jsonify({"error": "n and min_orders must be whole numbers."}), 400
    if not 1 <= limit <= 100 or min_orders < 0:
        return jsonify({"error": "n must be from 1 to 100 and min_orders cannot be negative."}), 400
    sort_by = request.args.get("sort_by", "spending")
    if sort_by not in {"spending", "orders", "recency"}:
        return jsonify({"error": "sort_by must be spending, orders or recency."}), 400
    segment = request.args.get("segment")
    if segment and segment not in {"VIP", "Regular", "New", "Occasional", "Inactive"}:
        return jsonify({"error": "Unknown customer segment."}), 400
    metrics = {row["customer_id"]: row for row in all_customer_metrics()}
    customer_rows = fetch_all(
        """SELECT customer_id AS id, first_name, last_name, email FROM customers"""
    )
    results = []
    for customer in customer_rows:
        metric = metrics[customer["id"]]
        if metric["orders"] < min_orders or (segment and metric["segment"] != segment):
            continue
        results.append({**customer, **metric})
    results.sort(key=lambda row: (row["days_since_last_order"] is None, row["days_since_last_order"] or 0) if sort_by == "recency" else row["orders"] if sort_by == "orders" else row["spending"], reverse=(sort_by != "recency"))
    for row in results:
        row.pop("first_order", None)
        row.pop("last_order", None)
    return jsonify(results[:limit])
