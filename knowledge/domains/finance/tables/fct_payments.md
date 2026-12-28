# fct_payments

For why and when payments fail. For how buyers pay, `fct_checkouts` is easier: one row per purchase, with its attempts counted.

## Traps

- **Rows are attempts, not purchases.** A buyer who fails and tries again has several. For money received, filter `is_successful`.
- **Cash on delivery has one payment per order, prepaid one per checkout.** Counting successful payments therefore overstates cash on delivery. Compare methods by checkouts or by orders.
- **Cash on delivery never fails here.** Its row appears only when the courier collects the cash, on average six days after the order. Refused parcels leave no payment: see `is_delivery_failed` in `fct_shipments`. Leave `cod` out of failure rates, or they look too low.
- **The amount of failed attempts is not lost sales.** Nearly nine in ten prepaid checkouts with a failure are paid in the end, and each retry repeats the amount. Lost sales are checkouts with `is_paid` false.
- **Failure rate is failed attempts divided by all attempts with that method**, in any status. `expired` means the buyer never paid and is not a failure: report it separately.
- **Payments received are not GMV**: they are after vouchers and coins, include shipping, and later refunds are not taken off.

## Joins

`checkout_id` to `fct_checkouts`. Do not join prepaid payments to `fct_orders` on `checkout_id` and add up `amount`: a checkout with
several orders repeats it (over 60% too high when tried). `order_id` works only for cash on delivery. `payment_method_id` to `dim_payment_methods`.
