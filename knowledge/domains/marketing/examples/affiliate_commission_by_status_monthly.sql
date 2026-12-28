-- Question: What did affiliates sell each month, and how much commission is paid, still to pay, or may still be owed?
-- Verified: 2026-12-28. sales_usd matches fct_orders with order_source = 'affiliate', unpaid and cancelled orders left out.
-- By the month of the order. In recent months part of the commission is still pending.

SELECT
    date_trunc('month', order_date) AS month_start,
    round(sum(CASE WHEN conversion_status <> 'rejected' THEN line_amount_usd ELSE 0 END)) AS sales_usd,
    round(sum(CASE WHEN conversion_status = 'rejected' THEN line_amount_usd ELSE 0 END)) AS rejected_sales_usd,
    round(sum(CASE WHEN conversion_status = 'paid' THEN commission_amount_usd ELSE 0 END)) AS paid_usd,
    round(sum(CASE WHEN conversion_status = 'approved' THEN commission_amount_usd ELSE 0 END)) AS approved_usd,
    round(sum(CASE WHEN conversion_status = 'pending' THEN commission_amount_usd ELSE 0 END)) AS pending_usd,
    round(
        sum(CASE WHEN conversion_status <> 'rejected' THEN commission_amount_usd ELSE 0 END)
        / nullif(sum(CASE WHEN conversion_status <> 'rejected' THEN line_amount_usd ELSE 0 END), 0),
        4
    ) AS commission_rate
FROM fct_affiliate_conversions
GROUP BY 1
ORDER BY 1 DESC
