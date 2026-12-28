-- Question: Which categories sell most, and how did they change against the month before?
-- Verified: 2026-12-28. gmv_usd over all categories adds up to GMV in fct_orders for the month.
-- Do not add up orders over categories: an order with goods from two categories counts in both.
-- For return rates use the logistics example: this filter drops fully returned orders, which end as cancelled.
-- For brands, group by brand_name instead. Rows without a brand are about half of sales.

WITH months AS (
    SELECT date_trunc('month', max(order_date)) AS this_month FROM fct_orders
),
sales AS (
    SELECT
        c.level1_category_name,
        i.order_date >= date_sub(m.this_month, INTERVAL 1 MONTH) AS is_last_month,
        i.order_id,
        i.quantity,
        i.line_amount_usd
    FROM fct_order_items i
    CROSS JOIN months m
    LEFT JOIN dim_categories c ON c.category_id = i.category_id
    WHERE i.is_confirmed AND NOT i.is_cancelled
        AND i.order_date >= date_sub(m.this_month, INTERVAL 2 MONTH) AND i.order_date < m.this_month
)
SELECT
    level1_category_name,
    round(sum(if(is_last_month, line_amount_usd, 0))) AS gmv_usd,
    round(sum(if(is_last_month, line_amount_usd, 0)) / sum(if(is_last_month, 0, line_amount_usd)) - 1, 4) AS gmv_growth,
    count(DISTINCT if(is_last_month, order_id, NULL)) AS orders,
    sum(if(is_last_month, quantity, 0)) AS units_sold
FROM sales
GROUP BY 1
ORDER BY 2 DESC
