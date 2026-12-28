-- Question: Which categories get the worst product ratings?
-- Verified: 2026-12-28. Reviews and averages match the platform's own ratings report.
-- Published reviews posted in the last three complete months. Categories differ by a few hundredths of a star, so
-- do not read much into the ranking.

SELECT
    p.level1_category_name,
    count(*) AS reviews,
    round(avg(r.rating), 2) AS average_rating,
    round(sum(CASE WHEN r.rating <= 2 THEN 1 ELSE 0 END) / count(*), 4) AS low_rating_share,
    round(sum(r.has_media) / count(*), 4) AS with_media_share,
    round(sum(r.has_seller_reply) / count(*), 4) AS seller_reply_rate
FROM fct_product_reviews AS r
LEFT JOIN dim_products AS p ON p.product_id = r.product_id
CROSS JOIN (SELECT date_trunc('month', max(review_date)) AS running_month FROM fct_product_reviews) AS b
WHERE r.is_published
    AND r.review_date >= date_sub(b.running_month, INTERVAL 3 MONTH)
    AND r.review_date < b.running_month
GROUP BY 1
ORDER BY average_rating, low_rating_share DESC
