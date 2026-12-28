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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per completed order: how its money was divided between the shop and the platform when the order completed and the escrow was released to the seller's wallet. Amounts are in the market's currency, and those ending in _usd are converted at the exchange rate of release_date. release_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `settlement_id` | bigint. Primary key. |
| `order_id` | bigint. Order settled. An order is settled once. |
| `shop_id` | bigint. Shop that is paid. |
| `market_code` | varchar. Market that shop sells in. |
| `currency_code` | varchar. Currency of the amounts. |
| `release_date` | date. Calendar day the money was released to the wallet. Fee revenue is counted on this day. |
| `released_at` | datetime. When the money was released to the wallet. |
| `items_amount` | decimal(16, 2). Value of the goods, as on the order. |
| `shop_voucher_amount` | decimal(14, 2). Discount from the shop's own voucher, which the seller bears. |
| `refund_amount` | decimal(16, 2). Value of goods refunded to the buyer through returns before the order completed. |
| `commission_fee` | decimal(14, 2). The marketplace's commission: the rate for the market, category and kind of shop, on the goods after the shop voucher and refunds. |
| `service_fee` | decimal(14, 2). Fee for the free-shipping and cashback programmes the shop has joined. |
| `transaction_fee` | decimal(14, 2). Payment handling fee, at the rate of the payment method. |
| `platform_fee_amount` | decimal(16, 2). What the platform earns on the order: commission_fee plus service_fee plus transaction_fee. |
| `shipping_fee_paid_by_buyer` | decimal(14, 2). Delivery charge the buyer paid after the shipping discount. |
| `shipping_rebate_from_platform` | decimal(14, 2). What the platform adds towards delivery, mainly the value of free-shipping vouchers. |
| `actual_shipping_cost` | decimal(14, 2). What the carrier charged, taken out of the settlement. |
| `escrow_amount` | decimal(16, 2). What reaches the seller's wallet: items_amount less shop_voucher_amount, refund_amount, commission_fee, service_fee and transaction_fee, plus shipping_fee_paid_by_buyer and shipping_rebate_from_platform, less actual_shipping_cost. |
| `usd_rate` | decimal(18, 10). US dollars for one unit of the currency on release_date. Null when dim_exchange_rates has no rate for that day. |
| `items_amount_usd` | decimal(26, 2). items_amount in US dollars. |
| `platform_fee_amount_usd` | decimal(26, 2). platform_fee_amount in US dollars. |
| `commission_fee_usd` | decimal(24, 2). commission_fee in US dollars. |
| `service_fee_usd` | decimal(24, 2). service_fee in US dollars. |
| `transaction_fee_usd` | decimal(24, 2). transaction_fee in US dollars. |
| `escrow_amount_usd` | decimal(26, 2). escrow_amount in US dollars. |
<!-- End of columns -->
