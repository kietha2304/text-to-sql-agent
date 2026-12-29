-- Question: What is a new buyer worth in their first 30, 90 and 180 days?
-- Verified: 2026-12-28. Matches the platform's own lifetime value report to the cent or two.
-- Spend is what buyers paid (goods less vouchers and coins, plus shipping), not GMV. The first order counts.
-- Day 0 is the first purchase, so "30 days" is days 0 to 29. A window that not every buyer of the cohort has
-- finished is null, because it would look too low. The first cohorts are too high: they hold older customers.

WITH spend AS (
    SELECT
        b.user_id,
        b.first_order_month,
        sum(CASE WHEN dateDiff('day', b.first_order_date, o.order_date) < 30 THEN o.total_amount_usd ELSE 0 END) AS spend_30d,
        sum(CASE WHEN dateDiff('day', b.first_order_date, o.order_date) < 90 THEN o.total_amount_usd ELSE 0 END) AS spend_90d,
        sum(CASE WHEN dateDiff('day', b.first_order_date, o.order_date) < 180 THEN o.total_amount_usd ELSE 0 END) AS spend_180d
    FROM dim_buyers AS b
    INNER JOIN fct_orders AS o ON o.user_id = b.user_id
    WHERE o.is_confirmed AND NOT o.is_cancelled
    GROUP BY 1, 2
),

cohorts AS (
    SELECT
        s.first_order_month,
        count(*) AS buyers,
        dateDiff('day', last_day(s.first_order_month), max(x.last_day)) AS days_since_cohort_closed,
        avg(s.spend_30d) AS spend_30d,
        avg(s.spend_90d) AS spend_90d,
        avg(s.spend_180d) AS spend_180d
    FROM spend AS s
    CROSS JOIN (SELECT max(last_order_date) AS last_day FROM dim_buyers) AS x
    GROUP BY 1
)

SELECT
    first_order_month,
    buyers,
    days_since_cohort_closed,
    CASE WHEN days_since_cohort_closed >= 30 THEN round(spend_30d, 2) END AS average_spend_usd_30d,
    CASE WHEN days_since_cohort_closed >= 90 THEN round(spend_90d, 2) END AS average_spend_usd_90d,
    CASE WHEN days_since_cohort_closed >= 180 THEN round(spend_180d, 2) END AS average_spend_usd_180d
FROM cohorts
ORDER BY 1
