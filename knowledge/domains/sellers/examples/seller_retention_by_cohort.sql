-- Question: What share of the shops that joined in a month are still selling some months later?
-- Verified: 2026-12-28. Matches the platform's own seller cohort report.
-- Divides by every shop that joined, whether or not it ever sold. Only cohorts that joined after the order history
-- starts. A month that is not over yet stays null.

WITH bounds AS (
    SELECT
        date_trunc('month', min(first_order_date)) AS first_month,
        date_trunc('month', max(last_order_date)) AS running_month
    FROM dim_buyers
),

activity AS (
    SELECT shop_id, date_trunc('month', order_date) AS activity_month
    FROM fct_orders
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1, 2
),

shops AS (
    SELECT
        s.joined_month,
        s.shop_id,
        b.running_month,
        max(CASE WHEN months_diff(a.activity_month, s.joined_month) = 0 THEN 1 ELSE 0 END) AS month_0,
        max(CASE WHEN months_diff(a.activity_month, s.joined_month) = 1 THEN 1 ELSE 0 END) AS month_1,
        max(CASE WHEN months_diff(a.activity_month, s.joined_month) = 3 THEN 1 ELSE 0 END) AS month_3,
        max(CASE WHEN months_diff(a.activity_month, s.joined_month) = 6 THEN 1 ELSE 0 END) AS month_6
    FROM dim_shops AS s
    CROSS JOIN bounds AS b
    LEFT JOIN activity AS a ON a.shop_id = s.shop_id
    WHERE s.joined_month > b.first_month AND s.joined_month < b.running_month
    GROUP BY 1, 2, 3
)

SELECT
    joined_month,
    count(*) AS shops,
    round(avg(month_0), 4) AS selling_in_month_0,
    CASE WHEN date_add(joined_month, INTERVAL 1 MONTH) < max(running_month) THEN round(avg(month_1), 4) END AS selling_in_month_1,
    CASE WHEN date_add(joined_month, INTERVAL 3 MONTH) < max(running_month) THEN round(avg(month_3), 4) END AS selling_in_month_3,
    CASE WHEN date_add(joined_month, INTERVAL 6 MONTH) < max(running_month) THEN round(avg(month_6), 4) END AS selling_in_month_6
FROM shops
GROUP BY 1
ORDER BY 1
