-- Question: Which carriers deliver best?
-- Verified: 2026-12-28. Matches the platform's own delivery report.
-- The complete month before the newest complete one, so that nearly all parcels have arrived.
-- Compare carriers only within one market and service level: each service promises its own number of days.

WITH latest AS (
    SELECT date_trunc('month', max(ship_date)) AS this_month FROM fct_shipments
)

SELECT
    s.market_code,
    s.service_level,
    s.carrier_name,
    count(*) AS parcels,
    round(sum(CASE WHEN s.is_delivery_failed THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS failed_delivery_rate,
    round(sum(CASE WHEN s.is_cod THEN 1 ELSE 0 END) / nullif(count(*), 0), 4) AS cod_share,
    round(sum(CASE WHEN s.is_cod AND s.is_delivery_failed THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN s.is_cod THEN 1 ELSE 0 END), 0), 4) AS cod_refusal_rate,
    round(sum(CASE WHEN s.is_on_time THEN 1 ELSE 0 END)
        / nullif(sum(CASE WHEN s.is_delivered THEN 1 ELSE 0 END), 0), 4) AS on_time_delivery_rate,
    round(avg(s.days_in_transit), 2) AS average_days_in_transit
FROM fct_shipments AS s
CROSS JOIN latest AS l
WHERE s.ship_date >= date_sub(l.this_month, INTERVAL 2 MONTH)
    AND s.ship_date < date_sub(l.this_month, INTERVAL 1 MONTH)
GROUP BY 1, 2, 3
ORDER BY 1, 2, on_time_delivery_rate DESC
