-- Question: How well do shops answer buyers' chats?
-- Verified: 2026-12-28. Chats and response rate match the platform's own chat report.
-- Last complete month. The response rate divides chats a person answered within 12 hours by all chats, unanswered
-- ones included. The minutes cover answered chats only.

SELECT
    s.shop_type,
    count(*) AS chats,
    round(sum(c.is_answered) / count(*), 4) AS answered_share,
    round(sum(c.is_answered_in_time) / count(*), 4) AS response_rate,
    round(avg(c.first_response_minutes), 1) AS average_first_response_minutes,
    round(percentile_approx(c.first_response_minutes, 0.5), 1) AS median_first_response_minutes,
    round(sum(c.is_auto_replied) / count(*), 4) AS auto_reply_share
FROM fct_chats AS c
INNER JOIN dim_shops AS s ON s.shop_id = c.shop_id
CROSS JOIN (SELECT date_trunc('month', max(chat_date)) AS running_month FROM fct_chats) AS b
WHERE c.chat_date >= date_sub(b.running_month, INTERVAL 1 MONTH) AND c.chat_date < b.running_month
GROUP BY 1
ORDER BY 1
