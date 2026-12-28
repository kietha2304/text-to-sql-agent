-- Question: How many listings and shops does the platform act against each month, and why?
-- Verified: 2026-12-28. Bans, suspensions and penalties match the platform's own moderation report.
-- Bans, suspensions, closures and penalties are recorded only since the order history starts, so earlier months are
-- left out. The oldest and newest months are partial.

WITH listings AS (
    SELECT
        date_trunc('month', change_date) AS month_start,
        sum(CASE WHEN from_status = 'pending_review' AND to_status = 'active' THEN 1 ELSE 0 END) AS listings_approved,
        sum(CASE WHEN to_status = 'banned' THEN 1 ELSE 0 END) AS listings_banned,
        sum(CASE WHEN to_status = 'banned' AND reason = 'counterfeit' THEN 1 ELSE 0 END) AS banned_counterfeit,
        sum(CASE WHEN to_status = 'banned' AND reason = 'prohibited_item' THEN 1 ELSE 0 END) AS banned_prohibited,
        sum(CASE WHEN to_status = 'banned' AND reason = 'wrong_category' THEN 1 ELSE 0 END) AS banned_wrong_category
    FROM fct_listing_status_changes
    GROUP BY 1
),

shops AS (
    SELECT
        date_trunc('month', change_date) AS month_start,
        sum(CASE WHEN to_status = 'suspended' THEN 1 ELSE 0 END) AS shops_suspended,
        sum(CASE WHEN to_status = 'closed' AND changed_by <> 'seller' THEN 1 ELSE 0 END) AS shops_closed_by_platform
    FROM fct_shop_status_changes
    GROUP BY 1
),

penalties AS (
    SELECT
        date_trunc('month', issue_date) AS month_start,
        count(DISTINCT shop_id) AS shops_penalised,
        sum(points) AS penalty_points
    FROM fct_penalty_points
    GROUP BY 1
)

SELECT
    p.month_start,
    l.listings_approved,
    l.listings_banned,
    l.banned_counterfeit,
    l.banned_prohibited,
    l.banned_wrong_category,
    coalesce(s.shops_suspended, 0) AS shops_suspended,
    coalesce(s.shops_closed_by_platform, 0) AS shops_closed_by_platform,
    p.shops_penalised,
    p.penalty_points
FROM penalties AS p
LEFT JOIN listings AS l ON l.month_start = p.month_start
LEFT JOIN shops AS s ON s.month_start = p.month_start
ORDER BY 1 DESC
