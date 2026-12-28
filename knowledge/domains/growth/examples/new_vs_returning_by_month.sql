-- Question: How many buyers each month are new, how many return, and how much does each group buy?
-- Verified: 2026-12-28. New buyers equal the size of each cohort in dim_buyers, and the two GMV columns add up to total GMV of the month.
-- A buyer is new in the month of their first purchase, so all their orders of that month count as new.
-- By day the split differs: a buyer who starts on the 3rd and buys again on the 9th is returning on the 9th.
-- The oldest and newest months are partial, and the first months overstate new buyers (see dim_buyers).

SELECT
    date_trunc('month', o.order_date) AS month_start,
    count(DISTINCT CASE WHEN b.first_order_month = date_trunc('month', o.order_date) THEN o.user_id END) AS new_buyers,
    count(DISTINCT CASE WHEN b.first_order_month < date_trunc('month', o.order_date) THEN o.user_id END) AS returning_buyers,
    round(sum(CASE WHEN b.first_order_month = date_trunc('month', o.order_date) THEN o.items_amount_usd ELSE 0 END)) AS new_buyer_gmv_usd,
    round(sum(CASE WHEN b.first_order_month < date_trunc('month', o.order_date) THEN o.items_amount_usd ELSE 0 END)) AS returning_buyer_gmv_usd
FROM fct_orders AS o
INNER JOIN dim_buyers AS b ON b.user_id = o.user_id
WHERE o.is_confirmed AND NOT o.is_cancelled
GROUP BY 1
ORDER BY 1 DESC
