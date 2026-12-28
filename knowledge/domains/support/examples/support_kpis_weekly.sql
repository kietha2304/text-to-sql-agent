-- Question: How is the support team doing week by week?
-- Verified: 2026-12-28. Tickets and resolved tickets match the platform's own weekly support report.
-- Weeks are those the tickets were opened in. The running week is left out. The newest complete week still has
-- open tickets, so its resolution time looks better than it will end up.

SELECT
    date_trunc('week', open_date) AS week_start,
    count(*) AS tickets,
    round(sum(is_resolved) / count(*), 4) AS resolved_share,
    round(avg(hours_to_first_response), 2) AS average_hours_to_first_response,
    round(avg(hours_to_resolution), 2) AS average_hours_to_resolution,
    round(avg(satisfaction_score), 2) AS average_satisfaction,
    round(count(satisfaction_score) / count(*), 4) AS share_rated
FROM fct_support_tickets
WHERE open_date < date_trunc('week', (SELECT max(open_date) FROM fct_support_tickets))
    AND open_date >= date_sub(date_trunc('week', (SELECT max(open_date) FROM fct_support_tickets)), INTERVAL 12 WEEK)
GROUP BY 1
ORDER BY 1 DESC
