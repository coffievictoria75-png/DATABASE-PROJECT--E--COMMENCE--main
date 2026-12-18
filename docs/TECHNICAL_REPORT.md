# E-Commerce Database and Product Recommendation Analytics System

Technical report - Group 8, Mini Project (MA/SD).
All numbers below come from the shipped dataset (`backend/db/data.sql`, seed 277) and can be reproduced with the commands in the README. Click-through evidence for every figure is on the **Statistics** page of the running site.

---

## 1. Problem definition and requirements analysis

**Context.** A Ghanaian online retailer sells everyday goods in six categories. Its owners keep orders in a database but cannot answer basic questions: who are the best customers, which products drive revenue, what should we suggest to a returning shopper, and is the business actually growing?

**Goal.** Design and build a relational database and an analytics web application that turn raw order data into decisions.

**Stakeholder questions the system answers**

| # | Question | Where it is answered |
|---|----------|----------------------|
| Q1 | How much revenue do we make, and how is it trending? | Overview, Analytics, Statistics section 2 |
| Q2 | Which products and categories sell best, and are they well reviewed? | Products, Analytics |
| Q3 | Who are our customers, and who is at risk of leaving? | Customers (segments), Statistics section 5 and 7 |
| Q4 | What should we recommend to a given customer? | Recommendations page, customer pop-up |
| Q5 | Which products are bought together? | Product pop-up, Statistics section 6 |
| Q6 | Which patterns are real and which are chance? | Statistics sections 3 and 4 (tests) |

**Functional requirements**
1. Store customers, categories, products, orders, order lines, reviews and category preferences with full referential integrity.
2. Count revenue only for orders that are *Paid, Shipped or Delivered*; show *Pending, Cancelled and Returned* separately.
3. Provide filterable, paginated lists of products, customers and orders with detail views and CSV export.
4. Segment customers (VIP, Regular, New, Occasional, Inactive) by documented rules.
5. Recommend products by category preference, frequently-bought-together and popularity.
6. Provide statistical analysis: descriptive statistics, correlation, regression and forecast, hypothesis tests.

**Non-functional requirements**: read-only web access (no destructive endpoints), validated inputs with clear 400/404 errors, works offline once running (no CDN), all amounts in Ghana cedi (GHS), reproducible simulated data.

**Scope decisions** (agreed in the project plan): Flask + MySQL instead of Streamlit; read-only website (data changes happen in SQL, demonstrated in `operations.sql`); simulated data because no real shop data is available.

---

## 2. Conceptual design (ERD)

Full diagram: `backend/E-Commerce_ER_Diagram.pdf`. Text version:

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : "classifies"
    CUSTOMERS  ||--o{ ORDERS : "places"
    ORDERS     ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS   ||--o{ ORDER_ITEMS : "appears in"
    CUSTOMERS  ||--o{ REVIEWS : "writes"
    PRODUCTS   ||--o{ REVIEWS : "receives"
    CUSTOMERS  ||--o{ CUSTOMER_PREFERENCES : "has"
    CATEGORIES ||--o{ CUSTOMER_PREFERENCES : "scored in"
```

| Entity | Key | Purpose |
|--------|-----|---------|
| categories | category_id | Six product groups |
| customers | customer_id | Buyer profile (name, unique email, location, registration date) |
| products | product_id | Catalogue item with price, stock, category |
| orders | order_id | One purchase by one customer, with status and total |
| order_items | order_item_id | One product line of an order (quantity, price charged) |
| reviews | review_id | A customer's 1-5 rating of a product (one per customer and product) |
| customer_preferences | preference_id | Derived share of a customer's purchases per category |

**Relationships.** Order to order_items is one-to-many (an order has 1-5 lines); *orders and products are many-to-many, resolved by `order_items`*, which also carries the attributes of the relationship (`quantity`, `unit_price`). Customers and products are many-to-many through `reviews`; customers and categories through `customer_preferences`.

**Normalisation.** Every table is in third normal form: each non-key attribute depends on the key, the whole key, and nothing but the key. Product category is a foreign key, not repeated text; customer data is not copied into orders.
Two deliberate, documented departures:
* `order_items.unit_price` repeats the product price *on purpose*: it is the price **at the time of sale**. Six products raised their price in June 2026, so history would be falsified if the current price were used.
* `orders.total_amount` is derived data kept for fast reporting. Triggers (`operations.sql`) keep it equal to the sum of the order lines, and an automated test verifies this for all 1,500 orders.

---

## 3. Relational implementation

`backend/db/schema.sql` creates seven InnoDB tables with:
* **Primary keys** on every table, surrogate `AUTO_INCREMENT` integers.
* **Foreign keys** with `ON UPDATE CASCADE ON DELETE RESTRICT`, so history cannot be orphaned (tested: inserting an order for a non-existent customer is rejected).
* **CHECK constraints**: price and unit price > 0, stock >= 0, quantity > 0, total >= 0, rating 1-5, preference score 0-1.
* **UNIQUE constraints**: customer email, category name, one review per (customer, product), one preference per (customer, category).
* **ENUM** for order status (Pending, Paid, Shipped, Delivered, Cancelled, Returned).
* **Indexes** on every foreign key plus `orders(order_date)` and `orders(order_status)`, and `reviews(rating)` (added in `operations.sql`).

**Data.** `backend/db/generate_data.py` writes `data.sql` reproducibly (`--seed`). Resulting row counts: 6 categories, 40 products, 200 customers, 1,500 orders, 3,500 order lines, 800 reviews, 589 preference rows - all FK-valid, every order total equals its lines, every review comes after a shipped or delivered purchase of that product.
The generator builds in real structure so analysis has something to find: seasonality (Black Friday and Christmas peaks), a weekend bump, growth over the year, churning and late-joining customers, heavy-tailed customer activity (capped at 32 orders per customer), per-customer category tastes, long-tail product popularity, intended product pairings, and price increases for six products.

---

## 4. SQL queries and database operations

`backend/db/queries.sql` holds 28 documented queries. They run with no errors and cover:

| Technique | Queries |
|-----------|---------|
| Joins (inner, left, multi-table, self-join) | Q06, Q09, Q15, Q16 |
| Aggregation, GROUP BY, HAVING | Q06, Q10, Q14, Q18 |
| Subqueries (scalar, correlated, EXISTS / NOT EXISTS, in FROM) | Q11, Q14, Q18, Q21, Q23 |
| CTEs | Q04, Q05, Q08, Q12, Q13, Q21, Q22 |
| Window functions (RANK, ROW_NUMBER, NTILE, LAG, running SUM, SUM OVER ()) | Q03, Q04, Q05, Q07, Q08, Q13, Q22 |
| Set operation (UNION ALL) | Q01 |
| Data-quality checks (must return 0 rows) | Q26, Q27 |
| Query plan (EXPLAIN, index use) | Q28 |

`backend/db/operations.sql` demonstrates database operations:
* **Views**: `v_sales_lines` (the revenue rule written once), `v_product_performance`, `v_customer_summary`.
* **Triggers**: three on `order_items` keep `orders.total_amount` correct on insert, update and delete; one on `reviews` rejects a review from a customer who has not received the product (error 1644).
* **Stored procedures**: `sp_place_order` (a transaction: lock the product row, check stock, create order and line, reduce stock, rollback on error) and `sp_monthly_revenue`.
* **CRUD with transactions**: INSERT, UPDATE and DELETE demonstrated and rolled back so the data stays unchanged.
* **Access control**: a read-only `SELECT` account for the website is documented.

The Flask API issues parameterised queries only (no string-built SQL from user input); sort fields and filters are checked against allow-lists.

---

## 5. Statistical data analysis

All calculations are in `backend/app/stats_analysis.py` (pandas, numpy, scipy). Level of significance is 5% throughout. Findings on the shipped dataset:

### 5.1 Descriptive statistics
Over 1,247 revenue-eligible orders the **mean order is GHS 409.46** (95% CI GHS 393.61 to 425.31), the **median is GHS 345**, the standard deviation GHS 285 and the skewness 1.30. Mean above median and positive skew show that a few large baskets pull the average up, so the median is the better "typical order". Customer spending is even more skewed (skewness 1.96; median GHS 2,077 against a mean of GHS 2,901). The average basket holds 2.33 different products; the average review rating is 4.10 (800 reviews; 1 star: 1, 2 stars: 24, 3: 154, 4: 334, 5: 287).

### 5.2 Trend and forecast (simple linear regression)
Monthly revenue grew from GHS 11,510 in November 2025 to GHS 83,033 in October 2026. The fitted line rises about **GHS 5,667 per month** (standard error 412; R-squared 0.95; p < 0.0001), so time explains 95% of month-to-month variation. The forecast for November 2026 is about **GHS 79,385** (band 69,718 to 89,053). *Caveat: a straight line is a simple model; the band is approximate and assumes growth continues.*

### 5.3 Correlation (products, n = 40)
| Pair | Pearson r | p | Reading |
|------|-----------|---|---------|
| reviews vs units sold | **0.86** | < 0.0001 | Strong positive: popular products simply have more buyers who can review |
| price vs units sold | -0.25 | 0.11 | Weak negative, not significant |
| rating vs units sold | 0.15 | 0.37 | Not significant |
| price vs rating | 0.20 | 0.21 | Not significant |

Spearman rank correlations agree (e.g. 0.89 for reviews vs units). Correlation is association, not cause.

### 5.4 Hypothesis tests
| Question | Test | Statistic | p | Decision |
|----------|------|-----------|---|----------|
| Weekend vs weekday order value (GHS 414 vs 407) | Welch t-test | t = 0.38 | 0.71 | Fail to reject: no evidence of a difference |
| Rating differs between categories | One-way ANOVA | F = 1.56 | 0.17 | Fail to reject |
| Repeat vs one-time customers' spending (median 2,196 vs 248) | Mann-Whitney U | U = 3016 | < 0.0001 | Reject: repeat customers spend far more |
| Cancel/return rate depends on location | Chi-square (8 df) | 7.55 | 0.48 | Fail to reject |

A non-parametric test is used for spending because the distribution is strongly skewed. Four tests were run on one dataset; at a 5% level one false positive in twenty is expected, so only the very strong result is relied upon.

### 5.5 Revenue by category
Home and Kitchen 25.7%, Electronics 19.1%, Fashion 18.0%, Sports 15.5%, Groceries 11.1%, Beauty 10.6% (Analytics page and SQL).

### 5.6 Repeat buying
88.6% of buyers ordered more than once and the average buyer placed 7.1 orders. This is the purchase-frequency answer the brief asks for.

### 5.7 Customer segments (rule-based)
Inactive = no eligible order in the last 90 days of data; New = registered or first bought in the last 30 days; VIP = at least 5 orders and spending in the top 10%; Regular = 3 or more orders; otherwise Occasional. Result: Regular 91 (45.5%), Inactive 63 (31.5%), VIP 19 (9.5%), Occasional 17 (8.5%), New 10 (5%). The 19 VIPs generate GHS 178,040 - 35% of revenue.

### 5.8 Recommendation method
For a customer: (1) top-scoring products in their preferred categories that are in stock and not yet bought; (2) otherwise products frequently bought with what they already bought; (3) otherwise the most popular in-stock products. Popularity score = 0.5 x normalised units + 0.3 x rating/5 + 0.2 x normalised review count. A test confirms nothing already purchased is recommended.

---

## 6. Data visualisation and reporting

The browser application (Flask serves pages and a JSON API) has seven pages:
* **Overview**: KPI cards, revenue-over-time, order-status, top products and customer-activity charts with a date filter.
* **Products / Customers / Orders**: search, filter, sort, pagination (25 per page), CSV export of the full filtered result, and a click-through pop-up (product: rating breakdown, bought-together, reviews; customer: segment, preferences, recommendations, orders; order: line items).
* **Analytics**: revenue by month, category, product or customer; product ranking; segments; repeat customers.
* **Statistics**: six charts (histograms, regression with forecast band, scatter with fitted line), correlation cards and a table of the four hypothesis tests. A *Print / save as PDF* button produces a clean report page.
* **Recommendations**: choose any of the 200 customers and see explained suggestions.

Design choices: charts are drawn as dependency-free SVG (works offline, accessible labels, hover tooltips); money is always labelled GHS; empty, loading-error and invalid-input states are handled and shown to the user.

---

## 7. Verification

`python -m unittest discover -s backend/tests -v` runs **28 tests, all passing**:
* *Business rules (10 tests, no database)*: every segment boundary (90-day cut-off, VIP thresholds, New), metric calculation, popularity score.
* *Integration (18 tests, real MySQL, including input validation)*: exact row counts; order totals equal line sums; revenue by month, by category and on the dashboard agree to the cent; foreign keys enforced; pagination and total header; segment filter agrees with the segment summary; 10 invalid inputs return 400; four missing records return 404; recommendations never include bought products; all stats endpoints respond with p-values in [0, 1]; pages are served and path traversal is refused.

Additional checks: `queries.sql` Q26 and Q27 (data quality) return zero rows; `operations.sql` runs twice without error (idempotent) and leaves the data unchanged; every page was loaded in a browser and showed no error notices.

---

## 8. Limitations and future work
* **Simulated data.** Effects such as the product pairings and growth were built into the generator; conclusions describe the method, not a real shop.
* **Model simplicity.** Linear regression for revenue ignores seasonality (one year of data cannot estimate it); recommendations are rule-based, not learned.
* **Segments** use fixed thresholds chosen by the team.
* **Read-only site.** Customer and product maintenance is done in SQL; a write API with authentication is the natural next step.
* **Future work**: authentication and role-based access, scheduled preference refresh, seasonal time-series model, collaborative filtering once real data exists.

---

## 9. Reproducing everything

See `README.md`. In short: run `schema.sql`, `data.sql`, `operations.sql`, start the app, open <http://127.0.0.1:5000>, and run the tests.
