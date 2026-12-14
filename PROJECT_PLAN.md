# E-Commerce Database and Product Recommendation Analytics System

## Working plan

The project combines a seven-table MySQL database, a Python analytics/API backend, and a browser dashboard. The detailed Frontend and Backend Developer Guides give the most implementation-ready plan: Flask serves HTML pages and read-only JSON endpoints; the frontend uses HTML, CSS, JavaScript, and Chart.js. The dataset is simulated and reproducible, covering six categories and roughly 40 products, 200 customers, 1,500 orders, 3,500 order items, and 800 reviews over 12 months. Revenue uses Paid, Shipped, and Delivered orders only. Recommendation rules combine category preference, frequently bought together, and popularity.

The original project documentation instead describes Streamlit and customer/product record creation and editing. The developer guides propose Flask and a read-only site, and explicitly say the team should agree to these changes and update the project document. Treat Flask/read-only as the current working direction; record the team's agreement before implementation locks the choice in.

## Four phases

### 1. Foundations: scope and schema

- Confirm the working decisions: Flask versus Streamlit, read-only versus record management, simulated versus public data, date range, and GHS currency.
- Finalize the ER diagram and seven related tables: customers, categories, products, orders, order_items, reviews, and customer_preferences.
- Create the MySQL schema and ERD; validate constraints and relationships. Sample data generation and loading will be done later.
- Deliverable: agreed scope, ERD, and schema script.

### 2. Backend and analytics

- Build the Flask application and a safe, read-only database connection.
- Implement shared response shapes and validation for the documented page routes and JSON endpoints.
- Calculate revenue, product rankings, customer segments, customer preferences, frequently-bought-together results, and recommendations.
- Deliverable: functioning API backed by the populated database, with endpoint examples agreed with the frontend before integration.

### 3. Frontend and integration

- Build the dashboard and customer, product, order, analytics, and recommendation pages in `frontend/`.
- Connect pages to the agreed API; show units/currency, loading/empty/error states, filters, and Chart.js visualizations.
- Deliverable: integrated browser-based analytics system using live API data.

### 4. Verification and project hand-in

- Check database integrity, data-loading validation, analysis calculations, API input/error behavior, and end-to-end page behavior.
- Produce report charts, screenshots, ERD, technical documentation, SQL/Python deliverables, and presentation materials.
- Deliverable: verified project and complete student submission package.

## Repository layout

- `frontend/` — browser pages, styles, scripts, and charts.
- `backend/` — Flask app, database access, analysis, data scripts, and backend documentation.
- `PROJECT_PLAN.md` — this shared four-phase roadmap.
