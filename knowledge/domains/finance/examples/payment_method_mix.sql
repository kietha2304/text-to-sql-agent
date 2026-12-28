-- Question: How do buyers pay, and when a payment fails, how often do they still pay in the end?
-- Verified: 2026-12-28. Checkouts and shares match the platform's own payment report.
-- Last complete month, by the day of the checkout. Counts every checkout, paid or not.
-- Cash on delivery never records a failure, and its paid rate keeps rising until parcels arrive.

WITH latest AS (
    SELECT date_trunc('month', max(checkout_date)) AS this_month FROM fct_checkouts
),

methods AS (
    SELECT
        c.payment_method_type,
        count(*) AS checkouts,
        sum(c.total_amount_usd) AS checkout_value_usd,
        sum(CASE WHEN c.is_paid THEN 1 ELSE 0 END) AS paid,
        sum(CASE WHEN c.failed_payment_attempts > 0 THEN 1 ELSE 0 END) AS with_a_failure,
        sum(CASE WHEN c.failed_payment_attempts > 0 AND c.is_paid THEN 1 ELSE 0 END) AS recovered
    FROM fct_checkouts AS c
    CROSS JOIN latest AS l
    WHERE c.checkout_date >= date_sub(l.this_month, INTERVAL 1 MONTH) AND c.checkout_date < l.this_month
    GROUP BY 1
)

SELECT
    payment_method_type,
    checkouts,
    round(checkouts / sum(checkouts) OVER (), 4) AS share_of_checkouts,
    round(checkout_value_usd) AS checkout_value_usd,
    round(paid / nullif(checkouts, 0), 4) AS paid_rate,
    round(with_a_failure / nullif(checkouts, 0), 4) AS failure_rate,
    round(recovered / nullif(with_a_failure, 0), 4) AS recovered_rate
FROM methods
ORDER BY checkouts DESC
