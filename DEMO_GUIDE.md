# Project demonstration guide

## Before the presentation

1. Start MySQL and confirm that `ecommerce_analytics` contains the seven project tables.
2. Confirm the local connection values in `backend/.env` without displaying the password.
3. From the project root, start the app with `python backend/run.py`.
4. Open `http://127.0.0.1:5000` and confirm the dashboard loads without a database notice.
5. Run `python verify_project.py` and `python -m unittest discover -s tests -v` from `backend/`.
6. Open `presentation/index.html` in a separate browser tab. Use the arrow keys for slide navigation.

## Five-minute demo

1. **Overview:** point out 5 customers, 12 products, 11 orders and GH₵3,780 eligible revenue.
2. **Products:** search for a product and show its category, price, stock status and rating.
3. **Customers:** show the segment, eligible order count and spending for Ama Mensah.
4. **Orders:** filter by status and explain that the Cancelled order is excluded from revenue calculations.
5. **Analytics:** group revenue by category, then show product rankings and customer segments.
6. **Recommendations:** select customer 1 and explain why Hair Dryer and Yoga Mat are suggested.
7. **Close:** describe the generated-data limitation and the next step of expanding and evaluating the dataset.

## Expected figures

- Eligible orders: 10 of 11 total orders.
- Eligible revenue: GH₵3,780 from order-item quantities and unit prices.
- Highest revenue category: Home and Kitchen, GH₵1,880.
- Highest month in the sample: October 2026, GH₵1,080.
- Customer 1 recommendations: Hair Dryer and Yoga Mat.

## If the database connection fails

Check that MySQL is running and that `backend/.env` points to the intended database. If the database is empty, run `backend/db/schema.sql` first and then `backend/db/data.sql` using MySQL Workbench or the command-line instructions in `README.md`. Do not load `data.sql` a second time into already populated tables because the explicit primary keys will conflict.
