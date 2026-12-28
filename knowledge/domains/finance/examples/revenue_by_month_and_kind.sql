-- Question: What did the platform earn each month, by kind of revenue, and what is the take rate?
-- Verified: 2026-12-28. Every complete month matches the platform's own finance report.
-- Fees count on the day an order settled, ads on the day of the spend. The newest and the oldest month are partial.
-- Take rate is fees over the goods value of settled orders, plus ads over sales of the month.

WITH fees AS (
    SELECT
        date_trunc('month', release_date) AS month_start,
        sum(commission_fee_usd) AS commission_usd,
        sum(service_fee_usd) AS service_fee_usd,
        sum(transaction_fee_usd) AS transaction_fee_usd,
        sum(items_amount_usd) AS settled_gmv_usd
    FROM fct_settlements
    GROUP BY 1
),

ads AS (
    SELECT date_trunc('month', stat_date) AS month_start, sum(spend_usd) AS ad_revenue_usd
    FROM fct_ad_daily
    GROUP BY 1
),

sales AS (
    SELECT date_trunc('month', order_date) AS month_start, sum(items_amount_usd) AS gmv_usd
    FROM fct_orders
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1
)

SELECT
    f.month_start,
    round(f.commission_usd) AS commission_usd,
    round(f.service_fee_usd) AS service_fee_usd,
    round(f.transaction_fee_usd) AS transaction_fee_usd,
    round(a.ad_revenue_usd) AS ad_revenue_usd,
    round(f.commission_usd + f.service_fee_usd + f.transaction_fee_usd + a.ad_revenue_usd) AS revenue_usd,
    round((f.commission_usd + f.service_fee_usd + f.transaction_fee_usd) / nullif(f.settled_gmv_usd, 0)
        + a.ad_revenue_usd / nullif(s.gmv_usd, 0), 4) AS take_rate
FROM fees AS f
INNER JOIN ads AS a ON a.month_start = f.month_start
INNER JOIN sales AS s ON s.month_start = f.month_start
ORDER BY 1 DESC
