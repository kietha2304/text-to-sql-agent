-- Question: What do buyers search for most, and how often do those searches lead to an ad click?
-- Verified: 2026-12-28. Clicks and searches match the platform's own keyword report.
-- Last complete calendar month, by market. Only terms the search service tracks (the most searched): most keywords sellers bid on have no
-- search count and are left out, though they bring over a third of the keyword clicks.

WITH period AS (
    SELECT date_trunc('month', max(order_date)) AS this_month, date_sub(date_trunc('month', max(order_date)), INTERVAL 1 MONTH) AS last_month
    FROM fct_orders
),

ad_clicks AS (
    SELECT c.market_code, k.keyword, count(DISTINCT c.shop_id) AS advertisers, count(*) AS clicks
    FROM fct_ad_clicks AS c
    CROSS JOIN period AS p
    INNER JOIN dim_ad_keywords AS k ON k.ad_keyword_id = c.ad_keyword_id
    WHERE c.click_date >= p.last_month AND c.click_date < p.this_month
    GROUP BY 1, 2
),

searched AS (
    SELECT f.market_code, f.keyword, sum(f.searches) AS searches
    FROM fct_search_keywords_daily AS f
    CROSS JOIN period AS p
    WHERE f.search_date >= p.last_month AND f.search_date < p.this_month
    GROUP BY 1, 2
)

SELECT
    s.market_code,
    s.keyword,
    s.searches,
    coalesce(a.advertisers, 0) AS advertisers,
    coalesce(a.clicks, 0) AS ad_clicks,
    round(coalesce(a.clicks, 0) / nullif(s.searches, 0), 4) AS ad_clicks_per_search
FROM searched AS s
LEFT JOIN ad_clicks AS a ON a.market_code = s.market_code AND a.keyword = s.keyword
ORDER BY 3 DESC
LIMIT 50
