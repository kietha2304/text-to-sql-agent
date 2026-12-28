-- Question: What led buyers to their orders in the last 30 full days, and what were those orders worth?
-- Verified: 2026-12-28. gmv_usd adds up to GMV in the platform's own daily report for the same days.
-- order_source describes the whole order. For sales credited to ads, use is_ad_attributed on fct_order_items.

WITH newest AS (
    SELECT max(order_date) AS today FROM fct_orders
)
SELECT
    o.order_source,
    count(*) AS orders,
    round(sum(o.items_amount_usd)) AS gmv_usd,
    round(sum(o.items_amount_usd) / sum(sum(o.items_amount_usd)) OVER (), 4) AS share_of_gmv,
    round(sum(o.items_amount_usd) / count(*), 2) AS average_order_value_usd
FROM fct_orders o
CROSS JOIN newest n
WHERE o.is_confirmed AND NOT o.is_cancelled
    AND o.order_date >= date_sub(n.today, INTERVAL 30 DAY) AND o.order_date < n.today
GROUP BY 1
ORDER BY 3 DESC
