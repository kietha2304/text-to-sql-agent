-- Question: Who are the best affiliates in each market, and what do they cost?
-- Verified: 2026-12-28. Conversions and commission match the platform's own affiliate ranking, which also counts rejected sales.
-- Here rejected conversions are left out of sales. Last 90 days by day of the order, the newest day included.
-- commission_usd is what is owed or paid. Commission of pending orders is not in it yet.

WITH recent AS (
    SELECT
        affiliate_id,
        count(DISTINCT order_id) AS orders,
        sum(CASE WHEN conversion_status <> 'rejected' THEN line_amount_usd ELSE 0 END) AS sales_usd,
        sum(CASE WHEN conversion_status IN ('approved', 'paid') THEN commission_amount_usd ELSE 0 END) AS commission_usd,
        sum(CASE WHEN conversion_status = 'rejected' THEN 1 ELSE 0 END) / count(*) AS rejection_rate
    FROM fct_affiliate_conversions
    WHERE order_date > (SELECT date_sub(max(order_date), INTERVAL 90 DAY) FROM fct_orders)
    GROUP BY 1
),

ranked AS (
    SELECT
        a.market_code,
        a.affiliate_id,
        a.tier,
        a.main_channel,
        a.affiliate_status,
        r.orders,
        r.sales_usd,
        r.commission_usd,
        r.rejection_rate,
        rank() OVER (PARTITION BY a.market_code ORDER BY r.sales_usd DESC) AS sales_rank,
        r.sales_usd / sum(r.sales_usd) OVER (PARTITION BY a.market_code) AS share_of_market
    FROM recent AS r
    INNER JOIN dim_affiliates AS a ON a.affiliate_id = r.affiliate_id
)

SELECT
    market_code,
    sales_rank,
    affiliate_id,
    tier,
    main_channel,
    affiliate_status,
    orders,
    round(sales_usd) AS sales_usd,
    round(commission_usd) AS commission_usd,
    round(rejection_rate, 4) AS rejection_rate,
    round(share_of_market, 4) AS share_of_affiliate_sales
FROM ranked
WHERE sales_rank <= 5
ORDER BY 1, 2
