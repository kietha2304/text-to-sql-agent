-- Question: Who pays for delivery: buyers, the platform or sellers?
-- Verified: 2026-12-28. Matches the platform's own delivery cost report.
-- Orders settled in the last complete month, so parcels that were refused or lost are not included.
-- paid_by_sellers_usd is what buyers and the platform did not cover.

WITH latest AS (
    SELECT date_trunc('month', max(release_date)) AS this_month FROM fct_settlements
)

SELECT
    c.service_level,
    count(*) AS settled_orders,
    round(sum(s.actual_shipping_cost * s.usd_rate)) AS carrier_cost_usd,
    round(sum(s.shipping_fee_paid_by_buyer * s.usd_rate)) AS paid_by_buyers_usd,
    round(sum(s.shipping_rebate_from_platform * s.usd_rate)) AS platform_rebate_usd,
    round(sum((s.actual_shipping_cost - s.shipping_fee_paid_by_buyer - s.shipping_rebate_from_platform) * s.usd_rate)) AS paid_by_sellers_usd,
    round(sum(s.shipping_rebate_from_platform * s.usd_rate)
        / nullif(sum(s.actual_shipping_cost * s.usd_rate), 0), 4) AS platform_share_of_cost
FROM fct_settlements AS s
INNER JOIN fct_orders AS o ON o.order_id = s.order_id
LEFT JOIN dim_logistics_channels AS c ON c.logistics_channel_id = o.logistics_channel_id
CROSS JOIN latest AS l
WHERE s.release_date >= date_sub(l.this_month, INTERVAL 1 MONTH) AND s.release_date < l.this_month
GROUP BY 1
ORDER BY 2 DESC
