-- Question: What do buyers and sellers contact support about, and is it changing?
-- Verified: 2026-12-28. Not checked against another table. Each share column adds up to 1 per kind of asker.
-- Compares the last 28 full days with the 28 before. Ticket numbers grow with orders, so look at the shares.

WITH recent AS (
    SELECT
        t.requester_type,
        t.ticket_category,
        CASE WHEN t.open_date >= date_sub(x.last_day, INTERVAL 28 DAY) THEN 1 ELSE 0 END AS is_latest
    FROM fct_support_tickets AS t
    CROSS JOIN (SELECT max(open_date) AS last_day FROM fct_support_tickets) AS x
    WHERE t.open_date < x.last_day AND t.open_date >= date_sub(x.last_day, INTERVAL 56 DAY)
)

SELECT
    requester_type,
    ticket_category,
    sum(is_latest) AS tickets_latest,
    sum(1 - is_latest) AS tickets_before,
    round(sum(is_latest) / sum(sum(is_latest)) OVER (PARTITION BY requester_type), 4) AS share_latest,
    round(sum(1 - is_latest) / sum(sum(1 - is_latest)) OVER (PARTITION BY requester_type), 4) AS share_before
FROM recent
GROUP BY 1, 2
ORDER BY 1, tickets_latest DESC
