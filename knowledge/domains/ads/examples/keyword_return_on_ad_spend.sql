-- Question: Which search keywords cost sellers the most, and what do they sell for it?
-- Verified: 2026-12-28. Total spend matches search campaigns in fct_ad_daily for the month.
-- Last complete calendar month, by day of the click. Sales leave out unpaid and cancelled orders, so the return is lower than in fct_ad_daily.
-- Order lines are added up per click before the join, so that a click is never counted twice.

WITH period AS (
    SELECT date_trunc('month', max(order_date)) AS this_month, date_sub(date_trunc('month', max(order_date)), INTERVAL 1 MONTH) AS last_month
    FROM fct_orders
),

sold AS (
    SELECT i.ad_click_id, sum(i.line_amount_usd) AS sales_usd
    FROM fct_order_items AS i
    CROSS JOIN period AS p
    WHERE i.is_ad_attributed AND i.is_confirmed AND NOT i.is_cancelled
        AND i.order_date >= p.last_month AND i.order_date < date_add(p.this_month, INTERVAL 8 DAY)
    GROUP BY 1
)

SELECT
    k.keyword,
    count(DISTINCT c.shop_id) AS advertisers,
    count(*) AS clicks,
    round(sum(c.cost * x.usd_rate)) AS spend_usd,
    round(sum(c.cost * x.usd_rate) / count(*), 3) AS cost_per_click_usd,
    count(s.ad_click_id) AS clicks_with_a_sale,
    round(sum(coalesce(s.sales_usd, 0))) AS sales_usd,
    round(sum(coalesce(s.sales_usd, 0)) / nullif(sum(c.cost * x.usd_rate), 0), 2) AS return_on_ad_spend
FROM fct_ad_clicks AS c
CROSS JOIN period AS p
INNER JOIN dim_ad_keywords AS k ON k.ad_keyword_id = c.ad_keyword_id
INNER JOIN dim_markets AS m ON m.market_code = c.market_code
INNER JOIN dim_exchange_rates AS x ON x.currency_code = m.currency_code AND x.date_day = c.click_date
LEFT JOIN sold AS s ON s.ad_click_id = c.ad_click_id
WHERE c.click_date >= p.last_month AND c.click_date < p.this_month
GROUP BY 1
ORDER BY 4 DESC
LIMIT 25
