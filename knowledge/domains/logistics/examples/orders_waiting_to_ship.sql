-- Question: How many orders are waiting to be shipped now, and how many are past their deadline?
-- Verified: 2026-12-28. The orders counted have no row in fct_shipments.
-- "Now" is the time of the newest order in the data. Late parcels already picked up are not here: see is_late_shipment.

WITH latest AS (
    SELECT max(ordered_at) AS now_at FROM fct_orders
)

SELECT
    o.market_code,
    count(*) AS waiting,
    sum(CASE WHEN o.ship_by_at < l.now_at THEN 1 ELSE 0 END) AS overdue,
    round(sum(CASE WHEN o.ship_by_at < l.now_at THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS overdue_share,
    round(sum(o.items_amount_usd)) AS waiting_gmv_usd
FROM fct_orders AS o
CROSS JOIN latest AS l
WHERE o.order_status = 'to_ship'
GROUP BY 1
ORDER BY waiting DESC
