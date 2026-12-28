-- Question: What is the cancellation rate, and which reasons drive it?
-- Verified: 2026-12-28. The rates add up to cancelled / confirmed orders of the month.
-- is_confirmed leaves out orders cancelled for payment_timeout: they were never paid for, so they are not lost sales.
-- Uses the last full month but one, because orders of the newest weeks can still be cancelled.

WITH month_used AS (
    SELECT date_sub(date_trunc('month', max(order_date)), INTERVAL 2 MONTH) AS month_start FROM fct_orders
),
orders AS (
    SELECT o.is_cancelled, o.cancelled_by, o.cancel_reason, o.items_amount_usd, count(*) OVER () AS confirmed_orders
    FROM fct_orders o
    JOIN month_used m ON o.order_date >= m.month_start AND o.order_date < date_add(m.month_start, INTERVAL 1 MONTH)
    WHERE o.is_confirmed
)
SELECT
    cancelled_by,
    cancel_reason,
    count(*) AS cancelled_orders,
    round(count(*) / max(confirmed_orders), 4) AS cancellation_rate,
    round(sum(items_amount_usd)) AS lost_gmv_usd
FROM orders
WHERE is_cancelled
GROUP BY 1, 2
ORDER BY 3 DESC
