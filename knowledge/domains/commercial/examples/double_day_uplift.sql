-- Question: How much more do we sell on double days (9.9, 11.11) than on a normal day?
-- Verified: 2026-12-28. Daily sales match the platform's own daily report.
-- Compares each double day with the normal days of the same month, because sales grow through the year.

WITH days AS (
    SELECT
        o.order_date,
        max(d.is_double_day) AS is_double_day,
        max(d.is_payday_period) AS is_payday_period,
        sum(o.items_amount_usd) AS gmv_usd
    FROM fct_orders o
    JOIN dim_dates d ON d.date_day = o.order_date
    WHERE o.is_confirmed AND NOT o.is_cancelled
        AND o.order_date < (SELECT max(order_date) FROM fct_orders)
    GROUP BY 1
)
SELECT
    date_trunc('month', order_date) AS month_start,
    round(max(if(is_double_day, gmv_usd, NULL))) AS double_day_gmv_usd,
    round(avg(if(NOT is_double_day AND NOT is_payday_period, gmv_usd, NULL))) AS normal_day_gmv_usd,
    round(max(if(is_double_day, gmv_usd, NULL))
        / avg(if(NOT is_double_day AND NOT is_payday_period, gmv_usd, NULL)), 2) AS times_a_normal_day
FROM days
GROUP BY 1
HAVING max(is_double_day)
ORDER BY 1 DESC
