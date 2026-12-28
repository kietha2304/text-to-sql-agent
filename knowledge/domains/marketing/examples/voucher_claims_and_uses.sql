-- Question: Of the vouchers we and the shops hand out, how many are claimed and used, and what do they cost?
-- Verified: 2026-12-28. Matches the platform's own voucher report for the same months. Claims and uses agree with the rows of
-- fct_voucher_claims to within 0.1%.
-- Vouchers that started in the last 6 complete months. starts_at is in UTC, so it is moved to the market's time zone first:
-- vouchers that open on the 1st would otherwise fall in the month before.
-- used counts every use. uses_on_sales and cost leave out unpaid and cancelled orders. Vouchers still running can be used more.

WITH cost AS (
    SELECT voucher_id, count(*) AS uses, sum(discount_amount_usd) AS discount_usd
    FROM fct_voucher_uses
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1
),

today AS (
    SELECT date_trunc('month', max(order_date)) AS this_month FROM fct_orders
),

issued AS (
    SELECT v.*, convert_tz(v.starts_at, 'UTC', m.timezone) AS local_start
    FROM dim_vouchers AS v
    INNER JOIN dim_markets AS m ON m.market_code = v.market_code
)

SELECT
    v.issuer_type,
    v.voucher_type,
    count(*) AS vouchers,
    sum(v.total_quantity) AS quantity_issued,
    sum(v.claimed_count) AS claimed,
    sum(v.used_count) AS used,
    round(sum(v.claimed_count) / nullif(sum(v.total_quantity), 0), 4) AS claim_rate,
    round(sum(v.used_count) / nullif(sum(v.claimed_count), 0), 4) AS use_rate,
    sum(coalesce(c.uses, 0)) AS uses_on_sales,
    round(sum(coalesce(c.discount_usd, 0))) AS cost_usd
FROM issued AS v
CROSS JOIN today AS t
LEFT JOIN cost AS c ON c.voucher_id = v.voucher_id
WHERE v.local_start >= date_sub(t.this_month, INTERVAL 6 MONTH) AND v.local_start < t.this_month
GROUP BY 1, 2
ORDER BY 1, 2
