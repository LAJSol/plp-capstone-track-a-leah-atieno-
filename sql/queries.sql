-- =====================================================================
-- Duka Electronics: SQL analysis (SQLite)
-- Database: data/duka.db, created by notebooks/01_cleaning.ipynb
--
-- Tables
--   customers(customer_id, town, signup_date)
--   products(product_id, product_name, category, cost_price, list_price)
--   orders(order_id, customer_id, order_date, branch, channel, payment_method)
--   order_items(item_id, order_id, product_id, quantity, unit_price, discount_pct,
--               qty_outlier, discount_fixed, line_revenue)
--
-- Conventions used in every query
--   * revenue = line_revenue = quantity x unit_price x (1 - discount_pct / 100)
--   * qty_outlier = 1 marks the 25 bulk lines flagged in notebook 01. They are
--     EXCLUDED here (qty_outlier = 0) so that SQL matches notebooks 02 and 03.
--   * the data runs from 2025-01-01 to 2026-06-30, so every month is complete.
--   * some orders have a NULL customer_id (unknown customer): they count for
--     revenue but are left out of customer-level queries.
-- =====================================================================


-- =====================================================================
-- Q1. Which branches earn the most, and how big is the average order?
-- Question 2 of the brief (mix). Uses a JOIN and GROUP BY.
-- Method: join order lines to orders to get the branch; revenue is summed
--         per branch; AOV (average order value) = revenue / distinct orders.
-- =====================================================================
SELECT o.branch,
       COUNT(DISTINCT o.order_id)                      AS orders,
       ROUND(SUM(i.line_revenue) / 1000000.0, 1)       AS revenue_million_kes,
       ROUND(SUM(i.line_revenue) * 1.0
             / COUNT(DISTINCT o.order_id), 0)          AS aov_kes
FROM order_items AS i
JOIN orders      AS o ON o.order_id = i.order_id
WHERE i.qty_outlier = 0
GROUP BY o.branch
ORDER BY revenue_million_kes DESC;


-- =====================================================================
-- Q2. Which products are the real revenue drivers?
-- Question 2 of the brief (mix). Uses JOIN, GROUP BY and HAVING.
-- Method: HAVING keeps only products that earn at least KES 5 million in total,
--         so the list shows the products that matter. HAVING filters AFTER
--         grouping; WHERE could not do this because it runs before the totals
--         exist. (The product count of order lines is shown alongside revenue.)
-- Margin = revenue minus (quantity x cost price), as a share of revenue.
-- =====================================================================
SELECT p.product_name,
       p.category,
       COUNT(*)                                                    AS order_lines,
       ROUND(SUM(i.line_revenue) / 1000000.0, 1)                   AS revenue_million_kes,
       ROUND(100.0 * (SUM(i.line_revenue) - SUM(i.quantity * p.cost_price))
             / SUM(i.line_revenue), 1)                             AS margin_pct
FROM order_items AS i
JOIN products    AS p ON p.product_id = i.product_id
WHERE i.qty_outlier = 0
  AND p.cost_price IS NOT NULL
GROUP BY p.product_name, p.category
HAVING SUM(i.line_revenue) >= 5000000
ORDER BY revenue_million_kes DESC;


-- =====================================================================
-- Q3. How has revenue moved month by month?
-- Question 1 of the brief (growth). Uses a CTE and the window functions
-- LAG (previous month) and SUM() OVER (running total).
-- Method: the CTE totals revenue per month with strftime; LAG looks one
--         row back so each month can be compared with the one before it.
-- =====================================================================
WITH monthly AS (
    SELECT strftime('%Y-%m', o.order_date) AS month,
           SUM(i.line_revenue)             AS revenue
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id = i.order_id
    WHERE i.qty_outlier = 0
    GROUP BY strftime('%Y-%m', o.order_date)
)
SELECT month,
       ROUND(revenue / 1000000.0, 1)                                       AS revenue_million_kes,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1)                      AS mom_growth_pct,
       ROUND(SUM(revenue) OVER (ORDER BY month) / 1000000.0, 1)            AS running_total_million_kes
FROM monthly
ORDER BY month;


-- =====================================================================
-- Q4. Which branches grew fastest: first half of 2026 against first half of 2025?
-- Question 2 of the brief (which regions drive growth). Uses JOIN, CASE WHEN
-- inside SUM (conditional totals) and a RANK() window function.
-- Method: one pass over the data adds up each half-year in its own column;
--         growth % compares them; RANK orders the branches by growth.
-- =====================================================================
WITH half_years AS (
    SELECT o.branch,
           SUM(CASE WHEN o.order_date BETWEEN '2025-01-01' AND '2025-06-30'
                    THEN i.line_revenue ELSE 0 END) AS h1_2025,
           SUM(CASE WHEN o.order_date BETWEEN '2026-01-01' AND '2026-06-30'
                    THEN i.line_revenue ELSE 0 END) AS h1_2026
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id = i.order_id
    WHERE i.qty_outlier = 0
    GROUP BY o.branch
)
SELECT branch,
       ROUND(h1_2025 / 1000000.0, 1)                           AS h1_2025_million_kes,
       ROUND(h1_2026 / 1000000.0, 1)                           AS h1_2026_million_kes,
       ROUND(100.0 * (h1_2026 - h1_2025) / h1_2025, 1)         AS growth_pct,
       RANK() OVER (ORDER BY (h1_2026 - h1_2025) / h1_2025 DESC) AS growth_rank
FROM half_years
ORDER BY growth_rank;


-- =====================================================================
-- Q5. What are each branch's top three products?
-- Question 2 of the brief (mix). Uses a window function with PARTITION BY.
-- Method: RANK() restarts for every branch (PARTITION BY branch), so the
--         product ranked 1 is the best seller in THAT branch. The outer
--         query keeps ranks 1 to 3. (A window result cannot be filtered in
--         the same query, which is why it sits inside a CTE.)
-- =====================================================================
WITH branch_product AS (
    SELECT o.branch,
           p.product_name,
           SUM(i.line_revenue) AS revenue,
           RANK() OVER (PARTITION BY o.branch ORDER BY SUM(i.line_revenue) DESC) AS rank_in_branch
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id   = i.order_id
    JOIN products    AS p ON p.product_id = i.product_id
    WHERE i.qty_outlier = 0
    GROUP BY o.branch, p.product_name
)
SELECT branch,
       rank_in_branch,
       product_name,
       ROUND(revenue / 1000000.0, 1) AS revenue_million_kes
FROM branch_product
WHERE rank_in_branch <= 3
ORDER BY branch, rank_in_branch;


-- =====================================================================
-- Q6. How concentrated is revenue among customers?
-- Question 3 of the brief (customer value). Uses the window function NTILE.
-- Method: total each known customer's spend, then NTILE(4) cuts customers
--         into four equal-sized groups by spend (quartile 4 = biggest spenders).
--         Customers with an unknown id (NULL) are left out.
-- =====================================================================
WITH customer_spend AS (
    SELECT o.customer_id,
           SUM(i.line_revenue) AS spend
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id = i.order_id
    WHERE i.qty_outlier = 0
      AND o.customer_id IS NOT NULL
    GROUP BY o.customer_id
),
quartiles AS (
    SELECT customer_id, spend,
           NTILE(4) OVER (ORDER BY spend) AS spend_quartile
    FROM customer_spend
)
SELECT spend_quartile,
       COUNT(*)                                                  AS customers,
       ROUND(SUM(spend) / 1000000.0, 1)                          AS revenue_million_kes,
       ROUND(100.0 * SUM(spend) / (SELECT SUM(spend) FROM customer_spend), 1) AS share_of_revenue_pct
FROM quartiles
GROUP BY spend_quartile
ORDER BY spend_quartile DESC;


-- =====================================================================
-- Q7. Which frequent customers have gone quiet?
-- Question 4 of the brief (at risk). Uses JOIN, GROUP BY and HAVING.
-- Definition used in this project: a customer is LAPSING if they placed at
--   least 4 orders but their latest order is more than 180 days before the
--   end of the data (30 June 2026), i.e. before 2026-01-01.
-- Method: HAVING applies BOTH tests to each customer's totals. The query
--         returns the size of the group and what they spent while active.
-- =====================================================================
WITH customer_history AS (
    SELECT o.customer_id,
           COUNT(DISTINCT o.order_id) AS orders,
           MAX(o.order_date)          AS last_order,
           SUM(i.line_revenue)        AS lifetime_spend
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id = i.order_id
    WHERE i.qty_outlier = 0
      AND o.customer_id IS NOT NULL
    GROUP BY o.customer_id
    HAVING COUNT(DISTINCT o.order_id) >= 4
       AND MAX(o.order_date) < date('2026-06-30', '-180 day')
)
SELECT COUNT(*)                                  AS lapsing_customers,
       ROUND(AVG(orders), 1)                     AS avg_orders_before_lapsing,
       ROUND(SUM(lifetime_spend) / 1000000.0, 1) AS lifetime_spend_million_kes,
       ROUND(AVG(lifetime_spend), 0)             AS avg_lifetime_spend_kes
FROM customer_history;


-- =====================================================================
-- Q8. Do online orders differ in value from in-store orders?
-- Question 5 of the brief (channel). Uses a CTE, JOIN and GROUP BY.
-- Method: the CTE first turns order lines into one value per ORDER;
--         averaging those gives AOV by channel. COUNT(*) counts orders, not
--         lines. The statistical test on this difference is in notebook 03.
-- =====================================================================
WITH order_value AS (
    SELECT o.order_id,
           o.channel,
           SUM(i.line_revenue) AS value
    FROM order_items AS i
    JOIN orders      AS o ON o.order_id = i.order_id
    WHERE i.qty_outlier = 0
    GROUP BY o.order_id, o.channel
)
SELECT channel,
       COUNT(*)              AS orders,
       ROUND(AVG(value), 0)  AS aov_kes,
       ROUND(MIN(value), 0)  AS smallest_order_kes,
       ROUND(MAX(value), 0)  AS largest_order_kes
FROM order_value
GROUP BY channel
ORDER BY aov_kes DESC;
