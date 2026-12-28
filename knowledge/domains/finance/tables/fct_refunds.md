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
