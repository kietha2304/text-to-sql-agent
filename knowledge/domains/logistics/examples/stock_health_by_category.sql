-- Question: What is the stock position now, by category, and how much will not last two weeks?
-- Verified: 2026-12-28. Variants, low stock, units and value match the platform's own stock report, apart from changes since last night.
-- Only variants on sale. Stock is added up over places first, then compared with the reorder point.
-- Sales pace is the 30 days up to the newest day, before cancellations.

WITH latest AS (
    SELECT max(order_date) AS today FROM fct_orders
),

stock AS (
    SELECT
        l.variant_id,
        p.market_code,
        p.level1_category_name,
        sum(l.quantity_on_hand) AS units,
        sum(l.reorder_point) AS reorder_point,
        sum(l.stock_value_at_price) AS stock_value
    FROM fct_inventory_levels AS l
    INNER JOIN dim_variants AS v ON v.variant_id = l.variant_id
    INNER JOIN dim_products AS p ON p.product_id = v.product_id
    WHERE v.is_active AND p.product_status = 'active'
    GROUP BY 1, 2, 3
),

sold AS (
    SELECT m.variant_id, -sum(m.quantity) AS units_sold_30d
    FROM fct_inventory_movements AS m
    CROSS JOIN latest AS l
    WHERE m.movement_type = 'sale' AND m.movement_date > date_sub(l.today, INTERVAL 30 DAY)
    GROUP BY m.variant_id
)

SELECT
    k.level1_category_name,
    count(*) AS variants,
    sum(CASE WHEN k.units > 0 AND k.units <= k.reorder_point THEN 1 ELSE 0 END) AS low_stock,
    sum(CASE WHEN k.units = 0 THEN 1 ELSE 0 END) AS out_of_stock,
    sum(k.units) AS units_on_hand,
    round(sum(k.stock_value * m.latest_usd_rate)) AS stock_value_usd,
    sum(coalesce(s.units_sold_30d, 0)) AS units_sold_30d,
    sum(CASE WHEN s.units_sold_30d / 30 * 14 > k.units THEN 1 ELSE 0 END) AS under_14_days
FROM stock AS k
INNER JOIN dim_markets AS m ON m.market_code = k.market_code
LEFT JOIN sold AS s ON s.variant_id = k.variant_id
GROUP BY 1
ORDER BY under_14_days DESC
