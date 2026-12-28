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
