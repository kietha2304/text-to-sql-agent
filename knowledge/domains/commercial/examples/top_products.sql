-- Question: Which products sold most in the last 30 full days, and how well do they convert?
-- Verified: 2026-12-28. Sales per product match fct_order_items for the same days.
-- Visitors are counted per day, so the conversion rate is per daily visitor.

WITH newest AS (
    SELECT max(order_date) AS today FROM fct_orders
),
sales AS (
    SELECT
        d.product_id,
        sum(d.sales_amount_usd) AS gmv_usd,
        sum(d.units_sold) AS units_sold,
        sum(d.orders) AS orders,
        sum(d.unique_visitors) AS daily_visitors
    FROM fct_product_daily d
    CROSS JOIN newest n
    WHERE d.activity_date >= date_sub(n.today, INTERVAL 30 DAY) AND d.activity_date < n.today
    GROUP BY 1
    ORDER BY 2 DESC
    LIMIT 20
)
SELECT
    p.product_id,
    p.product_title,
    p.market_code,
    p.level1_category_name,
    p.product_status,
    round(s.gmv_usd) AS gmv_usd,
    s.units_sold,
    s.orders,
    round(s.orders / nullif(s.daily_visitors, 0), 4) AS conversion_rate
FROM sales s
JOIN dim_products p ON p.product_id = s.product_id
ORDER BY 6 DESC
