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
