-- Question: Why do buyers ask for returns, how often do sellers contest them, and who wins?
-- Verified: 2026-12-28. Matches the platform's own reports on returns and disputes.
-- The three complete months before the newest complete one, by the day of the request, so that nearly all are resolved.
-- buyer_win_rate is refunds over disputes that were decided. Open disputes are left out of it.

WITH latest AS (
    SELECT date_trunc('month', max(request_date)) AS this_month FROM fct_returns
)

SELECT
    r.return_reason,
    count(*) AS requests,
    round(sum(CASE WHEN r.is_refunded THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS refunded_rate,
    round(sum(r.refund_amount_usd)) AS refund_usd,
    sum(CASE WHEN r.is_disputed THEN 1 ELSE 0 END) AS disputed,
    round(sum(CASE WHEN r.is_disputed THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS dispute_rate,
    round(sum(CASE WHEN r.is_disputed AND r.return_status = 'refunded' THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN r.is_disputed AND r.return_status IN ('refunded', 'rejected') THEN 1 ELSE 0 END), 0), 4) AS buyer_win_rate,
    round(avg(CASE WHEN r.is_disputed THEN r.hours_to_resolve END), 1) AS hours_to_resolve_disputed,
    round(avg(CASE WHEN NOT r.is_disputed THEN r.hours_to_resolve END), 1) AS hours_to_resolve_undisputed
FROM fct_returns AS r
CROSS JOIN latest AS l
WHERE r.request_date >= date_sub(l.this_month, INTERVAL 4 MONTH)
    AND r.request_date < date_sub(l.this_month, INTERVAL 1 MONTH)
GROUP BY 1
ORDER BY requests DESC
