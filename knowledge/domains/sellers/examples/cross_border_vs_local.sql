-- Question: How do cross-border shops compare with local ones on sales, delivery and return requests?
-- Verified: 2026-12-28. Orders, GMV and of_which_not_cancelled match the platform's own cross-border report.
-- Orders of three complete months, ending a month before the running one so that parcels and requests have had time.
-- Return requests are counted over all confirmed orders: an order returned in full ends as cancelled, so leaving
-- cancelled orders out would hide most requests.

WITH bounds AS (
    SELECT date_trunc('month', max(last_order_date)) AS running_month FROM dim_buyers
),

requests AS (
    SELECT order_id FROM fct_returns GROUP BY order_id
)

SELECT
    s.is_cross_border,
    sum(CASE WHEN o.is_cancelled THEN 0 ELSE 1 END) AS orders,
    round(sum(CASE WHEN o.is_cancelled THEN 0 ELSE o.items_amount_usd END)) AS gmv_usd,
    round(avg(CASE WHEN NOT o.is_cancelled THEN sh.days_in_transit END), 2) AS average_days_in_transit,
    round(sum(CASE WHEN NOT o.is_cancelled AND sh.is_on_time THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN NOT o.is_cancelled AND sh.is_delivered THEN 1 ELSE 0 END), 0), 4) AS on_time_delivery_rate,
    count(r.order_id) AS orders_with_request,
    sum(CASE WHEN r.order_id IS NOT NULL AND NOT o.is_cancelled THEN 1 ELSE 0 END) AS of_which_not_cancelled,
    round(count(r.order_id) / count(*), 4) AS return_request_rate
FROM fct_orders AS o
INNER JOIN dim_shops AS s ON s.shop_id = o.shop_id
CROSS JOIN bounds AS b
LEFT JOIN fct_shipments AS sh ON sh.order_id = o.order_id
LEFT JOIN requests AS r ON r.order_id = o.order_id
WHERE o.is_confirmed
    AND o.order_date >= date_sub(b.running_month, INTERVAL 4 MONTH)
    AND o.order_date < date_sub(b.running_month, INTERVAL 1 MONTH)
GROUP BY 1
ORDER BY 1
