# dim_buyers

The base for new buyers, cohorts, lifetime value and segments. One row per user with a purchase.

## Traps

- **The first cohorts are not new customers.** Order history starts about a year ago, so everyone who had bought before looks new in the first months. Over 90% of the first cohort and about 70% of the second had an account before the history starts, falling to about 15% a year on. These cohorts also retain and spend far more. Leave the first two or three out of trends and averages.
- **Totals are over all time, not a period.** `orders`, `lifetime_spend_usd` and `is_repeat_buyer` favour buyers who started early. To compare cohorts, count the same number of days from `first_order_date` on `fct_orders`.
- **A window must be over before it is compared.** Buyers of recent months have not had 90 or 180 days yet, so their value looks low. A cohort's window is full once that many days have passed since the end of the cohort month.
- **`lifetime_spend_usd` is not GMV.** Spend is what buyers paid, after vouchers and coins and with shipping. Use `lifetime_gmv_usd` to compare with sales.
- Suspended and deleted accounts are still here, about 3% of buyers. For a list of buyers to contact, keep `user_status = 'active'` from `dim_users`.
- `last_order_date` leaves out cancelled orders. Count days since the last order back from `max(last_order_date)`, not from the clock.

## Joins

`user_id` to `dim_users` and `fct_orders`. A user without a row here has never bought: use a left join from `dim_users`
for conversion, or the ones who did not buy disappear. On `fct_orders`, still filter `is_confirmed AND NOT is_cancelled`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per user who has bought: what describes them as a buyer, over all time. A purchase is a confirmed order that is not cancelled, so a user whose orders were all unpaid or cancelled has no row. Amounts are in the buyer's market currency unless the name ends in _usd. Dates are in the market's time zone.

| Column | Description |
| --- | --- |
| `user_id` | bigint. Primary key. Join dim_users for the account. |
| `market_code` | varchar. Market the buyer orders in. |
| `currency_code` | varchar. Currency of that market. |
| `first_order_date` | date. Calendar day of the buyer's first purchase. |
| `first_order_month` | date. First day of the month of that purchase: the buyer's cohort. |
| `last_order_date` | date. Calendar day of the buyer's latest purchase. |
| `orders` | bigint. Purchases the buyer has made. |
| `is_repeat_buyer` | boolean. True when the buyer has bought more than once. |
| `shops_bought_from` | bigint. Different shops the buyer has bought from. |
| `units` | bigint. Units bought. |
| `lifetime_spend` | decimal(26, 2). What the buyer has paid over all purchases: goods less vouchers and coins, plus shipping. |
| `lifetime_spend_usd` | decimal(37, 2). lifetime_spend in US dollars, each order at the exchange rate of its day. |
| `lifetime_gmv_usd` | decimal(37, 2). Value of the goods the buyer bought, before vouchers, coins and shipping, in US dollars. This is GMV. |
| `cod_share` | double. Share of the purchases paid by cash on delivery, as a fraction (0.4 = 40%). |
| `favourite_level1_category_id` | bigint. Top-level category the buyer has spent most on. Null when none of their products has a category yet. |
| `favourite_category` | varchar. Name of that category. |
<!-- End of columns -->
