-- Question: Do sellers top up as much ad credit as they spend?
-- Verified: 2026-12-28. spend_usd matches the platform's own ad revenue by month. The ledger's daily_spend is the same money
-- booked a day later, so it differs a little by month.
-- Top-ups are cash in, not revenue: the platform earns the money when it is spent. The newest and the oldest month are partial.

WITH credit AS (
    SELECT
        date_trunc('month', transaction_date) AS month_start,
        sum(CASE WHEN transaction_type = 'top_up' THEN amount_usd ELSE 0 END) AS top_ups_usd,
        sum(CASE WHEN transaction_type = 'free_credit' THEN amount_usd ELSE 0 END) AS free_credit_usd,
        sum(CASE WHEN transaction_type = 'daily_spend' THEN -amount_usd ELSE 0 END) AS ledger_spend_usd
    FROM fct_ad_credit_transactions
    GROUP BY 1
),

spend AS (
    SELECT date_trunc('month', stat_date) AS month_start, sum(spend_usd) AS spend_usd
    FROM fct_ad_daily
    GROUP BY 1
)

SELECT
    s.month_start,
    round(c.top_ups_usd) AS top_ups_usd,
    round(c.free_credit_usd) AS free_credit_usd,
    round(s.spend_usd) AS spend_usd,
    round(c.ledger_spend_usd) AS ledger_spend_usd,
    round(c.top_ups_usd / nullif(s.spend_usd, 0), 2) AS top_ups_per_dollar_spent
FROM spend AS s
INNER JOIN credit AS c ON c.month_start = s.month_start
ORDER BY 1 DESC
