-- Question: What do vouchers cost each month, who pays, and how much of our sales use one?
-- Verified: 2026-12-28. The three costs match shop_voucher_amount, platform_voucher_amount and shipping_discount_amount in fct_orders.
-- Orders are counted once even when they carry several vouchers. Adding up order_items_amount_usd per voucher would be about 15% too high.
-- The newest and the oldest month are partial.

WITH voucher_orders AS (
    SELECT
        order_id,
        max(order_items_amount_usd) AS order_value_usd,
        sum(CASE WHEN funded_by = 'shop' THEN discount_amount_usd ELSE 0 END) AS shop_paid_usd,
        sum(CASE WHEN funded_by = 'platform' AND voucher_type <> 'free_shipping' THEN discount_amount_usd ELSE 0 END) AS platform_goods_usd,
        sum(CASE WHEN funded_by = 'platform' AND voucher_type = 'free_shipping' THEN discount_amount_usd ELSE 0 END) AS platform_shipping_usd
    FROM fct_voucher_uses
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1
)

SELECT
    date_trunc('month', o.order_date) AS month_start,
    round(sum(v.shop_paid_usd)) AS paid_by_shops_usd,
    round(sum(v.platform_goods_usd)) AS paid_by_platform_off_goods_usd,
    round(sum(v.platform_shipping_usd)) AS paid_by_platform_off_shipping_usd,
    count(v.order_id) AS orders_with_voucher,
    round(count(v.order_id) / count(*), 4) AS share_of_orders,
    round(sum(v.order_value_usd) / nullif(sum(o.items_amount_usd), 0), 4) AS share_of_gmv
FROM fct_orders AS o
LEFT JOIN voucher_orders AS v ON v.order_id = o.order_id
WHERE o.is_confirmed AND NOT o.is_cancelled
GROUP BY 1
ORDER BY 1 DESC
