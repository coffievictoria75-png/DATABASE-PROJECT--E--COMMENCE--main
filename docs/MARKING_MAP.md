# Marking map: where to find the evidence for each mark

| Component (marks) | What we built | Where to look |
|---|---|---|
| **Problem definition and requirements analysis (10)** | Stakeholder questions, functional and non-functional requirements, scope decisions | `docs/TECHNICAL_REPORT.md` section 1; `PROJECT_PLAN.md` |
| **Database conceptual design, ERD (10)** | ERD with 7 entities, relationships, many-to-many resolved through `order_items`, 3NF argument and two justified denormalisations | `backend/E-Commerce_ER_Diagram.pdf`; report section 2 |
| **Relational database implementation (20)** | 7 InnoDB tables, PK/FK with RESTRICT/CASCADE, CHECK, UNIQUE, ENUM, indexes; reproducible dataset of 200 customers, 40 products, 1,500 orders, 3,500 order lines, 800 reviews | `backend/db/schema.sql`, `backend/db/generate_data.py`, `backend/db/data.sql`; report section 3 |
| **SQL queries and database operations (20)** | 28 queries (joins, subqueries, CTEs, window functions, HAVING, UNION, EXPLAIN, data-quality checks); 3 views, 4 triggers, 2 stored procedures, transactions, CRUD demos, access-control note | `backend/db/queries.sql`, `backend/db/operations.sql`; report section 4 |
| **Statistical data analysis (15)** | Descriptive statistics with CI, regression + forecast, Pearson/Spearman correlation, 4 hypothesis tests (t, ANOVA, Mann-Whitney, chi-square), customer segmentation | `backend/app/stats_analysis.py`, `/statistics` page; report section 5 |
| **Data visualisation and reporting (10)** | Seven-page dashboard; 6 statistical charts; tables with filters, paging, CSV export; print-to-PDF report page | `frontend/`, run the app; report section 6 |
| **Documentation and technical report (10)** | Technical report, README with setup and troubleshooting, demo script, this map, commented SQL and code, developer guides | `docs/`, `README.md`, the PDFs in the repo root |
| **Project demonstration and presentation (5)** | Timed 5-minute script and a back-up plan | `docs/DEMO_SCRIPT.md` |

**Verification:** `python -m unittest discover -s backend/tests -v` (22 tests).
