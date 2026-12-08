# Data: Duka Electronics (synthetic)

Save this file in the repository as `data/README.md`.

## 1. Source, licence and date accessed

| Item               | Detail                                                                                                                                                     |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Source**         | Synthetic data created by the script `src/generate_duka_extended.py` in this repository. No real customers, transactions or company records are used.      |
| **Based on**       | The Duka Electronics generator from Assignment 3 (seed 2026, one table of 1,000 orders), extended here into four related tables. Original generator: \*\*. |
| **Seed**           | 2027 (the same seed gives identical files on every computer).                                                                                              |
| **Date generated** | _2026-12-07_                                                                                                                                               |
| **Period covered** | Orders from 1 January 2025 to 30 June 2026. Customers signed up from January 2023 onwards.                                                                 |
| **Licence**        | The data is sythentic. No licence is stated in the course material, but the Assignment 3 generator it extends came from the course brief.                  |

## 2. How to get the data

The generator is in `src/generate_duka_extended.py`. The raw files it writes are small (about 1.5 MB in total),
so they are also committed in `data/raw/`, and a reviewer can load them without running anything.
To re-create them from the repository root:

```sh
pip install -r requirements.txt
# make sure the folder data/raw exists, then:
python src/generate_duka_extended.py
```

This writes `customers.csv`, `products.csv`, `orders.csv` and `order_items.csv` into `data/raw/`.
It also writes `mess_manifest.csv`, an answer key listing every quality problem added to the data.
That file is **not committed** (it is listed in `.gitignore`), so the audit in the notebook has to find the problems on its own.

## 3. Tables and their grain

The **grain** is what one row represents.

| Table         | Grain (one row per...)       | Rows in the raw file | Key columns                         |
| ------------- | ---------------------------- | -------------------- | ----------------------------------- |
| `customers`   | customer                     | 3,025                | `customer_id`                       |
| `products`    | product                      | 12                   | `product_id`                        |
| `orders`      | order                        | 10,958               | `order_id`, `customer_id`           |
| `order_items` | product line within an order | 27,296               | `item_id`, `order_id`, `product_id` |

Relationships: `orders.customer_id` → `customers.customer_id`; `order_items.order_id` → `orders.order_id`;
`order_items.product_id` → `products.product_id`.

The raw row counts are a little higher than the number of real customers (3,000) and orders (10,910)
because the raw files contain deliberate repeated rows. The audit in `notebooks/01_cleaning.ipynb` finds
and removes them.

## 4. Fields

| Table         | Column                                   | Meaning                             | Used in the analysis?              |
| ------------- | ---------------------------------------- | ----------------------------------- | ---------------------------------- |
| `customers`   | `customer_id`                            | Customer code (e.g. C00001)         | Yes (pseudonymised, see section 5) |
|               | `full_name`                              | Customer name (fake)                | **No: removed in cleaning**        |
|               | `phone`                                  | Customer phone (fake)               | **No: removed in cleaning**        |
|               | `town`                                   | Customer's home town                | Yes                                |
|               | `signup_date`                            | Date the customer joined            | Yes                                |
| `products`    | `product_id`, `product_name`, `category` | Product identity and category       | Yes                                |
|               | `cost_price`, `list_price`               | Unit cost and list price (KES)      | Yes                                |
| `orders`      | `order_id`                               | Order code                          | Yes                                |
|               | `customer_id`                            | Who placed the order                | Yes (pseudonymised)                |
|               | `order_date`                             | Date of the order                   | Yes                                |
|               | `branch`                                 | Branch that took the order          | Yes                                |
|               | `channel`                                | In-store, Online or Phone order     | Yes                                |
|               | `payment_method`                         | M-Pesa, Cash, Card or Bank transfer | Yes                                |
| `order_items` | `item_id`                                | Line code                           | Yes                                |
|               | `order_id`, `product_id`                 | Links to orders and products        | Yes                                |
|               | `quantity`, `unit_price`                 | Units and price per unit (KES)      | Yes                                |
|               | `discount_pct`                           | Percentage discount on the line     | Yes                                |

Cleaning adds three columns to `order_items`: `line_revenue`, `qty_outlier` and `discount_fixed`.
Revenue is derived as `quantity × unit_price × (1 − discount_pct / 100)`.

## 5. Ethics and Privacy Statement

**Is the data real?** No. All customers, names, phone numbers and purchases are randomly generated.
No real person's data was collected, scraped or copied. Phone numbers are random digit strings and could
match a real number by coincidence; none was taken from a real person. The data is handled as if it were
real on purpose, so that this project shows the privacy practice expected with real customer data
(the principles of the Kenya Data Protection Act 2019 taught in Week 3: data minimisation, pseudonymisation and aggregation).

**Personal or sensitive fields**

| Field                                   | Why it counts                                | What I did                                                                                                                 |
| --------------------------------------- | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `full_name`                             | Directly identifies a person                 | **Removed** during cleaning (data minimisation); never used in analysis or outputs                                         |
| `phone`                                 | Directly identifies and can contact a person | **Removed** during cleaning; never used in analysis or outputs                                                             |
| `customer_id`                           | Links all of one person's purchases together | **Pseudonymised** with a salted SHA-256 hash (first 10 characters), using the same salt in every table so joins still work |
| `town`, `signup_date`, purchase history | Could help single someone out when combined  | Kept for analysis, but only reported in aggregate (below)                                                                  |

**The salt.** The notebook reads the salt from a file called `salt.txt`, which is listed in `.gitignore`
and is not in the repository. If that file is missing (for example on a reviewer's fresh clone), the
notebook falls back to a public demonstration salt so that everything still runs. Because this data is
synthetic, that fallback protects no real person. With real customer data I would remove the fallback and
keep the salt secret.

**How published outputs avoid identifying individuals**

- Reports, the dashboard, slides and `stakeholder_summary.xlsx` show **segments and totals**, never one customer's record.
- No name, phone number or customer_id (hashed or not) appears in any published output.
- Groups smaller than **5 customers** are merged or suppressed, so a small branch-by-segment cell cannot point to one person.
- The cleaned SQLite database is not committed to the repository.

**Other considerations**

- Because the data is synthetic, findings reflect how the generator was designed and must not be presented as real market evidence. This is repeated in the executive summary's limitations.
- The raw files contain deliberately added quality problems (repeated rows, inconsistent spellings, missing values, invalid values). They are measured in the audit and recorded in the cleaning log, not hidden.

## 6. Known limitations of the data

- Synthetic: patterns such as seasonality, repeat buying and the online-versus-in-store gap come from the generator's design.
- No marketing spend, stock levels or returns, so impact estimates are revenue-based only.
- One currency (KES), one country, five branches.
