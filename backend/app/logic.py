def popularity_scores(rows):
    highest_units = max((float(row["units_sold"] or 0) for row in rows), default=0)
    highest_reviews = max((int(row["review_count"] or 0) for row in rows), default=0)
    for row in rows:
        rating = float(row["average_rating"] or 0)
        reviews = int(row["review_count"] or 0)
        units = float(row["units_sold"] or 0)
        units_score = units / highest_units if highest_units else 0
        reviews_score = reviews / highest_reviews if highest_reviews else 0
        row["popularity_score"] = round(0.5 * units_score + 0.3 * rating / 5 + 0.2 * reviews_score, 4)
    return rows


def customer_metrics(rows):
    customers = {}
    latest = max((row["order_date"] for row in rows if row["order_date"]), default=None)
    for row in rows:
        customer_id = row["customer_id"]
        metric = customers.setdefault(customer_id, {
            "customer_id": customer_id, "orders": 0, "spending": 0.0,
            "last_order": None, "first_order": None,
            "registration_date": row.get("registration_date"),
        })
        if row["order_id"] is not None:
            metric["orders"] += 1
            metric["spending"] += float(row["total_amount"] or 0)
            metric["last_order"] = max(metric["last_order"] or row["order_date"], row["order_date"])
            metric["first_order"] = min(metric["first_order"] or row["order_date"], row["order_date"])
    for metric in customers.values():
        metric["days_since_last_order"] = (latest - metric["last_order"]).days if latest and metric["last_order"] else None
    return list(customers.values())


def segment_for(metric, all_metrics):
    days_since = metric["days_since_last_order"]
    if days_since is None or days_since > 90:
        return "Inactive"
    latest_date = max((item["last_order"] for item in all_metrics if item["last_order"]), default=None)
    first_order = metric.get("first_order")
    registration_date = metric.get("registration_date")
    new_customer = (registration_date and latest_date and (latest_date - registration_date).days <= 30)
    new_buyer = (metric["orders"] <= 1 and first_order and latest_date and (latest_date - first_order).days <= 30)
    if new_customer or new_buyer:
        return "New"
    spending = sorted(item["spending"] for item in all_metrics)
    top_cutoff = spending[max(0, int(len(spending) * 0.9) - 1)] if spending else 0
    if metric["orders"] >= 5 and metric["spending"] >= top_cutoff:
        return "VIP"
    if metric["orders"] >= 3:
        return "Regular"
    return "Occasional"
