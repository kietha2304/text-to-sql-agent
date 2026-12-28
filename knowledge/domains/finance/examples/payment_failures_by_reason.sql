-- Question: Why do payments fail, and with which kind of method?
-- Verified: 2026-12-28. Failed attempts match the platform's own payment failure report.
-- Last complete month, by the day of the attempt. The shares of one method add up to its failure rate.
-- failed_amount_usd is not lost sales: most buyers try again and pay.

WITH latest AS (
    SELECT date_trunc('month', max(payment_date)) AS this_month FROM fct_payments
),

attempts AS (
    SELECT
        p.payment_method_type,
        p.payment_status,
        coalesce(p.failure_reason, 'unknown') AS failure_reason,
        p.amount_usd,
        count(*) OVER (PARTITION BY p.payment_method_type) AS method_attempts
    FROM fct_payments AS p
    CROSS JOIN latest AS l
    WHERE p.payment_date >= date_sub(l.this_month, INTERVAL 1 MONTH) AND p.payment_date < l.this_month
)

SELECT
    payment_method_type,
    failure_reason,
    count(*) AS failed_attempts,
    max(method_attempts) AS attempts,
    round(count(*) / nullif(max(method_attempts), 0), 4) AS share_of_attempts,
    round(sum(amount_usd)) AS failed_amount_usd
FROM attempts
WHERE payment_status = 'failed'
GROUP BY 1, 2
ORDER BY 1, 3 DESC
