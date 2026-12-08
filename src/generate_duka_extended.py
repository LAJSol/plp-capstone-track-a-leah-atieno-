"""Extended Duka Electronics data generator for the Week 6 capstone (Track A).

This extends the Assignment 3 Duka generator (seed 2026, one table of 1,000
orders) into four related tables, with enough rows and customer history for
RFM, a growth trend, SQL joins and a statistical test.

HOW TO RUN (from the repository root):
    1. Make sure the folder  data/raw  exists (create it if it does not).
    2. python src/generate_duka_extended.py

It writes five files into data/raw/:
    customers.csv      one row per customer (plus a few repeated rows)
    products.csv       one row per product
    orders.csv         one row per order (plus a few repeated rows)
    order_items.csv    one row per product line in an order
    mess_manifest.csv  ANSWER KEY: every flaw added and how many rows.
                       Do NOT commit this file (add it to .gitignore).
                       Use it afterwards to check that your audit found everything.

ALL DATA IS SYNTHETIC. Names, phone numbers and purchases are random.
A phone number could match a real one by coincidence; none belongs to a real person.

The same seed gives identical files on every computer.
"""

import numpy as np
import pandas as pd

SEED = 2027                      # the Assignment 3 generator used 2026
OUT_DIR = "data/raw"

START = "2025-01-01"             # first day of orders
END = "2026-06-30"               # last day of orders
SIGNUP_START = "2023-01-01"      # most customers joined before the orders begin
SIGNUP_END = "2026-05-31"
N_CUSTOMERS = 3000

BRANCHES = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"]
BRANCH_P = [0.40, 0.20, 0.15, 0.15, 0.10]
FAST_GROWING = ["Mombasa", "Kisumu"]   # their customers join later, so they grow faster

# name, category, list price (KES), how often it is bought
# (the first five are the original Duka products)
PRODUCTS = [
    ("Phone", "Mobile", 15000, 0.10),
    ("Laptop", "Computing", 65000, 0.05),
    ("Headphones", "Audio", 2500, 0.12),
    ("Tablet", "Computing", 28000, 0.07),
    ("Charger", "Mobile", 1200, 0.14),
    ("Smart TV", "Home", 38000, 0.03),
    ("Power Bank", "Mobile", 2200, 0.10),
    ("Bluetooth Speaker", "Audio", 4500, 0.07),
    ("Smartwatch", "Wearables", 9500, 0.05),
    ("Phone Case", "Mobile", 600, 0.15),
    ("Router", "Home", 5500, 0.05),
    ("Keyboard", "Computing", 1800, 0.07),
]
HIGH_TICKET = 20000              # list price at or above this counts as high-ticket

# PLANTED EFFECT for the statistical test: online orders lean towards high-ticket
# products, so their average order value ends up higher than in-store orders.
ONLINE_BOOST = 1.6

# Four kinds of customer (hidden: never written to a file)
KINDS = ["heavy", "regular", "occasional", "oneoff"]
KIND_P = [0.08, 0.30, 0.40, 0.22]

FIRST_NAMES = [
    "Achieng", "Wanjiku", "Atieno", "Njeri", "Akinyi", "Wambui", "Chebet",
    "Naliaka", "Mwende", "Kerubo", "Nyambura", "Awino", "Jepkosgei", "Muthoni",
    "Adhiambo", "Wairimu", "Zawadi", "Amina", "Halima", "Faith",
    "Otieno", "Kamau", "Omondi", "Kiprop", "Mutua", "Njoroge", "Odhiambo",
    "Kipchoge", "Wekesa", "Mwangi", "Barasa", "Kariuki", "Juma", "Hassan",
    "Ochieng", "Kibet", "Maina", "Owino", "Wafula", "Salim",
]
LAST_NAMES = [
    "Otieno", "Kamau", "Wanjiru", "Ochieng", "Kiptoo", "Mutiso", "Njuguna",
    "Odera", "Chepkoech", "Mwangi", "Onyango", "Kimani", "Rotich", "Mbugua",
    "Wafula", "Achieng", "Kariuki", "Langat", "Nyaga", "Okoth",
    "Muriuki", "Simiyu", "Karanja", "Abdi", "Biwott", "Gathoni", "Maingi",
    "Nduta", "Oduor", "Cheruiyot", "Waweru", "Ndungu", "Okello", "Kigen",
    "Mohamed", "Opiyo", "Kinyua", "Barasa", "Mutai", "Wekesa",
]


def day_weights(days):
    """How busy each day is: a gentle upward trend x seasonality x calendar effects."""
    n = len(days)
    w = 1 + 0.25 * np.arange(n) / n                       # growth over the period
    w = w * np.where(days.dt.month == 1, 0.85, 1.0)       # January slump
    w = w * np.where(days.dt.month == 11, 1.35, 1.0)      # Black Friday build-up
    w = w * np.where(days.dt.month == 12, 1.45, 1.0)      # festive peak
    w = w * np.where((days.dt.day >= 25) | (days.dt.day <= 3), 1.2, 1.0)   # payday week
    w = w * np.where(days.dt.dayofweek >= 5, 1.1, 1.0)    # weekends
    return w


def make_clean_tables(rng):
    """Build the four tables WITHOUT any mess. Returns a dict plus facts about the data."""
    # ---------- products ----------
    products = pd.DataFrame(PRODUCTS, columns=["product_name", "category", "list_price", "popularity"])
    products.insert(0, "product_id", [f"P{k:03d}" for k in range(1, len(products) + 1)])
    margin = rng.integers(65, 86, len(products)) / 100     # cost is 65-85% of list price
    products["cost_price"] = (products["list_price"] * margin).round(-1)
    popularity = products["popularity"].tolist()
    products = products[["product_id", "product_name", "category", "cost_price", "list_price"]]

    # ---------- customers ----------
    n = N_CUSTOMERS
    home = rng.choice(BRANCHES, n, p=BRANCH_P)
    span = (pd.to_datetime(SIGNUP_END) - pd.to_datetime(SIGNUP_START)).days
    is_fast = pd.Series(home).isin(FAST_GROWING)
    offset = np.where(is_fast, rng.integers(span // 3, span, n), rng.integers(0, span, n))
    kinds = rng.choice(KINDS, n, p=KIND_P)
    customers = pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, n + 1)],
        "full_name": pd.Series(rng.choice(FIRST_NAMES, n)) + " " + pd.Series(rng.choice(LAST_NAMES, n)),
        "phone": "07" + pd.Series(rng.integers(10000000, 100000000, n)).astype(str),
        "town": home,
        "signup_date": pd.to_datetime(SIGNUP_START) + pd.to_timedelta(offset, unit="D"),
    })
    stops_early = rng.choice([True, False], n, p=[0.30, 0.70])   # heavy/regular who go quiet

    # ---------- orders ----------
    days = pd.Series(pd.to_datetime(START) + pd.to_timedelta(
        np.arange((pd.to_datetime(END) - pd.to_datetime(START)).days + 1), unit="D"))
    weights = day_weights(days)
    n_days = len(days)
    first_day = (customers["signup_date"] - pd.to_datetime(START)).dt.days.clip(lower=0).tolist()

    cust_ids, day_nums, home_towns = [], [], []
    n_stoppers = 0
    for i in range(n):
        first, last = first_day[i], n_days - 1
        kind = kinds[i]
        if kind in ("heavy", "regular") and stops_early[i] and last - first > 240:
            last = rng.integers(first + 120, last - 120)       # this customer stops buying here
            n_stoppers += 1
        if kind == "heavy":
            base = rng.integers(12, 28)
        elif kind == "regular":
            base = rng.integers(4, 11)
        elif kind == "occasional":
            base = rng.integers(1, 6)
        else:
            base = 1
        share_of_period = (last - first + 1) / n_days
        n_orders = 1 if kind == "oneoff" else max(1, round(base * share_of_period))
        window = np.arange(first, last + 1)
        w = weights[first:last + 1]
        chosen = rng.choice(window, size=n_orders, p=w / w.sum())
        for d in chosen:
            cust_ids.append(customers["customer_id"][i])
            day_nums.append(d)
            home_towns.append(home[i])

    orders = pd.DataFrame({"customer_id": cust_ids, "day": day_nums, "home_town": home_towns})
    orders["order_date"] = pd.to_datetime(START) + pd.to_timedelta(orders["day"], unit="D")
    m = len(orders)
    stays_home = rng.choice([True, False], m, p=[0.85, 0.15])
    orders["branch"] = np.where(stays_home, orders["home_town"], rng.choice(BRANCHES, m))
    orders["channel"] = rng.choice(["In-store", "Online", "Phone order"], m, p=[0.55, 0.35, 0.10])
    orders["payment_method"] = ""
    for channel, options, p in [("In-store", ["M-Pesa", "Cash", "Card"], [0.50, 0.25, 0.25]),
                                ("Online", ["M-Pesa", "Card"], [0.65, 0.35]),
                                ("Phone order", ["M-Pesa", "Bank transfer"], [0.80, 0.20])]:
        mask = orders["channel"] == channel
        orders.loc[mask, "payment_method"] = rng.choice(options, mask.sum(), p=p)
    orders = orders.sort_values("order_date", kind="stable").reset_index(drop=True)
    orders["order_id"] = range(100001, 100001 + m)
    orders = orders[["order_id", "customer_id", "order_date", "branch", "channel", "payment_method"]]

    # ---------- order_items ----------
    n_items = rng.integers(1, 5, m)                           # 1 to 4 product lines per order
    items = orders[["order_id", "channel", "order_date"]].loc[np.repeat(orders.index, n_items)]
    items = items.reset_index(drop=True)
    items["month"] = items["order_date"].dt.month
    k = len(items)

    base_p = np.array(popularity)
    high = (products["list_price"] >= HIGH_TICKET).to_numpy()
    online_p = base_p * np.where(high, ONLINE_BOOST, 1.0)
    online_p = online_p / online_p.sum()
    codes = products["product_id"].tolist()
    items["product_id"] = rng.choice(codes, k, p=base_p)
    online = items["channel"] == "Online"
    items.loc[online, "product_id"] = rng.choice(codes, online.sum(), p=online_p)

    price = items["product_id"].map(products.set_index("product_id")["list_price"])
    items["quantity"] = rng.choice([1, 2, 3, 4, 5], k, p=[0.40, 0.30, 0.15, 0.10, 0.05])
    mid = (price >= 3000) & (price < HIGH_TICKET)
    items.loc[mid, "quantity"] = rng.choice([1, 2, 3, 4, 5], mid.sum(), p=[0.60, 0.25, 0.10, 0.05, 0.0])
    top = price >= HIGH_TICKET
    items.loc[top, "quantity"] = rng.choice([1, 2, 3, 4, 5], top.sum(), p=[0.80, 0.15, 0.05, 0.0, 0.0])
    items["unit_price"] = price
    items["discount_pct"] = rng.choice([0, 5, 10, 15], k, p=[0.85, 0.08, 0.05, 0.02])
    november = items["month"] == 11
    items.loc[november, "discount_pct"] = rng.choice([0, 5, 10, 15], november.sum(),
                                                     p=[0.45, 0.15, 0.25, 0.15])
    items["item_id"] = range(1, k + 1)
    items = items[["item_id", "order_id", "product_id", "quantity", "unit_price", "discount_pct"]]

    facts = {"stoppers": n_stoppers, "heavy": int((kinds == "heavy").sum())}
    return {"customers": customers, "products": products, "orders": orders,
            "order_items": items}, facts


def add_mess(rng, tables):
    """Add realistic flaws to the clean tables. Returns (messy_tables, manifest)."""
    customers = tables["customers"].copy()
    products = tables["products"].copy()
    orders = tables["orders"].copy()
    items = tables["order_items"].copy()
    manifest = []

    def note(table, dimension, issue, rows):
        manifest.append({"table": table, "dimension": dimension, "issue": issue,
                         "rows_added": int(rows)})

    # ===== orders =====  (each flaw uses its own rows, so counts are exact)
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
    pool = rng.choice(len(orders), 60 + 8 + 120 + 90 + 150 + 12, replace=False)
    at = 0

    rows = pool[at:at + 60]; at += 60
    orders.loc[rows, "order_date"] = orders.loc[rows, "order_date"].str.replace("-", "/")
    note("orders", "Consistency", "order_date written as YYYY/MM/DD instead of YYYY-MM-DD", len(rows))

    rows = pool[at:at + 8]; at += 8
    orders.loc[rows, "order_date"] = rng.choice(["2027-01-15", "2027-02-20", "2027-03-10"], len(rows))
    note("orders", "Timeliness", "order_date in 2027, after the data was extracted", len(rows))

    rows = pool[at:at + 120]; at += 120
    orders.loc[rows[:40], "branch"] = orders.loc[rows[:40], "branch"].str.upper()
    orders.loc[rows[40:80], "branch"] = orders.loc[rows[40:80], "branch"].str.lower()
    orders.loc[rows[80:], "branch"] = orders.loc[rows[80:], "branch"] + " "
    note("orders", "Consistency", "branch in capitals, lower case or with a trailing space", len(rows))

    rows = pool[at:at + 90]; at += 90
    orders.loc[rows[:45], "channel"] = orders.loc[rows[:45], "channel"].str.lower()
    orders.loc[rows[45:], "channel"] = orders.loc[rows[45:], "channel"].str.upper()
    note("orders", "Consistency", "channel in lower case or capitals", len(rows))

    rows = pool[at:at + 150]; at += 150
    orders.loc[rows, "payment_method"] = None
    note("orders", "Completeness", "payment_method missing", len(rows))

    mpesa_rows = orders.index[orders["payment_method"] == "M-Pesa"]
    rows = rng.choice(mpesa_rows, 70, replace=False)
    orders.loc[rows[:35], "payment_method"] = orders.loc[rows[:35], "payment_method"].str.replace("-", "")
    orders.loc[rows[35:], "payment_method"] = orders.loc[rows[35:], "payment_method"].str.upper()
    note("orders", "Consistency", "M-Pesa written as 'MPesa' or 'M-PESA'", len(rows))

    rows = pool[at:at + 12]; at += 12
    orders.loc[rows, "customer_id"] = "C99999"
    note("orders", "Consistency", "customer_id C99999 is not in the customers table", len(rows))

    # repeated rows are copies, so they also repeat any flaw the original had
    exact = orders.iloc[rng.choice(len(orders), 40, replace=False)]
    note("orders", "Uniqueness", "exact copies of existing order rows added", len(exact))
    conflict = orders.iloc[rng.choice(len(orders), 8, replace=False)].copy()
    conflict["branch"] = np.where(conflict["branch"].str.strip().str.title() == "Nairobi",
                                  "Mombasa", "Nairobi")
    note("orders", "Uniqueness", "same order_id added again with a DIFFERENT branch", len(conflict))
    orders = pd.concat([orders, exact, conflict], ignore_index=True)

    # ===== order_items =====
    pool = rng.choice(len(items), 14 + 30 + 10 + 6 + 25, replace=False)
    at = 0
    rows = pool[at:at + 14]; at += 14
    items.loc[rows, "quantity"] = -1
    note("order_items", "Validity", "quantity of -1", len(rows))
    rows = pool[at:at + 30]; at += 30
    items.loc[rows, "unit_price"] = None
    note("order_items", "Completeness", "unit_price missing (can be recovered from products)", len(rows))
    rows = pool[at:at + 10]; at += 10
    items.loc[rows, "product_id"] = "P999"
    note("order_items", "Consistency", "product_id P999 is not in the products table", len(rows))
    rows = pool[at:at + 6]; at += 6
    items.loc[rows, "discount_pct"] = 150
    note("order_items", "Validity", "discount_pct of 150 (impossible)", len(rows))
    rows = pool[at:at + 25]; at += 25
    items.loc[rows, "quantity"] = 25
    note("order_items", "Accuracy", "quantity of 25 on one line (implausible; flag, not delete)", len(rows))

    # ===== customers =====
    customers["signup_date"] = customers["signup_date"].dt.strftime("%Y-%m-%d")
    pool = rng.choice(len(customers), 150 + 90 + 60, replace=False)
    at = 0
    rows = pool[at:at + 150]; at += 150
    phone = customers.loc[rows, "phone"]
    customers.loc[rows[:50], "phone"] = "+254" + phone[:50].str[1:]
    customers.loc[rows[50:100], "phone"] = phone[50:100].str[:4] + " " + phone[50:100].str[4:7] + " " + phone[50:100].str[7:]
    customers.loc[rows[100:], "phone"] = "254" + phone[100:].str[1:]
    note("customers", "Consistency", "phone written as +254..., 254... or with spaces", len(rows))
    rows = pool[at:at + 90]; at += 90
    customers.loc[rows, "town"] = None
    note("customers", "Completeness", "town missing", len(rows))
    rows = pool[at:at + 60]; at += 60
    customers.loc[rows, "phone"] = None
    note("customers", "Completeness", "phone missing", len(rows))

    repeats = customers.iloc[rng.choice(len(customers), 25, replace=False)]
    note("customers", "Uniqueness", "exact copies of existing customer rows added", len(repeats))
    customers = pd.concat([customers, repeats], ignore_index=True)

    messy = {"customers": customers, "products": products, "orders": orders, "order_items": items}
    return messy, pd.DataFrame(manifest)


def main():
    rng = np.random.default_rng(SEED)
    clean, facts = make_clean_tables(rng)
    messy, manifest = add_mess(np.random.default_rng(SEED + 1), clean)

    # facts about the CLEAN data, recorded in the answer key
    items = clean["order_items"]
    value = items["quantity"] * items["unit_price"] * (1 - items["discount_pct"] / 100)
    order_value = value.groupby(items["order_id"]).sum()
    channel = clean["orders"].set_index("order_id")["channel"]
    online = order_value[channel[order_value.index] == "Online"].mean()
    instore = order_value[channel[order_value.index] == "In-store"].mean()
    extra = pd.DataFrame([
        {"table": "-", "dimension": "Planted effect", "rows_added": 0,
         "issue": f"online / in-store mean order value = {online / instore:.2f} (before mess)"},
        {"table": "customers", "dimension": "Planted behaviour", "rows_added": facts["stoppers"],
         "issue": "heavy/regular customers who stop buying part-way (the 'at risk' pool)"},
        {"table": "customers", "dimension": "Planted behaviour", "rows_added": facts["heavy"],
         "issue": "heavy repeat customers (expected to dominate revenue)"},
    ])
    manifest = pd.concat([manifest, extra], ignore_index=True)

    for name, df in messy.items():
        df.to_csv(f"{OUT_DIR}/{name}.csv", index=False)
    manifest.to_csv(f"{OUT_DIR}/mess_manifest.csv", index=False)

    print("Wrote to", OUT_DIR)
    for name, df in messy.items():
        print(f"  {name:12s} {len(df):>7,} rows")


main()
