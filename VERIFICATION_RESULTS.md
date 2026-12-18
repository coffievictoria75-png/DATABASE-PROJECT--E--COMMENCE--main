# Verification results

**Run date:** 16 December 2026  
**Database:** local MySQL `ecommerce_analytics`  
**Scope:** read-only checks against the supplied sample data

## Results

- **10/10 offline unit tests passed** with Python `unittest`. Coverage includes popularity scoring, customer metrics and segments, input validation, unknown customers and safe database-error responses.
- **All seven database tables** matched the expected sample counts: 6 categories, 5 customers, 12 products, 11 orders, 20 order items, 6 reviews and 10 preferences.
- **Schema constraints verified:** the live database reports 8 foreign keys, 7 CHECK constraints and 4 unique constraints.
- **Revenue check passed:** 10 eligible orders produce GH₵3,780 from item quantities and unit prices.
- **Order reconciliation passed:** each order total equals the sum of its item lines.
- **Sample integrity checks passed:** all reviews match an eligible purchase and each customer's stored preference scores sum to one.
- **API analytics passed:** dashboard revenue matches the SQL total; category revenue groups also sum to GH₵3,780.
- **Recommendation check passed:** customer 1 receives Hair Dryer and Yoga Mat from the sample preference records.
- **All six page routes returned HTTP 200** using Flask's test client.
- **All 12 statements in `backend/db/assessment_queries.sql` executed successfully** against the configured database.

## Limits

These checks use Flask's test client and a local configured database. They do not simulate a person using a graphical browser. The unit suite does not attempt invalid database writes, and the application has no record-management or checkout operations. The dataset is a small generated sample, so analysis results are demonstrations rather than general business findings.

## Reproduce

From `backend/`:

```powershell
python -m unittest discover -s tests -v
python verify_project.py
```
