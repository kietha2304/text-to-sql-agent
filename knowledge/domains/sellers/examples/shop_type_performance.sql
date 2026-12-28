-- Question: How do standard, preferred and mall shops compare on sales and service?
-- Verified: 2026-12-28. Shops, orders and GMV match the platform's own report by shop type.
-- Last complete month. Shops are grouped by the type they have now. Late shipments are a share of shipped orders,
-- seller cancellations a share of all confirmed orders.

SELECT
    s.shop_type,
    count(DISTINCT CASE WHEN NOT o.is_cancelled THEN o.shop_id END) AS selling_shops,
    sum(CASE WHEN o.is_cancelled THEN 0 ELSE 1 END) AS orders,
    round(sum(CASE WHEN o.is_cancelled THEN 0 ELSE o.items_amount_usd END)) AS gmv_usd,
    round(sum(CASE WHEN o.is_cancelled THEN 0 ELSE o.items_amount_usd END)
        / nullif(sum(CASE WHEN o.is_cancelled THEN 0 ELSE 1 END), 0), 2) AS average_order_value_usd,
    round(sum(CASE WHEN o.is_late_shipment THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN o.shipped_at IS NOT NULL THEN 1 ELSE 0 END), 0), 4) AS late_shipment_rate,
    round(sum(CASE WHEN o.is_cancelled AND o.cancelled_by = 'seller' THEN 1 ELSE 0 END) / count(*), 4) AS non_fulfilment_rate
FROM fct_orders AS o
INNER JOIN dim_shops AS s ON s.shop_id = o.shop_id
CROSS JOIN (SELECT date_trunc('month', max(last_order_date)) AS running_month FROM dim_buyers) AS b
WHERE o.is_confirmed
    AND o.order_date >= date_sub(b.running_month, INTERVAL 1 MONTH)
    AND o.order_date < b.running_month
GROUP BY 1
ORDER BY gmv_usd DESC
