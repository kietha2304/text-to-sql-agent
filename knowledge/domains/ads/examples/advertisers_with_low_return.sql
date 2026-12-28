-- Question: Which shops spend a lot on ads and get little back, and how much do they depend on ads?
-- Verified: 2026-12-28. Spend and credited sales match the platform's own advertiser report.
-- Last 90 days, the newest day included. Only shops with at least 100 US dollars of spend, because the return of small advertisers
-- rests on a handful of orders.
-- reported_return is what the ad system shows. ad_share_of_gmv uses order lines, so that unpaid and cancelled orders are out on both sides.

WITH period AS (
    SELECT date_sub(max(order_date), INTERVAL 90 DAY) AS before_first_day FROM fct_orders
),

ads AS (
    SELECT a.shop_id, sum(a.clicks) AS clicks, sum(a.orders) AS ad_orders, sum(a.spend_usd) AS spend_usd, sum(a.sales_amount_usd) AS credited_sales_usd
    FROM fct_ad_daily AS a
    CROSS JOIN period AS p
    WHERE a.stat_date > p.before_first_day
    GROUP BY 1
    HAVING sum(a.spend_usd) >= 100
),

sold AS (
    SELECT
        i.shop_id,
        sum(i.line_amount_usd) AS gmv_usd,
        sum(CASE WHEN i.is_ad_attributed THEN i.line_amount_usd ELSE 0 END) AS ad_sales_usd
    FROM fct_order_items AS i
    CROSS JOIN period AS p
    WHERE i.order_date > p.before_first_day AND i.is_confirmed AND NOT i.is_cancelled
    GROUP BY 1
)

SELECT
    a.shop_id,
    s.shop_name,
    s.market_code,
    s.shop_type,
    a.clicks,
    a.ad_orders,
    round(a.spend_usd) AS spend_usd,
    round(a.credited_sales_usd) AS credited_sales_usd,
    round(a.credited_sales_usd / a.spend_usd, 2) AS reported_return,
    round(o.ad_sales_usd / nullif(o.gmv_usd, 0), 4) AS ad_share_of_gmv,
    round(a.spend_usd / nullif(o.gmv_usd, 0), 4) AS ad_spend_share_of_gmv
FROM ads AS a
INNER JOIN dim_shops AS s ON s.shop_id = a.shop_id
LEFT JOIN sold AS o ON o.shop_id = a.shop_id
WHERE a.credited_sales_usd < a.spend_usd
ORDER BY a.spend_usd DESC
LIMIT 25
