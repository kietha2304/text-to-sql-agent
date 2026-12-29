-- Question: Which sign-up source brings accounts that go on to buy?
-- Verified: 2026-12-28. Matches the platform's own sign-up report exactly.
-- Only accounts opened since the order history starts and at least 30 days ago. Older accounts would show almost
-- no conversion, and newer ones have not had their 30 days.
-- Says nothing about cost: the ad spend in this data is paid by sellers, not spent by the marketplace on finding users.

SELECT
    u.signup_source,
    count(*) AS sign_ups,
    round(sum(CASE WHEN dateDiff('day', u.member_since, b.first_order_date) <= 7 THEN 1 ELSE 0 END) / count(*), 4) AS conversion_rate_7d,
    round(sum(CASE WHEN dateDiff('day', u.member_since, b.first_order_date) <= 30 THEN 1 ELSE 0 END) / count(*), 4) AS conversion_rate_30d
FROM dim_users AS u
CROSS JOIN (
    SELECT min(first_order_date) AS first_day, max(last_order_date) AS last_day FROM dim_buyers
) AS x
LEFT JOIN dim_buyers AS b ON b.user_id = u.user_id
WHERE u.member_since >= x.first_day
    AND u.member_since < x.last_day - INTERVAL 30 DAY
GROUP BY 1
ORDER BY conversion_rate_30d DESC
