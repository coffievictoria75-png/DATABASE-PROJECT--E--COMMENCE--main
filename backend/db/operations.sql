-- ============================================================================
-- E-Commerce Analytics: database operations (views, procedures, triggers,
-- transactions, CRUD demos).   Safe to re-run.
-- Run:  mysql -u root -p ecommerce_analytics < backend/db/operations.sql
-- Run it AFTER schema.sql and data.sql.
-- ============================================================================
USE ecommerce_analytics;

-- ---------------------------------------------------------------------------
-- 1. VIEWS - reusable, named queries the analysis can build on
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_sales_lines AS
SELECT o.order_id, o.order_date, o.order_status, o.customer_id,
       oi.product_id, p.product_name, p.category_id, c.category_name,
       oi.quantity, oi.unit_price, oi.quantity * oi.unit_price AS line_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
JOIN categories c   ON c.category_id = p.category_id
WHERE o.order_status IN ('Paid', 'Shipped', 'Delivered');     -- the revenue rule, written once

CREATE OR REPLACE VIEW v_product_performance AS
SELECT p.product_id, p.product_name, c.category_name, p.price, p.stock_quantity,
       COALESCE(s.units_sold, 0) AS units_sold,
       COALESCE(s.revenue, 0)    AS revenue,
       r.avg_rating, COALESCE(r.review_count, 0) AS review_count
FROM products p
JOIN categories c ON c.category_id = p.category_id
LEFT JOIN (SELECT product_id, SUM(quantity) AS units_sold, SUM(line_revenue) AS revenue
           FROM v_sales_lines GROUP BY product_id) s ON s.product_id = p.product_id
LEFT JOIN (SELECT product_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS review_count
           FROM reviews GROUP BY product_id) r ON r.product_id = p.product_id;

CREATE OR REPLACE VIEW v_customer_summary AS
SELECT c.customer_id, CONCAT(c.first_name, ' ', c.last_name) AS customer, c.location, c.registration_date,
       COUNT(DISTINCT s.order_id) AS orders,
       COALESCE(SUM(s.line_revenue), 0) AS spending,
       MAX(s.order_date) AS last_order_date
FROM customers c LEFT JOIN v_sales_lines s ON s.customer_id = c.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name, c.location, c.registration_date;

-- ---------------------------------------------------------------------------
-- 2. TRIGGERS - keep data consistent inside the database itself
-- ---------------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_order_items_ai;
DROP TRIGGER IF EXISTS trg_order_items_au;
DROP TRIGGER IF EXISTS trg_order_items_ad;
DROP TRIGGER IF EXISTS trg_reviews_bi;

DELIMITER //

-- orders.total_amount always equals the sum of its lines
CREATE TRIGGER trg_order_items_ai AFTER INSERT ON order_items FOR EACH ROW
BEGIN
    UPDATE orders SET total_amount = (SELECT COALESCE(SUM(quantity * unit_price), 0)
                                      FROM order_items WHERE order_id = NEW.order_id)
    WHERE order_id = NEW.order_id;
END//

CREATE TRIGGER trg_order_items_au AFTER UPDATE ON order_items FOR EACH ROW
BEGIN
    UPDATE orders SET total_amount = (SELECT COALESCE(SUM(quantity * unit_price), 0)
                                      FROM order_items WHERE order_id = NEW.order_id)
    WHERE order_id = NEW.order_id;
END//

CREATE TRIGGER trg_order_items_ad AFTER DELETE ON order_items FOR EACH ROW
BEGIN
    UPDATE orders SET total_amount = (SELECT COALESCE(SUM(quantity * unit_price), 0)
                                      FROM order_items WHERE order_id = OLD.order_id)
    WHERE order_id = OLD.order_id;
END//

-- only customers who bought a product (before today's review) can review it
CREATE TRIGGER trg_reviews_bi BEFORE INSERT ON reviews FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
                   WHERE o.customer_id = NEW.customer_id AND oi.product_id = NEW.product_id
                     AND o.order_status IN ('Shipped', 'Delivered')
                     AND o.order_date <= NEW.review_date) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A customer can only review a product they have received.';
    END IF;
END//

-- ---------------------------------------------------------------------------
-- 3. STORED PROCEDURES
-- ---------------------------------------------------------------------------
DROP PROCEDURE IF EXISTS sp_place_order//
CREATE PROCEDURE sp_place_order(IN p_customer INT, IN p_product INT, IN p_qty INT, OUT p_order_id INT)
BEGIN
    DECLARE v_price DECIMAL(10, 2);
    DECLARE v_stock INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    SELECT price, stock_quantity INTO v_price, v_stock FROM products WHERE product_id = p_product FOR UPDATE;
    IF v_stock < p_qty THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough stock for this order.';
    END IF;
    INSERT INTO orders (customer_id, order_date, order_status, total_amount)
    VALUES (p_customer, CURDATE(), 'Pending', 0);
    SET p_order_id = LAST_INSERT_ID();
    INSERT INTO order_items (order_id, product_id, quantity, unit_price)
    VALUES (p_order_id, p_product, p_qty, v_price);          -- trigger fills orders.total_amount
    UPDATE products SET stock_quantity = stock_quantity - p_qty WHERE product_id = p_product;
    COMMIT;
END//

DROP PROCEDURE IF EXISTS sp_monthly_revenue//
CREATE PROCEDURE sp_monthly_revenue(IN p_from DATE, IN p_to DATE)
BEGIN
    SELECT DATE_FORMAT(order_date, '%Y-%m') AS month,
           COUNT(DISTINCT order_id) AS orders,
           ROUND(SUM(line_revenue), 2) AS revenue_ghs
    FROM v_sales_lines
    WHERE order_date BETWEEN p_from AND p_to
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
    ORDER BY month;
END//

DELIMITER ;

-- ---------------------------------------------------------------------------
-- 4. ADDITIONAL INDEXES for the analysis queries (IF NOT EXISTS is not available
--    for indexes in MySQL, so they are added through a guarded statement)
-- ---------------------------------------------------------------------------
SET @has_idx = (SELECT COUNT(*) FROM information_schema.statistics
                WHERE table_schema = 'ecommerce_analytics' AND table_name = 'reviews'
                  AND index_name = 'idx_reviews_rating');
SET @sql = IF(@has_idx = 0, 'CREATE INDEX idx_reviews_rating ON reviews (rating)', 'SELECT ''index exists''');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ---------------------------------------------------------------------------
-- 5. CRUD DEMOS (each demo cleans up after itself, so the data stays unchanged)
-- ---------------------------------------------------------------------------
-- 5a. Plain INSERT / UPDATE / DELETE inside one transaction, rolled back at the end
START TRANSACTION;

INSERT INTO customers (first_name, last_name, email, phone, location, registration_date)
VALUES ('Demo', 'Customer', 'demo.customer@example.test', '0200000000', 'Accra', CURDATE());
SET @demo_customer = LAST_INSERT_ID();

INSERT INTO orders (customer_id, order_date, order_status, total_amount)
VALUES (@demo_customer, CURDATE(), 'Pending', 0);
SET @demo_order = LAST_INSERT_ID();
INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (@demo_order, 1, 2, 85.00);
SELECT 'after INSERT' AS step, order_status, total_amount FROM orders WHERE order_id = @demo_order;   -- trigger set 170.00

UPDATE orders SET order_status = 'Paid' WHERE order_id = @demo_order;
UPDATE order_items SET quantity = 3 WHERE order_id = @demo_order;
SELECT 'after UPDATE' AS step, order_status, total_amount FROM orders WHERE order_id = @demo_order;   -- trigger recalculated 255.00

DELETE FROM order_items WHERE order_id = @demo_order;                 -- children first (foreign keys)
DELETE FROM orders      WHERE order_id = @demo_order;
DELETE FROM customers   WHERE customer_id = @demo_customer;

ROLLBACK;   -- nothing above is kept
SELECT 'after ROLLBACK' AS step, COUNT(*) AS demo_customers_left FROM customers WHERE email = 'demo.customer@example.test';

-- 5b. The stored procedure (it manages its own transaction), then manual clean-up
SET @stock_before = (SELECT stock_quantity FROM products WHERE product_id = 1);
INSERT INTO customers (first_name, last_name, email, phone, location, registration_date)
VALUES ('Demo', 'Customer', 'demo.customer@example.test', '0200000000', 'Accra', CURDATE());
SET @demo_customer = LAST_INSERT_ID();
CALL sp_place_order(@demo_customer, 1, 2, @demo_order);
SELECT 'procedure placed order' AS step, o.order_id, o.total_amount,
       (SELECT stock_quantity FROM products WHERE product_id = 1) AS stock_after, @stock_before AS stock_before
FROM orders o WHERE o.order_id = @demo_order;
-- clean up: remove the demo rows and put the stock back
DELETE FROM order_items WHERE order_id = @demo_order;
DELETE FROM orders      WHERE order_id = @demo_order;
DELETE FROM customers   WHERE customer_id = @demo_customer;
UPDATE products SET stock_quantity = @stock_before WHERE product_id = 1;
ALTER TABLE orders AUTO_INCREMENT = 1;      -- MySQL lowers it to MAX(order_id) + 1
ALTER TABLE customers AUTO_INCREMENT = 1;
ALTER TABLE order_items AUTO_INCREMENT = 1;

-- 5c. The review trigger rejects a review from someone who never bought the product
--     (uncomment to see: ERROR 1644 'A customer can only review a product they have received.')
-- INSERT INTO reviews (customer_id, product_id, rating, review_comment, review_date) VALUES (1, 40, 5, 'x', CURDATE());

-- ---------------------------------------------------------------------------
-- 6. ACCESS CONTROL - the website only needs to read. Create a read-only account
--    (replace the password) instead of using root:
--      CREATE USER 'analytics_app'@'localhost' IDENTIFIED BY 'choose-a-password';
--      GRANT SELECT ON ecommerce_analytics.* TO 'analytics_app'@'localhost';
--    then set DB_USER / DB_PASSWORD in backend/.env to that account.
-- ---------------------------------------------------------------------------
