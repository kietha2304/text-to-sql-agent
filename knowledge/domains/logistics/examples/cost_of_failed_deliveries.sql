-- Question: What do failed deliveries cost, and how much of it is cash on delivery?
-- Verified: 2026-12-28. Parcels and failures match the platform's own delivery report in complete months.
-- lost_sales_usd is the value of the goods on those orders. Lost parcels are not failures and are left out.
-- Failures of the newest month will still rise.

SELECT
    date_trunc('month', s.ship_date) AS month_start,
    count(*) AS parcels,
    sum(CASE WHEN s.is_delivery_failed THEN 1 ELSE 0 END) AS failed,
    round(sum(CASE WHEN s.is_delivery_failed AND s.is_cod THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN s.is_delivery_failed THEN 1 ELSE 0 END), 0), 4) AS cod_share_of_failed,
    round(sum(CASE WHEN s.is_delivery_failed THEN s.shipping_cost_usd ELSE 0 END)) AS shipping_cost_of_failed_usd,
    round(sum(CASE WHEN s.is_delivery_failed THEN o.items_amount_usd ELSE 0 END)) AS lost_sales_usd
FROM fct_shipments AS s
INNER JOIN fct_orders AS o ON o.order_id = s.order_id
GROUP BY 1
ORDER BY 1 DESC
