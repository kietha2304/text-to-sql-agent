-- Question: Of the shops opened each month, how many were verified, listed a product and made a sale, and how fast?
-- Verified: 2026-12-28. Counts and average days match the platform's own onboarding report.
-- Only shops opened since the order history starts: for older ones the first sale we can see is not their first.
-- The newest month has shops that are still in verification.

WITH verified AS (
    SELECT shop_id, min(changed_at) AS verified_at
    FROM fct_shop_status_changes
    WHERE from_status = 'pending_review' AND to_status = 'active'
    GROUP BY 1
),

listed AS (
    SELECT shop_id, min(listed_at) AS first_listed_at
    FROM dim_products
    WHERE listed_at IS NOT NULL
    GROUP BY 1
),

sold AS (
    SELECT shop_id, min(ordered_at) AS first_sold_at
    FROM fct_orders
    WHERE is_confirmed AND NOT is_cancelled
    GROUP BY 1
)

SELECT
    s.joined_month,
    count(*) AS shops_opened,
    count(v.shop_id) AS shops_verified,
    count(l.shop_id) AS shops_with_listing,
    count(o.shop_id) AS shops_with_sale,
    round(avg(timestampdiff(SECOND, s.joined_at, v.verified_at) / 86400), 1) AS average_days_to_verify,
    round(avg(timestampdiff(SECOND, s.joined_at, l.first_listed_at) / 86400), 1) AS average_days_to_first_listing,
    round(avg(timestampdiff(SECOND, s.joined_at, o.first_sold_at) / 86400), 1) AS average_days_to_first_sale
FROM dim_shops AS s
CROSS JOIN (SELECT date_trunc('month', min(first_order_date)) AS first_month FROM dim_buyers) AS b
LEFT JOIN verified AS v ON v.shop_id = s.shop_id
LEFT JOIN listed AS l ON l.shop_id = s.shop_id
LEFT JOIN sold AS o ON o.shop_id = s.shop_id
WHERE s.joined_month > b.first_month
GROUP BY 1
ORDER BY 1 DESC
