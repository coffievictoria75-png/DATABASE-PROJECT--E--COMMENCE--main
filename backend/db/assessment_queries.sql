USE ecommerce_analytics;

-- 1. Monthly revenue. Only Paid, Shipped and Delivered orders are included.
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS month,
       SUM(oi.quantity * oi.unit_price) AS revenue,
       COUNT(DISTINCT o.order_id) AS eligible_orders,
       SUM(oi.quantity) AS units_sold
FROM orders o
JOIN order_items oi USING (order_id)
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY month
ORDER BY month;

-- 2. Revenue and contribution by product category.
SELECT c.category_name,
       SUM(oi.quantity * oi.unit_price) AS revenue,
       SUM(oi.quantity) AS units_sold,
       COUNT(DISTINCT o.order_id) AS eligible_orders,
       ROUND(100 * SUM(oi.quantity * oi.unit_price) / totals.total_revenue, 2) AS revenue_share_percent
FROM orders o
JOIN order_items oi USING (order_id)
JOIN products p USING (product_id)
JOIN categories c USING (category_id)
CROSS JOIN (
    SELECT SUM(eligible_items.quantity * eligible_items.unit_price) AS total_revenue
    FROM orders eligible_orders
    JOIN order_items eligible_items USING (order_id)
    WHERE eligible_orders.order_status IN ('Paid', 'Shipped', 'Delivered')
) totals
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY c.category_id, c.category_name, totals.total_revenue
ORDER BY revenue DESC;

-- 3. Product performance, ratings and a popularity index matching app/logic.py.
WITH sales AS (
    SELECT oi.product_id,
           SUM(oi.quantity) AS units_sold,
           SUM(oi.quantity * oi.unit_price) AS revenue
    FROM order_items oi
    JOIN orders o USING (order_id)
    WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY oi.product_id
), review_stats AS (
    SELECT product_id, AVG(rating) AS average_rating, COUNT(*) AS review_count
    FROM reviews
    GROUP BY product_id
), maxima AS (
    SELECT COALESCE(MAX(units_sold), 0) AS max_units,
           COALESCE(MAX(review_count), 0) AS max_reviews
    FROM products p
    LEFT JOIN sales s USING (product_id)
    LEFT JOIN review_stats r USING (product_id)
)
SELECT p.product_name,
       c.category_name,
       COALESCE(s.units_sold, 0) AS units_sold,
       COALESCE(s.revenue, 0) AS revenue,
       r.average_rating,
       COALESCE(r.review_count, 0) AS review_count,
       ROUND(
           0.50 * COALESCE(s.units_sold / NULLIF(m.max_units, 0), 0)
         + 0.30 * COALESCE(r.average_rating / 5, 0)
         + 0.20 * COALESCE(r.review_count / NULLIF(m.max_reviews, 0), 0),
           4
       ) AS popularity_score
FROM products p
JOIN categories c USING (category_id)
LEFT JOIN sales s USING (product_id)
LEFT JOIN review_stats r USING (product_id)
CROSS JOIN maxima m
ORDER BY units_sold DESC, p.product_name;

-- 4. Customer purchasing summary. Spending is based on eligible order totals.
SELECT c.customer_id,
       CONCAT(c.first_name, ' ', c.last_name) AS customer,
       c.location,
       COUNT(o.order_id) AS eligible_orders,
       COALESCE(SUM(o.total_amount), 0) AS eligible_spending,
       MIN(o.order_date) AS first_eligible_order,
       MAX(o.order_date) AS last_eligible_order
FROM customers c
LEFT JOIN orders o
       ON o.customer_id = c.customer_id
      AND o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY c.customer_id, customer, c.location
ORDER BY eligible_spending DESC;

-- 5. Frequently bought together pairs. Each pair is counted once per order.
SELECT p1.product_name AS product_a,
       p2.product_name AS product_b,
       COUNT(DISTINCT oi1.order_id) AS orders_together
FROM order_items oi1
JOIN order_items oi2
  ON oi2.order_id = oi1.order_id
 AND oi1.product_id < oi2.product_id
JOIN orders o ON o.order_id = oi1.order_id
JOIN products p1 ON p1.product_id = oi1.product_id
JOIN products p2 ON p2.product_id = oi2.product_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
GROUP BY oi1.product_id, oi2.product_id, p1.product_name, p2.product_name
ORDER BY orders_together DESC, product_a, product_b;

-- 6. Review rating distribution and descriptive statistics.
SELECT rating,
       COUNT(*) AS review_count,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM reviews), 2) AS share_percent
FROM reviews
GROUP BY rating
ORDER BY rating;

SELECT COUNT(*) AS n,
       ROUND(AVG(rating), 2) AS mean_rating,
       ROUND(STDDEV_SAMP(rating), 2) AS sample_standard_deviation,
       MIN(rating) AS minimum_rating,
       MAX(rating) AS maximum_rating
FROM reviews;

-- 7. Descriptive statistics for eligible order values and units per order.
WITH order_measures AS (
    SELECT o.order_id,
           o.total_amount AS order_value,
           SUM(oi.quantity) AS item_units
    FROM orders o
    JOIN order_items oi USING (order_id)
    WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered')
    GROUP BY o.order_id, o.total_amount
)
SELECT COUNT(*) AS n_orders,
       ROUND(AVG(order_value), 2) AS mean_order_value,
       ROUND(STDDEV_SAMP(order_value), 2) AS order_value_sample_sd,
       MIN(order_value) AS minimum_order_value,
       MAX(order_value) AS maximum_order_value,
       ROUND(AVG(item_units), 2) AS mean_units_per_order,
       ROUND(STDDEV_SAMP(item_units), 2) AS units_sample_sd
FROM order_measures;

-- 8. Integrity checks: each query should return zero rows for a consistent sample.
-- Orders whose stored total differs from the sum of their order-item lines.
SELECT o.order_id, o.total_amount, COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS item_total
FROM orders o
LEFT JOIN order_items oi USING (order_id)
GROUP BY o.order_id, o.total_amount
HAVING o.total_amount <> COALESCE(SUM(oi.quantity * oi.unit_price), 0);

-- Orders without any item lines.
SELECT o.order_id
FROM orders o
LEFT JOIN order_items oi USING (order_id)
WHERE oi.order_item_id IS NULL;

-- Reviews whose customer has no eligible order containing the reviewed product.
SELECT r.review_id, r.customer_id, r.product_id
FROM reviews r
WHERE NOT EXISTS (
    SELECT 1
    FROM orders o
    JOIN order_items oi USING (order_id)
    WHERE o.customer_id = r.customer_id
      AND oi.product_id = r.product_id
      AND o.order_status IN ('Paid', 'Shipped', 'Delivered')
);
