-- Question: How much of each market's sales do the top 1% and top 10% of shops hold?
-- Verified: 2026-12-28. Matches the platform's own concentration report.
-- Last 90 days. Only shops with a sale in that time are ranked, so "top 1%" means 1% of selling shops, not of all shops.

WITH sales AS (
    SELECT o.market_code, o.shop_id, sum(o.items_amount_usd) AS gmv_usd
    FROM fct_orders AS o
    WHERE o.is_confirmed AND NOT o.is_cancelled
        AND o.order_date > date_sub((SELECT max(last_order_date) FROM dim_buyers), INTERVAL 90 DAY)
    GROUP BY 1, 2
),

ranked AS (
    SELECT market_code, gmv_usd, ntile(100) OVER (PARTITION BY market_code ORDER BY gmv_usd DESC) AS hundredth
    FROM sales
)

SELECT
    market_code,
    count(*) AS selling_shops,
    round(sum(gmv_usd)) AS gmv_usd,
    round(sum(CASE WHEN hundredth = 1 THEN gmv_usd ELSE 0 END) / sum(gmv_usd), 4) AS top_1_percent_share,
    round(sum(CASE WHEN hundredth <= 10 THEN gmv_usd ELSE 0 END) / sum(gmv_usd), 4) AS top_10_percent_share
FROM ranked
GROUP BY 1
ORDER BY 1
