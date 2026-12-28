-- Question: How much more do we sell during platform campaigns than on normal days, by kind of campaign?
-- Verified: 2026-12-28. Sales on campaign days agree with the platform's own campaign report.
-- Normal days are days without a platform campaign in the same market, in the 14 days before the campaign opens.
-- Compares whole-market sales, so it includes sales moved from other days. It does not show what would have sold anyway.
-- Unfinished campaigns are left out, as are those with fewer than 5 normal days before them.

WITH daily AS (
    SELECT market_code, order_date, sum(items_amount_usd) AS gmv_usd
    FROM fct_orders
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1, 2
),

campaign_days AS (
    SELECT c.campaign_id, c.market_code, c.campaign_type, c.start_date, d.order_date, d.gmv_usd
    FROM dim_platform_campaigns AS c
    INNER JOIN daily AS d
        ON d.market_code = c.market_code AND d.order_date >= c.start_date AND d.order_date < c.end_date
    WHERE c.end_date <= (SELECT max(order_date) FROM daily)
),

campaigns AS (
    SELECT campaign_id, market_code, campaign_type, start_date, count(*) AS days, avg(gmv_usd) AS campaign_day_gmv_usd
    FROM campaign_days
    GROUP BY 1, 2, 3, 4
),

normal_days AS (
    SELECT d.market_code, d.order_date, d.gmv_usd
    FROM daily AS d
    LEFT JOIN campaign_days AS c ON c.market_code = d.market_code AND c.order_date = d.order_date
    WHERE c.campaign_id IS NULL AND d.order_date > (SELECT min(order_date) FROM daily)
),

compared AS (
    SELECT c.campaign_id, c.campaign_type, c.days, c.campaign_day_gmv_usd, avg(n.gmv_usd) AS normal_day_gmv_usd
    FROM campaigns AS c
    INNER JOIN normal_days AS n
        ON n.market_code = c.market_code AND n.order_date >= date_sub(c.start_date, INTERVAL 14 DAY) AND n.order_date < c.start_date
    GROUP BY 1, 2, 3, 4
    HAVING count(*) >= 5
)

SELECT
    campaign_type,
    count(*) AS campaigns,
    sum(days) AS market_days,
    round(sum(campaign_day_gmv_usd * days) / sum(days)) AS campaign_day_gmv_usd,
    round(sum(normal_day_gmv_usd * days) / sum(days)) AS normal_day_gmv_usd,
    round(sum(campaign_day_gmv_usd * days) / nullif(sum(normal_day_gmv_usd * days), 0), 2) AS times_a_normal_day
FROM compared
GROUP BY 1
ORDER BY 6 DESC
