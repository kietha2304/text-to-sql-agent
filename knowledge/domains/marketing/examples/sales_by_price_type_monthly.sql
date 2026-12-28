-- Question: How much of our sales is at the regular price, at campaign prices or at sellers' own promotion prices, and what did sellers give up?
-- Verified: 2026-12-28. The three kinds add up to the sales in fct_orders, and the shop_promotion rows match the platform's own promotion report.
-- The last 3 complete months and the current one. Vouchers and coins come on top and are not in seller_discount_usd.

WITH sold AS (
    SELECT
        date_trunc('month', order_date) AS month_start,
        price_source,
        sum(line_amount_usd) AS gmv_usd,
        sum(seller_discount_amount * usd_rate) AS seller_discount_usd
    FROM fct_order_items
    WHERE is_confirmed AND NOT is_cancelled
        AND order_date >= (SELECT date_sub(date_trunc('month', max(order_date)), INTERVAL 3 MONTH) FROM fct_orders)
    GROUP BY 1, 2
)

SELECT
    month_start,
    price_source,
    round(gmv_usd) AS gmv_usd,
    round(gmv_usd / sum(gmv_usd) OVER (PARTITION BY month_start), 4) AS share_of_gmv,
    round(seller_discount_usd) AS seller_discount_usd,
    round(seller_discount_usd / nullif(gmv_usd + seller_discount_usd, 0), 4) AS discount_off_list_price
FROM sold
ORDER BY 1 DESC, 3 DESC
