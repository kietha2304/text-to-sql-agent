# fct_shop_daily

The quickest way to one shop's figures side by side, or to a ranking of shops.

## Traps

- **Days without any activity have no row**, and many rows have no orders. For an average per day, divide by days in the calendar, not by rows. For selling shops, count those with `orders > 0`.
- **Sales here already leave cancelled orders out**: `sales_amount_usd` equals GMV from `fct_orders` with the usual filter. Confirmed orders are `orders + cancelled_orders`.
- **Never add up `buyers` or `unique_visitors`.** Summed over shops and the days of a month, `buyers` comes out about twice the real number. Use `count(distinct user_id)` on `fct_orders`.
- **Measures of one row belong to different orders.** `returns_requested` is about orders of earlier weeks, so dividing it by the day's orders is not a return rate.
- **`ad_sales_amount_usd` is part of sales, not on top of it.** Do not add the two.
- `ad_spend_usd` is a cost to the shop and revenue to the platform. The fees it earned from the shop are in `fct_settlements`, by release date.

## Joins

`shop_id` to `dim_shops` for type and status, which are today's.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per shop and day with any activity: what the shop sold, its traffic, its advertising, its chats and its returns, side by side. Each measure is counted on its own day: sales on the day the order was placed, ad results on the day of the click, chats on the day they started, returns on the day they were requested. Sales count confirmed orders that are not cancelled. Amounts are in the market's currency unless the name ends in _usd. Days are in the market's time zone.

| Column | Description |
| --- | --- |
| `shop_id` | bigint. Shop the figures are for. |
| `activity_date` | date. Calendar day. |
| `market_code` | varchar. Market the shop sells in. |
| `currency_code` | varchar. Currency of that market. |
| `orders` | bigint. Confirmed orders placed that day that are not cancelled. |
| `buyers` | bigint. Different buyers with such an order. |
| `units_sold` | bigint. Units on those orders. |
| `sales_amount` | decimal(26, 2). Value of the goods on those orders, after the seller's own price discounts and before vouchers and shipping. |
| `sales_amount_usd` | decimal(37, 2). sales_amount in US dollars, at the exchange rate of the day. |
| `cancelled_orders` | bigint. Confirmed orders placed that day that were cancelled later. |
| `impressions` | bigint. Times the shop's products were shown in search results, category pages and recommendations. |
| `page_views` | bigint. Times a product page of the shop was opened. |
| `unique_visitors` | bigint. Product page visitors, added up over the shop's products. A user who looked at two products counts twice. |
| `add_to_carts` | bigint. Times a product of the shop was added to a cart. |
| `ad_impressions` | bigint. Times the shop's ads were shown. |
| `ad_clicks` | bigint. Times they were clicked. |
| `ad_spend` | decimal(24, 2). What those clicks cost the shop. |
| `ad_spend_usd` | decimal(35, 2). ad_spend in US dollars, at the exchange rate of the day. |
| `ad_orders` | bigint. Orders placed within 7 days of a click made that day. |
| `ad_sales_amount` | decimal(26, 2). Value of the advertised products on those orders. |
| `ad_sales_amount_usd` | decimal(37, 2). ad_sales_amount in US dollars, at the exchange rate of the day. |
| `chats` | bigint. Chats buyers started with the shop that day. |
| `chats_answered_in_time` | bigint. Of those, chats a person at the shop answered within 12 hours. |
| `returns_requested` | bigint. Return and refund requests buyers raised that day. |
<!-- End of columns -->
