-- Question: How do ad spend and return on ad spend develop by kind of campaign?
-- Verified: 2026-12-28. Spend and clicks match fct_ad_clicks, and the platform's own ad revenue by month.
-- Rates are worked out from their parts, not averaged. Sales are on the day of the click and include orders cancelled later.
-- The newest month is partial, and its last 7 days can still gain orders.

SELECT
    date_trunc('month', stat_date) AS month_start,
    campaign_type,
    count(DISTINCT shop_id) AS advertisers,
    round(sum(spend_usd)) AS spend_usd,
    round(sum(sales_amount_usd)) AS credited_sales_usd,
    round(sum(sales_amount_usd) / nullif(sum(spend_usd), 0), 2) AS return_on_ad_spend,
    round(sum(clicks) / nullif(sum(impressions), 0), 4) AS click_through_rate,
    round(sum(orders) / nullif(sum(clicks), 0), 4) AS conversion_rate,
    round(sum(spend_usd) / nullif(sum(clicks), 0), 4) AS cost_per_click_usd
FROM fct_ad_daily
WHERE stat_date >= (SELECT date_sub(date_trunc('month', max(order_date)), INTERVAL 6 MONTH) FROM fct_orders)
GROUP BY 1, 2
ORDER BY 1 DESC, 4 DESC
