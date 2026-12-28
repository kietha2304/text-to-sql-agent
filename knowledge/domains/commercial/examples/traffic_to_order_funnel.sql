-- Question: Where do we lose shoppers between seeing a product and buying it, by market?
-- Verified: 2026-12-28. Impressions, views and add to carts match the platform's own traffic report.
-- Traffic and orders are totals of the same days. They are not linked by person or session.

WITH newest AS (
    SELECT max(order_date) AS today FROM fct_orders
),
traffic AS (
    SELECT
        d.market_code,
        sum(d.impressions) AS impressions,
        sum(d.page_views) AS page_views,
        sum(d.add_to_carts) AS add_to_carts
    FROM fct_product_daily d
    CROSS JOIN newest n
    WHERE d.activity_date >= date_sub(n.today, INTERVAL 30 DAY) AND d.activity_date < n.today
    GROUP BY 1
),
orders AS (
    SELECT o.market_code, count(*) AS orders
    FROM fct_orders o
    CROSS JOIN newest n
    WHERE o.is_confirmed AND NOT o.is_cancelled
        AND o.order_date >= date_sub(n.today, INTERVAL 30 DAY) AND o.order_date < n.today
    GROUP BY 1
)
SELECT
    t.market_code,
    t.impressions,
    t.page_views,
    t.add_to_carts,
    o.orders,
    round(t.page_views / t.impressions, 4) AS view_rate,
    round(t.add_to_carts / t.page_views, 4) AS add_to_cart_rate,
    round(o.orders / t.add_to_carts, 4) AS cart_to_order_rate
FROM traffic t
JOIN orders o ON o.market_code = t.market_code
ORDER BY 5 DESC
