-- ============================================================================
-- E-Commerce Analytics: showcase SQL queries (read-only)
-- Run:  mysql -u root -p ecommerce_analytics < backend/db/queries.sql
-- "Eligible" orders (counted as revenue) are Paid, Shipped and Delivered.
-- ============================================================================
USE ecommerce_analytics;

-- Q01 Row counts of every table (sanity check after loading data) ------------
SELECT 'categories' AS table_name, COUNT(*) AS row_count FROM categories
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'orders', COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'reviews', COUNT(*) FROM reviews
UNION ALL SELECT 'customer_preferences', COUNT(*) FROM customer_preferences;

-- Q02 Headline KPIs: revenue, orders, average order value --------------------
SELECT COUNT(*)                         AS eligible_orders,
       ROUND(SUM(total_amount), 2)      AS revenue_ghs,
       ROUND(AVG(total_amount), 2)      AS avg_order_value_ghs
FROM orders
WHERE order_status IN ('Paid', 'Shipped', 'Delivered');

-- Q03 Order status mix with percentage (window function over the grouped rows)
SELECT order_status,
       COUNT(*) AS orders,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS percent_of_orders
FROM orders
GROUP BY order_status
ORDER BY orders DESC;

-- Q04 Monthly revenue with month-over-month growth (LAG) ---------------------
WITH monthly AS (
    SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, SUM(total_amount) AS revenue
    FROM orders
    WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
)
SELECT month,
       ROUND(revenue, 2) AS revenue_ghs,
       ROUND(100 * (revenue - LAG(revenue) OVER (ORDER BY month)) / LAG(revenue) OVER (ORDER BY month), 1) AS growth_percent
FROM monthly
ORDER BY month;

-- Q05 Running (cumulative) revenue by month ---------------------------------
WITH monthly AS (
    SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, SUM(total_amount) AS revenue
    FROM orders WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
)
SELECT month, ROUND(revenue, 2) AS revenue_ghs,
       ROUND(SUM(revenue) OVER (ORDER BY month), 2) AS cumulative_revenue_ghs
FROM monthly ORDER BY month;

-- Q06 Revenue and share by category (JOIN + GROUP BY) ------------------------
SELECT c.category_name,
       SUM(oi.quantity)                              AS units_sold,
       ROUND(SUM(oi.quantity * oi.unit_price), 2)    AS revenue_ghs,
       ROUND(100 * SUM(oi.quantity * oi.unit_price) / SUM(SUM(oi.quantity * oi.unit_price)) OVER (), 2) AS revenue_share_percent
FROM order_items oi
JOIN orders o     ON o.order_id = oi.order_id
JOIN products p   ON p.product_id = oi.product_id
JOIN categories c ON c.category_id = p.category_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY c.category_id, c.category_name
ORDER BY revenue_ghs DESC;

-- Q07 Top 10 products by revenue, ranked within the whole shop (RANK) --------
SELECT RANK() OVER (ORDER BY SUM(oi.quantity * oi.unit_price) DESC) AS revenue_rank,
       p.product_name, c.category_name,
       SUM(oi.quantity) AS units_sold,
       ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue_ghs
FROM order_items oi
JOIN orders o     ON o.order_id = oi.order_id
JOIN products p   ON p.product_id = oi.product_id
JOIN categories c ON c.category_id = p.category_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY p.product_id, p.product_name, c.category_name
ORDER BY revenue_rank
LIMIT 10;

-- Q08 Best seller inside each category (ROW_NUMBER per partition) ------------
WITH product_sales AS (
    SELECT p.product_id, p.product_name, p.category_id, SUM(oi.quantity) AS units_sold
    FROM order_items oi
    JOIN orders o   ON o.order_id = oi.order_id
    JOIN products p ON p.product_id = oi.product_id
    WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY p.product_id, p.product_name, p.category_id
), ranked AS (
    SELECT ps.*, ROW_NUMBER() OVER (PARTITION BY ps.category_id ORDER BY ps.units_sold DESC) AS rn
    FROM product_sales ps
)
SELECT c.category_name, r.product_name, r.units_sold
FROM ranked r JOIN categories c ON c.category_id = r.category_id
WHERE r.rn = 1
ORDER BY r.units_sold DESC;

-- Q09 Products with rating, review count and sales (multiple LEFT JOINs) -----
SELECT p.product_id, p.product_name, p.price, p.stock_quantity,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       COUNT(DISTINCT r.review_id) AS reviews
FROM products p
LEFT JOIN reviews r ON r.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.price, p.stock_quantity
ORDER BY avg_rating DESC, reviews DESC;

-- Q10 Best-rated products that have at least 15 reviews (HAVING) -------------
SELECT p.product_name, ROUND(AVG(r.rating), 2) AS avg_rating, COUNT(*) AS reviews
FROM reviews r JOIN products p ON p.product_id = r.product_id
GROUP BY p.product_id, p.product_name
HAVING COUNT(*) >= 15
ORDER BY avg_rating DESC, reviews DESC
LIMIT 10;

-- Q11 Customers who never placed an eligible order (anti-join / NOT EXISTS) --
SELECT c.customer_id, c.first_name, c.last_name, c.location, c.registration_date
FROM customers c
WHERE NOT EXISTS (
    SELECT 1 FROM orders o
    WHERE o.customer_id = c.customer_id AND o.order_status IN ('Paid', 'Shipped', 'Delivered')
)
ORDER BY c.registration_date;

-- Q12 Top 10 customers by spending (CTE + JOIN) ------------------------------
WITH spend AS (
    SELECT customer_id, COUNT(*) AS orders, SUM(total_amount) AS spending, MAX(order_date) AS last_order
    FROM orders
    WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY customer_id
)
SELECT c.customer_id, CONCAT(c.first_name, ' ', c.last_name) AS customer, c.location,
       s.orders, ROUND(s.spending, 2) AS spending_ghs, s.last_order
FROM spend s JOIN customers c ON c.customer_id = s.customer_id
ORDER BY s.spending DESC
LIMIT 10;

-- Q13 Customer spending quartiles (NTILE) ------------------------------------
WITH spend AS (
    SELECT customer_id, SUM(total_amount) AS spending
    FROM orders WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY customer_id
)
SELECT quartile, COUNT(*) AS customers,
       ROUND(MIN(spending), 2) AS min_spend, ROUND(MAX(spending), 2) AS max_spend,
       ROUND(SUM(spending), 2) AS total_spend
FROM (SELECT spending, NTILE(4) OVER (ORDER BY spending DESC) AS quartile FROM spend) q
GROUP BY quartile ORDER BY quartile;

-- Q14 Repeat vs one-time buyers (subquery in FROM) ---------------------------
SELECT CASE WHEN orders >= 2 THEN 'Repeat buyer' ELSE 'One-time buyer' END AS buyer_type,
       COUNT(*) AS customers,
       ROUND(AVG(spending), 2) AS avg_spending_ghs
FROM (SELECT customer_id, COUNT(*) AS orders, SUM(total_amount) AS spending
      FROM orders WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
      GROUP BY customer_id) t
GROUP BY buyer_type;

-- Q15 Revenue by customer location -------------------------------------------
SELECT c.location, COUNT(DISTINCT c.customer_id) AS customers,
       COUNT(o.order_id) AS orders, ROUND(SUM(o.total_amount), 2) AS revenue_ghs,
       ROUND(SUM(o.total_amount) / COUNT(DISTINCT c.customer_id), 2) AS revenue_per_customer
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY c.location
ORDER BY revenue_ghs DESC;

-- Q16 Frequently bought together: product pairs (self-join) ------------------
SELECT p1.product_name AS product_a, p2.product_name AS product_b,
       COUNT(*) AS orders_together
FROM order_items a
JOIN order_items b ON a.order_id = b.order_id AND a.product_id < b.product_id
JOIN orders o      ON o.order_id = a.order_id
JOIN products p1   ON p1.product_id = a.product_id
JOIN products p2   ON p2.product_id = b.product_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY a.product_id, b.product_id, p1.product_name, p2.product_name
HAVING COUNT(*) >= 5
ORDER BY orders_together DESC
LIMIT 10;

-- Q17 Cart size: items per order distribution --------------------------------
SELECT items_in_order, COUNT(*) AS orders
FROM (SELECT order_id, COUNT(*) AS items_in_order FROM order_items GROUP BY order_id) t
GROUP BY items_in_order ORDER BY items_in_order;

-- Q18 Products selling above the average units (scalar subquery) -------------
SELECT p.product_name, SUM(oi.quantity) AS units_sold
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id AND o.order_status IN ('Paid', 'Shipped', 'Delivered')
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name
HAVING SUM(oi.quantity) > (
    SELECT AVG(units) FROM (
        SELECT SUM(oi2.quantity) AS units
        FROM order_items oi2 JOIN orders o2 ON o2.order_id = oi2.order_id
        WHERE o2.order_status IN ('Paid', 'Shipped', 'Delivered')
        GROUP BY oi2.product_id) per_product)
ORDER BY units_sold DESC;

-- Q19 Low-stock products that still sell well (restock list) -----------------
SELECT p.product_name, p.stock_quantity, COALESCE(s.units_sold, 0) AS units_sold
FROM products p
LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold
           FROM order_items oi JOIN orders o ON o.order_id = oi.order_id
           WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
           GROUP BY oi.product_id) s ON s.product_id = p.product_id
WHERE p.stock_quantity <= 10
ORDER BY units_sold DESC;

-- Q20 Cancellation and return rate by category -------------------------------
SELECT c.category_name,
       COUNT(DISTINCT o.order_id) AS orders_containing_category,
       ROUND(100 * COUNT(DISTINCT CASE WHEN o.order_status = 'Cancelled' THEN o.order_id END) / COUNT(DISTINCT o.order_id), 2) AS cancelled_percent,
       ROUND(100 * COUNT(DISTINCT CASE WHEN o.order_status = 'Returned'  THEN o.order_id END) / COUNT(DISTINCT o.order_id), 2) AS returned_percent
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
JOIN categories c   ON c.category_id = p.category_id
GROUP BY c.category_id, c.category_name
ORDER BY returned_percent DESC;

-- Q21 Customer retention: customers by month of first purchase and later buying
WITH first_purchase AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY customer_id
)
SELECT DATE_FORMAT(f.first_date, '%Y-%m') AS cohort_month,
       COUNT(*) AS new_customers,
       SUM(CASE WHEN EXISTS (SELECT 1 FROM orders o
                             WHERE o.customer_id = f.customer_id AND o.order_date > f.first_date
                               AND o.order_status IN ('Paid', 'Shipped', 'Delivered')) THEN 1 ELSE 0 END) AS came_back,
       ROUND(100 * SUM(CASE WHEN EXISTS (SELECT 1 FROM orders o
                             WHERE o.customer_id = f.customer_id AND o.order_date > f.first_date
                               AND o.order_status IN ('Paid', 'Shipped', 'Delivered')) THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_percent
FROM first_purchase f
GROUP BY cohort_month ORDER BY cohort_month;

-- Q22 Days between a customer's consecutive orders (LAG + DATEDIFF) ----------
WITH gaps AS (
    SELECT customer_id, order_date,
           DATEDIFF(order_date, LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)) AS days_since_previous
    FROM orders WHERE order_status IN ('Paid', 'Shipped', 'Delivered')
)
SELECT ROUND(AVG(days_since_previous), 1) AS avg_days_between_orders,
       MIN(days_since_previous) AS shortest_gap, MAX(days_since_previous) AS longest_gap
FROM gaps WHERE days_since_previous IS NOT NULL;

-- Q23 Customers' favourite category from their preference scores -------------
SELECT c.customer_id, CONCAT(c.first_name, ' ', c.last_name) AS customer,
       cat.category_name AS favourite_category, cp.preference_score
FROM customer_preferences cp
JOIN customers c  ON c.customer_id = cp.customer_id
JOIN categories cat ON cat.category_id = cp.category_id
WHERE cp.preference_score = (SELECT MAX(x.preference_score) FROM customer_preferences x
                             WHERE x.customer_id = cp.customer_id)
ORDER BY cp.preference_score DESC, c.customer_id
LIMIT 15;

-- Q24 Review activity vs sales per product (feeds the correlation analysis) --
SELECT p.product_name,
       COALESCE(s.units_sold, 0) AS units_sold,
       COALESCE(r.reviews, 0)    AS reviews,
       r.avg_rating
FROM products p
LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold
           FROM order_items oi JOIN orders o ON o.order_id = oi.order_id
           WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered') GROUP BY oi.product_id) s ON s.product_id = p.product_id
LEFT JOIN (SELECT product_id, COUNT(*) AS reviews, ROUND(AVG(rating), 2) AS avg_rating
           FROM reviews GROUP BY product_id) r ON r.product_id = p.product_id
ORDER BY units_sold DESC;

-- Q25 Price changes: orders placed before vs after the June 2026 increase ----
SELECT p.product_name, p.price AS current_price,
       MIN(oi.unit_price) AS lowest_price_charged, MAX(oi.unit_price) AS highest_price_charged
FROM products p JOIN order_items oi ON oi.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.price
HAVING MIN(oi.unit_price) <> MAX(oi.unit_price);

-- Q26 Data quality: order totals that do not equal the sum of their lines ----
SELECT o.order_id, o.total_amount, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS lines_total
FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id, o.total_amount
HAVING ABS(o.total_amount - SUM(oi.quantity * oi.unit_price)) > 0.005;   -- expect 0 rows

-- Q27 Data quality: reviews written before the customer bought the product ---
SELECT r.review_id FROM reviews r
WHERE NOT EXISTS (SELECT 1 FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
                  WHERE o.customer_id = r.customer_id AND oi.product_id = r.product_id
                    AND o.order_date <= r.review_date);                   -- expect 0 rows

-- Q28 Query plan: proves the index on orders.order_date is used --------------
EXPLAIN SELECT order_id, total_amount FROM orders
WHERE order_date BETWEEN '2026-06-01' AND '2026-06-30';
