# Growth

Who the users and buyers are: sign-ups, first purchases, retention, lifetime value, segments and carts.

## Terms

- **New buyer**: counted on the day of their first order that is confirmed and not cancelled, `first_order_date` in
  `dim_buyers`. `is_first_order` in `fct_orders` gives about 3% more, because that order may have been cancelled later.
  Do not mix the two.
- **Cohort**: buyers with the same `first_order_month`. Retention in month N is the share of the whole cohort that
  ordered in the Nth calendar month after it.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/sign_ups.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `sign_ups` | New accounts. They almost tripled within weeks of the order history starting, about a year ago: compare only months after that. |  |
| `new_buyers` | Users by the day of their first order that was confirmed and not cancelled. Order history starts about a year ago, so in its first months older customers look new. |  |
| `signup_to_purchase_rate_7_days` | Share of new accounts that bought within 7 days, as a fraction, by the day of the sign-up. Leave out accounts opened in the last 7 days, and before the oldest order: their purchases are not in the data. |  |
| `signup_to_purchase_rate_30_days` | Share of new accounts that bought within 30 days, as a fraction, by the day of the sign-up. Leave out accounts opened in the last 30 days, and before the oldest order: their purchases are not in the data. |  |
| `returning_buyers` | Buyers whose first purchase was in an earlier month. In the first months after the order history starts, older customers are missing here. Never add it up over months. | A |
| `returning_buyer_share` | Returning buyers divided by buyers of the month, as a fraction. Group by metric_time__month. | A |
| `returning_buyer_gmv` | GMV of buyers whose first purchase was in an earlier month, in US dollars. The rest of GMV is from new buyers. | A |
| `returning_buyer_share_of_gmv` | GMV from returning buyers divided by GMV, as a fraction. | A |
| `repeat_buyers` | Buyers with two or more purchases so far, by the day of their first one. |  |
| `repeat_purchase_rate` | Share of buyers who bought again so far, as a fraction, by the day of their first purchase. Buyers who started recently had less time, so recent months always look worse. |  |
| `average_lifetime_gmv` | GMV of a buyer so far in US dollars, on average, by the day of their first purchase. Buyers who started earlier had more time: for a fair comparison use the example on lifetime value. |  |
| `average_lifetime_orders` | Orders of a buyer so far, on average, by the day of their first purchase. Buyers who started earlier had more time. |  |
| `carts` | Shopping carts started. Only about the last month is kept, and its oldest days are incomplete. | B |
| `abandoned_carts` | Carts without activity for a week. Those of the last ten days cannot be abandoned yet. | B |
| `cart_abandonment_rate` | Abandoned carts divided by carts, as a fraction. Always filter metric_time: leave out the newest ten days and the oldest two, or it comes out far too low. | B |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `buyer__…`, `calendar_day__…`, `market__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `buyer`, `delivery_service`, `shop`, `delivery_service__…`, `order__…`, `shop__…`
- **B:** `buyer`, `cart__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`cart__…`](tables/fct_carts.md) | `cart_date`, `cart_status`, `is_abandoned`, `is_checked_out`, `platform` |
| [`delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [New and returning buyers by month](examples/new_vs_returning_by_month.sql)
- [How many new buyers are really new](examples/new_buyers_by_account_age.sql)
- [Retention by cohort](examples/retention_by_cohort.sql)
- [What a buyer is worth in 30, 90 and 180 days](examples/buyer_lifetime_value.sql)
- [Buyer segments: champions, loyal, at risk, lapsed](examples/buyer_segments.sql)
- [From sign-up to purchase, by source](examples/signup_conversion_by_source.sql)
- [Cart abandonment by platform](examples/cart_abandonment_by_platform.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`dim_buyers`](tables/dim_buyers.md) | User who has bought | New and repeat buyers, cohorts, spend, favourite category |
| [`dim_users`](tables/dim_users.md) | Account, whether or not it ever bought | When, where and how people signed up |
| [`fct_carts`](tables/fct_carts.md) | Cart of about the last month | What became of it |

## 4. Not here

In another domain:

- commercial: orders, GMV
- marketing: vouchers, coins, affiliates
- sellers: shop followers, chats
- support: support tickets, reviews

Not in the data:

- What it costs to gain a user or buyer: ad spend in this data is paid by sellers
- Visits, sessions and app opens per user, so no daily or monthly active users
- Age, gender or income
- Purchases before the oldest order date, so nobody's true first order if their account is older
- Cart trends over more than about a month
