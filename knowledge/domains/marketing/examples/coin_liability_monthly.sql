-- Question: How many loyalty coins do buyers hold, what are they worth, and are they spent or left to expire?
-- Verified: 2026-12-28. The newest coins_outstanding equals the sum of coin_balance in dim_users, and coins spent agree with
-- coins_redeemed_amount in fct_orders to about 2%.
-- The balance needs every month since the start of the ledger, so do not add a date filter inside the first step. The newest month is partial.

WITH monthly AS (
    SELECT
        date_trunc('month', transaction_date) AS month_start,
        sum(CASE WHEN transaction_type LIKE 'earned%' THEN coins ELSE 0 END) AS coins_earned,
        sum(CASE WHEN transaction_type IN ('spent_order', 'refunded') THEN -coins ELSE 0 END) AS coins_spent_net,
        sum(CASE WHEN transaction_type = 'expired' THEN -coins ELSE 0 END) AS coins_expired,
        sum(coins) AS net_change
    FROM fct_coin_transactions
    GROUP BY 1
)

SELECT
    month_start,
    coins_earned,
    coins_spent_net,
    coins_expired,
    sum(net_change) OVER (ORDER BY month_start) AS coins_outstanding,
    round(sum(net_change) OVER (ORDER BY month_start) * 0.01) AS outstanding_value_usd
FROM monthly
ORDER BY 1 DESC
