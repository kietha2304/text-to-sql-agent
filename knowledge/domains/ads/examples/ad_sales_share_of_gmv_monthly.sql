-- Question: What share of our sales came from ads, and how does that differ from what the ad reports show?
-- Verified: 2026-12-28. ad_sales_all_orders_usd, by day of the order, agrees with ad_report_sales_usd, by day of the click, to about 2% in a
-- full month. The gap down to ad_sales_usd is unpaid and cancelled orders.
-- Use ad_sales_usd for a share of GMV: same days and same orders as gmv_usd. The newest and the oldest month are partial.

WITH sold AS (
    SELECT
        date_trunc('month', order_date) AS month_start,
        sum(CASE WHEN is_ad_attributed THEN line_amount_usd ELSE 0 END) AS ad_sales_all_orders_usd,
        sum(CASE WHEN is_ad_attributed AND is_confirmed AND NOT is_cancelled THEN line_amount_usd ELSE 0 END) AS ad_sales_usd,
        sum(CASE WHEN is_confirmed AND NOT is_cancelled THEN line_amount_usd ELSE 0 END) AS gmv_usd
    FROM fct_order_items
    GROUP BY 1
),

reported AS (
    SELECT date_trunc('month', stat_date) AS month_start, sum(sales_amount_usd) AS ad_report_sales_usd
    FROM fct_ad_daily
    GROUP BY 1
)

SELECT
    s.month_start,
    round(r.ad_report_sales_usd) AS ad_report_sales_usd,
    round(s.ad_sales_all_orders_usd) AS ad_sales_all_orders_usd,
    round(s.ad_sales_usd) AS ad_sales_usd,
    round(s.gmv_usd) AS gmv_usd,
    round(s.ad_sales_usd / nullif(s.gmv_usd, 0), 4) AS ad_share_of_gmv
FROM sold AS s
INNER JOIN reported AS r ON r.month_start = s.month_start
ORDER BY 1 DESC
