-- Question: What did each platform campaign sell, and how much of the market's sales in that period was it?
-- Verified: 2026-12-28. Matches the platform's own campaign report for every campaign shown.
-- campaign_gmv_usd counts only the lines bought at campaign prices. market_gmv_usd counts every sale in the market while it ran.
-- The last 90 days, finished campaigns only, all markets of a sale added together.

WITH campaigns AS (
    SELECT campaign_id, market_code, campaign_name, campaign_type, start_date, starts_at, ends_at
    FROM dim_platform_campaigns
    WHERE start_date >= (SELECT date_sub(max(order_date), INTERVAL 90 DAY) FROM fct_orders)
        AND end_date <= (SELECT max(order_date) FROM fct_orders)
),

campaign_lines AS (
    SELECT
        campaign_id,
        count(DISTINCT order_id) AS campaign_orders,
        sum(line_amount_usd) AS campaign_gmv_usd,
        sum(seller_discount_amount * usd_rate) AS seller_discount_usd
    FROM fct_order_items
    WHERE campaign_id IS NOT NULL AND is_confirmed AND NOT is_cancelled
        AND order_date >= (SELECT date_sub(max(order_date), INTERVAL 90 DAY) FROM fct_orders)
    GROUP BY 1
),

market_sales AS (
    SELECT c.campaign_id, count(*) AS market_orders, sum(o.items_amount_usd) AS market_gmv_usd
    FROM campaigns AS c
    INNER JOIN fct_orders AS o
        ON o.market_code = c.market_code AND o.ordered_at >= c.starts_at AND o.ordered_at < c.ends_at
    WHERE o.is_confirmed AND NOT o.is_cancelled
        AND o.order_date >= (SELECT date_sub(max(order_date), INTERVAL 90 DAY) FROM fct_orders)
    GROUP BY 1
)

SELECT
    c.campaign_name,
    c.campaign_type,
    min(c.start_date) AS start_date,
    count(*) AS markets,
    sum(l.campaign_orders) AS campaign_orders,
    round(sum(l.campaign_gmv_usd)) AS campaign_gmv_usd,
    round(sum(l.seller_discount_usd)) AS seller_discount_usd,
    round(sum(m.market_gmv_usd)) AS market_gmv_usd,
    round(sum(l.campaign_gmv_usd) / nullif(sum(m.market_gmv_usd), 0), 4) AS share_of_market_gmv
FROM campaigns AS c
LEFT JOIN campaign_lines AS l ON l.campaign_id = c.campaign_id
LEFT JOIN market_sales AS m ON m.campaign_id = c.campaign_id
GROUP BY 1, 2
ORDER BY 3 DESC, 6 DESC
