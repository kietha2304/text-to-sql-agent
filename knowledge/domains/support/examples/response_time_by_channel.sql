-- Question: How fast do we answer, by contact channel and priority?
-- Verified: 2026-12-28. Not checked against another table. The gap between email and the other channels holds over the whole history.
-- Last 90 full days.

SELECT
    contact_channel,
    priority,
    count(*) AS tickets,
    round(avg(hours_to_first_response), 2) AS average_hours_to_first_response,
    round(percentile_approx(hours_to_first_response, 0.5), 2) AS median_hours_to_first_response,
    round(avg(hours_to_resolution), 1) AS average_hours_to_resolution,
    round(avg(satisfaction_score), 2) AS average_satisfaction
FROM fct_support_tickets
WHERE open_date < (SELECT max(open_date) FROM fct_support_tickets)
    AND open_date >= date_sub((SELECT max(open_date) FROM fct_support_tickets), INTERVAL 90 DAY)
GROUP BY 1, 2
ORDER BY 1, 2
