"""Generate the simulated e-commerce dataset as an SQL file.

Usage (from the project root):
    python backend/db/generate_data.py            -> writes backend/db/data.sql
    python backend/db/generate_data.py --seed 7   -> a different reproducible dataset

The data is simulated but built to behave like a real shop so the analysis has
something to find:
  * 6 categories, 40 products, 200 customers, 1,500 orders, 3,500 order lines,
    800 reviews over 12 months (2025-11-01 to 2026-10-31).
  * Seasonality (Black Friday / December peak), a weekend bump, customers who
    churn, customers who join late, and heavy-tailed customer activity (a few
    big spenders, many occasional buyers).
  * Each customer has a hidden category taste, products follow a long-tail
    popularity curve, and some products are bought together on purpose.
  * Six products raise their price in June 2026, so unit_price in order_items
    can differ from the current catalogue price.
The same seed always produces the same file.
"""
import argparse
import math
import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

START = date(2025, 11, 1)
END = date(2026, 10, 31)
N_CUSTOMERS, N_ORDERS, N_ITEMS, N_REVIEWS = 200, 1500, 3500, 800
MAX_ORDERS_PER_CUSTOMER = 32
ELIGIBLE = ("Paid", "Shipped", "Delivered")

CATEGORIES = [
    ("Electronics", "Everyday electronic devices and accessories."),
    ("Fashion", "Clothing, footwear and accessories."),
    ("Home and Kitchen", "Useful products for the home."),
    ("Beauty and Personal Care", "Personal care and beauty products."),
    ("Groceries", "Food and household essentials."),
    ("Sports and Outdoors", "Fitness and outdoor equipment."),
]

# (category index 1-6, name, description, price in GHS, quality 1-5)
PRODUCTS = [
    (1, "Wireless Mouse", "Wireless computer mouse.", 85, 4.4),
    (1, "Headphones", "Over-ear wired headphones.", 240, 4.1),
    (1, "Bluetooth Speaker", "Portable waterproof Bluetooth speaker.", 320, 4.3),
    (1, "Phone Charger", "Fast 20W phone charger and cable.", 65, 3.2),
    (1, "Power Bank 20000mAh", "High-capacity portable power bank.", 180, 4.5),
    (1, "USB Flash Drive 64GB", "Compact 64GB USB 3.0 flash drive.", 70, 3.9),
    (1, "Mechanical Keyboard", "Backlit mechanical keyboard.", 260, 4.2),
    (2, "Cotton T-shirt", "Cotton short-sleeve T-shirt.", 95, 4.0),
    (2, "Everyday Backpack", "Lightweight everyday backpack.", 180, 4.2),
    (2, "Kente Print Shirt", "Short-sleeve shirt with kente print.", 210, 4.6),
    (2, "Sneakers", "Casual lace-up sneakers.", 380, 4.0),
    (2, "Denim Jeans", "Straight-cut denim jeans.", 250, 3.8),
    (2, "Leather Belt", "Genuine leather belt.", 85, 4.1),
    (2, "Sunglasses", "UV-protection sunglasses.", 120, 3.5),
    (3, "Cooking Pot Set", "Three-piece cooking pot set.", 420, 4.5),
    (3, "Blender", "Countertop kitchen blender.", 310, 3.9),
    (3, "Non-stick Frying Pan", "28cm non-stick frying pan.", 165, 4.2),
    (3, "Electric Kettle", "1.7 litre electric kettle.", 195, 4.0),
    (3, "Bedsheet Set", "Queen-size cotton bedsheet set.", 230, 4.3),
    (3, "Storage Boxes (3 pack)", "Plastic storage boxes with lids.", 90, 3.7),
    (3, "Dinner Plate Set", "Twelve-piece ceramic dinner plate set.", 140, 4.1),
    (4, "Shea Butter", "Moisturizing shea butter.", 45, 4.7),
    (4, "Hair Dryer", "Compact hair dryer.", 220, 3.6),
    (4, "African Black Soap", "Handmade African black soap bar.", 30, 4.6),
    (4, "Perfume", "Long-lasting eau de parfum, 100ml.", 280, 4.2),
    (4, "Body Lotion", "Hydrating body lotion, 400ml.", 75, 4.1),
    (4, "Hair Oil", "Nourishing castor and coconut hair oil.", 60, 4.3),
    (4, "Electric Shaver", "Rechargeable electric shaver.", 190, 3.4),
    (5, "Rice (5 kg)", "Bag of long-grain rice.", 110, 4.4),
    (5, "Cooking Oil", "Two-litre cooking oil.", 65, 4.2),
    (5, "Gari (1 kg)", "Fine-grain gari.", 25, 4.0),
    (5, "Tomato Paste (pack of 6)", "Tomato paste tins.", 40, 4.3),
    (5, "Sugar (2 kg)", "Granulated sugar.", 55, 4.1),
    (5, "Instant Noodles (carton)", "Carton of instant noodles.", 95, 3.9),
    (6, "Yoga Mat", "Non-slip exercise mat.", 150, 4.3),
    (6, "Water Bottle", "Reusable sports water bottle.", 55, 4.2),
    (6, "Dumbbell Set", "Adjustable 10kg dumbbell set.", 280, 4.4),
    (6, "Skipping Rope", "Adjustable speed skipping rope.", 40, 4.0),
    (6, "Football", "Size 5 match football.", 130, 4.1),
    (6, "Resistance Bands", "Set of five resistance bands.", 70, 3.8),
]

# products that tend to appear in the same basket (by name)
PAIRS = [
    ("Blender", "Cooking Pot Set"), ("Rice (5 kg)", "Cooking Oil"),
    ("Rice (5 kg)", "Tomato Paste (pack of 6)"), ("Wireless Mouse", "Mechanical Keyboard"),
    ("Headphones", "Phone Charger"), ("Power Bank 20000mAh", "Phone Charger"),
    ("Yoga Mat", "Water Bottle"), ("Dumbbell Set", "Resistance Bands"),
    ("Shea Butter", "Body Lotion"), ("Perfume", "Body Lotion"),
    ("Gari (1 kg)", "Tomato Paste (pack of 6)"), ("Sugar (2 kg)", "Instant Noodles (carton)"),
    ("Cotton T-shirt", "Denim Jeans"), ("Sneakers", "Sunglasses"),
    ("Hair Dryer", "Hair Oil"), ("Electric Kettle", "Dinner Plate Set"),
]
PRICE_RISE = ["Rice (5 kg)", "Cooking Oil", "Sneakers", "Power Bank 20000mAh", "Blender", "Perfume"]
PRICE_RISE_DATE = date(2026, 6, 1)

FIRST = ["Kwame", "Kofi", "Kwabena", "Yaw", "Kojo", "Kwesi", "Kwaku", "Fiifi", "Kobby", "Ebo", "Nii",
         "Selorm", "Edem", "Mawuli", "Kelvin", "Daniel", "Samuel", "Prince", "Isaac", "Emmanuel",
         "Ama", "Abena", "Akosua", "Adwoa", "Esi", "Afia", "Efua", "Yaa", "Akua", "Naa", "Maame",
         "Dzifa", "Sika", "Gifty", "Mercy", "Patience", "Linda", "Joyce", "Priscilla", "Rita",
         "Fatima", "Amina", "Zainab", "Ibrahim", "Abdul", "Mohammed", "Issah", "Latifa"]
LAST = ["Mensah", "Owusu", "Boateng", "Asare", "Arthur", "Appiah", "Agyeman", "Osei", "Adjei", "Darko",
        "Quaye", "Tetteh", "Ofori", "Amoah", "Acheampong", "Addo", "Antwi", "Yeboah", "Frimpong",
        "Sarpong", "Badu", "Kyei", "Ansah", "Amankwah", "Annan", "Baidoo", "Donkor", "Essien",
        "Gyamfi", "Hagan", "Lamptey", "Quansah", "Sackey", "Tagoe", "Alhassan", "Iddrisu",
        "Mohammed", "Agbeko", "Kpodo", "Dzakpasu", "Ankrah", "Bonsu", "Coffie", "Dadzie"]
LOCATIONS = [("Accra", .30), ("Kumasi", .20), ("Takoradi", .10), ("Tarkwa", .10), ("Cape Coast", .08),
             ("Tamale", .07), ("Ho", .05), ("Sunyani", .05), ("Koforidua", .05)]
MONTH_SEASON = {1: .8, 2: .85, 3: .9, 4: .95, 5: 1.0, 6: .95, 7: .9, 8: 1.0, 9: 1.05, 10: 1.1, 11: 1.25, 12: 1.5}

COMMENTS = {
    5: ["Excellent, exactly as described.", "Great quality, I would buy it again.", "Very happy with this purchase.",
        "Fast delivery and the quality is top.", "Worth every cedi.", "Better than I expected."],
    4: ["Good quality for the price.", "Works well, small room for improvement.", "Happy with it overall.",
        "Does the job nicely.", "Good value and arrived on time."],
    3: ["It is okay, nothing special.", "Average quality for the price.", "Decent, but I expected a bit more.",
        "Works, though the finish could be better."],
    2: ["Not as good as the pictures.", "Quality is below what I expected.", "Disappointing for the price."],
    1: ["Stopped working quickly.", "Poor quality, would not recommend.", "Not worth the money."],
}


def sql_str(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def insert(table, columns, rows, chunk=400):
    lines = []
    for i in range(0, len(rows), chunk):
        part = rows[i:i + chunk]
        body = ",\n".join("(" + ", ".join(row) + ")" for row in part)
        lines.append(f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n{body};\n")
    return "\n".join(lines)


def build(seed):
    rng = random.Random(seed)
    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    day_weight = []
    for d in days:
        w = MONTH_SEASON[d.month] * (1.2 if d.weekday() >= 5 else 1.0)
        if date(2025, 11, 27) <= d <= date(2025, 11, 30):
            w *= 3.0  # Black Friday weekend
        if date(2025, 12, 18) <= d <= date(2025, 12, 24):
            w *= 1.6  # Christmas rush
        w *= 1 + 1.6 * (d - START).days / (END - START).days  # a growing store: later months are busier
        day_weight.append(w)

    # ---- products ---------------------------------------------------------
    name_to_id = {p[1]: i + 1 for i, p in enumerate(PRODUCTS)}
    products = []
    for i, (cat, name, desc, price, quality) in enumerate(PRODUCTS, start=1):
        added = date(2025, 10, 15)
        if i in (7, 14, 27, 35, 38):  # a few late additions
            added = date(2026, rng.choice([2, 3, 5, 7]), rng.randint(1, 25))
        stock = rng.randint(10, 120)
        if name in ("Cooking Oil", "Sunglasses", "Electric Shaver"):
            stock = 0
        elif name in ("Blender", "Hair Dryer", "Resistance Bands", "Phone Charger", "Perfume"):
            stock = rng.randint(1, 10)
        new_price = round(price * rng.uniform(1.08, 1.12)) if name in PRICE_RISE else price
        products.append({"id": i, "cat": cat, "name": name, "desc": desc, "old_price": price,
                         "price": new_price, "stock": stock, "added": added, "quality": quality})
    popularity = {}
    ranked = list(range(1, len(products) + 1))
    rng.shuffle(ranked)
    for rank, pid in enumerate(ranked, start=1):
        popularity[pid] = 1 / rank ** 0.7  # long-tail demand
    partners = defaultdict(list)
    for a, b in PAIRS:
        partners[name_to_id[a]].append(name_to_id[b])
        partners[name_to_id[b]].append(name_to_id[a])
    by_cat = defaultdict(list)
    for p in products:
        by_cat[p["cat"]].append(p)

    # ---- customers --------------------------------------------------------
    names_used, emails_used = set(), set()
    customers = []
    loc_names, loc_w = zip(*LOCATIONS)
    for cid in range(1, N_CUSTOMERS + 1):
        while True:
            first, last = rng.choice(FIRST), rng.choice(LAST)
            if (first, last) not in names_used:
                names_used.add((first, last))
                break
        email = f"{first}.{last}".lower()
        if email in emails_used:
            email += str(cid)
        emails_used.add(email)
        # registrations: most early in the year, a tail of recent sign-ups
        reg_offset = int(rng.betavariate(1.0, 2.2) * (len(days) - 1))
        if cid <= 12:
            reg_offset = rng.randint(0, 5)
        if cid > N_CUSTOMERS - 18:  # recent joiners so the "New" segment is populated
            reg_offset = rng.randint(len(days) - 29, len(days) - 1)
        reg = days[reg_offset]
        end = END
        if rng.random() < 0.15 and cid <= N_CUSTOMERS - 18:  # churned customers
            end = min(END, reg + timedelta(days=rng.randint(40, 200)))
            end = min(end, date(2026, 8, 10))
        taste = [rng.gammavariate(0.55, 1.0) for _ in CATEGORIES]
        t = sum(taste)
        taste = [x / t for x in taste]
        activity = rng.lognormvariate(0, 0.85)
        window = max(1, (end - reg).days)
        customers.append({
            "id": cid, "first": first, "last": last, "email": f"{email}@example.test",
            "phone": rng.choice(["020", "024", "054", "055", "050", "026", "027"]) + f"{rng.randint(0, 9999999):07d}",
            "location": rng.choices(loc_names, loc_w)[0], "reg": reg, "end": end,
            "taste": taste, "weight": activity * window ** 0.6,
        })
    # guarantee a visible group of VIP-style heavy buyers
    for c in rng.sample([c for c in customers if c["end"] == END and (END - c["reg"]).days > 200], 10):
        c["weight"] *= 3.0

    # ---- orders -----------------------------------------------------------
    cust_ids = [c["id"] for c in customers]
    cust_w = [c["weight"] for c in customers]
    owners = []
    per_customer = defaultdict(int)
    while len(owners) < N_ORDERS:
        cid = rng.choices(cust_ids, cust_w)[0]
        if per_customer[cid] >= MAX_ORDERS_PER_CUSTOMER:  # nobody places 100 orders a year
            continue
        per_customer[cid] += 1
        owners.append(cid)
    orders = []
    for cid in owners:
        c = customers[cid - 1]
        lo = max(0, (c["reg"] - START).days)
        hi = (c["end"] - START).days
        if hi < lo:
            hi = lo
        offset = rng.choices(range(lo, hi + 1), day_weight[lo:hi + 1])[0]
        # first order often happens close to sign-up
        orders.append({"customer": cid, "date": days[offset]})
    orders.sort(key=lambda o: (o["date"], o["customer"]))
    for i, o in enumerate(orders, start=1):
        o["id"] = i

    def pick_status(d):
        age = (END - d).days
        if age <= 6:
            return rng.choices(["Pending", "Paid", "Shipped", "Cancelled"], [.25, .35, .34, .06])[0]
        if age <= 20:
            return rng.choices(["Paid", "Shipped", "Delivered", "Cancelled", "Returned"], [.05, .28, .55, .07, .05])[0]
        return rng.choices(["Delivered", "Cancelled", "Returned"], [.84, .09, .07])[0]

    for o in orders:
        o["status"] = pick_status(o["date"])

    # ---- order lines ------------------------------------------------------
    counts = rng.choices([1, 2, 3, 4, 5], [.30, .31, .20, .12, .07], k=N_ORDERS)
    total = sum(counts)
    while total != N_ITEMS:
        i = rng.randrange(N_ORDERS)
        if total > N_ITEMS and counts[i] > 1:
            counts[i] -= 1
            total -= 1
        elif total < N_ITEMS and counts[i] < 6:
            counts[i] += 1
            total += 1

    def qty_for(p):
        if p["cat"] == 5:
            return rng.choices([1, 2, 3], [.55, .30, .15])[0]
        if p["old_price"] < 100:
            return rng.choices([1, 2, 3], [.70, .25, .05])[0]
        return rng.choices([1, 2], [.90, .10])[0]

    items = []
    for o, n in zip(orders, counts):
        c = customers[o["customer"] - 1]
        available = [p for p in products if p["added"] <= o["date"]]
        chosen = []
        guard = 0
        while len(chosen) < n and guard < 80:
            guard += 1
            if chosen and rng.random() < 0.38:
                options = [pid for base in chosen for pid in partners[base]
                           if pid not in chosen and products[pid - 1]["added"] <= o["date"]]
                if options:
                    chosen.append(rng.choice(options))
                    continue
            cat = rng.choices(range(1, 7), c["taste"])[0]
            pool = [p for p in by_cat[cat] if p["added"] <= o["date"] and p["id"] not in chosen]
            if not pool:
                continue
            chosen.append(rng.choices(pool, [popularity[p["id"]] for p in pool])[0]["id"])
        o["total"] = 0.0
        for pid in chosen:
            p = products[pid - 1]
            price = p["old_price"] if (p["name"] in PRICE_RISE and o["date"] < PRICE_RISE_DATE) else p["price"]
            q = qty_for(p)
            items.append({"order": o["id"], "product": pid, "qty": q, "price": price})
            o["total"] += q * price
    # an order can occasionally run out of eligible products; top up to exactly N_ITEMS lines
    while len(items) < N_ITEMS:
        o = rng.choice(orders)
        taken = {it["product"] for it in items if it["order"] == o["id"]}
        pool = [p for p in products if p["added"] <= o["date"] and p["id"] not in taken]
        if not pool:
            continue
        p = rng.choices(pool, [popularity[q["id"]] for q in pool])[0]
        price = p["old_price"] if (p["name"] in PRICE_RISE and o["date"] < PRICE_RISE_DATE) else p["price"]
        q = qty_for(p)
        items.append({"order": o["id"], "product": p["id"], "qty": q, "price": price})
        o["total"] += q * price
    items.sort(key=lambda it: it["order"])

    # ---- reviews ----------------------------------------------------------
    order_by_id = {o["id"]: o for o in orders}
    candidates = {}
    for it in items:
        o = order_by_id[it["order"]]
        if o["status"] not in ("Delivered", "Shipped"):
            continue
        if o["date"] + timedelta(days=3) > END:
            continue
        key = (o["customer"], it["product"])
        candidates.setdefault(key, o["date"])
    keys = list(candidates)
    rng.shuffle(keys)
    reviews = []
    for cid, pid in keys[:N_REVIEWS]:
        quality = products[pid - 1]["quality"]
        rating = min(5, max(1, round(rng.gauss(quality, 0.85))))
        d = min(END, candidates[(cid, pid)] + timedelta(days=rng.randint(3, 21)))
        text = rng.choice(COMMENTS[rating]) if rng.random() < 0.9 else None
        reviews.append({"customer": cid, "product": pid, "rating": rating, "comment": text, "date": d})
    reviews.sort(key=lambda r: (r["date"], r["customer"], r["product"]))

    # ---- customer preferences (share of units bought per category) ---------
    units = defaultdict(lambda: defaultdict(int))
    for it in items:
        o = order_by_id[it["order"]]
        if o["status"] in ELIGIBLE:
            units[o["customer"]][products[it["product"] - 1]["cat"]] += it["qty"]
    prefs = []
    for cid in sorted(units):
        total_units = sum(units[cid].values())
        for cat in sorted(units[cid]):
            prefs.append((cid, cat, round(units[cid][cat] / total_units, 4)))

    return {"products": products, "customers": customers, "orders": orders, "items": items,
            "reviews": reviews, "prefs": prefs}


def render(data):
    out = ["-- Simulated data for ecommerce_analytics (generated by generate_data.py; do not edit by hand).",
           "USE ecommerce_analytics;", "SET FOREIGN_KEY_CHECKS = 0;"]
    out += [f"TRUNCATE TABLE {t};" for t in ("customer_preferences", "reviews", "order_items", "orders",
                                               "products", "customers", "categories")]
    out.append("SET FOREIGN_KEY_CHECKS = 1;\n")
    out.append(insert("categories", ["category_id", "category_name", "description"],
                      [[str(i), sql_str(n), sql_str(d)] for i, (n, d) in enumerate(CATEGORIES, start=1)]))
    out.append(insert("customers", ["customer_id", "first_name", "last_name", "email", "phone", "location",
                                     "registration_date"],
                      [[str(c["id"]), sql_str(c["first"]), sql_str(c["last"]), sql_str(c["email"]),
                        sql_str(c["phone"]), sql_str(c["location"]), sql_str(c["reg"])]
                       for c in data["customers"]]))
    out.append(insert("products", ["product_id", "category_id", "product_name", "description", "price",
                                    "stock_quantity", "date_added"],
                      [[str(p["id"]), str(p["cat"]), sql_str(p["name"]), sql_str(p["desc"]),
                        f"{p['price']:.2f}", str(p["stock"]), sql_str(p["added"])] for p in data["products"]]))
    out.append(insert("orders", ["order_id", "customer_id", "order_date", "order_status", "total_amount"],
                      [[str(o["id"]), str(o["customer"]), sql_str(o["date"]), sql_str(o["status"]),
                        f"{o['total']:.2f}"] for o in data["orders"]]))
    out.append(insert("order_items", ["order_item_id", "order_id", "product_id", "quantity", "unit_price"],
                      [[str(i), str(it["order"]), str(it["product"]), str(it["qty"]), f"{it['price']:.2f}"]
                       for i, it in enumerate(data["items"], start=1)]))
    out.append(insert("reviews", ["review_id", "customer_id", "product_id", "rating", "review_comment",
                                   "review_date"],
                      [[str(i), str(r["customer"]), str(r["product"]), str(r["rating"]),
                        sql_str(r["comment"]), sql_str(r["date"])] for i, r in enumerate(data["reviews"], start=1)]))
    stamp = datetime(2026, 10, 31, 12, 0, 0).strftime("%Y-%m-%d %H:%M:%S")
    out.append(insert("customer_preferences", ["preference_id", "customer_id", "category_id",
                                                "preference_score", "last_updated"],
                      [[str(i), str(c), str(k), f"{s:.4f}", sql_str(stamp)]
                       for i, (c, k, s) in enumerate(data["prefs"], start=1)]))
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=277)
    parser.add_argument("--out", default=str(Path(__file__).with_name("data.sql")))
    args = parser.parse_args()
    data = build(args.seed)
    Path(args.out).write_text(render(data), encoding="utf-8")
    status = defaultdict(int)
    for o in data["orders"]:
        status[o["status"]] += 1
    print(f"wrote {args.out}")
    print(f"customers={len(data['customers'])} products={len(data['products'])} orders={len(data['orders'])} "
          f"order_items={len(data['items'])} reviews={len(data['reviews'])} preferences={len(data['prefs'])}")
    print("order status:", dict(status))
    print(f"revenue (eligible) GHS {sum(o['total'] for o in data['orders'] if o['status'] in ELIGIBLE):,.2f}")


if __name__ == "__main__":
    main()
