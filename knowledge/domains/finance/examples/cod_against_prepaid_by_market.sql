-- Question: How does cash on delivery compare with prepaid in each market?
-- Verified: 2026-12-28. Matches the platform's own report on cash on delivery.
-- Confirmed orders, cancelled ones included, because a refused parcel ends as a cancelled order.
-- The three complete months before the newest complete one, so that nearly all orders have finished.

WITH latest AS (
    SELECT date_trunc('month', max(order_date)) AS this_month FROM fct_orders
)

SELECT
    o.market_code,
    CASE WHEN o.is_cod THEN 'cod' ELSE 'prepaid' END AS payment_kind,
    count(*) AS orders,
    round(sum(o.items_amount_usd) / nullif(count(*), 0), 2) AS average_order_value_usd,
    count(s.shipment_id) AS parcels,
    round(sum(CASE WHEN s.is_delivery_failed THEN 1 ELSE 0 END) / nullif(count(s.shipment_id), 0), 4) AS failed_delivery_rate,
    round(sum(CASE WHEN o.is_cancelled THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS cancellation_rate,
    round(sum(CASE WHEN o.is_completed THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS completion_rate
FROM fct_orders AS o
LEFT JOIN fct_shipments AS s ON s.order_id = o.order_id
CROSS JOIN latest AS l
WHERE o.is_confirmed
    AND o.order_date >= date_sub(l.this_month, INTERVAL 4 MONTH)
    AND o.order_date < date_sub(l.this_month, INTERVAL 1 MONTH)
GROUP BY 1, 2
ORDER BY 1, 2
