-- Question: How many tickets are still open, and how old are they?
-- Verified: 2026-12-28. The total matches the platform's own weekly support report.
-- Pending means support is waiting for the asker. Age is counted to the newest day in the data.

SELECT
    ticket_status,
    priority,
    count(*) AS tickets,
    sum(CASE WHEN first_response_at IS NULL THEN 1 ELSE 0 END) AS not_answered_yet,
    max(dateDiff('day', open_date, (SELECT max(open_date) FROM fct_support_tickets))) AS oldest_days
FROM fct_support_tickets
WHERE NOT is_resolved
GROUP BY 1, 2
ORDER BY 1, 2
