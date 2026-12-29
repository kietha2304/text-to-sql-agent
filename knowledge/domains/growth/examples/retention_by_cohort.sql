-- Question: Of the buyers who started in a month, how many order again in each later month?
-- Verified: 2026-12-28. Matches the platform's own retention report for every complete month.
-- A cohort is the month of the first purchase. The rate divides by the whole cohort, not by last month's buyers.
-- The first cohorts are full of buyers who had an account before the order history starts, and retain far better.
-- Only complete months are shown: a month that is not over yet stays null.

WITH bounds AS (
    SELECT date_trunc('month', max(last_order_date)) AS running_month FROM dim_buyers
),

activity AS (
    SELECT user_id, date_trunc('month', order_date) AS activity_month
    FROM fct_orders
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1, 2
),

by_month AS (
    SELECT
        b.first_order_month,
        dateDiff('month', b.first_order_month, a.activity_month) AS months_since,
        count(*) AS buyers
    FROM dim_buyers AS b
    INNER JOIN activity AS a ON a.user_id = b.user_id
    CROSS JOIN bounds AS x
    WHERE a.activity_month < x.running_month
    GROUP BY 1, 2
)

SELECT
    first_order_month,
    max(CASE WHEN months_since = 0 THEN buyers END) AS cohort_buyers,
    round(max(CASE WHEN months_since = 1 THEN buyers END) / max(CASE WHEN months_since = 0 THEN buyers END), 4) AS retention_month_1,
    round(max(CASE WHEN months_since = 2 THEN buyers END) / max(CASE WHEN months_since = 0 THEN buyers END), 4) AS retention_month_2,
    round(max(CASE WHEN months_since = 3 THEN buyers END) / max(CASE WHEN months_since = 0 THEN buyers END), 4) AS retention_month_3,
    round(max(CASE WHEN months_since = 6 THEN buyers END) / max(CASE WHEN months_since = 0 THEN buyers END), 4) AS retention_month_6
FROM by_month
GROUP BY 1
ORDER BY 1
