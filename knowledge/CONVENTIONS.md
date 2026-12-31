# Conventions

These apply to every domain. A table's notes win when they say otherwise.

## Which table to use

1. `fct_` tables hold events, `dim_` tables describe things as they are now. Few are filtered for you, so read the notes before writing SQL.
2. When no metric fits, look for an example in the domain first. It has the right filters.
3. Never add up rates, averages or distinct counts (buyers, visitors, orders across categories). Recompute them from their parts.
4. Joining two fact tables usually repeats rows. Add up each one to the same level first, then join.

## Which orders count

`fct_orders` and `fct_order_items` hold every order, including ones that were never sales.

| You want | Filter |
| --- | --- |
| Sales (the default) | `is_confirmed AND NOT is_cancelled` |
| Demand, or cancellation rates | `is_confirmed`, cancelled orders included |
| Everything placed, including never paid | No filter. Say so in the answer |

When someone asks for GMV or sales without more detail, leave cancelled orders out, and say so. Including them
makes GMV about 8% higher, which is the usual reason why two reports disagree.

## Money

- Compare or add up markets only in US dollars: the columns ending in `_usd`.
- Other amounts are in the market's own currency (`currency_code`). Never add them across markets.
- Order amounts use the exchange rate of the order date, settlements the rate of the release date. The same fee can therefore differ slightly in US dollars between tables.
- Rates and shares are fractions: 0.05 means 5%.

## Dates

- Dates are calendar days in the market's own time zone. Weeks start on Monday.
- **"Today" and "now" are the day and time at the top of the request.** Do not query for them. In SQL, use `today()` and `now()`. Many examples take `max(order_date)` as today, which comes to the same.
- Today and this month are still running. Leave them out of trends, or say they are partial.
- Growth metrics can add an empty month (or week) after the newest one. Leave it out.
- Order history covers about one year, so its oldest month is partial too, and year-on-year comparisons are mostly impossible.
- "Last month" is the last complete calendar month. "Last 30 days" is the 30 days ending yesterday.
- Different measures use different days: sales the day of the order, fees the day of settlement, ad results the day of the click. Say which one you used.
- Recent orders keep moving. Cancellations, completions, returns and settlements of the last few weeks will still rise.

## Markets

ID Indonesia, MY Malaysia, PH Philippines, SG Singapore, TH Thailand, VN Vietnam. Filter on `market_code`.

## SQL

- ClickHouse dialect. Use table names without a prefix: `fct_orders`, not `internal_mcp.fct_orders`.
- Months: `date_trunc('month', order_date)`. Date arithmetic: `day - INTERVAL 30 DAY`. Days between: `dateDiff('day', first, last)`.
- Median: `quantileExactInclusive(0.5)(x)`.
- Results stop at 1,000 rows, so aggregate in SQL. `/` gives an exact result, also for amounts, and NULL when dividing by zero.
- True and false come back as 1 and 0.
- On the large facts (`fct_orders`, `fct_order_items`, `fct_product_daily`, `fct_ad_daily`, `fct_parcel_scans`, `fct_inventory_movements`), filter on the date column to stay inside the time limit.

## Personal data

Names, emails, phone numbers and addresses of people are not in these tables. Refer to a person by `user_id`, and say
so when someone asks for contact details.
