# fct_settlements

The source for fee revenue and seller income. One row per completed order.

## Traps

- **Fees are only part of revenue.** Total revenue is `platform_fee_amount_usd` by `release_date` plus `spend_usd` from `fct_ad_daily` by `stat_date`. Advertising is about a fifth of it.
- **Use `release_date` for revenue, not the order date.** Orders settle about a week after they are placed, and about a quarter settle in a later month. By order date, the newest month looks far too low.
- **Fee rate is fees divided by `items_amount_usd` of the same settled orders**, never by the GMV of the month. Take rate adds ad spend divided by the month's sales (orders confirmed and not cancelled).
- **Orders that were cancelled, refused or fully returned have no row**: a full return ends as a cancelled order. `refund_amount` therefore holds only partial refunds. For all refunds use `fct_refunds`.
- **`escrow_amount` is not items less fees.** Shop vouchers, refunds and delivery also count.
- **Fee revenue is before what the platform gives away.** Shipping rebates, platform vouchers and coins on the same orders take about a fifth of the fees. The last two are on `fct_orders`.
- Shipping amounts, vouchers and refunds have no `_usd` column: multiply by `usd_rate`. Sellers pay `actual_shipping_cost` less what the buyer paid and the rebate.

## Joins

`order_id` to `fct_orders` (one to one; also the way to the delivery service and payment method), `shop_id` to `dim_shops`.
