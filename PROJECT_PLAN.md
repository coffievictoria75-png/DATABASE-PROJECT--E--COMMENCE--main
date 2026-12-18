# E-Commerce Database and Product Recommendation Analytics System

## Agreed project scope

The submitted implementation is a MySQL-backed Flask application with a browser dashboard and read-only JSON API. It demonstrates a seven-table relational model, descriptive sales analysis, customer segmentation, product rankings and rule-based recommendations. The supplied records are a small generated teaching dataset; results are not claims about a real retailer.

The implementation does not include account management, record creation or editing, checkout, payment processing, stock updates, or user authentication. The app uses Ghana cedi (GHS) for its example prices and revenue.

## Current deliverables

- `backend/db/schema.sql` creates the database and seven related tables with primary keys, foreign keys, unique constraints, range checks and indexes.
- `backend/db/data.sql` loads 6 categories, 5 customers, 12 products, 11 orders, 20 order items, 6 reviews and 10 customer preferences.
- `backend/db/assessment_queries.sql` provides runnable SQL examples and integrity checks for the assessment.
- `backend/app/` contains the Flask routes, database access and analytics logic.
- `frontend/` contains the dashboard and customer, product, order, analytics and recommendation views.
- `backend/tests/` contains offline unit tests; `backend/verify_project.py` checks the populated database through read-only app endpoints.
- `presentation/index.html` is a browser-based presentation; `DEMO_GUIDE.md` provides a short demonstration sequence.
- `Project_Work_Report_E-Commerce_Analytics_UMaT_Format_Group8.docx` documents the implementation and sample results; `VERIFICATION_RESULTS.md` records the latest checks.

## Verification and hand-in steps

1. Create the database with `backend/db/schema.sql`, then load `backend/db/data.sql`.
2. Configure `backend/.env` as described in `README.md` and start the Flask app.
3. Run the offline suite with `python -m unittest discover -s tests` from `backend/`.
4. Run the read-only database/API check with `python verify_project.py` from `backend/`.
5. Review the report and refresh its contents and figure/table page references in Word if the layout changes.
6. Present the browser dashboard using the sequence in `DEMO_GUIDE.md` and `presentation/index.html`.

## Future work

The dataset is intentionally small. If the assessment expects more statistical power, expand it with a reproducible data-generation script and update every report result from that same dataset. Add write operations only if the instructor requires record management or transaction processing, then document and verify those flows separately.
