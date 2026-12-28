-- Question: Was every completed order settled correctly and paid into the seller's wallet?
-- Verified: 2026-12-28. Finds no exceptions, like the platform's own finance control. The last four columns should all be 0.
-- By the UTC month of completion. Orders completed after the newest settlement loaded are left out:
-- orders load every few minutes, settlements every hour. Amounts are in each market's currency.

WITH income AS (
    SELECT order_id, sum(amount) AS wallet_income
    FROM fct_wallet_transactions
    WHERE transaction_type = 'order_income'
    GROUP BY order_id
)

SELECT
    o.market_code,
    date_trunc('month', o.completed_at) AS month_start,
    count(*) AS completed_orders,
    sum(CASE WHEN s.order_id IS NULL THEN 1 ELSE 0 END) AS without_settlement,
    sum(CASE WHEN abs(s.escrow_amount - (
        s.items_amount - s.shop_voucher_amount - s.refund_amount - s.platform_fee_amount
        + s.shipping_fee_paid_by_buyer + s.shipping_rebate_from_platform - s.actual_shipping_cost
    )) > 0.01 THEN 1 ELSE 0 END) AS do_not_add_up,
    sum(CASE WHEN s.order_id IS NOT NULL AND i.order_id IS NULL THEN 1 ELSE 0 END) AS without_wallet_income,
    round(sum(coalesce(s.escrow_amount, 0)) - sum(coalesce(i.wallet_income, 0)), 2) AS difference
FROM fct_orders AS o
LEFT JOIN fct_settlements AS s ON s.order_id = o.order_id
LEFT JOIN income AS i ON i.order_id = o.order_id
WHERE o.is_completed AND o.completed_at <= (SELECT max(released_at) FROM fct_settlements)
GROUP BY 1, 2
ORDER BY 2 DESC, 1
