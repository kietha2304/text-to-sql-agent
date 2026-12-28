-- Question: How often does an order lead to a support ticket, by market?
-- Verified: 2026-12-28. Shop and order on the tickets agree with fct_orders. No order is counted twice.
-- Uses orders of the month before the last complete one, because tickets come up to several weeks after the order.
-- Cancelled orders are kept on purpose: about a quarter of the tickets about an order concern one.

WITH bounds AS (
    SELECT date_trunc('month', max(open_date)) AS running_month FROM fct_support_tickets
),

ticketed AS (
    SELECT order_id FROM fct_support_tickets WHERE order_id IS NOT NULL GROUP BY order_id
)

SELECT
    o.market_code,
    count(*) AS confirmed_orders,
    count(t.order_id) AS orders_with_ticket,
    round(count(t.order_id) / count(*), 4) AS contact_rate
FROM fct_orders AS o
CROSS JOIN bounds AS b
LEFT JOIN ticketed AS t ON t.order_id = o.order_id
WHERE o.is_confirmed
    AND o.order_date >= date_sub(b.running_month, INTERVAL 2 MONTH)
    AND o.order_date < date_sub(b.running_month, INTERVAL 1 MONTH)
GROUP BY 1
ORDER BY contact_rate DESC
