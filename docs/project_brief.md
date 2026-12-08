# Project Brief: Duka Electronics, Sales Growth and Customer Value

**Track:** A, Retail and E-commerce Performance
**Analyst:** Leah Atieno J. | **Data:** synthetic, from `src/generate_duka_extended.py` (seed 2027), extending the Assignment 3 Duka generator

## Stakeholder

The Head of Commercial at Duka Electronics, a Kenyan electronics retailer with five branches (Nairobi, Mombasa, Kisumu, Nakuru, Eldoret) selling in-store, online and by phone order. _(A fictional role. The data is synthetic.)_

## Business question

Where is Duka's revenue growing, and which customers and products should we protect and invest in to keep it growing?

## Decision it informs

Where to spend the next promotion and retention budget: which customer segments, which branches and channels, and which product categories.

## Analytical questions

1. **Growth:** How has monthly revenue changed from January 2025 to June 2026? How much of the pattern is seasonal (e.g. the Q4 peak) and how much is real growth?
2. **Mix:** Which branches, channels and product categories drive revenue and margin, and which are growing fastest?
3. **Customer value:** Who are our most valuable customers? Segment them with RFM (recency, frequency, monetary value) and measure each segment's share of revenue.
4. **At risk:** Which previously active, high-frequency customers have gone quiet, and how much revenue do they represent?
5. **Channel test:** Do online orders have a different average order value from in-store orders? _(Statistical test, with the effect size and a confidence interval reported, not just the p-value.)_

## Data (grain of each table)

- `customers`: one row per customer
- `products`: one row per product
- `orders`: one row per order
- `order_items`: one row per product line in an order

Roughly 3,000 customers, 10,900 orders and 27,300 order lines, with a date column on `orders`. The raw tables contain deliberate quality problems, which notebook 01 audits and cleans.

## How success will be measured

The analysis succeeds if it:

- names the top customer segments and their share of revenue;
- quantifies the revenue held by at-risk customers;
- reports whether online orders differ in value, with the size of the gap and a plain-language reading;
- ends with two or three specific, sized recommendations (e.g. "reactivating 10% of at-risk customers is worth about KES X");
- is reproducible: a reviewer can clone the repo, install `requirements.txt` and re-run every notebook in order.

## Limitations to state up front

- The data is synthetic, so findings reflect how the generator was designed and must not be presented as real market evidence.
- There are no costs beyond product cost price, no stock data and no marketing spend, so "impact" figures are revenue-based estimates.

**Status:** Scope and dataset approved by <instructor name> on <date>.
