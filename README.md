# E-commerce Analytics

A Flask web application backed by a MySQL database. Flask serves the browser dashboard and a read-only JSON API from the same local server.

* **Database:** 7 tables, constraints, views, triggers, stored procedures (`backend/db`).
* **Data:** 200 customers, 40 products, 1,500 orders, 3,500 order lines and 800 reviews over 12 months (simulated, reproducible).
* **Analytics:** revenue, rankings, segments, recommendations, and a statistics page (regression and forecast, correlation, hypothesis tests).
* **Site pages:** Overview, Products, Customers, Orders, Analytics, Statistics, Recommendations.

Documentation: [`docs/TECHNICAL_REPORT.md`](docs/TECHNICAL_REPORT.md) · [`docs/MARKING_MAP.md`](docs/MARKING_MAP.md) · [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)

## Quick start in VS Code (recommended)

Run everything from the VS Code terminal so you are always in the right folder.

1. Install Python 3.10+, MySQL 8+, Git and VS Code.
2. Clone the repo, then in VS Code choose **File > Open Folder** and open the project folder (the one that contains `run.py`).
3. Open the terminal: **Terminal > New Terminal** (or press Ctrl and the backtick key).
4. Build the database once (section 1 below). Use a **Command Prompt** terminal for this step: click the arrow next to the **+** in the terminal panel and pick *Command Prompt*.
5. Switch back to a **PowerShell** terminal and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python run.py
```

6. Open <http://127.0.0.1:5000>. Stop with `Ctrl+C`.

Common mistake: `python run.py` only works from the folder that contains `run.py`. If you see "can't open file", run `cd` into the project folder first.

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer (window functions and CHECK constraints need 8.0)
- MySQL command-line client (or MySQL Workbench)

## 1. Build the database

From the project root, in Command Prompt (the `<` redirect does not work in PowerShell; use `cmd /c "..."` there). Enter your MySQL password when asked.

```cmd
mysql -u root -p < backend\db\schema.sql
mysql -u root -p ecommerce_analytics < backend\db\data.sql
mysql -u root -p ecommerce_analytics < backend\db\operations.sql
```

| File | What it does |
|---|---|
| `schema.sql` | Creates the `ecommerce_analytics` database and 7 tables (run once on a new server; it stops with "already exists" if the database is there). |
| `data.sql` | Loads the full simulated dataset. It empties the tables first, so it is safe to re-run. |
| `operations.sql` | Adds views, triggers, stored procedures and an index; runs CRUD demos that leave the data unchanged. Safe to re-run. |
| `queries.sql` | 28 showcase queries. Run any time: `mysql -u root -p ecommerce_analytics < backend\db\queries.sql` |
| `data_small.sql` | Tiny hand-checkable sample (5 customers, 11 orders) for classroom walk-throughs. Load it instead of `data.sql`. |
| `generate_data.py` | Writes `data.sql`. `python backend/db/generate_data.py --seed 7` creates a different reproducible dataset. |

## 2. Configure the connection

Create `backend/.env` (it is git-ignored; never commit it) from the template:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=ecommerce_analytics
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
```

The website only reads data, so for real use create a read-only account (see the end of `operations.sql`) rather than using `root`.

## 3. Install and run

In PowerShell, from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python backend\run.py
```

Open <http://127.0.0.1:5000>. Stop with `Ctrl+C`. If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.

## 4. Run the tests

```powershell
python -m unittest discover -s backend\tests -v
```

22 tests: business rules (no database) and integration tests against the loaded database (skipped if MySQL is unreachable).

## API overview (all GET, read-only)

| Endpoint | Purpose |
|---|---|
| `/api/dashboard`, `/api/dashboard/charts` | KPIs and chart data, optional `from` / `to` dates |
| `/api/products`, `/api/products/<id>` | Search, filter by category/stock, sort; detail with ratings and reviews |
| `/api/customers`, `/api/customers/<id>` | Search, `segment`, `sort_by`, `page`, `per_page`; detail with preferences |
| `/api/orders`, `/api/orders/<id>` | Filter by `status`, dates, search; paging; line items |
| `/api/analysis/revenue` | Revenue by month, category, product or customer |
| `/api/analysis/products`, `/segments`, `/customers`, `/together` | Rankings, segments, repeat customers, products bought together |
| `/api/recommendations/<customer_id>` | Explained recommendations |
| `/api/stats/descriptive`, `/trend`, `/correlation`, `/hypothesis` | Statistical analysis |

List endpoints return the total row count in the `X-Total-Count` header. Invalid input returns `400` with `{"error": "..."}`; unknown ids return `404`; a database outage returns `503`.

## Business rules

* **Revenue** counts orders with status Paid, Shipped or Delivered only. Currency is Ghana cedi (GHS).
* **Segments:** Inactive (no eligible order in the last 90 days of data) · New (registered or first bought in the last 30 days) · VIP (5+ orders and top-10% spending) · Regular (3+ orders) · Occasional (the rest).
* **Recommendations:** category preference, then frequently bought together, then popularity (0.5 units + 0.3 rating + 0.2 review count, normalised).

## Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user` | Wrong `DB_USER` / `DB_PASSWORD` in `backend/.env`. Environment variables (`$env:DB_PASSWORD = '...'`) override the file. |
| Banner says "The database is not available" | MySQL service not running, or wrong host/port. Start the `MySQL80` service. |
| `mysql` is not recognised | Use the full path, e.g. `"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"`, or add that folder to PATH. |
| Pages are empty | Load `data.sql` (step 1). |
| A password containing `.` or `$` fails in PowerShell | Wrap it in single quotes. |
