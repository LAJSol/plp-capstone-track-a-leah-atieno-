"""Reusable cleaning pipeline for the Duka Electronics capstone (Track A).

Save this file as  src/cleaning.py.  It needs only pandas, hashlib and sqlite3.

Five functions:
    load_raw(folder)               read the four raw CSV files into a dict of DataFrames
    audit_data(tables)             measure the RAW data against the six quality dimensions
    clean_duka_data(tables, salt)  clean the data; returns (clean_tables, log)
    write_to_sqlite(clean, path)   save the clean tables into a SQLite database
    ensure_database()              build the database if it is missing (used by notebooks 02 and 03)

Rules (the same ones as the course's "Reusable Cleaning Pipeline"):
  * never overwrite the raw data: work on copies
  * every step adds a line to the log saying what was done and how many rows it touched
  * when a value might be genuine, FLAG it instead of deleting it
  * personal fields are removed or pseudonymised (see data/README.md, section 5)
"""

import hashlib
import sqlite3

import pandas as pd

AS_OF = "2026-06-30"            # the data was extracted on this date: later dates are impossible
BRANCHES = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"]
CHANNELS = ["In-store", "Online", "Phone order"]
PAYMENTS = ["M-Pesa", "Cash", "Card", "Bank transfer"]
QTY_LIMIT = 10                  # more units than this on one line is flagged for review

# Spelling fixes: keys are lower-case with hyphens turned into spaces
CHANNEL_MAP = {"in store": "In-store", "online": "Online", "phone order": "Phone order"}
PAYMENT_MAP = {"m pesa": "M-Pesa", "mpesa": "M-Pesa", "cash": "Cash", "card": "Card",
               "bank transfer": "Bank transfer"}


def load_raw(folder="data/raw"):
    """Read the four raw CSV files into a dictionary of DataFrames."""
    names = ["customers", "products", "orders", "order_items"]
    return {name: pd.read_csv(f"{folder}/{name}.csv") for name in names}


def ensure_database(db_path="../data/duka.db", raw_folder="../data/raw", salt="demo-salt-not-secret"):
    """Make sure the SQLite database exists; build it from the raw files if it does not.

    Notebooks 02 and 03 call this first. The database is not committed to the repository,
    and in Google Colab every notebook starts on a fresh computer, so a notebook cannot
    assume that notebook 01 has already been run. Returns a short message.
    """
    try:
        open(db_path).close()
        return f"Found the existing database {db_path}"
    except FileNotFoundError:
        clean, log = clean_duka_data(load_raw(raw_folder), salt)
        write_to_sqlite(clean, db_path)
        return f"Built {db_path} from the raw files ({len(log)} cleaning steps)"


def pseudonymise(value, salt):
    """Return a short, irreversible key for an identifier (same idea as Section 3.23)."""
    if pd.isna(value):
        return None
    return hashlib.sha256((salt + value).encode()).hexdigest()[:10]


# ---------------------------------------------------------------------------
# 1. AUDIT: measure the problems, change nothing
# ---------------------------------------------------------------------------
def audit_data(tables):
    """Count problems in the RAW tables under each of the six dimensions.

    Returns a DataFrame with one row per check: dimension, table, check,
    rows_affected and pct_of_table.
    """
    customers = tables["customers"]
    products = tables["products"]
    orders = tables["orders"]
    items = tables["order_items"]

    cutoff = pd.to_datetime(AS_OF)
    order_dates = pd.to_datetime(orders["order_date"].str.replace("/", "-"), errors="coerce")
    signup_dates = pd.to_datetime(customers["signup_date"], errors="coerce")
    list_price = items["product_id"].map(products.set_index("product_id")["list_price"])
    exact_copy = orders.duplicated()

    checks = [
        # Completeness: is anything missing?
        ("Completeness", "orders", "payment_method missing", orders["payment_method"].isna().sum()),
        ("Completeness", "customers", "town missing", customers["town"].isna().sum()),
        ("Completeness", "customers", "phone missing", customers["phone"].isna().sum()),
        ("Completeness", "order_items", "unit_price missing", items["unit_price"].isna().sum()),

        # Validity: do values follow the rules?
        ("Validity", "order_items", "quantity zero or negative", (items["quantity"] <= 0).sum()),
        ("Validity", "order_items", "discount_pct outside 0-100",
         ((items["discount_pct"] < 0) | (items["discount_pct"] > 100)).sum()),
        ("Validity", "orders", "order_date cannot be read as a date", order_dates.isna().sum()),

        # Accuracy: is it believable, and does it agree with the products table?
        ("Accuracy", "order_items", f"quantity above {QTY_LIMIT} on one line",
         (items["quantity"] > QTY_LIMIT).sum()),
        ("Accuracy", "order_items", "unit_price differs from products.list_price",
         (items["unit_price"].notna() & list_price.notna() & (items["unit_price"] != list_price)).sum()),

        # Consistency: same thing written the same way, and links that work
        ("Consistency", "orders", "branch not one of the five standard names",
         (~orders["branch"].isin(BRANCHES)).sum()),
        ("Consistency", "orders", "channel not one of the standard spellings",
         (~orders["channel"].isin(CHANNELS)).sum()),
        ("Consistency", "orders", "payment_method not a standard spelling",
         (orders["payment_method"].notna() & ~orders["payment_method"].isin(PAYMENTS)).sum()),
        ("Consistency", "orders", "order_date written with / instead of -",
         orders["order_date"].str.contains("/").sum()),
        ("Consistency", "customers", "phone not in the 10-digit 07... form",
         (customers["phone"].notna() & (customers["phone"].str.len() != 10)).sum()),
        ("Consistency", "orders", "customer_id not found in customers",
         (~orders["customer_id"].isin(customers["customer_id"])).sum()),
        ("Consistency", "order_items", "product_id not found in products",
         (~items["product_id"].isin(products["product_id"])).sum()),
        ("Consistency", "order_items", "order_id not found in orders",
         (~items["order_id"].isin(orders["order_id"])).sum()),

        # Uniqueness: is each thing recorded once?
        ("Uniqueness", "orders", "exact copies of another order row", exact_copy.sum()),
        ("Uniqueness", "orders", "repeated order_id that is not an exact copy",
         (orders.duplicated(subset=["order_id"]) & ~exact_copy).sum()),
        ("Uniqueness", "customers", "repeated customer_id",
         customers.duplicated(subset=["customer_id"]).sum()),
        ("Uniqueness", "order_items", "repeated item_id", items.duplicated(subset=["item_id"]).sum()),

        # Timeliness: are the dates possible for when the data was extracted?
        ("Timeliness", "orders", f"order_date after {AS_OF}", (order_dates > cutoff).sum()),
        ("Timeliness", "customers", f"signup_date after {AS_OF}", (signup_dates > cutoff).sum()),
    ]
    audit = pd.DataFrame(checks, columns=["dimension", "table", "check", "rows_affected"])
    sizes = {name: len(df) for name, df in tables.items()}
    audit["pct_of_table"] = (100 * audit["rows_affected"] / audit["table"].map(sizes)).round(2)
    return audit


# ---------------------------------------------------------------------------
# 2. CLEAN: fix the problems, log every step
# ---------------------------------------------------------------------------
def clean_duka_data(tables, salt):
    """Clean the four raw tables. Returns (clean_tables, log).

    salt: secret text mixed into the customer_id hash. Keep the real salt out of the
    repository (see the notebook). The salt itself is never written to the log.
    """
    customers = tables["customers"].copy()          # copies: the raw data is never changed
    products = tables["products"].copy()
    orders = tables["orders"].copy()
    items = tables["order_items"].copy()
    log = []

    # ===== customers =====
    n = len(customers)
    customers = customers.drop_duplicates(subset=["customer_id"])
    log.append(f"customers: removed {n - len(customers)} repeated customer_id rows (kept the first)")

    customers["town"] = customers["town"].str.strip().str.title()
    n_missing = customers["town"].isna().sum()
    customers["town"] = customers["town"].fillna("Unknown")
    log.append(f"customers: labelled {n_missing} missing towns 'Unknown' (kept, not guessed)")

    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")
    log.append(f"customers: converted signup_date to dates ({customers['signup_date'].isna().sum()} unreadable)")

    customers = customers.drop(columns=["full_name", "phone"])
    log.append("customers: removed full_name and phone (personal data no question needs)")

    # ===== products =====
    products["product_name"] = products["product_name"].str.strip()
    products["category"] = products["category"].str.strip()
    log.append(f"products: trimmed text, no other fixes needed ({len(products)} rows)")

    # ===== orders =====
    fixed_text = [
        ("branch", orders["branch"].str.strip().str.title()),
        ("channel", orders["channel"].str.strip().str.lower().str.replace("-", " ").map(CHANNEL_MAP)),
        ("payment_method", orders["payment_method"].str.strip().str.lower()
         .str.replace("-", " ").map(PAYMENT_MAP)),
    ]
    for column, fixed in fixed_text:
        changed = (orders[column].fillna("") != fixed.fillna("")).sum()
        orders[column] = fixed
        log.append(f"orders: standardised the spelling of {changed} {column} values")

    n_slash = orders["order_date"].str.contains("/").sum()
    orders["order_date"] = pd.to_datetime(orders["order_date"].str.replace("/", "-"), errors="coerce")
    log.append(f"orders: converted order_date to dates ({n_slash} had / separators, "
               f"{orders['order_date'].isna().sum()} unreadable)")

    n = len(orders)
    orders = orders.drop_duplicates()
    log.append(f"orders: removed {n - len(orders)} exact duplicate rows "
               "(after fixing spelling and dates, so copies that only differed in format are caught)")

    n = len(orders)
    orders = orders.drop_duplicates(subset=["order_id"])
    log.append(f"orders: removed {n - len(orders)} rows repeating an order_id with a different branch "
               "(cannot tell which is right, so kept the first/original)")

    n_missing = orders["payment_method"].isna().sum()
    orders["payment_method"] = orders["payment_method"].fillna("Unknown")
    log.append(f"orders: labelled {n_missing} missing payment_method values 'Unknown' (orders kept)")

    unknown_customer = ~orders["customer_id"].isin(customers["customer_id"])
    orders.loc[unknown_customer, "customer_id"] = None
    log.append(f"orders: blanked {unknown_customer.sum()} customer_id values not found in customers "
               "(sales kept for revenue, excluded from customer-level work such as RFM)")

    # ===== order_items =====
    list_price = products.set_index("product_id")["list_price"]
    n_missing = items["unit_price"].isna().sum()
    items["unit_price"] = items["unit_price"].fillna(items["product_id"].map(list_price))
    n_left = items["unit_price"].isna().sum()
    log.append(f"order_items: recovered {n_missing - n_left} of {n_missing} missing unit_price values "
               "from products.list_price")

    n = len(items)
    items = items[items["unit_price"].notna()].copy()
    log.append(f"order_items: removed {n - len(items)} lines whose price could not be recovered")

    n = len(items)
    items = items[items["quantity"] > 0].copy()
    log.append(f"order_items: removed {n - len(items)} lines with zero or negative quantity "
               "(this data has no returns, so they are invalid)")

    items["qty_outlier"] = items["quantity"] > QTY_LIMIT
    log.append(f"order_items: FLAGGED {items['qty_outlier'].sum()} lines with more than {QTY_LIMIT} units "
               "in qty_outlier but kept them (could be a genuine bulk order; report results with and without)")

    bad_discount = (items["discount_pct"] < 0) | (items["discount_pct"] > 100)
    items["discount_fixed"] = bad_discount
    items.loc[bad_discount, "discount_pct"] = 0
    log.append(f"order_items: set {bad_discount.sum()} impossible discounts to 0 and flagged them "
               "in discount_fixed (true value unknown; immaterial)")

    unknown_product = ~items["product_id"].isin(products["product_id"])
    if unknown_product.any():
        unknown = pd.DataFrame({"product_id": items.loc[unknown_product, "product_id"].unique(),
                                "product_name": "Unknown product", "category": "Unknown",
                                "cost_price": float("nan"), "list_price": float("nan")})
        products = pd.concat([products, unknown], ignore_index=True)
    log.append(f"order_items: kept {unknown_product.sum()} lines with a product_id not in products and "
               "added an 'Unknown product' row so joins keep them (cost and margin unknown)")

    items["line_revenue"] = (items["quantity"] * items["unit_price"]
                             * (1 - items["discount_pct"] / 100)).round(2)
    log.append("order_items: added line_revenue = quantity x unit_price x (1 - discount_pct / 100)")

    # ===== across tables =====
    future = orders["order_date"] > pd.to_datetime(AS_OF)
    on_future_orders = items["order_id"].isin(orders.loc[future, "order_id"])
    lost = items.loc[on_future_orders, "line_revenue"].sum()
    orders = orders[~future]
    items = items[~on_future_orders]
    log.append(f"orders: removed {future.sum()} orders dated after {AS_OF} (impossible dates) and their "
               f"{on_future_orders.sum()} lines (KES {lost:,.0f})")

    items = items[items["order_id"].isin(orders["order_id"])]

    # ===== pseudonymise (after every link between tables has been checked) =====
    customers["customer_id"] = customers["customer_id"].apply(pseudonymise, salt=salt)
    orders["customer_id"] = orders["customer_id"].apply(pseudonymise, salt=salt)
    log.append("customers and orders: replaced customer_id with a salted hash "
               "(same salt in both tables, so joins still work)")

    links_ok = (orders["customer_id"].dropna().isin(customers["customer_id"]).all()
                and items["order_id"].isin(orders["order_id"]).all()
                and items["product_id"].isin(products["product_id"]).all())
    log.append("check: every order, line and product link resolves: " + ("PASSED" if links_ok else "FAILED"))

    clean = {"customers": customers.reset_index(drop=True),
             "products": products.reset_index(drop=True),
             "orders": orders.reset_index(drop=True),
             "order_items": items.reset_index(drop=True)}
    return clean, log


# ---------------------------------------------------------------------------
# 3. LOAD into SQLite
# ---------------------------------------------------------------------------
def write_to_sqlite(clean, db_path="data/duka.db"):
    """Write each clean table into a SQLite database file.

    if_exists="replace" lets you re-run the notebook: without it pandas refuses to
    overwrite a table that already exists. Dates are saved as YYYY-MM-DD text.
    """
    conn = sqlite3.connect(db_path)
    for name, table in clean.items():
        out = table.copy()
        for column in out.columns:
            if "date" in column:
                out[column] = out[column].dt.strftime("%Y-%m-%d")
        out.to_sql(name, conn, if_exists="replace", index=False)
    conn.close()
    return list(clean)
