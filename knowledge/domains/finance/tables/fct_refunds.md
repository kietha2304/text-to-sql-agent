# fct_refunds

Money given back to buyers, for cancelled orders and for returns.

## Traps

- **Add up only `refund_status = 'completed'` for money paid out.** Pending refunds are a small share, all recent.
- **Split by `refund_reason`.** About half the money is for cancellations before the buyer had the goods. For returns only, filter `refund_reason = 'return'`.
- **A cancelled cash on delivery order has no refund**, because nothing was paid. Refunds are therefore not a measure of cancellations.
- **`amount` can include shipping**: a cancellation returns all the buyer paid, a partial return only part of the goods. Do not divide it by GMV and call it a return rate.
- Dates are the day the refund started, often a later month than the order. For a refund rate, group by the order's month instead.

## Joins

`order_id` to `fct_orders`, `return_id` to `fct_returns` (null for a cancellation), `payment_id` to `fct_payments`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per refund to a buyer: for a paid order that was cancelled, or for a return that was accepted. Refunds still pending are included. refund_date is the day the refund was started, in the market's time zone.

| Column | Description |
| --- | --- |
| `refund_id` | bigint. Primary key. |
| `order_id` | bigint. Order the refund is for. |
| `payment_id` | bigint. Payment the money is returned against. |
| `return_id` | bigint. Return request behind the refund. Null for a cancellation. |
| `user_id` | bigint. The buyer of the order. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amount. |
| `refund_reason` | varchar. cancellation or return. |
| `refund_status` | varchar. pending or completed. |
| `amount` | decimal(16, 2). Amount refunded, in the market's currency. |
| `amount_usd` | decimal(26, 2). amount in US dollars, at the exchange rate of the day the order was placed, not of refund_date. |
| `refund_date` | date. Calendar day the refund was started. |
| `refund_started_at` | datetime. When the refund was started. A pending refund has not reached the buyer yet. |
<!-- End of columns -->
