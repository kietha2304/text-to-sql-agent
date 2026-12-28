# dim_users

All accounts, whether or not they ever bought. Base for sign-ups and conversion.

## Traps

- **Accounts are not buyers.** Roughly three in ten have no purchase. Count buyers in `dim_buyers`.
- **Conversion needs a full window.** An account that is 10 days old cannot have bought "within 30 days". Keep `member_since` at least 30 days before the newest order date.
- **Conversion before the order history starts is meaningless.** Accounts opened earlier show almost no purchase within 7 or 30 days, because those orders are not in the data. Keep `member_since` on or after `min(first_order_date)` of `dim_buyers`.
- **Sign-ups jump to almost three times the level** within weeks of the order history starting. Do not report that as growth: compare only months after it.
- "Within 7 days" is `datediff(first_order_date, member_since) <= 7`, so the sign-up day counts as day 0.
- `city`, `user_status`, `coin_balance` and `is_seller` are as they are now. They cannot tell how many users were suspended last month.

## Joins

`user_id` to `dim_buyers` (left join). `owner_user_id` of `dim_shops` points here, but some users own two or three shops, so that join repeats users.
