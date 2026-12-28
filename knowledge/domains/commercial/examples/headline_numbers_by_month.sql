-- Question: How is the marketplace doing? GMV, orders, buyers, revenue and take rate by month.
-- Verified: 2026-12-28. Matches the platform's own monthly management report.
-- For one market, add market_code to every step. The newest and the oldest month are partial.
-- Fees belong to the month of settlement, so revenue follows sales by a week or more.

WITH sales AS (
    SELECT
        date_trunc('month', order_date) AS month_start,
        count(*) AS confirmed_orders,
        sum(if(is_cancelled, 0, 1)) AS orders,
        count(DISTINCT if(is_cancelled, NULL, user_id)) AS buyers,
        sum(items_amount_usd) AS gmv_usd_with_cancelled,
        sum(if(is_cancelled, 0, items_amount_usd)) AS gmv_usd
    FROM fct_orders
    WHERE is_confirmed
    GROUP BY 1
),
fees AS (
    SELECT
        date_trunc('month', release_date) AS month_start,
        sum(platform_fee_amount_usd) AS fee_revenue_usd,
        sum(items_amount_usd) AS settled_gmv_usd
    FROM fct_settlements
    GROUP BY 1
),
ads AS (
    SELECT date_trunc('month', stat_date) AS month_start, sum(spend_usd) AS ad_revenue_usd
    FROM fct_ad_daily
    GROUP BY 1
)
SELECT
    s.month_start,
    round(s.gmv_usd) AS gmv_usd,
    round(s.gmv_usd_with_cancelled) AS gmv_usd_with_cancelled,
    s.orders,
    s.buyers,
    round(s.gmv_usd / s.orders, 2) AS average_order_value_usd,
    round(1 - s.orders / s.confirmed_orders, 4) AS cancellation_rate,
    round(coalesce(f.fee_revenue_usd, 0)) AS fee_revenue_usd,
    round(coalesce(a.ad_revenue_usd, 0)) AS ad_revenue_usd,
    round(coalesce(f.fee_revenue_usd, 0) + coalesce(a.ad_revenue_usd, 0)) AS revenue_usd,
    round(f.fee_revenue_usd / f.settled_gmv_usd + coalesce(a.ad_revenue_usd, 0) / s.gmv_usd, 4) AS take_rate
FROM sales s
LEFT JOIN fees f ON f.month_start = s.month_start
LEFT JOIN ads a ON a.month_start = s.month_start
ORDER BY 1 DESC
