"""Statistical analysis endpoints: descriptive statistics, correlation, regression
(trend and forecast) and hypothesis tests.

Everything is computed from the MySQL data with pandas / numpy / scipy. Revenue
counts Paid, Shipped and Delivered orders only, the same rule as the rest of the app.
"""
import math

import numpy as np
import pandas as pd
from flask import Blueprint, jsonify
from scipy import stats as sps

from app.db import fetch_all


stats = Blueprint("stats", __name__, url_prefix="/api/stats")
ELIGIBLE = "('Paid','Shipped','Delivered')"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def frame(query, params=()):
    rows = fetch_all(query, params)
    data = pd.DataFrame(rows)
    for column in data.columns:
        if data[column].dtype == object:
            try:
                data[column] = pd.to_numeric(data[column])
            except (ValueError, TypeError):
                pass
    return data


def num(value, digits=4):
    if value is None:
        return None
    value = float(value)
    return None if math.isnan(value) or math.isinf(value) else round(value, digits)


def describe(series):
    series = pd.Series(series).dropna().astype(float)
    if series.empty:
        return {"n": 0}
    return {
        "n": int(series.size), "mean": num(series.mean(), 2), "median": num(series.median(), 2),
        "std": num(series.std(ddof=1), 2) if series.size > 1 else None,
        "min": num(series.min(), 2), "q1": num(series.quantile(.25), 2),
        "q3": num(series.quantile(.75), 2), "max": num(series.max(), 2),
        "skewness": num(series.skew(), 3) if series.size > 2 else None,
        "coefficient_of_variation": num(series.std(ddof=1) / series.mean(), 3) if series.size > 1 and series.mean() else None,
    }


def histogram(series, bins=10):
    series = pd.Series(series).dropna().astype(float)
    if series.empty:
        return []
    counts, edges = np.histogram(series, bins=bins)
    return [{"from": num(edges[i], 2), "to": num(edges[i + 1], 2), "count": int(counts[i])}
            for i in range(len(counts))]


def strength(r):
    r = abs(r)
    if r >= .7:
        return "strong"
    if r >= .4:
        return "moderate"
    if r >= .2:
        return "weak"
    return "very weak or none"


def verdict(p, alpha=0.05):
    return "statistically significant" if p < alpha else "not statistically significant"


def eligible_orders():
    return frame(f"""SELECT order_id, customer_id, order_date, total_amount FROM orders
                     WHERE order_status IN {ELIGIBLE}""")


def product_table():
    return frame(f"""
        SELECT p.product_id, p.product_name AS name, c.category_name AS category, p.price,
               COALESCE(s.units_sold, 0) AS units_sold, COALESCE(s.revenue, 0) AS revenue,
               COALESCE(r.review_count, 0) AS review_count, r.avg_rating
        FROM products p JOIN categories c USING (category_id)
        LEFT JOIN (SELECT oi.product_id, SUM(oi.quantity) AS units_sold, SUM(oi.quantity*oi.unit_price) AS revenue
                   FROM order_items oi JOIN orders o USING (order_id)
                   WHERE o.order_status IN {ELIGIBLE} GROUP BY oi.product_id) s USING (product_id)
        LEFT JOIN (SELECT product_id, COUNT(*) AS review_count, AVG(rating) AS avg_rating
                   FROM reviews GROUP BY product_id) r USING (product_id)""")


# ---------------------------------------------------------------------------
# 1. descriptive statistics + histograms
# ---------------------------------------------------------------------------
@stats.get("/descriptive")
def descriptive():
    orders = eligible_orders()
    spending = orders.groupby("customer_id")["total_amount"].sum()
    items = frame("SELECT order_id, COUNT(*) AS n FROM order_items GROUP BY order_id")
    ratings = frame("SELECT rating FROM reviews")
    products = product_table()
    mean = orders["total_amount"].mean()
    sem = sps.sem(orders["total_amount"]) if len(orders) > 1 else float("nan")
    low, high = sps.t.interval(0.95, len(orders) - 1, loc=mean, scale=sem) if len(orders) > 2 else (None, None)
    return jsonify({
        "order_value": {**describe(orders["total_amount"]), "histogram": histogram(orders["total_amount"], 12),
                        "ci95_mean": [num(low, 2), num(high, 2)]},
        "customer_spending": {**describe(spending), "histogram": histogram(spending, 10)},
        "items_per_order": {**describe(items["n"]), "histogram": histogram(items["n"], bins=range(1, 8))},
        "product_price": describe(products["price"]),
        "rating": {**describe(ratings["rating"]),
                   "distribution": [{"rating": int(r), "count": int((ratings["rating"] == r).sum())} for r in range(1, 6)]},
        "note": "Order values are right-skewed (mean above median): a few large baskets pull the mean up, so the median is the better 'typical order'.",
    })


# ---------------------------------------------------------------------------
# 2. correlation
# ---------------------------------------------------------------------------
@stats.get("/correlation")
def correlation():
    products = product_table()
    rated = products.dropna(subset=["avg_rating"])
    pairs = [
        ("price", "units_sold", products, "Do cheaper products sell more units?"),
        ("review_count", "units_sold", products, "Do products that sell more attract more reviews?"),
        ("avg_rating", "units_sold", rated, "Do better-rated products sell more?"),
        ("price", "avg_rating", rated, "Are pricier products rated higher?"),
    ]
    results = []
    for x, y, data, question in pairs:
        pearson_r, pearson_p = sps.pearsonr(data[x], data[y])
        spearman_r, spearman_p = sps.spearmanr(data[x], data[y])
        results.append({
            "x": x, "y": y, "question": question, "n": int(len(data)),
            "pearson_r": num(pearson_r), "pearson_p": num(pearson_p, 6),
            "spearman_rho": num(spearman_r), "spearman_p": num(spearman_p, 6),
            "strength": strength(pearson_r), "direction": "positive" if pearson_r >= 0 else "negative",
            "conclusion": f"{strength(pearson_r).capitalize()} {'positive' if pearson_r >= 0 else 'negative'} relationship "
                          f"(r = {pearson_r:.2f}, {verdict(pearson_p)} at the 5% level).",
        })
    scatter = [{"name": row["name"], "price": num(row["price"], 2), "units_sold": int(row["units_sold"]),
                "review_count": int(row["review_count"]), "avg_rating": num(row["avg_rating"], 2)}
               for _, row in products.iterrows()]
    return jsonify({"correlations": results, "scatter": scatter,
                    "note": "Correlation shows association, not cause. Each point is one product."})


# ---------------------------------------------------------------------------
# 3. trend: linear regression on monthly revenue + forecast
# ---------------------------------------------------------------------------
@stats.get("/trend")
def trend():
    monthly = frame(f"""SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS month,
                               SUM(oi.quantity*oi.unit_price) AS revenue, COUNT(DISTINCT o.order_id) AS orders
                        FROM orders o JOIN order_items oi USING (order_id)
                        WHERE o.order_status IN {ELIGIBLE} GROUP BY month ORDER BY month""")
    if len(monthly) < 3:
        return jsonify({"error": "At least three months of data are needed for a trend."}), 400
    x = np.arange(len(monthly))
    y = monthly["revenue"].astype(float).to_numpy()
    fit = sps.linregress(x, y)
    fitted = fit.intercept + fit.slope * x
    next_x = len(monthly)
    residual_sd = float(np.std(y - fitted, ddof=2))
    last_month = pd.Period(monthly["month"].iloc[-1], "M")
    forecast = []
    for step in (1, 2, 3):
        value = fit.intercept + fit.slope * (len(monthly) - 1 + step)
        forecast.append({"month": str(last_month + step), "revenue": num(value, 2),
                         "low": num(value - 1.96 * residual_sd, 2), "high": num(value + 1.96 * residual_sd, 2)})
    growth = monthly["revenue"].pct_change() * 100
    return jsonify({
        "months": [{"month": row["month"], "revenue": num(row["revenue"], 2), "orders": int(row["orders"]),
                    "trend_line": num(fitted[i], 2),
                    "moving_avg_3": num(monthly["revenue"].rolling(3).mean().iloc[i], 2),
                    "growth_percent": num(growth.iloc[i], 1)} for i, row in monthly.iterrows()],
        "regression": {"slope_per_month": num(fit.slope, 2), "intercept": num(fit.intercept, 2),
                       "r_squared": num(fit.rvalue ** 2), "p_value": num(fit.pvalue, 6),
                       "std_error_slope": num(fit.stderr, 2)},
        "forecast": forecast,
        "conclusion": f"Revenue is {'rising' if fit.slope > 0 else 'falling'} by about GHS {abs(fit.slope):,.0f} per month "
                      f"(R² = {fit.rvalue ** 2:.2f}, {verdict(fit.pvalue)}). Forecast bands are approximate (±1.96 residual SD).",
    })


# ---------------------------------------------------------------------------
# 4. hypothesis tests
# ---------------------------------------------------------------------------
@stats.get("/hypothesis")
def hypothesis():
    orders = eligible_orders()
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    out = []

    weekend = orders.loc[orders["order_date"].dt.day_of_week >= 5, "total_amount"].astype(float)
    weekday = orders.loc[orders["order_date"].dt.day_of_week < 5, "total_amount"].astype(float)
    t, p = sps.ttest_ind(weekend, weekday, equal_var=False)
    out.append({
        "name": "Weekend vs weekday order value", "test": "Welch two-sample t-test",
        "h0": "Mean order value is the same on weekends and weekdays.",
        "statistic": num(t), "p_value": num(p, 6), "alpha": 0.05,
        "result": "Reject H0" if p < .05 else "Fail to reject H0",
        "detail": {"weekend_mean": num(weekend.mean(), 2), "weekday_mean": num(weekday.mean(), 2),
                   "weekend_n": int(weekend.size), "weekday_n": int(weekday.size)},
        "conclusion": f"Difference of GHS {weekend.mean() - weekday.mean():,.2f} is {verdict(p)}."})

    ratings = frame("""SELECT r.rating, c.category_name AS category FROM reviews r
                       JOIN products p USING (product_id) JOIN categories c USING (category_id)""")
    groups = [g["rating"].astype(float).to_numpy() for _, g in ratings.groupby("category")]
    f, p = sps.f_oneway(*groups)
    means = ratings.groupby("category")["rating"].mean().round(2).to_dict()
    out.append({
        "name": "Rating differences between categories", "test": "One-way ANOVA",
        "h0": "All categories have the same mean rating.",
        "statistic": num(f), "p_value": num(p, 6), "alpha": 0.05,
        "result": "Reject H0" if p < .05 else "Fail to reject H0",
        "detail": {"category_means": means},
        "conclusion": f"Category rating differences are {verdict(p)}."})

    customer = orders.groupby("customer_id").agg(n=("order_id", "count"), spend=("total_amount", "sum"))
    repeat = customer.loc[customer["n"] >= 2, "spend"].astype(float)
    single = customer.loc[customer["n"] == 1, "spend"].astype(float)
    if len(single) > 1 and len(repeat) > 1:
        u, p = sps.mannwhitneyu(repeat, single, alternative="two-sided")
        out.append({
            "name": "Repeat vs one-time customer spending", "test": "Mann-Whitney U (non-parametric)",
            "h0": "Repeat and one-time customers have the same spending distribution.",
            "statistic": num(u, 1), "p_value": num(p, 6), "alpha": 0.05,
            "result": "Reject H0" if p < .05 else "Fail to reject H0",
            "detail": {"repeat_median": num(repeat.median(), 2), "one_time_median": num(single.median(), 2),
                       "repeat_n": int(repeat.size), "one_time_n": int(single.size)},
            "conclusion": f"Repeat customers' total spending is {verdict(p)}ly different from one-time customers'."
                          .replace("statistically significantly", "significantly")})

    status = frame("""SELECT c.location, o.order_status AS status FROM orders o JOIN customers c USING (customer_id)""")
    status["cancelled"] = status["status"].isin(["Cancelled", "Returned"])
    table = pd.crosstab(status["location"], status["cancelled"])
    chi2, p, dof, _ = sps.chi2_contingency(table)
    out.append({
        "name": "Cancellation/return rate by location", "test": "Chi-square test of independence",
        "h0": "Cancelling or returning an order is independent of the customer's location.",
        "statistic": num(chi2), "p_value": num(p, 6), "alpha": 0.05, "dof": int(dof),
        "result": "Reject H0" if p < .05 else "Fail to reject H0",
        "detail": {"cancel_or_return_rate_percent": (status.groupby("location")["cancelled"].mean() * 100).round(1).to_dict()},
        "conclusion": f"Location and cancellations are {'related' if p < .05 else 'not shown to be related'} ({verdict(p)})."})
    return jsonify({"tests": out, "note": "All tests use a 5% significance level. Data are simulated."})
