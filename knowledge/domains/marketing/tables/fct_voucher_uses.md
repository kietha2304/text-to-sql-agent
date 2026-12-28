# fct_voucher_uses

The table for what vouchers cost. One row per voucher used on an order, so an order can have up to three rows.

## Traps

- **Cost counts only sales.** Filter `is_confirmed AND NOT is_cancelled`. Without it, cost comes out about 9% too high.
- **Never add up `order_items_amount` over rows.** About one voucher order in ten has several vouchers, and sales with vouchers come out about 15% too high. Group by `order_id` first and take `max(order_items_amount_usd)`.
- **Always split cost by `funded_by`.** Shops pay for their own vouchers, about a fifth of the total. Only `funded_by = 'platform'` is a cost to the platform.
- **About half the cost is free shipping**, which comes off the delivery charge, not the goods. Leave out `voucher_type = 'free_shipping'` for a discount on goods. The same money is also in the shipping rebate in finance, so do not add the two.
- Discount rate is `sum(discount_amount_usd) / sum(order_items_amount_usd)` within one `funded_by` and `voucher_type`, where an order appears once.
- Orders with a voucher are larger, partly because vouchers have a minimum spend. That does not show the voucher raised sales.

## Joins

`voucher_id` to `dim_vouchers`, `order_id` to `fct_orders`. Group by order before joining to `fct_orders` or `fct_order_items`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per voucher used on an order, with what it took off. An order can carry a shop voucher, a platform voucher and a free-shipping voucher at once, so it can have several rows. Uses on unpaid and cancelled orders are included: keep is_confirmed and leave out is_cancelled for what vouchers really cost. order_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `order_voucher_id` | bigint. Primary key. |
| `order_id` | bigint. Order the voucher was used on. |
| `voucher_id` | bigint. Voucher used. |
| `issuer_type` | varchar. platform or shop: who issued the voucher. Null while the voucher is missing from the vouchers table. |
| `voucher_type` | varchar. fixed_amount off, percentage off, or free_shipping. Null while the voucher is missing from the vouchers table. |
| `funded_by` | varchar. platform or shop: who bears the discount. |
| `user_id` | bigint. The buyer of the order. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amounts. |
| `order_date` | date. Calendar day the buyer placed the order. |
| `is_confirmed` | boolean. False while the order is unpaid, and for an order cancelled because the buyer never paid. True for every other order, including those cancelled later. |
| `is_cancelled` | boolean. True when the order is cancelled. |
| `discount_amount` | decimal(14, 2). What the voucher took off this order, in the market's currency. |
| `discount_amount_usd` | decimal(24, 2). discount_amount in US dollars, at the exchange rate of order_date. |
| `order_items_amount` | decimal(16, 2). Value of the goods on the whole order (its items_amount). Repeated on every voucher row of the order, so it counts twice when an order's rows are added up. |
| `order_items_amount_usd` | decimal(26, 2). order_items_amount in US dollars, at the exchange rate of order_date. |
<!-- End of columns -->
