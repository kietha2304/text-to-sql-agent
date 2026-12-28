-- Question: What share of carts is abandoned, by platform, and what are those carts worth?
-- Verified: 2026-12-28. still_active is 0, so every cart counted has reached its end.
-- Carts reach back only about a month, and a cart is abandoned after a week without activity. So this skips the
-- newest ten days (too young to be abandoned) and the oldest days (abandoned carts already removed).
-- Value is in US dollars at the rate of the day the cart was started.

SELECT
    c.platform,
    count(*) AS carts,
    round(sum(c.is_checked_out) / count(*), 4) AS checkout_rate,
    round(sum(c.is_abandoned) / count(*), 4) AS abandonment_rate,
    count(*) - sum(c.is_checked_out) - sum(c.is_abandoned) AS still_active,
    round(sum(CASE WHEN c.is_abandoned THEN c.cart_value * x.usd_rate ELSE 0 END)) AS abandoned_value_usd
FROM fct_carts AS c
CROSS JOIN (
    SELECT min(CASE WHEN is_abandoned THEN cart_date END) AS first_day, max(cart_date) AS last_day FROM fct_carts
) AS d
LEFT JOIN dim_exchange_rates AS x ON x.currency_code = c.currency_code AND x.date_day = c.cart_date
WHERE c.cart_date >= date_add(d.first_day, INTERVAL 2 DAY)
    AND c.cart_date <= date_sub(d.last_day, INTERVAL 10 DAY)
GROUP BY 1
ORDER BY 1
