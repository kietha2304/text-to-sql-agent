# Growth

Who the users and buyers are: sign-ups, first purchases, retention, lifetime value, segments and carts.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/growth.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `sign_ups` | New accounts. |
| `new_buyers` | Users by the day of their first order that was confirmed and not cancelled. |
| `signup_to_purchase_rate_7_days` | Share of new accounts that bought within 7 days, as a fraction, by the day of the sign-up. |
| `signup_to_purchase_rate_30_days` | Share of new accounts that bought within 30 days, as a fraction, by the day of the sign-up. |
| `returning_buyers` | Buyers whose first purchase was in an earlier month. |
| `returning_buyer_share` | Returning buyers divided by buyers of the month, as a fraction. |
| `returning_buyer_gmv` | GMV of buyers whose first purchase was in an earlier month, in US dollars. |
| `returning_buyer_share_of_gmv` | GMV from returning buyers divided by GMV, as a fraction. |
| `repeat_buyers` | Buyers with two or more purchases so far, by the day of their first one. |
| `repeat_purchase_rate` | Share of buyers who bought again so far, as a fraction, by the day of their first purchase. |
| `average_lifetime_gmv` | GMV of a buyer so far in US dollars, on average, by the day of their first purchase. |
| `average_lifetime_orders` | Orders of a buyer so far, on average, by the day of their first purchase. |
| `carts` | Shopping carts started. |
| `abandoned_carts` | Carts without activity for a week. |
| `cart_abandonment_rate` | Abandoned carts divided by carts, as a fraction. |
<!-- End of metrics -->

`new_buyers` in the first months holds older customers too: see [`dim_buyers`](tables/dim_buyers.md).

## Start here

| Question | Use |
| --- | --- |
| New buyers, repeat buyers, how many buyers there are | `dim_buyers` |
| New against returning buyers over time | `fct_orders` with `dim_buyers`: [example](examples/new_vs_returning_by_month.sql) |
| Retention by cohort | `dim_buyers` with `fct_orders`: [example](examples/retention_by_cohort.sql) |
| Lifetime value | `dim_buyers` with `fct_orders`: [example](examples/buyer_lifetime_value.sql) |
| Champions, at-risk and lapsed buyers | `dim_buyers`: [example](examples/buyer_segments.sql) |
| Sign-ups, and how many go on to buy | `dim_users` with `dim_buyers`: [example](examples/signup_conversion_by_source.sql) |
| Abandoned carts | `fct_carts` |

## Definitions

- **New buyer**: a buyer on the day (or in the month) of their first order that is confirmed and not cancelled. This is `first_order_date` in `dim_buyers`. Use it unless asked otherwise.
- **`is_first_order` in `fct_orders` is a different count**, about 3% higher: it marks the first confirmed order even when that order was cancelled later. Do not mix the two in one answer.
- **Cohort**: buyers grouped by `first_order_month`. Retention in month N is the share of the whole cohort that ordered in the Nth calendar month after it.

## Tables

| Table | Use it for |
| --- | --- |
| [`dim_buyers`](tables/dim_buyers.md) | One buyer: first and last order, orders, spend, favourite category |
| [`dim_users`](tables/dim_users.md) | One account: when, where and how it signed up |
| [`fct_carts`](tables/fct_carts.md) | One cart of the last month, and what became of it |

## Related domains

Orders and GMV: commercial. Vouchers, coins and affiliates: marketing. Shop followers and chats: sellers.
Support tickets and reviews: support.

## Not covered

- What it costs to gain a user or buyer: ad spend in this data is paid by sellers
- Visits, sessions and app opens per user, so no daily or monthly active users
- Age, gender or income
- Purchases before the oldest order date, so nobody's true first order if their account is older
- Cart trends over more than about a month

## Examples

- [New and returning buyers by month](examples/new_vs_returning_by_month.sql)
- [How many new buyers are really new](examples/new_buyers_by_account_age.sql)
- [Retention by cohort](examples/retention_by_cohort.sql)
- [What a buyer is worth in 30, 90 and 180 days](examples/buyer_lifetime_value.sql)
- [Buyer segments: champions, loyal, at risk, lapsed](examples/buyer_segments.sql)
- [Conversion from sign-up to purchase by source](examples/signup_conversion_by_source.sql)
- [Cart abandonment by platform](examples/cart_abandonment_by_platform.sql)
