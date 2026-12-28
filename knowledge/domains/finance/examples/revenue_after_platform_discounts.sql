-- Question: What is left of the platform's fees after the discounts it pays for?
-- Verified: 2026-12-28. Fees and shipping rebates match the platform's own finance reports in every complete month.
-- Settled orders only, by the month of settlement. This is not profit: affiliate commissions
-- are not taken off, and running costs are not in the data.

SELECT
    date_trunc('month', s.release_date) AS month_start,
    round(sum(s.platform_fee_amount_usd)) AS fee_revenue_usd,
    round(sum(s.shipping_rebate_from_platform * s.usd_rate)) AS shipping_rebate_usd,
    round(sum(o.platform_voucher_amount * s.usd_rate)) AS platform_voucher_usd,
    round(sum(o.coins_redeemed_amount * s.usd_rate)) AS coins_usd,
    round(sum(s.platform_fee_amount_usd
        - (s.shipping_rebate_from_platform + o.platform_voucher_amount + o.coins_redeemed_amount) * s.usd_rate)) AS fees_after_discounts_usd
FROM fct_settlements AS s
INNER JOIN fct_orders AS o ON o.order_id = s.order_id
GROUP BY 1
ORDER BY 1 DESC
