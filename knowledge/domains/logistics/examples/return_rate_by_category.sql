-- Question: Which categories have the highest return rate?
-- Verified: 2026-12-28. Refunded units over all orders match the units on refunded requests in fct_returns.
-- Units on delivered orders placed in the three complete months before the newest complete one.
-- Counts units refunded, whether or not the goods came back. Requests that were rejected or cancelled are not in it.

WITH latest AS (
    SELECT date_trunc('month', max(order_date)) AS this_month FROM fct_orders
)

SELECT
    p.level1_category_name,
    sum(i.quantity) AS units_delivered,
    sum(i.returned_quantity) AS units_refunded,
    round(sum(i.returned_quantity) / nullif(sum(i.quantity), 0), 4) AS return_rate
FROM fct_order_items AS i
INNER JOIN fct_orders AS o ON o.order_id = i.order_id
INNER JOIN dim_products AS p ON p.product_id = i.product_id
CROSS JOIN latest AS l
WHERE o.order_date >= date_sub(l.this_month, INTERVAL 4 MONTH)
    AND o.order_date < date_sub(l.this_month, INTERVAL 1 MONTH)
    AND o.delivered_at IS NOT NULL
GROUP BY 1
ORDER BY return_rate DESC
