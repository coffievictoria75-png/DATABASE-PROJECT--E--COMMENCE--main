USE ecommerce_analytics;

INSERT INTO categories (category_id, category_name, description) VALUES
(1, 'Electronics', 'Everyday electronic devices and accessories.'),
(2, 'Fashion', 'Clothing, footwear and accessories.'),
(3, 'Home and Kitchen', 'Useful products for the home.'),
(4, 'Beauty and Personal Care', 'Personal care and beauty products.'),
(5, 'Groceries', 'Food and household essentials.'),
(6, 'Sports and Outdoors', 'Fitness and outdoor equipment.');

INSERT INTO customers
(customer_id, first_name, last_name, email, phone, location, registration_date) VALUES
(1, 'Ama', 'Mensah', 'ama.mensah@example.test', '0200000001', 'Accra', '2025-10-10'),
(2, 'Kojo', 'Owusu', 'kojo.owusu@example.test', '0200000002', 'Kumasi', '2025-11-05'),
(3, 'Abena', 'Boateng', 'abena.boateng@example.test', '0200000003', 'Cape Coast', '2026-10-10'),
(4, 'Yaw', 'Asare', 'yaw.asare@example.test', '0200000004', 'Accra', '2025-12-01'),
(5, 'Esi', 'Arthur', 'esi.arthur@example.test', '0200000005', 'Takoradi', '2026-01-15');

INSERT INTO products
(product_id, category_id, product_name, description, price, stock_quantity, date_added) VALUES
(1, 1, 'Wireless Mouse', 'Wireless computer mouse.', 85.00, 32, '2025-10-15'),
(2, 1, 'Headphones', 'Over-ear wired headphones.', 240.00, 18, '2025-10-15'),
(3, 2, 'Cotton T-shirt', 'Cotton short-sleeve T-shirt.', 95.00, 25, '2025-10-15'),
(4, 2, 'Everyday Backpack', 'Lightweight everyday backpack.', 180.00, 8, '2025-10-15'),
(5, 3, 'Cooking Pot Set', 'Three-piece cooking pot set.', 420.00, 12, '2025-10-15'),
(6, 3, 'Blender', 'Countertop kitchen blender.', 310.00, 6, '2025-10-15'),
(7, 4, 'Shea Butter', 'Moisturizing shea butter.', 45.00, 40, '2025-10-15'),
(8, 4, 'Hair Dryer', 'Compact hair dryer.', 220.00, 10, '2025-10-15'),
(9, 5, 'Rice (5 kg)', 'Bag of long-grain rice.', 110.00, 50, '2025-10-15'),
(10, 5, 'Cooking Oil', 'Two-litre cooking oil.', 65.00, 0, '2025-10-15'),
(11, 6, 'Yoga Mat', 'Non-slip exercise mat.', 150.00, 14, '2025-10-15'),
(12, 6, 'Water Bottle', 'Reusable sports water bottle.', 55.00, 22, '2025-10-15');

INSERT INTO orders
(order_id, customer_id, order_date, order_status, total_amount) VALUES
(1, 1, '2026-02-10', 'Delivered', 325.00),
(2, 1, '2026-04-14', 'Paid', 420.00),
(3, 1, '2026-06-20', 'Shipped', 395.00),
(4, 1, '2026-08-12', 'Delivered', 505.00),
(5, 1, '2026-10-15', 'Delivered', 575.00),
(6, 2, '2026-07-15', 'Delivered', 420.00),
(7, 2, '2026-09-01', 'Paid', 325.00),
(8, 2, '2026-10-20', 'Delivered', 420.00),
(9, 3, '2026-10-22', 'Paid', 85.00),
(10, 4, '2026-05-01', 'Delivered', 310.00),
(11, 5, '2026-10-01', 'Cancelled', 240.00);

INSERT INTO order_items (order_item_id, order_id, product_id, quantity, unit_price) VALUES
(1, 1, 1, 1, 85.00), (2, 1, 2, 1, 240.00),
(3, 2, 5, 1, 420.00),
(4, 3, 3, 1, 95.00), (5, 3, 4, 1, 180.00), (6, 3, 12, 2, 60.00),
(7, 4, 6, 1, 310.00), (8, 4, 7, 2, 45.00), (9, 4, 12, 1, 105.00),
(10, 5, 1, 1, 85.00), (11, 5, 2, 1, 240.00), (12, 5, 7, 2, 45.00), (13, 5, 9, 1, 160.00),
(14, 6, 5, 1, 420.00),
(15, 7, 1, 1, 85.00), (16, 7, 2, 1, 240.00),
(17, 8, 5, 1, 420.00),
(18, 9, 1, 1, 85.00),
(19, 10, 6, 1, 310.00),
(20, 11, 2, 1, 240.00);

INSERT INTO reviews
(review_id, customer_id, product_id, rating, review_comment, review_date) VALUES
(1, 1, 1, 5, 'Works well for everyday use.', '2026-02-12'),
(2, 1, 2, 4, 'Good sound for the price.', '2026-02-12'),
(3, 1, 5, 5, 'The set is sturdy and useful.', '2026-04-18'),
(4, 2, 5, 4, 'Good quality.', '2026-07-20'),
(5, 2, 1, 4, 'Comfortable to use.', '2026-09-04'),
(6, 3, 1, 5, 'Easy to connect.', '2026-10-25');

INSERT INTO customer_preferences
(preference_id, customer_id, category_id, preference_score, last_updated) VALUES
(1, 1, 1, 0.2667, '2026-10-31 12:00:00'),
(2, 1, 2, 0.1333, '2026-10-31 12:00:00'),
(3, 1, 3, 0.1333, '2026-10-31 12:00:00'),
(4, 1, 4, 0.2667, '2026-10-31 12:00:00'),
(5, 1, 5, 0.0667, '2026-10-31 12:00:00'),
(6, 1, 6, 0.1333, '2026-10-31 12:00:00'),
(7, 2, 1, 0.5000, '2026-10-31 12:00:00'),
(8, 2, 3, 0.5000, '2026-10-31 12:00:00'),
(9, 3, 1, 1.0000, '2026-10-31 12:00:00'),
(10, 4, 3, 1.0000, '2026-10-31 12:00:00');
