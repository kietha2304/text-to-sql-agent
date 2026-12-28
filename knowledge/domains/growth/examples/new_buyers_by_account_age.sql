-- Question: How many of the new buyers are really new to the site?
-- Verified: 2026-12-28. new_buyers matches the platform's own monthly count.
-- An account older than the oldest order we hold may have bought before, so its "first" purchase may not be the first.
-- The oldest and newest months are partial.

SELECT
    b.first_order_month,
    count(*) AS new_buyers,
    sum(CASE WHEN u.member_since >= h.starts_on THEN 1 ELSE 0 END) AS account_opened_since_history_starts,
    sum(CASE WHEN u.member_since < h.starts_on THEN 1 ELSE 0 END) AS account_opened_before,
    round(sum(CASE WHEN u.member_since < h.starts_on THEN 1 ELSE 0 END) / count(*), 4) AS share_opened_before
FROM dim_buyers AS b
INNER JOIN dim_users AS u ON u.user_id = b.user_id
CROSS JOIN (SELECT min(first_order_date) AS starts_on FROM dim_buyers) AS h
GROUP BY 1
ORDER BY 1 DESC
