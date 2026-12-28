-- Question: What share of delivered orders is returned, by market?
-- Verified: 2026-12-28. Over all delivered orders, the requests found equal the rows of fct_returns.
-- Orders placed in the three complete months before the newest complete one: requests come about a week after the order.
-- Counts by the day of the order, so it does not match a count by the day of the request.

WITH latest AS (
    SELECT date_trunc('month', max(order_date)) AS this_month FROM fct_orders
)

SELECT
    o.market_code,
    count(*) AS delivered_orders,
    count(r.return_id) AS requests,
    round(count(r.return_id) / nullif(count(*), 0), 4) AS request_rate,
    round(sum(CASE WHEN r.is_refunded THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS refunded_rate,
    round(sum(r.refund_amount_usd)) AS refund_usd
FROM fct_orders AS o
LEFT JOIN fct_returns AS r ON r.order_id = o.order_id
CROSS JOIN latest AS l
WHERE o.order_date >= date_sub(l.this_month, INTERVAL 4 MONTH)
    AND o.order_date < date_sub(l.this_month, INTERVAL 1 MONTH)
    AND o.delivered_at IS NOT NULL
GROUP BY 1
ORDER BY request_rate DESC
