-- Question: What drove the change in GMV between the last two full months?
-- Verified: 2026-12-28. gmv_change_usd over all markets matches the platform's own monthly report.
-- GMV here leaves out cancelled orders. GMV = buyers x orders per buyer x average order value,
-- so the change in those three columns shows which one moved.

WITH months AS (
    SELECT
        date_trunc('month', max(order_date)) AS this_month
    FROM fct_orders
),
sales AS (
    SELECT
        o.market_code,
        o.order_date >= date_sub(m.this_month, INTERVAL 1 MONTH) AS is_last_month,
        count(DISTINCT o.user_id) AS buyers,
        count(*) AS orders,
        sum(o.items_amount_usd) AS gmv_usd
    FROM fct_orders o
    CROSS JOIN months m
    WHERE o.is_confirmed AND NOT o.is_cancelled
        AND o.order_date >= date_sub(m.this_month, INTERVAL 2 MONTH)
        AND o.order_date < m.this_month
    GROUP BY 1, 2
)
SELECT
    a.market_code,
    round(a.gmv_usd - b.gmv_usd) AS gmv_change_usd,
    round(a.gmv_usd / b.gmv_usd - 1, 4) AS gmv_change,
    round(a.buyers / b.buyers - 1, 4) AS buyers_change,
    round((a.orders / a.buyers) / (b.orders / b.buyers) - 1, 4) AS orders_per_buyer_change,
    round((a.gmv_usd / a.orders) / (b.gmv_usd / b.orders) - 1, 4) AS average_order_value_change
FROM sales a
JOIN sales b ON b.market_code = a.market_code AND NOT b.is_last_month
WHERE a.is_last_month
ORDER BY 2 DESC
