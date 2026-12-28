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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per account. Every account can buy, and an account that has opened a shop is also a seller. Names and contact details are not here. member_since and signup_month are in the time zone of the account's market.

| Column | Description |
| --- | --- |
| `user_id` | bigint. Primary key. |
| `market_code` | varchar. Country site the account was opened on. An account shops in one market. |
| `currency_code` | varchar. Currency of that market. |
| `city` | varchar. City of the user's default delivery address, or of another saved address when none is marked as default. Null when the user has saved no address. |
| `signup_platform` | varchar. Where the account was created: android, ios or web. |
| `signup_source` | varchar. What brought the user: organic, referral, paid_ads or affiliate. |
| `user_status` | varchar. active, suspended by the platform, or deleted at the user's request. |
| `is_seller` | boolean. True once the account owns a shop. |
| `coin_balance` | int. Loyalty coins the user holds now. One coin is worth one hundredth of a US dollar in the market's currency. |
| `signed_up_at` | datetime. When the account was created. |
| `member_since` | date. Calendar day the account was created. |
| `signup_month` | date. First day of the month the account was created in. |
<!-- End of columns -->
