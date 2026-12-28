-- Question: Which large shops are in trouble with the rules, and do they meet the criteria for the preferred badge?
-- Verified: 2026-12-28. Matches the platform's own shop health report for the largest shops.
-- The platform's own rules. Standing, by penalty points in the calendar quarter: watch from 3, warned from 6,
-- restricted from 12. Preferred badge: late shipments under 10% of shipped orders, seller cancellations under 5% of
-- confirmed orders, 80% of chats answered in time, rating 4.5 or more. A shop missing any of these figures fails.
-- Service figures cover the last 90 days. Points grow with volume, so large shops reach a tier sooner.

WITH bounds AS (
    SELECT market_code, max(last_order_date) AS last_day FROM dim_buyers GROUP BY market_code
),

orders AS (
    SELECT
        o.shop_id,
        count(*) AS orders_90d,
        sum(CASE WHEN o.is_cancelled THEN 0 ELSE o.items_amount_usd END) AS gmv_usd_90d,
        sum(CASE WHEN o.is_late_shipment THEN 1 ELSE 0 END)
            / nullif(sum(CASE WHEN o.shipped_at IS NOT NULL THEN 1 ELSE 0 END), 0) AS late_shipment_rate,
        sum(CASE WHEN o.is_cancelled AND o.cancelled_by = 'seller' THEN 1 ELSE 0 END) / count(*) AS non_fulfilment_rate
    FROM fct_orders AS o
    INNER JOIN bounds AS b ON b.market_code = o.market_code
    WHERE o.is_confirmed AND o.order_date > date_sub(b.last_day, INTERVAL 90 DAY)
    GROUP BY 1
),

chats AS (
    SELECT c.shop_id, avg(CASE WHEN c.is_answered_in_time THEN 1 ELSE 0 END) AS chat_response_rate
    FROM fct_chats AS c
    INNER JOIN bounds AS b ON b.market_code = c.market_code
    WHERE c.chat_date > date_sub(b.last_day, INTERVAL 90 DAY)
    GROUP BY 1
),

penalties AS (
    SELECT p.shop_id, sum(p.points) AS points
    FROM fct_penalty_points AS p
    INNER JOIN bounds AS b ON b.market_code = p.market_code
    WHERE p.quarter = concat(year(b.last_day), '-Q', quarter(b.last_day))
    GROUP BY 1
)

SELECT
    s.shop_id,
    s.shop_name,
    s.market_code,
    s.shop_type,
    round(o.gmv_usd_90d) AS gmv_usd_90d,
    o.orders_90d,
    coalesce(p.points, 0) AS penalty_points_quarter,
    CASE
        WHEN p.points >= 12 THEN 'restricted'
        WHEN p.points >= 6 THEN 'warned'
        WHEN p.points >= 3 THEN 'watch'
        ELSE 'good'
    END AS standing,
    round(o.late_shipment_rate, 4) AS late_shipment_rate,
    round(o.non_fulfilment_rate, 4) AS non_fulfilment_rate,
    round(c.chat_response_rate, 4) AS chat_response_rate,
    s.rating_average,
    coalesce(o.late_shipment_rate < 0.10 AND o.non_fulfilment_rate < 0.05
        AND c.chat_response_rate >= 0.80 AND s.rating_average >= 4.5, FALSE) AS meets_preferred_criteria
FROM dim_shops AS s
INNER JOIN orders AS o ON o.shop_id = s.shop_id
LEFT JOIN chats AS c ON c.shop_id = s.shop_id
LEFT JOIN penalties AS p ON p.shop_id = s.shop_id
WHERE s.shop_status = 'active'
ORDER BY o.gmv_usd_90d DESC
LIMIT 100
