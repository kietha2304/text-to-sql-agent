-- Question: How busy is each fulfilment centre, and how much stock does it hold?
-- Verified: 2026-12-28. Matches the platform's own fulfilment centre report, apart from changes since last night.
-- Parcels are the 30 days up to the newest order date of the centre's market, today included.

WITH latest AS (
    SELECT market_code, max(order_date) AS today FROM fct_orders GROUP BY market_code
),

stock AS (
    SELECT fulfilment_centre_id, count(DISTINCT shop_id) AS shops, sum(quantity_on_hand) AS units_held
    FROM fct_inventory_levels
    WHERE fulfilment_centre_id IS NOT NULL
    GROUP BY fulfilment_centre_id
),

shipped AS (
    SELECT s.fulfilment_centre_id, count(*) AS parcels_30d, count(DISTINCT s.shop_id) AS shipping_shops_30d
    FROM fct_shipments AS s
    INNER JOIN latest AS l ON l.market_code = s.market_code
    WHERE s.fulfilment_centre_id IS NOT NULL AND s.ship_date > date_sub(l.today, INTERVAL 30 DAY)
    GROUP BY s.fulfilment_centre_id
)

SELECT
    f.market_code,
    f.fulfilment_centre_name,
    coalesce(k.shops, 0) AS shops,
    coalesce(k.units_held, 0) AS units_held,
    coalesce(p.parcels_30d, 0) AS parcels_30d,
    coalesce(p.shipping_shops_30d, 0) AS shipping_shops_30d
FROM dim_fulfilment_centres AS f
LEFT JOIN stock AS k ON k.fulfilment_centre_id = f.fulfilment_centre_id
LEFT JOIN shipped AS p ON p.fulfilment_centre_id = f.fulfilment_centre_id
ORDER BY parcels_30d DESC
