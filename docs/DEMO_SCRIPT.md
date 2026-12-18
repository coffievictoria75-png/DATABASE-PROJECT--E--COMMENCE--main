# 15-minute presentation plan

**Before you start:** MySQL running, data loaded, app running at <http://127.0.0.1:5000> (`python backend\run.py`), browser zoomed so figures read from the back, MySQL Workbench open with `queries.sql` and `operations.sql`, ERD PDF open. Keep a spare tab on `/statistics`.

Suggested split for 4 people (swap names in): **P1** problem and close, **P2** database, **P3** website, **P4** statistics.

| Time | Who | Do | Say (key point) | Marks |
|---|---|---|---|---|
| 0:00-2:00 | P1 | Overview page | The shop in Ghana has orders in a database but no answers: what sells, who buys, what to recommend. We built a MySQL database plus an analytics site. Revenue is GHS 510,593 from 1,247 paid, shipped or delivered orders. Say the revenue rule once: only those three statuses count. | Problem definition (10) |
| 2:00-4:00 | P2 | ERD PDF | Seven tables. Orders and products are many-to-many, resolved by `order_items`, which stores the price at the time of sale. Third normal form with two deliberate exceptions (stored `total_amount`, price copy) that we can justify. Show keys, constraints and the dataset size: 200 customers, 40 products, 1,500 orders, 3,500 lines, 800 reviews. | ERD (10), Relational (20) |
| 4:00-7:00 | P2 | Workbench: run Q07 (ranking), Q16 (pairs bought together), one more of your choice | Joins, window functions, CTEs, HAVING: 28 documented queries. Then `operations.sql`: views, triggers, the `sp_place_order` procedure. Show the review trigger rejecting a review from someone who never received the product. | SQL (20) |
| 7:00-9:30 | P3 | Website: Products, then Customers (click a VIP row), then Orders | Filters, paging, search, CSV export. Segments follow written rules (VIP, Regular, New, Occasional, Inactive). The customer pop-up shows tastes, orders and personalised recommendations. | Visualisation (10) |
| 9:30-10:30 | P3 | Recommendations page, pick two different customers | Three rules in order: favourite category, bought together, popularity. Each row says why it was suggested. | Visualisation, SQL |
| 10:30-13:30 | P4 | Statistics page: trend chart, correlation cards, hypothesis table | Revenue rises GHS 5,667 a month, R-squared 0.95, forecast about GHS 79k for November. Reviews and units sold correlate at 0.86. We tested four questions: weekday and weekend orders do not differ (p = 0.71), repeat customers spend far more (p < 0.0001). | Statistics (15) |
| 13:30-14:15 | P1 | Terminal: `python -m unittest discover -s backend\tests -v` (or show the last run) | 23 automated tests check the data, the revenue maths and every API rule. Point at the report in `docs/`. | Documentation (10) |
| 14:15-15:00 | P1 | Close | Limits: the data is simulated and the forecast is a straight line. Next: logins with write access and a seasonal model. Questions. | Demo (5) |

**Rehearsal rules:** run it twice with a timer. If you run long, shorten the talking, never skip a live demo step. Each person finishes on time so the next one starts on the page they need.

**If something breaks:** the app shows an error banner instead of crashing. Fallback: open `docs/TECHNICAL_REPORT.md` and the screenshots; the Statistics page prints to PDF with the button at its top.

**Likely questions** (each person answers their own area)
* *Why is `total_amount` stored if it can be calculated?* Speed for reporting; triggers keep it correct; a test proves it for every order.
* *Why Mann-Whitney?* Spending is heavily skewed, so a t-test's normality assumption fails.
* *Is the data real?* No, simulated with a fixed seed (`generate_data.py`); effects like product pairings are planted, so we state the findings describe the method.
* *Why does the forecast ignore seasonality?* One year of data cannot estimate seasonality; we say so as a limitation.
* *How do you stop a bad review?* The `trg_reviews_bi` trigger rejects reviews from customers who never received the product.
* *How are segments decided?* Written rules: Inactive means no eligible order in the last 90 days of data; New means joined or first bought within 30 days; VIP means at least 5 orders and top-10% spend; Regular means 3 or more orders; Occasional is the rest.
