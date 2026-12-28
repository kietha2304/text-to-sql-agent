-- Question: How much went into sellers' wallets each month, and how much did they take out?
-- Verified: 2026-12-28. Matches the platform's own payout report, and order income matches escrow in fct_settlements.
-- Withdrawals count when requested. Failed ones come back later as adjustments, so subtract those.
-- In US dollars at the rate of the day of each transaction.

SELECT
    date_trunc('month', w.activity_date) AS month_start,
    count(DISTINCT CASE WHEN w.transaction_type = 'order_income' THEN w.shop_id END) AS shops_paid,
    round(sum(CASE WHEN w.transaction_type = 'order_income' THEN w.amount * x.usd_rate ELSE 0 END)) AS order_income_usd,
    round(sum(CASE WHEN w.transaction_type = 'withdrawal' THEN -w.amount * x.usd_rate ELSE 0 END)) AS withdrawals_usd,
    round(sum(CASE WHEN w.transaction_type = 'adjustment' THEN w.amount * x.usd_rate ELSE 0 END)) AS failed_withdrawals_returned_usd,
    round(sum(CASE WHEN w.transaction_type = 'ad_top_up' THEN -w.amount * x.usd_rate ELSE 0 END)) AS ad_top_ups_usd
FROM fct_wallet_transactions AS w
LEFT JOIN dim_exchange_rates AS x ON x.currency_code = w.currency_code AND x.date_day = w.activity_date
GROUP BY 1
ORDER BY 1 DESC
