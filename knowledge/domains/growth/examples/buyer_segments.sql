-- Question: How many champions, loyal, at-risk and lapsed buyers do we have, and what are they worth?
-- Verified: 2026-12-28. Same rules as the platform's own segments. Sizes agree within 3%, except new and lapsed, which
-- differ by under 10% because of ties (see below).
-- The platform's own RFM rules. Each market's buyers are cut into fifths by days since the last order (recency),
-- number of orders (frequency) and GMV (monetary); 5 is best. The first rule that fits gives the segment.
-- Scores are ranks, so the segments keep about the same size every time: this shows value, not improvement.
-- Many buyers have the same number of orders, so buyers with one or two orders fall on either side of a cut by
-- chance. user_id breaks the ties here, which only keeps the answer the same from run to run.

WITH scored AS (
    SELECT
        b.user_id,
        b.orders,
        b.lifetime_gmv_usd,
        dateDiff('day', b.last_order_date, t.as_of_date) AS recency_days,
        ntile(5) OVER (PARTITION BY b.market_code ORDER BY dateDiff('day', b.last_order_date, t.as_of_date) DESC, b.user_id) AS r,
        ntile(5) OVER (PARTITION BY b.market_code ORDER BY b.orders, b.user_id) AS f,
        ntile(5) OVER (PARTITION BY b.market_code ORDER BY b.lifetime_gmv_usd, b.user_id) AS m
    FROM dim_buyers AS b
    INNER JOIN (
        SELECT market_code, max(last_order_date) AS as_of_date FROM dim_buyers GROUP BY market_code
    ) AS t ON t.market_code = b.market_code
)

SELECT
    CASE
        WHEN r >= 4 AND f >= 4 AND m >= 4 THEN 'champions'
        WHEN r >= 3 AND f >= 4 THEN 'loyal'
        WHEN r >= 4 AND f <= 2 THEN 'new'
        WHEN r <= 2 AND f >= 4 THEN 'at_risk'
        WHEN r <= 2 AND f <= 2 THEN 'lapsed'
        ELSE 'regular'
    END AS segment,
    count(*) AS buyers,
    round(avg(recency_days)) AS average_days_since_last_order,
    round(avg(orders), 1) AS average_orders,
    round(sum(lifetime_gmv_usd)) AS lifetime_gmv_usd
FROM scored
GROUP BY 1
ORDER BY lifetime_gmv_usd DESC
